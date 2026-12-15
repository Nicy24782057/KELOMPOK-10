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

## 2. Rekonsiliasi bukti W11-T09 untuk review PM

**Status 15 Desember 2026 — pengujian lokal berhasil dengan data contoh.** Pengukuran YOLO dan pengujian layanan berasal dari sesi berbeda. Belum ada satu ID pengukuran yang menghubungkan seluruh jalur dengan ESP32 fisik.

| Sumber | Bukti kamera A | Batas kesimpulan |
|---|---|---|
| [ESP32 fisik, giliran 10](uji-esp32-fisik.txt) | `ba08e87ff69a4af8b16ba78ecb4d9e83` dan `replay-A-0001` | Respons API untuk replay sintetis. |
| [YOLO Bintang](uji-media-rizky-w11-t10.json) | `ceb1fbb2b78e4cc388e25912e2e4a095` dan `9c164f6bea984a94b3ed0a77defd7a57` | Gambar resmi tetap sama setelah pembaruan snapshot. API menggunakan data uji tanpa Node-RED dan InfluxDB aktif. |
| [Node-RED, InfluxDB dan panel instansi](uji-dashboard-influxdb.json) | `uji-APPI-001` dan `uji-APPI-005s` | Kedua ID cocok dan frame bertahan setelah snapshot diganti. Pesan contoh masuk langsung ke flow. |
| [Catatan pengujian lokal](pemeriksaan-pencatatan.csv) | Giliran 42 sesi `uji-lokal-ikrom` | Pengukuran dan rencana tersimpan. Klip APPI asli dapat diputar, dijeda dan digeser oleh petugas. |

Untuk penutupan W11-T09, cocokkan satu pengukuran YOLO A dengan kedua layanan dan panel sebelum serta sesudah pembaruan snapshot pada sesi fisik W10-T05. Simpan bukti tanpa kredensial.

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

## Uji ulang setelah integrasi media a1a5bc1 — 15 Desember 2026

[Bukti Bintang](uji-media-rizky-w11-t10.json) memakai YOLO11s CPU pada tiga rekaman. Untuk A, B dan C, arsip PNG cocok dengan masukan, frame resmi tetap sama setelah snapshot berganti, akses petugas mendapat HTTP 200 dan anonim 401. Detail API memakai data uji dari pengukuran yang sama. Node-RED dan InfluxDB tidak aktif dalam sesi tersebut.

| Kamera | Kendaraan | ID pengukuran | ID frame resmi |
|---|---:|---|---|
| cctv-A | 6 | ceb1fbb2b78e4cc388e25912e2e4a095 | 9c164f6bea984a94b3ed0a77defd7a57 |
| cctv-B | 8 | 95f150322bf04b89a2e99dcd6f84289d | 6f4287a1004c4811ad8d01abea244520 |
| cctv-C | 12 | 8530db16b9194ce3afa17c8b76ff7295 | 77f87e48af15499fa3f1f1b80cbff987 |

### Pemeriksaan lokal Ikrom untuk persiapan S06

- Django lulus 25/25 tes dengan `py backend/dashboard/manage.py test api --settings=situs.settings_uji`. Dua [tes media](../../backend/dashboard/api/tests/test_media_rizky.py) memeriksa status aktif → terlambat → aktif dan kestabilan frame setelah snapshot diganti.
- Uji ulang Edge dengan prosedur lokal di atas memakai API Django dan sumber pengukuran contoh. Halaman publik serta Ruang Pemantauan dapat dibuka. Frame `frame-w11-A-0203` tetap tampil setelah penyegaran. Klip APPI asli 60,1 detik berhasil dijeda pada 0,84 detik dan digeser ke detik 30. MP4 memberi 401 tanpa login, 403 untuk nonpetugas dan 206 untuk permintaan rentang byte petugas.
- Hasil ini belum membuktikan akses jaringan tim, izin publik atau kecocokan pengukuran melalui layanan aktif. Gunakan sesi gabungan untuk pengesahan.

## W11-T09 — Pemeriksaan gabungan kamera A setelah review PM

**Status saat ini.** Pengujian fungsi lokal memakai contoh. Tes `node backend/node-red/flow.test.js` mencocokkan dua ID pada respons Node-RED dan objek yang akan ditulis ke InfluxDB. Tes Django memeriksa pembacaan ID dari pengukuran valid serta penanganan data lama tanpa ID. Penulisan ke layanan aktif sudah diuji dengan data contoh di bawah. Sesi ESP32 masih menunggu bukti.

1. Terapkan [flow terbaru](../../backend/node-red/flow.json) di Node-RED tim sebelum merekam sesi baru. Versi lama tidak menulis `frame_id` ke InfluxDB. Gunakan sesi yang sama dengan [uji durasi Pingit](mqtt-pemicu-rencana.txt).
2. Pilih satu baris A valid dari ekspor penelusuran. Simpan ID sesi, giliran, pengukuran dan frame. Ambil respons `GET /api/internal/measurement-plan/ID_PENGUKURAN` di Node-RED.
3. Jalankan kueri berikut pada InfluxDB dengan bucket dan ID sesi yang dipakai. Sesuaikan rentang waktu dengan rekaman.

```flux
from(bucket: "NAMA_BUCKET")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "traffic_events" and
      r.message_type == "measurement" and r.camera_id == "cctv-A" and
      r.session_id == "ID_SESI")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> filter(fn: (r) => r.measurement_id == "ID_PENGUKURAN")
  |> keep(columns: ["_time", "session_id", "turn_id", "camera_id", "measurement_id", "frame_id"])
```

4. Buka Detail kamera A sebagai petugas. Bandingkan ID pengukuran dan ID frame di panel, Node-RED, dan hasil kueri. Simpan tangkapan layar panel serta respons dan ekspor kueri tanpa kredensial.
5. Catat waktu dan isi snapshot publik sebelum dan sesudah pembaruan. Periksa ulang gambar resmi dan kedua ID untuk pengukuran yang sama. Bila panel sudah berpindah ke pengukuran baru, ulangi dengan ID tetap melalui detail pengukuran dan dokumentasikan perpindahan panel. Catat setiap ketidaksesuaian.

### Hasil sesi lokal Ikrom pada 15 Desember 2026, 11.23 WIB

[Ekspor kueri, respons dan hash gambar](uji-dashboard-influxdb.json) mencatat sesi `uji-lokal-ikrom` giliran 42. Node-RED 4.1.18, konektor InfluxDB 0.7.0, InfluxDB 2.7, Django dan Edge berjalan bersamaan di localhost. Pada percobaan awal InfluxDB menolak penulisan dengan HTTP 401. Setelah token sementara dipasang pada penyimpanan kredensial konektor, percobaan ulang berhasil.

| Sumber | ID pengukuran | ID frame |
|---|---|---|
| API Node-RED | uji-APPI-001 | uji-APPI-005s |
| InfluxDB, traffic_events | uji-APPI-001 | uji-APPI-005s |
| Detail instansi sebelum dan sesudah penyegaran | uji-APPI-001 | uji-APPI-005s |

Klip APPI asli menyediakan gambar detik 5 untuk frame dan snapshot awal. Setelah snapshot diganti dengan detik 35, hash snapshot berubah. Panel tetap menampilkan kedua ID dan URL frame yang sama. Isi JPEG melalui API cocok dengan gambar detik 5. Klip 60,1 detik berhasil diputar, dijeda dan digeser ke detik 30. Akses MP4 tanpa sesi mendapat 401, nonpetugas 403 dan permintaan rentang petugas 206.

Pada salinan flow sementara, dua pesan contoh masuk langsung ke fungsi validasi menggantikan masukan MQTT. Hitungan enam kendaraan dan rencana 15 detik adalah data contoh. Untuk review akhir, ulangi dengan keluaran YOLO resmi pada sesi ESP32 yang juga digunakan untuk fase B. Layanan uji sementara sudah dihentikan.
