"""Endpoint API dashboard (S05-W11-T07).

Publik (tanpa akun, hanya-baca): snapshot kamera yang diizinkan dan ringkasan kondisi.
Instansi (login petugas): pengukuran resmi, frame resmi, snapshot semua kamera, rekaman MP4.
Izin diperiksa di server untuk setiap API dan berkas media, bukan hanya di tampilan.
"""
import json
import secrets
import time
from functools import wraps
from datetime import datetime

from django.conf import settings
from django.db.models import Q
from django.contrib.auth import authenticate, login, logout
from django.http import Http404, JsonResponse
from django.middleware.csrf import get_token
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from . import media, sumber
from .models import Siklus

# --- utilitas ---------------------------------------------------------------


def _json(data, status=200, privat=False):
    resp = JsonResponse(data, status=status, json_dumps_params={'ensure_ascii': False})
    resp['Cache-Control'] = 'private, no-store' if privat else 'no-store'
    return resp


def _galat(kode, status, privat=False):
    return _json({'ok': False, 'error': kode}, status=status, privat=privat)


def _cfg():
    return settings.DASHBOARD


def _kamera():
    return {k['camera_id']: k for k in _cfg()['kamera']}


def _kamera_atau_404(camera_id, publik=False):
    kam = _kamera().get(camera_id)
    if kam is None or (publik and not kam.get('snapshot_publik')):
        raise Http404
    return kam


def ambil_sumber():
    """Titik ganti untuk uji (unittest.mock.patch)."""
    return sumber.buat_sumber()


def adalah_petugas(user):
    return bool(user.is_authenticated and user.is_active and
                (user.is_superuser or user.groups.filter(name=_cfg()['grup_petugas']).exists()))


def butuh_petugas(view):
    @wraps(view)
    def bungkus(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return _galat('login_diperlukan', 401, privat=True)
        if not adalah_petugas(request.user):
            return _galat('bukan_petugas', 403, privat=True)
        return view(request, *args, **kwargs)
    return bungkus


def _info_snapshot(camera_id, url_name):
    info = media.info_berkas(media.path_snapshot(camera_id))
    if info is None:
        return {'tersedia': False, 'status_sumber': 'tidak_tersedia', 'waktu': None, 'url': None}
    metadata = media.metadata_snapshot(camera_id) or {}
    waktu = info['diubah_epoch']
    try:
        diterima = datetime.fromisoformat(metadata.get('frame_received_ts'))
        if diterima.utcoffset() is not None:
            waktu = min(waktu, diterima.timestamp())
    except (ValueError, TypeError, OverflowError, OSError):
        pass
    umur = time.time() - waktu
    segar_detik = float(_cfg().get('snapshot_segar_detik', 120))
    koneksi = metadata.get('available')
    segar = koneksi is not False and umur <= segar_detik
    return {
        'tersedia': True,
        'status_sumber': 'aktif' if segar else 'terlambat',
        'waktu': media.iso_waktu(waktu),
        'umur_detik': round(max(umur, 0), 1),
        'segar_detik': segar_detik,
        'sumber_tersedia': koneksi,
        'url': reverse(url_name, args=[camera_id]),
    }


def _kondisi(detail):
    if detail is None:
        return 'data_belum_tersedia'
    if detail.get('measurement_valid') is False:
        return 'pengukuran_gagal'
    if detail.get('measurement_valid') is True:
        return 'data_tersedia'
    return 'data_belum_tersedia'


def _detail_per_kamera(src, kamera_ids):
    indeks, galat_indeks = src.indeks_terbaru()
    hasil = {}
    for cam in kamera_ids:
        entri = indeks.get(cam)
        if entri is None:
            hasil[cam] = (None, galat_indeks or 'belum_ada_pengukuran')
            continue
        hasil[cam] = src.detail(entri['measurement_id'], cam)
    return hasil, galat_indeks


def _dengan_frame(detail):
    if detail is None:
        return None
    detail = dict(detail)
    cam, fid = detail.get('camera_id'), detail.get('frame_id')
    ada = bool(cam and fid and cam in _kamera() and media.path_frame(cam, fid))
    detail['frame'] = {
        'tersedia': ada,
        'url': reverse('instansi-frame', args=[cam, fid]) if ada else None,
    }
    if cam in _kamera() and fid and not detail.get('preview_only'):
        if media.path_frame_asli(cam, fid):
            detail['frame']['asli_url'] = reverse('instansi-frame-asli', args=[cam, fid])
        if media.path_deteksi(cam, fid):
            detail['frame']['deteksi_url'] = reverse('instansi-frame-deteksi', args=[cam, fid])
    return detail


@csrf_exempt
@require_POST
def media_upload(request, jenis, camera_id, nama):
    """Endpoint upload internal; wajib token rahasia dan nama/path media tervalidasi."""
    token = getattr(settings, "DASHBOARD_MEDIA_UPLOAD_TOKEN", "")
    supplied = request.headers.get("X-Upload-Token", "")
    if not token:
        return _galat("upload_media_belum_dikonfigurasi", 503, privat=True)
    if not supplied or not secrets.compare_digest(supplied.encode('utf-8'), token.encode('utf-8')):
        return _galat("token_upload_tidak_valid", 403, privat=True)
    _kamera_atau_404(camera_id)

    tipe_diharapkan = {
        ("snapshot", "terbaru.jpg"): "image/jpeg",
        ("snapshot", "status.json"): "application/json",
        ("rekaman", nama): "video/mp4",
        ("frame", nama): "image/jpeg",
        ("frame-replay", nama): "image/jpeg",
        ("frame-asli", nama): "image/png",
        ("frame-deteksi", nama): "application/json",
    }
    tipe = tipe_diharapkan.get((jenis, nama))
    if tipe is None or request.headers.get("Content-Type", "").split(";", 1)[0].lower() != tipe:
        return _galat("jenis_media_tidak_sah", 400, privat=True)

    try:
        ukuran = int(request.META.get("CONTENT_LENGTH", "0"))
    except (TypeError, ValueError):
        ukuran = 0
    batas = int(getattr(settings, "DASHBOARD_MEDIA_UPLOAD_MAX_BYTES", 2 * 1024**3))
    if ukuran <= 0:
        return _galat("content_length_wajib", 411, privat=True)
    if ukuran > batas:
        return _galat("berkas_terlalu_besar", 413, privat=True)

    try:
        hasil = media.simpan_upload(
            jenis, camera_id, nama, request, max_bytes=batas, expected_bytes=ukuran
        )
    except ValueError:
        return _galat("upload_gagal", 400, privat=True)
    except OSError:
        return _galat("penyimpanan_media_tidak_tersedia", 503, privat=True)
    return _json({"ok": True, "media": hasil}, privat=True)


@require_GET
@butuh_petugas
def instansi_frame_asli(request, camera_id, frame_id):
    _kamera_atau_404(camera_id)
    path = media.path_frame_asli(camera_id, frame_id)
    if path is None:
        raise Http404
    return media.respons_gambar(path, privat=True)


@require_GET
@butuh_petugas
def instansi_frame_deteksi(request, camera_id, frame_id):
    _kamera_atau_404(camera_id)
    data = media.baca_deteksi(camera_id, frame_id)
    if data is None:
        raise Http404
    return _json({**data, 'ok': True}, privat=True)


def _respons_status_lampu(publik):
    try:
        data = ambil_sumber().status_lampu(
            _cfg().get('controller_id', 'esp32-01'), dengan_yolo=not publik,
        )
    except sumber.SumberTidakTerjangkau:
        return _galat('status_lampu_tidak_terjangkau', 503, privat=not publik)

    if publik:
        fase_publik = {k['phase'] for k in _cfg()['kamera'] if k.get('snapshot_publik')}
        kunci_publik = ('phase', 'lamp_state', 'mode', 'waktu', 'applied_green_s',
                       'berlaku_ms', 'lampu_berlaku_ms')
        aktif = data['aktif']
        data = {
            'aktif': ({k: aktif[k] for k in kunci_publik if k in aktif}
                      if aktif and (aktif['phase'] in fase_publik or aktif['phase'] is None) else None),
            'terakhir_diterima': data.get('terakhir_diterima') if aktif and (aktif['phase'] in fase_publik or aktif['phase'] is None) else None,
            'terakhir': {fase: {k: status[k] for k in kunci_publik if k in status}
                         for fase, status in data['terakhir'].items() if fase in fase_publik},
        }

    return _json({'ok': True, **data}, privat=not publik)


@require_GET
def publik_status_lampu(request):
    return _respons_status_lampu(publik=True)


@require_GET
@butuh_petugas
def instansi_status_lampu(request):
    return _respons_status_lampu(publik=False)


# --- publik ------------------------------------------------------------------


@require_GET
def publik_kamera(request):
    kamera = [k for k in _cfg()['kamera'] if k.get('snapshot_publik')]
    detail, _ = _detail_per_kamera(ambil_sumber(), [k['camera_id'] for k in kamera])
    data = []
    for k in kamera:
        d, _sumber = detail[k['camera_id']]
        if (d or {}).get('preview_only'):
            d = None  # Preview durasi tidak dipublikasikan sebagai pengukuran resmi.
        plan = (d or {}).get('plan') if (d or {}).get('plan_available') else None
        data.append({
            'camera_id': k['camera_id'],
            'phase': k['phase'],
            'nama': k['nama'],
            'arah': k.get('arah'),
            'snapshot': _info_snapshot(k['camera_id'], 'publik-snapshot'),
            # Ringkasan yang diizinkan untuk umum: tanpa ID internal, frame resmi, atau angka mentah.
            'ringkasan': {
                'kondisi': _kondisi(d),
                'waktu_pengukuran': (d or {}).get('measured_at'),
                'kategori': plan.get('category') if plan else None,
                'rekomendasi_hijau_s': plan.get('green_s') if plan else None,
                'status_rencana': 'tersedia' if plan else 'belum_tersedia',
            },
        })
    return _json({'ok': True, 'versi_konfigurasi': _cfg().get('versi'), 'kamera': data})


@require_GET
def publik_snapshot(request, camera_id):
    _kamera_atau_404(camera_id, publik=True)
    path = media.path_snapshot(camera_id)
    if path is None:
        raise Http404
    return media.respons_gambar(path, privat=False)


# --- autentikasi -------------------------------------------------------------


@require_GET
@ensure_csrf_cookie
def auth_csrf(request):
    return _json({'ok': True, 'csrf_token': get_token(request)}, privat=True)


def _info_pengguna(user):
    if not user.is_authenticated:
        return {'login': False, 'petugas': False, 'username': None}
    return {'login': True, 'petugas': adalah_petugas(user), 'username': user.get_username()}


@require_POST
def auth_login(request):
    try:
        body = json.loads(request.body or b'{}')
    except (ValueError, UnicodeDecodeError):
        return _galat('json_tidak_sah', 400, privat=True)
    if not isinstance(body, dict):
        return _galat('json_tidak_sah', 400, privat=True)
    username, password = body.get('username'), body.get('password')
    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        return _galat('username_dan_password_wajib', 400, privat=True)
    user = authenticate(request, username=username, password=password)
    if user is None:
        return _galat('login_gagal', 401, privat=True)
    login(request, user)
    return _json({'ok': True, **_info_pengguna(user)}, privat=True)


@require_POST
def auth_logout(request):
    logout(request)
    return _json({'ok': True, **_info_pengguna(request.user)}, privat=True)


@require_GET
def auth_saya(request):
    return _json({'ok': True, **_info_pengguna(request.user)}, privat=True)


@require_GET
@butuh_petugas
def instansi_siklus(request):
    try:
        batas = int(request.GET.get('limit', '30'))
        sebelum = int(request.GET['before']) if 'before' in request.GET else None
    except (ValueError, TypeError):
        return _galat('paginasi_tidak_sah', 400, privat=True)
    if not 1 <= batas <= 100 or (sebelum is not None and not 1 <= sebelum <= 2**63 - 1):
        return _galat('paginasi_tidak_sah', 400, privat=True)

    records = Siklus.objects.filter(controller_id=_cfg().get('controller_id', 'esp32-01'))
    if sebelum is not None:
        anchor = records.filter(pk=sebelum).first()
        if anchor is None:
            return _galat('paginasi_tidak_sah', 400, privat=True)
        records = records.filter(Q(selesai__lt=anchor.selesai) | Q(selesai=anchor.selesai, pk__lt=anchor.pk))
    page = list(records.order_by('-selesai', '-pk')[:batas + 1])
    hasil = []
    for item in page[:batas]:
        hitungan = [fase['vehicle_count'] for fase in item.fase.values() if fase['vehicle_count'] is not None]
        hasil.append({
            'id': item.pk, 'session_id': item.session_id, 'controller_id': item.controller_id,
            'turn_id_awal': item.turn_id_awal, 'mulai': item.mulai, 'selesai': item.selesai,
            'durasi_ms': item.durasi_ms, 'fase': item.fase,
            'total_terukur': sum(hitungan) if hitungan else None, 'lajur_terukur': len(hitungan),
        })
    return _json({'ok': True, 'siklus': hasil, 'before': page[batas - 1].pk if len(page) > batas else None},
                 privat=True)


# --- instansi ----------------------------------------------------------------


@require_GET
@butuh_petugas
def instansi_kamera(request):
    kamera = _cfg()['kamera']
    detail, galat_indeks = _detail_per_kamera(ambil_sumber(), [k['camera_id'] for k in kamera])
    data = []
    for k in kamera:
        d, sumber_detail = detail[k['camera_id']]
        data.append({
            'camera_id': k['camera_id'],
            'phase': k['phase'],
            'nama': k['nama'],
            'arah': k.get('arah'),
            'snapshot_publik': bool(k.get('snapshot_publik')),
            'snapshot': _info_snapshot(k['camera_id'], 'instansi-snapshot'),
            'sumber_detail': sumber_detail,
            'pengukuran': _dengan_frame(d),
        })
    return _json({'ok': True, 'galat_indeks': galat_indeks, 'kamera': data}, privat=True)


@require_GET
@butuh_petugas
def instansi_pengukuran(request, measurement_id):
    if not sumber.id_sah(measurement_id):
        return _galat('measurement_id_tidak_sah', 400, privat=True)
    camera_id = request.GET.get('camera_id')
    if camera_id is not None and camera_id not in _kamera():
        return _galat('camera_id_tidak_dikenal', 400, privat=True)
    d, sumber_detail = ambil_sumber().detail(measurement_id, camera_id)
    if d is None:
        status = 503 if sumber_detail == 'tidak_terjangkau' else 404
        return _json({'ok': False, 'error': sumber_detail, 'measurement_id': measurement_id},
                     status=status, privat=True)
    return _json({'ok': True, 'sumber_detail': sumber_detail, 'pengukuran': _dengan_frame(d)}, privat=True)


@require_GET
@butuh_petugas
def instansi_snapshot(request, camera_id):
    _kamera_atau_404(camera_id)
    path = media.path_snapshot(camera_id)
    if path is None:
        raise Http404
    return media.respons_gambar(path, privat=True)


@require_GET
@butuh_petugas
def instansi_frame(request, camera_id, frame_id):
    _kamera_atau_404(camera_id)
    path = media.path_frame(camera_id, frame_id)
    if path is None:
        raise Http404
    return media.respons_gambar(path, privat=True)


@require_GET
@butuh_petugas
def instansi_rekaman(request):
    data = []
    for k in _cfg()['kamera']:
        for r in media.daftar_rekaman(k['camera_id']):
            r['camera_id'] = k['camera_id']
            r['url'] = reverse('instansi-rekaman-berkas', args=[k['camera_id'], r['nama']])
            data.append(r)
    return _json({'ok': True, 'rekaman': data}, privat=True)


@require_GET
@butuh_petugas
def instansi_rekaman_berkas(request, camera_id, nama):
    _kamera_atau_404(camera_id)
    path = media.path_rekaman(camera_id, nama)
    if path is None:
        raise Http404
    return media.respons_video(request, path)
