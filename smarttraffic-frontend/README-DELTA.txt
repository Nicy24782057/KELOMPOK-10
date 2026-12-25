DELTA — Landing page, dashboard publik & admin SmartTraffic
================================

PEMASANGAN (Windows / VS Code)
1. Hentikan Vite di terminal dengan Ctrl+C.
2. Ekstrak semua isi ZIP langsung ke folder D:\Kuliah\smarttraffic-frontend.
   Pilih Replace / Replace the files in the destination saat Windows
   meminta konfirmasi. Folder src dan public digabung dengan yang sudah ada.
   Pastikan public/models/SmartTraffic_YOLO.glb diganti.
   Jangan buat subfolder smarttraffic-frontend di dalam project.
3. Jalankan di terminal project:
      npm.cmd run dev
4. Buka alamat yang ditampilkan (biasanya http://localhost:5173).
   Jika masih melihat model lama, refresh dengan Ctrl+F5.

ZIP ini berisi file frontend untuk project Vite React yang sudah dibuat.
package.json, package-lock.json, vite.config.* dan node_modules tidak
ditimpa. Jika dependency utama belum tersedia, jalankan:
      npm.cmd install three @react-three/fiber
Drei tidak diperlukan.

PENGGUNAAN
- Tombol Siang/Malam di navbar mengubah tema halaman dan pencahayaan
  pada model 3D. Transisi siang/malam pada cahaya, material, efek dan UI
  berlangsung cepat sekitar 0,5 detik, dengan ease-out.
  Waktu transisi mengikuti waktu nyata agar tidak memanjang saat FPS turun. Pilihan disimpan di browser.
- Animasi dan countdown tetap berjalan pada waktu yang sama ketika mode
  diubah; tidak perlu memuat model lagi. Jika simulasi dijeda,
  transisi tema tetap berjalan tanpa menggerakkan kendaraan.
  Preferensi reduced motion membuat tema berubah langsung.
- Kecepatan animasi 0,7x (70% dari sebelumnya); kendaraan, sinyal, CCTV
  dan bounding box memakai waktu simulasi yang sama. Countdown menunjukkan
  sisa detik pada laju pemutaran tersebut.
- Tombol play/pause berada di pojok kiri bawah landing page.
- Preferensi reduced motion di browser membuat animasi dimulai dalam
  keadaan jeda.
- Dashboard publik berada langsung di bawah landing page dalam satu halaman.
  Scroll ke bawah, klik Dashboard atau Lihat Pantauan untuk menuju bagian
  tersebut. Menu aktif mengikuti posisi scroll. Navbar tetap terlihat di
  Home; di Dashboard, navbar menyembunyikan diri setelah 4 detik tanpa
  aktivitas, lalu muncul lagi saat mouse/touch, scroll atau keyboard.
  Fokus keyboard pada navigasi tetap dipertahankan.
  Bagian bawah visual 3D memudar ke warna latar yang sama dengan dashboard
  (siang/malam), tanpa bingkai luar atau garis pemisah yang kontras.
  Tampil tiga kartu berlabel B (Barat), T (Timur), S (Selatan) dengan lampu merah,
  kuning, hijau, countdown lingkaran serta kategori kepadatan.
- Mode Siang/Malam berlaku untuk Home, Dashboard, Login dan Admin, disimpan bersama.
  Versi mobile menumpuk tiga kartu secara vertikal.
- Dashboard memuat data CONTOH, terpisah dari simulasi 3D Home. Countdown
  bergerak setiap detik, dengan siklus lampu demo dan kategori berubah
  di awal setiap siklus. Dashboard publik dan admin memakai satu jam
  demo dan fase berurutan Barat -> Selatan -> Timur. Durasi hijau
  contoh 18/28/42 detik mengikuti kategori kepadatan, dengan kuning
  dan jeda semua merah. Durasi satu siklus adalah jumlah seluruh fase.
  Jangan gunakan informasi contoh sebagai kondisi lalu lintas aktual.
- Login membuka halaman tersendiri (#login), sesuai mockup siang/malam.
  Form email/username dan kata sandi, termasuk tombol tampil/sembunyi
  kata sandi. Navbar Home/Dashboard mengembalikan pengguna ke halaman
  publik. Tema disimpan bersama di seluruh halaman.
- Panel login memakai model GLB dan animasi 3D yang sama dengan Home,
  termasuk bounding box, sinyal, CCTV, countdown dan transisi siang/malam.
  Kamera tetap isometrik; panel dipotong sesuai ukuran agar tidak merender
  piksel di luar panel. DPR login maksimum 1 dan adaptif di perangkat lambat.
  Hanya satu scene aktif pada satu waktu. Pada mobile, model baru dimuat
  ketika panel terlihat; playback dijeda saat panel di luar viewport.
  Tombol play/pause tersedia di sudut kiri bawah visual login.
  Poster digunakan saat memuat atau jika WebGL gagal.
- Form login belum terhubung ke autentikasi backend. Tombol Masuk hanya
  menampilkan pesan bahwa server belum terhubung, tidak mengirim,
  menyimpan, atau memvalidasi kredensial secara lokal.

DASHBOARD ADMIN
- Buka Login lalu klik Pratinjau dashboard admin, atau buka #admin.
  Ini akses DEMO, bukan autentikasi sungguhan. Tidak ada akun/password
  bawaan. Untuk produksi, akses perlu dilindungi oleh autentikasi dan
  otorisasi backend, termasuk endpoint API dan CCTV.
- Ikhtisar mengikuti mockup revisi: ringkasan 4 metrik, status tiga lampu
  dan countdown, grafik tren kendaraan dan kepadatan per lajur.
  Tidak ada panel CCTV di Ikhtisar. Layout ringkas desktop, dapat scroll
  pada layar kecil atau zoom tinggi.
- Sidebar hanya tiga menu: Ikhtisar (#admin), Monitoring & Lampu
  (#admin/cctv), Analitik & Riwayat (#admin/analytics). Pengaturan dan
  Perangkat IoT dihapus sebagai halaman tersendiri; indikator ESP32
  dipertahankan pada Ikhtisar.
- Monitoring & Lampu menampilkan tiga kartu dengan susunan yang sama.
  Masing-masing mempunyai cuplikan contoh, pilihan YOLO/Asli, toggle ROI,
  jumlah kendaraan, nilai K, panel status kepadatan rendah/sedang/tinggi,
  dan countdown lampu. Rincian jenis kendaraan ada pada halaman detail.
  Lihat detail atau tombol perbesar membuka halaman khusus
  #admin/cctv/barat, #admin/cctv/timur, #admin/cctv/selatan; pilih lajur
  untuk beralih. Detail memuat tampilan kamera besar, confidence contoh,
  rekap kendaraan, status lampu, informasi kamera dan pemrosesan.
  Tombol layar penuh membuka penampil besar, dapat ditutup dengan Esc.
  Ekspor contoh menghasilkan CSV daftar sorotan deteksi.
- Analitik & Riwayat menampilkan rekap per SIKLUS, bukan per 5 menit.
  Satu siklus selesai setelah ketiga fase Barat, Selatan, Timur selesai
  (termasuk kuning dan jeda semua merah). Durasi berubah sesuai contoh
  kepadatan. Rekap memuat nomor siklus, timestamp selesai tanggal/jam
  WIB, durasi siklus, jumlah kendaraan tiap lajur dan 3/3 fase selesai.
  Angka adalah contoh pengamatan ROI saat fase dimulai, bukan jumlah
  kendaraan unik yang melintas.
- Tujuh siklus ilustrasi awal tersedia saat demo dibuka. Selanjutnya
  satu record baru muncul setiap siklus demo benar-benar selesai,
  dengan waktu selesai dihitung dari batas siklus (bukan saat refresh).
  Riwayat menyimpan jendela 30 siklus terakhir untuk satu sesi halaman;
  refresh memulai demo baru. Filter 3/7/15/semua siklus yang tersedia dan
  lajur mengubah statistik, grafik, tabel dan ekspor CSV. CSV juga memuat
  durasi hijau tiap lajur. Sumber data bukan backend.
- Integrasi backend kelak perlu menyimpan record dengan ID siklus unik,
  waktu mulai/selesai, hasil pengamatan tiap fase dan durasi aktual,
  hanya setelah ketiga fase selesai, agar rekap tidak terduplikasi.
  Durasi, ambang kepadatan dan rencana lampu sekarang hanya contoh UI,
  bukan algoritma pengendali lampu yang telah divalidasi.
- Tombol Halaman publik kembali ke dashboard publik; Keluar mengembalikan
  ke Login. Rute lama controls/history diarahkan secara tampilan ke
  halaman gabungan; devices/settings menampilkan Ikhtisar.
- Tema Siang/Malam mengikuti pilihan tema seluruh web. Layout menyesuaikan
  desktop, tablet dan ponsel. Halaman admin tidak memuat scene 3D.
- Foto CCTV dan kotak YOLO hanya ilustrasi; jumlah kendaraan, grafik,
  kepadatan, riwayat dan koneksi adalah contoh, bukan hasil inferensi
  YOLO atau pembacaan alat. Tidak ada stream video/REST/WebSocket aktif.
  Kontrol lampu tidak mengirim perintah ke ESP32.
- Saat backend tersedia, gunakan data sumber yang sama untuk publik dan
  admin, dengan otorisasi untuk endpoint khusus admin. Hubungkan stream
  kamera, hasil inferensi, status koneksi perangkat, riwayat dan kontrol
  lampu tervalidasi; jangan mengandalkan demo sebagai kontrol perangkat.

PERSIAPAN BACKEND DASHBOARD
- src/PublicDashboard.jsx menampilkan data lane sebagai kartu. Sumber demo
  ada di src/publicTraffic.js, dengan format tiap lajur:
  { id, name, angle, state, remainingSeconds, phaseDurationSeconds, density }
  state: green | yellow | red, density: low | medium | high.
- Ketika API siap, ganti sumber data demo dengan adapter API/WebSocket
  sebenarnya; phaseDurationSeconds dipakai sebagai total durasi fase
  untuk cincin, remainingSeconds adalah sisa waktu warna saat ini.
  Tampilkan status data offline/kedaluwarsa sebelum menyatakan data aktual.
  Jangan memakai jadwal demo sebagai pengendali perangkat.
- Tidak ada request ke backend atau kredensial. Dashboard publik dan admin
  tidak memakai WebGL.
  Model 3D dimuat saat bagian Home atau visual Login dikunjungi, dan playback otomatis dijeda
  ketika scene di luar viewport, lalu lanjut sesuai preferensi putar/jeda
  pengguna. Tautan #dashboard langsung menggulir ke dashboard tanpa
  memuat model sampai pengguna kembali ke bagian Home atau membuka Login.

OPTIMASI PERFORMA
- GLB web: 30.8 MB -> 21.1 MB; 914.908 -> 723.449 segitiga. Bagian
  statis di luar pandangan dan bayangan kamera dibuang secara konservatif;
  penyederhanaan mesh kota dengan batas galat estimasi 0,009 unit.
  Kendaraan, material, kamera, lintasan dan keyframe tidak diubah.
- Resolusi WebGL menyesuaikan FPS (0,60 hingga 1,25 DPR); kualitas
  gambar dapat sedikit lebih lembut pada perangkat lambat.
- Pembaruan shadow map dibatasi frekuensinya, tanpa mengganti warna atau
  lokasi lampu. Shader point-light sama untuk siang dan malam; lampu
  mati atau di luar radius dilewati tanpa menghitung BRDF/pantulan.
  Mode malam tidak memicu kompilasi ulang shader utama ketika fade.
- Bayangan yang sudah ada dipakai kembali saat tema diubah; perubahan
  resolusi adaptif ditunda sampai fade selesai. Gradient overlay memakai
  mask tetap dan transisi opacity agar tidak perlu melukis ulang gradient.
- Pemuatan pertama dapat sedikit lebih berat karena shader kedua mode
  disiapkan sekaligus. Pada versi Three yang tidak cocok, shader asli
  digunakan sebagai fallback.
- Bounding box diinterpolasi antar frame untuk menghindari gerakan
  patah-patah; tetap hilang saat kendaraan tidak ada.
- Tidak perlu dependency baru. Gunakan browser dengan akselerasi GPU aktif;
  FPS bergantung pada perangkat dan ukuran layar.

PEMBARUAN 3D
- Model kota diekspor dari DELTA_Simpang.blend, geometri digabung per material
  dan bevel kecil diringankan untuk WebGL. Kendaraan dan animasi yang sama
  dipertahankan dari GLB sebelumnya, termasuk motor jalur Selatan.
- Tiang L, dua kepala sinyal per jalur, CCTV per jalur, lampu gantung Timur
  yang menghadap timur, pemindaian bergerak, serta lampu siang/malam.
- Intensitas cahaya lingkungan, material emisi kaca bangunan, lampu
  kendaraan dan pantulan warna sinyal berubah pada mode malam. Efek glow
  dan pantulan dibuat kembali di WebGL, sehingga tidak identik dengan
  render Cycles di Blender.
- Kamera orthographic dan sudut kamera sebelumnya dipertahankan; kanvas
  pada desktop sedikit digeser untuk ruang teks. Framing dinaikkan 60 px
  pada acuan 1920 x 1080 agar jalur Selatan lebih terlihat; kamera tidak
  diputar atau di-zoom, dan semua anotasi digeser bersamanya. Pada mobile, model ada
  di bawah headline.
- Label kotak deteksi hanya menampilkan jenis kendaraan (Mobil, Motor,
  Bus, Truk), tanpa nomor ID. ID internal dipertahankan untuk pencocokan
  animasi/simulasi. Kotak tidak tampil ketika kendaraan hilang atau
  sebagian besar berada di luar bingkai.
- Dua putaran simulasi, 56 detik waktu model (80 detik pemutaran pada
  laju 0,7x), 30 fps, 1.680 frame, dengan jadwal hijau
  adaptif, kuning dan semua merah. Countdown menggunakan jadwal yang sama.
- Jika WebGL gagal, tampil poster hasil render mode yang dipilih
  dan tersedia tombol Coba lagi.
- Model 3D di Home dan Login. Dashboard publik/admin dan login belum terhubung backend.
  Kotak serta waktu lampu masih simulasi, belum terhubung ke YOLO real-time,
  API atau sistem IoT.

STRUKTUR
  index.html                 titik masuk Vite + favicon DELTA
  src/App.jsx                halaman Home, Dashboard, Login, Admin dan toggle tema
  src/AdminDashboard.jsx     tiga halaman admin, detail CCTV, filter dan ekspor CSV
  src/AdminDashboard.css     desain admin siang/malam responsif
  src/AdminIcon.jsx          ikon antarmuka admin
  src/adminTraffic.js        data kamera, bounding box dan confidence contoh, metrik dan riwayat demo
  src/demoClock.js           waktu countdown demo bersama + epoch timestamp
  src/LoginPage.jsx          form login operator; placeholder integrasi autentikasi
  src/LoginPage.css          desain login siang/malam
  src/PublicDashboard.jsx    kartu publik tiga lajur
  src/PublicDashboard.css    desain dashboard siang/malam
  src/publicTraffic.js       siklus demo adaptif, countdown dan rekap selesai (ganti dengan API)
  src/TrafficScene.jsx       model GLB, kamera, playback dan anotasi
  src/SceneEffects.jsx       sapuan CCTV, glow dan pencahayaan dinamis
  src/themeMotion.js         interpolasi tema dan offset framing
  src/fastPointLights.js     skip point-light nol/di luar jangkauan
  src/lighting.json          posisi CCTV/sinyal/lampu dari Blender
  src/traffic.js             jadwal, hitungan dan countdown
  src/simulation.json        kamera, 1680 frame bounding box dan hitungan
  src/index.css              font dan reset
  src/App.css                desain responsif dan tema
  public/models/             GLB kota baru dan kendaraan animasi
  public/images/             logo, poster siang/malam, ilustrasi CCTV admin
  public/fonts/              font Inter beserta lisensi

REVISI MONITORING & LAMPU
- Outline kartu lajur otomatis mengikuti sinyal hijau, kuning, atau merah pada lajur tersebut di kedua tema.
- Panel kepadatan mempertahankan kategori dan skala horizontal; batang bergaya sinyal dihapus.
- Menu Operator DELTA hanya berisi keluar dari demo. Tombol Halaman publik di topbar tetap ada.

LOGO DELTA
- Wordmark logo baru dengan tagline asli tampil hitam saat siang dan putih saat malam, termasuk pada halaman publik, login, dan admin.
- Sidebar admin ringkas memakai simbol D dari logo yang sama. Ikon tab mengikuti tema; warna merah, kuning dan hijau logo tetap asli.
- Versi SVG dari file ELTA.zip digunakan untuk logo penuh dan simbol. Bidang latar ekspor dihapus dan viewBox disesuaikan; teks/path vektor dipertahankan, sementara gambar PNG dan mask simbol D yang sudah tertanam digabung menjadi PNG transparan di dalam SVG agar kompatibel dengan browser.
