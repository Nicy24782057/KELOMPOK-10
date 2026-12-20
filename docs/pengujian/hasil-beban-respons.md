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

## Acuan lokal sebelum sesi gabungan

[Pengukuran lokal Rizky](../../evidence/S06/waktu-ai-lokal.csv) mencakup lima percobaan per kamera. Median waktu AI sekitar 185 ms untuk A, 180 ms untuk B dan 197 ms untuk C. Sesi ini terpisah dari pengukuran Windows dan ESP32.

## Hasil gabungan awal pada 20 Desember 2026

[Kondisi dan versi](../../evidence/S06/kondisi-pengujian.md) · [Rekap 12 giliran](../../evidence/S06/w12-awal-20261220T141530Z/rekap-w12.csv)

| Ukuran | Jumlah terukur | Hasil |
| --- | ---: | --- |
| [Waktu AI](../../evidence/S06/waktu-ai.csv) | 7 giliran cocok | Median APPI 152,457 ms (n=1), Pingit 200,597 ms (n=3), Bugisan 145,996 ms (n=3). Ada 1 keluaran AI lain yang belum terpasang ke giliran. |
| [Waktu backend](../../evidence/S06/waktu-backend.csv) | 7 publish | 108–382 ms, median 190 ms. |
| [Respons ESP32](../../evidence/S06/respons-esp32.csv) | 6 respons valid | 772–2.368 ms, median 1.835 ms. Seluruh 6 memenuhi batas 3.000 ms. Enam giliran lainnya terdiri dari 2 tanpa plan, 1 tanpa ACK yang cocok dan 3 tanpa jejak giliran. |
| [Laptop Windows](../../evidence/S06/sumber-daya.csv) | 129 sampel run gabungan | CPU 21–82% dengan median 45%. RAM puncak 13,89 GiB dari 15,82 GiB. Penghitung mesin GPU tersibuk mencapai 60%. |
| [VPS Ubuntu](../../evidence/S06/sumber-daya-vps.csv) | 217 sampel | CPU median 4,95%, puncak 96,52% pada satu sampel. RAM terpakai puncak sekitar 0,60 GiB dari 1,92 GiB. |

Waktu backend tidak mencakup seluruh jalur ESP32. Nilai sumber daya mencakup proses lain yang aktif pada tiap host. Enam respons yang dapat dinilai hanya mewakili 6 dari 12 giliran target. Catatan `mp4_petugas=tidak_diketahui` juga membuat bagian pemutaran dashboard pada UJI-24 masih perlu dibuktikan.

## Hasil pelengkap UJI-24 pada 20 Desember 2026

[Bukti dan rekap pelengkap](../../evidence/S06/w12-pelengkap-20261220T161734Z/README.md) mencatat **12 giliran, 11 adaptif dan 1 statis** pada 23:18:15,657–23:22:24,424 WIB. Sebelas rencana valid diterima dalam **301–2.078 ms** dengan rata-rata **914,455 ms**. Pada giliran 5, ESP32 memakai cadangan statis 30,001 detik. Ada 72 sampel Windows dan 124 sampel VPS pada jendela yang sama. Waktu backend, AI, dan respons ESP32 dapat diperiksa per giliran pada folder bukti tersebut.

Isian operator mencatat MP4 dashboard aktif. Video menunjukkan pemutaran dashboard pada boot yang sama, setelah giliran yang diukur. Konfirmasi fase yang tampil sesuai alat dan jeda tampilan yang kecil berasal dari operator. Rekaman visual dengan nomor giliran dan jam yang tumpang tindih dengan jendela beban masih dibutuhkan untuk memverifikasi kedua hasil bersamaan.

## Prosedur bila diperlukan pengambilan tambahan

1. Catat tautan keputusan kesiapan Nicy di evidence/S05/README.md setelah tersedia. Sepakati run_id, versi konfigurasi, durasi dan jumlah giliran bersama Putu, Rizky dan Dhani.
2. Jalankan ketiga pembaca, YOLO, backend, MQTT, Node-RED, InfluxDB, ESP32 dan dashboard. Catat waktu pemutaran MP4 serta buktinya. Gunakan [pencatat Windows](../../tests/performance/catat-sumber-daya.ps1) dari root proyek, mengganti ID dan versi sesuai sesi. Nilai Mp4 diisi berdasarkan pengamatan operator.

   `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File tests/performance/catat-sumber-daya.ps1 -RunId ID_SESI -ConfigVersion VERSI -Mode gabungan -Mp4 ya -Jumlah 60 -Interval 2`

3. Cocokkan waktu AI dan backend lewat measurement_id, lalu plan_id dengan session_id dan turn_id ESP32. Rekap waktu dari pemicu sampai penerimaan rencana valid menurut jam ESP32. Pisahkan respons ≤3.000 ms, terlambat, gagal dan tanpa bukti. Lampirkan kegagalan meskipun tidak ada measurement_id.
