# Sprint 7 — Perbaikan dan uji ulang W15

Acuan repositori adalah commit `9c34fb7`. Tugas yang memerlukan perangkat memakai laptop Dhani, tiga MP4 lokal, backend dari checkout yang sama, ESP32 prototipe meja, serta broker dan pencatatan VPS yang sudah dipasang.

| Tugas | PIC | Bukti yang dicocokkan pada sesi ini |
| --- | --- | --- |
| T02 | Rizky | `measurement_id`, `frame_id`, profil inferensi, usia frame, dan waktu AI. |
| T03 | Putu | Trigger, measurement, plan, ACK, lock, dan green_started. Bandingkan waktu backend dengan waktu respons yang dihitung ESP32. |
| T04 | Dhani | Versi firmware terpasang, status hijau/kuning, durasi dari jam monotonic ESP32, cadangan statis, dan pemulihan. Cocokkan dengan rekaman lampu dan OLED. |
| T05 | Ikrom | Cocokkan event dan ID di InfluxDB dengan berkas lokal. Tambahkan bukti visual dan hasil aktual tiap PIC pada `evidence/S07/verifikasi-perbaikan.csv`. |
| T06 | Ikrom | Pembaruan 45 ID W13 tersedia di `data/metadata/pembagian-sampel-w15.csv`. |

Uji perangkat memakai profil acuan 0,25 dan kandidat 0,15. Setelan selain confidence dan label versi diambil dari konfigurasi runtime yang sama. Kedua profil membaca MP4 lokal, tetapi giliran dapat mengambil posisi frame berbeda. Hasil sesi ini menjawab kelayakan integrasi perangkat dan latensi. Perbandingan akurasi pada snapshot yang identik tetap memakai bukti W15-T02 yang sudah masuk repo.

Cadangan diperiksa dengan menjeda hanya proses backend uji di antara kedua profil. MQTT, pencatatan, dan ESP32 tetap berjalan. Pada masa jeda, periksa mode statis dengan durasi sesuai konfigurasi. Pada fase kandidat, periksa apakah sistem kembali mencatat giliran adaptif dalam `session_id` boot yang sama. Arduino Serial Monitor dan rekaman OLED memberi bukti visual tambahan ketika pengukuran dilaksanakan.

Batas respons mengikuti nilai `response_target_ms` konfigurasi kendali. Target itu terpisah dari keberhasilan mengunci plan. Waktu hijau dari log ESP32 diukur antara `green_started` dan `yellow_started`. Selisih terhadap rencana dilaporkan sebagai data ukur. Bila konfigurasi belum menentukan toleransi durasi, beri nilai sebelum memutuskan kriteria kelulusan timing.

[T06 dan pembagian data](../../evidence/S07/w15-t06/README.md) · [Indeks verifikasi tim](../../evidence/S07/verifikasi-perbaikan.csv)

## Penutupan W15

Bukti tambahan membuktikan selisih pada keluaran pivot untuk enam status fase A. Dashboard dan eksportir W15 menyusun field melalui timestamp dan tag asli. Korelasi ulang mencapai 6/6 rantai adaptif utama. Hash sumber AI yang diuji telah diverifikasi dan struktur kode Python cocok dengan versi GitHub.

Jalankan uji Django dari akar repositori memakai lingkungan dashboard.

```powershell
py backend/dashboard/manage.py test api --settings=situs.settings_uji -v 1
```

Setelah versi ini dipakai di VPS, verifikasi bahwa satu pengukuran C yang baru terlihat di kartu petugas dan menyajikan durasi yang sama dengan detail API. Gunakan satu sesi dengan MP4 lokal yang lazim dipakai tim. Periksa juga label sinkronisasi pada kartu. Indeks dan Node-RED historis sudah mengembalikan 672, sehingga bukti yang tersisa berasal dari tampilan yang benar-benar berjalan di VPS.

[Laporan penutupan W15](../../evidence/S07/w15-dhani-20261223/penutupan/README.md)
