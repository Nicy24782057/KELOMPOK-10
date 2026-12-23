"""Uji bersama W15 dengan replay MP4 dan ESP32 prototipe fisik di laptop Dhani."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.dashboard.api.influx_events import susun_peristiwa_influx, urai_csv_flux
from backend.kendali.telusuri import telusuri
import smarttraffic_start as launcher

CONFIDENCE = {"acuan": 0.25, "kandidat": 0.15}
PROFILE = {
    "acuan": "infer-s07-w15-fisik-conf025",
    "kandidat": "infer-s07-w15-fisik-conf015",
}
TABLE_FIELDS = (
    "event_id", "turn_id", "event", "measurement_id", "frame_id", "plan_id", "accepted",
    "valid", "response_ms", "response_target_met", "esp_monotonic_ms", "mode", "green_s",
    "remaining_s", "applied_green_s", "vehicle_count", "density_k", "reason",
)
FLUX_HEADER = ("_time", "controller_id", "session_id", "phase", "message_type")
KNOWN_ID = re.compile(r"^[A-Za-z0-9_.:-]+$")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def csv_save(path, rows, columns=()):
    fields = tuple(dict.fromkeys([*columns, *(key for row in rows for key in row)]))
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_records(path):
    if not path.is_file():
        return []
    data = path.read_bytes()
    # Saat dibaca bersama backend, baris terakhir mungkin belum lengkap.
    return [json.loads(line) for line in data.split(b"\n")[:-1] if line.strip()]


def indexed_records(records):
    status = {}
    for record in records:
        if record.get("jenis") == "status":
            value = record["status"]
            key = (value["session_id"], value["turn_id"], value["event"])
            status[key] = value
    return status


def adaptive_complete(row):
    return (
        row["kesimpulan"] == "adaptif_sesuai_plan"
        and row["ack_accepted"] is True
        and row["lock_mode"] == "adaptive"
        and row["lock_plan_id"] == row["plan_id"]
        and row["durasi_aktual_s"] is not None
    )


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def run_profile(args, config, profile, env, root_output, phases, metadata):
    folder = root_output / profile
    folder.mkdir()
    cfg = json.loads(json.dumps(config))
    cfg["state_path"] = str(folder / "giliran.jsonl")
    cfg["ai"].update(conf=CONFIDENCE[profile], inference_version=PROFILE[profile])
    config_path = folder / "backend-uji.json"
    dump_json(config_path, cfg)

    profile_env = dict(
        env, WAKTU_AI_CSV=str(folder / "waktu-ai.csv"),
        WAKTU_AI_RUN_ID=f"{root_output.name}-{profile}", WAKTU_AI_MODE="sesi_gabungan",
        DASHBOARD_MEDIA_ROOT=str(folder / "media"), PYTHONIOENCODING="utf-8",
    )
    common = [
        str(launcher.PYTHON), "-B", "-u", "-m", "backend.kendali",
        "--konfigurasi", str(config_path), "--izinkan-parameter-draft",
    ]
    preflight = subprocess.run([*common, "--periksa"], cwd=ROOT, env=profile_env,
                               capture_output=True, encoding="utf-8", timeout=40)
    (folder / "periksa-backend.log").write_text(preflight.stdout + preflight.stderr, encoding="utf-8")
    if preflight.returncode:
        raise RuntimeError(f"Konfigurasi {profile} gagal diperiksa. Lihat {folder / 'periksa-backend.log'}.")

    item = {"mulai_utc": utc_now(), "confidence": CONFIDENCE[profile],
            "versi_inferensi": PROFILE[profile], "config_sha256": sha(config_path),
            "target_per_fase": args.putaran, "folder": profile}
    metadata["profil"][profile] = item
    dump_json(root_output / "run.json", metadata)
    print(f"\n{profile.upper()} · confidence {CONFIDENCE[profile]:.2f}. Rekam lampu, OLED, dan dashboard.")
    last = Counter()
    complete = False
    with (folder / "backend.log").open("w", encoding="utf-8") as log:
        proc = subprocess.Popen(common, cwd=ROOT, env=profile_env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + args.timeout
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f"Backend {profile} berhenti. Lihat {folder / 'backend.log'}.")
                rows = telusuri(read_records(folder / "giliran.jsonl"))
                by_session = defaultdict(Counter)
                for row in rows:
                    if adaptive_complete(row):
                        by_session[row["session_id"]][row["phase"]] += 1
                for session_id, counts in by_session.items():
                    if any(counts[phase] < args.putaran for phase in phases):
                        continue
                    complete = True
                    item["sesi_lengkap"] = session_id
                    last = counts
                    break
                if complete:
                    break
                counts = max(by_session.values(), key=lambda value: sum(value.values()), default=Counter())
                if counts != last:
                    print("Giliran adaptif lengkap:", dict(counts), flush=True)
                    last = counts
                time.sleep(1)
        finally:
            stop_process(proc)
            item.update(selesai_utc=utc_now(), target_giliran_terpenuhi=complete,
                        adaptif_lengkap_per_fase=dict(last))
            dump_json(root_output / "run.json", metadata)
    print(f"{profile}: {dict(last)}. {'Target giliran tercapai.' if complete else 'Batas waktu tercapai.'}")


def flux_query(metadata, sessions):
    controller = metadata["controller_id"]
    if not sessions or not all(KNOWN_ID.fullmatch(x) for x in [controller, *sessions]):
        raise ValueError("ID controller atau sesi belum sah untuk kueri.")
    start = (utc(metadata["mulai_utc"]) - timedelta(seconds=5)).isoformat()
    stop = (utc(metadata["selesai_utc"]) + timedelta(seconds=5)).isoformat()
    keep = (*FLUX_HEADER, "camera_id", "_measurement", "_field", "_value")
    return f'''from(bucket: "traffic")
  |> range(start: time(v: {json.dumps(start)}), stop: time(v: {json.dumps(stop)}))
  |> filter(fn: (r) => r._measurement == "traffic_events" and r.controller_id == {json.dumps(controller)})
  |> filter(fn: (r) => contains(value: r.session_id, set: {json.dumps(sorted(sessions))}))
  |> filter(fn: (r) => contains(value: r._field, set: {json.dumps(TABLE_FIELDS)}))
  |> keep(columns: {json.dumps(keep)})
'''


def influx_csv(text):
    for item in susun_peristiwa_influx(urai_csv_flux(text)):
        if item.get("event_id") and item.get("turn_id"):
            yield {name: item.get(name, "") for name in (*FLUX_HEADER, *TABLE_FIELDS)}


def influx_fetch(folder, metadata, sessions, alias):
    if not sessions:
        return [], "belum_ada_sesi_backend"
    query = flux_query(metadata, sessions)
    (folder / "kueri-w15.flux").write_text(query, encoding="utf-8")
    try:
        command = [
            launcher.ssh_exe(), "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=7", alias,
            "docker exec -i kelompok10-influxdb influx query --org kelompok-10 --raw --file /dev/stdin",
        ]
        result = subprocess.run(command, input=query, capture_output=True, encoding="utf-8", timeout=45)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        (folder / "influx-error.log").write_text(str(exc), encoding="utf-8")
        return [], "kueri_gagal"
    (folder / "influx.raw.csv").write_text(result.stdout, encoding="utf-8")
    if result.returncode:
        (folder / "influx-error.log").write_text(result.stderr, encoding="utf-8")
        return [], "kueri_gagal"
    try:
        rows = list(influx_csv(result.stdout))
    except ValueError as exc:
        (folder / "influx-error.log").write_text(str(exc), encoding="utf-8")
        return [], "field_influx_bertentangan"
    csv_save(folder / "influx-peristiwa.csv", rows, (*FLUX_HEADER, *TABLE_FIELDS))
    return rows, "kueri_berhasil" if rows else "belum_ada_peristiwa_influx"


def numeric(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def event_index(rows):
    index = defaultdict(list)
    known = set()
    for row in rows:
        turn = numeric(row["turn_id"])
        if turn is None or not turn.is_integer():
            continue
        key = (row["session_id"], int(turn))
        identity = (*key, row["event_id"])
        if identity in known:
            continue
        known.add(identity)
        index[key].append(row)
    return index


def verified_influx(events, row, green, yellow):
    expected = {
        "trigger": row["trigger_event_id"],
        "measurement": row["measurement_id"],
        "plan": row["plan_id"],
    }
    checks = {}
    for kind, identity in expected.items():
        field = {"trigger": "event_id", "measurement": "measurement_id", "plan": "plan_id"}[kind]
        checks[kind] = bool(identity) and any(
            event["message_type"] == kind and event[field] == identity
            and (kind != "measurement" or event["frame_id"] == (row["frame_id"] or ""))
            and (kind != "plan" or (
                event["measurement_id"] == row["measurement_id"]
                and numeric(event["green_s"]) == row["green_s"]
            ))
            for event in events
        )
    checks["ack"] = bool(row["plan_id"]) and any(
        event["message_type"] == "ack" and event["plan_id"] == row["plan_id"]
        and event["accepted"] in ("1", "1.0", "true", "True") for event in events
    )
    for kind, status in (("green_started", green), ("yellow_started", yellow)):
        checks[kind] = bool(status) and any(
            event["message_type"] == "status" and event["event_id"] == status["event_id"]
            and event["mode"] == status["mode"] and event["phase"] == status["phase"]
            and event["plan_id"] == (status.get("plan_id") or "")
            and event["measurement_id"] == (status.get("measurement_id") or "")
            and numeric(event["esp_monotonic_ms"]) == status.get("esp_monotonic_ms")
            and numeric(event["remaining_s"]) == status.get("remaining_s")
            for event in events
        )
    return checks


def summarize_profile(folder, profile, records, events):
    statuses = indexed_records(records)
    turns = {(r["session_id"], r["turn_id"]): r for r in records if r["jenis"] == "giliran"}
    trace = telusuri(records)
    ai_path = folder / profile / "waktu-ai.csv"
    timing_by_measurement = {}
    if ai_path.is_file():
        with ai_path.open(encoding="utf-8-sig", newline="") as file:
            timing_by_measurement = {r["measurement_id"]: r for r in csv.DictReader(file)}
    ai, backend, hardware, tracking = [], [], [], []
    for row in trace:
        key = row["session_id"], row["turn_id"]
        ids = dict(profil=profile, session_id=key[0], turn_id=key[1], fase=row["phase"],
                   measurement_id=row["measurement_id"], frame_id=row["frame_id"],
                   plan_id=row["plan_id"])
        green = statuses.get((*key, "green_started"))
        yellow = statuses.get((*key, "yellow_started"))
        time_row = timing_by_measurement.get(row["measurement_id"])
        turn = turns.get(key, {})
        backend_started, backend_done = turn.get("trigger_diterima_ts"), turn.get("selesai_ts")
        processing_ms = (utc(backend_done) - utc(backend_started)).total_seconds() * 1000 if (
            backend_done and backend_started
        ) else None
        checks = verified_influx(events[key], row, green, yellow)
        if time_row:
            ai.append(dict(ids, **{k: v for k, v in time_row.items() if k not in ids}))
        same_ids = bool(green) and bool(row["plan_id"]) and (
            green.get("measurement_id") == row["measurement_id"] and green.get("phase") == row["phase"]
            and green.get("plan_id") == row["plan_id"]
        )
        backend.append(dict(
            ids, kategori=row["category"], N=row["vehicle_count"], k=row["density_k"],
            ai_valid=row["measurement_valid"], alasan_ai=row["measurement_reason"],
            plan_s=row["green_s"], ack_diterima=row["ack_accepted"], ack_alasan=row["ack_reason"],
            ms_backend_terima_trigger_ke_hasil=processing_ms,
            ms_trigger_ke_ack=row["response_ms"], target_respons_tercapai=row["response_target_met"],
            lock_mode=row["lock_mode"], lock_plan_id=row["lock_plan_id"],
            lock_esp_ms=row["waktu_penguncian_ms"], mode_aktual=row["green_started_mode"],
            durasi_awal_hijau_s=row["green_started_remaining_s"],
            id_plan_measurement_fase_cocok=same_ids, durasi_aktual_s=row["durasi_aktual_s"],
            selisih_plan_ms=row["selisih_dari_rencana_ms"],
            status_jejak=row["kesimpulan"], detail=row["alasan"], versi_parameter=row["parameter_version"],
            waktu_ai_tercatat=time_row is not None,
        ))
        hardware.append(dict(
            ids, sumber="telemetri_ESP32_fisik", mode=row["green_started_mode"],
            green_started_esp_ms=row["green_started_esp_ms"], yellow_started_esp_ms=row["yellow_started_esp_ms"],
            sisa_awal_hijau_s=row["green_started_remaining_s"], hijau_aktual_s=row["durasi_aktual_s"],
            selisih_plan_ms=row["selisih_dari_rencana_ms"],
        ))
        tracking.append(dict(ids, **{f"influx_{k}": v for k, v in checks.items()},
                             cek_waktu_ai=time_row is not None,
                             rantai_adaptif_lengkap=adaptive_complete(row) and same_ids and all(checks.values()),
                             hasil_telusur=row["kesimpulan"]))
    return ai, backend, hardware, tracking


def fallback_rows(influx, metadata):
    outage = metadata.get("jeda_backend")
    if not outage:
        return []
    start, stop = utc(outage["mulai_utc"]), utc(outage["selesai_utc"])
    expected_sessions = set(outage.get("sesi_sebelum_jeda", []))
    events = event_index(influx)
    results = []
    for (session_id, turn_id), turn in events.items():
        if session_id not in expected_sessions:
            continue
        for green in turn:
            if green["event"] != "green_started" or green["mode"] != "static":
                continue
            if not start <= utc(green["_time"]) <= stop:
                continue
            ends = [row for row in turn if row["event"] == "yellow_started"
                    and row["mode"] == "static" and row["phase"] == green["phase"]
                    and not row["plan_id"] and start <= utc(row["_time"]) <= stop]
            elapsed = None
            start_ms = numeric(green["esp_monotonic_ms"])
            end_ms = numeric(ends[0]["esp_monotonic_ms"]) if len(ends) == 1 else None
            if start_ms is not None and end_ms is not None and end_ms > start_ms:
                elapsed = end_ms - start_ms
            static_s = metadata["statis_per_fase"].get(green["phase"])
            remaining = numeric(green["remaining_s"])
            results.append(dict(
                session_id=session_id, turn_id=turn_id, fase=green["phase"], mode="static",
                green_started_utc=green["_time"], cadangan_konfigurasi_s=static_s,
                sisa_awal_hijau_s=remaining, durasi_hijau_ms=elapsed,
                selisih_durasi_ms=elapsed - 1000 * static_s if elapsed is not None and static_s is not None else None,
                status_awal_cocok=not green["plan_id"] and remaining == static_s,
                hasil="batas_hijau_lengkap" if elapsed is not None else "akhir_hijau_belum_tercatat",
            ))
    return results


def collect(folder, alias, portable_zip=True):
    metadata = read_json(folder / "run.json")
    logs = {profile: read_records(folder / profile / "giliran.jsonl")
            for profile in metadata["profil"]}
    sessions = {x["session_id"] for records in logs.values() for x in records if x.get("session_id")}
    influx, influx_status = influx_fetch(folder, metadata, sessions, alias)
    events = event_index(influx)
    ai, backend, hardware, tracking = [], [], [], []
    for profile, records in logs.items():
        a, b, h, t = summarize_profile(folder, profile, records, events)
        ai.extend(a)
        backend.extend(b)
        hardware.extend(h)
        tracking.extend(t)
    static = fallback_rows(influx, metadata)
    for row in hardware:
        row["versi_firmware_laporan"] = metadata["firmware_terpasang_laporan_operator"]
    basic_columns = ("profil", "session_id", "turn_id", "fase", "measurement_id", "frame_id", "plan_id")
    csv_save(folder / "uji-ulang-ai.csv", ai, basic_columns)
    csv_save(folder / "uji-ulang-backend.csv", backend, basic_columns)
    csv_save(folder / "uji-ulang-esp32.csv", hardware, basic_columns)
    csv_save(folder / "korelasi-influx-w15.csv", tracking, basic_columns)
    csv_save(folder / "cadangan-w15.csv", static, ("session_id", "turn_id", "fase", "mode", "hasil"))
    candidate = [r for r in backend if r["profil"] == "kandidat"]
    static_sessions = {r["session_id"] for r in static if r["status_awal_cocok"]
                       and r["hasil"] == "batas_hijau_lengkap"}
    recovered_phases = sorted({r["fase"] for r in candidate if r["session_id"] in static_sessions
                              and r["status_jejak"] == "adaptif_sesuai_plan" and r["ack_diterima"] is True
                              and r["id_plan_measurement_fase_cocok"] and r["durasi_aktual_s"] is not None})
    summary = dict(
        status_pencatatan=influx_status, sesi=sorted(sessions),
        profil=metadata["profil"], jumlah_pengukuran_ai=len(ai), jumlah_giliran_backend=len(backend),
        jumlah_rantai_adaptif_influx_lengkap=sum(r["rantai_adaptif_lengkap"] for r in tracking),
        kandidat_mencapai_target_respons=sum(r["target_respons_tercapai"] is True for r in candidate),
        kandidat_respons_diukur=sum(r["ms_trigger_ke_ack"] is not None for r in candidate),
        fase_adaptif_setelah_cadangan_sesi_sama=recovered_phases,
        jumlah_cadangan_tercatat=len(static),
        jumlah_cadangan_batas_hijau_lengkap=sum(r["hasil"] == "batas_hijau_lengkap" for r in static),
        bukti_visual=[p.name for p in sorted((folder / "bukti-visual").glob("*")) if p.is_file()],
        catatan=("Waktu fisik di CSV berasal dari jam monotonic ESP32. Cocokkan lampu, OLED dan dashboard "
                 "dengan bukti visual. Baris kosong menandakan data yang belum tertangkap."),
    )
    dump_json(folder / "ringkasan.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if portable_zip:
        import zipfile

        target = folder.with_name(f"{folder.name}-bukti.zip")
        allowed = {".csv", ".json", ".jsonl", ".flux", ".log", ".txt"}
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.rglob("*")):
                rel = path.relative_to(folder)
                if (path.is_file() and "media" not in rel.parts and "bukti-visual" not in rel.parts
                        and path.suffix.lower() in allowed and not path.name.startswith(".")
                        and path.name != "backend-uji.json"):
                    archive.write(path, rel.as_posix())
        print(f"ZIP bukti: {target}")


def checked_base_config(path):
    config = read_json(path)
    control_path = ROOT / config["control_config_path"]
    camera_path = ROOT / config["camera_config_path"]
    control = read_json(control_path)
    board = control["controller_id"]
    if not control["mqtt"]["tls_required"] or not KNOWN_ID.fullmatch(board):
        raise ValueError("Gunakan konfigurasi kendali prototipe dengan MQTT TLS.")
    if config["topic_template"] != "traffic/{controller_id}/{message_type}":
        raise ValueError("Topik runtime berbeda dari traffic/{controller_id}/{message_type}.")
    provider = ROOT / "backend/kendali/penyedia.py"
    source = provider.read_text(encoding="utf-8-sig")
    if not re.search(r"""conf\s*=\s*cfg_ai\.get\(['"]conf['"]""", source):
        raise ValueError("Checkout ini belum membaca ai.conf. Sinkronkan perubahan W15-T02 (9c34fb7).")
    config_keys = (
        "schema_version", "control_config_path", "camera_config_path", "topic_template",
        "client_id", "host_env", "port_env", "port_plain_env", "keepalive_s", "trigger_max_age_ms",
    )
    ai_keys = ("weights_env", "weights_sha256_env", "device", "imgsz", "agnostic_nms", "model_version")
    safe = {key: config[key] for key in config_keys if key in config}
    safe["ai"] = {key: config["ai"][key] for key in ai_keys if key in config["ai"]}
    return safe, control, control_path, camera_path, provider


def inspect_sources(camera_path, control):
    import cv2
    from ai.cctv_reader import PembacaCCTV

    cameras = read_json(camera_path)["cameras"]
    sources = {}
    for phase in control["phase_order"]:
        config = cameras[phase]
        source = launcher.VIDEO_FILES[phase]
        camera_id = config["camera_id"]
        reader = PembacaCCTV.buka(camera_id, str(source), config["expected_size"], replay=True)
        try:
            original = [int(reader.capture.get(prop)) for prop in
                        (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)]
            status = reader.perbarui()
            meta = reader.metadata_frame()
            processed = [meta.get("width_px"), meta.get("height_px")]
            if status != "ok" or processed != config["expected_size"]:
                raise ValueError(f"{source.name}: pembacaan fase {phase} gagal dengan status {status}. "
                                 f"Sumber {original}, profil {config['expected_size']}.")
            sources[phase] = dict(nama=source.name, ukuran_video=original, ukuran_yolo=processed,
                                  bytes=source.stat().st_size, fps=reader.replay_fps)
        finally:
            reader.tutup()
    return sources


def run(args):
    if os.name != "nt":
        raise RuntimeError("Pengambilan bukti ini memakai launcher Windows pada laptop Dhani.")
    if launcher.backend_already_running():
        raise RuntimeError("Hentikan backend lama secara normal sebelum mengambil data uji.")
    if not launcher.PYTHON.is_file():
        raise RuntimeError(f"Python lingkungan proyek belum ditemukan: {launcher.PYTHON}")
    config_path = args.runtime_config or launcher.CONFIG
    config, control, control_path, camera_path, provider = checked_base_config(config_path)
    if any(not p.is_file() for p in launcher.VIDEO_FILES.values()):
        missing = [str(p) for p in launcher.VIDEO_FILES.values() if not p.is_file()]
        raise FileNotFoundError("MP4 lokal belum ditemukan: " + ", ".join(missing))
    if not launcher.WEIGHTS.is_file():
        raise FileNotFoundError(f"Bobot belum ditemukan: {launcher.WEIGHTS}")
    sources = inspect_sources(camera_path, control)
    launcher.CONFIG = config_path
    launcher.SSH_ALIAS = args.ssh_alias
    print("Siapkan ESP32 prototipe meja. Sambungkan ke broker yang sama dan nyalakan OLED.")
    firmware = args.firmware or input("Versi/commit firmware yang benar-benar dipasang pada ESP32: ").strip()
    if not firmware:
        raise ValueError("Isi versi firmware dari perangkat atau catatan flashing.")
    if args.dashboard:
        launcher.start_dashboard_tunnel()
    env = launcher.prepare_env(video_mode=True, upload_media=args.dashboard)
    if args.dashboard and not env.get("SMARTTRAFFIC_MEDIA_UPLOAD_URL"):
        raise RuntimeError("Upload dashboard diminta tetapi token belum tersedia.")

    evidence = ROOT / "data/outputs/w15-dhani"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    folder = evidence / f"w15-{stamp}"
    folder.mkdir(parents=True)
    (folder / "bukti-visual").mkdir()
    fw_source = ROOT / "firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino"
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                          text=True, check=True, timeout=7).stdout.strip()
    metadata = dict(
        mulai_utc=utc_now(), repo_commit=head, runtime_config_sha256=sha(config_path),
        penyedia_sha256=sha(provider), kendali_sha256=sha(control_path),
        profil_kamera_sha256=sha(camera_path), bobot_sha256=launcher.MODEL_SHA256,
        firmware_terpasang_laporan_operator=firmware,
        firmware_checkout_sha256=sha(fw_source) if fw_source.is_file() else None,
        controller_id=control["controller_id"], versi_kendali=control["control_config_version"],
        target_respons_ms=control["timing"]["response_target_ms"],
        toleransi_durasi_ms=control["timing"].get("timing_tolerance_ms"),
        statis_per_fase={phase: control["phases"][phase]["green"]["static_s"]
                        for phase in control["phase_order"]},
        sumber="mp4_lokal", video=sources,
        upload_dashboard=args.dashboard, media_bukti=str(folder / "bukti-visual"),
        profil={},
    )
    dump_json(folder / "run.json", metadata)
    print(f"Bukti sesi: {folder}")
    failure = None
    try:
        run_profile(args, config, "acuan", env, folder, control["phase_order"], metadata)
        records = read_records(folder / "acuan/giliran.jsonl")
        last_session = next((r["session_id"] for r in reversed(records) if r.get("session_id")), None)
        sessions = [last_session] if last_session else []
        if sessions and args.jeda_cadangan:
            gap = metadata["jeda_backend"] = dict(mulai_utc=utc_now(), sesi_sebelum_jeda=sessions)
            print(f"Backend uji dijeda {args.jeda_cadangan} detik. Rekam transisi ke cadangan.")
            try:
                time.sleep(args.jeda_cadangan)
            finally:
                gap["selesai_utc"] = utc_now()
        run_profile(args, config, "kandidat", env, folder, control["phase_order"], metadata)
    except (Exception, KeyboardInterrupt) as exc:
        failure = str(exc) or exc.__class__.__name__
        metadata["pengambilan_terhenti"] = failure
        print(f"Pengambilan bukti terhenti: {failure}", file=sys.stderr)
    finally:
        metadata["selesai_utc"] = utc_now()
        dump_json(folder / "run.json", metadata)
    collect(folder, args.ssh_alias)
    complete = bool(metadata["profil"]) and all(
        item.get("target_giliran_terpenuhi") for item in metadata["profil"].values()
    )
    return 1 if failure or not complete else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dashboard", action="store_true",
                        help="aktifkan unggah ke dashboard melalui tunnel SSH Django")
    parser.add_argument("--firmware", help="versi firmware ESP32 fisik yang dilaporkan operator")
    parser.add_argument("--putaran", type=int, default=1, help="minimum giliran adaptif lengkap per fase per profil")
    parser.add_argument("--timeout", type=int, default=240, help="batas detik tiap profil termasuk startup")
    parser.add_argument("--jeda-cadangan", type=int, default=90, help="detik backend uji dijeda di antara profil; 0 melewati skenario")
    parser.add_argument("--runtime-config", type=Path, help="konfigurasi yang sudah dipakai launcher, bila lokasinya berbeda")
    parser.add_argument("--ssh-alias", default="smarttraffic-vps")
    parser.add_argument("--rekap", type=Path, help="ulang kueri dan kemas ulang bukti dari folder run yang sudah ada")
    args = parser.parse_args()
    if not KNOWN_ID.fullmatch(args.ssh_alias) or args.ssh_alias.startswith("-"):
        parser.error("Alias SSH tidak sah.")
    if args.putaran < 1 or args.timeout < 30 or args.jeda_cadangan < 0:
        parser.error("Isi putaran > 0, timeout >= 30, dan jeda-cadangan >= 0.")
    try:
        if args.rekap:
            collect(args.rekap.resolve(), args.ssh_alias)
            return 0
        return run(args)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"Gagal: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
