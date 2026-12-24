"""Catat lingkungan dan setelan inferensi AI dari konfigurasi yang dipilih."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import file_digest
from importlib import metadata
import json
from pathlib import Path
import platform
import subprocess

from .deteksi_kendaraan import KonfigurasiInferensi
from .hitung_snapshot import baca_konfigurasi

ROOT = Path(__file__).resolve().parents[1]


def sha256_berkas(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def commit_repo():
    try:
        result = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/mqtt/backend.json")
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--weights-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    import cv2
    import torch

    raw = json.loads(args.config.read_text(encoding="utf-8-sig"))
    profil_kamera = ROOT / raw["camera_config_path"]
    kamera = baca_konfigurasi(profil_kamera)
    ai = raw["ai"]
    pengaturan = KonfigurasiInferensi(
        device=ai.get("device", "cpu"), imgsz=ai.get("imgsz", 1280),
        conf=ai.get("conf", 0.25), agnostic_nms=ai.get("agnostic_nms", True),
    )
    cuda = torch.cuda.is_available()
    digest = sha256_berkas(args.weights)
    data = {
        "waktu_utc": datetime.now(timezone.utc).isoformat(),
        "commit_repo": commit_repo(),
        "sistem": platform.platform(),
        "python": platform.python_version(),
        "dependensi": {name: metadata.version(name) for name in
                       ("torch", "torchvision", "ultralytics", "paho-mqtt")},
        "opencv": cv2.__version__,
        "cuda_build": torch.version.cuda,
        "cuda_tersedia": cuda,
        "gpu": [torch.cuda.get_device_name(index) for index in range(torch.cuda.device_count())] if cuda else [],
        "konfigurasi_backend": args.config.name,
        "konfigurasi_backend_sha256": sha256_berkas(args.config),
        "versi_konfigurasi_kamera": kamera["config_version"],
        "konfigurasi_kamera_sha256": sha256_berkas(profil_kamera),
        "versi_inferensi": ai["inference_version"],
        "inferensi": vars(pengaturan),
        "bobot": args.weights.name,
        "bobot_sha256": digest,
        "bobot_cocok": digest == args.weights_sha256.lower(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"Catatan lingkungan: {args.output}")
    return 0 if data["bobot_cocok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
