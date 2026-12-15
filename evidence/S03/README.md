# S03 — Perakitan Prototipe

## Minggu 5

Sprint 3 mencakup perakitan prototipe ESP32, pengujian urutan lampu, dan pemeriksaan tampilan OLED. Peninjauan akhir W05-T05 dilakukan oleh Nicy Putra Pratama setelah revisi bukti masuk ke branch `main`. [Kartu Sprint 3 #21](https://github.com/Nicy24782057/KELOMPOK-10/issues/21)

Pemeriksaan awal menggunakan isi `main` pada 1 Desember 2026. [Snapshot `96859ec`](https://github.com/Nicy24782057/KELOMPOK-10/commit/96859ec372dcaf3884821eb4bab45ac2e9feb2d8)

### Hasil dan lokasi bukti

| Tugas | PIC | Hasil yang tercatat | Bukti |
|---|---|---|---|
| W05-T01 | Ramdhani | Prototipe ESP32, LED, dan OLED sudah dirakit. Tabel pin perakitan dan konfigurasi pin mengikuti firmware yang diunggah. | [Foto rangkaian](rangkaian.jpeg), [dokumen perakitan](../../docs/perangkat/perakitan.md), [skema rangkaian](../../docs/perangkat/skema-rangkaian.svg), [konfigurasi pin](../../configs/pins.example.json) |
| W05-T02 | Ramdhani | Firmware dasar mengatur urutan A → B → C → A dengan durasi uji 15 detik hijau per fase, 3 detik kuning, dan 1 detik semua merah. Rekaman memperlihatkan perpindahan fase dengan satu hijau pada satu waktu. | [Firmware ESP32](../../firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino), [video urutan lampu](urutan-lampu.mp4) |
| W05-T03 | Ramdhani | Foto dan rekaman memperlihatkan fase, status lampu, dan hitung mundur di OLED. | [Foto OLED](oled.jpeg), [video urutan lampu](urutan-lampu.mp4) |
| W05-T04 | Ikrom | Laporan memuat empat hasil uji, termasuk urutan lampu, interval transisi, OLED, dan kestabilan catu dari USB laptop selama rekaman. | [Laporan pemeriksaan dasar](pemeriksaan-dasar.md), [video urutan lampu](urutan-lampu.mp4). [CSV pemeriksaan dasar](pemeriksaan-dasar.csv) memuat UJI-W05-01 sampai UJI-W05-04. |
| W05-T05 | Nicy | Pemeriksaan awal dan tindak lanjut dicatat di bawah. Keputusan akhir menunggu pemeriksaan hasil push Dani dan Ikrom. | [Review PM](#review-pm) dan [log aktivitas](log-aktivitas.md#review-pm--w05-t05) |

### Review PM

| Butir | Temuan pemeriksaan awal | Yang diperiksa setelah push |
|---|---|---|
| Skema dan catatan rakitan | SVG di `main` masih memakai pemetaan lama. Firmware Ramdhani memakai GPIO 17/18/19 untuk fase A, 21/22/23 untuk fase B, dan 25/26/27 untuk fase C dalam urutan merah, kuning, hijau. OLED memakai SDA 32 dan SCL 33. | Cocokkan semua label SVG dengan firmware. Buka catatan uji aktual di `perakitan.md`, kedua foto `.jpeg`, dan bagian aktivitas Ramdhani. |
| Data pemeriksaan dasar | Video dan laporan Markdown tersedia. CSV belum ada saat pemeriksaan awal dan kini tersedia di S03. | Buka CSV dan cocokkan UJI-W05-01 sampai UJI-W05-04 dengan laporan serta rekaman. |
| Label mode OLED | Laporan mencatat `STATIS DAS`. Firmware Ramdhani menampilkan `STATIS S03`. | Konfirmasi label pada bukti uji bersama Ramdhani dan Ikrom, lalu catat hasilnya di keputusan review. |

| Keputusan akhir W05-T05 | Isian PM |
|---|---|
| Tanggal review akhir | [Isi tanggal review aktual] |
| Hasil revisi dan bukti yang diterima | [Isi setelah mengecek kedua commit revisi] |
| Temuan, PIC, dan tindak lanjut | [Isi berdasarkan hasil review akhir] |
| Keputusan Sprint 3 | [Isi diterima atau perlu perbaikan] |

### Commit pelaporan Minggu 5

| Pekerjaan | URL commit |
|---|---|
| Ramdhani — firmware awal, pembaruan pin, dan foto prototipe | [`448f708`](https://github.com/Nicy24782057/KELOMPOK-10/commit/448f7080192ea93553e44db55ca03838d0100bfd) |
| Ikrom — rekaman lampu, laporan uji, dan log aktivitas | [`588d29a`](https://github.com/Nicy24782057/KELOMPOK-10/commit/588d29a9d374a01d0f19585d34bf074e18a540ba) |
| Ramdhani — penyelarasan skema dan catatan rakitan | [Isi URL commit revisi Ramdhani setelah masuk main] |
| Ikrom — penambahan CSV pemeriksaan dasar | [`dc52e82`](https://github.com/Nicy24782057/KELOMPOK-10/commit/dc52e8223dcbc9f188e699617533ba0a5a417e58) |
| Nicy — README dan log hasil review PM | [Isi URL commit pelaporan setelah README dan log di-push] |

Sprint 3 siap ditutup setelah bukti revisi tersedia, hasil review PM tercatat, dan URL commit pelaporan dapat dibuka.
