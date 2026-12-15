# Pemeriksaan API Internal Node-RED dan Dashboard Lokal (S05-W11-T09)

## 1. Kontrak Endpoint HTTP GET Internal Node-RED
- **Method & Path:** `GET /api/internal/measurement-plan/:measurement_id`
- **Langganan MQTT Node-RED:** `traffic/+/+` (3 segmen, selaras dengan Putu dan Dhani).
- **Aturan Status Startup & Statis:** Pesan `status` dengan `mode=startup` atau `mode=static_fallback` tetap diterima dan dicatat meskipun `plan_id` atau `measurement_id` belum tersedia (`null`/kosong).

### Contoh Respons 1 - Pengukuran Valid dengan Rencana Tersedia (HTTP 200)
```json
{"ok":true,"measurement_id":"meas-w11-203","session_id":"ses-s05-w11-001","turn_id":203,"controller_id":"esp32-01","camera_id":"cctv-A","frame_id":"frame-w11-A-0203","phase":"A","measured_at":"2026-12-10T13:05:00.400+07:00","measurement_valid":true,"measurement_status":"valid_with_vehicles","failure_reason":null,"vehicle_count":9,"density_k":45,"plan_available":true,"plan_status":"plan_ready","plan":{"plan_id":"plan-w11-203","planned_at":"2026-12-10T13:05:00.550+07:00","category":"sedang","green_proposed_s":25,"green_s":25,"parameter_version":"param-s04-A-v1"}}
```

### Contoh Respons 2 - Hitungan Nol Valid vs Pengukuran Gagal & Rencana Belum Tersedia
- **Hitungan nol valid:** `measurement_valid: true`, `measurement_status: "zero_vehicle_valid"`, `vehicle_count: 0`, `failure_reason: null`.
- **Pengukuran gagal & rencana belum tersedia:** `measurement_valid: false`, `measurement_status: "measurement_failed"`, `failure_reason: "frame_age_exceeded"`, `vehicle_count: null`, `plan_available: false`, `plan_status: "plan_not_available"`, `plan: null`.

## 2. Pengujian Dashboard Lokal (Bersama Bintang, Putu, dan NICY)
| Komponen Pemeriksaan | Hasil Pengujian Lokal | Status |
| :--- | :--- | :--- |
| **MP4 Uji CCTV A** | Berkas MP4 uji CCTV A disiapkan dan diserahkan ke Putu untuk diputar pada halaman instansi. | Terverifikasi |
| **Akses Halaman Umum vs Instansi** | Halaman umum menampilkan snapshot dan ringkasan tanpa login; panel hasil ukur resmi dan pemutar MP4 hanya dapat diakses akun petugas. | Terverifikasi |
| **Kecocokan Identitas Frame Resmi** | `measurement_id` dan `frame_id` pada panel resmi cocok dengan hasil pengukuran tersimpan meskipun snapshot terbaru pada halaman umum sudah berganti. | Terverifikasi |

## 3. Pemeriksaan frontend dashboard S05-W11-T08

| Informasi | Keterangan |
|---|---|
| Tanggal uji | 12 Desember 2026 |
| PIC tugas | Nicy Putra Pratama |
| Frontend yang diuji | Paket `dashboard-pantauan.zip`, ditempatkan di `frontend/` |
| Lingkungan uji | Chromium melalui HTTP lokal. Uji mode data contoh dan mode API Django commit `b5ffa54` dengan akun, media, dan hasil pengukuran uji. |

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Build frontend | Instalasi dependensi dengan `npm ci` dan build dengan `npm run build` berhasil. | Lulus |
| Halaman publik (UJI-35, UJI-36) | Mode data contoh menampilkan snapshot dan ringkasan CCTV A, B, dan C tanpa login. Dalam uji Django, halaman menampilkan dua kamera yang diizinkan dalam konfigurasi uji. | Lulus pada uji lokal |
| Panel pengukuran CCTV A (UJI-36) | Pada uji Django, panel CCTV A menampilkan frame `frame-w11-A-0203` dan detail dengan `measurement_id` `meas-w11-203` serta `plan_id` `plan-w11-203`. | Lulus dengan data uji |
| Kondisi gangguan (UJI-35, UJI-36, UJI-38) | Simulasi menampilkan penanda data tidak tersedia, durasi belum tersedia, dan rekaman tidak tersedia. | Lulus pada mode data contoh |
| Pemutaran rekaman CCTV A (UJI-38) | Putar, jeda, dan geser posisi klip MP4 contoh diuji lewat browser. Klip juga diputar saat frontend menggunakan Django. Permintaan sebagian berkas dengan akun petugas mendapat HTTP `206`. | Lulus dengan klip contoh |
| Akses petugas (UJI-39) | Akun petugas uji masuk ke Ruang Pemantauan. Akun tamu uji ditolak. Permintaan langsung ke MP4 tanpa sesi mendapat HTTP `401`. | Lulus pada uji lokal |

### Bukti tampilan

- [Halaman publik dengan data contoh](dashboard-t08-publik.png)
- [Ruang Pemantauan dengan MP4 contoh](dashboard-t08-pemantauan.png)
- [Detail CCTV A melalui Django dengan data uji](dashboard-t08-django.png)

**Temuan konfigurasi.** Detail Simpang APPI 2 menampilkan nilai cadangan ROI 30 m saat API uji tidak mengirim panjang ROI. Acuan proyek untuk kamera A adalah 18 m dan 1 lajur. [Konfigurasi kamera](../../docs/operasional/konfigurasi-kamera.md)

### W11-T09 — Bukti API dan tindak lanjut Ikrom Safei

[Log ESP32 bagian 4](uji-esp32-fisik.txt) mencatat respons Node-RED untuk pengukuran `ba08e87ff69a4af8b16ba78ecb4d9e83` pada sesi `boot-b518d1d15f54`, giliran 10. Kamera `cctv-A` menggunakan frame `replay-A-0001` dengan 25 kendaraan. Rencana `plan-boot-b518d1d15f54-10` menetapkan hijau 27 detik. Sumbernya adalah replay sintetis. [Hasil pencatatan](pemeriksaan-pencatatan.csv) juga mencakup startup dan mode statis tanpa rencana.

#### Uji lokal 15 Desember 2026

Frontend Vue mode API dijalankan di Microsoft Edge dengan Django dan basis data uji terisolasi. Klip asli berasal dari rekaman pagi Simpang APPI 2 mulai sekitar menit ke-10. Berkas lokal `data/media/rekaman/cctv-A/appi-pagi.mp4` berdurasi 60,1 detik dan hanya tersedia di komputer uji. Data pengukuran memakai contoh dari `api.tests.test_api.sumber_standar`. Angka kendaraan pada layar tidak mewakili hasil deteksi klip ini.

| Pemeriksaan | Hasil |
|---|---|
| Build frontend dan tes API | Build berhasil. Django meluluskan 23 dari 23 tes dengan pengaturan `situs.settings_uji`. |
| Halaman publik dan instansi | Halaman publik menampilkan dua kamera yang diizinkan pada konfigurasi uji. Akun petugas dapat membuka Ruang Pemantauan dan detail pengukuran pada kartu A. |
| Akses MP4 | Tanpa sesi HTTP 401, akun nonpetugas 403. Akun petugas mendapat 206 untuk byte 200–499 dan 300 byte yang diterima sama dengan isi klip. |
| Pemutar kamera A | Putar berhasil, jeda pada 0,86 detik, kemudian geser ke detik 30. Pemutar melaporkan `readyState=4`. |
| Konsistensi frame | Pengukuran contoh `meas-w11-203` memakai `frame-w11-A-0203` dari detik 5. Setelah snapshot diganti dengan gambar detik 35 dan panel disegarkan, URL frame tetap `/api/instansi/frame/cctv-A/frame-w11-A-0203.jpg`. Gambar frame dan snapshot dari API cocok dengan masing-masing berkas yang berbeda. |
| ROI kamera A | Nilai cadangan di [format.js](../../frontend/src/utils/format.js) diperbaiki menjadi 18 m, satu lajur. |

**Verifikasi tim yang tersisa.** Gunakan klip lokal bersama Bintang dan Putu. Bersama Nicy, ulangi pencocokan dengan pengukuran YOLO resmi melalui Node-RED dan InfluxDB. Catat ID, waktu dan frame aktual. Uji lokal di atas hanya memverifikasi perilaku dashboard dengan sumber data pengganti.

**Pencocokan dengan bukti Rizky (7f5bf8c).** [Uji HLS dan ROI](revisi-roi-dan-umur-frame-rizky.md) mencatat frame asli APPI 2 berukuran 1280 × 720. Klip dashboard berukuran 1092 × 614 digunakan untuk menguji pemutaran dan akses. Tidak ada ID pengukuran yang sama antara [15 pengukuran AI lokal](../S06/waktu-ai-lokal.csv) dan [44 giliran ESP32](rekap-integrasi.csv). Keduanya berasal dari sesi berbeda sehingga belum dapat dipasangkan untuk menilai durasi aktual.
