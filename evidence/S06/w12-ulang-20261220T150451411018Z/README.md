# S06 W12 — Uji ulang koneksi ESP32 dan unggahan JPEG

Uji prototipe dengan rekaman MP4 lokal pada 20 Desember 2026 pukul 22:04:51.411–22:11:51.416 WIB. Sesi `w12-ulang-20261220T150451411018Z` membandingkan serial ESP32, log Mosquitto di VPS, respons Django melalui tunnel SSH, serta unggahan JPEG yang dicatat backend. Run pembanding `w12-20261220T141530Z` mencatat 3 unggahan berhasil dan 5 gagal.

## Hasil uji ulang

| Pemeriksaan | Hasil |
| --- | --- |
| MQTT ESP32 | Broker mencatat satu putus dan satu sambung kembali dengan selang 27,431 detik. Serial dan backend sama-sama mencatat `reconnected` pada giliran 240. |
| Cadangan dan pemulihan | Fase C pada giliran 240 menjalankan hijau statis sekitar 30 detik, dihitung dari `lampu_hijau` ke `yellow_started`. Fase A pada giliran 241 kembali adaptif. Backend mencatat ACK `accepted=True` untuk rencana giliran 241. |
| Tunnel SSH ke Django | 171 dari 179 pemeriksaan berhasil. Delapan pemeriksaan HTTP mencapai batas waktu sekitar dua detik. Sepanjang jeda yang tercatat di broker, 12 pemeriksaan menghasilkan HTTP 200. |
| Unggahan JPEG | 19 ID frame mendapat HTTP 200 dan konfirmasi sinkron dari backend. APPI 7, Pingit 7, dan Bugisan 5. Log sesi mencatat 0 kegagalan unggah. |

## Urutan kejadian

| Waktu WIB | Bukti |
| --- | --- |
| 22:10:46.319 | Serial pertama kali mencatat MQTT offline. |
| 22:10:46.544 | Pemeriksaan HTTP terakhir yang timeout dimulai, setelah serial melaporkan MQTT offline. |
| 22:10:49.103 | Mosquitto mencatat koneksi ESP32 ditutup oleh klien. |
| 22:10:58.326 | Fase C menjalankan hijau statis pada giliran 240. |
| 22:11:16.534 | Mosquitto mencatat ESP32 tersambung kembali. |
| 22:11:17.577 / 22:11:17.617 | Serial dan backend mencatat `reconnected` pada giliran 240. |
| 22:11:24.114 | JPEG APPI menerima HTTP 200, 7,580 detik setelah broker mencatat sambung kembali. |
| 22:11:35.343 | Fase A menjalankan hijau adaptif pada giliran 241. |

Waktu broker pada tabel sudah dikoreksi ke jam laptop dengan estimasi selisih 0,651 detik dan ketidakpastian sekitar 0,918 detik. Waktu asli broker tetap ada di CSV. Seluruh pemeriksaan yang timeout dimulai sebelum catatan putus di broker. Pemeriksaan terakhir dimulai saat serial sudah melaporkan MQTT offline. Bukti ini mengonfirmasi fallback dan pemulihan pada prototipe. Penyebab putusnya MQTT dan timeout HTTP belum teridentifikasi.

## Berkas bukti

- [`ringkasan-uji-ulang.json`](ringkasan-uji-ulang.json) berisi status dan jumlah kejadian per sumber.
- [`korelasi.csv`](korelasi.csv) memasangkan peristiwa broker, serial, dan backend.
- [`jejak-peristiwa.csv`](jejak-peristiwa.csv) memuat 402 peristiwa dengan cap waktu UTC. Waktu pada pemeriksaan HTTP menandai awal percobaan.
