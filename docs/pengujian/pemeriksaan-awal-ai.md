# S04 — Pemeriksaan awal kandidat YOLO dan penghitungan ROI

Pengujian pengembangan dijalankan pada 6 Desember 2026 terhadap tiga snapshot dalam paket S04. SHA-256 tiap gambar dan versi ROI dicocokkan dengan referensi. Kandidat memakai bobot resmi YOLO11n dan YOLO11s dengan SHA-256 sesuai manifest. Setelan sama pada kedua kandidat, yaitu ukuran inferensi 1280, confidence 0,25, IoU 0,50, agnostic NMS aktif, dan maksimal 300 deteksi. Model dimuat sekali per proses.

| Fase | Total manual | YOLO11n | YOLO11s | Galat absolut relatif YOLO11s |
|---|---:|---:|---:|---:|
| A | 1 motor, dikonfirmasi pengguna | 1 | 1 | 0% |
| B | 12, hitung ulang manual | 7 | 11 | 8,33% |
| C | 23, hitung ulang manual | 15 | 18 | 21,74% |

W07-T03 dan W07-T04 membandingkan total kendaraan manual dan AI pada frame dan ROI yang sama. Setiap kendaraan yang memenuhi aturan ROI dihitung satu unit tanpa pembobotan SMP/PCE. YOLO menggunakan kelas mobil, motor, bus, dan truk untuk mengenali kendaraan. Nilai kepadatan dan galat hitungan memakai total kendaraan. Acuan manual ketiga snapshot sudah tersedia. Pengguna mengonfirmasi satu motor di APPI pada `10:57:22`. Dengan ROI 18 m dan satu lajur, satu kendaraan bernilai 55,56 kendaraan/km/lajur. [Bukti ukur APPI](../../evidence/S04/ukur-roi-A.webp)

## Perbandingan per kelas W07-T03

Rincian per kelas membantu menunjukkan selisih yang dapat saling menutupi pada total. Perbandingan memakai satu ROI per snapshot dan aturan titik tengah sisi bawah yang sama untuk semua kelas. Angka AI berikut berasal dari `hasil.json` setiap kandidat pada uji laptop Windows. Urutan angka adalah mobil, motor, bus, dan truk.

| Snapshot | Manual per kelas | YOLO11n per kelas | YOLO11s per kelas | Total manual |
|---|---|---|---|---:|
| A · APPI | 0 / 1 / 0 / 0 | 0 / 1 / 0 / 0 | 0 / 1 / 0 / 0 | 1 |
| B · Pingit | 5 / 6 / 0 / 1 | 4 / 2 / 0 / 1 | 7 / 3 / 0 / 1 | 12 |
| C · Bugisan | 2 / 20 / 0 / 1 | 2 / 12 / 0 / 1 | 2 / 15 / 0 / 1 | 23 |

### Acuan manual yang dipakai

W07-T03 memakai hitung ulang pengguna untuk melengkapi acuan per kelas. Nilai motor Pingit 6 dan Bugisan 20 diambil dari perkiraan pengguna yang disampaikan untuk kedua snapshot. Bus dicatat 0 karena tidak dilaporkan pada rincian. Acuan awal 11 dan 22 tercatat pada arsip uji Windows. Dengan acuan terbaru, YOLO11s di Pingit menghitung 2 mobil lebih banyak dan 3 motor lebih sedikit. Di Bugisan, YOLO11s menghitung 5 motor lebih sedikit. Selisih per kelas ini berasal dari perbandingan jumlah kendaraan. [Tabel acuan manual](../../evidence/S04/perbandingan-manual.csv)

Gambar Pingit yang dikirim menampilkan hasil deteksi terdahulu dengan N=12. Berdasarkan hasil arsip yang sesuai, terdapat satu kotak truk tambahan yang tumpang tindih dengan kotak mobil dengan IoU 0,979. Uji laptop mempertahankan kotak mobil dan menghasilkan N=11. Kedua pengujian memakai snapshot dan poligon ROI yang sama.

Pada Bugisan, dua motor terpotong di tepi bawah gambar. Untuk motor di bagian bawah tengah, titik tengah sisi bawah kotak berada di `(935.74, 1077.05)`, sekitar 2,63 piksel di luar garis ROI pada posisi mendatarnya. Untuk motor di bagian bawah kanan, titiknya berada di `(1348.11, 1076.96)`, sekitar 4,73 piksel di luar garis. Kedua pusat kotak berada di dalam ROI. Aturan memakai titik tengah sisi bawah, sehingga kedua kotak dikeluarkan. Catatan ini belum menentukan kendaraan mana yang menyebabkan perubahan total hitung ulang manual.

### Pemeriksaan titik acuan dan kelas kendaraan

Pemeriksaan memakai frame asli, poligon yang tercantum pada konfigurasi, dan kotak deteksi YOLO11s dari uji Windows. Titik pusat kotak diuji pada kotak yang sama untuk melihat pengaruh perubahan aturan. Angka berikut adalah hasil dua penerapan aturan geometris pada keluaran AI.

| Snapshot | Titik tengah sisi bawah, aturan W07 | Titik pusat kotak, simulasi |
|---|---|---|
| B · Pingit | 7 mobil, 3 motor, 1 truk = 11 | 5 mobil, 5 motor, 1 truk = 11 |
| C · Bugisan | 2 mobil, 15 motor, 1 truk = 18 | 2 mobil, 15 motor = 17 |

| Snapshot | Objek untuk dicocokkan pada frame asli | Hasil pemeriksaan |
|---|---|---|
| Pingit | Dua motor paling depan, pengendara helm kuning dan pengendara berbaju ungu | Pusat kedua kotak masuk ROI. Titik tengah sisi bawah kotaknya di luar sisi depan ROI, sehingga keduanya keluar dari hitungan W07. |
| Pingit | Becak di antara truk dan SUV gelap pada gambar | YOLO11s memberi label `car` dengan titik bawah di dalam ROI. Jenis kendaraan perlu diverifikasi saat mencocokkan angka mobil manual. |
| Bugisan | Motor terpotong di bagian bawah tengah dan bawah kanan | Titik tengah sisi bawah kedua kotak berada di luar ROI. |
| Bugisan | Motor terpotong di bagian bawah kiri, pengendara berbaju hitam | Titik kotak berada sekitar 0,96 piksel di dalam sisi bawah ROI. Motor ini masuk hitungan W07. |
| Bugisan | Motor pembawa dus di dekat batas miring kiri | Titik kotak sekitar 0,64 piksel di luar ROI dan keluar dari hitungan W07. |

Kasus di batas ROI dan kelas becak dicatat sebagai keterbatasan pembandingan jumlah pada snapshot ini. Penelusuran penyebab selisih pada objek tertentu memerlukan pencocokan anotasi dan kotak deteksi per kendaraan. [ROI Pingit](../../evidence/S04/roi-B.jpg) · [ROI Bugisan](../../evidence/S04/roi-C.jpg)

### Pemilihan kandidat

**YOLO11s dipilih untuk pengembangan S04.** Dengan acuan terbaru Pingit 12 dan Bugisan 23, jumlah galat absolut pada tiga snapshot adalah 13 kendaraan untuk YOLO11n dan 6 untuk YOLO11s. Hasil hitungan AI sama pada Linux dan laptop implementasi. Selisih YOLO11s pada snapshot Bugisan sebesar 21,74%. Penilaian target galat per kamera dilakukan dengan kumpulan frame uji independen.

## Waktu, memori, dan bukti visual

Pengukuran dilakukan pada Linux CPU AMD EPYC 9V74 dengan Python 3.12.16, Ultralytics 8.4.228, OpenCV 5.1.0, dan PyTorch 2.7.1+cpu. Empat inferensi dilakukan per frame. Tabel mencatat median tiga pengulangan terakhir per frame serta RSS maksimum proses untuk satu kandidat.

| Model | A | B | C | RSS puncak |
|---|---:|---:|---:|---:|
| YOLO11n | 96,69 ms | 95,71 ms | 92,04 ms | 479,06 MiB |
| YOLO11s | 211,48 ms | 213,13 ms | 223,88 ms | 609,23 MiB |

Inferensi pertama pada A tercatat 1.417,36 ms untuk YOLO11n dan 1.300,94 ms untuk YOLO11s. Angka tersebut berlaku untuk inferensi lokal pada CPU lingkungan pengembangan ini. Target tiga detik di proposal diukur dari pemicu sampai rencana diterima ESP32 dalam beban gabungan.

[Bukti hitungan, identitas frame, dan waktu](../../evidence/S04/perbandingan-manual.csv). Gambar hasil YOLO11s tersedia untuk [A](../../evidence/S04/deteksi-A.jpg), [B](../../evidence/S04/deteksi-B.jpg), dan [C](../../evidence/S04/deteksi-C.jpg). Gambar menampilkan ROI, titik bawah, dan kotak objek yang dihitung.

## Pengujian aturan pengukuran

Uji perangkat lunak memeriksa titik tepat pada batas ROI, titik di luar, kotak deteksi tidak sah, frame yang hilang, perubahan dimensi, kegagalan dekode, waktu sumber yang hilang, umur frame, dan kuota siklus. Hasil 12 pemeriksaan lulus, termasuk dekode OpenCV dari klip lokal. Nol kendaraan pada frame valid dicatat sebagai total 0. Frame yang gagal dibaca memiliki status tidak valid dan total `null`. [Catatan review W07](../../evidence/S04/README.md#minggu-7)

## W07-T04 di laptop implementasi

Paket `Tes_YOLO_W07_T04_Windows.zip` memuat ketiga gambar asli yang SHA-256 dan dimensinya sudah cocok dengan konfigurasi serta acuan manual.

Uji berhasil pada 6 Desember 2026 pukul 18.36 WIB pada CPU laptop Windows 11 dengan 16 prosesor logis, Python 3.14.3, Ultralytics 8.4.226, OpenCV 5.1.0, dan PyTorch 2.15.0+cpu. Enam keluaran diperiksa terhadap SHA-256 gambar dan bobot, versi ROI, konfigurasi, dan hitungan dari kotak deteksi. Kedua kandidat menghasilkan hitungan yang sama seperti pengujian Linux. Tabel memuat median tiga pengulangan terakhir dari empat inferensi per frame dan puncak memori fisik untuk seluruh proses model.

| Model | A | B | C | RAM puncak |
|---|---:|---:|---:|---:|
| YOLO11n | 57,30 ms | 57,18 ms | 55,68 ms | 469,26 MiB |
| YOLO11s | 141,94 ms | 142,43 ms | 146,82 ms | 600,57 MiB |

Inferensi pertama pada A tercatat 2.036,40 ms untuk YOLO11n dan 1.339,47 ms untuk YOLO11s. YOLO11s menggunakan RAM puncak sekitar 131 MiB lebih besar. Waktu pada tabel mengukur inferensi lokal. Pengujian waktu dari pemicu hingga rencana diterima ESP32 dilakukan dalam beban gabungan.

Pada fase C, satu deteksi motor YOLO11s memiliki titik tengah sisi bawah sekitar `(578.05, 591.17)`, berjarak 0,64 piksel di luar poligon sehingga dikeluarkan sesuai aturan ROI. Titik tepat pada batas ikut dihitung. Hitungan nol berlaku saat frame dan ROI valid serta tidak ada deteksi yang lolos penyaringan.

Hasil laptop berasal dari `hasil-w07-t04-20261206-183648-39c9b5.zip`, SHA-256 `a6369121ae71cb9fd80f0bba8d752af0c4aa729ef192762feaaad5dd1e3818ad`. Arsip sumber memuat enam gambar deteksi, hasil tiap frame, dan versi acuan pada saat uji. Tabel pembanding terkini memuat hitung ulang pengguna dan galat yang diperbarui. [CSV uji Windows](../../evidence/S04/perbandingan-manual-windows.csv) · [Spesifikasi lingkungan](../../evidence/S04/lingkungan-yolo-w07-windows.json) · [Tabel pembanding terkini](../../evidence/S04/perbandingan-manual.csv)
