"""Antarmuka internal pengukuran AI untuk backend."""

import logging
from datetime import datetime, timezone
from threading import Lock
from time import perf_counter_ns
from uuid import uuid4

from .estimasi_kepadatan import hitung_kepadatan
from .penghitungan_roi import alasan_geometri_tidak_sah, hitung_roi, validasi_roi
from .waktu_pengukuran import ms_sejak, ukur_ms


log = logging.getLogger(__name__)


_ALASAN_FRAME = {
    "gagal_membaca_atau_mendekode": "decode_failed",
    "dimensi_frame_berubah": "frame_dimension_mismatch",
    "umur_frame_di_luar_batas": "frame_stale",
    "video_selesai": "video_selesai",
}


class PengukuranAI:
    """Pakai kembali detektor dan pembaca berbuffer yang dikelola pemanggil.

    `pembaca` dipetakan menurut camera_id. Worker CCTV mengisi buffer melalui
    perbarui(). Backend memanggil ukur(phase="B") atau ukur(camera_id="cctv-B")
    dan dapat menambahkan metadata sesi saat memublikasikan hasil.
    """

    def __init__(self, konfigurasi, pembaca, detektor, *, model_version, inference_version, media=None):
        if not all(isinstance(v, str) and v.strip() for v in (model_version, inference_version)):
            raise ValueError("Versi model dan inferensi perlu diisi.")
        self._konfigurasi = konfigurasi
        self._kamera = konfigurasi["cameras"]
        self._fase_per_kamera = {
            kamera["camera_id"]: phase for phase, kamera in self._kamera.items()
        }
        if len(self._fase_per_kamera) != len(self._kamera):
            raise ValueError("Identitas kamera harus unik.")
        self._pembaca = pembaca
        self._detektor = detektor
        self._model_version = model_version
        self._inference_version = inference_version
        self._kunci_inferensi = Lock()
        self._media = media

    def ukur(self, *, phase=None, camera_id=None, waktu=None):
        """Ambil satu frame. Jika disediakan, waktu menampung durasi tiap tahap."""
        arsip = {} if self._media is not None else None
        with ukur_ms(waktu, "total_ai_ms"):
            hasil = self._ukur(phase=phase, camera_id=camera_id, waktu=waktu, arsip=arsip)
        if arsip:
            try:
                self._media.simpan_frame_pengukuran(**arsip)
            except (OSError, ValueError):
                log.exception("Gagal menyimpan frame pengukuran %s/%s.",
                              hasil["camera_id"], hasil["frame_id"])
        return hasil

    def _ukur(self, *, phase, camera_id, waktu, arsip):
        if (phase is None) == (camera_id is None):
            raise ValueError("Tentukan tepat satu dari phase atau camera_id.")
        if phase is None and isinstance(camera_id, str):
            phase = self._fase_per_kamera.get(camera_id)
        if not isinstance(phase, str) or phase not in self._kamera or phase not in ("A", "B", "C"):
            raise ValueError("Fase atau kamera tidak dikenal.")
        kamera = self._kamera[phase]
        camera_id = kamera["camera_id"]
        config_version = self._konfigurasi.get("config_version")
        if not isinstance(config_version, str) or not config_version.strip():
            config_version = None
        hasil = {
            "measurement_id": uuid4().hex,
            "camera_id": camera_id,
            "phase": phase,
            "frame_id": None,
            "valid": False,
            "reason": "invalid_camera_config",
            "vehicle_count": None,
            "class_counts": None,
            "density_k": None,
            "density_unit": "kendaraan/km/lajur",
            "length_m": None,
            "lanes": None,
            "frame_source_ts": None,
            "frame_received_ts": None,
            "frame_selected_ts": None,
            "frame_age_basis": None,
            "frame_age_ms": None,
            "source_age_known": False,
            "config_version": config_version,
            "model_version": self._model_version,
            "inference_version": self._inference_version,
        }
        panjang, lajur = kamera.get("length_m"), kamera.get("lanes")
        age_basis = kamera.get("age_basis")
        max_age_ms = kamera.get("max_frame_age_ms")
        try:
            lebar, tinggi = kamera["expected_size"]
            if any(type(v) is not int or v <= 0 for v in (lebar, tinggi)):
                return hasil
            validasi_roi(kamera["roi"], (lebar, tinggi))
        except (KeyError, TypeError, ValueError):
            return hasil
        if (
            kamera.get("phase") != phase
            or config_version is None
            or alasan_geometri_tidak_sah(panjang, lajur)
            or age_basis not in ("server_buffer_residence", "source_timestamp")
            or type(max_age_ms) is not int
            or max_age_ms <= 0
        ):
            return hasil

        hasil.update(length_m=panjang, lanes=lajur, frame_age_basis=age_basis)
        pembaca = self._pembaca.get(camera_id)
        if pembaca is None:
            return dict(hasil, reason="frame_unavailable")
        if pembaca.camera_id != camera_id:
            return hasil

        with ukur_ms(waktu, "pengambilan_frame_ms"):
            frame, alasan, age_ms = pembaca.snapshot_dengan_umur(max_age_ms, age_basis=age_basis)
        hasil.update(
            frame_age_ms=age_ms,
            source_age_known=age_basis == "source_timestamp" and age_ms is not None,
        )
        if frame is None:
            return dict(hasil, reason=_ALASAN_FRAME.get(alasan, "frame_unavailable"))

        hasil.update(
            frame_id=frame.frame_id,
            frame_source_ts=frame.source_at.isoformat() if frame.source_at else None,
            frame_received_ts=frame.received_at.isoformat(),
            frame_selected_ts=datetime.now(timezone.utc).isoformat(),
            source_age_known=frame.source_at is not None,
        )
        if frame.replay_offset_ms is not None:
            hasil['replay_position'] = {
                'offset_ms': frame.replay_offset_ms,
                'loop': frame.replay_loop_index,
            }
        if frame.image.shape[:2] != (tinggi, lebar):
            return dict(hasil, reason="frame_dimension_mismatch")

        try:
            mulai_tunggu = perf_counter_ns() if waktu is not None else None
            with self._kunci_inferensi:
                if waktu is not None:
                    waktu["antrian_inferensi_ms"] = ms_sejak(mulai_tunggu)
                with ukur_ms(waktu, "deteksi_total_ms"):
                    if waktu is None:
                        deteksi = self._detektor.deteksi(frame.image)
                    else:
                        deteksi = self._detektor.deteksi(frame.image, waktu=waktu)
        except Exception:
            return dict(hasil, reason="inference_failed")
        with ukur_ms(waktu, "hitung_kepadatan_ms"):
            try:
                hitungan, diperiksa = hitung_roi(deteksi, kamera["roi"])
            except (KeyError, TypeError, ValueError):
                return dict(hasil, reason="inference_failed")
            jumlah = sum(hitungan.values())
            kepadatan, alasan = hitung_kepadatan(jumlah, panjang, lajur)
        if alasan:
            return dict(hasil, reason="non_finite_result")
        if arsip is not None:
            arsip.update(frame=frame, kamera=kamera, hitungan=hitungan,
                         kepadatan=kepadatan, deteksi=diperiksa, metadata={
                             "camera_id": camera_id, "frame_id": frame.frame_id,
                             "width": lebar, "height": tinggi, "roi": kamera["roi"],
                             "roi_version": kamera.get("roi_version"), "detections": diperiksa,
                             "class_counts": hitungan, "vehicle_count": jumlah,
                             "model_version": self._model_version,
                         })
        return dict(
            hasil, valid=True, reason=None, vehicle_count=jumlah,
            class_counts=hitungan, density_k=kepadatan,
        )
