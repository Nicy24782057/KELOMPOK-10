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

## Server — lokalisasi gangguan

| Gejala | Periksa | Pemulihan dan verifikasi |
| --- | --- | --- |
| MQTT 8883 gagal dari laptop | DNS, port forwarding VPS, soket broker, masa berlaku sertifikat, hostname dan CA | Pulihkan listener atau DNS sesuai konfigurasi aktif. Ulangi TLS dari VPS dan koneksi MQTT dari laptop. |
| MQTT tersambung, plan/ACK tidak berjalan | ACL tiap akun, `traffic/esp32-01/…`, `session_id`, `turn_id`, versi kendali, alasan penolakan dan waktu lock | Perbaiki penyebab pada akun, payload, atau sumber. Konfirmasi `trigger → measurement → plan → ack → green_started` untuk giliran baru. |
| API publik 502 atau kartu kosong | `systemctl status smarttraffic-dashboard`, `journalctl -u smarttraffic-dashboard -n 50`, HTTP localhost 8000, lalu HTTPS melalui Nginx | Pulihkan unit atau rute. Verifikasi API publik dan detail kamera di tampilan petugas. |
| Data baru tidak masuk InfluxDB | Sambungan Node-RED ke broker, status flow `traffic/+/+`, token, org `kelompok-10`, bucket `traffic`, dan ruang disk | Pulihkan layanan terkait. Bandingkan record terbaru dengan log broker dan catat jendela kosong bila ada. |
| Kartu kamera C tertinggal | Cocokkan `session_id`, `turn_id`, dan `plan_id` antara indeks, API detail, kartu, dan ESP32. Periksa waktu fetch browser. | Simpan contoh satu giliran dan periksa apakah build dashboard dan kode pembacaan point mentah W15 telah terpasang. |
| Snapshot belum muncul pada mode adaptif | File lokal dengan `frame_id`, log POST, tunnel lokal 18000, file dan izin media VPS, serta hasil GET petugas | Sambungkan tunnel dan uji pengiriman berikutnya. Catat status HTTP serta identitas gambar. Timer perangkat berjalan pada jalurnya sendiri. |

## Perangkat — timer, lampu, dan OLED

- Jika ESP32 selalu statis, lihat log serial 115200. Periksa Wi-Fi, sinkronisasi waktu, MQTT TLS, `rahasia.h`, versi kendali, serta apakah kandidat diterima sebelum lock.
- Jika satu LED atau OLED keliru, matikan daya. Cocokkan GPIO, resistor, polaritas LED, rail GND, SDA/SCL dan alamat OLED aktual. Ulangi cek pin dan satu putaran sebelum menghubungkan lagi backend.
- Jika hijau fisik dan dashboard berbeda, utamakan status yang diukur dari ESP32 dan cocokkan status dashboard pada giliran yang sama. Simpan waktu kejadian dan waktu pembaruan UI untuk mengukur jeda. Bila dua hijau fisik terlihat bersamaan, putus daya prototipe dan tangani pemetaan serta firmware sebelum melanjutkan uji.
