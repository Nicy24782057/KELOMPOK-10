# Panduan instalasi SmartTraffic

## AI — laptop Windows

**PIC W16-T01** Rizky Bintang Fadillah. Komputer AI membaca CCTV atau file MP4, menjalankan YOLO, dan menyerahkan hasil pengukuran ke backend kendali. Bukti fisik W15 memakai tiga MP4 lokal.

### Siapkan lingkungan

Gunakan root repo dan PowerShell. Pada laptop yang sudah dipakai untuk demo, simpan catatan lingkungan yang berjalan sebelum mengubah paket atau driver. Gunakan interpreter di dalam `.venv`.

Untuk instalasi terpisah gunakan Python 3.12 dan lingkungan baru. Contoh berikut menyiapkan jalur CPU untuk reproduksi uji snapshot.

```powershell
py -3.12 -m venv .venv-ai-w16
$py = ".\.venv-ai-w16\Scripts\python.exe"
& $py -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install -r .\ai\requirements-w16.txt
& $py -m pip check
```

Untuk GPU NVIDIA, pasang pasangan Torch dan Torchvision dari indeks CUDA resmi yang sesuai dengan driver laptop. Jalankan `torch.cuda.is_available()` melalui interpreter yang akan dipakai saat demo, lalu cocokkan pilihan `ai.device` di konfigurasi lokal. Launcher Windows memakai `.venv\Scripts\python.exe`. Nama `.venv-ai-w16` pada contoh dikhususkan untuk uji terpisah. [Pasangan paket CPU dan CUDA resmi](https://pytorch.org/get-started/previous-versions/#v271)

`ai/requirements.txt` menyimpan riwayat lingkungan CPU S02. Daftar dependensi inti W16 ada di `ai/requirements-w16.txt`. Nomor versi Python, Torch, CUDA, dan GPU yang persis pada laptop Dhani perlu diambil dari interpreter terpasang untuk dicatat pada serah terima W16.

### Siapkan dan periksa bobot

Unduh bobot resmi `yolo11s.pt` dari rilis aset Ultralytics v8.4.0. Simpan sebagai `models/yolo11s.pt` untuk pemeriksaan snapshot. Jika memakai launcher Windows, gunakan lokasi bobot bawaan launcher yang tercatat pada `smarttraffic_start.py`. Keduanya memakai isi bobot dengan SHA-256 berikut. [Bobot resmi YOLO11s](https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo11s.pt)

```powershell
$sha = "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"
Get-FileHash .\models\yolo11s.pt -Algorithm SHA256
```

Cocokkan dengan `models/manifest.csv`. Catat lingkungan, GPU, versi profil aktual, dan hash konfigurasi yang dipakai dengan perintah berikut.

```powershell
$py = ".\.venv\Scripts\python.exe"
$cfg = ".\data\outputs\lokal\backend-relay-rtx2050.json"
$model = ".\data\outputs\lokal\models\yolo11s-85a76fe86dd8.pt"
$hasil = ".\data\outputs\lingkungan-ai-w16-$(Get-Date -Format yyyyMMdd-HHmmss).json"
& $py -B -m ai.catat_lingkungan --config $cfg --weights $model --weights-sha256 $sha --output $hasil
```

Sesuaikan kedua path dengan konfigurasi dan bobot yang digunakan. Untuk uji CPU terpisah, gunakan `configs/mqtt/backend.json` dan `models/yolo11s.pt`. Simpan laporan ini bersama bukti demo. [Panduan operasi](panduan-operasi.md)
