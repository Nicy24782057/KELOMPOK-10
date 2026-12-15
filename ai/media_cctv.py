"""Media kamera lokal yang dibaca dashboard Django."""

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile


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
            sumber.replace(path)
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


def gambar_deteksi(image, camera, counts, density, detections):
    import cv2
    import numpy as np

    annotated = image.copy()
    polygon = np.asarray(camera["roi"], dtype=np.int32)
    cv2.polylines(annotated, [polygon], True, (0, 213, 255), 3, cv2.LINE_AA)
    for item in detections:
        if not item["counted"]:
            continue
        x1, y1, x2, y2 = (round(v) for v in item["bbox_xyxy"])
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (125, 227, 58), 2)
        cv2.circle(annotated, tuple(round(v) for v in item["bottom_center"]), 4, (0, 255, 255), -1)
        cv2.putText(
            annotated, item["class_name"], (x1, max(24, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (125, 227, 58), 2, cv2.LINE_AA,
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


class PenyimpananMediaCCTV:
    """Perbarui snapshot per kamera dan simpan satu arsip per frame pengukuran."""

    def __init__(self, root):
        self.root = Path(root)

    def simpan_snapshot(self, frame):
        camera_id = _identitas(frame.camera_id)
        frame_id = _identitas(frame.frame_id)
        folder = self.root / "snapshot" / camera_id
        _tulis_atomik(folder / "terbaru.jpg", _kodekan_gambar(frame.image, ".jpg"))
        self._tulis_snapshot_metadata(folder / "status.json", {
            "camera_id": camera_id,
            "frame_id": frame_id,
            "frame_source_ts": frame.source_at.isoformat() if frame.source_at else None,
            "frame_received_ts": frame.received_at.isoformat(),
            "available": True,
            "reason": None,
        })

    def tandai_snapshot_tidak_tersedia(self, camera_id, reason):
        path = self.root / "snapshot" / _identitas(camera_id) / "status.json"
        metadata = {
            "frame_id": None, "frame_source_ts": None, "frame_received_ts": None,
            **self._baca_snapshot(path),
            "camera_id": camera_id, "available": False, "reason": reason,
        }
        self._tulis_snapshot_metadata(path, metadata)

    def simpan_frame_pengukuran(self, frame, kamera, hitungan, kepadatan, deteksi):
        camera_id = _identitas(frame.camera_id)
        frame_id = _identitas(frame.frame_id)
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
