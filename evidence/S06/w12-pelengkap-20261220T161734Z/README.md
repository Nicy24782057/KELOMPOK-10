# S06 — Bukti pelengkap W12 dan OLED

Pada 20 Desember 2026, run `w12-20261220T161734Z` selesai merekam giliran 5–16 dari ESP32 `esp32-01`, sesi `boot-22b02129cedf`. Jendela pengukuran berlangsung pukul **23:18:15,657–23:22:24,424 WIB**. Sumber AI yang terdeteksi adalah MP4 lokal. Pengukuran mencatat pemanasan GPU serta kesesuaian sidik berkas sebelum dan sesudah sesi.

| Ukuran | Hasil dari jendela pengukuran |
| --- | --- |
| Respons ESP32 | 11 penerimaan rencana valid, 301–2.078 ms, rata-rata 914,455 ms, median 826 ms. Semuanya ≤3.000 ms. |
| Giliran tanpa rencana | Giliran 5 fase B menjalankan statis 30,001 detik. Log mencatat `session_unknown` pada trigger. |
| Durasi hijau aktual | Pada 11 giliran adaptif, ID rencana yang dijalankan cocok. Semua durasi aktual berbeda +0,001 detik dari nilai rencana, menurut stempel waktu perangkat. |
| Backend hingga publish | 11 rencana, 96–427 ms, median 235 ms. |
| Waktu AI | 12 baris valid pada ekspor beku. Sebanyak 11 cocok dengan sasaran giliran. Median total A 170,662 ms (n=4), B 146,483 ms (n=3), C 240,878 ms (n=4). Satu pengukuran B terjadi pada giliran 17 di luar sasaran. |
| Laptop Windows | 72 sampel. CPU 27–77% dengan median 48%. RAM terpakai puncak 14,92 dari 15,82 GiB. Penghitung mesin GPU tersibuk mencapai 67%. |
| VPS Ubuntu | 124 sampel. CPU 2,50–38,19% dengan median 11,505%. RAM terpakai puncak 0,64 dari 1,92 GiB. |

Versi kendali tercatat `s05-replay-draft-v4`. Nilai versi firmware yang diisi operator juga `s05-replay-draft-v4`. Kode lokal yang dilaporkan adalah `308f8bb0b94da7d3feeb6d269d81b04268f91b06`. Catatan `mp4_petugas=ya` berasal dari isian operator. Jumlah sampel sumber daya dihitung berdasarkan irisan dengan jendela giliran 5–16.

## Bukti visual dan serial

| Bukti | Yang teramati |
| --- | --- |
| `UJI-24-Dashboard-MP4.mkv` | Replay A, B, dan C terlihat di halaman petugas. Pada penanda 02:25–02:29, rekaman B bergerak saat dashboard menunjukkan fase B aktif. Pada penanda 03:45 dashboard menampilkan sesi `boot-22b02129cedf`, giliran 42. Beberapa sampel menunjukkan pesan durasi aktual belum dilaporkan. Sekitar 03:52, label berubah menjadi `Rekaman berjalan · Belum sinkron`. |
| `UJI-20-OLED-Lampu-Fisik.mp4` | Panel memperlihatkan pergantian A → B → C → A sekitar 02:05–03:06. Pada 02:33–02:41 tampak B hijau, B kuning, semua merah, C kuning siap, lalu C hijau. Fase dan hitung mundur terlihat di OLED. |
| [Log serial](log-serial-esp32.txt) | Sesi `boot-22b02129cedf`, pukul 23:30:57,513–23:31:22,568 WIB. Fase A pada giliran 43 menjalankan hijau 14,001 detik dari target 14 detik. Rencana giliran 44 diterima dalam 753 ms, lalu fase B mulai dengan target 17 detik. |

Operator mengonfirmasi fase dashboard sesuai dengan alat dan tampilan dashboard muncul sedikit lebih lambat. Tim juga mengonfirmasi bahwa video dashboard direkam setelah video alat. Perbedaan giliran pada kedua video mengikuti urutan perekaman. Besar jeda belum diukur dengan acuan waktu bersama. Video dan serial mendukung pemantauan pada **boot yang sama setelah jendela pengukuran**. Bukti visual dari giliran 5–16 masih belum tersedia untuk UJI-24. Bukti UJI-20 mendukung fase, timer dan transisi yang tampak, sementara kecocokan semua nilai N/kategori serta kondisi statis dan nol valid masih perlu diperiksa. Status penerimaan pada arsip tetap `menunggu_review`.

## Berkas dan sumber

- [Rekap 12 giliran](rekap-w12.csv), [waktu AI](waktu-ai.csv), [waktu backend](waktu-backend.csv), dan [respons ESP32](respons-esp32.csv).
- [Sumber daya Windows](sumber-daya-windows.csv), [sumber daya VPS](sumber-daya-vps.csv), dan [ringkasan ekspor](ringkasan-ekspor.json). Nama host VPS diganti dengan label `vps-ubuntu`.
- Arsip data `w12-20261220T161734Z.zip` memiliki SHA-256 `363df27b7ecf6594edba1a138a68bfdb8ae2d2617b7120b06019cd8ed986b9b7`. `waktu-ai-berjalan.csv` pada arsip terus mencatat setelah run. Metrik jendela giliran memakai ekspor beku `waktu-ai.csv`.
- Kedua video tersedia pada arsip bukti tim `w12-bener.zip` dengan SHA-256 `aae0c57e3a0c093dfc490c81af40a133e03b1438700154a8a4a2d8b704c7d420`.

[Laporan review W12 yang telah dikoreksi](../dhani-w12-w14-20261221/w12/Review-W12-UJI24.md) merangkum pengukuran, pemutaran MP4, dan konfirmasi tim mengenai urutan perekaman. [Cuplikan OBS pada 02:25](../dhani-w12-w14-20261221/w12/obs-02m25s.jpg) dan [02:29](../dhani-w12-w14-20261221/w12/obs-02m29s.jpg) memperlihatkan fase B pada giliran 38.
