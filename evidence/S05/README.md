# Sprint 05 — Indeks bukti Ikrom Safei

[Issue #34](https://github.com/Nicy24782057/KELOMPOK-10/issues/34) · Bukti diperiksa sampai [commit 8e9b6ed](https://github.com/Nicy24782057/KELOMPOK-10/commit/8e9b6ed301a43078c52d3116c9161b8f261884b2) pada 15 Desember 2026.

Menurut review PM terakhir, **W11-T03 dan W11-T05 layak Done**. W10-T05 dan W11-T09 masih memerlukan bukti dari satu sesi gabungan. Empat centang pada kartu menunjukkan progres yang dilaporkan. Keputusan penerimaan akhir tetap pada PM.

| Tugas | Hasil yang dapat diperiksa | Bukti utama |
|---|---|---|
| W10-T05 · Durasi hijau | ESP32 menerima 44 rencana dari replay. Video terpisah menunjukkan fase B statis sekitar 18 detik. | [Rekap 44 giliran](rekap-integrasi.csv) · [Log dan metode pengukuran](mqtt-pemicu-rencana.txt) |
| W11-T03 · Pencatatan | Kueri InfluxDB mencatat masing-masing 44 trigger, pengukuran, rencana dan ACK, serta 177 status. | [Log ESP32 bagian 3–4](uji-esp32-fisik.txt) · [Korelasi peristiwa](pemeriksaan-pencatatan.csv) · [Flow Node-RED](../../backend/node-red/flow.json) |
| W11-T05 · Persistensi | Data lama bertahan setelah restart. Kendali tetap berjalan saat pencatatan terganggu. Peristiwa selama gangguan dapat hilang. | [Skenario dan hasil](../../docs/pengujian/pencatatan-data.md) · [Baris W11-T05-01 hingga 04](pemeriksaan-pencatatan.csv) |
| W11-T09 · Dashboard | Node-RED, InfluxDB dan panel instansi menampilkan ID yang sama pada uji lokal dengan masukan contoh. | [Laporan dashboard](pemeriksaan-dashboard-lokal.md) · [Ekspor kueri dan respons](uji-dashboard-influxdb.json) |

## W10-T05 — Cara memeriksa fase B

1. Buka [penelusuran ESP32 fisik](penelusuran-esp32-fisik.csv). Pada sesi `boot-b518d1d15f54`, giliran 2, Pingit memakai ROI 36 m dan dua lajur. Rencana `plan-boot-b518d1d15f54-2` diterima dalam 424 ms dan dikunci. Saat hijau mulai pada 32.052 ms menurut jam ESP32, sisa waktu sama dengan rencana 18 detik. Waktu mulai kuning tidak tercatat untuk giliran ini.
2. Buka [video prototipe](integrasi-durasi.mp4) pada detik 40–59 atau lihat [enam cuplikan OLED](fase-B-statis.png). Hijau mulai pada 40,966 detik dan kuning pada 58,965 detik. OLED menunjukkan **STATIS**. [Tabel waktu A–B–C](durasi-statis-video.csv) memakai waktu video. Kesamaan angka 18 detik tidak menghubungkan video dengan giliran 2.
3. [Log serial](uji-esp32-fisik.txt) mencatat penggunaan statis tanpa kandidat sah sebelum WiFi tersambung. Penyebab mode statis di video belum dapat dipastikan. [Arsip 5c0df11](https://github.com/Nicy24782057/KELOMPOK-10/blob/5c0df11/evidence/S05/mqtt-pemicu-rencana.txt) memakai ROI Pingit 100 m sehingga durasi 30 detik di sana tidak digunakan untuk profil 36 m.

## W11-T09 — Cara memeriksa kamera A

| Pengujian | measurement_id | frame_id | Hasil |
|---|---|---|---|
| [YOLO Bintang](uji-media-rizky-w11-t10.json) | `ceb1fbb2b78e4cc388e25912e2e4a095` | `9c164f6bea984a94b3ed0a77defd7a57` | Frame tetap sama saat snapshot berubah. Layanan Node-RED dan InfluxDB tidak aktif pada uji ini. |
| [Layanan aktif, giliran 42](uji-dashboard-influxdb.json) | `uji-APPI-001` | `uji-APPI-005s` | Pesan contoh masuk langsung ke flow. Bandingkan bagian `influx.measurement`, `nodered` dan `django`. Hash snapshot baru berbeda dari hash frame resmi. |

[Uji pemutar APPI](pemeriksaan-dashboard-lokal.md) menggunakan klip asli. Akun petugas berhasil memutar, menjeda dan menggeser video. Permintaan MP4 tanpa sesi mendapat HTTP 401, nonpetugas 403 dan permintaan sebagian berkas oleh petugas 206.

## Kriteria awal bukti untuk keputusan akhir PM

Kriteria awal meminta satu sesi CCTV–YOLO–MQTT–ESP32 dengan Node-RED dan InfluxDB aktif, dengan ID sesi yang sama untuk ketiga pemeriksaan berikut. Nomor giliran dapat berbeda. Lihat bukti pelengkap di bawah untuk hasil yang sudah diambil dan sumber yang sekarang dipakai.

- [ ] **Pingit adaptif** — Cocokkan rencana, ACK dan penguncian. Lampirkan awal hijau dan awal kuning dari giliran yang sama, durasi aktual, serta posisi waktunya pada video.
- [ ] **Cadangan statis** — Tunjukkan satu giliran tanpa kandidat sah beserta alasan pada log dan tampilan perangkat.
- [ ] **APPI 2** — Cocokkan kedua ID hasil YOLO pada Node-RED, InfluxDB dan panel instansi. Simpan hasil sebelum dan sesudah snapshot publik diperbarui.

Catat keputusan PM dan tautan bukti sesi pada [kartu Sprint 05](https://github.com/Nicy24782057/KELOMPOK-10/issues/34) setelah pemeriksaan.

## Bukti pelengkap 21 Desember 2026

[Rekap tugas Rizky, Putu, Dhani, dan Ikrom](penyelesaian-pic-2026-12-21/README.md) merujuk ke bukti lama dan menambahkan penelusuran replay ESP32 fisik, foto OLED, pemeriksaan HTTPS, dan hasil percobaan HLS. Replay fisik mencatat putaran A–B–C–A, cadangan statis 30,001 detik dan pemulihan adaptif. Tim mengonfirmasi mode CCTV live pernah diuji. Hasil yang dilaporkan didominasi statis dengan beberapa giliran adaptif. Tim kemudian memakai MP4 lokal sebagai sumber YOLO dan mengonfirmasi kesesuaian lampu, OLED dan dashboard pada konfigurasi tersebut. Rekap memisahkan konfirmasi tim, bukti berkas yang bisa ditelusuri, dan syarat live yang masih tercantum pada kartu #32. Lengkapi pasangan ID APPI dari sesi MP4 yang tersedia bila diperlukan untuk review.
