"""Uji tiga CCTV Sprint 5 melalui relay HTTP lokal dengan HTTPS terverifikasi ke sumber."""

import argparse
import csv
from email.parser import BytesHeaderParser
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo


PORTAL_HOST = 'cctvjss.jogjakota.go.id'
WIB = ZoneInfo('Asia/Jakarta')


def within_source(url, prefix):
    parsed = urlsplit(url)
    return (
        parsed.scheme == 'https' and parsed.netloc == PORTAL_HOST
        and parsed.path.startswith(prefix)
        and not {'..', '.'}.intersection(parsed.path.split('/'))
        and '%' not in parsed.path
    )


def relay_handler(sources, ca_file, transport):
    prefixes = {phase: urlsplit(url).path.rsplit('/', 1)[0] + '/' for phase, url in sources.items()}
    lock = threading.Lock()

    class Relay(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def record(self, phase, result):
            with lock:
                transport[phase][result] += 1

        def do_GET(self):
            phase, _, resource = self.path.lstrip('/').partition('/')
            if phase not in sources or not resource or resource.startswith('/'):
                self.send_error(404)
                return
            target = urljoin(sources[phase], resource)
            if not within_source(target, prefixes[phase]):
                self.send_error(403)
                return

            def local_uri(uri, base):
                child = urlsplit(urljoin(base, uri))
                if not within_source(child.geturl(), prefixes[phase]):
                    raise ValueError('URI HLS di luar sumber kamera')
                return f'/{phase}/{child.path[len(prefixes[phase]):]}' + (
                    f'?{child.query}' if child.query else ''
                )

            sent_headers = False
            try:
                with tempfile.TemporaryDirectory(prefix='s05-hls-') as directory:
                    body = Path(directory) / 'media'
                    header_file = Path(directory) / 'headers'
                    command = [
                        'curl', '--disable', '--silent', '--show-error', '--fail',
                        '--proto', '=https', '--connect-timeout', '7', '--max-time', '15',
                        '--max-filesize', '16777216', '--user-agent', 'Mozilla/5.0',
                        '--referer', 'https://cctv.jogjakota.go.id/',
                        '--dump-header', str(header_file), '--output', str(body),
                        '--write-out', '%{http_code}',
                    ]
                    if ca_file:
                        command.extend(('--cacert', str(ca_file)))
                    if self.headers.get('Range'):
                        command.extend(('--header', 'Range: ' + self.headers['Range']))
                    result = subprocess.run([*command, '--', target], capture_output=True, check=False)
                    status = int(result.stdout or 0)
                    if result.returncode or status not in (200, 206):
                        reason = f'upstream_http_{status}' if status >= 300 else f'curl_{result.returncode}'
                        self.record(phase, reason)
                        sent_headers = True
                        self.send_error(status if status >= 400 else 502)
                        return

                    if urlsplit(target).path.endswith('.m3u8'):
                        with body.open('rb') as f:
                            raw = f.read(65_537)
                        if len(raw) > 65_536:
                            raise ValueError('Playlist HLS terlalu panjang')
                        playlist = raw.decode('utf-8-sig')
                        if not playlist.startswith('#EXTM3U'):
                            raise ValueError('Respons sumber bukan playlist HLS')
                        rows = []
                        for line in playlist.splitlines():
                            if line and not line.startswith('#'):
                                line = local_uri(line, target)
                            else:
                                line = re.sub(r'URI="([^"]+)"',
                                              lambda m: f'URI="{local_uri(m[1], target)}"', line)
                            rows.append(line)
                        payload = ('\n'.join(rows) + '\n').encode()
                        self.send_response(status)
                        self.send_header('Content-Type', 'application/vnd.apple.mpegurl')
                        self.send_header('Content-Length', str(len(payload)))
                        self.end_headers()
                        sent_headers = True
                        self.wfile.write(payload)
                        self.record(phase, 'playlist_tls_ok')
                    else:
                        # CONNECT dari proxy dapat menambah satu blok header sebelum respons upstream.
                        raw_headers = header_file.read_bytes().replace(b'\r\n', b'\n').rstrip(b'\n')
                        last_headers = raw_headers.rsplit(b'\n\n', 1)[-1].partition(b'\n')[2]
                        headers = BytesHeaderParser().parsebytes(last_headers)
                        self.send_response(status)
                        self.send_header('Content-Length', str(body.stat().st_size))
                        for name in ('Content-Type', 'Content-Range'):
                            if headers.get(name):
                                self.send_header(name, headers[name])
                        self.end_headers()
                        sent_headers = True
                        with body.open('rb') as f:
                            shutil.copyfileobj(f, self.wfile, length=64 * 1024)
                        self.record(phase, 'segmen_tls_ok')
            except (BrokenPipeError, ConnectionResetError):
                self.record(phase, 'pembaca_menutup_koneksi')
            except (OSError, ValueError) as exc:
                self.record(phase, type(exc).__name__)
                if not sent_headers:
                    try:
                        self.send_error(502)
                    except OSError:
                        pass

    return Relay


def sample_camera(job):
    from ai.cctv_reader import PembacaCCTV

    phase, camera, local_url, start, seconds = job
    state = {'buka_ms': None, 'frame_pertama_ms': None, 'status': 'membuka_sumber'}
    stop = threading.Event()

    def read():
        began = time.monotonic()
        try:
            reader = PembacaCCTV.buka(camera['camera_id'], local_url, camera['expected_size'],
                                      open_timeout_ms=32_000, read_timeout_ms=10_000)
        except OSError:
            state['status'] = 'sumber_tidak_dapat_dibuka'
            return
        state.update(reader=reader, buka_ms=round((time.monotonic() - began) * 1000, 1))
        try:
            while not stop.is_set():
                status = reader.perbarui()
                if status == 'ok' and state['frame_pertama_ms'] is None:
                    state['frame_pertama_ms'] = round((time.monotonic() - began) * 1000, 1)
                if status != 'ok':
                    stop.wait(0.2)
        finally:
            reader.tutup()

    time.sleep(max(0, start - time.monotonic()))
    thread = threading.Thread(target=read, daemon=True)
    thread.start()
    rows = []
    try:
        for slot in range(1, seconds * 2 + 1):
            time.sleep(max(0, start + slot * 0.5 - time.monotonic()))
            reader = state.get('reader')
            age, reason = reader.periksa_umur(camera['max_frame_age_ms'], age_basis=camera['age_basis']) \
                if reader else (None, state['status'])
            rows.append({
                'slot': slot, 'waktu_wib': datetime.now(WIB).isoformat(timespec='milliseconds'),
                'fase': phase, 'mode': 'relay_https_ca', 'status': reason or 'valid',
                'umur_buffer_ms': round(age, 3) if age is not None else '',
                'ambang_ms': camera['max_frame_age_ms'], 'age_basis': camera['age_basis'],
                'buka_ms': state['buka_ms'], 'frame_pertama_ms': state['frame_pertama_ms'],
            })
    finally:
        stop.set()
        thread.join(timeout=11)
    return rows


def read_sources(root, cameras):
    names = {camera['source_env'] for camera in cameras.values()}
    values = {name: os.environ[name] for name in names if name in os.environ}
    for line in (root / '.env').read_text(encoding='utf-8').splitlines():
        key, sep, value = line.strip().partition('=')
        if sep and key.strip() in names:
            values.setdefault(key.strip(), value.strip().strip('"\''))
    sources = {}
    for phase, camera in cameras.items():
        source = values.get(camera['source_env'], '')
        if not within_source(source, '/atcs/') or not urlsplit(source).path.endswith('.m3u8'):
            raise SystemExit(f'{camera["source_env"]} harus mengarah ke playlist HTTPS resmi Pemkot.')
        sources[phase] = source
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--detik', type=int, default=70)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--ca-file', type=Path, help='Pakai berkas CA yang sama dengan uji curl.')
    args = parser.parse_args()
    if args.detik < 1:
        parser.error('--detik harus positif')
    root = args.repo.resolve()
    sys.path.insert(0, str(root))
    cameras = json.loads((root / 'configs/cameras.s05-integrasi.json').read_text())['cameras']
    sources = read_sources(root, cameras)
    if not shutil.which('curl'):
        parser.error('curl tidak tersedia')
    if args.ca_file and not args.ca_file.is_file():
        parser.error('--ca-file tidak menunjuk ke berkas CA yang tersedia')
    transport = {phase: Counter() for phase in cameras}
    # OpenCV hanya membaca relay loopback. Relay memverifikasi sertifikat dan hostname sumber HTTPS.
    os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'live_start_index;-1|analyzeduration;1000000|probesize;131072'
    os.environ.setdefault('OPENCV_FFMPEG_THREADS', '2')
    for key in ('NO_PROXY', 'no_proxy'):
        os.environ[key] = ','.join(filter(None, (os.environ.get(key), '127.0.0.1')))
    with ThreadingHTTPServer(('127.0.0.1', 0), relay_handler(sources, args.ca_file, transport)) as server:
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        start = time.monotonic() + 3
        jobs = [(phase, camera, f'http://127.0.0.1:{port}/{phase}/{PurePosixPath(urlsplit(sources[phase]).path).name}',
                 start, args.detik) for phase, camera in cameras.items()]
        print(f'Uji tiga pembaca paralel selama {args.detik} detik melalui relay lokal.', flush=True)
        try:
            with multiprocessing.get_context('spawn').Pool(len(jobs)) as pool:
                batches = pool.map(sample_camera, jobs)
        finally:
            server.shutdown()
            thread.join()
    rows = sorted((row for batch in batches for row in batch), key=lambda row: (row['slot'], row['fase']))
    output = args.output or (Path.home() / f's05-relay-cctv-{datetime.now(WIB):%Y%m%d-%H%M%S}.csv')
    with output.open('x', encoding='utf-8', newline='') as sink:
        writer = csv.DictWriter(sink, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for batch in batches:
        row = batch[-1]
        print(f"{row['fase']}: buka={row['buka_ms']} ms; frame pertama={row['frame_pertama_ms']} ms; "
              f"status={dict(Counter(r['status'] for r in batch))}; HTTPS={dict(transport[row['fase']])}")
    valid = Counter(row['slot'] for row in rows if row['status'] == 'valid')
    print('Tiga CCTV valid bersamaan:', sum(n == len(cameras) for n in valid.values()), '/', args.detik * 2, 'slot')
    print('CSV:', output)


if __name__ == '__main__':
    main()
