# Hasil regresi lokal W15-T02

**Waktu mulai** 23-12-2026 20.45.19 WIB. **Hasil** 14/14 giliran memenuhi ekspektasi fungsional. Tes unit repo lulus 13/13 untuk AI dan 52/52 untuk kendali.

| CCTV dan kasus | Acuan 0,25 | Kandidat 0,15 | Respons kandidat sampai plan |
| --- | --- | --- | ---: |
| APPI · antrean terisi | 5 kendaraan · 8 detik | 7 kendaraan · 14 detik | 3382 ms |
| Pingit · antrean terisi | 9 kendaraan · 17 detik | 10 kendaraan · 17 detik | 2865 ms |
| Jeroni · ROI kosong | 0 kendaraan · 8 detik | 0 kendaraan · 8 detik | 1894 ms |

Seluruh enam plan diterima dengan ACK dan ID yang sesuai. Durasi `plan.green_s` sama dengan durasi `green_started.remaining_s` pada simulator. Sebanyak 5/6 respons memenuhi target konfigurasi 3.000 ms. Plan A pada kandidat diterima dalam 3382 ms dan dipakai simulator sebelum batas tunggu 8 detik. Angka tersebut mencakup komunikasi dalam komputer lokal, pembacaan frame, inferensi, pembuatan JPEG, dan pemrosesan plan setelah pemanasan satu snapshot per konfigurasi.

Pada kedua konfigurasi, frame kedaluwarsa, dekode gagal, ROI tidak sah, dan ketiadaan frame menghasilkan `measurement.valid=false` dengan jumlah kendaraan kosong. Keempat kondisi menghasilkan cadangan 30 detik di simulator. ROI kosong yang valid menghasilkan 0 kendaraan, kepadatan 0, kategori singkat, dan hijau adaptif 8 detik. JPEG anotasi yang dibuat untuk pengukuran kandidat menggunakan `frame_id=1470509d096d4b509ff5c568d8732a66`.

**Pemilihan model.** Kandidat YOLO11s 0,15 dipilih dari sembilan frame diagnosis. Pada 24 frame pemeriksaan internal W13, galat hitung gabungan turun dari 39,24% menjadi 33,18%. Target 10% per kamera masih terbuka, sehingga perubahan dicatat sebagai kandidat uji. Data W13 menilai hitungan total per kelas. Fine-tuning memerlukan anotasi kotak kendaraan dan evaluasi pada data independen.

**Batas bukti.** Sumber citra direproduksi dari rekaman dan PNG. MQTT memakai loopback tanpa TLS untuk kedua sesi. ESP32 fisik, jaringan VPS, dashboard aktif, dan beban gabungan laptop Dhani memerlukan pengujian perangkat untuk dapat disertakan sebagai bukti baru.

[Hasil per giliran](hasil-mqtt.csv) · [Riwayat perubahan](RIWAYAT-PERUBAHAN.md)
