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
