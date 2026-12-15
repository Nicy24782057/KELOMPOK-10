# Dashboard Pantau Simpang (Vue 3 + Vuetify)

Frontend dashboard KELOMPOK-10, kartu **S05-W11-T08** (PIC: Nicy).
Dibuat dengan Vue 3, Vuetify, dan Vite sesuai proposal (KF-12 s.d. KF-16).

Ada dua tampilan:

| Halaman | Alamat | Akses | Isi |
|---|---|---|---|
| Halaman utama | `/` | Tanpa login, hanya-baca | Snapshot CCTV A (Simpang APPI 2), B (Prapatan Pingit), C (Simpang Sugeng Jeroni), status sumber, kategori kepadatan, rekomendasi durasi hijau, status rencana |
| Masuk | `/masuk` | Umum | Form nama pengguna dan kata sandi (akun Django) |
| Ruang Pemantauan | `/pemantauan` | Setelah masuk | Siaran CCTV Pemkot Yogya melalui HLS, rekaman MP4, frame YOLO, dan snapshot. Kartu memperlihatkan jumlah kendaraan di ROI, kerapatan, kategori, dan durasi hijau. Tombol Detail membuka pemutar lebih besar, pilihan rekaman bila ada lebih dari satu, serta identitas, waktu, dan sumber pengukuran. |

## 1. Yang perlu disiapkan

- **Node.js 20 atau lebih baru** (disarankan versi LTS terbaru) dari https://nodejs.org.
  Cek di terminal: `node -v` dan `npm -v`.

## 2. Menjalankan (mode data contoh, tanpa backend)

1. Buka terminal di folder `frontend/`.
2. Pasang dependensi (sekali saja):
   ```
   npm install
   ```
3. Jalankan:
   ```
   npm run dev
   ```
4. Buka browser ke **http://localhost:5173**
5. Untuk mencoba Ruang Pemantauan, klik **Masuk** di kanan atas, lalu pakai akun uji
   **petugas_uji** / **demo1234** (atau klik tombol *Isi otomatis*).

Akun tanpa izin untuk mencoba penolakan akses (UJI-39): **tamu_uji** / **demo1234**.

Untuk mencoba kondisi gangguan (UJI-35, UJI-36, UJI-38), klik label **Data contoh** di kiri atas lalu pilih
**Simulasi gangguan**, atau buka `http://localhost:5173/?skenario=gangguan`. Hasilnya: snapshot B *Terlambat*
dan durasinya tertunda, CCTV C *Data tidak tersedia* dengan snapshot dan rekaman tidak tersedia.

Mode ini memakai gambar CCTV, frame deteksi, dan video contoh di `public/mock/`.
Angka berubah sedikit setiap penyegaran supaya terlihat seperti data berjalan. **Bukan data lalu lintas aktual.**

Agar bisa dibuka dari HP/laptop lain di jaringan yang sama: `npm run dev:lan`,
lalu buka alamat `Network:` yang tampil di terminal (mis. `http://192.168.137.1:5173`).

## 3. Menyambungkan ke API Django (backend Putu, S05-W11-T07)

API sudah ada di repo: `backend/dashboard/` (lihat `docs/operasional/dashboard-lokal.md`).

1. Siapkan dependensi, basis data akun, dan akun petugas sesuai [panduan API lokal](../docs/operasional/dashboard-lokal.md#5-menjalankan-di-jaringan-lokal), lalu jalankan Django dari root proyek:
   ```
   py backend/dashboard/manage.py runserver 127.0.0.1:8000
   ```
2. Di folder `frontend/`, salin `.env.example` menjadi **`.env.local`** (Windows: `Copy-Item .env.example .env.local`), lalu sesuaikan pengaturannya:
   ```
   VITE_DATA_MODE=api
   VITE_API_TARGET=http://127.0.0.1:8000
   ```
   Isi `VITE_API_ARCHIVE=1` bila backend lokal menyajikan arsip pengukuran dan MP4 untuk pengujian. Dashboard akan menandai tampilan itu sebagai **Arsip uji**.
3. Hentikan `npm run dev` (Ctrl+C), lalu jalankan lagi `npm run dev`.
4. Buka http://localhost:5173. Masuk memakai akun Django, mis. `petugas_uji`
   (password dicetak oleh `py backend/dashboard/manage.py siapkan_akun_uji`).

Cara kerjanya: Vite meneruskan semua permintaan `/api/...` ke Django (proxy satu asal),
sehingga cookie sesi dan CSRF Django berjalan tanpa pengaturan CORS.

- **Live** memakai playlist HLS publik Pemkot Yogya yang diatur lewat `VITE_CCTV_A_HLS_URL`, `VITE_CCTV_B_HLS_URL`, dan `VITE_CCTV_C_HLS_URL`. Berkas `.env.example` memuat sumber untuk APPI 2, Pingit 1, dan Sugeng Jeroni 1. Kosongkan variabel suatu kamera untuk menyembunyikan tab **Live** pada kartu itu.
- **Rekaman** memakai MP4 yang dilayani API Django. Unduh rekaman Drive tim yang sudah diizinkan, lalu simpan berkas MP4 di `data/media/rekaman/<camera_id>/`, atau di bawah `DASHBOARD_MEDIA_ROOT`. Gunakan ID `cctv-A`, `cctv-B`, atau `cctv-C`. Untuk uji pemutar tanpa berkas Drive, gunakan MP4 berlabel `contoh` dari `frontend/public/mock/rekaman/`.
- Di **Ruang Pemantauan**, pilih **Live** untuk membuka siaran atau **Rekaman** untuk mencoba putar, jeda, dan geser posisi MP4. Pilihan **YOLO** menampilkan frame yang sesuai dengan ID pengukuran dari API. Jumlah kendaraan, kepadatan, dan durasi hijau mengikuti pengukuran serta rencana yang disimpan backend. Waktu dan sumber pengukuran tersedia di **Detail**.
- Bila membuka lewat IP laptop (`npm run dev:lan`), tambahkan IP tersebut ke
  `DASHBOARD_ALLOWED_HOSTS` di `.env` repo, mis. `localhost,127.0.0.1,192.168.137.1`, lalu jalankan Django di `0.0.0.0:8000`.
- Bila Django ada di komputer lain, cukup ganti `VITE_API_TARGET`, mis. `http://192.168.137.1:8000`.
- `VITE_API_BASE` hanya diisi bila frontend tidak memakai proxy dan memanggil Django dari asal berbeda
  (perlu `DASHBOARD_CSRF_TRUSTED_ORIGINS` dan pengaturan CORS di Django).
- `VITE_REFRESH_SECONDS` mengatur interval penyegaran otomatis (bawaan 15 detik).

Endpoint yang dipakai frontend:

| Fungsi | Endpoint |
|---|---|
| Halaman utama | `GET /api/publik/kamera/`, gambar dari `snapshot.url` |
| Masuk / keluar / cek sesi | `GET /api/auth/csrf/`, `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/saya/` |
| Data kamera setelah masuk | `GET /api/instansi/kamera/` (frame YOLO dari `pengukuran.frame.url`) |
| Rekaman | `GET /api/instansi/rekaman/`, video dari `url` (mendukung `Range` untuk geser posisi) |

Status yang ditangani: snapshot `aktif` / `terlambat` / `tidak_tersedia`; pengukuran
`valid_with_vehicles`, `zero_vehicle_valid` (0 kendaraan = ROI kosong yang sah),
`measurement_failed` (ditampilkan "Data tidak tersedia"), `measurement_not_recorded_yet`;
rencana `plan_ready` / `plan_not_available`; detail dari `nodered` atau `influxdb_cadangan`.
Frame resmi ditampilkan saat API menyediakan URL frame untuk ID pengukuran tersebut. 401/403 dari API mengarahkan kembali ke halaman Masuk.

Izin tetap diperiksa oleh Django di setiap API dan berkas media; penjaga rute di frontend hanya untuk kenyamanan tampilan.

## 4. Build untuk disajikan

```
npm run build
```
Hasil ada di folder `dist/`. Untuk mencoba hasil build: `npm run preview` (http://localhost:4173).

## 5. Struktur folder

```
dashboard-pantauan/
├── .env.example          contoh pengaturan (salin ke .env)
├── vite.config.js        proxy /api ke Django
├── public/mock/          snapshot, frame YOLO, dan MP4 contoh
└── src/
    ├── api/              django.js (API asli), mock.js (data contoh), index.js (pemilih mode)
    ├── components/       kartu kamera, panel pengukuran, pemutar video, dll.
    ├── views/            PublicView (halaman utama), LoginView (Masuk), MonitorView (Ruang Pemantauan)
    ├── utils/format.js   label Bahasa Indonesia, lokasi kamera, format waktu
    └── router/           rute dan penjaga akses
```

Nama lokasi kamera (Tabel 5.8 proposal) ada di `src/utils/format.js` bagian `LOKASI`.
Gambar contoh berasal dari `CCTV_*_Frame_Asli.png` dan `evidence/S04/deteksi-*.jpg` di repo.

## 6. Masalah umum

| Masalah | Solusi |
|---|---|
| `npm` tidak dikenal | Pasang Node.js, lalu tutup dan buka lagi terminal |
| Port 5173 dipakai | Vite otomatis memakai 5174 dst.; lihat alamat di terminal |
| Mode api: "Server tidak dapat dihubungi" | Pastikan Django berjalan dan `VITE_API_TARGET` benar, lalu jalankan ulang `npm run dev` |
| Mode api: masuk gagal 403 CSRF | Buka lewat `localhost:5173` (proxy), atau tambahkan IP ke `DASHBOARD_ALLOWED_HOSTS` |
| "Akun ini belum memiliki akses" | Akun belum masuk grup `petugas_instansi` di Django |
