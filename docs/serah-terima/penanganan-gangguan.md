# Penanganan gangguan SmartTraffic

## AI — sumber, ROI, dan keluaran

**PIC W16-T01** Rizky Bintang Fadillah. Mulai dengan mencatat waktu, fase, mode sumber, versi ROI, dan alasan di `measurement` atau keluaran pemeriksaan sumber.

| Gejala | Pemeriksaan dan tindakan |
| --- | --- |
| Sumber kosong atau gagal dibuka | Cocokkan fase A–C, variabel sumber, dan mode launcher. Untuk MP4, cek nama berkas serta kemampuan OpenCV membukanya. Untuk live, periksa relay dan satu frame dengan `--check-sources`. Catat jika demo memakai replay. |
| Dimensi frame berbeda dari ROI | Bandingkan dimensi aktual dengan `expected_size`. Replay kendali menyesuaikan ukuran gambar. Untuk live dan gambar manual, gunakan sumber dengan dimensi yang cocok dan periksa posisi poligon setelah perubahan resolusi atau arah pandang. |
| Frame kedaluwarsa atau gagal dekode | Periksa status buffer, waktu terima frame, serta batas 1.000 ms. Ambil ulang frame dari sumber yang pulih. Jika pengukuran tidak valid, `reason` menjelaskan penyebab dan jumlah kendaraan tidak tersedia. |
| Hitungan nol atau tampak keliru | Cocokkan `valid` dengan jumlah kendaraan. ROI kosong yang sah menghasilkan `valid=true` dan jumlah nol. Periksa `frame_id`, hasil anotasi, apakah kendaraan berada dalam ROI, kelas model, confidence, dan konfigurasi NMS. |
| Bobot berbeda atau CUDA gagal | Cocokkan hash bobot dengan manifest. Pakai interpreter yang sama untuk memeriksa pasangan Torch dan Torchvision serta CUDA. Jalur CPU dapat dipakai untuk pemeriksaan snapshot dan dicatat sebagai lingkungan uji. |
| Kartu dashboard tertinggal | Catat pengukuran terbaru, fase, dan `frame_id` dari AI. Serahkan ID ke Putu dan Ikrom untuk menelusuri indeks, detail API, dan sinkronisasi media. |
| Plan terlambat atau alat memakai cadangan | Cocokkan waktu trigger, waktu AI, publikasi dan ACK untuk memisahkan sumber jeda. Laporkan ke Putu dan Dhani bila pengukuran AI valid masih diikuti status cadangan. |

Catat firmware atau commit yang digunakan, konfigurasi aktif, serta bukti yang menunjukkan pemulihan. Pakai ulang satu fase yang terdampak setelah gangguan pulih. [Panduan operasi](panduan-operasi.md) · [Temuan dan verifikasi W15](../../evidence/S07/w15-dhani-20261223/penutupan/README.md)
