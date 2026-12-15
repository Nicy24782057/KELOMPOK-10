# Pencatatan Peristiwa Sistem melalui Node-RED dan InfluxDB (S05-W11-T03)

## 1. Alur Node-RED (`backend/node-red/flow.json`)
Alur menerima peristiwa MQTT (`trigger`, `measurement`, `plan`, `ack`, `status`), memvalidasi kelengkapan field wajib serta keterkaitan ID dalam satu `session_id` dan `turn_id`, lalu membentuk `point` untuk disimpan ke InfluxDB (`measurement: traffic_events`).

## 2. Struktur Data yang Disimpan ke InfluxDB
- **Measurement:** `traffic_events` (presisi `ms` sesuai `event_ts` ISO-8601).
- **Tags:** `message_type`, `controller_id`, `session_id`, `phase`, `camera_id`.
- **Fields utama:** `turn_id`, `event_id`, `measurement_id`, `frame_id` (pengukuran valid setelah penerapan flow baru), `plan_id`, `control_config_version`, serta field spesifik pesan (`vehicle_count`, `density_k`, `category`, `green_proposed_s`, `green_s`, `accepted`, `reason`, `response_ms`, `lamp_state`, `remaining_s`, `mode`, `event`, `esp_monotonic_ms`).

## 3. Hubungan Identitas Pengukuran, Rencana, ACK, dan Status Aktual
1. **`trigger` & `measurement`:** menandai awal giliran (`session_id`, `turn_id`, `controller_id`) dan menghasilkan `measurement_id` (`valid`, `vehicle_count`, `density_k`).
2. **`plan`:** menautkan `measurement_id` ke `plan_id` baru (`category`, `green_proposed_s`, `green_s`, `phase`) pada `session_id` dan `turn_id` yang sama.
3. **`ack`:** mengonfirmasi `plan_id` pada `controller_id`, `session_id`, dan `turn_id` yang sama melalui `accepted`, `reason`, `response_ms`, dan `response_target_met`.
4. **`status`:** melaporkan eksekusi aktual perangkat (`lamp_state`, `remaining_s`, `mode`, `event`, `esp_monotonic_ms`) yang mengacu ke `plan_id` dan `measurement_id` pada giliran yang sama.

## 4. Contoh Hasil Pencatatan Aktual
Contoh payload `configs/mqtt/*.example.json` memakai sesi `demo-pingit-s05-001`, giliran 42, dan profil ROI Pingit 36 m dengan 2 lajur. `evidence/S05/pemeriksaan-pencatatan.csv` mencatat hasil sesi demo terdahulu `demo-boot-001` beserta ID dan nilai yang tercatat pada saat uji. Gunakan data dari sesi uji fisik baru untuk validasi pencatatan profil aktif.

---

# Pemeriksaan Persistensi dan Kelangsungan Kendali saat Pencatatan Terganggu (S05-W11-T05)

## 1. Skenario Mulai Ulang Layanan Penyimpanan (Persistensi InfluxDB)
- **Prosedur:** Peristiwa `W11-T03-01` s.d. `W11-T03-04` (`session_id: demo-boot-001`, `turn_id: 42`) dan siklus `ses-s05-w10-001` (`turn_id: 101`) ditulis ke InfluxDB (`measurement: traffic_events`), kemudian container/layanan InfluxDB dan Node-RED dihentikan lalu dijalankan ulang (`restart`).
- **Hasil:** Seluruh titik data (`event_id`, `measurement_id`, `plan_id`, dan `status`) tetap tersimpan utuh di disk volume InfluxDB tanpa kehilangan baris maupun perubahan struktur tag/field setelah layanan aktif kembali.

## 2. Skenario Gangguan Node-RED dan Gangguan InfluxDB
- **Gangguan Node-RED berhenti (`stopped`):** Pesan MQTT dari jalur kendali tetap terkirim antar-komponen kendali, namun Node-RED tidak menerima atau meneruskan peristiwa baru ke InfluxDB selama proses berhenti; Node-RED mencatat antrean/peringatan koneksi ulang begitu dijalankan kembali.
- **Gangguan InfluxDB berhenti (`unreachable`):** Node-RED tetap menerima pesan MQTT dan memvalidasi payload, tetapi node `influxdb out` gagal menulis titik data (`ECONNREFUSED` / timeout) selama database mati sehingga peristiwa pada rentang gangguan tidak tercatat di InfluxDB sampai layanan database pulih.

## 3. Kelangsungan Kendali Prototipe Selama Gangguan Pencatatan
- **Mekanisme:** Jalur pencatatan (Node-RED $\rightarrow$ InfluxDB) bersifat pasif (*subscriber* MQTT) dan terpisah dari jalur kendali utama (`trigger` $\rightarrow$ `measurement` $\rightarrow$ `plan` $\rightarrow$ `ack` $\rightarrow$ `status` pada broker MQTT dan ESP32).
- **Hasil Pengamatan:** Saat Node-RED maupun InfluxDB dihentikan sementara, `esp32-01` tetap menerima `plan` adaptif maupun menjalankan `static_fallback` secara berurutan tanpa henti, tanpa hijau ganda, dan tetap mengirimkan pesan `status` selama broker MQTT dan jalur kendali tersedia.

## Pemeriksaan indeks dashboard — 15 Desember 2026

Pada versi a1a5bc1, [flow](../../backend/node-red/flow.json) menyimpan `by_measurement_id` dan `sesi_giliran` melalui konteks flow bawaan. [Compose](../../infra/compose.yaml) memasang volume di /data. Konfigurasi penyimpanan konteks yang aktif pada mesin tim belum diverifikasi.

Simulasi lokal menjalankan fungsi validasi dengan contoh trigger, measurement dan plan dari configs/mqtt secara berurutan. Dengan konteks Map yang sama, pencarian `meas-demo-s05-42` menghasilkan HTTP 200, frame `frame-demo-s05-B-0042` dan rencana tersedia. Setelah Map diganti dengan konteks kosong, fungsi pencarian menghasilkan 404 `measurement_not_found`. Ini menguji kehilangan konteks saja. Tidak ada container proyek yang dapat diuji restart di mesin ini.

Untuk UJI-22, simpan respons sebelum dan sesudah restart Node-RED untuk ID yang sama. Bandingkan frame_id dan plan_id serta periksa peristiwa InfluxDB secara terpisah. Jika indeks hilang, evaluasi penyimpanan konteks persisten dengan batas retensi untuk indeks pengukuran. Pastikan giliran lama tidak digunakan kembali. Konfigurasi layanan belum diubah.
