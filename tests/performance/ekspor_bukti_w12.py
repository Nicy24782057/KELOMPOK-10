"""Pisahkan hasil run W12 per PIC dari arsip atau folder keluaran ukur_w12.py."""

import argparse
import csv
import io
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from zipfile import BadZipFile, ZipFile


IDENTITAS = "run_id controller_id session_id turn_id phase camera_id measurement_id frame_id plan_id".split()
BACKEND = IDENTITAS + ("trigger_diterima_server_ts publish_plan_utc backend_sampai_publish_ms "
                       "status_publish kesimpulan alasan").split()
ESP32 = IDENTITAS + ("waktu_penguncian_ms respons_esp32_ms status_respons ack_alasan green_s "
                     "green_started_mode green_started_plan_id green_started_remaining_s "
                     "durasi_aktual_s kesimpulan alasan").split()


def baca(sumber, nama):
    if sumber.is_dir():
        langsung = sumber / nama
        path = langsung if langsung.is_file() else sumber / "rekap" / nama
        return path.read_text(encoding="utf-8-sig")
    with ZipFile(sumber) as arsip:
        pilihan = [p for p in arsip.namelist() if p.rsplit("/", 1)[-1] == nama]
        if not pilihan:
            raise FileNotFoundError(nama)
        if len(pilihan) > 1:
            raise ValueError(f"Diperlukan tepat satu {nama} dalam arsip.")
        return arsip.read(pilihan[0]).decode("utf-8-sig")


def baca_csv(sumber, nama):
    pembaca = csv.DictReader(io.StringIO(baca(sumber, nama), newline=""))
    kolom = pembaca.fieldnames
    rows = list(pembaca)
    if not kolom or len(set(kolom)) != len(kolom) or any(None in r or None in r.values() for r in rows):
        raise ValueError(f"Struktur CSV {nama} tidak sah.")
    return kolom, rows


def periksa_run(rows, run_id, nama):
    if any(row["run_id"] != run_id for row in rows):
        raise ValueError(f"{nama} mencampur beberapa run.")


def waktu(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def jendela(rows, mulai, selesai):
    if mulai is None or selesai is None:
        return []
    return [row for row in rows
            if waktu(row["start_utc"]) <= selesai and waktu(row["end_utc"]) >= mulai]


def simpan_csv(folder, nama, kolom, rows):
    with (folder / nama).open("x", encoding="utf-8", newline="") as file:
        penulis = csv.DictWriter(file, fieldnames=kolom, extrasaction="ignore", lineterminator="\n")
        penulis.writeheader()
        penulis.writerows(rows)


def ekspor(sumber, keluaran):
    sesi = json.loads(baca(sumber, "ringkasan-sesi.json"))
    konfig = json.loads(baca(sumber, "kondisi-pengujian.json"))
    run_id = sesi["run_id"]
    if konfig["run_id"] != run_id or konfig["controller_id"] != sesi["controller_id"]:
        raise ValueError("Identitas berkas kondisi dan ringkasan berbeda.")

    nama_rekap = "rekap-w12.csv"
    nama_ai = "waktu-ai.csv"
    kolom_rekap, rekap = baca_csv(sumber, nama_rekap)
    kolom_ai, ai = baca_csv(sumber, nama_ai)
    periksa_run(rekap, run_id, nama_rekap)
    periksa_run(ai, run_id, nama_ai)
    ids = {row["measurement_id"] for row in ai}
    ids_cocok = [row["measurement_id"] for row in rekap if row["status_ai"] == "cocok"]
    if (len(ids) != len(ai) or "" in ids or not set(ids_cocok) <= ids
            or len(set(ids_cocok)) != len(ids_cocok)):
        raise ValueError("Measurement ID waktu AI dan rekap tidak dapat dicocokkan secara unik.")
    if not (set(BACKEND) | set(ESP32)) <= set(kolom_rekap):
        raise ValueError("Kolom rekap backend atau ESP32 kurang.")

    mulai = waktu(sesi["awal_giliran_utc"]) if sesi.get("awal_giliran_utc") else None
    selesai = waktu(sesi["akhir_giliran_utc"]) if sesi.get("akhir_giliran_utc") else None
    hosts = {}
    hilang = []
    for host in ("windows", "vps"):
        nama = f"sumber-daya-{host}.csv"
        try:
            kolom, rows = baca_csv(sumber, nama)
        except FileNotFoundError:
            hilang.append(host)
            continue
        periksa_run(rows, run_id, nama)
        if host == "vps":
            rows = [dict(row, host="vps-ubuntu") for row in rows]
        hosts[host] = kolom, jendela(rows, mulai, selesai)

    keluaran.mkdir(parents=True, exist_ok=False)
    simpan_csv(keluaran, nama_ai, kolom_ai, ai)
    simpan_csv(keluaran, nama_rekap, kolom_rekap, rekap)
    simpan_csv(keluaran, "waktu-backend.csv", BACKEND, rekap)
    simpan_csv(keluaran, "respons-esp32.csv", ESP32, rekap)
    for host, (kolom, rows) in hosts.items():
        simpan_csv(keluaran, f"sumber-daya-{host}.csv", kolom, rows)

    hasil = {
        "run_id": run_id,
        "sesi_esp32": sesi.get("sesi_esp32"),
        "kode_git": sesi.get("kode_git"),
        "versi_kendali": sesi.get("versi_kendali"),
        "sumber_frame_ai": sesi.get("sumber_terlihat"),
        "mp4_petugas": sesi.get("mp4_petugas"),
        "firmware_dilaporkan_operator": sesi.get("firmware_dilaporkan_operator"),
        "pengambilan": sesi.get("pengambilan"),
        "status_penerimaan_arsip": sesi.get("status_penerimaan"),
        "awal_giliran_utc": sesi.get("awal_giliran_utc"),
        "akhir_giliran_utc": sesi.get("akhir_giliran_utc"),
        "giliran": len(rekap),
        "waktu_ai": len(ai),
        "waktu_ai_cocok": len(ids_cocok),
        "status_publish": Counter(r["status_publish"] for r in rekap),
        "status_respons": Counter(r["status_respons"] for r in rekap),
        "sampel_sumber_daya": {host: len(rows) for host, (_, rows) in hosts.items()},
        "berkas_sumber_daya_belum_tersedia": hilang,
    }
    (keluaran / "ringkasan-ekspor.json").write_text(
        json.dumps(hasil, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return hasil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sumber", required=True, type=Path)
    parser.add_argument("--keluaran", required=True, type=Path, help="Folder baru untuk hasil.")
    args = parser.parse_args()
    try:
        hasil = ekspor(args.sumber, args.keluaran)
    except (OSError, ValueError, KeyError, BadZipFile) as exc:
        parser.exit(1, f"Ekspor gagal: {exc}\n")
    print(f"{hasil['giliran']} giliran, {hasil['waktu_ai_cocok']} hasil AI cocok. Hasil di {args.keluaran}.")


if __name__ == "__main__":
    main()
