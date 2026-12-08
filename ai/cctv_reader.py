"""Buffer satu frame per kamera, dengan snapshot tetap dan waktu yang terpisah."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from threading import Lock
from time import monotonic
from uuid import uuid4


@dataclass(frozen=True)
class FrameCCTV:
    camera_id: str
    frame_id: str
    image: object
    received_at: datetime
    received_monotonic: float
    source_at: datetime | None = None


class PembacaCCTV:
    """Satu instance per kamera. Panggil perbarui melalui pekerja I/O per kamera."""

    def __init__(self, camera_id, capture, ukuran):
        self.camera_id = camera_id
        self.capture = capture
        self.ukuran = tuple(ukuran)
        self._lock = Lock()
        self._last_frame = None
        self._metadata_frame = {}
        self._status = "belum_ada_frame"

    @classmethod
    def buka(cls, camera_id, source, ukuran, *, open_timeout_ms=3000, read_timeout_ms=3000):
        import cv2

        capture = cv2.VideoCapture()
        try:
            opened = capture.open(
                source,
                cv2.CAP_FFMPEG,
                [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, open_timeout_ms,
                 cv2.CAP_PROP_READ_TIMEOUT_MSEC, read_timeout_ms],
            )
            if not opened:
                raise OSError(f"Sumber tidak dapat dibuka untuk {camera_id}.")
            return cls(camera_id, capture, ukuran)
        except cv2.error:
            capture.release()
            raise OSError(f"Sumber tidak dapat dibuka untuk {camera_id}.") from None
        except Exception:
            capture.release()
            raise

    def perbarui(self, *, source_at=None):
        if source_at is not None and source_at.utcoffset() is None:
            raise ValueError("Waktu sumber perlu menyertakan zona waktu.")
        try:
            ok, image = self.capture.read()
        except Exception:
            ok, image = False, None
        received_at = datetime.now(timezone.utc)
        received_monotonic = monotonic()
        with self._lock:
            if not ok or image is None or image.size == 0:
                self._metadata_frame = {}
                self._status = "gagal_membaca_atau_mendekode"
                return self._status
            height, width = image.shape[:2]
            self._metadata_frame = {
                "width_px": width,
                "height_px": height,
                "frame_source_ts": source_at.isoformat() if source_at else None,
                "frame_received_ts": received_at.isoformat(),
            }
            if (width, height) != self.ukuran:
                self._status = "dimensi_frame_berubah"
                return self._status
            self._last_frame = FrameCCTV(
                self.camera_id, uuid4().hex, image.copy(), received_at, received_monotonic, source_at
            )
            self._status = "ok"
            return self._status

    def metadata_frame(self):
        """Ambil waktu dan ukuran dari pembacaan terakhir jika dekode berhasil."""
        with self._lock:
            return self._metadata_frame.copy()

    def snapshot(self, max_age_ms, *, age_basis):
        """Ambil frame utuh. Nilai dasar umur harus ditetapkan untuk setiap sumber."""
        frame, reason, _ = self.snapshot_dengan_umur(max_age_ms, age_basis=age_basis)
        return frame, reason

    def snapshot_dengan_umur(self, max_age_ms, *, age_basis):
        """Ambil frame dan hasil penilaian umur dari snapshot yang sama."""
        frame, reason, age_ms = self._evaluasi_snapshot(max_age_ms, age_basis=age_basis)
        if frame is None:
            return None, reason, age_ms
        return replace(frame, image=frame.image.copy()), None, age_ms

    def periksa_umur(self, max_age_ms, *, age_basis):
        """Kembalikan umur terukur (ms) dan alasan, jika validasi gagal."""
        _, reason, age_ms = self._evaluasi_snapshot(max_age_ms, age_basis=age_basis)
        return age_ms, reason

    def _evaluasi_snapshot(self, max_age_ms, *, age_basis):
        if type(max_age_ms) is not int or max_age_ms <= 0:
            raise ValueError("Batas umur frame harus berupa milidetik positif.")
        if age_basis not in ("server_buffer_residence", "source_timestamp"):
            raise ValueError("Dasar umur frame tidak dikenal.")
        with self._lock:
            frame, status = self._last_frame, self._status
        if status != "ok":
            return None, status, None
        if age_basis == "source_timestamp":
            if frame.source_at is None:
                return None, "waktu_sumber_tidak_tersedia", None
            age_ms = (datetime.now(timezone.utc) - frame.source_at).total_seconds() * 1000
        else:
            age_ms = (monotonic() - frame.received_monotonic) * 1000
        if not 0 <= age_ms <= max_age_ms:
            return None, "umur_frame_di_luar_batas", age_ms if age_ms >= 0 else None
        return frame, None, age_ms

    def tutup(self):
        self.capture.release()
        with self._lock:
            self._status = "pembaca_ditutup"
            self._last_frame = None
            self._metadata_frame = {}
