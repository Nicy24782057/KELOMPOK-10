# Integrasi backend–ESP32 melalui MQTT (S05-W10-T02)

| Identitas | Nilai |
|---|---|
| Tim / sprint / minggu | KELOMPOK-10 / S05 / 10 |
| Tugas / PIC | S05-W10-T02, S05-W11-T02 (penelusuran backend) / Putu Radit Ardika, bersama Ramdhani (sisi ESP32) |
| Versi / tanggal | 0.4 / 10 Desember 2026 (pencatatan status ESP32 dan penelusuran per giliran, `--log-file`) |
| Status | Backend dan uji lokal selesai. Uji ESP32 fisik dengan replay dilakukan 10 Desember 2026. Integrasi dengan broker server target baru belum diverifikasi |
| Acuan | `docs/operasional/konfigurasi-backend-dan-mqtt.md` (kontrak schema 1.0), `configs/control.json`, `ai/pengukuran.py` |
| Bukti | `evidence/S05/uji-backend-mqtt.txt` |

## 1. Yang dikerjakan

Kode ada di `backend/kendali/`. Alurnya mengikuti kontrak Bagian 5:

1. Menerima `trigger`, `status`, dan `ack` dari ESP32 (QoS 1, retain false).
2. Memvalidasi amplop dan isi pesan: schema, `example_only`, kecocokan controller dengan topik, sesi, giliran (`turn_id = current_turn_id + 1`), fase penerus A→B→C→A, `control_config_version`, angka finite, dan umur trigger.
3. Menerapkan kunci deduplikasi `(controller_id, session_id, turn_id)` dan menyimpannya secara persisten ke `data/outputs/backend/giliran.jsonl`, yang tidak ikut di-commit.
4. Mengambil **satu** pengukuran dari `ai.pengukuran.PengukuranAI.ukur(phase=next_phase)`.
5. Memeriksa hasil AI terhadap konfigurasi yang dibekukan: kamera, `config_version`, panjang/lajur ROI, jumlah per kelas, dan `k = 1000·n/(L·lajur)`.
6. Menentukan kategori dan durasi dengan `backend/aturan_durasi.py` (parameter dari S04-W09-T03).
7. Menyimpan hasil, menerbitkan `plan`, lalu menerbitkan salinan `measurement` untuk pencatatan Node-RED.

| Berkas | Isi |
|---|---|
| `backend/kendali/kontrak.py` | Validasi pesan, pola topik, format waktu/JSON |
| `backend/kendali/koordinator.py` | Sesi, giliran, deduplikasi, cache persisten, pembentukan `measurement`/`plan` |
| `backend/kendali/penyedia.py` | Penyedia AI (CCTV + YOLO) dan penyedia replay berkas |
| `backend/kendali/mqtt_klien.py` | Adapter paho-mqtt 2.x: TLS, autentikasi, worker pemrosesan |
| `backend/kendali/__main__.py` | CLI backend |
| `backend/kendali/simulasi_esp32.py` | Simulator sisi ESP32 untuk uji tanpa perangkat |
| `backend/kendali/tests/test_koordinator.py` | 32 uji offline |
| `configs/mqtt/backend.json` | Konfigurasi backend tanpa rahasia: topik, path, nama variabel lingkungan |
| `configs/mqtt/pengukuran-replay.example.json` | Pengukuran sintetis A/B/C untuk mode replay |
| `configs/mqtt/dashboard-giliran.example.json` | Contoh data satu giliran untuk API dashboard W11 |

### Keputusan implementasi

| Topik | Keputusan | Alasan |
|---|---|---|
| Parameter draft | Backend **tidak mau jalan** bila `control.json` belum `validated_frozen`, kecuali dengan `--izinkan-parameter-draft` | Kontrak §7: parameter belum tervalidasi menghentikan plan adaptif. Flag ini hanya untuk uji integrasi |
| Sesi | Sesi aktif hanya dipelajari dari pesan `status` ESP32. Sesi yang tergantikan oleh boot baru ditutup permanen. Trigger sebelum ada status ditolak dengan `session_unknown` | Kontrak §3: tunggu status; ESP32 tetap statis |
| Deduplikasi | Trigger yang sama saat diproses diabaikan. Trigger yang sama setelah selesai memicu pengiriman ulang plan **identik** (event_id dan event_ts sama). Giliran sama dengan isi berbeda ditolak dengan `trigger_conflict`. Giliran lampau ditolak dengan `turn_outdated` | Kontrak §5 tabel kondisi |
| Restart | Cache JSONL dibaca ulang. Giliran yang masih `processing` saat proses mati ditandai `tidak_pasti` dan tidak diproses ulang | Kontrak §5: jangan membuat rencana berbeda setelah restart |
| Baris terakhir cache terpotong | Saat start, berkas dipotong kembali ke akhir catatan valid terakhir **sebelum** ada penulisan. Potongan rusak disalin ke `giliran.jsonl.terpotong-<waktu>`. JSON utuh yang belum sempat diberi newline dipertahankan dan diberi newline. Kerusakan di tengah berkas menghentikan start (`CacheRusak`) dan tidak dihapus otomatis | Tanpa ini, catatan baru menyambung ke potongan rusak: catatan itu hilang diam-diam pada restart berikutnya, lalu backend gagal start setelah ada catatan lain |
| Urutan field cache | Catatan disimpan dengan urutan field asli (tanpa `sort_keys`) | Plan yang dikirim ulang setelah restart harus identik per byte, bukan hanya setara isinya |
| Umur trigger | Ditolak (`trigger_stale`) bila `server_terima − event_ts > (trigger_remaining_s + yellow_s)·1000 = 4000 ms`. Pemeriksaan ini dilewati bila `event_ts` null | Setelah lock, plan tidak bisa dipakai. Pemeriksaan ini bergantung pada jam ESP32 (NTP) |
| Sesi MQTT | `clean_session=true` | Trigger yang tertahan di broker saat backend mati pasti sudah melewati lock |
| ID | `plan_id = plan-{session_id}-{turn_id}`, `event_id = evt-{jenis}-{session_id}-{turn_id}` | Deterministik sehingga pengiriman ulang identik dan Node-RED dapat menyaring duplikat lewat event_id |
| Measurement gagal | Diterbitkan dengan `valid=false` dan `reason`; count/k/class_counts bernilai null; **tidak ada plan** | Kontrak §4.2–4.3: frame gagal tidak diberi nol |
| TLS | TLS wajib (verifikasi CA dan hostname). `--izinkan-tanpa-tls` hanya untuk uji lokal port 1883 | Kontrak §8 |

## 2. Cara menjalankan

Semua perintah dijalankan dari root repositori. Di Windows gunakan `py -3`; di Ubuntu gunakan `python3`.

```bash
pip install paho-mqtt            # ditambah requirements AI bila memakai CCTV/YOLO
cp .env.example .env             # isi MQTT_HOST, MQTT_PASSWORD, MQTT_CA_FILE, YOLO_*, CCTV_*_SOURCE

# 1) Periksa konfigurasi tanpa konek ke broker
py -m backend.kendali --periksa --izinkan-parameter-draft

# 2) Uji offline
py -m unittest backend.kendali.tests.test_koordinator backend.kendali.tests.test_penelusuran -v

# 3a) Jalankan backend dengan CCTV + YOLO
py -m backend.kendali --env-file .env --izinkan-parameter-draft

# 3b) Atau dengan pengukuran replay (tanpa CCTV/YOLO)
py -m backend.kendali --env-file .env --izinkan-parameter-draft \
    --pengukuran-replay configs/mqtt/pengukuran-replay.example.json

# 4) Tanpa ESP32: simulator 3 giliran mulai dari fase C giliran 3, dengan trigger duplikat
py -m backend.kendali.simulasi_esp32 --env-file .env --sesi uji-001 --giliran 3 --fase C --jumlah 3 --duplikat

# 5) Simpan log backend ke berkas (untuk bukti sesi uji); bisa digabung dengan 3a/3b
py -m backend.kendali --env-file .env --izinkan-parameter-draft --log-file evidence/S05/backend-sesi.log

# 6) Penelusuran per giliran dari cache backend (S05-W11-T02)
py -m backend.kendali.telusuri                                  # tabel ringkas di terminal
py -m backend.kendali.telusuri --sesi <session_id> --format csv --output evidence/S05/penelusuran-giliran.csv
```

`MQTT_HOST` harus sama dengan nama pada sertifikat server karena verifikasi hostname aktif.

## 3. Hasil uji (10 Desember 2026)

Rincian lengkap ada di `evidence/S05/uji-backend-mqtt.txt`.

| Uji | Hasil |
|---|---|
| Unit test koordinator (32 kasus: alur normal, tiap fase, duplikat, konflik, giliran lampau, sesi, restart, measurement invalid, 15 pesan tidak sah, umur trigger, ACK, konfigurasi, pemulihan cache terpotong) | **32/32 OK** |
| `--periksa` tanpa flag draft | Ditolak, exit 2: parameter belum tervalidasi |
| Uji lokal via broker TLS: 3 giliran C→A→B→C, replay | Plan diterima: A sedang 27 s, B rendah 18 s, C tinggi 12 s. Identitas cocok, ACK tercatat |
| Trigger duplikat pada setiap giliran | Plan dikirim ulang 2×, measurement 1× (AI dipanggil sekali) |
| Restart backend, lalu trigger giliran 6 dikirim ulang | Plan `plan-uji-w10-001-6` dikirim ulang tanpa inferensi baru |
| Backend di-kill, ekor `giliran.jsonl` dipotong 40 byte, lalu restart dua kali (proses nyata via broker TLS) | Restart 1: ekor dibuang dan disalin, catatan lama terbaca, plan giliran 5 dikirim ulang, giliran baru 6 diproses. Restart 2: start normal, 12 catatan valid, plan giliran 5 dan 6 dikirim ulang. Semua pengiriman ulang identik per byte; 0 inferensi pada restart 2 |
| Boot baru `uji-w10-002` lalu trigger dari sesi lama | Sesi lama ditutup; trigger ditolak `session_mismatch`; simulator jatuh ke statis |
| Sandi salah / anonim / CA tidak dipercaya | Ditolak (`Not authorized` / `CERTIFICATE_VERIFY_FAILED`) |
| Payload `configs/mqtt/trigger.example.json` | Ditolak backend: `example_payload` |
| Unit test penelusuran W11-T02 (11 kasus: adaptif sesuai plan, putaran penuh + CSV, statis karena measurement gagal / trigger ditolak / ACK ditolak / tanpa ACK, durasi berbeda, belum terlaksana, status ganda dan restart, sesi tertutup, payload rusak) | **11/11 OK**, total bersama koordinator 43/43 |
| Penelusuran ujung ke ujung (proses nyata via broker TLS, `--log-file`): putaran A→B→C→A, backend dimatikan satu giliran, lalu hidup lagi | Giliran 2–4 dan 6 `adaptif_sesuai_plan` (B 18 s dengan 36 m/2 lajur, C 12 s, A 27 s). Giliran 1 `statis_cadangan`/`giliran_pertama_setelah_boot`. Giliran 5 `statis_cadangan`/`trigger_tidak_diterima_backend`, tercatat dari `green_started` yang dikirim ulang setelah backend hidup |

**Batas hasil.** Uji lokal memakai broker Python sementara (amqtt) karena Docker Desktop gagal start di mesin uji, serta CA uji sekali pakai, pengukuran replay sintetis, dan parameter draft. `response_ms` simulator diukur dengan jam PC, bukan jam monotonic ESP32. Hasil ini membuktikan logika backend dan perilaku TLS/autentikasi klien, **bukan** waktu respons perangkat.

**Uji ulang pada Mosquitto Docker (10 Desember 2026).** Backend dan simulator dijalankan terhadap `infra/compose.yaml` (TLS 8883, CA `infra/mosquitto/certs/ca.crt`, hostname `localhost`), sementara Node-RED berlangganan `traffic/+/+` dan menyimpan ke InfluxDB. Uji pertama memperlihatkan backend terputus dari broker saat trigger duplikat (T8). Setelah perbaikan, sesi `uji-docker-004` menghasilkan giliran 2–4 `adaptif_sesuai_plan` tanpa satu pun koneksi terputus. Seluruh trigger, measurement, plan, ACK, dan status tersimpan di `traffic_events`, dan API `GET /api/internal/measurement-plan/:measurement_id` mengembalikan pasangan measurement–plan yang cocok. Bukti: `evidence/S05/uji-docker-nodered-influx.txt`.

## 4. Temuan dan tindak lanjut

| No | Temuan | Dampak | Tindak lanjut / PIC |
|---|---|---|---|
| T1 | Firmware `traffic_light_esp32.ino` belum memiliki kode WiFi/MQTT | Uji ujung-ke-ujung dengan perangkat belum bisa dilakukan | **Selesai 10 Des 2026** (Putu; perlu ditinjau Ramdhani): WiFi + esp-mqtt TLS, trigger sisa hijau 1 s, validasi plan §5 + ACK, lock sebelum merah bersama, fallback statis, status transisi, OLED mode/data/jaringan. Uji fisik sesi `boot-b518d1d15f54`: 44 giliran `adaptif_sesuai_plan`, respons ACK 55–1134 ms. Bukti: `evidence/S05/uji-esp32-fisik.txt`, `evidence/S05/penelusuran-esp32-fisik.csv`. Rahasia WiFi/MQTT/CA di `rahasia.h` lokal (contoh: `rahasia.example.h`) |
| T2 | Struktur topik berbeda: kontrak memakai `traffic/{controller_id}/{jenis}` (3 level), sedangkan flow Node-RED berlangganan `traffic/+/+/+` dan bukti W10-T05 memakai `traffic/esp32-01/{session_id}/{jenis}` (4 level) | Node-RED tidak menerima pesan backend dengan topik 3 level | **Disepakati** (arahan PM): tetap memakai pola kontrak `traffic/{controller_id}/{jenis}`. Ikrom mengubah langganan Node-RED menjadi `traffic/+/+`. Rincian ada di Bagian 6 |
| T3 | `configs/control.json` masih `draft_unverified` dan `runtime_enabled: false` | Plan hanya boleh dipakai untuk uji integrasi | Validasi/persetujuan parameter, lalu bekukan (`validated_frozen`) |
| T4 | `infra/mosquitto/config/mosquitto.conf`: listener 1883 tanpa TLS masih terbuka; tidak ada `acl_file`; satu akun bersama (`kelompok10`) | Belum sesuai kontrak §8 (akun terpisah ESP32/backend/Node-RED dengan ACL) | **Sebagian selesai 10 Des 2026** (Putu): akun per peran + `aclfile` pada kedua listener, uji 40/40 lulus (`evidence/S05/pemeriksaan-acl-mqtt.txt`, `infra/periksa-acl.py`). Sisa: listener 1883 tanpa TLS masih dipetakan ke host; dipakai Node-RED di jaringan Docker. Batasi pemetaan port host pada server target |
| T5 | Bukti W10-T05 dari sesi terdahulu memakai profil ROI yang berbeda dari profil integrasi S05. Profil aktif menetapkan Pingit 36 m dengan 2 lajur | Bukti untuk profil aktif menunggu uji fisik baru; rekaman sesi terdahulu dapat dilihat pada [commit arsip](https://github.com/Nicy24782057/KELOMPOK-10/commit/5c0df11e8ca6972e8b8674617e90ec0f24512af7) | Putu dan Dani menjalankan uji ESP32 fisik dengan profil aktif. Ikrom memperbarui `evidence/S05/mqtt-pemicu-rencana.txt` dan `evidence/S05/rekap-integrasi.csv` dari sesi yang sama |
| T6 | Pemeriksaan umur trigger bergantung pada jam UTC ESP32 | Jika jam ESP32 meleset lebih dari ~4 s, semua trigger ditolak `trigger_stale` | ESP32 mengirim `event_ts: null` selama NTP belum sinkron; atur `trigger_max_age_ms` bila perlu |
| T7 | Pembaca CCTV di penyedia AI belum membuka ulang sumber yang putus | Setelah stream putus, measurement menjadi `frame_stale`/`decode_failed` dan tidak ada plan (ESP32 statis) | Tambahkan reconnect sumber pada iterasi berikutnya (bersama Rizky) |
| T8 | `mqtt_klien.py` memakai `loop_forever()` sementara `publish()` juga dipanggil dari thread worker, sehingga dua thread memakai soket SSL yang sama | Pada TLS, sesi SSL rusak dan koneksi terputus tepat saat plan dikirim; giliran itu jatuh ke statis | **Selesai** (Putu): beralih ke `loop_start()`; I/O soket hanya di thread paho. Uji ulang Docker 0 kali terputus |
| T9 | Flow Node-RED memakai `localhost` untuk broker/InfluxDB (tidak berlaku di dalam kontainer), bucket `traffic_events`/org `kelompok10` (berbeda dari Compose), dan node `influxdb out` untuk payload format batch | Node-RED tidak terhubung; setelah alamat dibetulkan, InfluxDB hanya menyimpan field `measurement`/`timestamp` tanpa tag | **Selesai** (Putu; perlu ditinjau Ikrom sebagai pemilik flow): alamat `mosquitto`/`influxdb`, bucket `traffic`, org `kelompok-10`, node `influxdb batch`. Kredensial dipasang oleh `infra/deploy-nodered.py` |
| T10 | Simulator mengisi `mode: static` pada status `turn_locked` meskipun giliran yang berjalan adaptif | Data status di InfluxDB tampak statis untuk giliran adaptif | **Selesai**: `mode`/`plan_id` mengikuti giliran berjalan; `locked_*` tetap untuk keputusan giliran berikutnya. Firmware Ramdhani sebaiknya mengikuti pola yang sama |

## 5. Langkah uji dengan perangkat (bersama Ramdhani)

1. Jalankan broker server target (`infra/compose.yaml`) dengan sertifikat untuk hostname server, lalu isi `.env`.
2. Jalankan `py -m backend.kendali --periksa --izinkan-parameter-draft`. Pastikan topik dan broker sesuai.
3. Jalankan backend dengan `--log-file evidence/S05/<nama-sesi>-backend.log` (replay dulu, lalu CCTV/YOLO).
4. Nyalakan ESP32. Catat status `startup` di log backend (`Sesi aktif ...`).
5. Amati minimal satu siklus A→B→C. Catat `response_ms` dan `response_target_met` dari ACK, serta kecocokan `green_s` plan dengan durasi aktual di status `green_started`. Bukti adaptif diambil dari `mode: adaptive` dan `plan_id` di `green_started` (§9.1 LLD), karena durasi B dan C sama dengan statis.
6. Uji gangguan: matikan backend sebelum trigger (ESP32 harus statis), lalu restart backend saat giliran berjalan (tidak boleh ada plan berbeda).
7. Jalankan `py -m backend.kendali.telusuri --sesi <session_id> --format csv --output evidence/S05/<nama-sesi>-penelusuran.csv`. Cocokkan setiap baris dengan log serial ESP32 dan data InfluxDB untuk `session_id` dan `turn_id` yang sama.
8. Lampirkan log backend, log serial ESP32, hasil penelusuran, dan `giliran.jsonl` ke `evidence/S05/`.

## 6. Kontrak topik dan pesan untuk tim (ESP32 dan Node-RED)

Bagian ini merangkum kontrak `docs/operasional/konfigurasi-backend-dan-mqtt.md` untuk pengembangan firmware (Dani) dan flow Node-RED (Ikrom). Semua contoh di bawah **sudah dijalankan melalui koordinator backend** (`backend/kendali`) dengan `configs/control.json` saat ini, dan semuanya diterima. Kalau `control_config_version` berubah, contoh ini ikut berubah.

### 6.1 Topik

Pola: `traffic/{controller_id}/{jenis}`, misalnya `traffic/esp32-01/plan`. `session_id` **tidak** ada di topik; nilainya ada di isi pesan.

| Topik | Penerbit | Pelanggan |
|---|---|---|
| `traffic/esp32-01/trigger` | ESP32 | Backend, Node-RED |
| `traffic/esp32-01/status` | ESP32 | Backend, Node-RED |
| `traffic/esp32-01/ack` | ESP32 | Backend, Node-RED |
| `traffic/esp32-01/plan` | Backend | ESP32, Node-RED |
| `traffic/esp32-01/measurement` | Backend | Node-RED (bukan masukan ESP32) |

- Langganan ESP32: `traffic/esp32-01/plan`.
- Langganan Node-RED untuk kelima jenis: `traffic/+/+`. Ini menggantikan `traffic/+/+/+` yang tidak menerima topik dua level setelah `traffic/`.
- Semua pesan memakai QoS 1 dan retain **false**.

### 6.2 Koneksi broker

| Item | Nilai |
|---|---|
| Protokol | MQTT 3.1.1 melalui TLS, port 8883 |
| Host | Nama yang sama dengan sertifikat server (verifikasi hostname aktif) |
| Autentikasi | Username/password; anonim ditolak broker |
| CA | `ca.crt` dari Putu (bukan private key) |
| Client ID ESP32 | Tetap, misalnya `esp32-01` |

### 6.3 Aturan yang membuat pesan ditolak backend

| Aturan | Kode penolakan di log backend |
|---|---|
| `schema_version` = `"1.0"`; `example_only` = `false` (boolean) | `schema_unsupported` / `example_payload` |
| `controller_id` = `esp32-01` dan sama dengan topik | `controller_mismatch` |
| `control_config_version` = `"s04-w09-t02-draft-v2"` (persis) | `config_mismatch` |
| Kirim status `startup` (turn_id 0) setelah boot **sebelum** trigger pertama | `session_unknown` |
| `session_id` baru setiap boot; reconnect WiFi/MQTT memakai sesi yang sama | `session_mismatch` / `session_closed` |
| Trigger: `turn_id = current_turn_id + 1`; `next_phase` = penerus A→B→C→A | `turn_mismatch` / `phase_mismatch` |
| Trigger tidak boleh memakai giliran yang sudah lewat | `turn_outdated` |
| Field angka berupa integer, bukan string/boolean; tidak ada NaN | `invalid_value` / `malformed_payload` |
| `event_ts` RFC3339 dengan zona waktu, atau `null` jika jam belum sinkron NTP. Trigger lebih dari 4000 ms setelah `event_ts` ditolak | `trigger_stale` |
| Satu `event_id` hanya untuk satu peristiwa; pengiriman ulang memakai `event_id` dan isi yang sama | `trigger_conflict` |

Jika trigger yang sama terkirim dua kali (QoS 1), backend mengirim ulang plan yang **identik** tanpa menghitung ulang.

### 6.4 Urutan satu giliran

1. Boot: buat `session_id` baru, terhubung ke broker, kirim status `startup`.
2. Fase pertama dimulai dengan statis lokal karena belum ada plan, lalu kirim status `green_started` dengan `mode: "static"`.
3. Saat hijau tersisa 1 detik: kirim trigger untuk giliran berikutnya.
4. Terima plan pada topik `plan`. Periksa `session_id`, `turn_id`, `phase`, `control_config_version`, dan `green_s` (integer dalam batas lokal 5–40 s). Terima kandidat pertama yang sah, lalu kirim ACK.
5. Kunci durasi sebelum merah bersama. Bila belum ada kandidat sah saat penguncian, pakai statis lokal.
6. Saat hijau fase berikutnya benar-benar dimulai, kirim status `green_started` dengan `mode` aktual (`adaptive` atau `static`).

### 6.5 Contoh pesan yang lolos validasi

Contoh berikut memakai sesi `boot-7f3a9c21`, giliran 1 (A, statis) → giliran 2 (B, adaptif). `event_ts: null` dipakai karena jam ESP32 belum tentu sinkron.

**ESP32 → status (startup)**

```json
{
  "schema_version": "1.0",
  "message_type": "status",
  "example_only": false,
  "event_id": "evt-status-boot-7f3a9c21-0-startup",
  "event_ts": null,
  "controller_id": "esp32-01",
  "session_id": "boot-7f3a9c21",
  "turn_id": 0,
  "control_config_version": "s04-w09-t02-draft-v2",
  "phase": null,
  "lamp_state": "all_red",
  "remaining_s": null,
  "mode": null,
  "event": "startup",
  "plan_id": null,
  "measurement_id": null,
  "esp_monotonic_ms": 1200,
  "vehicle_count": null,
  "density_k": null,
  "density_unit": "kendaraan/km/lajur",
  "category": null,
  "config_version": null,
  "parameter_version": null
}
```

**ESP32 → status (green_started, statis)**

```json
{
  "schema_version": "1.0",
  "message_type": "status",
  "example_only": false,
  "event_id": "evt-status-boot-7f3a9c21-1-green_started",
  "event_ts": null,
  "controller_id": "esp32-01",
  "session_id": "boot-7f3a9c21",
  "turn_id": 1,
  "control_config_version": "s04-w09-t02-draft-v2",
  "phase": "A",
  "lamp_state": "green",
  "remaining_s": 27,
  "mode": "static",
  "event": "green_started",
  "plan_id": null,
  "measurement_id": null,
  "esp_monotonic_ms": 2200,
  "vehicle_count": null,
  "density_k": null,
  "density_unit": "kendaraan/km/lajur",
  "category": null,
  "config_version": null,
  "parameter_version": null,
  "local_static_config_version": "s04-w09-t02-draft-v2"
}
```

**ESP32 → trigger (hijau A tersisa 1 detik)**

```json
{
  "schema_version": "1.0",
  "message_type": "trigger",
  "example_only": false,
  "event_id": "evt-trigger-boot-7f3a9c21-2",
  "event_ts": null,
  "controller_id": "esp32-01",
  "session_id": "boot-7f3a9c21",
  "turn_id": 2,
  "control_config_version": "s04-w09-t02-draft-v2",
  "current_phase": "A",
  "next_phase": "B",
  "current_turn_id": 1,
  "remaining_s": 1,
  "esp_monotonic_ms": 28200
}
```

**Backend → plan (diterima ESP32)**

```json
{
  "schema_version": "1.0",
  "message_type": "plan",
  "example_only": false,
  "event_id": "evt-plan-boot-7f3a9c21-2",
  "event_ts": "2026-12-10T08:00:28.640Z",
  "controller_id": "esp32-01",
  "session_id": "boot-7f3a9c21",
  "turn_id": 2,
  "control_config_version": "s04-w09-t02-draft-v2",
  "plan_id": "plan-boot-7f3a9c21-2",
  "measurement_id": "01f0113cc1a64b5aba39666efa3a8640",
  "phase": "B",
  "camera_id": "cctv-B",
  "vehicle_count": 11,
  "density_k": 152.77777777777777,
  "density_unit": "kendaraan/km/lajur",
  "category": "rendah",
  "green_proposed_s": 18,
  "green_s": 18,
  "config_version": "s04-roi-maps-v2-w06-uji-buffer",
  "parameter_version": "s04-w09-t02-draft-v2-B"
}
```

`measurement_id` dibuat AI dan berbeda di setiap pengukuran. `event_ts` diisi jam server.

**ESP32 → ack (kandidat diterima)**

```json
{
  "schema_version": "1.0",
  "message_type": "ack",
  "example_only": false,
  "event_id": "evt-ack-plan-boot-7f3a9c21-2",
  "event_ts": null,
  "controller_id": "esp32-01",
  "session_id": "boot-7f3a9c21",
  "turn_id": 2,
  "control_config_version": "s04-w09-t02-draft-v2",
  "plan_id": "plan-boot-7f3a9c21-2",
  "phase": "B",
  "accepted": true,
  "reason": "accepted_candidate",
  "response_ms": 640,
  "response_target_met": true,
  "esp_received_monotonic_ms": 28840
}
```

**ESP32 → status (green_started, adaptif, memakai plan)**

```json
{
  "schema_version": "1.0",
  "message_type": "status",
  "example_only": false,
  "event_id": "evt-status-boot-7f3a9c21-2-green_started",
  "event_ts": null,
  "controller_id": "esp32-01",
  "session_id": "boot-7f3a9c21",
  "turn_id": 2,
  "control_config_version": "s04-w09-t02-draft-v2",
  "phase": "B",
  "lamp_state": "green",
  "remaining_s": 18,
  "mode": "adaptive",
  "event": "green_started",
  "plan_id": "plan-boot-7f3a9c21-2",
  "measurement_id": "01f0113cc1a64b5aba39666efa3a8640",
  "esp_monotonic_ms": 32200,
  "vehicle_count": 11,
  "density_k": 152.77777777777777,
  "density_unit": "kendaraan/km/lajur",
  "category": "rendah",
  "config_version": "s04-roi-maps-v2-w06-uji-buffer",
  "parameter_version": "s04-w09-t02-draft-v2-B"
}
```

Untuk menguji tanpa perangkat, jalankan `py -m backend.kendali.simulasi_esp32`. Simulator ini mengirim urutan pesan yang sama.


## 7. Review firmware ESP32 — Dhani

Tanggal review: 15 Desember 2026.

Tugas:
- S05-W10-T03
- S05-W10-T04
- S05-W11-T01

### 7.1 Implementasi firmware

Firmware telah memiliki koneksi WiFi dan MQTT TLS,
pengiriman trigger saat hijau tersisa satu detik,
validasi kandidat plan, penguncian sebelum merah
bersama, ACK, status pelaksanaan, durasi statis
cadangan, serta tampilan OLED.

### 7.2 Review bukti pengujian fisik

Mengacu pada pengujian tanggal 10 Desember 2026,
sesi boot-b518d1d15f54.

| Parameter | Hasil |
|---|---|
| Jumlah giliran adaptif | 44 |
| Adaptif sesuai plan | 44/44 |
| Respons minimum | 55 ms |
| Respons maksimum | 1134 ms |
| Respons rata-rata | 595.18 ms |
| Target respons | 3000 ms |
| Sampel memenuhi target | 44/44 |
| Sumber pengukuran | Replay sintetis |
| Parameter kendali | Draft |

Log serial menunjukkan penguncian kandidat plan
pada giliran 2 dan pelaksanaan fase B dalam mode
adaptif dengan target hijau 18 detik.

Log juga mencatat penggunaan durasi statis lokal
ketika koneksi MQTT belum tersedia.

### 7.3 Referensi bukti

- [Log ESP32 fisik](../../evidence/S05/uji-esp32-fisik.txt)
- [Penelusuran giliran](../../evidence/S05/penelusuran-esp32-fisik.csv)
- [Rekap integrasi](../../evidence/S05/rekap-integrasi.csv)
- [Video prototipe](../../evidence/S05/integrasi-durasi.mp4)
- [Cuplikan OLED statis](../../evidence/S05/fase-B-statis.png)

### 7.4 Batas verifikasi

Review menggunakan bukti pengujian yang telah
tersedia. Tidak dilakukan pengujian fisik ulang
maupun perubahan konfigurasi MQTT perangkat.

Durasi aktual adaptif dari awal hijau sampai awal
kuning, penanganan duplikat dan plan terlambat,
serta bukti pemulihan dari gangguan pada satu sesi
fisik masih memerlukan verifikasi bukti tambahan.

Foto khusus oled-status.jpg belum tersedia.
Video statis tidak diklaim sebagai bukti durasi
adaptif dari sesi replay.

Integrasi dengan CCTV/YOLO langsung dan broker
server target yang baru belum diverifikasi.

Keputusan penerimaan akhir berada pada PM.


### 7.5 Hasil review teknis firmware

| Komponen | Hasil pemeriksaan kode |
|---|---|
| Validasi controller dan sesi | Tersedia |
| Validasi versi konfigurasi | Tersedia |
| Validasi giliran dan fase | Tersedia |
| Validasi batas durasi hijau | Tersedia |
| Penanganan duplikat plan | Mengirim ulang ACK awal tanpa mengubah timer |
| Plan baru setelah penguncian | Ditolak |
| Fallback statis | Tersedia |
| Pemulihan adaptif | Tersedia secara logika |
| Urutan fase A-B-C-A | Tersedia |
| Sinkronisasi countdown OLED | Mengikuti timer ESP32 |

### 7.6 Catatan review

1. Fungsi samePlan belum membandingkan seluruh field
   kandidat, termasuk density_k dan parameter_version.
2. Pada transisi semua merah, OLED berpotensi
   menampilkan fase berikutnya dengan data fase sebelumnya.
3. Kedua temuan dicatat berdasarkan review kode,
   bukan hasil reproduksi pada perangkat fisik.

Firmware dan konfigurasi MQTT perangkat dipertahankan.
Tidak dilakukan pengujian ulang atau upload firmware.

### 7.7 Status penyelesaian tugas

- S05-W10-T03: implementasi tersedia dan telah direview.
- S05-W10-T04: implementasi tersedia dengan bukti
  pengujian adaptif dan fallback sebelumnya.
- S05-W11-T01: implementasi OLED tersedia.
  Foto khusus oled-status.jpg masih perlu dilengkapi.

Review dokumentasi selesai. Penerimaan akhir tugas
dan kelengkapan bukti fisik menunggu pemeriksaan PM.
