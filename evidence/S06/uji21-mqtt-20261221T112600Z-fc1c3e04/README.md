# W14 — UJI-21 pencatatan measurement lewat MQTT

Pada 21 Desember 2026 pukul 18.26 WIB, jalur MQTT → Node-RED → InfluxDB diuji dengan dua pesan measurement sintetis dari kamera uji `cctv-uji21`. Keduanya dikirim melalui topik `traffic/esp32-01/measurement` dan tersimpan dalam bucket `traffic`.

Node `fn_format_influxdb` sudah memuat perbaikan ketika skrip memeriksa flow aktif. Revisi flow `77edc1edae46b64178f2228e7a8ebb08c3e3299d7abd756219be5d81f61bc3a5` sama pada awal dan akhir sesi.

| Kasus | ID pengukuran | Waktu UTC | Valid | Kendaraan | Kepadatan | Umur frame (ms) | Alasan |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| ROI kosong | `uji21-mqtt-20261221T112600Z-fc1c3e04-m1` | 2026-12-21T11:26:24.404Z | 1 | 0 | 0 | 100 | — |
| Frame kedaluwarsa | `uji21-mqtt-20261221T112600Z-fc1c3e04-m2` | 2026-12-21T11:26:24.414Z | 0 | — | — | 1156 | `frame_stale` |

**Hasil formatter lulus 2/2.** Tanda — pada hitungan dan kepadatan berarti field kosong di hasil kueri. Akhir baris berkas bukti disesuaikan ke LF untuk repositori. Broker mengirim `PUBACK: Success` untuk kedua pesan dan ID pengukuran pada rekaman InfluxDB cocok dengan pesan MQTT. [Sumber pesan](pesan-uji.json) · [Ringkasan run](ringkasan-uji21.json) · [Ekspor asli InfluxDB](uji21-influx-asli.csv) · [CSV ringkas](uji21-influx.csv)

Uji ini mencakup pencatatan dua measurement. Rangkaian UJI-21 juga mencakup korelasi trigger, plan, ACK, dan status eksekusi pada prototipe. Bukti fallback yang mengaitkan sebab pengukuran invalid dengan status statis pada giliran yang sama masih dibutuhkan. [Rencana UJI-21](../../../docs/pengujian/rencana-uji.md#uji-21--penelusuran-dari-pemicu-sampai-eksekusi)
