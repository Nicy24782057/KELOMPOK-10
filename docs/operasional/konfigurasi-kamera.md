# S04 W06 — Konfigurasi kamera dan pembaca CCTV

| Fase | Kamera dan arah pendekat | ROI fisik | Dimensi snapshot | Versi dan gambar ROI |
|---|---|---|---|---|
| A | Simpang APPI 2, Jl. Menteri Supeno, barat daya | 18 m, 1 lajur | 1280 × 720 | `roi-A-20261202T104410Z-f7f0e6f6-maps-v2`, [ROI A](../../evidence/S04/roi-A.jpg) |
| B | Prapatan Pingit, utara | 36 m, 2 lajur | 1280 × 720 | `roi-B-20261202T105008Z-b3c1937b-maps-v1`, [ROI B](../../evidence/S04/roi-B.jpg) |
| C | Simpang Sugeng Jeroni (Bugisan) 1, timur | 30 m, 2 lajur | 1920 × 1080 | `roi-C-20261202T105057Z-bb303b4e-maps-v1`, [ROI C](../../evidence/S04/roi-C.jpg) |

Poligon berasal dari hasil penandaan tim di `S04.zip`. Koordinatnya memakai piksel frame asli. Contoh konfigurasi menyimpan koordinat, ukuran, versi, dan SHA-256 masing-masing snapshot. Pemeriksaan mendekode ketiga gambar, mencocokkan ukuran dan SHA-256, dan memvalidasi poligon sederhana di dalam frame. Panjang mengikuti tangkapan layar pengukuran Google Maps mode satelit pada 6 Desember 2026. Untuk APPI 2, tim memakai segmen 18 m yang terlihat optimal dari CCTV.

Dimensi di atas merupakan hasil pemeriksaan **snapshot pengembangan**. Status `geometry_verified` masih `false` sambil menunggu pemeriksaan dimensi dan kecocokan poligon pada rekaman kalibrasi. Lembar pengamatan menyebut Gang sebagai patokan belakang A dan Trotoar merah sebagai patokan belakang C. Batas piksel mengikuti poligon yang telah ditandai tim.

Gambar ROI JPG berasal dari `roi.png` bertitik acuan pada ketiga folder `-maps-v1` di `S04.zip`. Untuk APPI 2, versi `maps-v2` merekam koreksi panjang fisik menjadi 18 m dengan koordinat piksel dari penandaan tim. SHA-256 di konfigurasi merujuk pada `frame-asli.png` di paket.

## Bukti pengukuran Google Maps (W06-T02)

Ketiga tangkapan layar mode satelit menampilkan dua titik ukur, garis ukur, dan panjang dalam meter. Patokan depan dan belakang pada kolom berikut berasal dari lembar pengamatan. Kecocokan batas itu pada setiap frame kalibrasi diperiksa saat frame ditautkan ke siklusnya.

| Fase | Patokan depan dan belakang pada lembar | Hasil ukur | Bukti 6 Desember 2026 |
|---|---|---:|---|
| A | Batas depan zebra cross ke gang | 18 m | [APPI 2](../../evidence/S04/ukur-roi-A.webp) |
| B | Zebra cross ke Dealer Yamaha | 36 m | [Pingit 1](../../evidence/S04/ukur-roi-B.webp) |
| C | Zebra cross ke trotoar merah | 30 m | [Sugeng Jeroni 1](../../evidence/S04/ukur-roi-C.webp) |

## Pemeriksaan pembacaan dan waktu

[Contoh konfigurasi kamera](../../configs/cameras.example.json) menggunakan `CCTV_A_SOURCE`, `CCTV_B_SOURCE`, dan `CCTV_C_SOURCE` untuk lokasi sumber aktif dalam konfigurasi lokal. Pembaca memakai satu buffer per kamera dan mengembalikan salinan frame. Kegagalan dekode atau perubahan dimensi menghasilkan status gagal. Pemeriksaan umur menyimpan waktu penerimaan dan dapat menggunakan timestamp sumber apabila integrasi sumber menyediakannya. Umur tinggal di buffer hanya mengukur waktu sejak frame diterima server.

[Bukti sumber](../../evidence/S04/pemeriksaan-sumber.csv) memuat pemeriksaan tiga snapshot, riwayat percobaan akses, dan hasil akses live dari laptop tim.

### Tautan HLS yang diuji (W06-T01)

| Fase | Variabel sumber | Tautan yang diberikan tim |
|---|---|---|
| A | `CCTV_A_SOURCE` | [APPI 2, Jl. Menteri Supeno](https://cctvjss.jogjakota.go.id/atcs/ATCS_Lampu_Merah_JlMentriSupeno2.stream/chunklist_w1451245392.m3u8) |
| B | `CCTV_B_SOURCE` | [Pingit 1](https://cctvjss.jogjakota.go.id/atcs/ATCS_Lampu_Merah_Pingit1.stream/chunklist_w1346208118.m3u8) |
| C | `CCTV_C_SOURCE` | [Sugeng Jeroni (Bugisan) 1](https://cctvjss.jogjakota.go.id/atcs/ATCS_Lampu_Merah_SugengJeroni1.stream/chunklist_w170892418.m3u8) |

Pada 6 Desember 2026 sekitar pukul 14.56 WIB, percobaan HTTPS dari lingkungan pemeriksaan kehabisan waktu. Pada uji ulang pukul 15.43 WIB dari laptop tim, ketiga tautan berhasil dibuka dan satu frame berhasil didekode dari setiap sumber. Ukuran frame yang diterima cocok dengan konfigurasi ROI.

| Fase | Ukuran frame live | Waktu diterima pada 6 Desember 2026 (WIB) | Umur dalam buffer (ms) | Hasil uji umur |
|---|---|---|---:|---|
| A | 1280 × 720 | 15:43:41 | 1,158 | Lulus |
| B | 1280 × 720 | 15:43:43 | 0,641 | Lulus |
| C | 1920 × 1080 | 15:43:46 | 1,223 | Lulus |

Waktu penerimaan ditampilkan sampai satuan detik. Nilai UTC lengkap dan riwayat uji tersedia di CSV. Ketiga frame lulus batas uji buffer sementara 1.000 ms. Timestamp kamera kosong pada pengujian ini, sehingga umur sejak perekaman belum terukur. Pemeriksaan posisi poligon pada rekaman kalibrasi dilakukan saat frame ditautkan ke tiap siklus.

## Memeriksa sumber aktif tanpa YOLO

Jalankan dari root repositori dengan OpenCV. Isi variabel sumber pada lingkungan lokal yang berwenang. Profil [uji ulang W06](../../configs/cameras.w06-test.json) memakai ambang umur buffer 1.000 ms yang dicatat pada uji laptop.

```bash
python -m ai.hitung_snapshot --check-config
python -m ai.hitung_snapshot --check-sources --config configs/cameras.w06-test.json \
  --output data/outputs/pemeriksaan-sumber-aktif.csv
```

Pemeriksaan menulis satu baris per kamera yang memuat status akses, dekode, waktu penerimaan, dan pemeriksaan umur. Dekode tetap diperiksa ketika dasar atau batas umur masih kosong. Gunakan `--config` untuk menunjuk konfigurasi lain setelah dasar dan batas umur ditetapkan. Kode keluar `0` berarti ketiga sumber lulus akses, dekode, dan pemeriksaan umur. Kode keluar `1` berarti setidaknya satu sumber mempunyai alasan yang perlu diperiksa di CSV. Kolom SHA-256 diisi pada bukti snapshot yang diarsipkan.

Pemeriksaan membatasi pembukaan dan pembacaan masing-masing sampai 10 detik per sumber. `width_px` dan `height_px` berasal dari frame yang berhasil didekode, termasuk ketika ukurannya berbeda dari ROI. `frame_received_ts` berasal dari jam komputer pemeriksa dan dicatat dalam UTC.

Mode ini mencatat waktu penerimaan dari pembaca. Jika integrasi sumber menyediakan timestamp asli, teruskan nilai tersebut melalui `perbarui(source_at=...)`. Untuk sumber dengan dasar `source_timestamp`, pemeriksaan umur tetap tertunda ketika timestamp asli belum tersedia.

Untuk uji buffer, `server_buffer_residence` mengukur selisih antara saat frame diterima dan saat dipilih oleh pembaca. CSV mencatat `age_basis`, `max_frame_age_ms`, serta `frame_age_ms` hasil pengukuran. Nilai **1.000 ms** pada profil uji menunjukkan ambang yang dipakai pada pemeriksaan laptop. `max_frame_age_ms` pada konfigurasi contoh berisi `null` sampai batas operasional ditetapkan.

## Menjalankan pemrosesan snapshot

Jalankan dari root repositori dengan lingkungan Python yang memiliki OpenCV, NumPy, PyTorch, dan Ultralytics.

```bash
python -m ai.hitung_snapshot --check-config
python -m ai.hitung_snapshot --weights models/yolo11s.pt \
  --weights-sha256 85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5 \
  --image A=evidence/S04/snapshot-pengembangan/A.png \
  --image B=evidence/S04/snapshot-pengembangan/B.png \
  --image C=evidence/S04/snapshot-pengembangan/C.png \
  --repeat 4 --output data/outputs/snapshot-s04
```

Untuk menjalankan inferensi pada sumber aktif melalui CLI snapshot, tetapkan ketiga variabel sumber dan sediakan konfigurasi lokal dengan dasar umur `server_buffer_residence` serta batas umur positif yang sudah ditetapkan per sumber. Panggil CLI tanpa `--image`.

Keluaran snapshot mencakup ID kamera, ID frame, ID pengukuran, SHA-256, ROI, waktu, hasil, dan gambar deteksi. Kolom `density` menyatakan kepadatan dalam kendaraan/km/lajur. Frame valid dengan ROI kosong menghasilkan `total` dan `density` bernilai nol. Pengukuran gagal menghasilkan `valid: false`, `total` dan `density` bernilai `null`, serta alasan pada `reason`. Identitas pengukuran mendukung pencocokan panel resmi pada tahap integrasi dashboard.
