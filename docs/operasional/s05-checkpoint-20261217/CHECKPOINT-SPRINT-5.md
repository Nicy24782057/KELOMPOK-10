# Checkpoint Sprint 5 — integrasi SmartTraffic

Tanggal: 17 Desember 2026 (WIB) | Kelompok 10 | Status: **SEBAGIAN SELESAI / IN PROGRESS**

Sprint 4 selesai menurut konfirmasi anggota tim. Sprint 5 telah mencapai integrasi fungsional, tetapi belum memenuhi penutupan keseluruhan sprint. Card Kendali ESP32 dan OLED telah dipetakan berdasarkan checklist yang diberikan PIC pada revisi paket. Lihat [laporan pengujian MQTT](../../pengujian/integrasi-mqtt.md) untuk bukti dan kriteria T03/T04/T01 yang masih terbuka. Backlog sprint keseluruhan dan source repo belum diaudit; jangan menandai semua task selesai berdasarkan catatan ini.

## Pekerjaan yang terkonfirmasi

| Bagian | Hasil |
|---|---|
| CCTV dan jaringan | HLS A (APPI), B (Pingit), C (Bugisan) melalui relay VPS HTTPS terverifikasi dan SSH tunnel ke Windows. |
| AI | YOLO11s dengan RTX 2050, inferensi tiga sumber, penghitungan ROI, kepadatan. |
| Kendali | K-means/P90 draft `s04-w09-t02-draft-v2`; A/B/C berhasil menjalankan mode adaptif pada prototipe meja. |
| Backend | Timeout buka/baca 15.000 ms dan warm-up GPU pada 720p/1080p sudah diuji; MQTT TLS 8883 berfungsi. |
| ESP32/OLED | ACK diterima dan `green_started mode=adaptive` terkonfirmasi; OLED menampilkan kendaraan, kepadatan, mode, koneksi. |
| Node-RED | Lima jenis pesan MQTT diterima dan dibentuk menjadi point `traffic_events`. |
| InfluxDB | Bucket `traffic`, org `kelompok-10`; query measurement berhasil mengembalikan data. Penyimpanan kelima jenis event belum diuji semuanya melalui query. |
| Operasional | Panduan v2 tersedia; Terminal 3 sudah mencantumkan SSH sebelum `docker logs`. Pemulihan manual setelah gangguan terbukti pada fase A. |

## Bukti terukur

- 20 plan adaptif terkonfirmasi pada sampel awal: A 9, B 4, C 7; ACK 582–1.905 ms, rata-rata 1.346,25 ms. Semuanya memenuhi target 3.000 ms **di antara plan berhasil**. Dua plan tambahan setelah pemulihan: giliran 664 (985 ms), 667 (1.075 ms). Ini bukan keseluruhan jumlah giliran atau tingkat keberhasilan.
- Durasi hijau kategori rendah pada pengujian: A 14 s, B 17 s, C 15 s. Fallback statis: A 27 s, B 18 s, C 12 s.
- Pengamatan 440–467: 13/28 pengukuran valid, 15 frame_stale. Pengamatan setelah pemulihan 663–671: 2 adaptif, 7 frame_stale. Query InfluxDB 15 pengukuran terbaru (689–703): 1 valid, 14 tidak valid. Nilai nol pada pengukuran invalid bukan bukti jalan kosong.
- HLS sumber sekitar 10 s/segmen. Unduhan lokal VPS A/B/C: 0,911/0,814/0,952 s; Windows melalui tunnel: 3,541/5,145/4,812 s. Sampel segmen berbeda, bukan pengukuran overhead SSH murni.
- Ambang umur buffer 1.000 ms; umur gambar sejak perekaman belum diketahui karena timestamp sumber tidak tersedia. Geometri ROI belum diverifikasi final.

## Lanjutkan dari sini (jangan setup ulang)

1. Pulihkan koneksi hanya bila mati; gunakan panduan v2.
2. Prioritaskan service relay VPS agar tidak bergantung sesi SSH, lalu reconnect pembaca CCTV setelah gagal decode. Belum diimplementasikan.
3. Kurangi frame_stale tanpa mengubah timestamp, memperlonggar ambang sembarangan, atau menghapus fallback. Selidiki sumber resmi berlatensi rendah dan pola kedatangan segmen.
4. Buat startup Windows yang aman, uji gangguan jaringan serta kestabilan seluruh fase.
5. Validasi API/website Django dan lengkapi bukti sesuai backlog resmi; parameter kendali masih draft.

## Batas penggunaan

Khusus prototipe meja, bukan pengendali jalan nyata. Jangan menjalankan dua backend untuk controller yang sama. Tidak ada perubahan firmware, kalibrasi, atau service systemd baru di paket ini.

Bukti CSV, foto OLED, salinan relay dan patch tersedia di `evidence/S05/checkpoint-20261217/`. CSV disusun dari hasil terminal yang dibagikan, bukan ekspor log/database langsung.
