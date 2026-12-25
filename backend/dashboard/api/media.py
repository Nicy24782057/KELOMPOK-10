"""Akses berkas media lokal dengan validasi path dan dukungan HTTP Range.

Struktur berkas dashboard di bawah DASHBOARD_MEDIA_ROOT:
  snapshot/<camera_id>/terbaru.jpg   snapshot terbaru (halaman umum dan instansi)
  snapshot/<camera_id>/status.json  metadata sumber yang ditulis pembaca CCTV
  frame/<camera_id>/<frame_id>.jpg   frame resmi pengukuran beserta kotak YOLO (instansi)
  rekaman/<camera_id>/<nama>.mp4     rekaman CCTV (instansi)
"""
import json
import mimetypes
import os
import re
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings
from django.http import FileResponse, HttpResponse, StreamingHttpResponse

from .sumber import id_sah

POLA_MP4 = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.mp4$')
POLA_RANGE = re.compile(r'^bytes=(\d*)-(\d*)$')
POTONGAN = 256 * 1024


def _root():
    return Path(settings.DASHBOARD_MEDIA_ROOT).resolve()


def _dalam_root(*bagian):
    """Path berkas di bawah media root, atau None bila keluar root / bukan berkas biasa."""
    root = _root()
    path = root.joinpath(*bagian).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return None
    return path


def path_snapshot(camera_id):
    return _dalam_root('snapshot', camera_id, 'terbaru.jpg') if id_sah(camera_id) else None


def metadata_snapshot(camera_id):
    """Metadata snapshot terakhir yang diterbitkan pembaca."""
    if not id_sah(camera_id):
        return None
    path = _dalam_root('snapshot', camera_id, 'status.json')
    if path is None:
        return None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if isinstance(data, dict) and data.get('camera_id') == camera_id:
        if type(data.get('available')) is bool:
            return data
    return None


def path_frame(camera_id, frame_id):
    if not (id_sah(camera_id) and id_sah(frame_id)):
        return None
    if getattr(settings, 'DASHBOARD_REPLAY_INPUT_ROOT', None):
        return _dalam_root('frame-replay', camera_id, f'{frame_id}.jpg')
    return _dalam_root('frame', camera_id, f'{frame_id}.jpg')


def path_frame_asli(camera_id, frame_id):
    if id_sah(camera_id) and id_sah(frame_id):
        return _dalam_root('frame-asli', camera_id, f'{frame_id}.png')
    return None


def path_deteksi(camera_id, frame_id):
    if id_sah(camera_id) and id_sah(frame_id):
        return _dalam_root('frame-deteksi', camera_id, f'{frame_id}.json')
    return None


def baca_deteksi(camera_id, frame_id):
    path = path_deteksi(camera_id, frame_id)
    if path is None:
        return None
    try:
        if path.stat().st_size > 1024 * 1024:
            return None
        data = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return None
    return data if deteksi_sah(data, camera_id, frame_id) else None


def deteksi_sah(data, camera_id, frame_id):
    def point(value, size):
        return isinstance(value, list) and len(value) == size and all(
            type(item) in (int, float) and abs(item) <= 100000 and isfinite(item) for item in value
        )

    if not isinstance(data, dict) or (data.get('camera_id'), data.get('frame_id')) != (camera_id, frame_id):
        return False
    roi, detections = data.get('roi'), data.get('detections')
    return (
        all(type(data.get(key)) is int and 0 < data[key] <= 16000 for key in ('width', 'height'))
        and isinstance(roi, list) and 3 <= len(roi) <= 512 and all(point(item, 2) for item in roi)
        and isinstance(detections, list) and len(detections) <= 1000
        and all(isinstance(item, dict) and point(item.get('bbox_xyxy'), 4)
                and type(item.get('counted')) is bool
                and item.get('class_name') in ('car', 'motorcycle', 'truck', 'bus')
                and (item.get('confidence') is None or
                     (type(item['confidence']) in (int, float) and 0 <= item['confidence'] <= 1))
                for item in detections)
    )


def path_rekaman(camera_id, nama):
    if not (id_sah(camera_id) and isinstance(nama, str) and POLA_MP4.match(nama)):
        return None
    replay_root = getattr(settings, 'DASHBOARD_REPLAY_INPUT_ROOT', None)
    if replay_root:
        if camera_id not in ('cctv-A', 'cctv-B', 'cctv-C') or nama != f'{camera_id}.mp4':
            return None
        root = Path(replay_root).resolve()
        path = (root / nama).resolve()
        return path if path.is_relative_to(root) and path.is_file() else None
    return _dalam_root('rekaman', camera_id, nama)



def simpan_upload(jenis, camera_id, nama, stream, *, max_bytes=2 * 1024**3, expected_bytes=None):
    """Simpan media dari uploader tepercaya secara streaming dan atomik."""
    if not id_sah(camera_id):
        raise ValueError("camera_id tidak sah.")
    if jenis == "snapshot" and nama in ("terbaru.jpg", "status.json"):
        folder = _root() / "snapshot" / camera_id
    elif (jenis == "frame-replay" and getattr(settings, "DASHBOARD_REPLAY_INPUT_ROOT", None)
          and re.fullmatch(r"[0-9a-f]{32}\.jpg", nama or "")):
        folder = _root() / "frame-replay" / camera_id
    elif jenis == "rekaman" and POLA_MP4.fullmatch(nama or ""):
        folder = _root() / "rekaman" / camera_id
    elif jenis == "frame" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.jpg", nama or ""):
        folder = _root() / "frame" / camera_id
    elif jenis == "frame-asli" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.png", nama or ""):
        folder = _root() / "frame-asli" / camera_id
    elif jenis == "frame-deteksi" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.json", nama or ""):
        folder = _root() / "frame-deteksi" / camera_id
        max_bytes = min(max_bytes, 1024 * 1024)
    else:
        raise ValueError("Tujuan atau nama berkas media tidak diizinkan.")

    root = _root()
    tujuan = (folder / nama).resolve()
    if not tujuan.is_relative_to(root):
        raise ValueError("Path media keluar dari direktori penyimpanan.")
    folder.mkdir(parents=True, exist_ok=True)
    sementara = NamedTemporaryFile(dir=folder, suffix=".uploading", delete=False)
    path_tmp = Path(sementara.name)
    total = 0
    awal = b""
    try:
        with sementara:
            while True:
                bagian = stream.read(POTONGAN)
                if not bagian:
                    break
                if not isinstance(bagian, (bytes, bytearray)):
                    raise ValueError("Isi upload bukan data biner.")
                if not awal:
                    awal = bytes(bagian[:32])
                total += len(bagian)
                if total > max_bytes:
                    raise ValueError("Berkas media melewati batas ukuran.")
                sementara.write(bagian)
            sementara.flush()
            os.fsync(sementara.fileno())
        if total == 0:
            raise ValueError("Berkas media kosong.")
        if expected_bytes is not None and total != expected_bytes:
            raise ValueError("Ukuran upload tidak sama dengan Content-Length.")
        if nama.endswith(".jpg") and not awal.startswith(b"\xff\xd8\xff"):
            raise ValueError("Gambar JPEG tidak valid.")
        if nama.endswith(".png") and not awal.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Frame asli bukan PNG yang valid.")
        if nama.endswith(".mp4") and b"ftyp" not in awal[:16]:
            raise ValueError("Rekaman bukan MP4 yang valid.")
        if jenis == "frame-deteksi" and not deteksi_sah(
            json.loads(path_tmp.read_text(encoding="utf-8")), camera_id, Path(nama).stem
        ):
            raise ValueError("Metadata deteksi tidak sesuai dengan frame.")
        if nama == "status.json" and jenis == "snapshot":
            data = json.loads(path_tmp.read_text(encoding="utf-8"))
            if (not isinstance(data, dict) or data.get("camera_id") != camera_id
                    or type(data.get("available")) is not bool):
                raise ValueError("Metadata snapshot tidak cocok dengan kamera.")
        path_tmp.replace(tujuan)
        if jenis == "frame-replay":
            lama = sorted((p for p in folder.glob("*.jpg") if p != tujuan
                           and not p.is_symlink() and re.fullmatch(r"[0-9a-f]{32}\.jpg", p.name)),
                          key=lambda p: p.stat().st_mtime_ns, reverse=True)
            for p in lama[1:]:
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
        return {"path": str(tujuan), "ukuran_byte": total}
    finally:
        path_tmp.unlink(missing_ok=True)

def daftar_rekaman(camera_id):
    if getattr(settings, 'DASHBOARD_REPLAY_INPUT_ROOT', None):
        path = path_rekaman(camera_id, f'{camera_id}.mp4')
        if path is None:
            return []
        st = path.stat()
        return [{'nama': f'{camera_id}.mp4', 'ukuran_byte': st.st_size,
                 'diubah': iso_waktu(st.st_mtime)}]
    folder = _root() / 'rekaman' / camera_id
    if not id_sah(camera_id) or not folder.is_dir():
        return []
    hasil = []
    for p in sorted(folder.iterdir()):
        if POLA_MP4.match(p.name) and path_rekaman(camera_id, p.name):
            st = p.stat()
            hasil.append({'nama': p.name, 'ukuran_byte': st.st_size, 'diubah': iso_waktu(st.st_mtime)})
    return hasil


def iso_waktu(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat().replace('+00:00', 'Z')


def info_berkas(path):
    if path is None:
        return None
    st = path.stat()
    return {'diubah_epoch': st.st_mtime, 'diubah': iso_waktu(st.st_mtime), 'ukuran_byte': st.st_size}


def _header_privat(resp, privat):
    resp['Cache-Control'] = 'private, no-store' if privat else 'no-cache'
    resp['X-Content-Type-Options'] = 'nosniff'
    return resp


def respons_gambar(path, privat):
    resp = FileResponse(open(path, 'rb'), content_type='image/png' if path.suffix == '.png' else 'image/jpeg')
    return _header_privat(resp, privat)


def _baca_rentang(path, awal, panjang):
    with open(path, 'rb') as f:
        f.seek(awal)
        sisa = panjang
        while sisa > 0:
            data = f.read(min(POTONGAN, sisa))
            if not data:
                break
            sisa -= len(data)
            yield data


def respons_video(request, path):
    """MP4 dengan Range satu rentang (putar, jeda, geser posisi pada <video>)."""
    ukuran = os.path.getsize(path)
    tipe = mimetypes.guess_type(path.name)[0] or 'video/mp4'
    header_range = request.headers.get('Range', '').strip()
    if not header_range:
        resp = FileResponse(open(path, 'rb'), content_type=tipe)
        resp['Accept-Ranges'] = 'bytes'
        return _header_privat(resp, True)

    m = POLA_RANGE.match(header_range)
    if not m or (not m.group(1) and not m.group(2)) or ukuran == 0:
        return _range_tidak_sah(ukuran)
    if m.group(1):
        awal = int(m.group(1))
        akhir = min(int(m.group(2)), ukuran - 1) if m.group(2) else ukuran - 1
    else:  # bytes=-N: N byte terakhir
        awal = max(ukuran - int(m.group(2)), 0)
        akhir = ukuran - 1
    if awal >= ukuran or akhir < awal:
        return _range_tidak_sah(ukuran)

    panjang = akhir - awal + 1
    resp = StreamingHttpResponse(_baca_rentang(path, awal, panjang), status=206, content_type=tipe)
    resp['Content-Range'] = f'bytes {awal}-{akhir}/{ukuran}'
    resp['Content-Length'] = str(panjang)
    resp['Accept-Ranges'] = 'bytes'
    return _header_privat(resp, True)


def _range_tidak_sah(ukuran):
    resp = HttpResponse(status=416)
    resp['Content-Range'] = f'bytes */{ukuran}'
    return _header_privat(resp, True)
