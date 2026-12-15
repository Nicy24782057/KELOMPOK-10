# Revisi S05-W10-T01 Rizky Bintang Fadilah

## Profil kamera dan keterkaitan dengan kendali

Profil di `configs/cameras.s05-integrasi.json` dan bukti awal `evidence/S05/keluaran-ai.json` berasal dari GitHub main pada commit `ec8d15c4baf0e14f410291c0abd516e677001031`. Konfigurasi backend menunjuk ke profil integrasi ini. Panjang dan lajur tiap kamera sesuai dengan konfigurasi kendali, termasuk Pingit 36 m dan 2 lajur.

## Pemeriksaan pada 15 Desember 2026

Playlist APPI 2, Pingit 1, dan Bugisan 1 merespons HTTP 200 pada pemeriksaan awal melalui direktori CCTV Pemkot Yogyakarta. Satu frame tiap CCTV berhasil didekode pada pemeriksaan terpisah. Pencocokan otomatis dengan snapshot ROI S04 menemukan sudut pandang serupa dan dimensi sesuai profil.

| CCTV | Ukuran asli frame | Pencocokan sudut ROI, pergeseran terbesar | Pemutaran ulang frame yang baru dimasukkan ke buffer | Setelah buffer melewati 1.000 ms |
|---|---|---:|---|---|
| APPI 2 | 1280 × 720 | 0,50 px | Valid, 0 kendaraan terdeteksi | `frame_stale` |
| Pingit 1 | 1280 × 720 | 1,65 px | Valid, 6 kendaraan terdeteksi | `frame_stale` |
| Bugisan 1 | 1920 × 1080 | 1,21 px | Valid, 9 kendaraan terdeteksi | `frame_stale` |

Pergeseran dihitung dari transformasi parsial yang cocok dengan ciri visual antarkedua frame. Uji kedaluwarsa menggunakan frame HLS yang diputar ulang ke buffer lokal. Dasar umur frame adalah `server_buffer_residence`, sesuai profil. Semua hasil frame kedaluwarsa memiliki hitungan kendaraan kosong.

### Percobaan tiga pembaca HLS

Percobaan pada mesin uji sekitar 08:55–08:56 WIB melewati relay lokal menuju sumber publik karena pembukaan langsung melalui OpenCV mencapai batas waktu. Pada percobaan bersama ini, APPI 2 dan Bugisan 1 belum berhasil dibuka sampai pembaca menghasilkan frame. Pingit 1 sempat memberi keluaran valid. Dari 30 pengecekan buffer Pingit, 4 masih dalam ambang dan 26 melewati ambang ketika sumber tersendat.

Uji ini mendukung pencocokan frame APPI 2 dan perilaku frame kedaluwarsa. Validasi pembacaan ketiga stream secara stabil dalam satu sesi masih terbuka, sehingga nilai 1.000 ms di profil tetap menjadi ambang awal. Verifikasi perangkat ESP32 yang sudah tercatat di repo menggunakan sumber replay.

## Isi paket

- `configs/cameras.s05-integrasi.json` dan `evidence/S05/keluaran-ai.json` memuat profil dan bukti Sprint 5 yang sudah ditinjau dari main.
- [Bukti pemeriksaan baru](uji-hls-rizky-20261215.json) mencatat kecocokan frame, hasil valid dan kedaluwarsa, serta percobaan pembacaan bersama.
- [Panduan S06-W12-T01](../../tests/performance/README.md) memuat instrumen waktu AI, hasil uji lokal menggunakan rekaman, dan rekap 311 siklus untuk Putu.

Sumber kamera adalah [portal CCTV Pemkot Yogyakarta](https://cctv.jogjakota.go.id/).

## Serah terima porsi Rizky

Profil dan bukti validasi pengukuran A/B/C siap ditinjau. Uji satu frame per CCTV menunjukkan hasil valid saat frame masuk buffer dan penolakan dengan alasan `frame_stale` setelah melewati ambang awal.

Putu mengoordinasikan sesi dengan tiga sumber CCTV aktif dan backend untuk merekam umur buffer serta keluaran pada kondisi normal dan saat sumber bermasalah. Gunakan basis `server_buffer_residence` selama timestamp kamera belum tersedia. Hasil sesi tersebut dipakai untuk menilai ambang akhir. Jika sesi mencakup penerapan durasi pada ESP32, Dani memeriksa perangkat dan log aktual.
