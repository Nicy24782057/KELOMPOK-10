# Kesesuaian dashboard dengan proposal dan repo

Sumber: proposal (KF-12–KF-16, Tabel 4.3, 4.7, bagian 4.5.1), `docs/pengujian/rencana-uji.md` (UJI-35–UJI-39),
`docs/operasional/dashboard-lokal.md` (API Django S05-W11-T07).

| Kebutuhan / uji | Yang diminta | Di dashboard |
|---|---|---|
| Stack (Tabel 4.7) | Vue 3 + Vuetify, API Django | Vue 3 + Vuetify, memanggil API Django lewat proxy `/api` Vite |
| KF-12 / UJI-35 | Snapshot CCTV A, B, C, identitas kamera, waktu gambar, status sumber; publik hanya yang diizinkan | Kartu kamera: CCTV A/B/C + lokasi, jam gambar, status Aktif/Terlambat/Tidak tersedia; publik memakai `/api/publik/` (hanya `snapshot_publik: true`) |
| KF-13 / UJI-36 publik | Ringkasan, kategori kepadatan, rekomendasi durasi hijau | Kategori Lancar/Sedang/Padat (rendah/sedang/tinggi), durasi hijau, ringkasan tiga kamera |
| KF-13 / UJI-36 panel | Satu pengukuran per giliran kamera, frame YOLO, kendaraan dalam ROI, kepadatan, kategori, durasi; `camera_id`, `frame_id`, `measurement_id` dapat dicocokkan | Kartu per kamera di Ruang Pemantauan: tombol YOLO untuk frame deteksi, jumlah kendaraan di ROI, kepadatan, kategori, durasi, dan tombol Detail yang membuka jendela detail CCTV berisi measurement_id, frame_id, sesi/giliran, plan_id, versi parameter, sumber |
| UJI-36 status | "Data tidak tersedia" untuk pengukuran gagal, "Durasi belum tersedia" untuk rencana tertunda, 0 kendaraan = ROI kosong valid | Ketiganya ditampilkan; dapat dicoba dengan Simulasi gangguan |
| KF-14 / UJI-37 | Dibuka lewat HTTP di jaringan lokal, publik hanya-baca tanpa akun | `npm run dev:lan`; halaman utama tanpa login, tidak ada aksi ubah data. HTTPS/Cloudflare Tunnel: tahap S06 (Putu) |
| KF-15 / UJI-38 | Pilih MP4, identitas kamera, waktu perekaman, putar, jeda, geser, penanda rekaman tidak tersedia | Video langsung berputar di kartu tiap kamera (tanpa tab terpisah, sesuai permintaan), dengan putar/jeda/geser/suara/layar penuh, waktu rekaman di pojok video dan Detail, pilihan rekaman bila lebih dari satu (di jendela Detail), penanda "Rekaman tidak tersedia" |
| KF-16 / UJI-39 | Masuk dengan akun Django berwenang; izin diperiksa pada halaman, API, media | Halaman Masuk (sesi + CSRF Django), penjaga rute `/pemantauan`, akun tanpa izin ditolak, 401/403 kembali ke Masuk. Pemeriksaan API/media tetap di Django |
| Penamaan | Tidak memakai kata "akun instansi"/"admin"/"pengukuran resmi" di tampilan | Memakai "Masuk" dan "Ruang Pemantauan" |
