# Panduan Dataset Kalibrasi (data/kalibrasi/)

Dokumen ini menjelaskan struktur kolom, sumber rekaman, prosedur pengamatan, dan status kelengkapan dataset kalibrasi 45 siklus pada Sprint 4 (W08-T03).

## 1. Pembagian Siklus per CCTV
- CAM-A (Fase A): Simpang APPI 2 - Jl. Menteri Supeno | 18 m | 1 lajur | 03-11-2026 | 15 siklus (5 pagi, 5 siang, 5 sore)
- CAM-B (Fase B): Prapatan Pingit Jogjakarta | 36 m | 2 lajur | 04-11-2026 | 15 siklus (5 pagi, 5 siang, 5 sore)
- CAM-C (Fase C): Simpang Sugeng Jeroni (Bugisan) 1 | 30 m | 2 lajur | 04-11-2026 | 15 siklus (5 pagi, 5 siang, 5 sore)

## 2. Panduan Kolom observasi.csv
- id_siklus, id_kamera, fase_virtual, periode, tanggal_rekaman, nama_video
- panjang_roi_m, jumlah_lajur, waktu_gambar, jumlah_kendaraan_frame (W08-T01)
- jumlah_kelompok_awal (W08-T02), mulai_hijau, lama_hijau_detik, terakhir_lewat, waktu_layanan_detik, status_penyelesaian, catatan

## 3. Catatan Variasi
- CAM-B Siklus 6 pagi mengalami pergantian klip antara waktu gambar (11:55) dan mulai hijau (00:00); waktu layanan tetap teramati 16 detik.
