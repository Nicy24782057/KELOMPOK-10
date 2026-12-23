# W15-T02 — Diagnosis kurang hitung dan pembandingan YOLO

**PIC** Rizky Bintang Fadillah. **Status** Bukti diagnosis dan integrasi backend offline tersedia. Kandidat berikutnya dinilai pada data terpisah dan pada perangkat implementasi.

## Berkas

- `../uji-ulang-ai.csv` memuat hasil per frame, jumlah kendaraan, selisih motor, hitungan motor di luar ROI, kepadatan, durasi plan offline, dan waktu AI.
- `rekap-kandidat.csv` memuat E_N, MAE, median dan P95 waktu AI per kamera dan seluruh sampel.
- `versi-pengujian.json` memuat perangkat dan dependensi, sumber serta SHA-256 bobot, serta hash konfigurasi kendali.
- `../../../docs/pengujian/dasar-pemilihan-yolo.md` memuat naskah singkat untuk dosen, hasil, dan pertimbangan pemilihan model. Path dari root repo adalah `docs/pengujian/dasar-pemilihan-yolo.md`.

## Reproduksi

Gunakan repo SmartTraffic yang memuat bukti W13, paket PNG hasil run W13, Python dengan PyTorch, OpenCV dan Ultralytics sesuai `versi-pengujian.json`. Ambil bobot resmi ke folder model sesuai URL dan nama file dalam metadata. Skrip memeriksa SHA-256 setiap bobot dan frame.

Contoh dijalankan pada PowerShell di root repo. Masukkan path ZIP hasil run W13 yang ditampilkan dialog.

```powershell
$w13 = Read-Host 'Path SmartTraffic-HASIL-W13-20261222T202324190329Z.zip'
& .\.venv\Scripts\python.exe .\tests\evaluation\banding_yolo_w15.py --repo . --w13-csv .\evidence\S06\W13\evaluasi-sampel.csv --w13-zip $w13 --weights .\models --output .\data\outputs\uji-ulang-w15-yolo
```

Tes mengalirkan keluaran detektor ke pengukuran AI, hitung ROI, lalu pembentuk plan backend pada memori. Pengukuran memakai PNG di memori dan konfigurasi kendali draf. Waktu pengujian ini mencakup pengukuran AI lokal dan dilaporkan terpisah dari ketepatan terima MQTT, keputusan lock, serta eksekusi lampu pada prototipe.

Bukti W13 yang dipakai berasal dari [commit integrasi ini](https://github.com/Nicy24782057/KELOMPOK-10/tree/aa769650ab88524cc1617996a166d500a8f3e380).
