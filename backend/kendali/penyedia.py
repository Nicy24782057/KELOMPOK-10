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
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from .kontrak import FASE, waktu_iso

log = logging.getLogger('kendali.penyedia')
INTERVAL_SNAPSHOT_S = 1.0
INTERVAL_SNAPSHOT_REPLAY_S = 5.0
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
                snapshot_berikutnya = sekarang + (
                    INTERVAL_SNAPSHOT_REPLAY_S if pembaca.replay else INTERVAL_SNAPSHOT_S)
                status_sebelumnya = status
            if status != 'ok':
                berhenti.wait(0.5)
    finally:
        pembaca.tutup()
        _status_tidak_tersedia(media, pembaca.camera_id, 'source_stopped')


def _putar_pembaca_replay(pembaca, berhenti, *, media, kamera, detektor, frame_stride=6):
    """Putar MP4 lokal, deteksi sampel frame, perbarui snapshot, dan rekam MP4 anotasi."""
    from ai.estimasi_kepadatan import hitung_kepadatan
    from ai.media_cctv import gambar_deteksi
    from ai.penghitungan_roi import hitung_roi

    writer = None
    nomor_frame = 0
    snapshot_berikutnya = 0.0
    alasan_akhir = "source_stopped"
    try:
        try:
            writer = media.buka_penulis_rekaman(
                pembaca.camera_id,
                pembaca.replay_fps / frame_stride,
                tuple(kamera["expected_size"]),
            )
            log.info(
                "Replay %s aktif: %.2f FPS sumber, stride=%s, output=%.2f FPS, codec=%s, file=%s",
                pembaca.camera_id, pembaca.replay_fps, frame_stride,
                pembaca.replay_fps / frame_stride, writer.codec, writer.nama,
            )
        except Exception:
            log.exception("Writer MP4 gagal untuk %s; snapshot tetap diproses.",
                          pembaca.camera_id)

        while not berhenti.is_set():
            try:
                status = pembaca.perbarui()
            except Exception:
                log.exception("Pembaca replay %s gagal.", pembaca.camera_id)
                status = "error"

            if status == "video_selesai":
                alasan_akhir = "video_selesai"
                log.info("Replay video %s selesai.", pembaca.camera_id)
                break
            if status != "ok":
                if status == "dimensi_frame_berubah":
                    log.error("Dimensi frame replay berubah untuk %s.", pembaca.camera_id)
                    alasan_akhir = status
                    break
                berhenti.wait(0.1)
                continue

            nomor_frame = pembaca.replay_frame_index
            if nomor_frame % frame_stride:
                continue

            frame, alasan = pembaca.snapshot(
                kamera.get("max_frame_age_ms", 1000),
                age_basis=kamera.get("age_basis", "server_buffer_residence"),
            )
            if frame is None:
                log.warning("Frame replay %s tidak dapat dipakai: %s",
                            pembaca.camera_id, alasan)
                continue

            try:
                deteksi = detektor.deteksi(frame.image)
                hitungan, diperiksa = hitung_roi(deteksi, kamera["roi"])
                kepadatan, alasan_kepadatan = hitung_kepadatan(
                    sum(hitungan.values()), kamera["length_m"], kamera["lanes"]
                )
                if alasan_kepadatan:
                    raise ValueError(alasan_kepadatan)
                anotasi = gambar_deteksi(
                    frame.image, kamera, hitungan, kepadatan, diperiksa,
                    tampilkan_semua=True,
                )
            except Exception:
                log.exception("Deteksi replay gagal pada %s frame %s.",
                              pembaca.camera_id, nomor_frame)
                continue

            if writer is not None:
                try:
                    writer.tulis(anotasi)
                except Exception:
                    log.exception("Penulisan video replay gagal untuk %s.",
                                  pembaca.camera_id)
                    writer.tutup()
                    writer = None

            sekarang = monotonic()
            if sekarang >= snapshot_berikutnya:
                try:
                    media.simpan_snapshot(replace(frame, image=anotasi))
                except (OSError, ValueError):
                    log.exception("Gagal memperbarui snapshot hasil YOLO %s.",
                                  pembaca.camera_id)
                snapshot_berikutnya = sekarang + INTERVAL_SNAPSHOT_S
    finally:
        if writer is not None:
            try:
                path_video = writer.tutup()
                if path_video:
                    log.info("Video hasil YOLO tersimpan: %s", path_video)
            except Exception:
                log.exception("Gagal menyelesaikan video hasil YOLO %s.",
                              pembaca.camera_id)
        pembaca.tutup()
        _status_tidak_tersedia(media, pembaca.camera_id, alasan_akhir)


class PenyediaAI:
    """Membungkus ai.pengukuran.PengukuranAI beserta pekerja CCTV per kamera."""

    def __init__(self, pengukuran, pembaca, berhenti, pekerja, *, pencatat_waktu=None,
                 media=None, sinkronisasi_replay=None, arsip_pengukuran=None):
        self._pengukuran = pengukuran
        self._pembaca = pembaca
        self._berhenti = berhenti
        self._pekerja = pekerja
        self._pencatat_waktu = pencatat_waktu
        self._media = media
        self._arsip_pengukuran = arsip_pengukuran
        self._sinkronisasi_replay = sinkronisasi_replay

    def ukur(self, *, phase):
        if self._pencatat_waktu is None:
            hasil = self._pengukuran.ukur(phase=phase)
        else:
            waktu = {}
            hasil = self._pengukuran.ukur(phase=phase, waktu=waktu)
            try:
                self._pencatat_waktu.catat(hasil, waktu)
            except OSError:
                log.exception("Gagal menulis waktu AI untuk pengukuran %s.", hasil["measurement_id"])
        if self._sinkronisasi_replay is not None:
            self._sinkronisasi_replay.catat_pengukuran(hasil)
        return hasil

    def tutup(self):
        self._berhenti.set()
        if self._sinkronisasi_replay is not None:
            self._sinkronisasi_replay.tutup()
        for pekerja in self._pekerja:
            # Worker replay menutup MP4 dan menyelesaikan upload sebelum keluar.
            pekerja.join()
        if self._arsip_pengukuran is not None:
            self._arsip_pengukuran.tutup()
        if self._media is not None:
            self._media.tutup()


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
    """Muat YOLO sekali; pilih CCTV live atau MP4 lokal dari variabel lingkungan."""
    from ai.cctv_reader import PembacaCCTV
    from ai.deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
    from ai.media_cctv import PekerjaArsipPengukuran, PenyimpananMediaCCTV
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
                                      conf=cfg_ai.get('conf', 0.25),
                                      agnostic_nms=cfg_ai.get('agnostic_nms', True))
    detektor = DetektorKendaraan(_env_wajib(cfg_ai['weights_env']), pengaturan,
                                 expected_sha256=_env_wajib(cfg_ai['weights_sha256_env']))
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
    replay_mode = os.environ.get("SMARTTRAFFIC_VIDEO_MODE", "").strip().lower() in ("1", "true", "yes", "ya")
    uploader = None
    uploader_replay = None
    upload_url = os.environ.get("SMARTTRAFFIC_MEDIA_UPLOAD_URL")
    upload_token = os.environ.get("SMARTTRAFFIC_MEDIA_UPLOAD_TOKEN")
    if upload_url and upload_token:
        from ai.media_sync import PengunggahMediaHTTP, PengunggahReplayTerbaru
        uploader = PengunggahMediaHTTP(upload_url, upload_token)
        if replay_mode:
            uploader = PengunggahReplayTerbaru(uploader)
            uploader_replay = PengunggahMediaHTTP(upload_url, upload_token)
        log.info("Sinkronisasi snapshot dan rekaman ke dashboard VPS aktif.")
    elif upload_url or upload_token:
        log.warning("Upload media tidak aktif: URL dan token harus sama-sama tersedia.")

    root_media = _root_media()
    if replay_mode:
        root_media = ROOT_REPO / (os.environ.get("DASHBOARD_MEDIA_ROOT") or
                                  "data/outputs/lokal/replay-runtime/media")
    media = PenyimpananMediaCCTV(root_media, uploader=uploader, replay_ringan=replay_mode)
    kamera_lokal = {kam['camera_id']: kam for kam in kamera['cameras'].values()}

    berhenti = threading.Event()
    pembaca, pekerja, sumber_replay = {}, [], {}
    for camera_id in kamera_lokal:
        _status_tidak_tersedia(media, camera_id, 'source_starting')
    try:
        for camera_id, kam in kamera_lokal.items():
            source = _env_wajib(kam['source_env'])
            if replay_mode:
                if not Path(source).is_file():
                    raise FileNotFoundError(f"Video replay {camera_id} tidak ditemukan: {source}")
                sumber_replay[camera_id] = source
            pembaca[camera_id] = PembacaCCTV.buka(
                camera_id, source, kam['expected_size'],
                open_timeout_ms=15000, read_timeout_ms=15000,
                replay=replay_mode, replay_loop=replay_mode,
            )
    except Exception:
        for p in pembaca.values():
            p.tutup()
        for camera_id in kamera_lokal:
            _status_tidak_tersedia(media, camera_id, 'source_startup_failed')
        media.tutup()
        if uploader_replay is not None:
            uploader_replay.tutup()
        raise

    arsip_pengukuran = None if replay_mode else PekerjaArsipPengukuran(media)
    pengukuran = PengukuranAI(kamera, pembaca, detektor, model_version=model_version,
                              inference_version=cfg_ai['inference_version'],
                              media=arsip_pengukuran or media)
    for camera_id, p in pembaca.items():
        # Replay ringan juga memakai buffer terbaru; inferensi hanya saat ukur().
        target = _putar_pembaca
        kwargs = {'media': media, 'kamera': kamera_lokal[camera_id]}
        t = threading.Thread(
            target=target, args=(p, berhenti), kwargs=kwargs,
            daemon=True, name=f'cctv-{p.camera_id}',
        )
        t.start()
        pekerja.append(t)
    sinkronisasi_replay = None
    if replay_mode:
        from .replay_sync import SinkronisasiReplay
        sinkronisasi_replay = SinkronisasiReplay(root_media, pembaca, sumber_replay, uploader_replay)
        log.warning(
            "MODE VIDEO REPLAY RINGAN AKTIF: loop MP4, snapshot 5 detik, JPEG YOLO terbatas tanpa MP4 anotasi. "
            "Pengukuran untuk ESP32 tetap memakai frame terbaru dari replay."
        )
    return PenyediaAI(pengukuran, pembaca, berhenti, pekerja,
                      pencatat_waktu=pencatat, media=media,
                      sinkronisasi_replay=sinkronisasi_replay, arsip_pengukuran=arsip_pengukuran)
