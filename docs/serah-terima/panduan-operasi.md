# Panduan operasi SmartTraffic

## AI — sumber CCTV, ROI, dan pengukuran

**PIC W16-T01** Rizky Bintang Fadillah. Jalur demo yang memiliki bukti uji fisik W15 adalah replay tiga MP4 lokal dari laptop Windows.

| Fase | Kamera | Dimensi untuk profil ROI | Panjang | Lajur | Variabel sumber |
| --- | --- | ---: | ---: | ---: | --- |
| A | APPI 2 | 1280 × 720 | 18 m | 1 | `CCTV_A_SOURCE` |
| B | Pingit | 1280 × 720 | 36 m | 2 | `CCTV_B_SOURCE` |
| C | Sugeng Jeroni | 1920 × 1080 | 30 m | 2 | `CCTV_C_SOURCE` |

Profil teruji ada di `configs/cameras.s05-integrasi.json`. Umur frame diukur sejak diterima buffer lokal dengan batas 1.000 ms. Target respons trigger sampai ACK adalah 3.000 ms.

### 1. Periksa profil dan mode sumber

```powershell
$py = ".\.venv\Scripts\python.exe"
$kamera = ".\configs\cameras.s05-integrasi.json"
& $py -B -m ai.hitung_snapshot --config $kamera --check-config
```

Untuk demo replay, siapkan `cctv-A.mp4`, `cctv-B.mp4`, dan `cctv-C.mp4` di `data/videos/input/`. Pastikan arah pandang dan antrean sesuai ROI fase masing-masing. Replay backend menyesuaikan ukuran frame ke ukuran ROI. Gambar yang diberikan dengan `--image` perlu sudah sesuai dimensi profil. [Detail profil kamera dan perubahan ROI](../operasional/konfigurasi-kamera.md)

Untuk sumber live, gunakan sumber HLS yang diizinkan dan cocokkan dimensi gambar dengan ROI. Setelah variabel sumber disiapkan dan relay yang dipakai aktif, jalankan pemeriksaan berikut untuk membaca satu frame dari setiap sumber.

```powershell
$cekLive = ".\data\outputs\cek-live-w16-$(Get-Date -Format yyyyMMdd-HHmmss).csv"
& $py -B -m ai.hitung_snapshot --config $kamera --check-sources --output $cekLive
```

Jika sumber live terganggu, pilih mode MP4 yang telah diuji ketika menjalankan demo. Catat sumber yang benar-benar dipakai.

### 2. Jalankan uji snapshot sebelum demo

Isi variabel `$frameA` dari file gambar APPI 2 berukuran 1280 × 720. Pastikan bobot YOLO11s sudah disiapkan pada lokasi ini. Gunakan direktori output baru untuk tiap pengujian.

```powershell
$frameA = Read-Host 'Path gambar APPI 2 ukuran 1280x720'
$sha = "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"
$out = ".\data\outputs\snapshot-w16-$(Get-Date -Format yyyyMMdd-HHmmss)"
& $py -B -m ai.hitung_snapshot --config $kamera --weights .\models\yolo11s.pt --weights-sha256 $sha --device cpu --conf 0.25 --image "A=$frameA" --output $out
```

Periksa `ringkasan.json`, `A/hasil.json`, dan `A/deteksi.jpg`. Untuk mereproduksi kandidat, ulangi dengan folder output baru dan `--conf 0.15`. Gunakan `--device 0` pada GPU CUDA yang sudah diperiksa. Kedua profil memakai `imgsz=1280`, IoU 0,50, NMS lintas kelas, dan maksimal 300 deteksi.

### 3. Jalankan AI bersama backend dan perangkat

Setelah Putu menyiapkan layanan dan Dhani menyiapkan ESP32, buka launcher dari root repo.

```powershell
& $py .\smarttraffic_start.py
```

Pilih mode MP4 untuk reproduksi demo W15. Launcher memakai `data/outputs/lokal/backend-relay-rtx2050.json` untuk setelan backend lokal. Cocokkan konfigurasi yang dilaporkan oleh `ai.catat_lingkungan` dengan profil yang disepakati bersama Putu dan Nicy. Konfigurasi utama di repo memakai confidence 0,25. Profil 0,15 memiliki bukti uji fisik W15 dan berstatus kandidat pada repo. Catat profil yang benar-benar dijalankan saat demo W16.

Cocokkan fase, `measurement_id`, dan `frame_id` dari keluaran AI dengan data kendali. Pemeriksaan akhir berjalan dari trigger hingga plan, ACK, status hijau, dan pembaruan kartu. Hentikan launcher dengan Ctrl+C dan tutup tunnel dari sesi tersebut setelah demo. [Operasi replay lokal](../operasional/video-replay-lokal.md) · [Bukti fisik W15](../../evidence/S07/w15-dhani-20261223/penutupan/README.md)
