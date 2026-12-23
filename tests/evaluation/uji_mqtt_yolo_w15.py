"""Uji regresi W15-T02 pada broker loopback dan simulator ESP32 repositori."""
import argparse
import asyncio
import csv
import hashlib
import importlib.metadata
import json
import logging
import os
import platform
import subprocess
import sys
import threading
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
import torch
from amqtt.broker import Broker

from ai.cctv_reader import PembacaCCTV
from backend.kendali.koordinator import (
    KoordinatorGiliran,
    PenyimpananMemori,
    muat_konfigurasi_kendali,
)
from backend.kendali.mqtt_klien import KlienMQTT
from backend.kendali.penyedia import buat_penyedia_ai


EVIDENCE = ROOT / "evidence/S07/w15-t02-mqtt"
WEIGHTS_SHA = "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"
CASES = [
    ("A", "antrean_terisi", None),
    ("B", "antrean_terisi", None),
    ("C", "roi_kosong_valid", None),
    ("A", "frame_kedaluwarsa", "frame_stale"),
    ("B", "dekode_gagal", "decode_failed"),
    ("C", "roi_tidak_sah", "invalid_camera_config"),
    ("A", "frame_tidak_tersedia", "frame_unavailable"),
]
EXPECTED = {
    "baseline": [(5, "singkat", 8), (9, "rendah", 17), (0, "singkat", 8)],
    "kandidat": [(7, "rendah", 14), (10, "rendah", 17), (0, "singkat", 8)],
}


class CaptureSnapshot:
    def __init__(self, image):
        self.image = image

    def read(self):
        return self.image is not None, self.image

    def release(self):
        pass


class RangkaianSnapshot:
    def __init__(self, provider, readers, cameras, images):
        self.provider = provider
        self.readers = readers
        self.cameras = cameras
        self.images = images
        self.cases = iter(CASES)

    def ukur(self, *, phase):
        expected_phase, case, _ = next(self.cases)
        if phase != expected_phase:
            raise ValueError(f"Fase {phase} berbeda dari urutan uji {expected_phase}")
        camera = self.cameras[phase]
        reader = self.readers[camera["camera_id"]]
        if case == "frame_tidak_tersedia":
            reader = PembacaCCTV(camera["camera_id"], reader.capture, camera["expected_size"])
            self.provider._pembaca[camera["camera_id"]] = reader
            return self.provider.ukur(phase=phase)

        reader.capture.image = None if case == "dekode_gagal" else self.images[phase]
        reader.perbarui()
        if case == "frame_kedaluwarsa":
            time.sleep(1.1)
        if case == "roi_tidak_sah":
            with patch.dict(camera, roi=[]):
                return self.provider.ukur(phase=phase)
        return self.provider.ukur(phase=phase)


def read_fixtures(w13_zip):
    specs = json.loads((EVIDENCE / "fixture.json").read_text(encoding="utf-8"))
    images = {}
    with zipfile.ZipFile(w13_zip) as archive:
        names = {p.replace("\\", "/").rsplit("/", 1)[-1]: p for p in archive.namelist()}
        for phase, spec in specs.items():
            filename = spec["filename"]
            data = (
                (EVIDENCE / "fixtures" / filename).read_bytes()
                if phase == "C" else archive.read(names[filename])
            )
            if hashlib.sha256(data).hexdigest() != spec["sha256"]:
                raise ValueError(f"SHA-256 fixture {phase} berbeda dari catatan")
            image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if image is None or list(image.shape[:2][::-1]) != spec["expected_size"]:
                raise ValueError(f"Dimensi fixture {phase} tidak cocok")
            images[phase] = image
    return specs, images


def verify_turns(mode, sim, records, raw_control, media_root):
    completed = {r["turn_id"]: r for r in records if r["jenis"] == "giliran"
                 and r["status"] != "processing"}
    starts = {r["turn_id"]: r["status"] for r in records if r["jenis"] == "status"
              and r["status"]["event"] == "green_started"}
    acks = {r["turn_id"]: r["ack"] for r in records if r["jenis"] == "ack"}
    csv_rows = []
    for index, (s, (phase, case, reason)) in enumerate(zip(sim, CASES, strict=True)):
        turn = index + 2
        r = completed[turn]
        m, plan, start, ack = r["measurement"], r["plan"], starts[turn], acks.get(turn)
        assert s["turn_id"] == turn and s["fase"] == phase and m["phase"] == phase
        assert s["jumlah_measurement_diterima"] == 1
        assert m["valid"] == (reason is None) and m["reason"] == reason
        jpg_sha = None
        response_ms = s.get("response_ms_pc")
        target_met = None
        if reason is None:
            assert s["jumlah_plan_diterima"] == 1 and s["identitas_cocok"]
            assert (m["vehicle_count"], plan["category"], plan["green_s"]) == EXPECTED[mode][index]
            assert plan["plan_id"] == ack["plan_id"] == start["plan_id"] == s["plan_id"]
            assert plan["measurement_id"] == start["measurement_id"] == m["measurement_id"]
            assert ack["accepted"] and (start["mode"], start["remaining_s"]) == ("adaptive", plan["green_s"])
            assert np.isclose(m["density_k"], 1000 * m["vehicle_count"] / (m["length_m"] * m["lanes"]))
            if m["vehicle_count"] == 0:
                assert not any(m["class_counts"].values()) and m["density_k"] == 0
            jpg = media_root / "frame" / m["camera_id"] / (m["frame_id"] + ".jpg")
            jpg_sha = hashlib.sha256(jpg.read_bytes()).hexdigest()
            assert cv2.imread(str(jpg)) is not None
            target_met = response_ms <= raw_control["timing"]["response_target_ms"]
            assert target_met == ack["response_target_met"]
        else:
            assert plan is None and ack is None and s["jumlah_plan_diterima"] == 0
            assert m["vehicle_count"] is None and m["density_k"] is None and m["class_counts"] is None
            expected_static = raw_control["phases"][phase]["green"]["static_s"]
            assert start["plan_id"] is None and (start["mode"], start["remaining_s"]) == ("static", expected_static)
            if reason == "frame_stale":
                assert m["frame_age_ms"] > 1000
        csv_rows.append(dict(
            konfigurasi=mode, turn_id=turn, fase=phase, kasus=case, valid=m["valid"],
            alasan=m["reason"], N=m["vehicle_count"], k=m["density_k"],
            umur_frame_ms=m["frame_age_ms"], kategori=plan["category"] if plan else None,
            plan_s=plan["green_s"] if plan else None, mode=start["mode"],
            green_started_s=start["remaining_s"], respons_mqtt_ms=response_ms,
            target_respons_tercapai=target_met, frame_id=m["frame_id"],
            jpeg_sha256=jpg_sha, hasil_fungsional="lulus",
        ))
    return csv_rows


def test_config(mode, config_path, port, specs, images, args):
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    control_path = ROOT / cfg["control_config_path"]
    raw_control = json.loads(control_path.read_text(encoding="utf-8"))
    control = muat_konfigurasi_kendali(control_path, izinkan_draft=True)
    camera_version, = {v["config_version"] for v in control.fase.values()}
    cameras = {phase: dict(
        spec, phase=phase, camera_id=control.fase[phase]["camera_id"],
        source_env=f"W15_TEST_{phase}", max_frame_age_ms=1000,
        age_basis="server_buffer_residence",
    ) for phase, spec in specs.items()}
    reader_by_id = {
        camera["camera_id"]: PembacaCCTV(camera["camera_id"], CaptureSnapshot(images[phase]),
                                        camera["expected_size"])
        for phase, camera in cameras.items()
    }
    media_root = args.output / f"media-{mode}"
    if media_root.exists():
        raise FileExistsError(f"Pilih direktori output baru. {media_root} sudah ada.")
    test_env = {
        cfg["ai"]["weights_env"]: str(args.weights.resolve()),
        cfg["ai"]["weights_sha256_env"]: WEIGHTS_SHA,
        "SMARTTRAFFIC_VIDEO_MODE": "0", "SMARTTRAFFIC_MEDIA_UPLOAD_URL": "",
        "SMARTTRAFFIC_MEDIA_UPLOAD_TOKEN": "", "WAKTU_AI_CSV": "",
        "DASHBOARD_MEDIA_ROOT": str(media_root),
        **{c["source_env"]: "fixture-in-memory" for c in cameras.values()},
    }
    # Gunakan pabrik produksi. Sumber eksternal dan thread polling diganti fixture.
    with (
        patch.dict(os.environ, test_env),
        patch.object(PembacaCCTV, "buka", side_effect=lambda camera_id, *_a, **_k: reader_by_id[camera_id]),
        patch("backend.kendali.penyedia._putar_pembaca"),
    ):
        provider = buat_penyedia_ai(cfg["ai"], {"config_version": camera_version, "cameras": cameras})

    provider._pengukuran._detektor.deteksi(images["C"])
    store = PenyimpananMemori()
    koordinator = KoordinatorGiliran(
        control, RangkaianSnapshot(provider, reader_by_id, cameras, images),
        store, cfg["topic_template"],
    )
    session = f"w15-{mode}-{uuid4().hex[:8]}"
    adapter = KlienMQTT(koordinator, host="127.0.0.1", port=port,
                        client_id=f"{session}-backend", username="w15-test",
                        password="w15-test", tls=False)
    ready = threading.Event()

    def subscribed(_c, _u, _mid, codes, _p):
        if all(not code.is_failure for code in codes):
            ready.set()

    adapter.klien.on_subscribe = subscribed
    worker = threading.Thread(target=adapter.jalankan, daemon=True)
    worker.start()
    try:
        if not ready.wait(5):
            raise RuntimeError("Klien backend belum menerima SUBACK")
        simulator_env = dict(os.environ, **{
            cfg["host_env"]: "127.0.0.1", cfg["port_plain_env"]: str(port),
            "ESP32_MQTT_USERNAME": "w15-test", "ESP32_MQTT_PASSWORD": "w15-test",
        })
        command = [
            sys.executable, "-m", "backend.kendali.simulasi_esp32",
            "--konfigurasi", str(config_path), "--sesi", session, "--fase", "C",
            "--jumlah", str(len(CASES)), "--tunggu-s", str(control.batas_umur_trigger_ms / 1000),
            "--izinkan-tanpa-tls",
        ]
        sim = subprocess.run(command, cwd=ROOT, env=simulator_env, check=False,
                             capture_output=True, encoding="utf-8", timeout=90)
    finally:
        adapter.hentikan()
        worker.join(timeout=5)
        provider.tutup()

    (args.output / f"simulator-{mode}.json").write_text(sim.stdout, encoding="utf-8")
    (args.output / f"simulator-{mode}-stderr.log").write_text(sim.stderr, encoding="utf-8")
    with (args.output / f"peristiwa-{mode}.jsonl").open("w", encoding="utf-8") as file:
        for record in store.catatan:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    if sim.returncode != 1:
        raise RuntimeError(f"Simulator keluar dengan kode {sim.returncode}, diharapkan 1 karena empat fallback")
    rows = verify_turns(mode, json.loads(sim.stdout), store.catatan, raw_control, media_root)
    return rows, {
        "session_id": session, "config": str(config_path.relative_to(ROOT)),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "control_config_version": control.control_config_version,
        "control_config_sha256": hashlib.sha256(control_path.read_bytes()).hexdigest(),
        "inferensi": provider._pengukuran._detektor.settings.__dict__,
        "simulator_exit": sim.returncode, "lock_timeout_s": control.batas_umur_trigger_ms / 1000,
        "target_respons_ms": raw_control["timing"]["response_target_ms"],
    }


async def run(args):
    started_at = datetime.now(timezone.utc)
    specs, images = read_fixtures(args.w13_zip)
    broker = Broker({
        "listeners": {"default": {"type": "tcp", "bind": "127.0.0.1:0"}},
        "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}},
    })
    await broker.start()
    results, runs = [], {}
    try:
        port = broker._servers["default"].instance.sockets[0].getsockname()[1]
        for label, filename in (
            ("baseline", "backend.json"),
            ("kandidat", "backend.s07-w15-t02-kandidat.json"),
        ):
            rows, runs[label] = await asyncio.to_thread(
                test_config, label, ROOT / "configs/mqtt" / filename, port, specs, images, args
            )
            results.extend(rows)
    finally:
        await broker.shutdown()
    with (args.output / "hasil-mqtt.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)
    metadata = {
        "mulai_utc": started_at.isoformat(),
        "selesai_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(), "python": platform.python_version(),
        "versi": {p: importlib.metadata.version(p) for p in
                  ("torch", "torchvision", "ultralytics", "amqtt", "paho-mqtt")},
        "opencv": cv2.__version__,
        "weights_sha256": WEIGHTS_SHA, "torch_threads": args.threads, "runs": runs,
        "kasus_lulus_fungsional": len(results),
        "respons_lulus_target": sum(r["target_respons_tercapai"] is True for r in results),
        "respons_diukur": sum(r["respons_mqtt_ms"] is not None for r in results),
    }
    (args.output / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--w13-zip", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--output", type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--threads", type=int, default=2)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    torch.set_num_threads(options.threads)
    asyncio.run(run(options))
