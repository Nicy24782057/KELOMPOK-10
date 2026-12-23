# W15-T02 — Regresi YOLO, backend, dan MQTT

PIC Rizky Bintang Fadilah. Bukti pengujian lokal untuk kartu W15-T02. Dasar kode `aa769650ab88524cc1617996a166d500a8f3e380`.

## Alur uji

1. Muat PNG snapshot dan poligon ROI W13. Verifikasi SHA-256 input dan bobot YOLO11s.
2. Jalankan pabrik penyedia AI repo dengan konfigurasi acuan 0,25 dan kandidat 0,15. Gunakan pembaca buffer repo dengan sumber citra uji di memori.
3. Jalankan trigger melalui broker MQTT loopback. Periksa `measurement`, `plan`, `ack` dan `green_started` melalui pasangan sesi dan giliran.
4. Cocokkan JPEG anotasi yang dibuat pengukuran valid dengan `frame_id`. Verifikasi nilai kosong untuk pengukuran invalid dan durasi statis simulator.

Broker AMQTT berjalan di `127.0.0.1` pada port sementara. Adaptor MQTT proyek dan simulator ESP32 proyek terhubung via TCP. CPU menjalankan inferensi YOLO dan backend sungguhan. Simulator memakai batas tunggu 8 detik dari konfigurasi kendali. Script simulator bawaan mengisi `remaining_s=1` pada trigger, sehingga uji ini memeriksa respons MQTT dan keputusan plan dalam batas tunggu simulasi. Waktu lampu, TLS VPS, upload JPEG, sinkronisasi dashboard, dan beban gabungan laptop Dhani memerlukan pengukuran perangkat. Kegagalan dekode disimulasikan melalui pengembalian frame gagal dari sumber uji. Kedaluwarsa diukur oleh buffer repo sesudah jeda 1,1 detik dengan ambang 1.000 ms.

## Data uji

| Kasus | Input | Acuan |
| --- | --- | --- |
| APPI A | `W13-A-SIANG-05.png` | PNG asli dari ZIP hasil run W13 dan poligon pada `fixture.json`. |
| Pingit B | `W13-B-PAGI-04.png` | PNG asli dari ZIP hasil run W13 dan poligon pada `fixture.json`. |
| Jeroni C | `fixtures/jeroni-roi-kosong.png` | Rekaman `PAGI JERONI.mkv` tanggal 22 Desember 2026. Jam pada gambar CCTV 08.29.13 WIB, sekitar menit 03.22–03.23 rekaman. Pemeriksaan visual menunjukkan nol kendaraan di dalam poligon ROI pagi W13. Lihat `jeroni-roi-overlay.jpg`. |

Input Jeroni ini merupakan kasus regresi ROI kosong dari sumber W13. Data evaluasi independen untuk mengesahkan model baru perlu diambil pada rekaman terpisah, khususnya Pingit yang hanya memiliki satu pasangan dalam subset pemeriksaan kandidat.

[Sumber rekaman W13](https://drive.google.com/drive/folders/14ue-Wak3NJ9Ve-JvBsAu3ePffq3nABaY) · [Bukti W13 di repo](https://github.com/Nicy24782057/KELOMPOK-10/tree/aa769650ab88524cc1617996a166d500a8f3e380/evidence/S06/W13)

## Berkas

- [Hasil per giliran](hasil-mqtt.csv) memuat jumlah kendaraan, kepadatan, mode, detik plan dan `green_started`, respons MQTT, serta hash JPEG.
- [Ringkasan hasil run](ringkasan-hasil.md) merangkum pengukuran yang dicatat.
- `run.json` memuat sesi, konfigurasi, versi dependensi, konfigurasi aktual detektor, dan hash bobot.
- `peristiwa-baseline.jsonl` dan `peristiwa-kandidat.jsonl` memuat keluaran backend termasuk rencana, ACK, serta status simulator.
- `simulator-baseline.json` dan `simulator-kandidat.json` memuat hasil klien simulator. Kode keluar 1 dari masing-masing simulator diharapkan karena empat giliran sengaja tanpa plan. Harness menilai setiap hasil secara terpisah dan selesai dengan kode 0.
- `jeroni-yolo-kandidat.jpg` merupakan JPEG hasil pengukuran kandidat untuk kasus ROI kosong. ID serta SHA-256 dapat diperiksa pada baris C giliran 4 dan `peristiwa-kandidat.jsonl`.
- `tes-unit-ai.log` dan `tes-unit-kendali.log` berisi hasil tes bawaan repo.

## Jalankan ulang

Ekstrak dari root repo. Gunakan lingkungan Python AI dengan Ultralytics, PyTorch, dan OpenCV. Pasang `amqtt==0.11.3` serta `paho-mqtt==2.2.0` bila belum tersedia. Gunakan ZIP hasil run W13 dan bobot resmi YOLO11s yang hash-nya tercatat pada manifest. Skrip membuat koneksi hanya ke broker sementara pada loopback.

```powershell
$w13 = Read-Host 'Path ZIP hasil run W13 yang berisi PNG asli'
$weights = Read-Host 'Path bobot yolo11s.pt'
$hasil = ".\data\outputs\w15-mqtt-$(Get-Date -Format yyyyMMdd-HHmmss)"
& .\.venv\Scripts\python.exe -B .\tests\evaluation\uji_mqtt_yolo_w15.py --w13-zip $w13 --weights $weights --output $hasil
```

[Riwayat perubahan](RIWAYAT-PERUBAHAN.md) · [W15-T02](https://github.com/Nicy24782057/KELOMPOK-10/issues/43)
