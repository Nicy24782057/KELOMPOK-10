# Penutupan teknis W15

Sesi ESP32 fisik `boot-3f6e39076a77` tanggal 23 Desember 2026. Bukti utama dan rekaman Dhani berada pada [laporan uji fisik](../README.md).

## Temuan dan perubahan

| Bukti baru | Hasil verifikasi | Perubahan |
| --- | --- | --- |
| Field mentah fase A | Pada enam status giliran 661, 664, 667, dan 670, 12 nilai ID berbeda setelah pivot. Status statis 667 memiliki ID rencana dan pengukuran kosong. Status adaptif 670 memiliki ID rencana dan pengukuran miliknya. | Ekspor W15 dan pembacaan dashboard menggabungkan field mentah dengan timestamp dan tag point yang sama. |
| Kamera C | Indeks historis dengan dan tanpa urutan eksplisit sama-sama memilih pengukuran 672. Node-RED untuk 672 menjawab HTTP 200 dengan 17 kendaraan dan rencana 16 detik. Frame 672 tersedia di laptop. | Indeks dashboard mengurutkan timestamp setelah pengelompokan agar pemilihan terbaru deterministik. Cadangan API merakit detail dari point mentah sesuai ID. Akar keterlambatan tampilan saat rekaman belum dapat dipastikan. |
| Kode yang dipakai Dhani | Hash file sumber di bukti baru sama dengan hash saat sesi W15. AST Python sama dengan versi GitHub `9c34fb7` sesudah mengabaikan format. | Sumber yang persis diuji disimpan dalam ZIP asli di folder ini. |

## Hasil akhir bukti

- **6/6 rantai adaptif utama terverifikasi.** Korelasi ulang memakai field mentah A untuk kejadian yang tersedia dan ekspor W15 asli untuk kejadian lain. Untuk kamera lain yang sudah cocok, jejak B dan C tetap diperiksa terhadap log backend. Hasil per giliran tersedia di `korelasi-influx-w15-terkoreksi.csv`. Ekspor awal yang menghitung 5/6 tetap tersedia pada folder `../asli`.
- Uji fisik membuktikan cadangan 30,001 detik dan pemulihan adaptif pada boot yang sama. Keempat ACK kandidat masuk dalam 594–1.267 ms, di bawah target 3.000 ms.
- **45 tes Django lulus.** Uji pada InfluxDB lokal 2.7.12 dengan field W15 memverifikasi pembacaan status A 667/670, indeks dan rencana C 672, serta ekspor korelasi tanpa pivot. Lihat `tes-dashboard.txt` dan `tes-influx.txt`.
- Kueri indeks historis dan respons Node-RED membuktikan rencana C 672 tersedia. Pada rekaman sesi, kartu C sempat menampilkan 15 detik. Setelah dashboard diperbarui di VPS, periksa satu kali apakah kartu C mengikuti pengukuran terbaru dan menampilkan durasi sesuai API. Bukti pengujian di paket ini berasal dari sesi fisik lama dan pengujian regresi lokal.

Bukti tambahan mentah tersimpan dalam `bukti-penutupan-w15-20261223-225019-819451.zip`. Ringkasan kolektor awal memiliki `indeks_C` kosong karena nilai nama hasil Flux berada pada anotasi `#default`. CSV indeks memuat hasil kedua kueri. Parser yang diperbaiki membaca anotasi tersebut.
