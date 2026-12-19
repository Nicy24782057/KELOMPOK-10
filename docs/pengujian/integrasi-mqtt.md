# Integrasi MQTT — Kendali ESP32 dan OLED (S05)

| Identitas | Keterangan |
|---|---|
| Proyek | SmartTraffic — Kelompok 10 |
| Card | [S05] Kendali ESP32 dan OLED |
| PIC menurut card | Ahmad Ramdhani |
| Tanggal uji | 17 Desember 2026 (WIB) |
| Sprint 4 | Selesai menurut konfirmasi anggota tim |
| Sprint 5 | In progress — checkpoint pengujian fungsional |
| Kolaborasi Putu / Ikrom | Disebut pada card; pelaksanaan verifikasi bersama belum dikonfirmasi dalam bukti ini |

## 1. Tujuan dan lingkungan

Pengujian integrasi kendali pada prototipe meja ESP32 tiga fase dengan CCTV A/B/C, YOLO11s (RTX 2050), backend Windows, broker MQTT TLS pada VPS, OLED, dan pencatatan Node-RED/InfluxDB. Parameter kendali `s04-w09-t02-draft-v2` masih draft. Bukan sistem untuk operasi lalu lintas nyata.

Topik yang teramati: `traffic/esp32-01/trigger`, `measurement`, `plan`, `ack`, dan `status` (empat nama terakhir menggunakan prefiks yang sama). Target respons ACK 3.000 ms. Batas umur frame **dalam buffer** 1.000 ms; umur sejak perekaman kamera belum diketahui. Durasi statis yang teramati: A 27 s, B 18 s, C 12 s. Durasi adaptif kategori rendah: A 14 s, B 17 s, C 15 s.

Sumber bukti adalah keluaran backend Python yang dibagikan pengguna, foto perangkat fisik, dan hasil query InfluxDB. **Log backend MQTT bukan log serial ESP32.** Foto tidak ditautkan ke turn_id tertentu karena turn_id tidak terlihat pada foto. Source firmware aktif belum diperoleh untuk audit; laporan ini tidak mengubah firmware.

## 2. W10 — S05-W10-T03: Integrasikan pemicu dan penguncian rencana pada ESP32

| Kriteria card | Hasil yang teramati | Status |
|---|---|---|
| Sambungan MQTT firmware, status startup, pola topik dikonfirmasi bersama Putu dan Ikrom | Broker menerima ESP32 dengan TLS; backend menerima status dan trigger. Status startup spesifik dan konfirmasi bersama belum didokumentasikan. | Sebagian |
| Trigger giliran berikutnya ketika hijau tersisa 1 s | Trigger diterima dan menghasilkan plan untuk giliran berikutnya, misalnya 441. Waktu tepat 1 s belum dibuktikan pada serial atau source firmware. | Sebagian |
| Terima kandidat, kunci sebelum merah bersama | `accepted_candidate`, `turn_locked`, `all_red_started` dan `green_started` teramati; urutan kandidat dan pelaksanaan terkonfirmasi pada log 441. | Teramati |
| Penolakan plan baru setelah penguncian | ACK `accepted=False reason=turn_mismatch` pada 429 terjadi setelah `green_started` pada log backend; bukan uji khusus plan setelah lock. | Belum diuji khusus |
| Pesan duplikat tidak mengubah hijau aktif/timer | `status_duplikat` dan `duplikat_gagal` terlihat di backend, bukan bukti timer ESP32 tetap berjalan setelah plan duplikat. | Belum diuji khusus |
| Hasil kode di `firmware/esp32/` | Firmware sudah berjalan pada alat, tetapi isi source aktual dan kesesuaian repository belum diperiksa. | Perlu verifikasi |

Contoh giliran 441 (fase C): trigger diproses 01:16:40.808, plan dibuat 01:16:41.421, ACK diterima 01:16:42.559 (`response_ms=988`), status giliran sebelumnya `turn_locked` 01:16:45.039 dan `all_red_started` 01:16:45.114; `green_started` untuk 441 pada 01:16:49.137 dengan plan yang sama dan sisa 15 s. Ini merupakan waktu penerimaan log backend, bukan timestamp internal firmware.

**Rekomendasi checklist utama T03: tetap belum dicentang.**

## 3. W10 — S05-W10-T04: Integrasikan durasi statis cadangan dan pemulihan adaptif

### 3.1 Putaran A–B–C–A teramati

Session ID: `boot-ee13583fbe84`. Semua baris berikut memiliki ACK `accepted=True`, `reason=accepted_candidate`, dan status `green_started mode=adaptive` dengan plan_id yang sama. Durasi di tabel adalah nilai `sisa` pada status awal hijau yang dilaporkan ESP32, bukan pengukuran independen lama nyala LED.

| Turn ID | Fase | Plan ID | ACK (ms) | Waktu green_started WIB | Durasi dilaporkan (s) |
|---:|---|---|---:|---|---:|
| 472 | A | `plan-boot-ee13583fbe84-472` | 1596 | 01:29:06.880 | 14 |
| 473 | B | `plan-boot-ee13583fbe84-473` | 1785 | 01:29:27.804 | 17 |
| 474 | C | `plan-boot-ee13583fbe84-474` | 1887 | 01:29:52.091 | 15 |
| 475 | A | `plan-boot-ee13583fbe84-475` | 803 | 01:30:14.097 | 14 |

Bukti: [cuplikan log backend putaran 472–475](../../evidence/S05/checkpoint-20261217/log-backend-putaran-472-475.txt).

### 3.2 Cadangan dan pemulihan

Sesi yang sama, berdasarkan log setelah gangguan jaringan. Tanda — berarti tidak ada plan atau ACK untuk giliran tersebut pada cuplikan, bukan ACK ditolak.

| Turn ID | Fase | Kondisi | Plan ID | ACK (ms) | Green started WIB | Mode / durasi dilaporkan |
|---:|---|---|---|---:|---|---|
| 663 | C | frame_stale | — | — | 02:50:26.498 | static / 12 s |
| 664 | A | plan valid | `plan-boot-ee13583fbe84-664` | 985 | 02:50:45.005 | adaptive / 14 s |
| 665 | B | frame_stale | — | — | 02:51:06.217 | static / 18 s |
| 666 | C | frame_stale | — | — | 02:51:31.406 | static / 12 s |
| 667 | A | plan valid | `plan-boot-ee13583fbe84-667` | 1075 | 02:51:50.297 | adaptive / 14 s |
| 668 | B | frame_stale | — | — | 02:52:11.609 | static / 18 s |
| 669 | C | frame_stale | — | — | 02:52:36.778 | static / 12 s |
| 670 | A | frame_stale | — | — | 02:52:55.857 | static / 27 s |
| 671 | B | frame_stale | — | — | 02:53:29.209 | static / 18 s |

Bukti: [log backend pemulihan](../../evidence/S05/checkpoint-20261217/log-backend-pemulihan-663-671.txt). Kedua ACK adaptif berstatus `accepted=True reason=accepted_candidate`. Hasil menunjukkan fallback dan pemulihan pada giliran yang memenuhi syarat; fallback bukan kegagalan firmware ketika data kamera invalid.

| Kriteria card | Status |
|---|---|
| Durasi statis lokal saat tidak ada kandidat sah | Teramati pada seluruh fase |
| Pulihkan adaptif pada giliran berikutnya yang memenuhi syarat | Teramati (663→664, 666→667) |
| ACK dan status pelaksanaan dapat ditelusuri | Teramati dengan plan_id yang sama |
| Putaran A–B–C–A dan kondisi cadangan pada perangkat fisik | Teramati melalui MQTT; foto perangkat mendukung |
| Log serial fisik, durasi yang benar-benar dijalankan, verifikasi bersama Putu | Belum tersedia; perlu dilengkapi |
| Dokumen `docs/pengujian/integrasi-mqtt.md` | Tersedia dalam revisi ini, belum verifikasi bersama |
| Source firmware di `firmware/esp32/` | Belum diperiksa |

**Rekomendasi checklist utama T04: fungsi lulus pada pengamatan MQTT, tetap belum dicentang sampai log serial, pemeriksaan durasi aktual, dan verifikasi bersama selesai.**

## 4. W11 — S05-W11-T01: Sinkronkan OLED dengan keadaan perangkat

![OLED fase B aktual](../../evidence/S05/oled-status.jpg)

Foto asli dari pengguna, 17 Desember 2026; dikonversi WebP ke JPEG tanpa rekayasa isi. Fase B hijau, sisa 3 detik, mode adaptif, `n=1`, `k=14` (angka tampilan dibulatkan), kategori rendah, WiFi OK dan MQTT OK. Foto menunjukkan lampu B hijau dan A/C merah. Sisa waktu adalah countdown saat foto diambil, bukan durasi plan penuh.

| Kriteria card | Status |
|---|---|
| Fase, keadaan lampu, sisa waktu | Terlihat pada foto A/B/C |
| Hitungan kendaraan, kepadatan, kategori, mode aktual | Terlihat pada foto OLED |
| Penanda saat data gagal atau belum tersedia | Pengguna sebelumnya melaporkan tulisan `Data tidak ditemukan`; foto khusus kondisi itu belum tersedia |
| Label adaptif/statis cadangan sesuai keadaan aktual | Adaptif terlihat pada foto; status statis terkonfirmasi via MQTT, foto OLED statis belum tersedia dalam paket ini |
| Cocokkan OLED, lampu, status perangkat, ambil foto | Foto A/B hijau dan C kuning mendukung; pencocokan turn_id dengan log dan kondisi statis belum terdokumentasi |
| `evidence/S05/oled-status.jpg` | Tersedia |
| `firmware/esp32/` | Source aktual perlu diperiksa sebelum penutupan |

Foto pendukung asli: [A](../../evidence/S05/checkpoint-20261217/oled-fase-A.webp), [B](../../evidence/S05/checkpoint-20261217/oled-fase-B.webp), [C](../../evidence/S05/checkpoint-20261217/oled-fase-C.webp). Foto C diambil saat lampu kuning, bukan bukti foto hijau fase C.

**Rekomendasi checklist utama T01: bukti foto wajib sudah tersedia; secara fungsional mendekati selesai. Centang setelah PIC memeriksa source aktual serta memastikan penanda data gagal dan label statis sesuai kondisi fisik.**

## 5. Ringkasan dan tindak lanjut card

- [ ] S05-W10-T03 — Verifikasi source, trigger tepat satu detik, penolakan kandidat setelah lock dan plan duplikat tanpa reset timer.
- [ ] S05-W10-T04 — Lengkapi log serial asli A–B–C–A dan fallback, durasi aktual, serta verifikasi bersama Putu.
- [ ] S05-W11-T01 — Verifikasi firmware OLED, penanda gagal dan mode statis pada alat; bukti foto wajib sudah disiapkan.

Tindak lanjut tersebut belum dilakukan dalam checkpoint ini. Jangan mengisi log serial buatan atau menyatakan pengujian yang belum berlangsung sebagai lulus. Perubahan `frame_stale`, reconnect CCTV dan otomatisasi startup adalah pekerjaan integrasi terpisah; fallback aman pada prototipe tetap dipertahankan.

## 6. Rujukan artefak

- [Checkpoint integrasi umum](../operasional/s05-checkpoint-20261217/CHECKPOINT-SPRINT-5.md).
- [CSV 22 plan adaptif terkonfirmasi](../../evidence/S05/checkpoint-20261217/plan-adaptif-terkonfirmasi.csv) — rekap dari log backend yang dibagikan, bukan seluruh sampel pengujian.
- [CSV 15 pengukuran InfluxDB](../../evidence/S05/checkpoint-20261217/influxdb-15-measurement-terakhir.csv) — satu valid dan 14 invalid; nilai 0 pada data invalid bukan bukti jalan kosong.
- Lokasi source yang diminta card: `firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino`. File ini harus diambil dari repo/laptop pemilik, bukan direkonstruksi dari log.
