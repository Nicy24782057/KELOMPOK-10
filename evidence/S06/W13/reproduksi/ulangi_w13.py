"""Ulangi inferensi W13 pada frame asli dari ZIP hasil run."""
import argparse
import csv
import json
from collections import Counter
from hashlib import file_digest
from importlib.metadata import version
from pathlib import Path
import sys

import cv2
import numpy as np
import torch


UKURAN_PEMETAAN = (960, 540)
LABEL = ("car", "motorcycle", "bus", "truck")


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def baca_gambar(path):
    image = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Gambar tidak terbaca: {path}")
    return image


class PemetaanROI:
    """Pasangkan penanda visual dan petakan ROI acuan ke piksel frame asli."""

    def __init__(self, reference, camera):
        width, height = camera["expected_size"]
        if reference.shape[:2] != (height, width):
            raise ValueError("Ukuran gambar acuan berbeda dari profil.")
        self.extractor = cv2.SIFT_create(nfeatures=4000, contrastThreshold=0.022)
        self.matcher = cv2.BFMatcher(cv2.NORM_L2)
        self.ref_keypoints, self.ref_descriptors = self.features(reference)
        self.polygon = np.array(camera["roi"], dtype=np.float64)
        self.polygon *= np.array(UKURAN_PEMETAAN) / (width, height)

    def features(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        normalized = cv2.resize(gray, UKURAN_PEMETAAN, interpolation=cv2.INTER_AREA)
        return self.extractor.detectAndCompute(normalized, None)

    def petakan(self, frame):
        height, width = frame.shape[:2]
        keypoints, descriptors = self.features(frame)
        if descriptors is None or len(descriptors) < 2:
            raise ValueError("Penanda visual tidak cukup.")
        pairs = []
        for pair in self.matcher.knnMatch(self.ref_descriptors, descriptors, k=2):
            if len(pair) < 2:
                continue
            hit, runner_up = pair
            if hit.distance >= 0.72 * runner_up.distance:
                continue
            a = self.ref_keypoints[hit.queryIdx].pt
            b = keypoints[hit.trainIdx].pt
            if np.linalg.norm(np.subtract(a, b)) <= 65:
                pairs.append((a, b))
        if len(pairs) < 20:
            raise ValueError(f"Pasangan penanda terlalu sedikit ({len(pairs)}).")
        source, target = np.asarray(pairs, dtype=np.float64).transpose(1, 0, 2)
        matrix, mask = cv2.estimateAffinePartial2D(
            np.ascontiguousarray(source, dtype=np.float32).reshape(-1, 1, 2),
            np.ascontiguousarray(target, dtype=np.float32).reshape(-1, 1, 2),
            method=cv2.RANSAC, ransacReprojThreshold=2.5,
            maxIters=4000, confidence=0.999, refineIters=20,
        )
        if matrix is None:
            raise ValueError("Transformasi ROI tidak ditemukan.")
        inliers = mask.ravel().astype(bool)
        matched = source[inliers]
        if len(matched) < 20 or len(matched) / len(pairs) < 0.35:
            raise ValueError(f"Penanda yang mendukung pemetaan terlalu sedikit ({len(matched)}).")
        error = np.linalg.norm(matched @ matrix[:, :2].T + matrix[:, 2] - target[inliers], axis=1)
        p90 = float(np.percentile(error, 90))
        spread = np.ptp(matched, axis=0)
        if spread[0] < 240 or spread[1] < 130 or p90 > 2.1:
            raise ValueError(f"Sebaran atau galat penanda kurang baik ({spread}, P90={p90:.2f}).")
        mapped = (self.polygon @ matrix[:, :2].T + matrix[:, 2]) * (
            np.array((width, height)) / UKURAN_PEMETAAN
        )
        clipped = bool(np.any(mapped < 0) or np.any(mapped > (width - 1, height - 1)))
        if clipped:
            rectangle = np.array(
                [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
                dtype=np.float32,
            )
            area, poly = cv2.intersectConvexConvex(mapped.astype(np.float32), rectangle)
            if area <= 0 or poly is None:
                raise ValueError("ROI tidak beririsan dengan frame.")
            mapped = np.clip(poly.reshape(-1, 2), 0, (width - 1, height - 1))
        return mapped.tolist(), {
            "roi_penanda_inlier": int(inliers.sum()),
            "roi_penanda_kandidat": len(pairs),
            "roi_galat_p90_px_960": round(p90, 3),
            "roi_skala": float(np.linalg.norm(matrix[:, 0])),
            "roi_rotasi_derajat": float(np.degrees(np.arctan2(matrix[1, 0], matrix[0, 0]))),
            "roi_dx_px_960": float(matrix[0, 2]),
            "roi_dy_px_960": float(matrix[1, 2]),
            "roi_terpotong_tepi": clipped,
            "roi_polygon_px": json.dumps(np.round(mapped, 3).tolist(), separators=(",", ":")),
        }


def simpan_bukti(base, row, frame, polygon, detections):
    height, width = frame.shape[:2]
    canvas_width = min(width, 960)
    canvas_height = round(height * canvas_width / width)
    scale = canvas_width / width
    canvas = cv2.resize(frame, (canvas_width, canvas_height), interpolation=cv2.INTER_AREA)
    contour = np.rint(np.asarray(polygon) * scale).astype(np.int32)
    cv2.polylines(canvas, [contour], True, (20, 224, 255), 2, cv2.LINE_AA)
    for obj in detections:
        x1, y1, x2, y2 = np.rint(np.asarray(obj["bbox_xyxy"]) * scale).astype(int)
        bottom = tuple(np.rint(np.asarray(obj["bottom_center"]) * scale).astype(int))
        color = (79, 219, 120) if obj["counted"] else (185, 185, 185)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 1, cv2.LINE_AA)
        cv2.circle(canvas, bottom, 3, color, -1, cv2.LINE_AA)
        if obj["counted"]:
            cv2.putText(canvas, obj["class_name"], (x1, max(y1 - 3, 16)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.34, color, 1, cv2.LINE_AA)
    header = np.full((29, canvas_width, 3), (28, 28, 28), dtype=np.uint8)
    label = f"{row['sample_id']}  |  {row['ai_total']} kendaraan  |  ROI hasil pemetaan"
    cv2.putText(header, label, (9, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (245, 245, 245), 1, cv2.LINE_AA)
    relative = Path("overlay") / (row["sample_id"] + ".jpg")
    ok, buffer = cv2.imencode(".jpg", np.vstack((header, canvas)),
                              [int(cv2.IMWRITE_JPEG_QUALITY), 83])
    if not ok:
        raise OSError("Overlay gagal disimpan.")
    (base / relative).write_bytes(buffer.tobytes())
    return relative.as_posix()


def tulis_csv(path, rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "input", "frames", "profile", "weights", "summary", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for phase in "abc":
        parser.add_argument(f"--ref-{phase}", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve()))
    from ai.deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
    from ai.estimasi_kepadatan import hitung_kepadatan
    from ai.penghitungan_roi import hitung_roi, validasi_roi

    cv2.setNumThreads(2)
    cv2.setRNGSeed(42)
    torch.set_num_threads(4)
    summary = json.loads(args.summary.read_text(encoding="utf-8-sig"))
    if sha256(args.profile) != summary["profil_sha256"]:
        raise ValueError("Hash profil berbeda dari run laptop.")
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    configs = profile["cameras"]
    ref = {phase: getattr(args, f"ref_{phase.lower()}") for phase in configs}
    mapping = {phase: PemetaanROI(baca_gambar(ref[phase]), config) for phase, config in configs.items()}
    settings = dict(summary["inferensi"], device="cpu")
    detector = DetektorKendaraan(
        args.weights, KonfigurasiInferensi(**settings), expected_sha256=summary["weights_sha256"]
    )
    with args.input.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != summary["sampel"] or len(set(row["sample_id"] for row in rows)) != len(rows):
        raise ValueError("Jumlah atau ID sampel berbeda dari manifest run.")
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "overlay").mkdir()
    for row in rows:
        sid = row["sample_id"]
        phase = row["phase"]
        if row["ai_reason"] != "dimensi_frame_berbeda_dari_roi":
            raise ValueError(f"{sid}: sebab penolakan berbeda dari manifest W13.")
        path = args.frames / (sid + ".png")
        if sha256(path) != row["frame_sha256"]:
            raise ValueError(f"{sid}: hash frame berbeda.")
        frame = baca_gambar(path)
        height, width = frame.shape[:2]
        config = configs[phase]
        if (width, height) != (int(row["frame_width_px"]), int(row["frame_height_px"])):
            raise ValueError(f"{sid}: ukuran frame berbeda dari manifest.")
        if (config["roi_version"], config["length_m"], config["lanes"]) != (
            row["roi_version"], float(row["length_m"]), int(row["lanes"])
        ):
            raise ValueError(f"{sid}: geometri data berbeda dari profil.")
        row.update(
            frame_valid_run_awal=row["frame_valid"],
            invalid_reason_run_awal=row["invalid_reason"],
            status_cakupan="menunggu_evaluasi",
            status_periksa_frame="menunggu_pencocokan_acuan_manual",
        )
        try:
            polygon, audit = mapping[phase].petakan(frame)
            validasi_roi(polygon, (width, height))
        except ValueError as error:
            row.update(ai_reason="pemetaan_roi_gagal", catatan_pemetaan=str(error))
            print(sid, row["ai_reason"], str(error), flush=True)
            continue
        detections = detector.deteksi(frame)
        counts, inspected = hitung_roi(detections, polygon)
        total = sum(counts.values())
        k, reason = hitung_kepadatan(total, config["length_m"], config["lanes"])
        if reason:
            raise ValueError(f"{sid}: {reason}")
        row.update(audit)
        border = np.asarray(polygon, dtype=np.float32)
        distance_limit = 2.5 * width / UKURAN_PEMETAAN[0]
        row["deteksi_dekat_batas_roi"] = sum(
            abs(cv2.pointPolygonTest(border, obj["bottom_center"], True)) <= distance_limit
            for obj in inspected
        )
        row.update(
            config_version=profile["config_version"], frame_valid="true", invalid_reason="",
            ai_valid="true", ai_reason="", ai_total=total, ai_density_k=round(k, 6),
            model_version=summary["model"], inference_version="w13-roi-dipetakan-ulang-cpu",
            status_pasangan="menunggu_pencocokan_acuan_manual",
        )
        row.update({f"ai_{kind}": n for kind, n in counts.items()})
        row["roi_overlay_path"] = simpan_bukti(args.output, row, frame, polygon, inspected)
        print(sid, total, row["manual_total"], row["status_pasangan"], audit["roi_penanda_inlier"],
              audit["roi_galat_p90_px_960"], audit["roi_terpotong_tepi"], flush=True)
    tulis_csv(args.output / "evaluasi-sampel.csv", rows)
    versions = {name: version(name) for name in ("ultralytics", "opencv-python", "torch")}
    detector_files = ("deteksi_kendaraan.py", "penghitungan_roi.py", "estimasi_kepadatan.py")
    reviewed = dict(
        summary,
        git_commit_run_laptop=summary["git_commit"],
        inferensi_run_laptop=summary["inferensi"],
        inferensi=settings, versi_paket_ulang=versions, metode_roi="SIFT / affine parsial RANSAC",
        profil_sesuai_hash_run_laptop=True,
        acuan_visual={phase: {"name": path.name, "sha256": sha256(path)} for phase, path in ref.items()},
        modul_repo={f"ai/{name}": sha256(args.repo / "ai" / name) for name in detector_files},
        csv_run_laptop_sha256=sha256(args.input),
        ai_sah_run_laptop=summary["ai_sah"], ai_sah=sum(row["ai_valid"] == "true" for row in rows),
        status_pasangan=dict(Counter(row["status_pasangan"] for row in rows)),
        cakupan="menunggu_evaluasi",
        catatan="Gunakan evaluasi_kendali_w13.py untuk mencocokkan catatan dan merekap hasil.",
    )
    reviewed.pop("git_commit")
    (args.output / "ringkasan.json").write_text(json.dumps(reviewed, indent=2, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
    print(f"Inferensi berhasil: {reviewed['ai_sah']}/{len(rows)}", flush=True)


if __name__ == "__main__":
    main()
