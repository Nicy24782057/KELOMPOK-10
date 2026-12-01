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

*(Bagian ini diisi oleh Ramdhani terkait perakitan `docs/perangkat/perakitan.md`, foto `evidence/S03/rangkaian.jpg`, `evidence/S03/oled.jpg`, dan kode `firmware/esp32/`).*

## Review PM — W05-T05

*(Bagian ini diisi oleh Nicy Putra Pratama setelah meninjau hasil perakitan dan pemeriksaan seluruh PIC pada Minggu 5).*