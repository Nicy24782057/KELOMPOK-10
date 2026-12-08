# Hasil kalibrasi S04-W09-T02

**PIC:** Putu Radit Ardika  
**Versi kandidat:** `s04-w09-t02-draft-v2`  
**Status:** Draft offline; belum dibekukan untuk operasi.

## 1. Sumber dan metode

- `data/kalibrasi/observasi.csv`: data rekap 90 siklus (30 per kamera), berdasarkan konfirmasi PIC tanggal 8 Desember 2026. SHA-256: `9aae4d8f2a6dae07c5a30faad2022e905a2c768c0f07a2e66696ff78b0f3fcc2`.
- `docs/pengujian/rekap-kalibrasi-cctv.md`; `configs/cameras.w06-test.json`; `docs/perencanaan/prosedur-ai-dan-pengamatan.md` bagian 8; SRS bagian 3.4–3.5; `configs/control.example.json`.
- Kalibrasi diperluas dari rencana awal 45 siklus menjadi 90 siklus. Pengujian terpisah direncanakan memakai 45 siklus dari hari rekaman berbeda.
- Kepadatan manual k = 1000 × N / (L × m), satuan kendaraan/km/lajur. Panjang dan jumlah lajur sesuai konfigurasi W06; geometry_verified masih false.
- K-means 1D, 3 klaster, seed 42, n_init 20, max_iter 300, tol 0.0001; scikit-learn 1.8.0, numpy 2.3.5. K1/K2 adalah titik tengah pusat terurut. Kategori mengikuti batas K1/K2.
- P90 nearest-rank: r = ceil(0,90 × n), kandidat ceil(T[r]). Untuk data belum pasti, n tetap mencakup seluruh sampel; kandidat hanya tersedia jika cukup penyelesaian dilaporkan lengkap. Cakupan = sukses/n × 100%.
- [Audit W08](../../evidence/S04/audit-W08-T01-90-siklus.csv) mencatat konfirmasi Pingit pagi siklus 6. Frame 13:59:55, perkiraan awal hijau 14:00:00, dan waktu layanan 16 detik. Cakupan dihitung dari data kalibrasi yang dicatat pengamat.

## 2. Batas durasi dan statis cadangan

Batas sementara diambil dari fixture `configs/control.example.json` (5–40 detik untuk semua fase), bukan batas hasil uji atau persetujuan tim. Kandidat disusun monoton, lalu dibatasi. Statis sementara dipilih sebesar durasi akhir kategori tertinggi untuk tidak lebih pendek dari kandidat adaptif pada fase yang sama; dasar ini hanya untuk usulan prototipe. Ramdhani harus menyepakati dan menguji statis lokal W09-T04; tidak boleh diaktifkan sebelum diverifikasi.

## 3. Hasil per CCTV

### CAM-A — Simpang APPI 2, Jl. Menteri Supeno

ROI 18 m; 1 lajur. Sampel: 30.

| Klaster | Pusat | Jumlah | Rentang kepadatan |
|---|---:|---:|---|
| rendah | 990.740741 | 6 | 833.333333–1166.666667 |
| sedang | 1370.370370 | 18 | 1222.222222–1500.000000 |
| tinggi | 1712.962963 | 6 | 1555.555556–1833.333333 |

K1 = 1180.555555556; K2 = 1541.666666667 (JSON menyimpan presisi float).

| Kategori | n | Lengkap menurut rekap | Rank | Metode | Kandidat (s) | Usulan monoton (s) | Akhir (s) | Sukses/n | Cakupan bersyarat | Target numerik |
|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| rendah | 6 | 6 | 6 | P90 nearest-rank | 15 | 15 | 15 | 6/6 | 100.00% | tercapai |
| sedang | 18 | 18 | 17 | P90 nearest-rank | 27 | 27 | 27 | 17/18 | 94.44% | tercapai |
| tinggi | 6 | 6 | 6 | P90 nearest-rank | 25 | 27 | 27 | 6/6 | 100.00% | tercapai |

Waktu dasar = 15 s; tambahan = {'rendah': 0, 'sedang': 12, 'tinggi': 12}; batas = 5–40 s (sementara); statis usulan = 27 s (29/30 menurut rekap, belum uji perangkat).

#### Anggota kelompok dan data layanan

| ID siklus | N manual | k | Klaster | Kategori aturan | T (s) | Status sumber |
|---|---:|---:|---|---|---:|---|
| CAM-A-SORE-05 | 15 | 833.333333 | rendah | rendah | 11 | complete_green |
| CAM-A-SORE-03 | 16 | 888.888889 | rendah | rendah | 11 | complete_green |
| CAM-A-SIANG-02 | 17 | 944.444444 | rendah | rendah | 15 | complete_green |
| CAM-A-SORE-06 | 19 | 1055.555556 | rendah | rendah | 11 | complete_green |
| CAM-A-SORE-08 | 19 | 1055.555556 | rendah | rendah | 11 | complete_green |
| CAM-A-SORE-09 | 21 | 1166.666667 | rendah | rendah | 11 | complete_green |
| CAM-A-SIANG-07 | 22 | 1222.222222 | sedang | sedang | 17 | complete_green |
| CAM-A-SIANG-03 | 23 | 1277.777778 | sedang | sedang | 15 | complete_green |
| CAM-A-SIANG-05 | 23 | 1277.777778 | sedang | sedang | 11 | complete_green |
| CAM-A-SORE-10 | 23 | 1277.777778 | sedang | sedang | 11 | complete_green |
| CAM-A-PAGI-02 | 24 | 1333.333333 | sedang | sedang | 27 | complete_green |
| CAM-A-PAGI-03 | 24 | 1333.333333 | sedang | sedang | 27 | complete_green |
| CAM-A-PAGI-05 | 24 | 1333.333333 | sedang | sedang | 27 | complete_green |
| CAM-A-PAGI-06 | 24 | 1333.333333 | sedang | sedang | 20 | complete_green |
| CAM-A-PAGI-10 | 24 | 1333.333333 | sedang | sedang | 23 | complete_green |
| CAM-A-SIANG-08 | 24 | 1333.333333 | sedang | sedang | 15 | complete_green |
| CAM-A-SIANG-06 | 25 | 1388.888889 | sedang | sedang | 15 | complete_green |
| CAM-A-SIANG-10 | 25 | 1388.888889 | sedang | sedang | 15 | complete_green |
| CAM-A-SIANG-01 | 26 | 1444.444444 | sedang | sedang | 12 | complete_green |
| CAM-A-SIANG-04 | 26 | 1444.444444 | sedang | sedang | 11 | complete_green |
| CAM-A-SORE-07 | 26 | 1444.444444 | sedang | sedang | 11 | complete_green |
| CAM-A-PAGI-04 | 27 | 1500.000000 | sedang | sedang | 28 | complete_green |
| CAM-A-PAGI-07 | 27 | 1500.000000 | sedang | sedang | 27 | complete_green |
| CAM-A-PAGI-09 | 27 | 1500.000000 | sedang | sedang | 26 | complete_green |
| CAM-A-SORE-04 | 28 | 1555.555556 | tinggi | tinggi | 11 | complete_green |
| CAM-A-SIANG-09 | 29 | 1611.111111 | tinggi | tinggi | 15 | complete_green |
| CAM-A-PAGI-08 | 31 | 1722.222222 | tinggi | tinggi | 22 | complete_green |
| CAM-A-PAGI-01 | 32 | 1777.777778 | tinggi | tinggi | 25 | complete_green |
| CAM-A-SORE-02 | 32 | 1777.777778 | tinggi | tinggi | 11 | complete_green |
| CAM-A-SORE-01 | 33 | 1833.333333 | tinggi | tinggi | 8 | complete_green |

Status parameter fase: belum tervalidasi operasional; cek frame/ROI, bukti kelompok awal, keterwakilan sampel, batas durasi dan statis lokal.

### CAM-B — Prapatan Pingit, Yogyakarta

ROI 36 m; 2 lajur. Sampel: 30.

| Klaster | Pusat | Jumlah | Rentang kepadatan |
|---|---:|---:|---|
| rendah | 194.444444 | 16 | 138.888889–250.000000 |
| sedang | 317.129630 | 12 | 277.777778–375.000000 |
| tinggi | 479.166667 | 2 | 472.222222–486.111111 |

K1 = 255.787037037; K2 = 398.148148148 (JSON menyimpan presisi float).

| Kategori | n | Lengkap menurut rekap | Rank | Metode | Kandidat (s) | Usulan monoton (s) | Akhir (s) | Sukses/n | Cakupan bersyarat | Target numerik |
|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| rendah | 16 | 16 | 15 | P90 nearest-rank | 18 | 18 | 18 | 15/16 | 93.75% | tercapai |
| sedang | 12 | 12 | 11 | P90 nearest-rank | 17 | 18 | 18 | 12/12 | 100.00% | tercapai |
| tinggi | 2 | 2 | 2 | P90 nearest-rank | 18 | 18 | 18 | 2/2 | 100.00% | tercapai |

Waktu dasar = 18 s; tambahan = {'rendah': 0, 'sedang': 0, 'tinggi': 0}; batas = 5–40 s (sementara); statis usulan = 18 s (29/30 menurut rekap, belum uji perangkat).

#### Anggota kelompok dan data layanan

| ID siklus | N manual | k | Klaster | Kategori aturan | T (s) | Status sumber |
|---|---:|---:|---|---|---:|---|
| CAM-B-PAGI-01 | 10 | 138.888889 | rendah | rendah | 14 | complete_green |
| CAM-B-SIANG-08 | 11 | 152.777778 | rendah | rendah | 16 | complete_green |
| CAM-B-PAGI-09 | 12 | 166.666667 | rendah | rendah | 17 | complete_green |
| CAM-B-SIANG-02 | 13 | 180.555556 | rendah | rendah | 16 | complete_green |
| CAM-B-SIANG-10 | 13 | 180.555556 | rendah | rendah | 17 | complete_green |
| CAM-B-SORE-02 | 13 | 180.555556 | rendah | rendah | 20 | complete_green |
| CAM-B-SORE-04 | 13 | 180.555556 | rendah | rendah | 17 | complete_green |
| CAM-B-PAGI-04 | 14 | 194.444444 | rendah | rendah | 13 | complete_green |
| CAM-B-SIANG-01 | 14 | 194.444444 | rendah | rendah | 17 | complete_green |
| CAM-B-SIANG-03 | 14 | 194.444444 | rendah | rendah | 16 | complete_green |
| CAM-B-SIANG-04 | 14 | 194.444444 | rendah | rendah | 16 | complete_green |
| CAM-B-SIANG-09 | 15 | 208.333333 | rendah | rendah | 16 | complete_green |
| CAM-B-PAGI-03 | 16 | 222.222222 | rendah | rendah | 15 | complete_green |
| CAM-B-SORE-07 | 16 | 222.222222 | rendah | rendah | 18 | complete_green |
| CAM-B-PAGI-05 | 18 | 250.000000 | rendah | rendah | 15 | complete_green |
| CAM-B-PAGI-07 | 18 | 250.000000 | rendah | rendah | 16 | complete_green |
| CAM-B-PAGI-02 | 20 | 277.777778 | sedang | sedang | 13 | complete_green |
| CAM-B-PAGI-10 | 20 | 277.777778 | sedang | sedang | 15 | complete_green |
| CAM-B-SORE-05 | 20 | 277.777778 | sedang | sedang | 14 | complete_green |
| CAM-B-PAGI-08 | 21 | 291.666667 | sedang | sedang | 16 | complete_green |
| CAM-B-SIANG-07 | 21 | 291.666667 | sedang | sedang | 16 | complete_green |
| CAM-B-SORE-01 | 21 | 291.666667 | sedang | sedang | 16 | complete_green |
| CAM-B-SORE-08 | 22 | 305.555556 | sedang | sedang | 16 | complete_green |
| CAM-B-SORE-03 | 25 | 347.222222 | sedang | sedang | 18 | complete_green |
| CAM-B-SORE-09 | 25 | 347.222222 | sedang | sedang | 17 | complete_green |
| CAM-B-SIANG-06 | 26 | 361.111111 | sedang | sedang | 17 | complete_green |
| CAM-B-SORE-06 | 26 | 361.111111 | sedang | sedang | 16 | complete_green |
| CAM-B-PAGI-06 | 27 | 375.000000 | sedang | sedang | 16 | complete_green |
| CAM-B-SORE-10 | 34 | 472.222222 | tinggi | tinggi | 16 | complete_green |
| CAM-B-SIANG-05 | 35 | 486.111111 | tinggi | tinggi | 18 | complete_green |

Status parameter fase: belum tervalidasi operasional; cek frame/ROI, bukti kelompok awal, keterwakilan sampel, batas durasi dan statis lokal.
Kategori tinggi hanya dua sampel; cakupan 100% pada dua sampel tidak menunjukkan keterwakilan yang kuat.

### CAM-C — Simpang Sugeng Jeroni (Bugisan) 1

ROI 30 m; 2 lajur. Sampel: 30.

| Klaster | Pusat | Jumlah | Rentang kepadatan |
|---|---:|---:|---|
| rendah | 261.111111 | 12 | 183.333333–333.333333 |
| sedang | 424.242424 | 11 | 350.000000–466.666667 |
| tinggi | 554.761905 | 7 | 500.000000–633.333333 |

K1 = 342.676767677; K2 = 489.502164502 (JSON menyimpan presisi float).

| Kategori | n | Lengkap menurut rekap | Rank | Metode | Kandidat (s) | Usulan monoton (s) | Akhir (s) | Sukses/n | Cakupan bersyarat | Target numerik |
|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| rendah | 12 | 12 | 11 | P90 nearest-rank | 12 | 12 | 12 | 12/12 | 100.00% | tercapai |
| sedang | 11 | 11 | 10 | P90 nearest-rank | 12 | 12 | 12 | 10/11 | 90.91% | tercapai |
| tinggi | 7 | 7 | 7 | P90 nearest-rank | 12 | 12 | 12 | 7/7 | 100.00% | tercapai |

Waktu dasar = 12 s; tambahan = {'rendah': 0, 'sedang': 0, 'tinggi': 0}; batas = 5–40 s (sementara); statis usulan = 12 s (29/30 menurut rekap, belum uji perangkat).

#### Anggota kelompok dan data layanan

| ID siklus | N manual | k | Klaster | Kategori aturan | T (s) | Status sumber |
|---|---:|---:|---|---|---:|---|
| CAM-C-SIANG-01 | 11 | 183.333333 | rendah | rendah | 9 | complete_green |
| CAM-C-PAGI-02 | 13 | 216.666667 | rendah | rendah | 10 | complete_green |
| CAM-C-PAGI-10 | 13 | 216.666667 | rendah | rendah | 10 | complete_green |
| CAM-C-SIANG-08 | 13 | 216.666667 | rendah | rendah | 10 | complete_green |
| CAM-C-PAGI-05 | 14 | 233.333333 | rendah | rendah | 11 | complete_green |
| CAM-C-SIANG-06 | 15 | 250.000000 | rendah | rendah | 12 | complete_green |
| CAM-C-PAGI-01 | 16 | 266.666667 | rendah | rendah | 12 | complete_green |
| CAM-C-PAGI-04 | 17 | 283.333333 | rendah | rendah | 9 | complete_green |
| CAM-C-SIANG-04 | 17 | 283.333333 | rendah | rendah | 10 | complete_green |
| CAM-C-PAGI-06 | 19 | 316.666667 | rendah | rendah | 11 | complete_green |
| CAM-C-PAGI-09 | 20 | 333.333333 | rendah | rendah | 8 | complete_green |
| CAM-C-SIANG-05 | 20 | 333.333333 | rendah | rendah | 11 | complete_green |
| CAM-C-SORE-07 | 21 | 350.000000 | sedang | sedang | 11 | complete_green |
| CAM-C-SORE-08 | 23 | 383.333333 | sedang | sedang | 17 | complete_green |
| CAM-C-SIANG-07 | 24 | 400.000000 | sedang | sedang | 12 | complete_green |
| CAM-C-SORE-02 | 24 | 400.000000 | sedang | sedang | 10 | complete_green |
| CAM-C-PAGI-07 | 25 | 416.666667 | sedang | sedang | 9 | complete_green |
| CAM-C-PAGI-08 | 26 | 433.333333 | sedang | sedang | 12 | complete_green |
| CAM-C-SIANG-09 | 26 | 433.333333 | sedang | sedang | 10 | complete_green |
| CAM-C-SORE-09 | 27 | 450.000000 | sedang | sedang | 11 | complete_green |
| CAM-C-SIANG-02 | 28 | 466.666667 | sedang | sedang | 9 | complete_green |
| CAM-C-SORE-03 | 28 | 466.666667 | sedang | sedang | 12 | complete_green |
| CAM-C-SORE-06 | 28 | 466.666667 | sedang | sedang | 11 | complete_green |
| CAM-C-SIANG-10 | 30 | 500.000000 | tinggi | tinggi | 11 | complete_green |
| CAM-C-SORE-04 | 30 | 500.000000 | tinggi | tinggi | 11 | complete_green |
| CAM-C-PAGI-03 | 31 | 516.666667 | tinggi | tinggi | 8 | complete_green |
| CAM-C-SORE-10 | 33 | 550.000000 | tinggi | tinggi | 11 | complete_green |
| CAM-C-SORE-01 | 34 | 566.666667 | tinggi | tinggi | 12 | complete_green |
| CAM-C-SIANG-03 | 37 | 616.666667 | tinggi | tinggi | 9 | complete_green |
| CAM-C-SORE-05 | 38 | 633.333333 | tinggi | tinggi | 12 | complete_green |

Status parameter fase: belum tervalidasi operasional; cek frame/ROI, bukti kelompok awal, keterwakilan sampel, batas durasi dan statis lokal.

## 4. Pembekuan dan batas penggunaan

Versi ini menyimpan kandidat yang dapat direproduksi, belum menjadi parameter beku yang disetujui. `runtime_enabled=false`, `static_verified=false`, `parameter_status=draft_unverified`. Konfigurasi tidak boleh dipakai mengendalikan lampu sampai seluruh gate proyek dipenuhi. Lakukan W09-T03 pada kandidat secara offline, W09-T04 untuk statis perangkat, serta evaluasi terpisah tanpa tuning pada data pengujian.

## 5. Reproduksi

Dari root repository, jalankan `python -m pip install -r backend/kalibrasi/requirements.txt` lalu `python backend/kalibrasi/kalibrasi.py`. Program menghasilkan dokumen ini dan `configs/control.json`. Jangan jalankan pada konfigurasi operasi; simpan versi dan review diff terlebih dahulu.
