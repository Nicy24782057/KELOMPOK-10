"""Preview lokal dari MP4 dan YOLO; tidak mengirim MQTT atau mengendalikan ESP32."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from ai.media_cctv import _tulis_atomik
from backend.kendali.koordinator import periksa_measurement

REPLAY_FILE = "pengukuran-replay/terbaru.json"


def bentuk_detail(hasil, fase, kendali):
    """Ikuti validasi dan parameter yang juga digunakan koordinator resmi."""
    fc, p = kendali.fase[fase], kendali.parameter[fase]
    alasan = periksa_measurement(hasil, fase, fc, p)
    valid = alasan is None
    waktu = datetime.now(timezone.utc).isoformat()
    mid = hasil["measurement_id"]
    plan = None
    if valid:
        r = p.hitung(hasil["density_k"], vehicle_count=hasil["vehicle_count"])
        plan = {
            "plan_id": f"preview-{mid}", "planned_at": waktu,
            "category": r["kategori"], "green_proposed_s": r["durasi_usulan_detik"],
            "green_s": r["durasi_hijau_detik"], "parameter_version": p.versi,
        }
    return {
        "preview_only": True, "measurement_id": mid, "camera_id": fc["camera_id"],
        "phase": fase, "frame_id": hasil.get("frame_id") if valid else None,
        "measured_at": waktu, "measurement_valid": valid,
        "measurement_status": ("measurement_failed" if not valid else
                               "zero_vehicle_valid" if hasil["vehicle_count"] == 0 else "valid_with_vehicles"),
        "failure_reason": alasan,
        "vehicle_count": hasil["vehicle_count"] if valid else None,
        "class_counts": hasil["class_counts"] if valid else None,
        "density_k": hasil["density_k"] if valid else None,
        "length_m": p.panjang_roi, "lanes": p.lajur,
        "model_version": hasil.get("model_version"),
        "plan_available": plan is not None,
        "plan_status": "preview_ready" if plan else "plan_not_available",
        "plan": plan,
    }


def simpan_terbaru(root, detail):
    """Satu berkas atomik untuk ketiga kamera, tidak menambah arsip."""
    isi = {"preview_only": True, "kamera": detail}
    _tulis_atomik(Path(root) / REPLAY_FILE,
                  json.dumps(isi, ensure_ascii=False, allow_nan=False).encode("utf-8"))


def main():
    from smarttraffic_start import ROOT, CONFIG, WEIGHTS, MODEL_SHA256, VIDEO_FILES
    from backend.kendali.__main__ import periksa_kamera
    from backend.kendali.koordinator import muat_konfigurasi_kendali
    from backend.kendali.penyedia import buat_penyedia_ai, baca_konfigurasi_kamera

    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    kendali = muat_konfigurasi_kendali(ROOT / cfg["control_config_path"], izinkan_draft=True)
    kamera = baca_konfigurasi_kamera(ROOT / cfg["camera_config_path"])
    periksa_kamera(kamera, kendali)
    root = ROOT / (os.environ.get("DASHBOARD_MEDIA_ROOT") or
                   "data/outputs/lokal/tes-replay-ringan/media")
    os.environ.update({
        "DASHBOARD_MEDIA_ROOT": str(root), "SMARTTRAFFIC_VIDEO_MODE": "1",
        cfg["ai"]["weights_env"]: str(WEIGHTS),
        cfg["ai"]["weights_sha256_env"]: MODEL_SHA256,
    })
    for fase, path in VIDEO_FILES.items():
        os.environ[f"CCTV_{fase}_SOURCE"] = str(path.resolve())
    for key in ("SMARTTRAFFIC_MEDIA_UPLOAD_URL", "SMARTTRAFFIC_MEDIA_UPLOAD_TOKEN", "WAKTU_AI_CSV"):
        os.environ.pop(key, None)
    # Kosongkan hasil uji sebelumnya tanpa menghapus file lain.
    simpan_terbaru(root, {})
    print("PREVIEW LOKAL: tidak ada koneksi MQTT/ESP32; Ctrl+C untuk berhenti.", flush=True)
    penyedia = buat_penyedia_ai(cfg["ai"], kamera)
    try:
        time.sleep(1)
        while True:
            mulai = time.monotonic()
            detail = {}
            for fase in ("A", "B", "C"):
                d = bentuk_detail(penyedia.ukur(phase=fase), fase, kendali)
                detail[d["camera_id"]] = d
                plan = d["plan"] or {}
                print(f"{fase}: {d['vehicle_count']} kendaraan | {plan.get('category')} | "
                      f"{plan.get('green_s')} detik (usulan)", flush=True)
            simpan_terbaru(root, detail)
            time.sleep(max(0, 5 - (time.monotonic() - mulai)))
    except KeyboardInterrupt:
        print("Preview dihentikan.")
    finally:
        try:
            penyedia.tutup()
        finally:
            simpan_terbaru(root, {})


if __name__ == "__main__":
    main()
