"""Buffer satu frame per kamera, dengan snapshot tetap dan waktu yang terpisah."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from threading import Lock
from time import monotonic, sleep
from math import isfinite
from uuid import uuid4


@dataclass(frozen=True)
class FrameCCTV:
    camera_id: str
    frame_id: str
    image: object
    received_at: datetime
    received_monotonic: float
    source_at: datetime | None = None
    replay_offset_ms: int | None = None
    replay_loop_index: int = 0


class PembacaCCTV:
    """Satu instance per kamera. Panggil perbarui melalui pekerja I/O per kamera."""

    def __init__(self, camera_id, capture, ukuran, *, replay=False, replay_fps=None, replay_loop=False):
        self.camera_id = camera_id
        self.capture = capture
        self.ukuran = tuple(ukuran)
        self._replay = bool(replay)
        self._replay_loop = self._replay and bool(replay_loop)
        self._replay_fps = float(replay_fps) if replay_fps else None
        self._replay_interval = 1.0 / self._replay_fps if self._replay_fps else None
        self._replay_next_at = None
        self._replay_frame_index = -1
        self._replay_loop_index = 0
        self._replay_offset_ms = None
        self._lock = Lock()
        self._last_frame = None
        self._metadata_frame = {}
        self._status = "belum_ada_frame"

    @classmethod
    def buka(
        cls, camera_id, source, ukuran, *, open_timeout_ms=3000,
        read_timeout_ms=3000, replay=False, replay_loop=False,
    ):
        import cv2

        capture = cv2.VideoCapture()
        try:
            if replay:
                # File lokal tidak memerlukan timeout FFmpeg seperti stream jaringan.
                opened = capture.open(str(source), cv2.CAP_FFMPEG)
                if not opened:
                    raise OSError(f"Video lokal tidak dapat dibuka untuk {camera_id}.")
                fps = float(capture.get(cv2.CAP_PROP_FPS))
                if not isfinite(fps) or fps <= 0:
                    raise OSError(f"FPS video tidak valid untuk {camera_id}.")
                width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
                if width <= 0 or height <= 0:
                    raise OSError(
                        f"Dimensi video {camera_id} tidak valid."
                    )
                return cls(camera_id, capture, ukuran, replay=True, replay_fps=fps,
                           replay_loop=replay_loop)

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

    @property
    def replay(self):
        return self._replay

    @property
    def replay_fps(self):
        return self._replay_fps

    @property
    def replay_frame_index(self):
        return self._replay_frame_index

    def perbarui(self, *, source_at=None):
        if source_at is not None and source_at.utcoffset() is None:
            raise ValueError("Waktu sumber perlu menyertakan zona waktu.")
        if self._replay and self._replay_interval:
            sekarang = monotonic()
            if self._replay_next_at is None:
                self._replay_next_at = sekarang
            jeda = self._replay_next_at - sekarang
            if jeda > 0:
                sleep(jeda)
        try:
            ok, image = self.capture.read()
        except Exception:
            ok, image = False, None
        # Hanya ulang di EOF video, bukan saat dekode gagal di tengah video.
        if self._replay_loop and (not ok or image is None or image.size == 0):
            import cv2
            try:
                total = self.capture.get(cv2.CAP_PROP_FRAME_COUNT)
                posisi = self.capture.get(cv2.CAP_PROP_POS_FRAMES)
                if isfinite(total) and total > 0 and posisi >= total - 1:
                    if self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0):
                        ok, image = self.capture.read()
                        if ok and image is not None and image.size:
                            self._replay_frame_index = -1
                            self._replay_loop_index += 1
                            self._replay_offset_ms = None
                            self._replay_next_at = monotonic()
            except Exception:
                ok, image = False, None
        received_at = datetime.now(timezone.utc)
        received_monotonic = monotonic()
        with self._lock:
            if not ok or image is None or image.size == 0:
                self._metadata_frame = {}
                self._status = "video_selesai" if self._replay else "gagal_membaca_atau_mendekode"
                return self._status
            offset_ms = None
            if self._replay:
                import cv2

                posisi = self.capture.get(cv2.CAP_PROP_POS_MSEC)
                if isfinite(posisi) and posisi >= 0:
                    offset = round(posisi)
                    if self._replay_frame_index < 0 or (
                        offset > (self._replay_offset_ms if self._replay_offset_ms is not None else 0)
                    ):
                        offset_ms = offset
                        self._replay_offset_ms = offset
                target_width, target_height = self.ukuran
                height, width = image.shape[:2]

                if (width, height) != (target_width, target_height):
                    try:
                        image = cv2.resize(
                            image,
                            (target_width, target_height),
                            interpolation=cv2.INTER_AREA,
                        )
                    except cv2.error:
                        self._metadata_frame = {}
                        self._status = "gagal_mengubah_ukuran_frame"
                        return self._status

                self._replay_frame_index += 1
                # Jika inferensi lebih lambat dari FPS sumber, replay melambat secara
                # alami, bukan membaca frame secara burst dan mengacaukan timestamp.
                self._replay_next_at = max(
                    (self._replay_next_at or received_monotonic) + self._replay_interval,
                    received_monotonic,
                )
            height, width = image.shape[:2]
            self._metadata_frame = {
                "width_px": width,
                "height_px": height,
                "frame_source_ts": source_at.isoformat() if source_at else None,
                "frame_received_ts": received_at.isoformat(),
            }
            if offset_ms is not None:
                self._metadata_frame['replay_position'] = {
                    'offset_ms': offset_ms,
                    'loop': self._replay_loop_index,
                }
            if (width, height) != self.ukuran:
                self._status = "dimensi_frame_berubah"
                return self._status
            self._last_frame = FrameCCTV(
                self.camera_id, uuid4().hex, image.copy(), received_at, received_monotonic,
                source_at, offset_ms, self._replay_loop_index,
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
