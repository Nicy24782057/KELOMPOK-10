# Log aktivitas S03 — Minggu 5

Catatan kegiatan aktual pelaksana untuk Sprint 03 (Perakitan Prototipe) pada [README S03](README.md).

## Ringkasan Tugas Terkait (Ikrom Safei)

| ID Tugas | Peran / PIC | Rincian Pekerjaan | Berkas Target di Repositori | Status |
|---|---|---|---|---|
| **W05-T04** | Ikrom Safei (Bukti pemeriksaan) | Mendokumentasikan pemeriksaan urutan fase (`A–B–C–A`), interval transisi (kuning 3 detik, merah bersama 1 detik), kecocokan tampilan OLED, dan kestabilan catu daya bersama Ramdhani. | `evidence/S03/urutan-lampu.mp4`, `evidence/S03/pemeriksaan-dasar.csv`, `evidence/S03/pemeriksaan-dasar.md` | **Selesai** |
| **Pelaporan minggu 5** | Ikrom Safei | Mencatat log kegiatan aktual pelaksana selama Minggu 5. | `evidence/S03/log-aktivitas.md` | **Selesai** |

## Aktivitas Ikrom — W05-T04 & Pelaporan Minggu 5

| Tanggal | Sprint / minggu | ID tugas | Pelaksana / PIC | Aktivitas aktual | Hasil / progres | Lokasi bukti | Kendala / tindak lanjut |
|---|---|---|---|---|---|---|---|
| 28 November 2026 | S03 / Minggu 5 | Pelaporan minggu 5 | Ikrom Safei | Menyusun rekap data pengamatan kalibrasi CCTV aktual (90 siklus dari 3 titik kamera, termasuk revisi catatan pergantian klip Siklus 6 Pagi Prapatan Pingit) sebagai bahan prasyarat pengujian lanjutan. | Rekap kalibrasi CCTV lengkap 90 siklus tersedia pada dokumentasi pengujian. | `docs/pengujian/rekap-kalibrasi-cctv.md` | Selesai dan sudah diunggah ke repositori. |
| 1 Desember 2026 | S03 / Minggu 5 | W05-T04 | Ikrom Safei | Melakukan pemeriksaan dan perekaman video urutan fase lampu lalu lintas (`A–B–C–A`), interval transisi, tampilan OLED, dan kestabilan catu daya pada rangkaian prototipe ESP32 bersama Ramdhani. | Terverifikasi urutan `A–B–C–A` berjalan normal tanpa dua hijau bersamaan; durasi hijau uji `15 detik`, kuning `3 detik`, merah bersama (`all-red`) `1 detik`; tampilan fase, status, dan hitung mundur OLED sinkron penuh dengan LED; catu daya USB stabil tanpa reset (`Lulus`). | `evidence/S03/urutan-lampu.mp4`; `evidence/S03/pemeriksaan-dasar.csv`; `evidence/S03/pemeriksaan-dasar.md` | Seluruh bukti pemeriksaan dasar lengkap; diserahkan ke Nicy Putra Pratama untuk Review PM (`W05-T05`). |
| 1 Desember 2026 | S03 / Minggu 5 | Pelaporan minggu 5 | Ikrom Safei | Melengkapi log aktivitas aktual Minggu 5 berdasarkan hasil pemeriksaan fisik prototipe. | Log aktivitas Minggu 5 bagian Ikrom Safei terisi lengkap. | `evidence/S03/log-aktivitas.md` | Menunggu konfirmasi review dan pencatatan URL commit pelaporan oleh Nicy pada `evidence/S03/README.md`. |

## Aktivitas Ramdhani — W05-T01, W05-T02, W05-T03

| Tanggal | Sprint / minggu | ID tugas | Pelaksana / PIC | Aktivitas aktual | Hasil / progres | Lokasi bukti | Kendala / tindak lanjut |
|---|---|---|---|---|---|---|---|
| 30 November 2026 | S03 / Minggu 5 | W05-T01–W05-T03 | Ramdhani | Mengunggah firmware lampu dan OLED, pemetaan pin rakitan, serta foto prototipe. | Firmware dasar dan bukti foto tersedia pada [commit 448f708](https://github.com/Nicy24782057/KELOMPOK-10/commit/448f7080192ea93553e44db55ca03838d0100bfd). | [`perakitan.md`](../../docs/perangkat/perakitan.md), [`pins.example.json`](../../configs/pins.example.json), [firmware ESP32](../../firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino), [foto rangkaian](rangkaian.jpeg), [foto OLED](oled.jpeg) | Selaraskan skema dengan pemetaan GPIO firmware. |
| 1 Desember 2026 | S03 / Minggu 5 | W05-T01–W05-T03 | Ramdhani | Memeriksa urutan lampu, interval transisi, OLED, dan suplai USB laptop bersama Ikrom. | Laporan mencatat urutan A → B → C → A, durasi 15/3/1 detik, tampilan OLED sesuai, dan catu stabil selama rekaman. | [Rekaman](urutan-lampu.mp4) dan [hasil pemeriksaan W05-T04](pemeriksaan-dasar.md) | Siapkan skema yang selaras dan catatan rakitan untuk review. |

## Review PM — W05-T05

PM Sprint 3 adalah Nicy Putra Pratama. Catatan awal merujuk pada kondisi `main` sebelum revisi Dani dan Ikrom diunggah. [Snapshot `96859ec`](https://github.com/Nicy24782057/KELOMPOK-10/commit/96859ec372dcaf3884821eb4bab45ac2e9feb2d8)

| Tanggal | Sprint / minggu | ID tugas | Kegiatan | Hasil / progres | Lokasi bukti | Tindak lanjut |
|---|---|---|---|---|---|---|
| 1 Desember 2026 | S03 / Minggu 5 | W05-T05 | Pemeriksaan awal atas dokumen perakitan, skema, firmware, foto prototipe, rekaman lampu, dan laporan uji. | Firmware, foto, rekaman, dan laporan sudah tersedia. SVG pada snapshot masih memakai pin lama dan CSV uji dasar menunggu unggahan. | [Review PM di README](README.md#review-pm), [laporan uji](pemeriksaan-dasar.md), [video](urutan-lampu.mp4) | Cocokkan skema hasil revisi dengan firmware. Periksa empat baris CSV dan konfirmasi label OLED pada bukti uji. |
| [Isi tanggal review akhir] | S03 / Minggu 5 | W05-T05 | [Isi pemeriksaan atas revisi yang sudah masuk main] | [Isi bukti yang diterima dan keputusan PM] | [Daftar commit pelaporan](README.md#commit-pelaporan-minggu-5) | [Isi tindak lanjut dan PIC bila ada] |
