# Rekap pengujian untuk serah terima W16

| Lingkup | Bukti | Temuan dan tindak lanjut |
| --- | --- | --- |
| W13 — hasil AI dan kendali | 45 frame diproses ulang, 33 pasangan hitungan dan 34 pasangan kategori. E_N total 41,07%. Kategori cocok 9/34. Hijau AI mencakup 21/34 pasangan waktu layanan. | Target galat hitungan ≤10% per kamera belum tercapai. Cakupan AI 61,76% pada sampel berpasangan. Pertahankan batasan per kamera dan kategori dari [rekap W13](../../evidence/S06/W13/README.md). |
| W14 — UJI-22 | 50 record unik sama sebelum dan sesudah restart InfluxDB. | Lulus untuk persistensi sampel. [Bukti UJI-22](../../evidence/S06/ikrom-uji22-23-20261223T105109Z/README.md) |
| W14 — UJI-23 | Urutan fisik berjalan ketika Node-RED, InfluxDB atau dashboard terganggu. | Lulus untuk kelangsungan kendali. Ada jeda pencatatan saat Node-RED berhenti. Pemulihan tampilan browser pada akhir rekaman terganggu belum terlihat. [Bukti UJI-23](../../evidence/S06/ikrom-uji22-23-20261223T105109Z/README.md) |
| W15 — pilihan konfigurasi AI | Pada 24 snapshot pemeriksaan, E_N 39,24% untuk YOLO11s `conf=0.25` dan 33,18% untuk `0.15`. | Kandidat memberi galat lebih kecil pada sampel tersebut. Keputusan konfigurasi aktif mengikuti versi demo. Cakupan sampel Pingit terbatas. [Evaluasi W15](../../evidence/S07/w15-t02-snapshot/README.md) |
| W15 — ESP32 dan MQTT | Cadangan nominal 30 detik lalu kembali adaptif pada boot yang sama. Empat dari empat ACK kandidat 594–1.267 ms. Setelah audit field mentah, 6/6 rantai adaptif utama dapat ditelusuri. | Pembandingan sesi akhir tercatat di bagian W16. [Hasil uji fisik](../../evidence/S07/w15-dhani-20261223/README.md) · [Penutupan teknis](../../evidence/S07/w15-dhani-20261223/penutupan/README.md) |
| W15 — tampilan kamera C | Rekaman menampilkan rencana lama 15 detik. Plan C giliran 672 berisi 16 detik dan fisik 16,001 detik. Perbaikan indeks dan pembacaan field mentah lolos regresi lokal bersama 45 tes Django. | Periksa tindak lanjut pemutakhiran kartu C pada giliran 114 di W16. [Penutupan W15](../../evidence/S07/w15-dhani-20261223/penutupan/README.md) |
| W16 — modul AI | 13 tes unit lulus di Linux CPU, disertai cek dependensi dan smoke snapshot. | Lingkungan Windows dan profil efektif tercatat pada uji fisik W16. [Bukti W16-T01](../../evidence/S08/w16-t01/README.md) |

## Uji akhir 24 Desember 2026

| Pemeriksaan | Hasil verifikasi |
| --- | --- |
| Adaptif, cadangan, dan kembali adaptif | Enam giliran adaptif utama dan tiga cadangan 30,001 detik pada boot `boot-43af8d24fc14`. Durasi adaptif A/B/C masing-masing 14,001 / 17,001 / 15,001 detik. |
| Target MQTT | 8/8 trigger–ACK memenuhi target 3.000 ms. Rentang 288–1.337 ms. |
| Korelasi InfluxDB | 6/6 rantai adaptif. Pembacaan field mentah memulihkan korelasi yang salah pada ekspor pivot untuk fase A, giliran 112 dan 115. |
| Kamera C | Pada pemulihan giliran 114, dashboard menampilkan hijau aktual 15 detik pukul 21:03:33 WIB, LED C ikut hijau, dan log status InfluxDB menunjukkan `applied_green_s=15`. |
| Versi efektif | Laptop Dhani memakai RTX 2050, CUDA 12.6 dan YOLO11s `conf=0.25`, ukuran inferensi 1280. Log sebelum dan sesudah uji membuktikan layanan VPS berjalan dan TLS broker terverifikasi. |

[Catatan verifikasi dan rekap](../../evidence/S08/w16-dhani-20261224/README.md) · [Foto prototipe](../../evidence/S08/prototipe-final.jpg) · [Demonstrasi akhir](../../evidence/S08/demonstrasi-final.mp4)
