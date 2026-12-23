# W15-T06 — Pembagian data setelah pemilihan kandidat

Sumber pengamatan adalah 45 siklus tanggal 22 Desember 2026 dalam `evidence/S06/W13/evaluasi-sampel.csv`. Bukti pemakaian frame berasal dari `evidence/S07/w15-t02-snapshot/uji-ulang-ai.csv` pada commit `9c34fb7`. Penggabungan dilakukan lewat `sample_id` yang unik. Sembilan frame diagnosis dan 24 frame pemeriksaan internal tidak memiliki ID yang tumpang tindih.

| CCTV | W13 | Pemilihan kandidat | Pemeriksaan internal W15 | Di luar perbandingan W15 |
| --- | ---: | ---: | ---: | ---: |
| APPI 2 | 15 | 3 | 11 | 1 |
| Pingit | 15 | 3 | 1 | 11 |
| Jeroni | 15 | 3 | 12 | 0 |
| Total | 45 | 9 | 24 | 12 |

`data/metadata/pembagian-sampel.csv` memperbarui tiga kelompok uji yang sebelumnya masih tercatat 0 siklus. Baris kalibrasi dipertahankan. `data/metadata/pembagian-sampel-w15.csv` menyimpan 45 ID frame, tanggal dan sumber rekaman, status pasangan W13, hash jika ada, dan peran di W15. Satu baris hanya mendapat satu peran.

Status independensi terhadap **kalibrasi** mengikuti pemisahan tanggal Sprint 6. Untuk kandidat `infer-s07-w15-t02-conf015`, sembilan frame diagnosis berperan sebagai data pemilihan konfigurasi. Dua belas frame yang tidak masuk tabel perbandingan tetap membawa status mutu dari W13. Belum ada dataset independen yang ditetapkan untuk klaim kinerja kandidat. Tambahkan identitas rekaman terpisah jika evaluasi independen untuk versi itu akan dilaporkan.
