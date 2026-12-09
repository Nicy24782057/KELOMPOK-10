# Rencana Pengujian Sistem Pengendalian Lalu Lintas Adaptif

## 1. Kriteria Penilaian Parameter Kalibrasi (W09-T05)
1. Keterlacakan dataset: 90 siklus kalibrasi (30 per CCTV: 10 pagi, 10 siang, 10 sore) dan 45 siklus uji pada hari rekaman berbeda.
2. K-means 1D: terbentuk 3 klaster tidak kosong dengan pusat berbeda (mu1 < mu2 < mu3) pada tiap kamera.
3. Ambang kepadatan: K1 = (mu1 + mu2) / 2 dan K2 = (mu2 + mu3) / 2 untuk kategori Rendah, Sedang, dan Tinggi.
4. Cakupan waktu layanan: durasi hijau ditetapkan dari P90 nearest-rank dengan target cakupan terverifikasi >= 90% (sampel belum pasti tetap masuk penyebut).
5. Parameter yang belum memenuhi dasar pengamatan wajib ditandai belum_tervalidasi dan tidak dinyatakan final.

## 2. Skenario Pengujian Sistem
- UJI-01 Pembacaan Sumber CCTV & ROI: CAM-A, CAM-B, CAM-C terbaca tanpa crash; bukti log pembaca & roi-A/B/C.jpg.
- UJI-02 Deteksi YOLO & Hitungan ROI: titik tengah bawah bbox di dalam/batas ROI (1 snapshot = 1 hitungan); bukti deteksi-A/B/C.jpg & perbandingan-manual.csv.
- UJI-03 Perhitungan Kepadatan: rumus k = 1000 * n / (L * lajur), nol valid dibedakan dari input tidak sah; bukti pemeriksaan-kepadatan.csv.
- UJI-04 Klasifikasi Kategori & Durasi: uji batas K1/K2 dan rentang min-maks; bukti pemeriksaan-aturan.csv.
- UJI-05 Eksekusi Prototipe & Fallback Statis: urutan A-B-C tanpa hijau ganda dan beralih ke mode statis saat MQTT terputus; bukti video & log serial ESP32.
