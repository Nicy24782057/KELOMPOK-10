"""Rekap W13 dari hasil YOLO dan CSV acuan pengamatan yang disinkronkan."""
import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys


KATEGORI = ("singkat", "rendah", "sedang", "tinggi")
KELAS = ("car", "motorcycle", "bus", "truck")
ACUAN_ANGKA_TUNGGAL = {"tercatat", "dikonfirmasi_pengamat"}
IDENTITAS_FRAME = ("phase", "camera_id", "roi_version", "recording_date",
                   "frame_source_ts", "frame_offset_s", "length_m", "lanes")
HASIL_LAYANAN = ("selesai_dalam_durasi", "melebihi_durasi", "belum_pasti")
KOLOM_EVALUASI = (
    "manual_density_k", "manual_density_min_k", "manual_density_max_k",
    "selisih_absolut", "parameter_version", "manual_category", "ai_category",
    "evaluated_green_s", "green_s_dari_ai", "status_cakupan_durasi_ai",
    "completion_within_evaluated_green", "service_time_evaluated_s", "basis_layanan_evaluasi",
)


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def baca_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def tulis_csv(path, rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def keputusan(params, count):
    k = 1000 * count / (params.panjang_roi * params.lajur)
    return params.hitung(k, vehicle_count=count)


def nilai_manual(row, param):
    status = row["manual_count_status"]
    if status in ACUAN_ANGKA_TUNGGAL:
        count = int(row["manual_total"])
        classes = [int(row[f"manual_{kind}"]) for kind in KELAS]
        if min(classes) < 0 or count != sum(classes):
            raise ValueError(f"{row['sample_id']}: hitungan manual dan rincian kelas berbeda.")
        output = keputusan(param, count)
        row.update(
            manual_density_k=round(output["k"], 6),
            selisih_absolut=abs(int(row["ai_total"]) - count),
            status_pasangan="hitungan_dan_kategori",
        )
        return output
    if status == "rentang_tercatat":
        lower = int(row["manual_total_min"])
        upper = int(row["manual_total_max"])
        if not 0 <= lower < upper:
            raise ValueError(f"{row['sample_id']}: batas rentang manual tidak sah.")
        first, last = keputusan(param, lower), keputusan(param, upper)
        row.update(manual_density_min_k=round(first["k"], 6), manual_density_max_k=round(last["k"], 6))
        if first["kategori"] == last["kategori"]:
            row["status_pasangan"] = "kategori_dari_rentang"
            return first
    return None


def durasi_layanan(row):
    status = row["completion_status"]
    if status == "empty_verified":
        if int(row["manual_total"]) or int(row["initial_queue_count"]):
            raise ValueError(f"{row['sample_id']}: status kosong bertentangan dengan hitungan.")
        return 0.0, "empty_verified"
    if status == "complete_green" and row["service_reported_max_s"] != "":
        return float(row["service_reported_max_s"]), "batas_atas_catatan"
    if status in {"complete_green", "complete_later_green"} and row["service_time_s"] != "":
        return float(row["service_time_s"]), "waktu_layanan_tercatat"
    return None, ""


def status_layanan(time, allocation):
    if time is None:
        return "belum_pasti"
    return "selesai_dalam_durasi" if time <= allocation else "melebihi_durasi"


def gabung_acuan(results, references):
    by_id = {row["sample_id"]: row for row in references}
    ids = {row["sample_id"] for row in results}
    if len(results) != len(references) or len(by_id) != len(references) or ids != set(by_id):
        raise ValueError("Daftar ID acuan berbeda dari keluaran inferensi.")
    rows = []
    for result in results:
        reference = by_id[result["sample_id"]]
        if any(result[field] != reference[field] for field in IDENTITAS_FRAME):
            raise ValueError(f"{result['sample_id']}: identitas frame acuan berbeda.")
        row = dict(result)
        # Salin acuan manual, layanan, dan status review. Metadata inferensi mengikuti hasil YOLO.
        for field in reference:
            if field.startswith(("manual_", "service_", "completion_", "initial_")) or field in {
                "notes", "review_status", "review_status_asal", "catatan_pengamatan_asli",
                "last_vehicle_reported_ts", "observation_limit_reason", "observation_limit_reason_asal",
            }:
                row[field] = reference[field]
        row.update(dict.fromkeys(KOLOM_EVALUASI, ""))
        row.update(
            status_pasangan="acuan_manual_angka_tunggal_tidak_tersedia",
            status_cakupan="kategori_manual_tidak_tersedia",
            frame_valid="false",
            invalid_reason="acuan_manual_angka_tunggal_tidak_tersedia",
            status_periksa_frame="acuan_manual_terbatas",
            catatan_waktu_frame=(
                "selang_25_detik_sebelum_hijau_dicatat"
                if row["sample_id"] == "W13-C-SIANG-05" else ""
            ),
        )
        rows.append(row)
    return rows


def evaluasi(rows, control, params):
    for row in rows:
        if row["ai_valid"] != "true":
            row.update(status_pasangan="inferensi_tidak_sah", status_cakupan="inferensi_tidak_sah",
                       invalid_reason=row["ai_reason"] or "inferensi_tidak_sah")
            continue
        phase = row["phase"]
        param = params[phase]
        conf = control["phases"][phase]
        geometry = conf["observation_example"]
        if (row["camera_id"], row["roi_version"], float(row["length_m"]), int(row["lanes"])) != (
            conf["camera_id"], geometry["roi_version"], param.panjang_roi, param.lajur
        ):
            raise ValueError(f"{row['sample_id']}: geometri sampel berbeda dari kendali.")
        ai = keputusan(param, int(row["ai_total"]))
        row.update(parameter_version=param.versi, ai_category=ai["kategori"],
                   green_s_dari_ai=ai["durasi_hijau_detik"])
        manual = nilai_manual(row, param)
        if manual is None:
            continue
        if row["status_pasangan"] == "hitungan_dan_kategori":
            row.update(frame_valid="true", invalid_reason="", status_periksa_frame="id_dan_offset_acuan_cocok")
        else:
            row.update(invalid_reason="hitungan_manual_berupa_rentang",
                       status_periksa_frame="id_dan_offset_cocok_hitungan_rentang")
        service, basis = durasi_layanan(row)
        evaluated = manual["durasi_hijau_detik"]
        rule_status = status_layanan(service, evaluated)
        ai_status = status_layanan(service, ai["durasi_hijau_detik"])
        row.update(
            manual_category=manual["kategori"],
            evaluated_green_s=evaluated,
            status_cakupan=rule_status,
            status_cakupan_durasi_ai=ai_status,
            service_time_evaluated_s=service if service is not None else "",
            basis_layanan_evaluasi=basis,
            completion_within_evaluated_green=(
                str(rule_status == "selesai_dalam_durasi").lower() if service is not None else ""
            ),
        )


def rekap(rows):
    metrics, coverage = [], []
    for phase in ("A", "B", "C", "SEMUA"):
        samples = [row for row in rows if phase == "SEMUA" or row["phase"] == phase]
        counted = [row for row in samples if row["status_pasangan"] == "hitungan_dan_kategori"]
        paired = [row for row in samples if row["manual_category"] and row["ai_category"]]
        manual_sum = sum(int(row["manual_total"]) for row in counted)
        abs_error = sum(row["selisih_absolut"] for row in counted)
        matrix = Counter((row["manual_category"], row["ai_category"]) for row in paired)
        correct = sum(matrix[category, category] for category in KATEGORI)
        metrics.append({
            "phase": phase, "jumlah_sampel": len(samples),
            "hasil_inferensi": sum(row["ai_valid"] == "true" for row in samples),
            "n_pasangan_hitungan": len(counted), "total_manual_pasangan": manual_sum,
            "total_ai_pasangan": sum(int(row["ai_total"]) for row in counted),
            "total_selisih_absolut": abs_error,
            "mae_kendaraan": round(abs_error / len(counted), 4) if counted else "",
            "e_n_pct": round(100 * abs_error / manual_sum, 4) if manual_sum else "",
            "n_pasangan_kategori": len(paired), "kategori_cocok": correct,
            "kategori_cocok_pct": round(100 * correct / len(paired), 4) if paired else "",
            **{f"manual_{manual}_ai_{ai}": matrix[manual, ai]
               for manual in KATEGORI for ai in KATEGORI},
        })
        for category in (*KATEGORI, "semua"):
            group = [row for row in paired if category == "semua" or row["manual_category"] == category]
            for scope, field in (("durasi_kategori_manual", "status_cakupan"),
                                 ("durasi_keluaran_ai", "status_cakupan_durasi_ai")):
                outcomes = Counter(row[field] for row in group)
                coverage.append({
                    "phase": phase, "kategori_manual": category, "dasar_durasi": scope,
                    "jumlah_sampel": len(group),
                    **{name: outcomes[name] for name in HASIL_LAYANAN},
                    "cakupan_pct": round(100 * outcomes["selesai_dalam_durasi"] / len(group), 4) if group else "",
                })
    return metrics, coverage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "results", "control", "acuan"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve()))
    from backend.aturan_durasi import muat_parameter

    summary_path = args.results / "ringkasan.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    control = json.loads(args.control.read_text(encoding="utf-8-sig"))
    if sha256(args.control) != summary["kendali_sha256"]:
        raise ValueError("Hash parameter berbeda dari run laptop.")
    params = muat_parameter(args.control, offline=True)
    path = args.results / "evaluasi-sampel.csv"
    rows = gabung_acuan(baca_csv(path), baca_csv(args.acuan))
    evaluasi(rows, control, params)
    metrics, coverage = rekap(rows)
    tulis_csv(path, rows)
    tulis_csv(args.results / "rekap-ai-per-kamera.csv", metrics)
    tulis_csv(args.results / "rekap-cakupan.csv", coverage)
    summary.update(
        status_laporan="final_untuk_review",
        cakupan="dihitung_dengan_parameter_draf_run_laptop",
        dataset_final_sha256=sha256(args.acuan),
        aturan_durasi_sha256=sha256(args.repo / "backend" / "aturan_durasi.py"),
        status_pasangan=dict(Counter(row["status_pasangan"] for row in rows)),
        n_pasangan_hitungan=metrics[-1]["n_pasangan_hitungan"],
        n_pasangan_kategori=metrics[-1]["n_pasangan_kategori"],
        dasar_waktu_layanan="pakai batas atas catatan untuk selesai pada hijau pertama",
        cakupan_termasuk_layanan_belum_pasti_dalam_penyebut=True,
        catatan=("Hasil memakai catatan pengamatan yang disinkronkan. "
                 "Jeroni Siang 05 termasuk rekap dengan catatan selang 25 detik. "
                 "Rentang APPI Pagi 03 masuk rekap kategori dan cakupan karena kedua batas "
                 "menghasilkan kategori dan durasi sama."),
    )
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
