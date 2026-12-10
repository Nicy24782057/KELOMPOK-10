"""CLI backend kendali. Jalankan dari root repositori.

  py -m backend.kendali --periksa --izinkan-parameter-draft
  py -m backend.kendali --env-file .env --izinkan-parameter-draft
  py -m backend.kendali --env-file .env --izinkan-parameter-draft --pengukuran-replay configs/mqtt/pengukuran-replay.example.json
"""
import argparse
import json
import logging
import os
import signal
import sys
<<<<<<< HEAD
=======
from datetime import datetime
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
from pathlib import Path

from .koordinator import KoordinatorGiliran, PenyimpananJSONL, muat_konfigurasi_kendali
from .kontrak import PolaTopik

log = logging.getLogger('kendali')
ROOT = Path(__file__).resolve().parents[2]


def muat_env(path):
    """KEY=VALUE sederhana; variabel yang sudah ada di lingkungan tidak ditimpa."""
    for baris in Path(path).read_text(encoding='utf-8').splitlines():
        baris = baris.strip()
        if not baris or baris.startswith('#') or '=' not in baris:
            continue
        kunci, _, nilai = baris.partition('=')
        os.environ.setdefault(kunci.strip(), nilai.strip().strip('"').strip("'"))


def periksa_kamera(kamera, kendali):
    """Konfigurasi kamera harus sama dengan versi yang dibekukan pada control.json."""
    for fase, fc in kendali.fase.items():
        kam = kamera['cameras'][fase]
        if kam['camera_id'] != fc['camera_id'] or kamera['config_version'] != fc['config_version']:
            raise ValueError(f'Konfigurasi kamera fase {fase} berbeda dari control.json '
                             f'({kamera["config_version"]} vs {fc["config_version"]}).')
        p = kendali.parameter[fase]
        if (kam['length_m'], kam['lanes']) != (p.panjang_roi, p.lajur):
            raise ValueError(f'Panjang/lajur ROI fase {fase} berbeda dari parameter kalibrasi.')


<<<<<<< HEAD
=======
class FormatISO(logging.Formatter):
    """Waktu log ISO 8601 lokal dengan milidetik dan offset, mis. 2026-12-10T17:18:04.258+07:00."""

    def formatTime(self, record, datefmt=None):
        return datetime.fromtimestamp(record.created).astimezone().isoformat(timespec='milliseconds')


>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--konfigurasi', type=Path, default=ROOT / 'configs/mqtt/backend.json')
    ap.add_argument('--env-file', type=Path)
    ap.add_argument('--izinkan-parameter-draft', action='store_true',
                    help='Pakai control.json berstatus draft. Hanya untuk uji integrasi.')
    ap.add_argument('--izinkan-tanpa-tls', action='store_true',
                    help='Sambung tanpa TLS (port 1883). Hanya untuk uji lokal.')
    ap.add_argument('--pengukuran-replay', type=Path,
                    help='Pakai pengukuran dari berkas, bukan CCTV/YOLO.')
    ap.add_argument('--periksa', action='store_true',
                    help='Periksa konfigurasi dan tampilkan ringkasan tanpa terhubung ke broker.')
    ap.add_argument('--verbose', '-v', action='store_true')
<<<<<<< HEAD
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format='%(asctime)s %(levelname)s %(name)s: %(message)s')
=======
    ap.add_argument('--log-file', type=Path,
                    help='Simpan log juga ke berkas (ditambahkan, UTF-8), untuk bukti sesi uji.')
    args = ap.parse_args(argv)
    handlers = [logging.StreamHandler()]
    if args.log_file:
        args.log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(args.log_file, encoding='utf-8'))
    format_log = FormatISO('%(asctime)s %(levelname)s %(name)s: %(message)s')
    for h in handlers:
        h.setFormatter(format_log)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, handlers=handlers)
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
    try:
        return jalankan(args)
    except (ValueError, FileNotFoundError) as e:
        log.error('%s', e)
        return 2


def jalankan(args):
    if args.env_file:
        muat_env(args.env_file)

    cfg = json.loads(args.konfigurasi.read_text(encoding='utf-8'))
    kendali = muat_konfigurasi_kendali(ROOT / cfg['control_config_path'],
                                       izinkan_draft=args.izinkan_parameter_draft)
    if kendali.draft:
        log.warning('PARAMETER DRAFT (%s): plan hanya untuk uji integrasi, bukan operasi.',
                    kendali.control_config_version)
    pola = PolaTopik(cfg['topic_template'])
    batas_umur = cfg.get('trigger_max_age_ms')
    m = kendali.mqtt
    tls = bool(m['tls_required']) and not args.izinkan_tanpa_tls
    host = os.environ.get(cfg['host_env']) or m['host']
    port_env = cfg['port_env'] if tls else cfg['port_plain_env']
    port = int(os.environ.get(port_env) or (m['port'] if tls else 1883))

    if args.periksa:
        if args.pengukuran_replay is None:
            from .penyedia import baca_konfigurasi_kamera
            periksa_kamera(baca_konfigurasi_kamera(ROOT / cfg['camera_config_path']), kendali)
        ringkas = {
            'controller_id': kendali.controller_id,
            'control_config_version': kendali.control_config_version,
            'parameter_draft': kendali.draft,
            'topik_langganan': [pola.langganan(controller_id=kendali.controller_id, message_type=j)
                                for j in ('trigger', 'ack', 'status')],
            'topik_terbit': [pola.bentuk(controller_id=kendali.controller_id, message_type=j,
                                         session_id='{session_id}') for j in ('measurement', 'plan')],
            'batas_umur_trigger_ms': kendali.batas_umur_trigger_ms if batas_umur is None else batas_umur,
            'broker': f'{host}:{port}', 'tls': tls,
            'parameter': {f: {'versi': p.versi, 'k1': p.k1, 'k2': p.k2,
                              'durasi_s': [p.hitung(k)['durasi_hijau_detik'] for k in (0, p.k1, p.k2)]}
                          for f, p in kendali.parameter.items()},
        }
        print(json.dumps(ringkas, ensure_ascii=False, indent=2))
        return 0

    if args.pengukuran_replay:
        from .penyedia import PenyediaReplay
        penyedia = PenyediaReplay(args.pengukuran_replay)
        log.warning('Mode REPLAY: pengukuran dari %s, bukan CCTV aktual.', args.pengukuran_replay)
    else:
        from .penyedia import baca_konfigurasi_kamera, buat_penyedia_ai
        kamera = baca_konfigurasi_kamera(ROOT / cfg['camera_config_path'])
        periksa_kamera(kamera, kendali)
        penyedia = buat_penyedia_ai(cfg['ai'], kamera)

    koordinator = KoordinatorGiliran(kendali, penyedia, PenyimpananJSONL(ROOT / cfg['state_path']),
                                     pola, batas_umur_trigger_ms=batas_umur)
    from .mqtt_klien import KlienMQTT
    klien = KlienMQTT(koordinator, host=host, port=port, client_id=cfg['client_id'],
                      username=os.environ.get(m['username_env']),
                      password=os.environ.get(m['password_env']),
                      ca_file=os.environ.get(m['ca_file_env']), tls=tls,
                      keepalive=cfg.get('keepalive_s', 30))
    signal.signal(signal.SIGINT, lambda *_: klien.hentikan())
    try:
        klien.jalankan()
    finally:
        if hasattr(penyedia, 'tutup'):
            penyedia.tutup()
    return 0


if __name__ == '__main__':
    sys.exit(main())
