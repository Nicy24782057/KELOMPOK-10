"""Penyedia pengukuran untuk koordinator: AI langsung (CCTV + YOLO) atau replay berkas.

Keduanya menyediakan `ukur(phase=...)` yang mengembalikan dict berformat keluaran
`ai.pengukuran.PengukuranAI.ukur`.
"""
import copy
import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from .kontrak import FASE, waktu_iso

log = logging.getLogger('kendali.penyedia')
INTERVAL_SNAPSHOT_S = 1.0
ROOT_REPO = Path(__file__).resolve().parents[2]


def _env_wajib(nama):
    nilai = os.environ.get(nama)
    if not nilai:
        raise ValueError(f'Variabel lingkungan {nama} belum diisi.')
    return nilai


class PenyediaReplay:
    """Pengukuran dari berkas JSON per fase, untuk uji integrasi tanpa CCTV/YOLO.

    Hasilnya bukan pengukuran lalu lintas aktual. Berkas wajib menandai dirinya
    dengan `replay_only: true` dan `model_version` yang jelas menyebut replay.
    """

    def __init__(self, path):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if data.get('replay_only') is not True:
            raise ValueError('Berkas replay wajib memuat "replay_only": true.')
        fase = data.get('phases', {})
        if set(fase) - set(FASE) or not fase:
            raise ValueError('Berkas replay perlu memetakan fase A/B/C.')
        self.path = Path(path)
        self._data = fase

    def ukur(self, *, phase):
        if phase not in self._data:
            raise ValueError(f'Fase {phase} tidak ada di berkas replay.')
        hasil = copy.deepcopy(self._data[phase])
        hasil['measurement_id'] = uuid.uuid4().hex
        hasil['frame_selected_ts'] = waktu_iso(datetime.now(timezone.utc))
        return hasil


def _status_tidak_tersedia(media, camera_id, alasan):
    if media is None:
        return
    try:
        media.tandai_snapshot_tidak_tersedia(camera_id, alasan)
    except (OSError, ValueError):
        log.exception('Gagal menulis status snapshot %s.', camera_id)


def _terbitkan_snapshot(media, pembaca, kamera, status):
    try:
        if status == 'ok':
            frame, status = pembaca.snapshot(kamera.get('max_frame_age_ms'),
                                             age_basis=kamera.get('age_basis'))
            if frame is not None:
                media.simpan_snapshot(frame)
                return
        media.tandai_snapshot_tidak_tersedia(pembaca.camera_id, status)
    except (OSError, ValueError):
        log.exception('Gagal memperbarui media snapshot %s.', pembaca.camera_id)
        _status_tidak_tersedia(media, pembaca.camera_id, 'snapshot_unavailable')


def _putar_pembaca(pembaca, berhenti, *, media=None, kamera=None):
    """Isi buffer dan terbitkan snapshot tampilan pada interval terpisah."""
    snapshot_berikutnya = 0.0
    status_sebelumnya = None
    try:
        while not berhenti.is_set():
            try:
                status = pembaca.perbarui()
            except Exception:
                log.exception('Pembaca %s gagal.', pembaca.camera_id)
                status = 'error'
            sekarang = monotonic()
            if media is not None and (status != status_sebelumnya or sekarang >= snapshot_berikutnya):
                _terbitkan_snapshot(media, pembaca, kamera, status)
                snapshot_berikutnya = sekarang + INTERVAL_SNAPSHOT_S
                status_sebelumnya = status
            if status != 'ok':
                berhenti.wait(0.5)
    finally:
        pembaca.tutup()
        _status_tidak_tersedia(media, pembaca.camera_id, 'source_stopped')


class PenyediaAI:
    """Membungkus ai.pengukuran.PengukuranAI beserta pekerja CCTV per kamera."""

    def __init__(self, pengukuran, pembaca, berhenti, pekerja, *, pencatat_waktu=None):
        self._pengukuran = pengukuran
        self._pembaca = pembaca
        self._berhenti = berhenti
        self._pekerja = pekerja
        self._pencatat_waktu = pencatat_waktu

    def ukur(self, *, phase):
        if self._pencatat_waktu is None:
            return self._pengukuran.ukur(phase=phase)
        waktu = {}
        hasil = self._pengukuran.ukur(phase=phase, waktu=waktu)
        try:
            self._pencatat_waktu.catat(hasil, waktu)
        except OSError:
            log.exception("Gagal menulis waktu AI untuk pengukuran %s.", hasil["measurement_id"])
        return hasil

    def tutup(self):
        self._berhenti.set()
        for pekerja in self._pekerja:
            pekerja.join(timeout=5)
            if pekerja.is_alive():
                log.warning('Pekerja %s belum berhenti.', pekerja.name)


def baca_konfigurasi_kamera(path):
    from ai.hitung_snapshot import baca_konfigurasi
    return baca_konfigurasi(path)


def _root_media():
    root = os.environ.get("DASHBOARD_MEDIA_ROOT")
    if not root:
        config = ROOT_REPO / (os.environ.get("DASHBOARD_CONFIG") or "configs/dashboard.json")
        try:
            root = json.loads(config.read_text(encoding="utf-8")).get("media_root")
        except FileNotFoundError:
            root = None
    return ROOT_REPO / (root or "data/media")


def buat_penyedia_ai(cfg_ai, kamera):
    """Muat detektor sekali dan buka seluruh sumber CCTV dari variabel lingkungan."""
    from ai.cctv_reader import PembacaCCTV
    from ai.deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
    from ai.media_cctv import PenyimpananMediaCCTV
    from ai.pengukuran import PengukuranAI
    from ai.waktu_pengukuran import PencatatWaktuAI

    pencatat = None
    if os.environ.get("WAKTU_AI_CSV"):
        pencatat = PencatatWaktuAI(
            os.environ["WAKTU_AI_CSV"], run_id=_env_wajib("WAKTU_AI_RUN_ID"),
            mode_uji=_env_wajib("WAKTU_AI_MODE"),
        )
    pengaturan = KonfigurasiInferensi(device=cfg_ai.get('device', 'cpu'),
                                      imgsz=cfg_ai.get('imgsz', 1280),
                                      agnostic_nms=cfg_ai.get('agnostic_nms', True))
    detektor = DetektorKendaraan(_env_wajib(cfg_ai['weights_env']), pengaturan,
                                 expected_sha256=_env_wajib(cfg_ai['weights_sha256_env']))
    # WARMUP_YOLO_GPU_LOKAL
    if pengaturan.device != 'cpu':
        import numpy as np
        import time
        log.info('Warm-up YOLO GPU dimulai...')
        for h, w in [(720, 1280), (1080, 1920)]:
            frame_uji = np.zeros((h, w, 3), dtype=np.uint8)
            start = time.perf_counter()
            detektor.deteksi(frame_uji)
            elapsed = (time.perf_counter() - start) * 1000
            log.info('Warm-up %sx%s: %.2f ms', w, h, elapsed)
        log.info('Warm-up YOLO GPU selesai.')

    model_version = cfg_ai.get('model_version') or f'yolo-sha256-{detektor.weights_sha256[:12]}'
    media = PenyimpananMediaCCTV(_root_media())
    kamera_lokal = {kam['camera_id']: kam for kam in kamera['cameras'].values()}
    berhenti = threading.Event()
    pembaca, pekerja = {}, []
    pengukuran = PengukuranAI(kamera, pembaca, detektor, model_version=model_version,
                              inference_version=cfg_ai['inference_version'], media=media)
    for camera_id in kamera_lokal:
        _status_tidak_tersedia(media, camera_id, 'source_starting')
    try:
        for camera_id, kam in kamera_lokal.items():
            pembaca[camera_id] = PembacaCCTV.buka(
                camera_id, _env_wajib(kam['source_env']), kam['expected_size'], open_timeout_ms=15000, read_timeout_ms=15000)
    except Exception:
        for p in pembaca.values():
            p.tutup()
        for camera_id in kamera_lokal:
            _status_tidak_tersedia(media, camera_id, 'source_startup_failed')
        raise
    for camera_id, p in pembaca.items():
        t = threading.Thread(target=_putar_pembaca, args=(p, berhenti),
                             kwargs={'media': media, 'kamera': kamera_lokal[camera_id]},
                             daemon=True, name=f'cctv-{p.camera_id}')
        t.start()
        pekerja.append(t)
    return PenyediaAI(pengukuran, pembaca, berhenti, pekerja, pencatat_waktu=pencatat)
