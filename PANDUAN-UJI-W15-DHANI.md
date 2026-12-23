# Uji Sprint 7 di laptop Dhani

Paket ini mengambil bukti W15 untuk Rizky, Putu, Dhani, dan Ikrom. Pembagian data T06 sudah berisi hasil penelusuran 45 siklus W13. Uji perangkat dijalankan pada ESP32 prototipe meja dengan MP4 lokal.

## Sebelum menjalankan

1. Gunakan checkout yang sudah memuat perubahan W15-T02 dari commit `9c34fb7`. Ekstrak ZIP di root repo. Pertahankan konfigurasi runtime, profil kamera, bobot YOLO, dan jalur MP4 yang sudah dipakai launcher Dhani.
2. Hentikan satu proses backend lama dengan Ctrl+C jika masih aktif. Nyalakan ESP32, hubungkan ke broker MQTT tim, dan siapkan catatan versi firmware yang benar-benar terpasang. Broker VPS, Node-RED, dan InfluxDB harus aktif untuk penelusuran lengkap.
3. Jika ikut menguji dashboard, buka halaman petugas dan siapkan rekaman layar. Siapkan kamera untuk merekam lampu fisik dan OLED. Usahakan kedua bukti memperlihatkan waktu dan fase yang sama. Simpan log serial dari monitor yang biasa dipakai bila tersedia.

## Jalankan sekali dari PowerShell

```powershell
Set-Location 'D:\KELOMPOK-10'
& .\.venv\Scripts\python.exe -B .\tests\integration\uji_w15_dhani.py --dashboard
```

Gunakan path repo aktual bila berbeda. Skrip memakai `smarttraffic_start.py` untuk konfigurasi, MP4 lokal, verifikasi bobot, GPU, login MQTT TLS, dan tunnel media dashboard. Jawab prompt versi firmware. Masukkan sandi dan token hanya ketika launcher meminta di terminal. Detail autentikasi tetap ditangani launcher. Jika konfigurasi runtime berada di lokasi lain, gunakan `--runtime-config` dengan path konfigurasi yang sudah dipakai laptop. Gunakan alias SSH yang telah didaftarkan jika berbeda dari `smarttraffic-vps`.

| Saat terminal menampilkan | Bukti yang direkam |
| --- | --- |
| ACUAN | Lampu dan OLED pada fase A–B–C. Bila halaman petugas aktif, rekam mode dan durasi pada giliran yang sama. |
| Backend uji dijeda | Minimal satu fase masuk cadangan. Ambil bukti awal hijau dan transisi ke kuning agar durasi dapat diperiksa. Broker dan ESP32 tetap hidup. |
| KANDIDAT | Fase A–B–C kembali adaptif atau tampilkan kondisi aktual bila cadangan berlanjut. Rekam OLED dan halaman petugas. |

Target bawaan adalah satu giliran adaptif lengkap per fase pada tiap profil. Gunakan `--putaran 2 --timeout 420` untuk dua giliran per fase jika dibutuhkan. Jalankan tanpa `--dashboard` untuk mengukur perangkat tanpa upload media. Jika SSH memakai passphrase, siapkan akses melalui SSH agent yang sudah dipakai tim. Kueri Influx memakai alias SSH yang ada dan membaca data saja. Bila kueri gagal, hasil lokal tetap dikemas.

## Kirim hasil

Terminal menampilkan folder `data/outputs/w15-dhani/w15-…` dan ZIP bukti yang dibuat di sebelah folder tersebut. Kirim ZIP itu beserta rekaman OLED, dashboard, dan log serial yang tersedia. Rekaman besar disimpan di folder `bukti-visual` dan dikirim terpisah. Isinya dapat dirujuk berdasarkan sesi, fase, dan giliran di CSV.

| Berkas hasil | Isi |
| --- | --- |
| `uji-ulang-ai.csv` | Waktu AI, identitas frame, dan versi inferensi. |
| `uji-ulang-backend.csv` | Durasi plan, ACK, waktu backend, lock, dan durasi aktual yang tercatat. |
| `uji-ulang-esp32.csv` dan `cadangan-w15.csv` | Waktu nyala hijau berdasarkan status ESP32 dan hasil saat backend uji dijeda. |
| `korelasi-influx-w15.csv` | Kecocokan peristiwa InfluxDB dengan catatan backend untuk tiap giliran. |
| `run.json` dan `ringkasan.json` | Versi/hash, rentang sesi, target jumlah giliran, serta hasil yang tercatat. |

Jika Influx belum selesai menyimpan event atau kueri SSH gagal, ulangi pembacaan dari hasil yang sama. Perintah ini tidak menjalankan ulang backend.

```powershell
$run = Read-Host 'Path folder hasil W15 yang tercetak di terminal'
& .\.venv\Scripts\python.exe -B .\tests\integration\uji_w15_dhani.py --rekap $run
```

## Paket hasil akhir

Bukti fisik dari sesi 23 Desember dan korelasi ulang tersedia di [penutupan W15](evidence/S07/w15-dhani-20261223/penutupan/README.md). Ekspor ulang `--rekap` pada versi ini memakai field mentah. Untuk penerapan di repo, gunakan cabang yang memuat commit `9c34fb7`, ekstrak satu paket W15 final, lalu periksa `git status` dan jalankan uji dashboard dari [panduan pengujian](docs/pengujian/perbaikan-dan-uji-ulang.md). Setelah meninjau perubahan yang dimasukkan, buat satu commit dan satu push.

Judul commit

```text
S07-W15: Koreksi pembacaan InfluxDB dan lengkapi bukti uji fisik
```
