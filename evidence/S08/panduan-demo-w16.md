# Pengambilan bukti demo W16

Sesi akhir 24 Desember 2026 tercatat di [bukti demo W16](w16-dhani-20261224/README.md). Gunakan langkah berikut untuk mengulang skenario.

Targetnya satu sesi bersama Dhani, Rizky, Putu, dan Ikrom dengan tiga MP4 lokal. Pertahankan satu boot ESP32 selama uji adaptif, cadangan, dan pemulihan agar korelasinya bisa ditelusuri.

## Persiapan

1. **Dhani** periksa rakitan dan catat versi firmware terpasang dari bukti build/flash. Ambil foto prototipe akhir dengan papan, OLED, ketiga kelompok lampu, dan kabel yang terbaca. Simpan sebagai `evidence/S08/prototipe-final.jpg`.
2. **Rizky** dari root repo Windows catat `git log -1 --oneline` dan status berkas yang dipakai. Gunakan perintah `ai.catat_lingkungan` pada [panduan instalasi](../../docs/serah-terima/panduan-instalasi.md) dengan profil dan bobot aktual. Jalankan launcher `smarttraffic_start.py` dengan mode MP4 dan dashboard petugas. Catat `conf` efektif dari konfigurasi/log awal karena pilihan startup dapat mengubahnya.
3. **Putu** melalui SSH jalankan pemeriksaan baca-saja di [panduan operasi](../../docs/serah-terima/panduan-operasi.md). Catat versi VPS, status layanan, identitas deployment web, dan hasil TLS. Pastikan Node-RED dan InfluxDB siap menerima event. Cocokkan versi `control_config_version` antara backend dan ESP32.

## Satu rekaman untuk tiga kondisi

| Bagian | Tindakan | Bukti minimum |
| --- | --- | --- |
| Adaptif | Tunggu satu putaran A–B–C. Mulai perekaman sebelum trigger fase pertama yang diperiksa. | Catat waktu WIB, sesi, giliran, fase, plan dan ACK, serta hijau aktual. Rekam lampu dan OLED bersama dashboard. Pada C, catat nilai API, UI, dan ESP32 untuk plan yang sama. |
| Cadangan | Jeda backend kendali di laptop ketika operator siap. Biarkan broker, ESP32, dan pencatatan tetap berjalan. Tunggu giliran tanpa kandidat. | Status `static` dan satu hijau penuh nominal 30 detik. Catat `green_started`, `yellow_started`, dan waktu monotonic bila tersedia. |
| Pemulihan | Nyalakan kembali backend dengan konfigurasi yang sama. Tunggu satu putaran adaptif. | Plan dan ACK baru, mode adaptif dan durasi aktual pada boot yang sama. Verifikasi pengukuran C terbaru pada API dan kartu. Catat selisih perubahan fisik dan tampilan jika terlihat. |

Pada tiap giliran adaptif, cocokkan `session_id`, `turn_id`, `phase`, `plan_id` dan, untuk hasil AI, `measurement_id` dan `frame_id`. Bandingkan plan dengan `applied_green_s` bila tersedia dan detik aktual dari log. Laporkan jeda UI dalam satuan waktu. Jika rekaman dashboard terpisah dari kamera fisik, pakai sesi/giliran yang sama atau catat batas korelasinya. Simpan video akhir sebagai `evidence/S08/demonstrasi-final.mp4`. Pastikan isi rekaman dan log bebas dari kredensial yang terlihat.

## Serahkan ke Ikrom

Sertakan catatan versi Windows dan VPS, laporan lingkungan AI, rekaman, foto, dan log per sesi. Impor hasil ke rekap pengujian W16. Simpan kendala aktual sebagai catatan skenario terkait.
