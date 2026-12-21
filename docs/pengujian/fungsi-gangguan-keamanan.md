# W14 — Fungsi, gangguan dan keamanan komunikasi

Ikrom Safei • diperbarui dengan bukti sampai 21 Desember 2026

[Rekap 39 kasus](../../evidence/S06/rekap-kasus-uji.csv) mengikuti [rencana uji](rencana-uji.md). Rekap memuat 10 uji lokal sebagian, 5 bukti perangkat sebagian, 2 pengukuran gabungan awal, 1 simulasi lokal, dan 21 kasus yang masih berstatus belum diuji pada S06.

| Bagian | Bukti yang tersedia | Bukti yang masih dibutuhkan |
| --- | --- | --- |
| Rizky | [Kasus AI](../../evidence/S06/kasus-ai.csv) mencakup lima kontrak lokal dengan buffer CCTV dan detektor terkontrol. | Keluaran YOLO pada sumber aktual untuk masing-masing kondisi masukan. |
| Putu | [Kasus MQTT](../../evidence/S06/kasus-mqtt.csv) mencatat validasi pesan, duplikasi, serta putus dan pulih. [Cek HTTPS eksternal](../../evidence/S06/w14-uji-lokal-dan-telusur/dashboard-publik.json) mendapat HTTP 200 untuk halaman dan API publik. API mengembalikan tiga kamera. | Bukti pengujian broker VPS, render halaman, izin tayang, dan akses tiap peran pada deployment. |
| Dhani | [Kasus ESP32](../../evidence/S06/kasus-esp32.csv) menautkan 20 urutan fase pada log serial, pengukuran transisi, dan satu kejadian cadangan/pemulihan. | Video atau pengukuran GPIO, putaran statis lengkap, skenario waktu lock, dan versi firmware yang terpasang. |
| Ikrom | [Kasus pencatatan dan OLED](../../evidence/S06/kasus-pencatatan-oled.csv) merangkum uji snapshot, frame resmi, rekaman, dan hak akses API. [Bukti pelengkap](../../evidence/S06/w12-pelengkap-20261220T161734Z/README.md#bukti-visual-dan-serial) memperlihatkan pergantian fase, hitung mundur OLED, dan transisi lampu fisik. | Verifikasi data OLED untuk statis dan nol valid, kueri InfluxDB sebelum dan sesudah restart, serta pencocokan ID dengan dashboard aktual. |

[Log pengujian lokal](../../evidence/S06/w14-uji-lokal-dan-telusur/) mencatat 45 uji koordinator/penelusuran backend, 5 uji media AI, 5 uji kontrak AI, dan 7 uji Django yang lulus. Uji perangkat merujuk [sesi uji ulang W12](../../evidence/S06/w12-ulang-20261220T150451411018Z/README.md). Cap waktu status MQTT bisa tertunda dibanding log perubahan lampu. Pada giliran 239, log `green_started` tercatat 7,387 detik sesudah baris `lampu_hijau`, sehingga perhitungan transisi masuk hijau memakai baris lampu.

### UJI-21 — Formatter measurement

[Uji melalui MQTT](../../evidence/S06/uji21-mqtt-20261221T112600Z-fc1c3e04/README.md) lulus 2/2 pada 21 Desember 2026. ROI kosong valid mempertahankan hitungan dan kepadatan nol. Frame kedaluwarsa menyimpan alasan `frame_stale` dan umur 1156 ms, dengan field hitungan dan kepadatan kosong. Flow aktif pada VPS sudah memuat perbaikan saat sesi dimulai.

Status keseluruhan UJI-21 tetap **Bukti perangkat sebagian**. Hubungan pengukuran invalid dan eksekusi statis perangkat pada giliran yang sama masih perlu ditunjukkan.

| Kasus | Fokus pemeriksaan |
|---|---|
| 01–19 | Perangkat, pengukuran, rencana, penguncian dan pemulihan mode adaptif |
| 20–23 | Cocokkan OLED, identitas giliran dan log. Periksa data sebelum dan setelah restart. Saat pencatatan atau dashboard terganggu, dokumentasikan kelangsungan kendali dan waktu pemulihan. |
| 24 | Hubungkan [hasil beban](hasil-beban-respons.md) dengan bukti pemutaran MP4 dan respons ESP32. |
| 25–28 | Catat hasil pemeriksaan komunikasi, akses dan lingkungan sesuai kriteria setiap kasus. |
| 29–34 | Periksa pemisahan hari, kalibrasi, kategori dan cakupan per kamera. |
| 35–39 | Periksa snapshot, waktu, frame resmi, ketersediaan rencana, rekaman dan hak akses. Tandai pengujian publik yang menunggu izin. |

Gunakan [rincian sembilan kasus](../../evidence/S06/kasus-pencatatan-oled.csv) untuk UJI-20–23 dan UJI-35–39. Tambahkan baris per percobaan atau peran. Tautkan bukti dari rekap utama. [Uji dashboard S05](../../evidence/S05/pemeriksaan-dashboard-lokal.md) dan [pencatatan S05](../../evidence/S05/pemeriksaan-pencatatan.csv) menjadi acuan persiapan. Hasil S06 memerlukan bukti versi yang diuji.
