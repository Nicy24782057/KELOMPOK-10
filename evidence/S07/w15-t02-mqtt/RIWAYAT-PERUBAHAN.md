# Riwayat perubahan W15-T02

Rizky Bintang Fadilah. Dasar kode adalah commit `aa769650ab88524cc1617996a166d500a8f3e380` pada repo KELOMPOK-10. Tiga tahap di bawah mencatat perubahan yang disatukan dalam paket ini.

| Tahap | Berkas | Perubahan |
| --- | --- | --- |
| Audit model | `tests/evaluation/banding_yolo_w15.py`, `evidence/S07/w15-t02-yolo/`, `evidence/S07/uji-ulang-ai.csv` | Membandingkan YOLOv8s, YOLO11s, dan YOLO26s pada PNG W13 dengan ROI yang sama. Mengukur galat hitungan, waktu AI, dan pembentukan plan offline. |
| Seleksi snapshot | `tests/evaluation/saring_yolo_snapshot_w15.py`, `evidence/S07/w15-t02-snapshot/` | Menguji confidence, resolusi, ukuran model, dan NMS. Memilih YOLO11s dengan confidence 0,15 dari sembilan frame diagnosis dan mengukurnya pada 24 frame pemeriksaan W13 yang terpisah dari seleksi. |
| Penerapan opsi dan regresi | `backend/kendali/penyedia.py`, `configs/mqtt/backend.s07-w15-t02-kandidat.json`, `models/manifest.csv`, `tests/evaluation/uji_mqtt_yolo_w15.py` | Meneruskan nilai `ai.conf` dari konfigurasi ke detektor dan menyimpan profil kandidat terpisah. Menjalankan dua sesi MQTT loopback dengan simulator ESP32. Setiap sesi mencakup tiga frame valid dan empat kondisi gagal. |

Sebelumnya pabrik penyedia AI membaca ukuran masukan, perangkat, dan pilihan NMS dari konfigurasi. Confidence mengikuti nilai bawaan detektor sebesar 0,25. Setelah perubahan, `ai.conf` dapat diberikan melalui konfigurasi. Konfigurasi utama yang tidak memiliki kunci tersebut tetap memakai nilai bawaan 0,25. Profil uji baru memakai 0,15 serta versi inferensi `infer-s07-w15-t02-conf015` agar jejak pengukuran dapat dibandingkan.

Tes regresi yang sebelumnya mengharapkan cadangan 13 detik dan putaran 60 detik disesuaikan ke 30 detik dan 111 detik pada `backend/kendali/tests/test_replay_dashboard.py`. Ekspektasi tersebut mengikuti `control.json` pada commit dasar, dengan tiga fase dan masing-masing durasi 30 detik hijau, 3 detik kuning, 1 detik merah bersama, dan 3 detik kuning sebelum hijau.

Bobot yang sama dipakai pada kedua sesi. Manifest menambahkan baris acuan dan kandidat dengan ID berbeda, hash bobot, versi dependensi, ukuran masukan, confidence, IoU, dan tautan bukti. `configs/control.json` tetap dipakai sebagai sumber K1/K2, durasi adaptif, dan durasi cadangan. Perubahan kode produksi terbatas pada pembacaan confidence di `penyedia.py`. Paket berisi berkas lengkap dan profil kandidat untuk uji.

[Dasar kode](https://github.com/Nicy24782057/KELOMPOK-10/tree/aa769650ab88524cc1617996a166d500a8f3e380) · [Kartu Rizky W15-T02](https://github.com/Nicy24782057/KELOMPOK-10/issues/43)
