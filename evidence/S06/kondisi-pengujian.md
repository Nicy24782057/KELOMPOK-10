# W12 — Kondisi sesi beban gabungan awal

| Kondisi | Catatan arsip |
| --- | --- |
| Run dan perangkat | `w12-20261220T141530Z`, `esp32-01`, sesi `boot-6f6da862a160` |
| Jendela giliran | 20 Desember 2026, 21:16:05,858–21:23:20,360 WIB. Target giliran 100–111. |
| Kode dan kendali | Commit lokal tercatat `308f8bb0b94da7d3feeb6d269d81b04268f91b06`. Versi kendali `s05-replay-draft-v4`. |
| Profil dan model pada CSV AI | `s04-roi-maps-v2-w06-uji-buffer`, `yolo-sha256-85a76fe86dd8`, inferensi `infer-s05-v1`. |
| Sumber AI dan pemutar dashboard | AI membaca MP4 lokal. Nilai `mp4_petugas` pada arsip adalah `tidak_diketahui`. Pemutaran di dashboard untuk UJI-24 masih perlu bukti. |
| Windows | Windows 11 Home, AMD Ryzen 7 7435HS, NVIDIA RTX 2050. Perangkat AI pada konfigurasi tercatat `0`. Tersedia 129 sampel dalam jendela giliran. |
| VPS | Ubuntu. Tersedia 217 sampel dalam jendela yang sama. Nama host diganti dengan label `vps-ubuntu` pada CSV untuk repo. |
| ESP32 | Identitas firmware yang terpasang belum dicatat oleh operator. Sidik `.ino` di bawah berasal dari berkas di disk. |

Sumber adalah `w12-20261220T141530Z.zip` dengan SHA-256 `86d0a98ac8d46801bb7843a0b326ded2894dd0e47561960b7c42ffc8f65fcdd0`. Ringkasan sesi mencatat sidik berkas sebelum dan sesudah pengambilan cocok. Sidik awal yang relevan tercatat sebagai berikut.

| Berkas | SHA-256 pada arsip |
| --- | --- |
| `backend-relay-rtx2050.json` | `6231c05e65ab00ab9eca3ca6706bf181a46bb16307f2503a45f68f4ecea259a0` |
| `control.json` | `80fbf02a7d1ff9f7c18ec928a8ba40c0e270cca2b9a8f301a96dafc4e72b222b` |
| `cameras.s05-integrasi.json` | `60b0c04b6b8cf3f5437300c13af51ac875a232c452ef09076f145fa8c9df6b52` |
| `traffic_light_esp32.ino` | `e6679299bf0857ad662d0bc64d81a2e6985ec08a18041f99e246117bd3532487` |

Respons ESP32 menggunakan `response_ms` dari ACK yang cocok. Waktu backend berasal dari trigger diterima sampai publish plan dicatat. Sampel CPU, RAM, GPU, disk, dan jaringan menunjukkan pemakaian seluruh host selama jendela uji. Bukti layanan aktual yang berjalan pada setiap host, bukti pemutaran dashboard, dan firmware terpasang perlu dicatat bersama pada sesi pelengkap.

[Ringkasan ekspor](w12-awal-20261220T141530Z/ringkasan-ekspor.json) · [Rekap per giliran](w12-awal-20261220T141530Z/rekap-w12.csv) · [Uji ulang koneksi](w12-ulang-20261220T150451411018Z/README.md)
