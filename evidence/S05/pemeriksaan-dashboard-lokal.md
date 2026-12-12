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

Uji jaringan tim bersama Ikrom dengan Node-RED, InfluxDB, frame resmi, dan rekaman asli CCTV A masih perlu dicatat. [Cara menjalankan frontend](../../frontend/README.md) dan [panduan API Django](../../docs/operasional/dashboard-lokal.md) menjadi acuan untuk uji tersebut.
