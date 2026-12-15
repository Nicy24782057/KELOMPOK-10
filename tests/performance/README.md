# W12-T01 Rizky Bintang Fadilah

Paket ini menyiapkan pencatatan waktu AI di jalur backend kendali dan menyertakan hasil uji lokal serta rekap pengamatan untuk Putu. Acuan perubahan adalah GitHub `main` pada commit `ec8d15c4baf0e14f410291c0abd516e677001031`.

[Panduan bukti Rizky](../../docs/pengujian/panduan-bukti-rizky.md) memuat indeks dokumen pengamatan, CSV per CCTV, kode yang dipakai, dan cara mengulang K-means serta P90.

## Hasil uji lokal 15 Desember 2026

| CCTV | Sampel valid | Ambil frame buffer (ms) | Prapemrosesan YOLO (ms) | Inferensi YOLO (ms) | Hitung ROI dan kepadatan (ms) | Total AI (detik) |
|---|---:|---:|---:|---:|---:|---:|
| APPI | 5 | 0,239 | 1,344 | 179,765 | 0,086 | 0,185 |
| Pingit | 5 | 0,206 | 1,036 | 175,122 | 0,066 | 0,180 |
| Bugisan | 5 | 0,495 | 3,655 | 190,576 | 0,083 | 0,197 |

Nilai pada tabel adalah median per CCTV. [CSV hasil uji lokal](../../evidence/S06/waktu-ai-lokal.csv) memuat 15 pengukuran. Tiga pembaca aktif bersamaan pada laju pembacaan 6 frame per detik. Inferensi dipanggil berurutan A–B–C, satu kali per pengukuran. Satu pemanggilan pemanasan per kamera dilakukan sebelum pencatatan.

Sumber lokal berasal dari rekaman APPI sore, Pingit siang bagian 2, dan Bugisan pagi bagian 1. Tampilan CCTV Pingit dipotong dari rekaman vertikal. Ketiga sumber disesuaikan ke dimensi profil kamera. Lingkungan pengukuran memakai Linux, Python 3.12.16, OpenCV 5.1.0, PyTorch 2.15.0+cpu dengan dua thread, Ultralytics 8.4.189, dan YOLO11s dengan `imgsz=1280`. SHA-256 bobot adalah `85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5`. Profil kamera berasal dari `configs/cameras.s05-integrasi.json`.

Hasil ini merupakan uji lokal pada rekaman. Sesi resmi W12 memakai tiga sumber CCTV aktif dan layanan gabungan. Waktu respons backend dan ESP32 dicatat pada bukti terpisah dengan ID pengukuran yang sama.

## Cara mencatat pada sesi W12

1. Isi variabel broker, kamera, dan bobot model mengikuti konfigurasi yang digunakan tim.
2. Tambahkan tiga variabel berikut ke berkas lingkungan backend. Gunakan ID sesi yang disepakati dengan Putu, Dani, dan Ikrom.

   ```dotenv
   WAKTU_AI_CSV=evidence/S06/waktu-ai.csv
   WAKTU_AI_RUN_ID=w12-sesi-01
   WAKTU_AI_MODE=sesi_gabungan
   ```

3. Jalankan backend dan layanan gabungan melalui prosedur integrasi proyek.

   ```bash
   python -m backend.kendali --env-file .env
   ```

   Gunakan opsi proyek `--izinkan-parameter-draft` hanya bila menjalankan sesi simulasi dengan parameter draf. Untuk sesi gabungan, catat versi yang dipakai dan pastikan tiga pembaca memasok frame saat pengukuran.
4. Gunakan `measurement_id` untuk mencocokkan baris CSV dengan pesan `measurement` dan log backend. Catat juga kegagalan seperti frame kedaluwarsa. Kolom tahap yang tak dijalankan dibiarkan kosong.

`pengambilan_frame_ms` mengukur pemilihan dan penyalinan frame dari buffer. `antrian_inferensi_ms` mengukur waktu tunggu kunci detektor. `deteksi_total_ms` mengukur seluruh panggilan detektor. Kolom prapemrosesan, inferensi, dan pascapemrosesan adalah bagian dari panggilan itu. `hitung_kepadatan_ms` mencakup pemilihan kendaraan di ROI, penghitungan, dan konversi ke kepadatan. `total_ai_ms` mengukur waktu fungsi pengukuran. Pencatatan CSV berlangsung setelah fungsi pengukuran selesai. Setiap berkas CSV digunakan oleh satu proses backend.

Pemeriksaan kode dapat diulang dari root repo.

```bash
python -m unittest discover -s tests/performance -v
python -m unittest discover -s backend/kendali/tests -q
```

## Serah data kalibrasi ke Putu

[Rekap perluasan 311 siklus](../../data/kalibrasi/observasi-perluasan-rizky-311.csv) mencakup 107 APPI, 60 Pingit, dan 144 Bugisan. Rizky mengonfirmasi bahwa seluruh 113 siklus Bugisan yang sebelumnya bertanda `unobserved` sudah selesai pada hijau pertama. Status antrian awal untuk 113 baris tersebut sudah dikoreksi menjadi `complete_green`.

Dari 113 baris yang dikoreksi, 12 memakai angka durasi tercatat dan 101 memakai perkiraan yang sudah ada di rekap. Angka perkiraan pada 101 baris dipertahankan di `waktu_layanan_perkiraan_detik` dan juga disalin ke kolom numerik yang dibaca skrip P90. Kolom `dasar_waktu_layanan_kalibrasi` menandai sumber angka untuk setiap baris. Hitungan kendaraan dan catatan jam pelintas tetap mengikuti rekap.

P90 dihitung ulang pada antrean awal di atas lima kendaraan dengan K1/K2 dari analisis sebelumnya. Durasi hijau mengikuti aturan tidak menurun dari rendah ke tinggi. Hasilnya berlaku pada rekap kalibrasi yang diserahkan, termasuk perkiraan durasi Bugisan.

| CCTV | Hijau rendah / sedang / tinggi | Cakupan dari angka rekap rendah / sedang / tinggi |
|---|---|---|
| APPI | 14 / 25 / 27 detik | 30/33 / 42/46 / 25/27 |
| Pingit | 17 / 17 / 18 detik | 30/31 / 20/21 / 7/7 |
| Bugisan | 15 / 16 / 16 detik | 90/93 / 33/35 / 15/15 |

P90 mentah Bugisan adalah 15 / 16 / 12 detik. Aturan durasi menaikkan kategori tinggi ke 16 detik. Putu dapat memakai hasil ini sebagai bahan penetapan versi parameter pengujian terpisah. Durasi hijau berasal dari pengamatan antrean. Waktu AI berasal dari pengukuran kinerja backend.

## Serah terima sesi gabungan

Porsi implementasi Rizky mencakup instrumen waktu, panduan, 15 pengukuran lokal valid, dan data hasil pengamatan untuk kalibrasi. Uji unit instrumen lulus satu kasus. Uji koordinator dan penelusuran backend lulus 43 kasus.

Putu menyalakan layanan sesi gabungan dan memakai ID sesi yang sama untuk pengukuran AI dan backend. Jalankan tiga pembaca CCTV dan kumpulkan `evidence/S06/waktu-ai.csv` melalui konfigurasi di atas. Ikrom mencatat sumber daya dan mencocokkan bukti melalui `measurement_id`. Dani menangani ESP32 dan log respons perangkat bila sesi mencakup uji perangkat. Hasil lokal memberi acuan waktu awal untuk sesi ini.
