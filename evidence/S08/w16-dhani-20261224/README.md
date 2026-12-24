# Demo dan verifikasi W16 · 24 Desember 2026

Putaran pengujian berlangsung pukul 20.58–21.04 WIB pada controller `esp32-01`, sesi `boot-43af8d24fc14`. Gunakan [rekap giliran](rekap-giliran-w16.csv) untuk mencocokkan video dan log.

| Pemeriksaan | Hasil |
| --- | --- |
| Adaptif awal C–A–B | Giliran 105–107. Data status ESP32 mencatat C 15,001 detik, A 14,001 detik, B 17,001 detik. |
| Cadangan A–B–C | Giliran 109–111 pada boot yang sama. Ketiganya 30,001 detik. Akhir hijau C tercatat 21:02:25,499 WIB setelah backend mulai kembali. Selang jeda backend sekitar 105 detik. |
| Adaptif pulih B–C–A | Giliran 113–115. Data status mencatat B 17,001 detik, C 15,001 detik, A 14,001 detik. Profil AI sama dengan tahap awal. |
| Respons backend dan ACK | Delapan respons terukur dan seluruhnya mencapai target 3.000 ms. Rentang 288–1.337 ms. |
| Pencatatan | Enam rantai adaptif utama terverifikasi. Rantai mencakup trigger, measurement, plan, ACK, awal hijau dan awal kuning. |
| Dashboard kamera C | Pada 05:10 di video, kartu C berstatus hijau, LED fisik C hijau, dan ringkasan durasi aktual menunjukkan **15 detik pada 21:03:33 WIB**. Ini cocok dengan giliran **114**, `plan-boot-43af8d24fc14-114`. Data status di log dan InfluxDB berisi `applied_green_s=15`, dengan selang hijau terukur 15,001 detik. |
| Windows dan AI | RTX 2050, CUDA 12.6, Python 3.12.6, YOLO11s, confidence 0,25, ukuran inferensi 1280 dan tiga MP4 lokal. |
| VPS | HEAD `8ced1a1`. Pemeriksaan sebelum dan sesudah uji mencatat Nginx dan Django aktif, Mosquitto, Node-RED serta InfluxDB berjalan, HTTPS 200 dan verifikasi TLS broker berhasil. Salinan kerja melaporkan 41 perubahan terlacak dan ada pesan izin baca untuk dua berkas Mosquitto. |

## Audit ekspor InfluxDB

CSV ekspor sesi awal mengaitkan ID rencana dan pengukuran giliran 115 ke status statis 112 setelah `pivot`. [Kueri field mentah](W16-status-A-112-115.csv) menunjukkan status 112 bertipe `static` dan kedua ID kosong pada 21:02:32,513 WIB. Status 115 bertipe `adaptive` dengan ID yang benar pada 21:03:55,561 WIB. Keduanya cocok dengan log backend. Koreksi dilakukan pada [CSV verifikasi](korelasi-influx-w16-terverifikasi.csv) dengan tetap menyimpan [ZIP log asli](w16-20261224T135750305544Z-bukti.zip). Rekap cadangan juga memakai awal hijau dan awal kuning C 111 dari sesi yang sama, termasuk batas akhir sesudah jeda backend.

## Bukti visual dan versi

- [Rekaman demo versi repositori](../demonstrasi-final.mp4) memuat gambar penuh sesi selama 5 menit 48 detik, dikompresi dengan jalur audio dihapus. Pada sekitar 00:49 terlihat adaptif C, 03:11 terlihat B menyala saat jeda backend dan ringkasan hijau B 30 detik, dan 05:10 merekam pemulihan C. [Video asli di Drive](https://drive.google.com/file/d/1_XoLFyhAFDQxoLsccee3r3Or04AlBjkw/view)
- [Foto prototipe](../prototipe-final.jpg) mendokumentasikan perangkat, OLED dan tiga fase. Foto dipangkas ke area alat dan metadata kamera dilepas. [Foto asli di Drive](https://drive.google.com/file/d/1f26lOZqfsACH-VhmhDDJy9-Qf4eJBbCw/view)
- [Identitas checkout firmware](firmware-checkout.png) mencatat hash sketch yang cocok dengan laporan operator dan log W16. Perbandingan dengan `main` menunjukkan firmware, kendali dan profil ROI sama pada representasi CRLF. Penyedia AI yang dicatat dalam run memiliki hash sama dengan sumber yang disimpan pada W15. Struktur AST penyedia tersebut sama dengan berkas `main` acuan. [Bukti checkout di Drive](https://drive.google.com/file/d/1OjwjaqTbrjUOg7pirbGCGID35a0tm1JM/view)
- [Identitas run](run.json), [lingkungan AI](lingkungan-ai-w16.json), serta pemeriksaan [VPS sebelum](vps-sebelum.txt) dan [sesudah](vps-sesudah.txt) memuat versi efektif. Bobot, ROI dan durasi adalah parameter demo prototipe. Status parameter di repo tetap `draft_unverified`.
