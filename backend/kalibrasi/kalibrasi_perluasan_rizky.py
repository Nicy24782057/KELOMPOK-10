"""Reproduksi offline K-means dan P90 dari paket serah terima Rizky."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from . import kalibrasi


ROOT = Path(__file__).resolve().parents[2]
SEEDS = (42, 0, 1, 2, 3, 4, 5, 6)
N_MINIMUM_SCENARIO = 5
CAMERAS = ("A", "B", "C")


def fit(rows, min_s, max_s):
    """Pilih pemodelan dengan inertia terkecil dari beberapa seed tetap."""
    seed_original = kalibrasi.SETTINGS["random_state"]
    best = None
    best_inertia = math.inf
    try:
        for seed in SEEDS:
            kalibrasi.SETTINGS["random_state"] = seed
            result = kalibrasi.calculate([dict(row) for row in rows], min_s, max_s)
            inertia = math.fsum(
                (row["k"] - center) ** 2
                for name, center in zip(kalibrasi.CATEGORIES, result["centers"])
                for row in result["clusters"][name]
            )
            if inertia < best_inertia - 1e-6:
                best = dict(result, seed=seed, inertia=inertia)
                best_inertia = inertia
    finally:
        kalibrasi.SETTINGS["random_state"] = seed_original
    return best


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=ROOT / "data/kalibrasi/observasi-perluasan-rizky-311.csv")
    parser.add_argument("--profil", type=Path,
                        default=ROOT / "configs/cameras.s05-integrasi.json")
    parser.add_argument("--kendali-contoh", type=Path,
                        default=ROOT / "configs/control.example.json")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "evidence/S04/kalibrasi-perluasan-rizky")
    args = parser.parse_args()
    cameras = json.loads(args.profil.read_text(encoding="utf-8"))["cameras"]
    bounds = json.loads(args.kendali_contoh.read_text(encoding="utf-8"))["phases"]
    grouped = kalibrasi.read_rows(args.input, cameras)
    with args.input.open(encoding="utf-8-sig", newline="") as stream:
        original = {row["id_siklus"]: row for row in csv.DictReader(stream)}
    digest = hashlib.sha256(args.input.read_bytes()).hexdigest()
    summary = []
    members = []
    for phase in CAMERAS:
        rows = grouped[phase]
        fit_rows = [row for row in rows if row["n"] > N_MINIMUM_SCENARIO]
        green = bounds[phase]["green"]
        result = fit(fit_rows, green["min_s"], green["max_s"])
        for name in kalibrasi.CATEGORIES:
            stats = result["stats"][name]
            bucket = result["buckets"][name]
            summary.append({
                "cctv": phase, "kategori": name,
                "k1_kendaraan_km_lajur": round(result["k1"], 9),
                "k2_kendaraan_km_lajur": round(result["k2"], 9),
                "pusat_cluster_kendaraan_km_lajur": round(
                    result["centers"][kalibrasi.CATEGORIES.index(name)], 9
                ),
                "seed_kmeans": result["seed"],
                "inertia_kmeans": round(result["inertia"], 9),
                "jumlah_siklus": stats["n"], "peringkat_p90": stats["rank"],
                "siklus_dengan_waktu_perkiraan": sum(
                    original[row["id"]]["dasar_waktu_layanan_kalibrasi"] == "perkiraan_dari_rekap"
                    for row in bucket
                ),
                "p90_waktu_layanan_detik": stats["raw_s"],
                "durasi_hijau_kandidat_detik": stats["final_s"],
                "siklus_terlayani": stats["success"], "cakupan_persen": stats["coverage_pct"],
                "sha256_input": digest,
            })
        for row in rows:
            included = row["n"] > N_MINIMUM_SCENARIO
            name = kalibrasi.category(row["k"], result["k1"], result["k2"]) if included else ""
            members.append({
                "id_siklus": row["id"], "cctv": phase, "jumlah_kendaraan_awal": row["n"],
                "kepadatan_kendaraan_km_lajur": round(row["k"], 9),
                "ikut_kmeans": included, "kategori": name,
                "kelompok_uji": "kategori_kepadatan" if included else "antrean_pendek",
                "waktu_layanan_detik": row["service"], "status_penyelesaian": row["status"],
                "dasar_waktu_layanan_kalibrasi": original[row["id"]]["dasar_waktu_layanan_kalibrasi"],
            })
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "hasil-kmeans-p90.csv", summary)
    write_csv(args.output / "kategori-per-siklus.csv", members)
    print(f"{len(members)} siklus dibaca, {sum(row['ikut_kmeans'] for row in members)} mengikuti K-means.")


if __name__ == "__main__":
    main()
