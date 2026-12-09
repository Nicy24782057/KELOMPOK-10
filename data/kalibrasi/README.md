# Panduan Dataset Kalibrasi (data/kalibrasi/)

Dokumen ini menjelaskan struktur kolom, sumber rekaman, prosedur pengamatan, dan status kelengkapan dataset kalibrasi 90 siklus pada Sprint 4 (W08-T03).

## 1. Pembagian Siklus per CCTV
- CAM-A (Fase A): Simpang APPI 2 - Jl. Menteri Supeno | 18 m | 1 lajur | 03-11-2026 | 30 siklus (10 pagi, 10 siang, 10 sore)
- CAM-B (Fase B): Prapatan Pingit Jogjakarta | 36 m | 2 lajur | 03-11-2026 | 30 siklus (10 pagi, 10 siang, 10 sore)
- CAM-C (Fase C): Simpang Sugeng Jeroni (Bugisan) 1 | 30 m | 2 lajur | 03-11-2026 | 30 siklus (10 pagi, 10 siang, 10 sore)

## 2. Panduan Kolom observasi.csv
- id_siklus, id_kamera, fase_virtual, periode, tanggal_rekaman, nama_video
- panjang_roi_m, jumlah_lajur, waktu_gambar, jumlah_kendaraan_frame (W08-T01)
- jumlah_kelompok_awal (W08-T02), mulai_hijau, lama_hijau_detik, terakhir_lewat, waktu_layanan_detik, status_penyelesaian, catatan

## 3. Catatan Variasi
- Pengujian terpisah direncanakan memakai 45 siklus dari hari rekaman yang berbeda.
- CAM-B pagi siklus 6 memakai frame 13:59:55, perkiraan awal hijau 14:00:00, dan waktu layanan 16 detik sesuai konfirmasi pengguna.
- Pada baris dengan koreksi jam, waktu_gambar dan mulai_hijau memuat menit dan detik jam kamera. Jam lengkap serta penanda klip asli ada di [audit W08](../../evidence/S04/audit-W08-T01-90-siklus.csv).
- Kendaraan Bugisan yang terpotong di batas bawah dicatat sesuai hitungan manual pengamat. Status review visual dicantumkan per siklus di audit W08.
- Status kelengkapan data kalibrasi 90 siklus terverifikasi (S04-W08-T03).
