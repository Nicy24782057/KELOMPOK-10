# Validasi paket uji W15

- Memvalidasi kecocokan 45 ID W13 dengan 9 ID pemilihan dan 24 ID pemeriksaan internal. Dua subset tidak tumpang tindih. Semua kolom asli pada metadata kelompok dipertahankan.
- Memeriksa antarmuka CLI serta pembacaan konfigurasi backend dan profil kamera terhadap sumber repo `9c34fb7`.
- Menguji pemrosesan pada ekspor Influx W14 dan jejak MQTT W15 dengan fixture transisi kuning dan cadangan. Verifikasi mencakup korelasi ID per giliran, penghitungan durasi, ekspor empat CSV PIC, serta penyimpanan bukti lokal bila kueri Influx tidak tersedia.
- Waktu dan hasil prototipe fisik akan berasal dari pengambilan di laptop Dhani.
