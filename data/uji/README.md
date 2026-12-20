# W13-T01 — Sampel uji independen

Ikrom Safei • 15 Desember 2026 • 0 dari 45 siklus terverifikasi

| Kamera | Hari kalibrasi 2026 | Pagi | Siang | Sore | Kurang |
|---|---|---:|---:|---:|---:|
| A APPI 2 | 3 November, 11 dan 12 Desember | 0/5 | 0/5 | 0/5 | 15 |
| B Pingit | 3 November dan 12 Desember | 0/5 | 0/5 | 0/5 | 15 |
| C Bugisan | 3 November dan 12 Desember | 0/5 | 0/5 | 0/5 | 15 |

[Daftar pembagian](../metadata/pembagian-sampel.csv) memuat 90 siklus awal dan 221 tambahan dalam [kalibrasi 311 siklus](../kalibrasi/observasi-perluasan-rizky-311.csv). Kolom jumlah menunjukkan realisasi. Untuk menjaga pemisahan seluruh dataset, gunakan hari di luar ketiga tanggal tersebut.

Pada menit ke-10, cap waktu rekaman lokal APPI pagi dan siang menunjukkan 12 Desember, sedangkan sore menunjukkan 11 Desember. Ketiga nama berkas juga muncul di data kalibrasi. Mengambil potongan lain dari rekaman yang sama tidak memenuhi syarat beda hari.

Pada 20 Desember 2026 tim mengonfirmasi rekaman independen belum tersedia. Untuk tiap kamera, ambil atau pilih satu set rekaman dari hari selain **3 November, 11 Desember, dan 12 Desember 2026**. Isi 5 siklus pagi, 5 siang, dan 5 sore. Dahulukan siklus dengan awal hijau dan akhir layanan kelompok awal yang bisa ditelusuri. Catat alasan jika satu periode memiliki kurang dari 5 siklus yang layak. Simpan rekaman beserta frame acuan di folder bukti tim dan masukkan rujukannya ke CSV.

## Pengisian

1. Catat sumber, tanggal lokal dari gambar, periode, ID rekaman, posisi frame dan awal hijau di [observasi.csv](observasi.csv) sesuai [kamus kolom](../templates/README.md). Simpan rekaman terbatas di luar Git.
2. Tetapkan lima siklus per periode sebelum menilai hasil AI. Hitung empat kelas manual pada ROI yang sama. Tandai anggota antrean awal, telusuri hingga selesai dan jumlahkan hanya interval hijau. Simpan alasan untuk pengamatan terputus.
3. Sebelum evaluasi, catat versi konfigurasi, ROI, bobot, inferensi dan parameter yang disepakati tim. Semua versi evaluasi masih menunggu pembekuan. Isi hasil AI dan backend pada baris frame yang sama. Perbarui realisasi per tanggal di metadata dan minta pemeriksaan pengamat kedua.
