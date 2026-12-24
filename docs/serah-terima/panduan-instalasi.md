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

## Server — VPS Ubuntu

**PIC W16-T02** Putu Radit Ardika. VPS menjalankan Mosquitto, Node-RED, InfluxDB, Django/Gunicorn, dan Nginx. Backend kendali dan inferensi YOLO berjalan di Windows. Untuk replay, MP4 sumber inferensi disimpan di laptop Dhani. Jalur unggah gambar memakai SSH forward lokal ke Django.

1. Siapkan Ubuntu, Docker Engine dengan Compose v2, dan akses SSH akun operator. Pada instalasi baru, ikuti [lingkungan server](../../infra/lingkungan-server.md) untuk direktori, `.env`, akun MQTT per layanan, CA, dan volume persisten. Pakai `.env.example` sebagai daftar variabel dan simpan nilai aktual di host.
2. Di VPS proyek, gunakan root `~/KELOMPOK-10-vps` dan override Compose aktif. Simpan salinan konfigurasi, flow dan volume sesuai [panduan maintenance](panduan-maintenance.md). Cocokkan commit, direktori kerja unit systemd, dan bind mount dengan instalasi aktif sebelum menerapkan perubahan. Periksa konfigurasi memakai `docker compose ... config --quiet`.
3. Pada instance Node-RED baru, instal modul InfluxDB dan jalankan `python3 infra/deploy-nodered.py` sesuai panduan server. Pada instance berjalan, ekspor flow aktif dan bandingkan dahulu. Skrip tersebut mengganti seluruh flow, sehingga impor untuk instance berjalan perlu memakai flow hasil penggabungan yang sudah diperiksa.
4. Pasang Django/Gunicorn sesuai [panduan dashboard](../operasional/dashboard-lokal.md) dan jalankan melalui unit `smarttraffic-dashboard` pada loopback. Gunakan Nginx untuk HTTPS. Cocokkan path media yang digunakan Gunicorn dengan pengaturan upload, lalu periksa `sudo nginx -t`. Catat commit frontend yang dibangun, sumber konfigurasi unit, dan proxy yang diuji.
5. Di Cloudflare, cocokkan DNS `smarttrafficiot.my.id` dan `mqtt.smarttrafficiot.my.id` dengan VPS. Untuk TLS MQTT langsung, gunakan record MQTT DNS-only dan pastikan 8883 diteruskan oleh panel VPS. Catat status proxy web yang benar-benar dipakai. Cek dari laptop operasi dengan `Test-NetConnection mqtt.smarttrafficiot.my.id -Port 8883`. Admin Node-RED dan InfluxDB menggunakan SSH forward ke loopback.

Akun backend menerbitkan measurement dan plan serta membaca trigger, ACK dan status. Akun ESP32 menerbitkan trigger, ACK dan status serta membaca plan. Pencatatan berlangganan `traffic/+/+`. Gunakan akun terpisah sesuai ACL, verifikasi hostname TLS, dan sertakan hanya status konfigurasinya pada bukti. [Kontrak MQTT](../operasional/konfigurasi-backend-dan-mqtt.md)

## Perangkat — ESP32 dan OLED

**PIC W16-T03** Ahmad Ramdhani. Rakit prototipe saat tanpa daya mengikuti [skema dan tabel pin](../perangkat/perakitan.md). Firmware ada di `firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino`. Gunakan versi board Arduino-ESP32 dari lingkungan Dhani yang sudah berjalan, dengan Adafruit GFX dan Adafruit SSD1306. Catat versi board, library, dan commit atau hash sketch saat flash.

Lengkapi `rahasia.h` yang disediakan operator pada folder sketch, memakai akun ESP32, Wi-Fi, CA, dan broker TLS demo. Periksa sertifikat dan penyelarasan waktu perangkat. Firmware menyediakan mode statis lokal jika `rahasia.h` tidak ada. Gunakan sumber USB tunggal. Pilih port ESP32 dan periksa Serial Monitor 115200 setelah upload. Catat boot ID sebelum menguji dengan backend.
