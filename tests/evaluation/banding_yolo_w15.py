"""Uji diagnostik kandidat YOLO pada PNG W13, tanpa menjalankan layanan perangkat."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path, PurePosixPath
import platform
from statistics import median
import sys
from time import perf_counter_ns
from types import SimpleNamespace
from zipfile import ZipFile

import cv2
import numpy as np
import torch
import ultralytics


SAMPEL = (
    "W13-A-PAGI-04", "W13-A-SIANG-05", "W13-A-SORE-02",
    "W13-B-PAGI-03", "W13-B-PAGI-05", "W13-B-SORE-03",
    "W13-C-PAGI-04", "W13-C-SIANG-04", "W13-C-SORE-02",
)
BOBOT = {
    "yolov8s": ("v8.3.0", "1f47a78bf100391c2a140b7ac73a1caae18c32779be7d310658112f7ac9aa78a"),
    "yolo11s": ("v8.4.0", "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"),
    "yolo26s": ("v8.4.0", "646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b"),
}
KANDIDAT = (
    ("yolo11s", "frame_utuh", 0.25),
    ("yolov8s", "frame_utuh", 0.25),
    ("yolo26s", "frame_utuh", 0.25),
    ("yolo11s", "crop_roi_15persen", 0.25),
)
ULANGAN = 3


def simpan_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def ambil_sampel(csv_path, archive_path):
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = {row["sample_id"]: row for row in csv.DictReader(stream)}
    with ZipFile(archive_path) as archive:
        names = {PurePosixPath(path.replace("\\", "/")).name: path for path in archive.namelist()}
        for sid in SAMPEL:
            row = rows[sid]
            if row["status_pasangan"] != "hitungan_dan_kategori":
                raise ValueError(f"{sid}: acuan manual harus berupa angka tunggal yang diterima.")
            image_data = archive.read(names[sid + ".png"])
            if sha256(image_data).hexdigest() != row["frame_sha256"]:
                raise ValueError(f"{sid}: SHA-256 frame berbeda dari W13.")
            frame = cv2.imdecode(np.frombuffer(image_data, np.uint8), cv2.IMREAD_COLOR)
            if frame is None or frame.shape[:2] != (int(row["frame_height_px"]), int(row["frame_width_px"])):
                raise ValueError(f"{sid}: dimensi frame berbeda dari W13.")
            yield row, frame, json.loads(row["roi_polygon_px"])


class DetektorUji:
    """Deteksi frame utuh atau crop dan selalu kembalikan kotak dalam koordinat asli."""

    def __init__(self, detector, mode):
        self.detector = detector
        self.mode = mode
        self.roi = None
        self.raw = []

    def deteksi(self, frame, *, waktu=None):
        if self.mode == "frame_utuh":
            self.raw = self.detector.deteksi(frame, waktu=waktu)
            return self.raw

        height, width = frame.shape[:2]
        xs, ys = zip(*self.roi, strict=True)
        pad_x, pad_y = 0.15 * (max(xs) - min(xs)), 0.15 * (max(ys) - min(ys))
        x0 = max(0, floor(min(xs) - pad_x))
        y0 = max(0, floor(min(ys) - pad_y))
        x1 = min(width, ceil(max(xs) + pad_x))
        y1 = min(height, ceil(max(ys) + pad_y))
        result = self.detector.deteksi(frame[y0:y1, x0:x1], waktu=waktu)
        self.raw = []
        for item in result:
            l, t, r, b = item["bbox_xyxy"]
            self.raw.append(dict(item, bbox_xyxy=[l + x0, t + y0, r + x0, b + y0]))
        return self.raw


class PembacaUji:
    def __init__(self, row, frame):
        self.camera_id = row["camera_id"]
        self.snapshot = SimpleNamespace(
            image=frame,
            frame_id=row["frame_sha256"][:32],
            source_at=None,
            received_at=datetime.now(timezone.utc),
            replay_offset_ms=None,
        )

    def snapshot_dengan_umur(self, max_age_ms, *, age_basis):
        return self.snapshot, None, 0.0


def ringkas(rows):
    result = []
    for model, mode, conf in KANDIDAT:
        matching = [row for row in rows if (row["model"], row["mode"], row["confidence"]) == (model, mode, conf)]
        for phase in ("A", "B", "C", "SEMUA"):
            samples = [row for row in matching if phase == "SEMUA" or row["phase"] == phase]
            manual = sum(item["manual_total"] for item in samples)
            error = sum(item["galat_absolut"] for item in samples)
            motor_error = sum(abs(item["manual_motorcycle"] - item["ai_motorcycle"]) for item in samples)
            timings = sorted(t for item in samples for t in json.loads(item["waktu_ai_ulang_ms"]))
            result.append({
                "model": model, "mode": mode, "confidence": conf, "phase": phase,
                "n_sampel": len(samples), "n_bacaan_waktu": len(timings),
                "jumlah_manual": manual, "jumlah_yolo": sum(item["ai_total"] for item in samples),
                "mae": round(error / len(samples), 4),
                "e_n_pct": round(100 * error / manual, 4),
                "galat_absolut_motor": motor_error,
                "median_ai_ms": round(median(timings), 3),
                "p95_ai_ms": round(timings[ceil(0.95 * len(timings)) - 1], 3),
                "measurement_diterima_backend": sum(item["backend_plan"] == "dibentuk" for item in samples),
            })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "w13-csv", "w13-zip", "weights", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error("--threads minimal 1.")
    sys.path.insert(0, str(args.repo.resolve()))
    from ai.deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
    from ai.penghitungan_roi import hitung_roi
    from ai.pengukuran import PengukuranAI
    from backend.kendali.koordinator import KoordinatorGiliran, PenyimpananMemori, muat_konfigurasi_kendali

    cv2.setNumThreads(1)
    torch.set_num_threads(args.threads)
    samples = list(ambil_sampel(args.w13_csv, args.w13_zip))
    ctrl_file = args.repo / "configs" / "control.json"
    ctrl = muat_konfigurasi_kendali(ctrl_file, izinkan_draft=True)
    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    for model, mode, conf in KANDIDAT:
        release, sha = BOBOT[model]
        settings = KonfigurasiInferensi(device="cpu", imgsz=1280, conf=conf,
                                        iou=0.5, agnostic_nms=True, max_det=300)
        detector = DetektorUji(DetektorKendaraan(args.weights / (model + ".pt"), settings,
                                                expected_sha256=sha), mode)
        detector.roi = samples[0][2]
        detector.deteksi(samples[0][1])
        for turn, (row, frame, roi) in enumerate(samples, start=2):
            phase = row["phase"]
            cfg = {
                "config_version": ctrl.fase[phase]["config_version"],
                "cameras": {phase: {
                    "phase": phase, "camera_id": row["camera_id"], "roi": roi,
                    "expected_size": [frame.shape[1], frame.shape[0]],
                    "length_m": float(row["length_m"]), "lanes": int(row["lanes"]),
                    "age_basis": "server_buffer_residence", "max_frame_age_ms": 1000,
                }},
            }
            detector.roi = roi
            ai = PengukuranAI(cfg, {row["camera_id"]: PembacaUji(row, frame)}, detector,
                              model_version=f"yolo-sha256-{sha[:12]}", inference_version=f"s07-{mode}")
            durations = []
            counts = []
            for _ in range(ULANGAN):
                start = perf_counter_ns()
                measurement = ai.ukur(phase=phase)
                durations.append(round((perf_counter_ns() - start) / 1e6, 3))
                if not measurement["valid"]:
                    raise ValueError(f"{model}/{row['sample_id']}: {measurement['reason']}")
                counts.append(measurement["class_counts"])
            if len({json.dumps(count, sort_keys=True) for count in counts}) != 1:
                raise ValueError(f"{model}/{row['sample_id']}: hitungan tidak konsisten antarpengulangan.")

            # Isi plan dibentuk oleh backend repo di memori. Tidak ada koneksi broker atau ESP32.
            koordinator = KoordinatorGiliran(ctrl, ai, PenyimpananMemori(),
                                              "traffic/{controller_id}/{message_type}")
            _, plan, reason = koordinator._bentuk_pesan(
                {"session_id": "uji-offline-s07-w15", "turn_id": turn}, phase, measurement
            )
            if plan is None:
                raise ValueError(f"{model}/{row['sample_id']}: backend menolak {reason}.")
            if plan["vehicle_count"] != measurement["vehicle_count"] or plan["density_k"] != measurement["density_k"]:
                raise ValueError("Hitungan dan kepadatan berubah pada pembentukan plan.")
            _, inspected = hitung_roi(detector.raw, roi)
            total = measurement["vehicle_count"]
            entry = {
                "sample_id": row["sample_id"], "phase": phase, "period": row["period"],
                "model": model, "mode": mode, "confidence": conf,
                "manual_total": int(row["manual_total"]), "ai_total": total,
                "ai_total_w13": int(row["ai_total"]),
                "galat_absolut": abs(int(row["manual_total"]) - total),
                "manual_motorcycle": int(row["manual_motorcycle"]),
                "ai_motorcycle": measurement["class_counts"]["motorcycle"],
                "deteksi_motor_di_luar_roi": sum(a["class_name"] == "motorcycle" and not a["counted"]
                                                 for a in inspected),
                "density_k": round(measurement["density_k"], 6),
                "kategori": plan["category"], "durasi_hijau_s": plan["green_s"],
                "backend_plan": "dibentuk", "waktu_ai_ulang_ms": json.dumps(durations),
                "median_ai_ms": round(median(durations), 3),
                "model_sha256": sha, "weights_release": release,
                "roi_version": row["roi_version"], "frame_sha256": row["frame_sha256"],
                "penggunaan_sampel": "diagnostik_s07",
            }
            rows.append(entry)
            print(f"{model} {mode} {row['sample_id']} {total} kendaraan", flush=True)
        del detector
    simpan_csv(args.output / "uji-ulang-ai.csv", rows)
    simpan_csv(args.output / "rekap-kandidat.csv", ringkas(rows))
    versions = {
        "python": platform.python_version(), "torch": torch.__version__,
        "ultralytics": ultralytics.__version__, "opencv": cv2.__version__,
        "device": "cpu", "threads": args.threads,
        "cctv_input": "png W13 dengan SHA-256 sama", "imgsz": 1280,
        "conf": 0.25, "iou": 0.5, "agnostic_nms": True, "max_det": 300,
        "ulangan_per_sampel": ULANGAN, "warmup_per_kandidat": 1,
        "basis_waktu": "PengukuranAI.ukur dengan pembaca PNG di memori",
        "backend": "KoordinatorGiliran offline dengan konfigurasi kendali draf",
        "kendali_sha256": sha256(ctrl_file.read_bytes()).hexdigest(),
        "model": {n: {"url": f"https://github.com/ultralytics/assets/releases/download/{v}/{n}.pt",
                      "sha256": sha} for n, (v, sha) in BOBOT.items()},
    }
    (args.output / "versi-pengujian.json").write_text(json.dumps(versions, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
