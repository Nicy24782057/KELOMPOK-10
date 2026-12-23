"""Saring kandidat snapshot W15 dan verifikasi kandidat terpilih pada subset lain W13."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil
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


SCREENING = (
    "W13-A-PAGI-04", "W13-A-SIANG-05", "W13-A-SORE-02",
    "W13-B-PAGI-03", "W13-B-PAGI-05", "W13-B-SORE-03",
    "W13-C-PAGI-04", "W13-C-SIANG-04", "W13-C-SORE-02",
)
WEIGHTS_SHA = {
    "yolo11s": "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5",
    "yolo11m": "d5ffc1a674953a08e11a8d21e022781b1b23a19b730afc309290bd9fb5305b95",
    "yolo26m": "401cea9ab23ad19246ff7744859816bc599f350e93c9dd30367b6f0a0745d0b7",
}


@dataclass(frozen=True)
class Kandidat:
    name: str
    model: str
    imgsz: int = 1280
    conf: float = 0.25
    agnostic_nms: bool = True


BASELINE = Kandidat("11s-baseline", "yolo11s")
CANDIDATES = (
    BASELINE,
    Kandidat("11m-1280", "yolo11m"),
    Kandidat("26m-1280", "yolo26m"),
    Kandidat("11s-conf015", "yolo11s", conf=0.15),
    Kandidat("11s-1600", "yolo11s", imgsz=1600),
    Kandidat("11s-nms-per-kelas", "yolo11s", agnostic_nms=False),
)
RULE = "minimalkan E_N kamera terburuk, lalu E_N gabungan, lalu median waktu AI"


def csv_isi(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def tulis_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def simpan_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def siap_subset(path):
    paired = [row for row in csv_isi(path) if row["status_pasangan"] == "hitungan_dan_kategori"]
    indexed = {row["sample_id"]: row for row in paired}
    if len(paired) != 33 or len(indexed) != 33 or not set(SCREENING) <= set(indexed):
        raise ValueError("Acuan W13 harus memuat 33 pasangan valid dengan ID yang sesuai.")
    development = [indexed[sid] for sid in SCREENING]
    check = [row for row in paired if row["sample_id"] not in SCREENING]
    return development, check


def baca_gambar(archive_path, rows):
    with ZipFile(archive_path) as archive:
        names = {PurePosixPath(n.replace("\\", "/")).name: n for n in archive.namelist()}
        for row in rows:
            sid = row["sample_id"]
            data = archive.read(names[sid + ".png"])
            if sha256(data).hexdigest() != row["frame_sha256"]:
                raise ValueError(f"{sid}: hash PNG berbeda dari W13.")
            frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if frame is None or frame.shape[:2] != (int(row["frame_height_px"]), int(row["frame_width_px"])):
                raise ValueError(f"{sid}: PNG tidak cocok dengan dimensi W13.")
            yield row, frame, json.loads(row["roi_polygon_px"])


class PembacaSnapshot:
    def __init__(self, row, frame):
        self.camera_id = row["camera_id"]
        self.frame = SimpleNamespace(
            image=frame, frame_id=row["frame_sha256"][:32], source_at=None,
            received_at=datetime.now(timezone.utc), replay_offset_ms=None,
        )

    def snapshot_dengan_umur(self, max_age_ms, *, age_basis):
        return self.frame, None, 0.0


class PencatatDeteksi:
    def __init__(self, detector):
        self.detector = detector
        self.boxes = []

    def deteksi(self, image, *, waktu=None):
        self.boxes = self.detector.deteksi(image, waktu=waktu)
        return self.boxes


def ringkas(rows):
    summaries = []
    for group in dict.fromkeys(row["subset"] for row in rows):
        candidates = list(dict.fromkeys(row["kandidat"] for row in rows if row["subset"] == group))
        for candidate in candidates:
            series = [row for row in rows if row["subset"] == group and row["kandidat"] == candidate]
            for phase in ("A", "B", "C", "SEMUA"):
                vals = [r for r in series if phase == "SEMUA" or r["phase"] == phase]
                manual = sum(r["manual_total"] for r in vals)
                error = sum(r["galat_absolut"] for r in vals)
                ms = sorted(r["waktu_ai_ms"] for r in vals)
                summaries.append({
                    "subset": group, "kandidat": candidate, "phase": phase,
                    "n_frame": len(vals), "jumlah_manual": manual,
                    "jumlah_ai": sum(r["ai_total"] for r in vals),
                    "mae_kendaraan": round(error / len(vals), 4),
                    "e_n_pct": round(100 * error / manual, 4),
                    "galat_absolut_motor": sum(abs(r["manual_motor"] - r["ai_motor"]) for r in vals),
                    "median_ai_ms": round(median(ms), 3), "p95_ai_ms": round(ms[ceil(0.95 * len(ms)) - 1], 3),
                    "plan_offline": sum(r["backend_plan"] == "dibentuk" for r in vals),
                })
    return summaries


def peringkat(summary):
    names = dict.fromkeys(row["kandidat"] for row in summary)
    rows = []
    for name in names:
        related = [row for row in summary if row["kandidat"] == name]
        overall = next(row for row in related if row["phase"] == "SEMUA")
        rows.append({
            "kandidat": name,
            "e_n_kamera_terburuk_pct": max(row["e_n_pct"] for row in related if row["phase"] != "SEMUA"),
            "e_n_gabungan_pct": overall["e_n_pct"],
            "median_ai_ms": overall["median_ai_ms"],
        })
    return sorted(rows, key=lambda row: (row["e_n_kamera_terburuk_pct"],
                                         row["e_n_gabungan_pct"], row["median_ai_ms"]))


def jalankan(args, subset, samples, candidates, ctrl, box_log):
    from ai.deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
    from ai.penghitungan_roi import hitung_roi
    from ai.pengukuran import PengukuranAI
    from backend.kendali.koordinator import KoordinatorGiliran, PenyimpananMemori

    rows = []
    for candidate in candidates:
        sha = WEIGHTS_SHA[candidate.model]
        options = KonfigurasiInferensi(device=args.device, imgsz=candidate.imgsz, conf=candidate.conf,
                                       agnostic_nms=candidate.agnostic_nms, iou=0.50, max_det=300)
        detector = PencatatDeteksi(
            DetektorKendaraan(args.weights / f"{candidate.model}.pt", options, expected_sha256=sha)
        )
        detector.deteksi(samples[0][1])
        for turn, (row, frame, roi) in enumerate(samples, 2):
            phase = row["phase"]
            config = {"config_version": ctrl.fase[phase]["config_version"], "cameras": {
                phase: {"phase": phase, "camera_id": row["camera_id"],
                        "expected_size": [frame.shape[1], frame.shape[0]], "roi": roi,
                        "length_m": float(row["length_m"]), "lanes": int(row["lanes"]),
                        "age_basis": "server_buffer_residence", "max_frame_age_ms": 1000},
            }}
            ai = PengukuranAI(config, {row["camera_id"]: PembacaSnapshot(row, frame)}, detector,
                              model_version=f"yolo-sha256-{sha[:12]}",
                              inference_version=f"s07-{candidate.name}")
            start = perf_counter_ns()
            m = ai.ukur(phase=phase)
            ms = (perf_counter_ns() - start) / 1e6
            if not m["valid"]:
                raise ValueError(f"{candidate.name}/{row['sample_id']}: {m['reason']}")
            coord = KoordinatorGiliran(ctrl, ai, PenyimpananMemori(),
                                       "traffic/{controller_id}/{message_type}")
            _, plan, reason = coord._bentuk_pesan({"session_id": "uji-s07-snapshot", "turn_id": turn}, phase, m)
            if plan is None or plan["vehicle_count"] != m["vehicle_count"] or plan["density_k"] != m["density_k"]:
                raise ValueError(f"{candidate.name}/{row['sample_id']}: backend {reason}.")
            _, annotated = hitung_roi(detector.boxes, roi)
            rows.append({
                "subset": subset, "sample_id": row["sample_id"], "phase": phase, "period": row["period"],
                "kandidat": candidate.name, "model": candidate.model,
                "imgsz": candidate.imgsz, "conf": candidate.conf, "agnostic_nms": candidate.agnostic_nms,
                "manual_total": int(row["manual_total"]), "ai_total": m["vehicle_count"],
                "ai_total_w13": int(row["ai_total"]), "manual_motor": int(row["manual_motorcycle"]),
                "ai_motor": m["class_counts"]["motorcycle"],
                "deteksi_motor_di_luar_roi": sum(item["class_name"] == "motorcycle" and not item["counted"]
                                                 for item in annotated),
                "galat_absolut": abs(int(row["manual_total"]) - m["vehicle_count"]),
                "ai_density_k": round(m["density_k"], 6), "kategori": plan["category"],
                "durasi_plan_s": plan["green_s"], "backend_plan": "dibentuk",
                "waktu_ai_ms": round(ms, 3), "roi_version": row["roi_version"],
                "frame_sha256": row["frame_sha256"], "weights_sha256": sha,
            })
            if phase == "A" and (subset == "diagnostik" or candidate != BASELINE):
                box_log.write(json.dumps({
                    "subset": subset, "sample_id": row["sample_id"], "kandidat": candidate.name,
                    "frame_sha256": row["frame_sha256"], "roi": roi, "detections": annotated,
                }, ensure_ascii=False) + "\n")
            print(f"{subset} {candidate.name} {row['sample_id']} {m['vehicle_count']} {ms:.0f} ms", flush=True)
        del detector
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for value in ("repo", "w13-csv", "w13-zip", "weights", "output"):
        parser.add_argument(f"--{value}", required=True, type=Path)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    if args.threads < 1:
        parser.error("--threads minimal 1.")
    sys.path.insert(0, str(args.repo.resolve()))
    from backend.kendali.koordinator import muat_konfigurasi_kendali

    cv2.setNumThreads(1)
    torch.set_num_threads(args.threads)
    dev, check = siap_subset(args.w13_csv)
    ctrl_path = args.repo / "configs/control.json"
    ctrl = muat_konfigurasi_kendali(ctrl_path, izinkan_draft=True)
    args.output.mkdir(parents=True, exist_ok=False)
    simpan_json(args.output / "protokol.json", {
        "dibagi_sebelum_pemilihan": {"diagnostik": [r["sample_id"] for r in dev],
                                     "cek_internal_w13": [r["sample_id"] for r in check]},
        "kriteria": RULE, "target_e_n_pct_per_kamera": 10,
        "setelan_tetap": {"iou": 0.50, "max_det": 300, "crop": False},
        "kandidat": [vars(c) for c in CANDIDATES],
        "bobot_sha256": WEIGHTS_SHA,
        "sumber_bobot": {k: f"https://github.com/ultralytics/assets/releases/download/v8.4.0/{k}.pt"
                         for k in WEIGHTS_SHA},
        "cpu_threads": args.threads, "device": args.device, "python": platform.python_version(),
        "torch": torch.__version__, "ultralytics": ultralytics.__version__, "opencv": cv2.__version__,
        "holdout_jumlah_per_kamera": dict(Counter(r["phase"] for r in check)),
        "kendali_sha256": sha256(ctrl_path.read_bytes()).hexdigest(),
        "repetisi": 1, "warmup_per_kandidat": 1,
        "basis_waktu": "pengukuran AI pada PNG di memori dan pembentukan plan offline diuji terpisah",
    })
    boxes_path = args.output / "deteksi-untuk-audit-appi.jsonl"
    with boxes_path.open("w", encoding="utf-8") as boxes:
        rows_dev = jalankan(args, "diagnostik", list(baca_gambar(args.w13_zip, dev)), CANDIDATES, ctrl, boxes)
        summary_dev = ringkas(rows_dev)
        ranking = peringkat(summary_dev)
        tulis_csv(args.output / "peringkat-diagnostik.csv", ranking)
        candidate = next(c for c in CANDIDATES if c.name == ranking[0]["kandidat"])
        choice = [BASELINE]
        if candidate != BASELINE:
            choice.append(candidate)
        print(f"Seleksi dari diagnostik: {candidate.name}", flush=True)
        rows_check = jalankan(args, "cek_internal_w13", list(baca_gambar(args.w13_zip, check)), choice, ctrl, boxes)
    tulis_csv(args.output / "uji-ulang-ai.csv", rows_dev + rows_check)
    tulis_csv(args.output / "rekap-snapshot.csv", summary_dev + ringkas(rows_check))
    simpan_json(args.output / "kandidat-terpilih.json", {"kriteria": RULE, "kandidat_diagnostik": vars(candidate)})


if __name__ == "__main__":
    main()
