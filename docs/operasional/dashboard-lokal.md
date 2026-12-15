# API dashboard lokal (Django)

| Identitas | Nilai |
|---|---|
| Tim / sprint / minggu | KELOMPOK-10 / S05 / 11 |
| Tugas / PIC | S05-W11-T07 / Putu Radit Ardika |
| Versi / tanggal | 0.1 / 12 Desember 2026 |
| Status | API dan izin akses sudah diuji secara lokal. Struktur media W11-T10 diselaraskan dengan penulis snapshot dan frame dari backend AI. |
| Lokasi | `KELOMPOK-10/docs/operasional/dashboard-lokal.md` |

## 1. Ringkasan

API Django di `backend/dashboard/` melayani dua kelompok pengguna:

- **Pengguna umum (tanpa akun, hanya-baca):** snapshot kamera yang diizinkan tayang dan ringkasan kondisi (kategori kepadatan, rekomendasi durasi hijau).
- **Petugas instansi (login):** pengukuran resmi lengkap, frame resmi berdasarkan pasangan `camera_id` + `frame_id`, snapshot semua kamera, dan rekaman MP4 dengan putar/jeda/geser posisi.

Izin diperiksa di server pada setiap API dan setiap berkas media. Menebak URL frame atau MP4 tanpa login menghasilkan 401.

## 2. Sumber data

| Data | Sumber | Keterangan |
|---|---|---|
| `measurement_id` terbaru per kamera | InfluxDB `traffic_events` (`message_type=measurement`) | Rentang `rentang_data_influxdb` di `configs/dashboard.json`, bawaan `-24h` |
| Detail resmi (frame_id, status, rencana) | Node-RED `GET /api/internal/measurement-plan/:measurement_id` (S05-W11-T09, Ikrom) | `sumber_detail: "nodered"` |
| Cadangan bila Node-RED tidak memiliki data | InfluxDB (field measurement + plan dengan `measurement_id` sama) | `sumber_detail: "influxdb_cadangan"`; `frame_id` tersedia untuk pengukuran valid setelah flow baru diterapkan. Alasan kegagalan belum tersimpan |
| Snapshot, frame resmi, rekaman | Folder media lokal (`data/media/`) | Lihat Bagian 4 |

Indeks Node-RED disimpan di memori flow, sehingga hilang setiap container Node-RED dijalankan ulang. API dapat mengambil ID frame dari cadangan InfluxDB untuk pengukuran baru. Gambar hanya tersedia jika JPEG resmi untuk kamera dan ID tersebut ada. Data lama tanpa ID tidak memakai snapshot pengganti.

## 3. Endpoint

| Method dan path | Akses | Isi |
|---|---|---|
| `GET /api/publik/kamera/` | Umum | Kamera dengan `snapshot_publik: true`, status snapshot, ringkasan |
| `GET /api/publik/kamera/<camera_id>/snapshot.jpg` | Umum | Snapshot terbaru kamera yang diizinkan |
| `GET /api/auth/csrf/` | Umum | Mengisi cookie `csrftoken` dan mengembalikan token |
| `POST /api/auth/login/` | Umum | Body JSON `{"username","password"}`, header `X-CSRFToken` |
| `POST /api/auth/logout/` | Login | Header `X-CSRFToken` |
| `GET /api/auth/saya/` | Umum | `{login, petugas, username}` untuk penjaga rute halaman |
| `GET /api/instansi/kamera/` | Petugas | Semua kamera beserta pengukuran resmi, rencana, dan URL frame |
| `GET /api/instansi/pengukuran/<measurement_id>/?camera_id=` | Petugas | Detail satu pengukuran; `camera_id` opsional untuk cadangan InfluxDB |
| `GET /api/instansi/kamera/<camera_id>/snapshot.jpg` | Petugas | Snapshot semua kamera, termasuk yang tidak tayang publik |
| `GET /api/instansi/frame/<camera_id>/<frame_id>.jpg` | Petugas | Frame resmi pengukuran (kotak YOLO) |
| `GET /api/instansi/rekaman/` | Petugas | Daftar MP4 per kamera |
| `GET /api/instansi/rekaman/<camera_id>/<nama>.mp4` | Petugas | MP4 dengan dukungan header `Range` (206), untuk geser posisi |

Kode status: 401 `login_diperlukan`, 403 `bukan_petugas`, 404 berkas/kamera tidak ada atau tidak diizinkan, 405 method selain yang tercantum, 416 Range tidak sah, 503 sumber tidak terjangkau.

### 3.1 Data yang dibuka untuk umum

Halaman umum hanya menerima `camera_id`, fase, nama kamera, status/waktu snapshot, `kondisi`, `waktu_pengukuran`, `kategori`, `rekomendasi_hijau_s`, dan `status_rencana`. `measurement_id`, `frame_id`, `session_id`, `plan_id`, jumlah kendaraan, dan kepadatan mentah tidak dikirim. Tes `test_daftar_hanya_kamera_publik_dan_tanpa_data_internal` memeriksa hal ini.

| `kondisi` | Arti |
|---|---|
| `data_tersedia` | Pengukuran sah (termasuk hitungan nol yang sah) |
| `pengukuran_gagal` | Pengukuran tidak sah; dibedakan dari nol kendaraan |
| `data_belum_tersedia` | Belum ada pengukuran dalam rentang data atau sumber tidak terjangkau |

| `snapshot.status_sumber` | Arti |
|---|---|
| `aktif` | Berkas snapshot diperbarui dalam `snapshot_segar_detik` (bawaan 120 detik) |
| `terlambat` | Berkas ada tetapi lebih tua dari batas tersebut |
| `tidak_tersedia` | Berkas belum ada |

## 4. Struktur media bersama Django dan AI

Backend pengukuran dan Django membaca root yang sama dari `DASHBOARD_MEDIA_ROOT`. Nilai bawaan mengikuti `media_root` di `configs/dashboard.json`, yaitu `data/media`. Jika kedua proses memakai akun berbeda di Linux, siapkan direktori media yang dapat dibaca oleh grup bersama. Direktori media diabaikan oleh Git.

```
data/media/
  snapshot/<camera_id>/terbaru.jpg   snapshot terbaru
  snapshot/<camera_id>/status.json   identitas frame, timestamp, dan ketersediaan
  frame/<camera_id>/<frame_id>.jpg   frame resmi untuk Django, dengan ROI dan kotak YOLO
  frame-asli/<camera_id>/<frame_id>.png  arsip lokal frame masukan YOLO
  rekaman/<camera_id>/<nama>.mp4     rekaman CCTV untuk instansi
```

Pembaca CCTV memperbarui snapshot sekitar sekali per detik tanpa memicu inferensi. Status menyimpan `camera_id`, `frame_id`, waktu sumber jika tersedia, waktu penerimaan, serta `available` dan `reason`. Saat sumber gagal, gambar terakhir masih dapat tampil dengan status **terlambat**. Saat metadata belum ada, Django memakai umur file JPEG.

Pengukuran yang valid mengarsipkan piksel masukan YOLO dalam PNG dan menulis JPEG beranotasi dari frame yang sama. Keduanya memakai pasangan `camera_id` dan `frame_id` dari pesan pengukuran. Snapshot boleh berubah, sementara berkas resmi tetap tersedia untuk ID sebelumnya. Django melayani JPEG resmi melalui akses petugas. Berkas PNG berfungsi sebagai arsip lokal. Pengukuran gagal atau frame kedaluwarsa tidak membuat arsip pengukuran yang valid.

`camera_id` harus terdaftar di `configs/dashboard.json`. `frame_id` dan nama file MP4 memakai karakter yang diizinkan oleh validator Django; path yang keluar dari folder media ditolak. Penyimpanan arsip berlangsung setelah timer `total_ai_ms` berhenti. Angka pemrosesan AI W12 mengukur tahap AI hingga hasil pengukuran siap.

Bukti uji terpisah tersedia di [uji media Rizky W11-T10](../../evidence/S05/uji-media-rizky-w11-t10.json). Uji ini memakai YOLO dan rekaman A–C pada mesin pengujian. Rute Django diuji dengan identitas pengukuran dari hasil lokal yang sama.

Pemeriksaan otomatis dapat diulang dari root repo.

```bash
python -m unittest ai.tests.test_media_cctv
python backend/dashboard/manage.py test api --settings=situs.settings_uji
```

## 5. Menjalankan di jaringan lokal

1. Pasang dependensi: `py -m pip install -r backend/dashboard/requirements.txt`.
2. Isi `.env` (contoh di `.env.example`): `DASHBOARD_SECRET_KEY`, `DASHBOARD_ALLOWED_HOSTS` (tambahkan IP laptop, mis. `192.168.137.1`), dan `DASHBOARD_INFLUXDB_TOKEN` hanya-baca:
   ```
   docker exec kelompok10-influxdb influx bucket list --name traffic
   docker exec kelompok10-influxdb influx auth create --org kelompok-10 --read-bucket <ID_BUCKET> --description dashboard-baca
   ```
3. Siapkan basis data akun dan akun uji:
   ```
   py backend/dashboard/manage.py migrate
   py backend/dashboard/manage.py siapkan_akun_uji
   ```
   Password akun `petugas_uji` dicetak sekali. Ganti dengan `--reset`.
4. Jalankan: `py backend/dashboard/manage.py runserver 0.0.0.0:8000`. Akses dari perangkat lain di jaringan yang sama memerlukan aturan firewall masuk TCP 8000.
5. Uji otomatis: `py backend/dashboard/manage.py test api --settings=situs.settings_uji -v 2`.

Frontend Vue sebaiknya memanggil API dari asal yang sama (proxy `/api` pada Vite) agar cookie sesi dan CSRF berfungsi. Bila berbeda asal, isi `DASHBOARD_CSRF_TRUSTED_ORIGINS`.

## 6. Contoh respons

Diambil dari uji langsung 12 Desember 2026 terhadap InfluxDB lokal dengan rentang `-7d`. Node-RED sudah dijalankan ulang sehingga detail berasal dari cadangan InfluxDB. Data berasal dari uji integrasi 10 Desember 2026 (parameter draft), bukan data lalu lintas aktual.

`GET /api/publik/kamera/` (satu kamera):

```json
{
  "camera_id": "cctv-A", "phase": "A", "nama": "Kamera A",
  "snapshot": {"tersedia": true, "status_sumber": "terlambat", "waktu": "2026-12-12T03:12:46.808095Z",
               "umur_detik": 148.2, "url": "/api/publik/kamera/cctv-A/snapshot.jpg"},
  "ringkasan": {"kondisi": "data_tersedia", "waktu_pengukuran": "2026-12-10T13:11:23.629Z",
                "kategori": "sedang", "rekomendasi_hijau_s": 27, "status_rencana": "tersedia"}
}
```

`GET /api/instansi/kamera/` (satu kamera, cadangan InfluxDB):

```json
{
  "camera_id": "cctv-A", "phase": "A", "nama": "Kamera A", "snapshot_publik": true,
  "snapshot": {"tersedia": true, "status_sumber": "terlambat", "waktu": "2026-12-12T03:12:46.808095Z",
               "umur_detik": 149.7, "url": "/api/instansi/kamera/cctv-A/snapshot.jpg"},
  "sumber_detail": "influxdb_cadangan",
  "pengukuran": {
    "measurement_id": "7a17119984d049ceba0053d184209b37", "session_id": "boot-fedf61852c9f", "turn_id": 22,
    "controller_id": "esp32-01", "camera_id": "cctv-A", "frame_id": null, "phase": "A",
    "measured_at": "2026-12-10T13:11:23.629Z", "measurement_valid": true,
    "measurement_status": "valid_with_vehicles", "failure_reason": null,
    "vehicle_count": 25, "density_k": 1388.888888888889,
    "plan_available": true, "plan_status": "plan_ready",
    "plan": {"plan_id": "plan-boot-fedf61852c9f-22", "planned_at": "2026-12-10T13:11:23.629Z",
             "category": "sedang", "green_proposed_s": 27, "green_s": 27, "parameter_version": null},
    "frame": {"tersedia": false, "url": null}
  }
}
```

Bila Node-RED memiliki datanya, `sumber_detail` bernilai `"nodered"`, `pengukuran` mengikuti kontrak pada `evidence/S05/pemeriksaan-dashboard-lokal.md`, dan `frame.url` terisi bila berkas frame ada, mis. `/api/instansi/frame/cctv-A/frame-w11-A-0203.jpg`.

## 7. Hasil uji

| Uji | Hasil |
|---|---|
| Uji otomatis (`api.tests.test_api`): publik tanpa data internal, kamera tanpa izin tayang, status snapshot, hanya-baca, 401/403/200 per peran pada 6 endpoint instansi, login/logout dengan CSRF, path traversal frame/MP4, Range MP4 (206/416), cadangan InfluxDB, Node-RED 404/500/respons rusak, akun uji | **23/23 OK** |
| Uji langsung InfluxDB lokal: indeks `measurement_id` terbaru cctv-A/B/C dan cadangan detail | Berhasil (rentang `-7d`) |
| Uji langsung HTTP: anonim 401, login tanpa CSRF 403, login salah 401, login benar, daftar dan Range MP4 (206, `bytes 0-99/4096`), traversal 404, logout lalu 401 | Berhasil |
| Pemutaran klip asli APPI 2 pada halaman petugas | Berhasil diputar, dijeda, dan digeser. Data pengukuran yang tampil masih memakai data contoh. [Bukti uji Ikrom](../../evidence/S05/pemeriksaan-dashboard-lokal.md#uji-lokal-15-desember-2026). |

## 8. Belum selesai dan tindak lanjut

| Butir | PIC |
|---|---|
| Klip asli `data/media/rekaman/cctv-A/appi-pagi.mp4` sudah diuji di laptop Ikrom. Sediakan salinan lokal di mesin uji tim sesuai izin akses. [Hasil uji](../../evidence/S05/pemeriksaan-dashboard-lokal.md) | Putu, berkas dari Ikrom |
| Ulangi uji pencocokan frame resmi pada sesi live tim dengan Node-RED dan InfluxDB yang aktif | Bintang, Putu, dan Ikrom |
| Indeks Node-RED hilang saat restart; pertimbangkan `contextStorage` persisten agar `frame_id` tetap tersedia | Ikrom |
| Port Node-RED 1880 (termasuk API internal) terbuka di semua antarmuka laptop; batasi sebelum akses publik | Putu/Ikrom |
| Akses HTTPS publik dan `DASHBOARD_HTTPS=1` | Putu (S06-W14-T07) |
| Konfirmasi izin tayang snapshot per kamera (`snapshot_publik`) | NICY |
