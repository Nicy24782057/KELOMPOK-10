"""Adapter YOLO untuk empat kelas kendaraan pada rancangan S04."""

from dataclasses import dataclass
from hashlib import file_digest
from math import isfinite
from pathlib import Path
from threading import Lock

from .penghitungan_roi import KELAS_KENDARAAN


@dataclass(frozen=True)
class KonfigurasiInferensi:
    device: str = "cpu"
    imgsz: int = 1280
    conf: float = 0.25
    iou: float = 0.5
    agnostic_nms: bool = True
    max_det: int = 300


class DetektorKendaraan:
    def __init__(self, weights, settings, *, expected_sha256):
        weights = Path(weights)
        if not weights.is_file():
            raise FileNotFoundError(weights)
        with weights.open("rb") as model_file:
            self.weights_sha256 = file_digest(model_file, "sha256").hexdigest()
        if self.weights_sha256 != expected_sha256.lower():
            raise ValueError("SHA-256 bobot berbeda dari manifest yang diberikan.")

        from ultralytics import YOLO

        self.settings = settings
        self.model = YOLO(str(weights), task="detect")
        self._lock = Lock()
        self.labels = {
            int(index): name
            for index, name in self.model.names.items()
            if name in KELAS_KENDARAAN
        }
        if set(self.labels.values()) != set(KELAS_KENDARAAN):
            raise ValueError("Bobot YOLO tidak mencakup empat kelas yang diperlukan.")

    def deteksi(self, frame, *, waktu=None):
        s = self.settings
        # Model yang sama dapat dipakai worker replay dan pengukuran kendali.
        # Serialisasi inferensi mencegah dua thread memanggil model/GPU bersamaan.
        with self._lock:
            result = self.model.predict(
                source=frame,
                classes=list(self.labels),
                device=s.device,
                imgsz=s.imgsz,
                conf=s.conf,
                iou=s.iou,
                agnostic_nms=s.agnostic_nms,
                max_det=s.max_det,
                verbose=False,
            )[0]
        if waktu is not None:
            speed = result.speed or {}
            for sumber, tahap in (
                ("preprocess", "prapemrosesan_ms"),
                ("inference", "inferensi_ms"),
                ("postprocess", "pascapemrosesan_ms"),
            ):
                ms = speed.get(sumber)
                if isinstance(ms, (int, float)) and isfinite(ms) and ms >= 0:
                    waktu[tahap] = ms
        boxes = result.boxes
        xyxy = boxes.xyxy.cpu().tolist()
        classes = boxes.cls.cpu().tolist()
        confidence = boxes.conf.cpu().tolist()
        return [
            {
                "class_name": self.labels[int(cls)],
                "confidence": score,
                "bbox_xyxy": coordinates,
            }
            for coordinates, cls, score in zip(xyxy, classes, confidence, strict=True)
        ]
