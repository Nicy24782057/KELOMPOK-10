import time
"""Media kamera lokal yang dibaca dashboard Django."""

import json
import os
import re
import logging
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from threading import Condition, Thread
from uuid import uuid4
from tempfile import NamedTemporaryFile


log = logging.getLogger(__name__)


_ID_MEDIA = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


def _identitas(nilai):
    if not isinstance(nilai, str) or not _ID_MEDIA.fullmatch(nilai):
        raise ValueError("Identitas media tidak sah.")
    return nilai


def _tulis_atomik(path, isi, *, sekali=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    sementara = NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False)
    sumber = Path(sementara.name)
    try:
        with sementara:
            sementara.write(isi)
        if os.name == "posix":
            sumber.chmod(0o640)
        if sekali:
            try:
                os.link(sumber, path)
            except FileExistsError:
                pass
        else:
            for percobaan in range(10):
                try:
                    sumber.replace(path)
                    break
                except PermissionError:
                    if percobaan == 9:
                        raise
                    time.sleep(0.1)
    finally:
        sumber.unlink(missing_ok=True)


def _kodekan_gambar(image, extension):
    import cv2

    try:
        ok, data = cv2.imencode(extension, image)
    except cv2.error as exc:
        raise OSError(f"Gagal mengodekan gambar {extension}.") from exc
    if not ok:
        raise OSError(f"Gagal mengodekan gambar {extension}.")
    return data.tobytes()


def gambar_deteksi(image, camera, counts, density, detections, *, tampilkan_semua=False):
    import cv2
    import numpy as np

    annotated = image.copy()
    polygon = np.asarray(camera["roi"], dtype=np.int32)
    cv2.polylines(annotated, [polygon], True, (0, 213, 255), 3, cv2.LINE_AA)
    for item in detections:
        if not item["counted"] and not tampilkan_semua:
            continue
        x1, y1, x2, y2 = (round(v) for v in item["bbox_xyxy"])
        warna = (125, 227, 58) if item["counted"] else (0, 165, 255)
        cv2.rectangle(annotated, (x1, y1), (x2, y2), warna, 2)
        cv2.circle(annotated, tuple(round(v) for v in item["bottom_center"]), 4, (0, 255, 255), -1)
        label = item["class_name"]
        if isinstance(item.get("confidence"), (int, float)):
            label += f" {item['confidence']:.2f}"
        cv2.putText(
            annotated, label, (x1, max(24, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, warna, 2, cv2.LINE_AA,
        )
    caption = f"{camera['camera_id']} | {sum(counts.values())} kendaraan"
    if density is not None:
        caption += f" | {density:.2f} kendaraan/km/lajur"
    cv2.rectangle(annotated, (0, 0), (annotated.shape[1], 43), (24, 24, 24), -1)
    cv2.putText(
        annotated, caption, (14, 29), cv2.FONT_HERSHEY_SIMPLEX,
        0.72, (255, 255, 255), 2, cv2.LINE_AA,
    )
    return annotated


class PenulisVideoDeteksi:
    """Penulis MP4 anotasi; berkas baru dipublikasikan setelah writer ditutup."""

    def __init__(self, root, camera_id, fps, ukuran, *, uploader=None):
        import cv2

        camera_id = _identitas(camera_id)
        if not isinstance(fps, (int, float)) or not 0 < float(fps) < 240:
            raise ValueError("FPS video keluaran tidak sah.")
        if (not isinstance(ukuran, (tuple, list)) or len(ukuran) != 2
                or any(type(v) is not int or v <= 0 for v in ukuran)):
            raise ValueError("Ukuran video keluaran tidak sah.")
        self.root = Path(root)
        self.uploader = uploader
        self.camera_id = camera_id
        self.fps = float(fps)
        self.ukuran = tuple(ukuran)
        now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.nama = f"{camera_id}-replay-{now}-{uuid4().hex[:8]}.mp4"
        self.path_final = self.root / "rekaman" / camera_id / self.nama
        folder_tmp = self.root / ".tmp-video"
        folder_tmp.mkdir(parents=True, exist_ok=True)
        self.path_tmp = folder_tmp / self.nama
        self.path_final.parent.mkdir(parents=True, exist_ok=True)

        self.writer = None
        for codec in ("avc1", "mp4v"):
            calon = cv2.VideoWriter(
                str(self.path_tmp), cv2.VideoWriter_fourcc(*codec),
                self.fps, self.ukuran,
            )
            if calon.isOpened():
                self.writer = calon
                self.codec = codec
                break
            calon.release()
        if self.writer is None:
            self.path_tmp.unlink(missing_ok=True)
            raise OSError("OpenCV tidak memiliki encoder MP4 (avc1/mp4v).")

    def tulis(self, image):
        if self.writer is None:
            raise OSError("Penulis video sudah ditutup.")
        if image.shape[1::-1] != self.ukuran:
            raise ValueError("Dimensi frame video berubah saat perekaman.")
        self.writer.write(image)

    def tutup(self):
        if self.writer is None:
            return None
        self.writer.release()
        self.writer = None
        if not self.path_tmp.is_file() or self.path_tmp.stat().st_size == 0:
            self.path_tmp.unlink(missing_ok=True)
            return None
        if self.codec != "avc1":
            ffmpeg = shutil.which("ffmpeg")
            if ffmpeg:
                hasil_h264 = self.path_tmp.with_name(self.path_tmp.stem + ".h264.mp4")
                try:
                    proses = subprocess.run(
                        [
                            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                            "-i", str(self.path_tmp), "-an", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", str(hasil_h264),
                        ],
                        capture_output=True, text=True, timeout=3600, check=False,
                    )
                    if proses.returncode == 0 and hasil_h264.is_file() and hasil_h264.stat().st_size:
                        hasil_h264.replace(self.path_tmp)
                        self.codec = "h264"
                    else:
                        log.warning(
                            "Transkode H.264 gagal untuk %s; mempertahankan MP4V. %s",
                            self.nama, (proses.stderr or "")[-500:],
                        )
                except (OSError, subprocess.TimeoutExpired):
                    log.exception("Transkode H.264 gagal untuk %s; mempertahankan MP4V.",
                                  self.nama)
                finally:
                    hasil_h264.unlink(missing_ok=True)
            else:
                log.warning(
                    "FFmpeg tidak ditemukan; %s tetap memakai MP4V yang mungkin tidak "
                    "didukung sebagian browser. Pasang FFmpeg untuk transkode H.264.",
                    self.nama,
                )
        self.path_tmp.replace(self.path_final)
        if self.uploader is not None:
            try:
                self.uploader.unggah(
                    self.path_final, f"rekaman/{self.camera_id}/{self.nama}", "video/mp4"
                )
            except Exception:
                log.exception("Gagal mengunggah video replay %s.", self.path_final.name)
        return self.path_final


def pangkas_frame_replay(folder, terbaru):
    """Jangan sentuh arsip resmi; hanya ID UUID JPEG dari replay."""
    kandidat = sorted(
        (p for p in folder.glob("*.jpg") if p != terbaru and not p.is_symlink()
         and re.fullmatch(r"[0-9a-f]{32}\.jpg", p.name)),
        key=lambda p: p.stat().st_mtime_ns, reverse=True)
    for p in kandidat[1:]:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            log.warning("Frame replay lama belum dapat dibuang: %s", p.name)


class PenyimpananMediaCCTV:
    """Perbarui snapshot, arsip frame pengukuran, dan video anotasi."""

    def __init__(self, root, *, uploader=None, replay_ringan=False):
        self.root = Path(root)
        self.uploader = uploader
        self.replay_ringan = replay_ringan

    def _unggah(self, path, relatif, tipe):
        if self.uploader is None:
            return
        try:
            self.uploader.unggah(path, relatif, tipe)
        except Exception:
            # Kegagalan jaringan tidak boleh menghentikan YOLO atau kendali ESP32.
            log.exception("Gagal mengunggah media %s.", relatif)

    def buka_penulis_rekaman(self, camera_id, fps, ukuran):
        return PenulisVideoDeteksi(self.root, camera_id, fps, ukuran, uploader=self.uploader)

    def simpan_snapshot(self, frame):
        camera_id = _identitas(frame.camera_id)
        frame_id = _identitas(frame.frame_id)
        folder = self.root / "snapshot" / camera_id
        gambar_path = folder / "terbaru.jpg"
        status_path = folder / "status.json"
        _tulis_atomik(gambar_path, _kodekan_gambar(frame.image, ".jpg"))
        self._tulis_snapshot_metadata(status_path, {
            "camera_id": camera_id,
            "frame_id": frame_id,
            "frame_source_ts": frame.source_at.isoformat() if frame.source_at else None,
            "frame_received_ts": frame.received_at.isoformat(),
            "available": True,
            "reason": None,
        })
        self._unggah(gambar_path, f"snapshot/{camera_id}/terbaru.jpg", "image/jpeg")
        self._unggah(status_path, f"snapshot/{camera_id}/status.json", "application/json")

    def tandai_snapshot_tidak_tersedia(self, camera_id, reason):
        path = self.root / "snapshot" / _identitas(camera_id) / "status.json"
        metadata = {
            "frame_id": None, "frame_source_ts": None, "frame_received_ts": None,
            **self._baca_snapshot(path),
            "camera_id": camera_id, "available": False, "reason": reason,
        }
        self._tulis_snapshot_metadata(path, metadata)
        self._unggah(path, f"snapshot/{_identitas(camera_id)}/status.json", "application/json")

    def simpan_frame_pengukuran(self, frame, kamera, hitungan, kepadatan, deteksi, *, metadata=None):
        camera_id = _identitas(frame.camera_id)
        frame_id = _identitas(frame.frame_id)
        if self.replay_ringan:
            # Maksimum dua JPEG pengukuran terbaru per kamera; bukan rekaman atau arsip PNG.
            folder = self.root / "frame-replay" / camera_id
            tampil = folder / f"{frame_id}.jpg"
            import cv2
            try:
                gambar = gambar_deteksi(frame.image, kamera, hitungan, kepadatan, deteksi)
            except cv2.error as exc:
                raise OSError("Gagal menggambar frame replay.") from exc
            _tulis_atomik(tampil, _kodekan_gambar(gambar, ".jpg"))
            self._unggah(tampil, f"frame-replay/{camera_id}/{frame_id}.jpg", "image/jpeg")
            try:
                pangkas_frame_replay(folder, tampil)
            except OSError:
                log.warning("Retensi replay akan dicoba pada pengukuran berikutnya.")
            return
        asli = self.root / "frame-asli" / camera_id / f"{frame_id}.png"
        tampil = self.root / "frame" / camera_id / f"{frame_id}.jpg"
        if not asli.is_file():
            _tulis_atomik(asli, _kodekan_gambar(frame.image, ".png"), sekali=True)
        if not tampil.is_file():
            import cv2

            try:
                gambar = gambar_deteksi(frame.image, kamera, hitungan, kepadatan, deteksi)
            except cv2.error as exc:
                raise OSError("Gagal menggambar anotasi frame pengukuran.") from exc
            _tulis_atomik(tampil, _kodekan_gambar(gambar, ".jpg"), sekali=True)
        self._unggah(asli, f"frame-asli/{camera_id}/{frame_id}.png", "image/png")
        self._unggah(tampil, f"frame/{camera_id}/{frame_id}.jpg", "image/jpeg")
        if metadata is not None:
            rincian = self.root / "frame-deteksi" / camera_id / f"{frame_id}.json"
            _tulis_atomik(rincian, json.dumps(metadata, allow_nan=False).encode("utf-8"), sekali=True)
            self._unggah(rincian, f"frame-deteksi/{camera_id}/{frame_id}.json", "application/json")

    def tutup(self):
        if self.uploader is not None:
            tutup = getattr(self.uploader, "tutup", None)
            if tutup:
                tutup()

    @staticmethod
    def _baca_snapshot(path):
        try:
            metadata = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return {}
        return metadata if isinstance(metadata, dict) else {}

    @staticmethod
    def _tulis_snapshot_metadata(path, metadata):
        metadata["status_checked_ts"] = datetime.now(timezone.utc).isoformat()
        isi = json.dumps(metadata, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        _tulis_atomik(path, isi.encode("utf-8"))


class PekerjaArsipPengukuran:
    """Simpan arsip live di luar jalur keputusan. Antrean memegang frame terbaru per kamera."""

    def __init__(self, storage):
        self.storage = storage
        self._condition = Condition()
        self._pending = {}
        self._closed = False
        self._thread = Thread(target=self._jalan, name="arsip-pengukuran", daemon=True)
        self._thread.start()

    def simpan_frame_pengukuran(self, *, frame, **arsip):
        with self._condition:
            if not self._closed:
                self._pending[frame.camera_id] = dict(arsip, frame=frame)
                self._condition.notify()

    def _jalan(self):
        while True:
            with self._condition:
                self._condition.wait_for(lambda: self._pending or self._closed)
                if self._closed and not self._pending:
                    return
                arsip = self._pending.pop(next(iter(self._pending)))
            try:
                self.storage.simpan_frame_pengukuran(**arsip)
            except (OSError, ValueError):
                log.exception("Gagal menyimpan arsip pengukuran %s.", arsip["frame"].camera_id)

    def tutup(self):
        with self._condition:
            self._closed = True
            self._condition.notify()
        self._thread.join()
