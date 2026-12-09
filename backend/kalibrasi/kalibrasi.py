"""S04-W09-T02: kalibrasi offline; tidak mengirim perintah ke ESP32."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from collections import defaultdict

import numpy as np
import sklearn
from sklearn.cluster import KMeans

CATEGORIES = ('rendah', 'sedang', 'tinggi')
SETTINGS = dict(random_state=42, n_init=20, max_iter=300, tol=1e-4)
REPORT = 'docs/kalibrasi/hasil-kalibrasi.md'
VERSION = 's04-w09-t02-draft-v2'


def category(k, k1, k2):
    return CATEGORIES[0 if k < k1 else 1 if k < k2 else 2]


def coverage(rows, seconds):
    if not rows or seconds is None:
        return None, 0
    successes = sum(r['service'] is not None and r['service'] <= seconds for r in rows)
    return 100 * successes / len(rows), successes


def candidate(rows):
    n = len(rows)
    values = sorted(r['service'] for r in rows if r['service'] is not None)
    rank = (9 * n + 9) // 10
    if not n or len(values) < rank:
        return None, rank, 'belum_tervalidasi'
    return math.ceil(values[rank - 1]), rank, ('P90 nearest-rank' if len(values) == n else 'cakupan dengan penyebut seluruh sampel')


def read_rows(path, cameras):
    groups = defaultdict(list)
    ids = set()
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            sid, phase = row['id_siklus'], row['fase_virtual']
            if not sid or sid in ids or phase not in cameras:
                raise ValueError(f'ID duplikat/kosong atau fase tidak dikenal: {sid}')
            ids.add(sid)
            if row['id_kamera'] != f'CAM-{phase}':
                raise ValueError(f'ID kamera tidak konsisten: {sid}')
            c = cameras[phase]
            n = int(row['jumlah_kendaraan_frame'])
            length, lanes = float(row['panjang_roi_m']), int(row['jumlah_lajur'])
            if n < 0 or not math.isfinite(length) or length <= 0 or lanes <= 0:
                raise ValueError(f'Hitungan/ROI tidak sah: {sid}')
            if (length, lanes) != (c['length_m'], c['lanes']):
                raise ValueError(f'ROI berbeda dari konfigurasi W06: {sid}')
            status = row['status_penyelesaian']
            # complete_green dalam CSV ini adalah laporan pengamat, bukan audit video independen.
            service = None
            if status == 'empty_verified':
                if n != 0 or int(row['jumlah_kelompok_awal']) != 0:
                    raise ValueError(f'Status empty_verified mensyaratkan hitungan manual dan kelompok awal sama-sama 0: {sid}')
                service = 0.0
            elif status in ('complete_green', 'complete_later_green'):
                if int(row['jumlah_kelompok_awal']) != n:
                    raise ValueError(f'Kelompok awal berbeda dari hitungan manual: {sid}')
                service = float(row['waktu_layanan_detik'])
                if not math.isfinite(service) or service < 0:
                    raise ValueError(f'Waktu layanan tidak sah: {sid}')
                if status == 'complete_green' and service > float(row['lama_hijau_detik']):
                    raise ValueError(f'Layanan melampaui interval hijau: {sid}')
            groups[phase].append(dict(id=sid, n=n, k=1000*n/(length*lanes), service=service, status=status))
    if set(groups) != set(cameras):
        raise ValueError('Data tiap fase wajib tersedia.')
    return groups


def calculate(rows, lo, hi):
    if len({r['k'] for r in rows}) < 3:
        raise ValueError('Perlu minimal tiga nilai kepadatan berbeda.')
    x = np.array([r['k'] for r in rows], dtype=float).reshape(-1, 1)
    model = KMeans(n_clusters=3, **SETTINGS).fit(x)
    centers = sorted(float(c) for c in model.cluster_centers_.ravel())
    if not 0 <= centers[0] < centers[1] < centers[2]:
        raise ValueError('Pusat K-means tidak berbeda atau tidak sah.')
    k1, k2 = (centers[0]+centers[1])/2, (centers[1]+centers[2])/2
    buckets = {name: [] for name in CATEGORIES}
    label_order = {int(label): CATEGORIES[i] for i, label in enumerate(np.argsort(model.cluster_centers_.ravel()))}
    for row, label in zip(rows, model.labels_):
        name = category(row['k'], k1, k2)
        row['cluster'] = label_order[int(label)]
        row['category'] = name
        buckets[name].append(row)
    if len(set(model.labels_)) != 3 or any(not b for b in buckets.values()):
        raise ValueError('Kelompok kosong.')
    stats = {}
    previous = None
    for name, bucket in buckets.items():
        raw, rank, method = candidate(bucket)
        proposed = None if raw is None or (name != 'rendah' and previous is None) else max(raw, previous or 0)
        previous = proposed
        final = None if proposed is None else min(hi, max(lo, proposed))
        cov, success = coverage(bucket, final)
        raw_cov, _ = coverage(bucket, raw)
        stats[name] = dict(n=len(bucket), complete=sum(r['service'] is not None for r in bucket), rank=rank,
                           method=method, raw_s=raw, raw_coverage_pct=raw_cov, proposed_s=proposed,
                           final_s=final, success=success, coverage_pct=cov,
                           meets_numeric_target=(cov is not None and success*10 >= len(bucket)*9),
                           status='provisional_evidence_pending')
    clusters = {name: [r for r in rows if r['cluster'] == name] for name in CATEGORIES}
    return dict(centers=centers, k1=k1, k2=k2, clusters=clusters, buckets=buckets, stats=stats)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    p.add_argument('--out-root', type=Path, default=None)
    args = p.parse_args()
    root, out = args.root, args.out_root or args.root
    dataset = root/'data/kalibrasi/observasi.csv'
    camera_doc = json.loads((root/'configs/cameras.w06-test.json').read_text(encoding='utf-8'))
    config = json.loads((root/'configs/control.example.json').read_text(encoding='utf-8'))
    cameras = camera_doc['cameras']
    groups = read_rows(dataset, cameras)
    digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
    config.update(example_only=False, runtime_enabled=False, config_status='draft_unverified', control_config_version=VERSION)
    config['notes'] = [
        'Draf offline dari rekap 90 siklus kalibrasi yang diselaraskan dengan audit W08-T01.',
        'Batas 5–40 s berasal dari control.example.json, sementara untuk simulasi; belum disepakati/diuji.',
        'Statis kandidat = durasi akhir kategori tertinggi per fase; belum diverifikasi di ESP32.',
        'MQTT dan timing contoh belum dikonfigurasi untuk operasi; runtime_enabled tetap false.',
        'Rekap dan konfirmasi PIC mendukung pengukuran, tetapi video/frame/anotasi belum diaudit independen.',
    ]
    report = ['# Hasil kalibrasi S04-W09-T02', '', '**PIC:** Putu Radit Ardika  ', f'**Versi kandidat:** `{VERSION}`  ', '**Status:** Draft offline; belum dibekukan untuk operasi.', '',
              '## 1. Sumber dan metode', '',
              '- `data/kalibrasi/observasi.csv`: data rekap 90 siklus (30 per kamera), berdasarkan konfirmasi PIC tanggal 8 Desember 2026. SHA-256: `'+digest+'`.',
              '- `docs/pengujian/rekap-kalibrasi-cctv.md`; `configs/cameras.w06-test.json`; `docs/perencanaan/prosedur-ai-dan-pengamatan.md` bagian 8; SRS bagian 3.4–3.5; `configs/control.example.json`.',
              '- Kalibrasi diperluas dari rencana awal 45 siklus menjadi 90 siklus. Pengujian terpisah direncanakan memakai 45 siklus dari hari rekaman berbeda.',
              '- Kepadatan manual k = 1000 × N / (L × m), satuan kendaraan/km/lajur. Panjang dan jumlah lajur sesuai konfigurasi W06; geometry_verified masih false.',
              f'- K-means 1D, 3 klaster, seed 42, n_init 20, max_iter 300, tol 0.0001; scikit-learn {sklearn.__version__}, numpy {np.__version__}. K1/K2 adalah titik tengah pusat terurut. Kategori mengikuti batas K1/K2.',
              '- P90 nearest-rank: r = ceil(0,90 × n), kandidat ceil(T[r]). Untuk data belum pasti, n tetap mencakup seluruh sampel; kandidat hanya tersedia jika cukup penyelesaian dilaporkan lengkap. Cakupan = sukses/n × 100%.',
              '- [Audit W08](../../evidence/S04/audit-W08-T01-90-siklus.csv) mencatat konfirmasi Pingit pagi siklus 6. Frame 13:59:55, perkiraan awal hijau 14:00:00, dan waktu layanan 16 detik. Cakupan dihitung dari data kalibrasi yang dicatat pengamat.', '',
              '## 2. Batas durasi dan statis cadangan', '',
              'Batas sementara diambil dari fixture `configs/control.example.json` (5–40 detik untuk semua fase), bukan batas hasil uji atau persetujuan tim. Kandidat disusun monoton, lalu dibatasi. Statis sementara dipilih sebesar durasi akhir kategori tertinggi untuk tidak lebih pendek dari kandidat adaptif pada fase yang sama; dasar ini hanya untuk usulan prototipe. Ramdhani harus menyepakati dan menguji statis lokal W09-T04; tidak boleh diaktifkan sebelum diverifikasi.', '',
              '## 3. Hasil per CCTV', '']
    for phase in sorted(groups):
        ph, cam = config['phases'][phase], cameras[phase]
        green = ph['green']; lo, hi = green['min_s'], green['max_s']
        if not 0 < lo <= hi:
            raise ValueError('Batas durasi tidak sah')
        result = calculate(groups[phase], lo, hi); stats = result['stats']
        base = stats['rendah']['proposed_s']
        proposals = {c: stats[c]['proposed_s'] for c in CATEGORIES}
        finals = {c: stats[c]['final_s'] for c in CATEGORIES}
        static = finals['tinggi']
        static_cov, static_success = coverage(groups[phase], static)
        green.update(base_s=base, add_s={c: None if base is None or proposals[c] is None else proposals[c]-base for c in CATEGORIES},
                     category_s=proposals, final_category_s=finals, static_s=static, static_verified=False,
                     bounds_status='example_pending_approval', static_basis='max_final_category_duration_provisional')
        ph.update(camera_id=cam['camera_id'], config_version=camera_doc['config_version'], parameter_version=f'{VERSION}-{phase}', parameter_status='draft_unverified')
        ph['observation_example'].update(length_m=cam['length_m'], lanes=cam['lanes'], geometry_verified=cam['geometry_verified'], roi_version=cam['roi_version'])
        ph['thresholds'].update(k1=result['k1'], k2=result['k2'])
        ph['calibration'].update(dataset_version='observasi-sha256-'+digest, dataset_path='data/kalibrasi/observasi.csv', report_path=REPORT,
                                 cluster_centers=result['centers'], cluster_sizes=[len(result['clusters'][c]) for c in CATEGORIES],
                                 kmeans_settings=SETTINGS, sklearn_version=sklearn.__version__, numpy_version=np.__version__,
                                 coverage_final_by_category={c: stats[c]['coverage_pct'] for c in CATEGORIES},
                                 coverage_status='conditional_on_observer_report', category_details=stats,
                                 static_coverage_pct=static_cov, parameter_frozen_for_runtime=False)
        report += [f'### CAM-{phase} — {cam["location"]}', '', f'ROI {cam["length_m"]} m; {cam["lanes"]} lajur. Sampel: {len(groups[phase])}.', '',
                   '| Klaster | Pusat | Jumlah | Rentang kepadatan |', '|---|---:|---:|---|']
        for c, center in zip(CATEGORIES, result['centers']):
            members=result['clusters'][c]; ks=[r['k'] for r in members]
            report.append(f'| {c} | {center:.6f} | {len(members)} | {min(ks):.6f}–{max(ks):.6f} |')
        report += ['', f'K1 = {result["k1"]:.9f}; K2 = {result["k2"]:.9f} (JSON menyimpan presisi float).', '',
                   '| Kategori | n | Lengkap menurut rekap | Rank | Metode | Kandidat (s) | Usulan monoton (s) | Akhir (s) | Sukses/n | Cakupan bersyarat | Target numerik |',
                   '|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|']
        for c, s in stats.items():
            cov = '—' if s['coverage_pct'] is None else f'{s["coverage_pct"]:.2f}%'
            report.append(f'| {c} | {s["n"]} | {s["complete"]} | {s["rank"]} | {s["method"]} | {s["raw_s"]} | {s["proposed_s"]} | {s["final_s"]} | {s["success"]}/{s["n"]} | {cov} | {"tercapai" if s["meets_numeric_target"] else "belum"} |')
        report += ['', f'Waktu dasar = {base} s; tambahan = {green["add_s"]}; batas = {lo}–{hi} s (sementara); statis usulan = {static} s ({static_success}/{len(groups[phase])} menurut rekap, belum uji perangkat).', '',
                   '#### Anggota kelompok dan data layanan', '', '| ID siklus | N manual | k | Klaster | Kategori aturan | T (s) | Status sumber |', '|---|---:|---:|---|---|---:|---|']
        for r in sorted(groups[phase], key=lambda r:(r['k'], r['id'])):
            t='—' if r['service'] is None else f'{r["service"]:g}'
            report.append(f'| {r["id"]} | {r["n"]} | {r["k"]:.6f} | {r["cluster"]} | {r["category"]} | {t} | {r["status"]} |')
        report += ['', 'Status parameter fase: belum tervalidasi operasional; cek frame/ROI, bukti kelompok awal, keterwakilan sampel, batas durasi dan statis lokal.']
        if phase=='B': report += ['Kategori tinggi hanya dua sampel; cakupan 100% pada dua sampel tidak menunjukkan keterwakilan yang kuat.']
        report += ['']
    report += ['## 4. Pembekuan dan batas penggunaan', '', 'Versi ini menyimpan kandidat yang dapat direproduksi, belum menjadi parameter beku yang disetujui. `runtime_enabled=false`, `static_verified=false`, `parameter_status=draft_unverified`. Konfigurasi tidak boleh dipakai mengendalikan lampu sampai seluruh gate proyek dipenuhi. Lakukan W09-T03 pada kandidat secara offline, W09-T04 untuk statis perangkat, serta evaluasi terpisah tanpa tuning pada data pengujian.', '', '## 5. Reproduksi', '', 'Dari root repository, jalankan `python -m pip install -r backend/kalibrasi/requirements.txt` lalu `python backend/kalibrasi/kalibrasi.py`. Program menghasilkan dokumen ini dan `configs/control.json`. Jangan jalankan pada konfigurasi operasi; simpan versi dan review diff terlebih dahulu.', '']
    for path, content in [(out/REPORT, '\n'.join(report)), (out/'configs/control.json', json.dumps(config, ensure_ascii=False, indent=2, allow_nan=False)+'\n')]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    print('Kalibrasi offline selesai:', len(groups), 'fase,', sum(map(len, groups.values())), 'sampel.')
    for phase, ph in config['phases'].items():
        print(phase, ph['thresholds'], ph['green']['final_category_s'], ph['calibration']['coverage_final_by_category'])


if __name__ == '__main__':
    main()
