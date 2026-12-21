"""Kumpulkan bukti S05 dari log kendali, InfluxDB, Node-RED dan Django."""
import argparse
import csv
import hashlib
import io
import json
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from getpass import getpass
from http.cookiejar import CookieJar
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen


ORIGIN = "https://smarttrafficiot.my.id"
PATH_CONFIG = "data/outputs/lokal/backend-relay-rtx2050.json"
IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}\Z")


def id_aman(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("ID sesi, kamera, pengukuran atau SSH tidak valid.")
    return value


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def file_state(root, provided, configuration):
    if provided:
        return root / provided
    config = root / configuration
    if not config.exists() and str(configuration) == PATH_CONFIG:
        config = root / "configs/mqtt/backend.json"
    return root / json_file(config)["state_path"]


def rekam_giliran(root, state, session):
    state = state.resolve()
    if not (root / "backend/kendali/telusuri.py").is_file():
        raise ValueError("--repo harus menunjuk ke direktori SmartTraffic.")
    sys.path.insert(0, str(root))
    from backend.kendali.telusuri import telusuri

    records = []
    with state.open(encoding="utf-8-sig") as stream:
        for raw in stream:
            if raw.endswith("\n") and raw.strip():
                records.append(json.loads(raw))
    if session is None:
        session = next(
            (item["session_id"] for item in reversed(records)
             if item.get("jenis") == "status" and
             (item.get("status") or {}).get("event") == "green_started"), None,
        )
    id_aman(session)
    frame_ages = []
    for item in records:
        if item.get("session_id") != session or item.get("jenis") != "giliran":
            continue
        measurement = item.get("measurement") or {}
        keys = ("camera_id", "phase", "turn_id", "frame_id", "valid", "reason",
                "frame_age_basis", "frame_age_ms", "source_age_known", "config_version")
        if measurement.get("camera_id"):
            frame_ages.append({key: measurement.get(key) for key in keys})
    return session, telusuri(records, session_id=session), frame_ages


def cocok_adaptif(row):
    return (row["green_started_mode"] == "adaptive" and row["ack_accepted"] is True
            and bool(row["plan_id"]) and row["plan_id"] == row["lock_plan_id"]
            == row["green_started_plan_id"] and row["durasi_aktual_s"] is not None
            and row["selisih_dari_rencana_ms"] is not None)


def ringkas_jejak(rows):
    adaptive = [r for r in rows if cocok_adaptif(r)]
    pingit = [r for r in adaptive if r["phase"] == "B" and r["length_m"] == 36 and r["lanes"] == 2]
    fallback = [r for r in rows if (r["green_started_mode"] == "static"
                and r["lock_mode"] == "static" and not r["green_started_plan_id"]
                and r["alasan"] and r["durasi_aktual_s"] is not None)]
    recovery = [(r["turn_id"], next_row["turn_id"]) for r, next_row in zip(rows, rows[1:])
                if r in fallback and next_row in adaptive and next_row["turn_id"] == r["turn_id"] + 1]
    cycle = next(([r["turn_id"] for r in batch] for batch in
                  (rows[i:i+4] for i in range(len(rows) - 3))
                  if [r["phase"] for r in batch] == ["A", "B", "C", "A"]
                  and all(r in adaptive for r in batch)
                  and batch[-1]["turn_id"] == batch[0]["turn_id"] + 3), [])
    return {
        "giliran_terbaca": len(rows),
        "putaran_adaptif_ABCA": cycle,
        "giliran_adaptif_dengan_durasi": [r["turn_id"] for r in adaptive],
        "giliran_pingit_36m_2lajur": [r["turn_id"] for r in pingit],
        "giliran_statis_dengan_alasan": [r["turn_id"] for r in fallback],
        "pemulihan_giliran_berikutnya": recovery,
    }


def identitas_giliran_a(rows, turn):
    choices = [row for row in rows if row["phase"] == "A" and cocok_adaptif(row)
               and row["frame_id"] and row["measurement_id"]]
    if turn is not None:
        choices = [r for r in choices if r["turn_id"] == turn]
    if not choices:
        raise ValueError("Belum ada giliran adaptif APPI dengan frame resmi pada sesi ini.")
    return choices[-1]


def tulis_csv(path, rows):
    if not rows:
        return
    with path.open("w", encoding="utf-8-sig", newline="") as writer:
        csv_writer = csv.DictWriter(writer, fieldnames=list(rows[0]))
        csv_writer.writeheader()
        csv_writer.writerows(rows)


def ssh(alias, command, stdin=""):
    done = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "--",
         id_aman(alias), shlex.join(command)],
        input=stdin, text=True, encoding="utf-8", errors="replace",
        capture_output=True, timeout=35,
    )
    if done.returncode:
        raise RuntimeError(f"SSH/perintah VPS gagal (kode {done.returncode}).")
    return done.stdout


def kueri_influx(alias, row):
    session = id_aman(row["session_id"])
    controller = id_aman(row["controller_id"])
    turn = int(row["turn_id"])
    flux = f'''from(bucket: "traffic")
  |> range(start: -48h)
  |> filter(fn: (r) => r._measurement == "traffic_events" and
      r.session_id == "{session}" and r.controller_id == "{controller}")
  |> filter(fn: (r) => contains(value: r._field, set: [
      "turn_id", "event_id", "measurement_id", "frame_id", "plan_id",
      "event", "accepted", "mode", "remaining_s", "green_s"
  ]))
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> filter(fn: (r) => exists r.turn_id and int(v: r.turn_id) == {turn})
'''
    raw = ssh(alias, ["docker", "exec", "-i", "kelompok10-influxdb", "influx", "query",
                      "--org", "kelompok-10", "--raw", "--file", "/dev/stdin"], flux)
    lines = [r for r in csv.reader(io.StringIO(raw)) if r and not r[0].startswith("#")]
    result, header = [], None
    for r in lines:
        if "_time" in r and "event_id" in r:
            header = r
        elif header and len(r) == len(header):
            entry = dict(zip(header, r))
            if entry.get("event_id"):
                result.append(entry)
    return raw, result


def baca_node_red(alias, measurement_id):
    source = """const id = process.argv[1];
fetch('http://127.0.0.1:1880/api/internal/measurement-plan/' + encodeURIComponent(id),
      {signal: AbortSignal.timeout(6000)})
  .then(async r => console.log(JSON.stringify({status:r.status, data:r.ok ? await r.json() : null})))
  .catch(() => { process.exitCode=1; });
"""
    return json.loads(ssh(alias, ["docker", "exec", "kelompok10-nodered", "node",
                                  "-e", source, id_aman(measurement_id)]))


def http(path, opener=None, body=None, csrf=None, range_header=None, media=False):
    headers = {"User-Agent": "SmartTraffic-S05-verifikasi", "Cache-Control": "no-cache"}
    data = None
    if body is not None:
        headers.update({"Origin": ORIGIN, "Referer": ORIGIN + "/",
                        "Content-Type": "application/json", "X-CSRFToken": csrf})
        data = json.dumps(body).encode()
    if range_header:
        headers["Range"] = range_header
    request = Request(ORIGIN + path, data=data, headers=headers)
    try:
        with (opener.open if opener is not None else urlopen)(request, timeout=12) as response:
            cap = 8_000_000 if media else 1_000_000
            result = response.read(cap + 1)
            if len(result) > cap:
                raise RuntimeError("Respons melampaui batas baca.")
            if media:
                return response.status, {"sha256": hashlib.sha256(result).hexdigest(),
                                         "byte": len(result)}
            return response.status, json.loads(result)
    except HTTPError as exc:
        return exc.code, None


def masuk_petugas(username):
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    status, data = http("/api/auth/csrf/", opener)
    if status != 200 or not data.get("csrf_token"):
        raise RuntimeError(f"Token CSRF dashboard tidak tersedia, HTTP {status}.")
    secret = getpass("Password akun petugas SmartTraffic: ")
    status, data = http("/api/auth/login/", opener,
                        {"username": username, "password": secret}, csrf=data["csrf_token"])
    if status != 200 or not data.get("petugas"):
        raise RuntimeError(f"Login akun petugas gagal atau izin kurang, HTTP {status}.")
    return opener


def cocok_metadata(payload, row):
    plan = payload.get("plan") or {}
    return (payload.get("measurement_id") == row["measurement_id"]
            and payload.get("frame_id") == row["frame_id"]
            and payload.get("session_id") == row["session_id"]
            and str(payload.get("turn_id")) == str(row["turn_id"])
            and payload.get("camera_id") == "cctv-A"
            and plan.get("plan_id") == row["plan_id"])


def ringkas_influx(events, row):
    by_type = {}
    for e in events:
        typ = e.get("message_type")
        if typ == "status" and e.get("event") == "green_started":
            typ = "green_started"
        if typ in ("measurement", "plan", "ack", "green_started", "trigger"):
            by_type.setdefault(typ, []).append(e)
    def check(typ, **fields):
        return any(all(x.get(k) == str(v) for k, v in fields.items()) for x in by_type.get(typ, []))
    return {
        "trigger": check("trigger", event_id=row["trigger_event_id"]),
        "measurement": check("measurement", measurement_id=row["measurement_id"], frame_id=row["frame_id"]),
        "plan": check("plan", plan_id=row["plan_id"], measurement_id=row["measurement_id"]),
        "ack": any(e.get("plan_id") == row["plan_id"] and e.get("accepted") in {"1", "1.0", "true"}
                   for e in by_type.get("ack", [])),
        "green_started": check("green_started", plan_id=row["plan_id"], measurement_id=row["measurement_id"]),
    }


def uji_dashboard(opener, row, wait_seconds):
    measurement = quote(id_aman(row["measurement_id"]))
    frame = quote(id_aman(row["frame_id"]))
    detail = "/api/instansi/pengukuran/" + measurement + "/?camera_id=cctv-A"
    frame_paths = [f"/api/instansi/{folder}/cctv-A/{frame}.jpg"
                   for folder in ("frame", "frame-replay")]
    snapshot = "/api/publik/kamera/cctv-A/snapshot.jpg"

    d_status, before_detail = http(detail, opener)
    before_metadata = (before_detail or {}).get("pengukuran") or {}
    reported_url = (before_metadata.get("frame") or {}).get("url")
    frame_path = reported_url if reported_url in frame_paths else frame_paths[0]
    f_status, before_frame = http(frame_path, opener, media=True)
    s_status, before_snapshot = http(snapshot, media=True)
    updated = False
    after_snapshot = before_snapshot
    deadline = monotonic() + wait_seconds
    while s_status == 200 and monotonic() < deadline:
        sleep(2)
        status, attempt = http(snapshot + "?bukti_s05=" + str(int(monotonic()*1000)), media=True)
        if status == 200 and attempt["sha256"] != before_snapshot["sha256"]:
            after_snapshot = attempt
            updated = True
            break
    d2_status, after_detail = http(detail, opener)
    f2_status, after_frame = http(frame_path, opener, media=True)

    rec_status, data = http("/api/instansi/rekaman/", opener)
    candidates = data.get("rekaman", []) if isinstance(data, dict) else []
    mp4 = next((r["url"] for r in candidates if r.get("camera_id") == "cctv-A"
                and r.get("nama", "").lower().endswith(".mp4")
                and r.get("url", "").startswith("/api/instansi/rekaman/cctv-A/")), None)
    video_status = http(mp4, opener, range_header="bytes=0-255", media=True)[0] if mp4 else None
    no_session = http(mp4, range_header="bytes=0-255", media=True)[0] if mp4 else None
    return {
        "http_detail_sebelum": d_status, "http_detail_sesudah": d2_status,
        "sumber_detail_sebelum": (before_detail or {}).get("sumber_detail"),
        "sumber_detail_sesudah": (after_detail or {}).get("sumber_detail"),
        "id_dashboard_cocok_sebelum": cocok_metadata(before_metadata, row),
        "id_dashboard_cocok_sesudah": cocok_metadata((after_detail or {}).get("pengukuran") or {}, row),
        "snapshot_berganti": updated,
        "snapshot_sebelum": before_snapshot, "snapshot_sesudah": after_snapshot,
        "http_frame_resmi_sebelum": f_status, "http_frame_resmi_sesudah": f2_status,
        "frame_resmi_sebelum": before_frame, "frame_resmi_sesudah": after_frame,
        "frame_resmi_tetap": f_status == f2_status == 200 and before_frame == after_frame,
        "http_daftar_rekaman_petugas": rec_status, "http_range_mp4_petugas": video_status,
        "http_range_mp4_tanpa_sesi": no_session,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--konfigurasi", type=Path, default=Path(PATH_CONFIG))
    parser.add_argument("--sesi")
    parser.add_argument("--giliran-a", type=int)
    parser.add_argument("--sumber", choices=("live", "replay"), required=True)
    parser.add_argument("--ssh", default="smarttraffic-vps")
    parser.add_argument("--petugas", help="username akun petugas")
    parser.add_argument("--firmware", help="identitas build firmware terpasang menurut operator")
    parser.add_argument("--audit-arsip", action="store_true", help="baca log lokal tanpa VPS")
    parser.add_argument("--keluaran", type=Path, default=Path("hasil-s05"))
    args = parser.parse_args()
    root = args.repo.resolve()
    run = datetime.now(timezone.utc).strftime("s05-%Y%m%dT%H%M%S%fZ")
    output = args.keluaran.resolve() / run
    output.mkdir(parents=True, exist_ok=False)
    report = {"run_id": run, "sumber_dilaporkan_operator": args.sumber,
              "firmware_dilaporkan_operator": args.firmware}
    try:
        state = file_state(root, args.state, args.konfigurasi)
        session, rows, frame_ages = rekam_giliran(root, state, args.sesi)
        report["session_id"] = session
        trace = ringkas_jejak(rows)
        report["jejak_perangkat"] = trace
        tulis_csv(output / "jejak-giliran.csv", rows)
        tulis_csv(output / "umur-frame-dari-pengukuran.csv", frame_ages)
        if not args.audit_arsip:
            row = identitas_giliran_a(rows, args.giliran_a)
            report["appi"] = {k: row[k] for k in ("turn_id", "camera_id", "frame_id", "measurement_id", "plan_id")}
            raw, events = kueri_influx(args.ssh, row)
            (output / "influx-appi.csv").write_text(raw, encoding="utf-8")
            influx = ringkas_influx(events, row)
            report["influx"] = influx
            lookup = baca_node_red(args.ssh, row["measurement_id"])
            report["nodered"] = {"http": lookup["status"],
                                 "id_cocok": cocok_metadata(lookup["data"] or {}, row)}
            if args.petugas:
                report["dashboard"] = uji_dashboard(masuk_petugas(args.petugas), row, 30)
            dash = report.get("dashboard", {})
            report["pemeriksaan_otomatis_lengkap"] = bool(
                trace["putaran_adaptif_ABCA"] and trace["giliran_pingit_36m_2lajur"]
                and trace["pemulihan_giliran_berikutnya"] and all(influx.values())
                and report["nodered"]["id_cocok"] and dash.get("id_dashboard_cocok_sebelum")
                and dash.get("id_dashboard_cocok_sesudah") and dash.get("snapshot_berganti")
                and dash.get("frame_resmi_tetap") and dash.get("http_range_mp4_petugas") == 206
                and dash.get("http_range_mp4_tanpa_sesi") == 401
            )
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError, URLError) as error:
        report["kendala"] = str(error)
    (output / "ringkasan-s05.json").write_text(json.dumps(
        report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output / "ringkasan-s05.json")
    if report.get("kendala"):
        return 2
    return 0 if args.audit_arsip or report["pemeriksaan_otomatis_lengkap"] else 3


if __name__ == "__main__":
    sys.exit(main())
