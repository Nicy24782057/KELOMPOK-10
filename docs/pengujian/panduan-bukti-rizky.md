# Panduan bukti pengamatan dan pengukuran Rizky

## Berkas yang perlu dibuka

| CCTV | Bukti Word | Data kalibrasi per CCTV | Siklus |
|---|---|---|---:|
| A · APPI | [Bukti APPI](../../evidence/S04/kalibrasi-perluasan-rizky/Bukti-Pengamatan-CCTV-A-APPI.docx) | [CSV APPI](../../data/kalibrasi/per-cctv/observasi-CCTV-A-APPI.csv) | 107 |
| B · Pingit | [Bukti Pingit](../../evidence/S04/kalibrasi-perluasan-rizky/Bukti-Pengamatan-CCTV-B-Pingit.docx) | [CSV Pingit](../../data/kalibrasi/per-cctv/observasi-CCTV-B-Pingit.csv) | 60 |
| C · Bugisan | [Bukti Bugisan](../../evidence/S04/kalibrasi-perluasan-rizky/Bukti-Pengamatan-CCTV-C-Bugisan.docx) | [CSV Bugisan](../../data/kalibrasi/per-cctv/observasi-CCTV-C-Bugisan.csv) | 144 |

Ketiga dokumen Word memuat ID siklus dan bukti frame dari pengamatan. Setiap ID bisa dicari di [CSV gabungan 311 siklus](../../data/kalibrasi/observasi-perluasan-rizky-311.csv). Dokumen Word mempertahankan catatan saat observasi. CSV serah terima sudah mencatat koreksi 113 status Bugisan. Dari koreksi tersebut, 101 nilai durasi masih memiliki penanda sumber perkiraan.

[Bukti pelintas sampai detik ke-5](../../evidence/S04/kalibrasi-perluasan-rizky/Cakupan-Detik-ke-5-Seluruh-311-Siklus.csv) berisi satu titik cek per siklus, dengan 4 hitungan manual dan 307 estimasi pelacakan. Status layanan pada lampiran ini mengikuti versi rekap saat pengamatan lima detik dilakukan. Untuk status penyelesaian terbaru, gunakan CSV gabungan atau CSV per CCTV pada tabel.

## Pengamatan waktu layanan

Pengamat menetapkan anggota antrean awal pada frame acuan sebelum hijau, lalu mencatat waktu kendaraan terakhir dari kelompok itu melewati batas hilir ROI. Waktu layanan adalah selisih waktu lintas terakhir dan awal hijau. Rekap mencatat dasar waktu dan status penyelesaian per siklus.

| Data masukan | Kolom yang dibaca |
|---|---|
| Identitas dan sumber rekaman | `id_siklus`, `fase_virtual`, `tanggal_rekaman`, `nama_video` |
| Frame dan antrean awal | `jam_frame_cctv`, `posisi_frame_di_klip`, `jumlah_kendaraan_frame`, `jumlah_kelompok_awal` |
| Geometri ROI | `panjang_roi_m`, `jumlah_lajur` |
| Waktu dan penyelesaian antrean | `jam_awal_hijau_cctv`, `jam_pelintas_terakhir_cctv`, `waktu_layanan_detik`, `status_penyelesaian`, `dasar_waktu_layanan_kalibrasi` |

## Pembagian kategori dengan K-means dan durasi P90

Kode utama ada di [backend/kalibrasi/kalibrasi.py](../../backend/kalibrasi/kalibrasi.py) pada repo tim. [Skrip reproduksi paket](../../backend/kalibrasi/kalibrasi_perluasan_rizky.py) memanggil fungsi `read_rows()` dan `calculate()` dari kode tersebut. Inputnya adalah CSV gabungan 311 siklus, profil ROI S05, dan batas durasi pada konfigurasi contoh repo. Jalankan dari root repo setelah paket diekstrak.

```bash
python -m pip install -r backend/kalibrasi/requirements.txt
python -m backend.kalibrasi.kalibrasi_perluasan_rizky
```

1. Hitung kepadatan sebagai **1.000 × N ÷ (panjang ROI dalam meter × jumlah lajur)**. N berasal dari hitungan antrean awal.
2. Untuk skenario ini, gunakan **308 siklus dengan N > 5**. Tiga siklus dengan N ≤ 5 dicatat sebagai kelompok antrean pendek.
3. Jalankan K-means satu dimensi dengan tiga klaster pada tiap CCTV. Tiap seed menggunakan 20 inisialisasi. Pilih hasil dengan jumlah kuadrat jarak terkecil. K1 dan K2 adalah titik tengah pusat klaster yang sudah diurutkan.
4. Kelompokkan kepadatan menjadi rendah jika k < K1, sedang jika K1 ≤ k < K2, dan tinggi jika k ≥ K2. Hitung P90 dari waktu layanan tiap kategori dengan peringkat `ceil(0,90 × n)`. Terapkan aturan durasi tidak menurun untuk memperoleh kandidat hijau.

| CCTV | Rendah | Sedang | Tinggi | Kandidat hijau |
|---|---|---|---|---|
| APPI | 6–16 kendaraan | 17–22 kendaraan | ≥23 kendaraan | 14 / 25 / 27 detik |
| Pingit | 6–14 kendaraan | 15–23 kendaraan | ≥24 kendaraan | 17 / 17 / 18 detik |
| Bugisan | 6–16 kendaraan | 17–24 kendaraan | ≥25 kendaraan | 15 / 16 / 16 detik |

[CSV hasil K-means dan P90](../../evidence/S04/kalibrasi-perluasan-rizky/hasil-kmeans-p90.csv) memuat K1, K2, pusat klaster, jumlah siklus, P90, dan cakupan. [CSV kategori per siklus](../../evidence/S04/kalibrasi-perluasan-rizky/kategori-per-siklus.csv) menunjukkan hasil untuk tiap ID, termasuk tiga siklus kelompok antrean pendek.

## Pengukuran waktu AI W12-T01

| Tahap yang ditanya | Kode yang dipakai | Data yang masuk |
|---|---|---|
| Ambil frame dari buffer | [ai/pengukuran.py](../../ai/pengukuran.py), `PengukuranAI.ukur()` | Frame dari pembaca CCTV A, B, atau C dan profil kamera [S05](../../configs/cameras.s05-integrasi.json) |
| Prapemrosesan, inferensi, dan pascapemrosesan | [ai/deteksi_kendaraan.py](../../ai/deteksi_kendaraan.py), `DetektorKendaraan.deteksi()` | Frame utuh, bobot YOLO11s dan pengaturan inferensi |
| Hitung kendaraan dan kepadatan | [ai/pengukuran.py](../../ai/pengukuran.py), `_ukur()` | Hasil deteksi, poligon ROI, panjang, dan lajur |
| Ukur tahap dan tulis CSV | [ai/waktu_pengukuran.py](../../ai/waktu_pengukuran.py) dan [backend/kendali/penyedia.py](../../backend/kendali/penyedia.py) | Durasi tahap, status keluaran, dan `measurement_id` |

[CSV hasil pengukuran AI](../../evidence/S06/waktu-ai-lokal.csv) memuat **15 pengukuran valid**, masing-masing lima dari APPI, Pingit, dan Bugisan. Median total AI adalah **0,185**, **0,180**, dan **0,197 detik**. Sumbernya adalah rekaman APPI sore, video Pingit siang bagian 2, dan video Bugisan pagi bagian 1. Tiga pembaca berjalan bersama pada uji lokal. Rincian lingkungan, bobot, dan cara mencatat sesi gabungan ada di [README W12-T01](../../tests/performance/README.md). Bukti sesi resmi CCTV live dan layanan gabungan masih perlu diambil bersama Putu.
