"""Pencatatan waktu AI untuk W12-T01, terpisah dari payload pengukuran."""

import csv
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from time import perf_counter_ns


TAHAP = (
    "pengambilan_frame_ms", "antrian_inferensi_ms", "deteksi_total_ms",
    "prapemrosesan_ms", "inferensi_ms", "pascapemrosesan_ms",
    "hitung_kepadatan_ms", "total_ai_ms",
)
METADATA = (
    "measurement_id", "phase", "camera_id", "frame_id", "frame_selected_ts",
    "frame_age_ms", "valid", "reason", "vehicle_count", "config_version",
    "model_version", "inference_version",
)
KOLOM = ("run_id", "mode_uji", "waktu_catat_utc", *METADATA, *TAHAP)


def ms_sejak(mulai):
    return (perf_counter_ns() - mulai) / 1_000_000


@contextmanager
def ukur_ms(waktu, tahap):
    if waktu is None:
        yield
        return
    mulai = perf_counter_ns()
    try:
        yield
    finally:
        waktu[tahap] = ms_sejak(mulai)


class PencatatWaktuAI:
    """Tulis satu baris per measurement_id dengan satu backend penulis per CSV."""

    def __init__(self, path, *, run_id, mode_uji):
        if not run_id.strip() or mode_uji not in ("lokal_rekaman", "sesi_gabungan"):
            raise ValueError("Isi run_id dan mode uji waktu AI yang sah.")
        self.path = Path(path)
        self.run_id = run_id
        self.mode_uji = mode_uji
        self._lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a+", encoding="utf-8", newline="") as stream:
            stream.seek(0)
            header = next(csv.reader(stream), None)
            if header is None:
                csv.writer(stream).writerow(KOLOM)
            elif header != list(KOLOM):
                raise ValueError(f"Kolom CSV waktu AI tidak cocok: {self.path}")

    def catat(self, measurement, waktu):
        metadata = {key: measurement.get(key) for key in METADATA}
        tahapan = {key: round(waktu[key], 6) for key in TAHAP if key in waktu}
        row = {
            "run_id": self.run_id,
            "mode_uji": self.mode_uji,
            "waktu_catat_utc": datetime.now(timezone.utc).isoformat(),
            **metadata, **tahapan,
        }
        with self._lock, self.path.open("a", encoding="utf-8", newline="") as stream:
            csv.DictWriter(stream, fieldnames=KOLOM).writerow(row)
