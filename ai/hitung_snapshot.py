"""CLI percobaan snapshot atau pemeriksaan satu frame sumber per kamera."""

from argparse import ArgumentParser
from csv import DictWriter
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter
from uuid import uuid4

from .cctv_reader import PembacaCCTV
from .deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
from .penghitungan_roi import alasan_geometri_tidak_sah, hitung_roi, validasi_roi


def baca_konfigurasi(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cameras = raw["cameras"]
    if set(cameras) != {"A", "B", "C"}:
        raise ValueError("Konfigurasi perlu memetakan fase A, B, dan C.")
    if len({item["camera_id"] for item in cameras.values()}) != len(cameras):
        raise ValueError("Identitas kamera harus berbeda pada setiap fase.")
    for phase, item in cameras.items():
        if item["phase"] != phase:
            raise ValueError(f"Pemetaan fase {phase} tidak konsisten.")
        width, height = item["expected_size"]
        if any(type(v) is not int or v <= 0 for v in (width, height)):
            raise ValueError(f"Dimensi frame {phase} tidak sah.")
        validasi_roi(item["roi"], (width, height))
        reason = alasan_geometri_tidak_sah(item["length_m"], item["lanes"])
        if reason:
            raise ValueError(f"Geometri {phase} tidak sah: {reason}.")
    return raw


def _tulis_gambar(cv2, path, image):
    if not cv2.imwrite(str(path), image):
        raise OSError(f"Gambar tidak dapat disimpan: {path.name}")


def _kepadatan_snapshot(total, camera):
    try:
        from .estimasi_kepadatan import hitung_kepadatan
    except ModuleNotFoundError as error:
        if error.name != f"{__package__}.estimasi_kepadatan":
            raise
        return None
    return hitung_kepadatan(total, camera["length_m"], camera["lanes"])[0]


def _gambar_deteksi(cv2, np, image, camera, counts, density, detections):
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


def _baca_frame(cv2, np, camera, image_path, run_dir):
    if image_path is not None:
        try:
            image_bytes = Path(image_path).read_bytes()
        except OSError:
            return None, {}, "berkas_gambar_tidak_dapat_dibaca"
        image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return None, {}, "gambar_tidak_dapat_didekode"
        return image, {
            "image_sha256": sha256(image_bytes).hexdigest(),
            "frame_id": uuid4().hex,
            "frame_source_ts": None,
            "frame_received_ts": None,
        }, None
    source = os.environ.get(camera["source_env"])
    if not source:
        return None, {}, "sumber_aktif_belum_dikonfigurasi"
    if camera.get("max_frame_age_ms") is None or camera.get("age_basis") is None:
        return None, {}, "dasar_dan_batas_umur_belum_dikonfigurasi"
    try:
        reader = PembacaCCTV.buka(camera["camera_id"], source, camera["expected_size"])
    except (OSError, cv2.error):
        return None, {}, "sumber_tidak_dapat_dibuka"
    try:
        reader.perbarui()
        frame, reason = reader.snapshot(camera["max_frame_age_ms"], age_basis=camera["age_basis"])
    finally:
        reader.tutup()
    if frame is None:
        return None, {}, reason
    path = run_dir / "frame-asli.png"
    _tulis_gambar(cv2, path, frame.image)
    return frame.image, {
        "image_sha256": sha256(path.read_bytes()).hexdigest(),
        "frame_id": frame.frame_id,
        "frame_source_ts": frame.source_at.isoformat() if frame.source_at else None,
        "frame_received_ts": frame.received_at.isoformat(),
    }, None


def _periksa_sumber(camera):
    result = {
        "phase": camera["phase"],
        "camera_id": camera["camera_id"],
        "input_kind": "sumber_konfigurasi_lokal",
        "width_px": None,
        "height_px": None,
        "sha256": None,
        "decode_status": "belum_diuji",
        "frame_source_ts": None,
        "frame_received_ts": None,
        "age_status": "belum_diuji",
        "status_akses_stream": "belum_diuji",
        "reason": None,
        "age_basis": camera.get("age_basis"),
        "max_frame_age_ms": camera.get("max_frame_age_ms"),
        "frame_age_ms": None,
    }
    source = os.environ.get(camera["source_env"])
    if not source:
        return dict(result, reason="sumber_aktif_belum_dikonfigurasi")
    try:
        reader = PembacaCCTV.buka(camera["camera_id"], source, camera["expected_size"],
                                 open_timeout_ms=10_000, read_timeout_ms=10_000)
    except ImportError:
        return dict(result, reason="opencv_tidak_tersedia")
    except OSError:
        return dict(result, status_akses_stream="gagal_dibuka", reason="sumber_tidak_dapat_dibuka")

    try:
        result["status_akses_stream"] = "terbuka"
        status = reader.perbarui()
        metadata = reader.metadata_frame()
        result.update(metadata, decode_status="lulus" if metadata else status)
        if status != "ok":
            return dict(result, reason=status)
        age_basis = result["age_basis"]
        max_age_ms = result["max_frame_age_ms"]
        age_ms = None
        if age_basis is None or max_age_ms is None:
            age_reason = "dasar_dan_batas_umur_belum_dikonfigurasi"
        else:
            try:
                age_ms, age_reason = reader.periksa_umur(max_age_ms, age_basis=age_basis)
            except ValueError:
                age_reason = "dasar_atau_batas_umur_tidak_sah"
        return dict(result, age_status=age_reason or "lulus", reason=age_reason,
                    frame_age_ms=round(age_ms, 3) if age_ms is not None else None)
    finally:
        reader.tutup()


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/cameras.example.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--image", action="append", metavar="FASE=PATH")
    check_mode = parser.add_mutually_exclusive_group()
    check_mode.add_argument("--check-config", action="store_true")
    check_mode.add_argument("--check-sources", action="store_true", help="Periksa satu frame per sumber tanpa YOLO.")
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--weights-sha256")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--imgsz", type=int, default=1280)
    parser.add_argument("--class-aware-nms", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args(argv)
    configuration = baca_konfigurasi(args.config)
    cameras = configuration["cameras"]
    if args.check_config:
        for phase, item in cameras.items():
            print(phase, item["camera_id"], item["expected_size"], item["roi_version"])
        return 0
    if args.check_sources:
        if args.output is None or args.image:
            parser.error("--check-sources membutuhkan --output PATH.csv dan sumber dari konfigurasi lokal.")
        results = [_periksa_sumber(cameras[phase]) for phase in ("A", "B", "C")]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="") as stream:
            writer = DictWriter(stream, fieldnames=list(results[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(results)
        return 0 if all(result["reason"] is None for result in results) else 1
    if not (args.output and args.weights and args.weights_sha256 and args.repeat > 0):
        parser.error("Pemrosesan membutuhkan --output, --weights, --weights-sha256, dan --repeat positif.")

    import cv2
    import numpy as np

    images = {}
    for mapping in args.image or []:
        phase, sep, path = mapping.partition("=")
        if not sep or not path or phase not in cameras or phase in images:
            parser.error("Gunakan satu --image FASE=PATH untuk setiap fase yang ingin diuji.")
        images[phase] = path
    args.output.mkdir(parents=True, exist_ok=False)
    settings = KonfigurasiInferensi(
        device=args.device, imgsz=args.imgsz, agnostic_nms=not args.class_aware_nms
    )
    model = DetektorKendaraan(args.weights, settings, expected_sha256=args.weights_sha256)
    measurements = []
    for phase, camera in cameras.items():
        if images and phase not in images:
            continue
        phase_dir = args.output / phase
        phase_dir.mkdir()
        image, metadata, reason = _baca_frame(cv2, np, camera, images.get(phase), phase_dir)
        summary = {
            "measurement_id": uuid4().hex,
            "camera_id": camera["camera_id"],
            "phase": phase,
            "roi_version": camera["roi_version"],
            "config_version": configuration["config_version"],
            "length_m": camera["length_m"],
            "lanes": camera["lanes"],
            **metadata,
            "frame_selected_ts": datetime.now(timezone.utc).isoformat() if image is not None else None,
            "valid": False,
            "reason": reason,
            "total": None,
            "density": None,
        }
        if image is not None and list(reversed(image.shape[:2])) != camera["expected_size"]:
            summary["reason"] = "dimensi_frame_berbeda_dari_roi"
        elif image is not None:
            times = []
            for _ in range(args.repeat):
                start = perf_counter()
                detections = model.deteksi(image)
                times.append((perf_counter() - start) * 1000)
            counts, inspected = hitung_roi(detections, camera["roi"])
            total = sum(counts.values())
            density = _kepadatan_snapshot(total, camera)
            _tulis_gambar(cv2, phase_dir / "deteksi.jpg", _gambar_deteksi(
                cv2, np, image, camera, counts, density, inspected
            ))
            summary.update(
                valid=True, counts=counts, total=total, density=density, detections=inspected,
                inference_ms=times, median_inference_ms=median(times[1:] or times),
                settings=asdict(settings), weights_sha256=model.weights_sha256,
            )
        (phase_dir / "hasil.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        measurements.append({k: v for k, v in summary.items() if k != "detections"})
    (args.output / "ringkasan.json").write_text(
        json.dumps(measurements, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return 0 if all(value["valid"] for value in measurements) else 1


if __name__ == "__main__":
    raise SystemExit(main())
