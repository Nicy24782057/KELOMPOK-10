# Sprint 6 · W14 — Pemeriksaan UJI-22 dan UJI-23

Run `20261223T105109Z` pada 23 Desember 2026. Controller `esp32-01`. Sumbernya adalah log VPS yang dikirim Ikrom. Waktu di tabel menggunakan WIB.

## UJI-22 — Lulus

Skrip merestart container InfluxDB sekitar 17:51 WIB. Waktu `StartedAt` berubah dan layanan kembali berjalan. Semua 50 record unik ditemukan sebelum dan setelah restart dengan identitas, waktu, jenis, fase, dan sesi yang sama. Sampel terdiri dari 10 record per jenis `trigger`, `measurement`, `plan`, `ack`, dan `status`. Identitas bucket `traffic`, retensi, dan dua volume persisten tetap sama. Hasil berlaku untuk sampel yang telah disimpan. Query, ekspor record, dan metadata berada di `uji22/`.

## UJI-23 — Lulus untuk kelangsungan kendali

Ketiga gangguan berlangsung sekitar 150 detik. Broker MQTT aktif pada titik pemeriksaan setiap percobaan. Waktu pada kolom video adalah posisi pemutaran. Waktu pada kolom gangguan merujuk log VPS. Nama layanan dan penanda `layanan_berhenti` pada terminal yang ikut terekam dipakai untuk mencocokkan ketiga video dengan run.

| Gangguan | Jendela gangguan WIB | Bukti pada rekaman |
| --- | --- | --- |
| Node-RED | 17:52:31–17:55:01 | [UJI 23 3](https://drive.google.com/file/d/1c01mBTdKhwZ9ziOlmxKAvDhco3eL-dNQ/view) memperlihatkan hijau fisik A pada 00:19, B pada 00:44 dan 00:55, C pada 01:19, lalu A pada 01:56. Terminal masih menunjukkan Node-RED berhenti pada sampel tersebut. Timer OLED berkurang pada dua sampel fase B. Sekitar 03:03, dashboard kembali menampilkan C aktif dengan keterangan statis cadangan. |
| InfluxDB | 17:55:52–17:58:22 | [UJI 23 1](https://drive.google.com/file/d/18lL-4EN1z30928XkLoFa1rkdppiQXDHY/view) memperlihatkan C hijau sekitar 00:05 dan A hijau sekitar 00:39 saat terminal masih menunjukkan InfluxDB berhenti. Sekitar 01:12, setelah log layanan siap, B hijau. Ekspor InfluxDB mencatat A–B–C–A dalam seluruh jendela gangguan. |
| Dashboard | 17:59:48–18:02:18 | [UJI 23 2](https://drive.google.com/file/d/1g-0RviEwAWIFnFec9gp1UUJvYf3cNK3h/view) memperlihatkan hijau fisik A pada 00:28, B pada 01:13, C pada 01:44, lalu A pada 02:17. Browser menampilkan “Terjadi kendala saat memuat data” dan terminal mencatat HTTP 502. Ekspor InfluxDB juga mencatat A–B–C–A dalam jendela tersebut. |

Selama Node-RED berhenti, ekspor InfluxDB berisi nol `green_started` untuk jendela itu. Video fisik menunjukkan pergantian fase selama jeda pencatatan. Cuplikan query Node-RED berakhir tanpa `green_started` pascapemulihan. Ekspor percobaan InfluxDB berikutnya mencatat fase C pada 17:55:41 WIB, sesudah Node-RED kembali siap pukul 17:55:35 WIB. Fase C dan waktunya juga terlihat pada dashboard dalam video UJI 23 3.

Ekspor pascapemulihan InfluxDB menyertakan empat `green_started` bertimestamp di dalam jendela gangguan. Timestamp tersebut menunjukkan waktu peristiwa. Waktu penulisan record ke InfluxDB tidak diukur.

Log dashboard menandai layanan siap sekitar 18:02:22 WIB. Cek HTTP terakhir dalam run tidak mendapat balasan dan banner kendala masih terlihat di akhir video. Pemeriksaan ulang API publik pukul 18:24:15 WIB mengembalikan HTTP 200 dengan tiga kamera. Kelangsungan kendali perangkat terverifikasi selama gangguan. Pemulihan tampilan browser pada akhir klip masih tercatat sebagai catatan pengamatan.

## Lokasi berkas

ZIP ini memuat bukti di `evidence/S06/ikrom-uji22-23-20261223T105109Z/` dan dua pembaruan pada `evidence/S06/kasus-pencatatan-oled.csv`. Dasar CSV adalah commit `39ec69e1aab38fc5fbb7698dfe4f198fdbe4c501`.

Rujukan kriteria pada [rencana uji proyek](https://github.com/Nicy24782057/KELOMPOK-10/blob/39ec69e1aab38fc5fbb7698dfe4f198fdbe4c501/docs/pengujian/rencana-uji.md).
