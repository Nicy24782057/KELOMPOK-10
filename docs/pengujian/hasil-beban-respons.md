# W12-T04 — Beban dan respons
Ikrom Safei • 15 Desember 2026 • Pengukuran awal

## Pengukuran lokal

[Lima sampel Windows](../../evidence/S06/sumber-daya.csv) pada sesi `ikrom-lokal-20261215-01` menggunakan basis kode 5f9174b. Pengambilan berlangsung pukul 10.05.55–10.06.29 WIB. Komputer menjalankan Windows 11 Pro, Intel Core i5-10210U, Intel UHD Graphics dan RAM terbaca 7,77 GiB.

| Ukuran | Hasil |
|---|---|
| CPU seluruh komputer | 30–41%, rata-rata 35,2% |
| RAM terpakai | 6,72–6,75 GiB |
| GPU, mesin tersibuk | 0–2%. Penghitung memori khusus membaca 0 pada sampel awal. Memori bersama tidak diukur. |
| Ruang kosong D pada awal sesi | 49,13 GiB |
| Jaringan seluruh antarmuka | Terima 0–2.662 B/s, kirim 0–619 B/s. Latensi jaringan belum diukur. |

Sampel pertama memerlukan sekitar 18 detik untuk membaca penghitung. Jeda dua detik dimulai setelah setiap pembacaan selesai. Gunakan waktu awal dan akhir setiap baris untuk menyelaraskan data. Angka mencakup proses lain pada komputer dan tidak mengukur beban aplikasi secara terpisah.

## UJI-24 masih menunggu sesi gabungan

[Pengukuran lokal Rizky](../../evidence/S06/waktu-ai-lokal.csv) mencakup lima percobaan per kamera. Median waktu AI sekitar 185 ms untuk A, 180 ms untuk B dan 197 ms untuk C. Sesi ini terpisah dari pengukuran Windows dan ESP32. Jumlah respons gabungan terukur masih nol. Target 3.000 ms belum dapat dinilai.

1. Catat tautan keputusan kesiapan Nicy di evidence/S05/README.md setelah tersedia. Sepakati run_id, versi konfigurasi, durasi dan jumlah giliran bersama Putu, Rizky dan Dhani.
2. Jalankan ketiga pembaca, YOLO, backend, MQTT, Node-RED, InfluxDB, ESP32 dan dashboard. Catat waktu pemutaran MP4 serta buktinya. Gunakan [pencatat Windows](../../tests/performance/catat-sumber-daya.ps1) dari root proyek, mengganti ID dan versi sesuai sesi. Nilai Mp4 diisi berdasarkan pengamatan operator.

   `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File tests/performance/catat-sumber-daya.ps1 -RunId ID_SESI -ConfigVersion VERSI -Mode gabungan -Mp4 ya -Jumlah 60 -Interval 2`

3. Cocokkan waktu AI dan backend lewat measurement_id, lalu plan_id dengan session_id dan turn_id ESP32. Rekap waktu dari pemicu sampai penerimaan rencana valid menurut jam ESP32. Pisahkan respons ≤3.000 ms, terlambat, gagal dan tanpa bukti. Lampirkan kegagalan meskipun tidak ada measurement_id.
