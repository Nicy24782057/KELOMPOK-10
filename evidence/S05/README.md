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

---

# Review PM Sprint 05 — Nicy Putra Pratama

| Identitas | Keterangan |
|---|---|
| Tim | KELOMPOK-10 — Pantau Simpang |
| PIC review | Nicy Putra Pratama |
| Kartu | [Issue #23 — Review mingguan Sprint 05](https://github.com/Nicy24782057/KELOMPOK-10/issues/23) |
| Tanggal review akhir | 21 Desember 2026 |
| Lingkup | W10-T06, W11-T06 dan konfirmasi W11-T08 |
| Acuan review | `main` hingga [`5e33556`](https://github.com/Nicy24782057/KELOMPOK-10/commit/5e335560d4b99d9ee24c8a47c92340550ea8da2f) serta branch `dhani/s05-s06-integrasi` hingga [`bb87285`](https://github.com/Nicy24782057/KELOMPOK-10/commit/bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8) |

Bagian indeks di atas dipertahankan sebagai riwayat peninjauan sebelumnya. Bagian berikut mencatat hasil review akhir berdasarkan bukti yang sudah dipublikasikan hingga tanggal review, termasuk bukti pelengkap dari pengujian 20–21 Desember; bukan klaim bahwa semua sesi tersebut berlangsung pada minggu 10 atau 11. Penerimaan tugas berlaku untuk integrasi prototipe Sprint 5, bukan penetapan hasil resmi evaluasi Sprint 6.

## Minggu 10 — Review integrasi AI, backend, MQTT, dan ESP32 (S05-W10-T06)

### Hasil review per PIC

| PIC / tugas | Hasil yang diterima | Bukti dan commit |
|---|---|---|
| Bintang (Rizky) — W10-T01 | Antarmuka pengukuran menghasilkan metadata, identitas kamera, versi ROI dan status validitas. ROI B/Pingit 36 m dan dua lajur telah selaras dengan pengukuran fisik replay. | [Keluaran AI](keluaran-ai.json), [profil kamera](../../configs/cameras.s05-integrasi.json), [revisi ROI dan umur frame](revisi-roi-dan-umur-frame-rizky.md), [commit pelaporan pelengkap `5e33556`](https://github.com/Nicy24782057/KELOMPOK-10/commit/5e335560d4b99d9ee24c8a47c92340550ea8da2f) |
| Putu — W10-T02 | Backend menghasilkan rencana dari pengukuran sesuai identitas sesi/giliran dan menerbitkannya melalui MQTT. Bukti fisik replay menunjukkan rencana diterima, dikunci, dan dijalankan. | [Log integrasi](uji-backend-mqtt.txt), [panduan integrasi MQTT](../../docs/pengujian/integrasi-mqtt.md), [jejak replay fisik](penyelesaian-pic-2026-12-21/jejak-replay-esp32.csv) |
| Dhani — W10-T03, W10-T04 | ESP32 menerima dan mengunci rencana sah; durasi aktual mengikuti rencana. Fallback dan pemulihan adaptif tercatat dalam satu sesi. Firmware dan konfigurasi V4 sudah tersedia di branch Dhani. | [Jejak replay fisik](penyelesaian-pic-2026-12-21/jejak-replay-esp32.csv), [commit V4 `30e82cb`](https://github.com/Nicy24782057/KELOMPOK-10/commit/30e82cbf7f950247657db5a6b5343e6d99653f93), [PR #51](https://github.com/Nicy24782057/KELOMPOK-10/pull/51) |
| Ikrom — W10-T05 | Durasi hijau aktual dapat ditelusuri dari awal hijau sampai awal kuning pada jejak ESP32, termasuk Pingit adaptif dan fallback statis. | [Jejak replay fisik](penyelesaian-pic-2026-12-21/jejak-replay-esp32.csv), [video fase B](W10-T05-durasi-hijau-B-Pingit-Ikrom-Safei.mp4), [commit pelaporan terdahulu `8e9b6ed`](https://github.com/Nicy24782057/KELOMPOK-10/commit/8e9b6ed301a43078c52d3116c9161b8f261884b2) |

### Penelusuran satu putaran fisik dan fallback

Sumber: [jejak replay fisik](penyelesaian-pic-2026-12-21/jejak-replay-esp32.csv), run `w12-20261220T161734Z`, controller `esp32-01`, sesi `boot-22b02129cedf`, konfigurasi kendali yang dilaporkan `s05-replay-draft-v4`. Sumber YOLO berupa rekaman MP4 lokal.

| Giliran | Fase | Mode | Rencana hijau (s) | Hijau aktual (s) | Hasil |
|---:|---|---|---:|---:|---|
| 5 | B | Statis | — | 30,001 | Trigger ditolak: `session_unknown`; cadangan berjalan |
| 6 | C | Adaptif | 8 | 8,001 | Pemulihan adaptif setelah giliran statis |
| 7 | A | Adaptif | 14 | 14,001 | ACK diterima; rencana terkunci |
| 8 | B | Adaptif | 8 | 8,001 | ACK diterima; rencana terkunci |
| 9 | C | Adaptif | 15 | 15,001 | ACK diterima; rencana terkunci |
| 10 | A | Adaptif | 8 | 8,001 | ACK diterima; putaran A–B–C–A lengkap |

**Contoh kecocokan Pingit (B), turn_id 8:**

- `measurement_id`: `e1660c8ae8214bc6849af134f5a34545`; `frame_id`: `cb7555578fed4966883d5a3d168b434f`.
- Pengukuran valid, 5 kendaraan, ROI 36 m / 2 lajur; kategori singkat.
- `plan_id`: `plan-boot-22b02129cedf-8`; rencana = 8 detik; versi parameter `s05-replay-draft-v4-B`.
- ACK: `accepted_candidate` dalam 1.436 ms; rencana terkunci dan ID rencana aktual sama.
- Waktu hijau mulai = 225.141 ms; waktu kuning mulai = 233.142 ms menurut jam ESP32. Selisih 8.001 ms (8,001 detik), atau 1 ms dari durasi rencana. Posisi dalam video tidak dinyatakan sebagai terverifikasi jika nomor giliran tidak terlihat.

**Temuan dan keputusan W10:** fungsi pengukuran, pemilihan rencana, penguncian, durasi aktual, fallback dan pemulihan telah didemonstrasikan dalam bukti replay fisik. Penggunaan MP4 diterima sebagai sumber utama pengujian prototipe sesuai perubahan arahan pembimbing; uji HLS/live yang sebelumnya dilakukan tetap menjadi riwayat, bukan persyaratan ulang penutupan Sprint 5. Arsip live belum menunjukkan secara lengkap putaran adaptif A–B–C–A yang sama. Konfigurasi V4 adalah konfigurasi uji prototipe, bukan parameter final untuk lampu jalan sebenarnya. Rujukan pelaporan review W10: [rekap pelaksana `5e33556`](https://github.com/Nicy24782057/KELOMPOK-10/commit/5e335560d4b99d9ee24c8a47c92340550ea8da2f) dan [perbaikan V4 `30e82cb`](https://github.com/Nicy24782057/KELOMPOK-10/commit/30e82cbf7f950247657db5a6b5343e6d99653f93).

**Rekomendasi S05-W10-T06: Done setelah PM mengesahkan dan melakukan commit laporan review ini.**

## Minggu 11 — Review OLED, pencatatan dan dashboard (S05-W11-T06)

| PIC / tugas | Hasil penerimaan | Bukti dan commit |
|---|---|---|
| Bintang (Rizky) — W11-T10 | Snapshot dan frame pengukuran resmi dipisahkan. Uji media membuktikan ID frame resmi tetap ketika snapshot diperbarui. | [Uji media](uji-media-rizky-w11-t10.json), [rekap pelengkap `5e33556`](https://github.com/Nicy24782057/KELOMPOK-10/commit/5e335560d4b99d9ee24c8a47c92340550ea8da2f) |
| Putu — W11-T02, W11-T04, W11-T07 | Metadata MQTT, penelusuran ACK/status, ACL, persistensi volume, API Django dan autentikasi petugas tersedia beserta hasil uji awal. | [Log ESP32](uji-esp32-fisik.txt), [uji ACL](pemeriksaan-acl-mqtt.txt), [persistensi](pemeriksaan-persistensi-layanan.txt), [panduan API](../../docs/operasional/dashboard-lokal.md), [commit pelaporan `5e33556`](https://github.com/Nicy24782057/KELOMPOK-10/commit/5e335560d4b99d9ee24c8a47c92340550ea8da2f) |
| Ikrom — W11-T03, W11-T05, W11-T09 | Flow Node-RED dan InfluxDB mencatat peristiwa; data lama bertahan setelah restart; kontrol tetap berjalan ketika pencatatan terganggu. Uji dashboard lokal dengan data contoh dan MP4 asli tercatat. Perbaikan measurement invalid sudah tersedia. | [Pencatatan](pemeriksaan-pencatatan.csv), [pengujian persistensi](../../docs/pengujian/pencatatan-data.md), [uji dashboard](pemeriksaan-dashboard-lokal.md), [perbaikan `f28ab56`](https://github.com/Nicy24782057/KELOMPOK-10/commit/f28ab56bb094e1d57c14c9364f012479adec4842) |
| Dhani — W11-T01 | Bukti OLED fisik menunjukkan mode, fase, sisa hijau dan kondisi koneksi. Fallback statis didukung jejak replay. Tim melaporkan lampu, OLED dan dashboard dalam mode MP4 sesuai. | [Foto OLED](oled-status.jpg), [bukti OLED statis](fase-B-statis.png), [commit sinkronisasi bukti `bb87285`](https://github.com/Nicy24782057/KELOMPOK-10/commit/bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8) |
| Nicy — W11-T08 | Dashboard Vue 3 untuk pengguna umum dan petugas telah tersedia. Bukti antarmuka dan demonstrasi lokal tercatat; checklist W11-T08 pada issue #23 telah dicentang sebelum review ini. | [Frontend](../../frontend/), [bukti publik](dashboard-t08-publik.png), [bukti pemantauan](dashboard-t08-pemantauan.png), [bukti API Django](dashboard-t08-django.png), [pemeriksaan dashboard lokal](pemeriksaan-dashboard-lokal.md) |

### Hasil pencatatan dan pemeriksaan dashboard

- Rekap pengujian terdahulu mencatat 44 trigger, 44 measurement, 44 plan, 44 ACK dan 177 status di InfluxDB. Angka ini adalah sesi terdahulu, tidak dicampur dengan rekap V4 berisi 12 giliran. Uji gangguan membuktikan kendali tetap berjalan dan data lama bertahan; peristiwa selama gangguan dapat hilang.
- Perbaikan [UJI-21](../S06/uji21-mqtt-20261221T112600Z-fc1c3e04) memisahkan hasil ukur valid nol kendaraan dari hasil ukur gagal; pengukuran invalid tidak dianggap jalan kosong.
- Pada uji lokal, API Node-RED–Django dan InfluxDB menampilkan pasangan ID contoh yang cocok; uji media YOLO terpisah membuktikan snapshot dan frame resmi berbeda. Rekaman CCTV A asli berhasil diputar, dijeda dan digeser dengan akun petugas. Akses MP4 tanpa sesi ditolak 401 dan nonpetugas 403; range berkas untuk petugas berhasil 206.
- [Pemeriksaan HTTP publik](penyelesaian-pic-2026-12-21/cek-http-publik.json) mencatat snapshot JPEG A–C merespons 200 dan API petugas tanpa sesi merespons 401. Ini pelengkap uji lokal, bukan bukti seluruh pengujian HTTPS Sprint 6 selesai.
- Foto OLED memperlihatkan fase dan penghitung sisa hijau; nomor giliran tidak terlihat. Foto tidak diklaim berasal dari turn_id 8. Bukti jejak ESP32 dan uji dashboard diterima menurut lingkup fungsional masing-masing.
- Pasangan ID dari pengukuran YOLO MP4 aktual yang sama pada Node-RED, InfluxDB, Django dan OLED/ESP32 belum dibuktikan secara lengkap dalam arsip review ini. Pemeriksaan tersebut menjadi tindak lanjut wajib sebelum pengambilan data gabungan resmi, bukan pengulangan implementasi Sprint 5.

**Rekomendasi S05-W11-T06: Done setelah PM mengesahkan dan melakukan commit laporan review ini.** W11-T08 tetap diterima berdasarkan bukti yang telah tersedia. Rujukan commit pelaporan W11: [`f28ab56`](https://github.com/Nicy24782057/KELOMPOK-10/commit/f28ab56bb094e1d57c14c9364f012479adec4842), [`5e33556`](https://github.com/Nicy24782057/KELOMPOK-10/commit/5e335560d4b99d9ee24c8a47c92340550ea8da2f), dan [`bb87285`](https://github.com/Nicy24782057/KELOMPOK-10/commit/bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8).

## Review PM — Keputusan penutupan dan kesiapan W12

### Penerimaan lingkup Sprint 5

| PIC | Kartu | Tugas yang direkomendasikan Done |
|---|---|---|
| Bintang (Rizky) | [#33](https://github.com/Nicy24782057/KELOMPOK-10/issues/33) | W10-T01, W11-T10 |
| Putu | [#32](https://github.com/Nicy24782057/KELOMPOK-10/issues/32) | W10-T02, W11-T02, W11-T04, W11-T07 |
| Ikrom | [#34](https://github.com/Nicy24782057/KELOMPOK-10/issues/34) | W10-T05, W11-T03, W11-T05, W11-T09 |
| Dhani | [#35](https://github.com/Nicy24782057/KELOMPOK-10/issues/35) | W10-T03, W10-T04, W11-T01 |
| Nicy | [#23](https://github.com/Nicy24782057/KELOMPOK-10/issues/23) | W10-T06, W11-T06 setelah pengesahan review; W11-T08 telah dicentang |

Hasil review merekomendasikan penerimaan fungsional seluruh PIC pada Sprint 5 dengan catatan terdokumentasi. Branch `dhani/s05-s06-integrasi` berisi kode V4 dengan trigger 5 detik dan fallback 30 detik untuk A, B, C serta [commit sinkronisasi `bb87285`](https://github.com/Nicy24782057/KELOMPOK-10/commit/bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8). [PR #51](https://github.com/Nicy24782057/KELOMPOK-10/pull/51) berstatus terbuka; [perbandingan branch](https://github.com/Nicy24782057/KELOMPOK-10/compare/main...dhani/s05-s06-integrasi) menunjukkan dapat digabung otomatis ketika diperiksa. Konsolidasi kode boleh ditunda sesuai pembagian kerja tim, dengan versi branch/commit tetap menjadi acuan. Status Done bukan pernyataan bahwa PR telah di-merge, seluruh perubahan sudah masuk main, atau server VPS sudah menggunakan versi tersebut. Jangan mengubah VPS atau melakukan pull hanya untuk penutupan administratif ini.

### Kesiapan W12 dan tindak lanjut

**Keputusan kesiapan:** persiapan Sprint 6/W12 dapat dilanjutkan. Sebelum pengambilan atau penerimaan data resmi pengujian gabungan, lakukan satu pemeriksaan singkat pada lingkungan dan konfigurasi yang benar-benar digunakan; catat hasilnya. Bukti W12 terdahulu dipakai sebagai bukti pelengkap/pemeriksaan awal, bukan otomatis seluruhnya data resmi.

| Tindak lanjut | PIC | Kapan / kriteria selesai |
|---|---|---|
| Catat commit/versi firmware terpasang, konfigurasi kendali V4, profil ROI, model AI dan sumber MP4; jalankan uji singkat setelah sinkronisasi. | Dhani, Putu, Bintang | Sebelum data resmi W12; satu putaran A–B–C–A dan fallback sesuai konfigurasi uji. |
| Telusuri satu giliran APPI dari sesi MP4 aktual dan cocokkan `session_id`, `turn_id`, `measurement_id`, `frame_id`, `plan_id` pada jejak ESP32, InfluxDB, Node-RED dan Django; cek OLED dan frame resmi ketika snapshot berubah. | Ikrom, Putu, Bintang, Dhani | Pada pemeriksaan awal W12; gunakan arsip aktual jika tersedia, jangan memakai ID fixture sebagai data resmi. |
| Periksa akses dua halaman dashboard, login petugas, rekaman MP4 dan media yang diizinkan; catat status layanan yang benar-benar aktif. | Nicy, Putu, Ikrom | Pemeriksaan awal W12, sebelum pengukuran gabungan. |
| Konsolidasikan branch Dhani ke main pada waktu yang disepakati, pertahankan pekerjaan PIC lain, lalu cocokkan dengan versi server. Selaraskan deskripsi tugas lama yang masih menyebut live atau trigger 1 detik dengan keputusan MP4 dan konfigurasi yang disepakati. | Nicy, Dhani | Saat konsolidasi; tidak wajib melakukan pull/deploy VPS sekarang. |

Pengujian resmi Sprint 6, validasi/freeze parameter, hasil evaluasi akurasi dan cakupan layanan tidak dinyatakan selesai di laporan ini.

### Pelaporan commit PM

Laporan W10 dan W11 berada dalam berkas yang sama sesuai issue #23. URL commit pelaporan PM untuk kedua bagian baru dicatat pada komentar issue #23 setelah berkas ini di-commit dan di-push oleh Nicy (hash commit belum tersedia sebelum publikasi). Tautan commit pelaporan anggota telah dicantumkan pada tiap bagian review.

**Status review:** siap disahkan oleh PM. Setelah Nicy meninjau, menyetujui, dan memublikasikan laporan ini, centang W10-T06 dan W11-T06 pada kartu #23 serta alihkan status kartu ke Done. 
