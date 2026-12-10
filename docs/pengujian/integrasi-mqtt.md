# Integrasi backend–ESP32 melalui MQTT (S05-W10-T02)

| Identitas | Nilai |
|---|---|
| Tim / sprint / minggu | KELOMPOK-10 / S05 / 10 |
| Tugas / PIC | S05-W10-T02 / Putu Radit Ardika, bersama Ramdhani (sisi ESP32) |
| Versi / tanggal | 0.2 / 10 Desember 2026 (perbaikan pemulihan cache `giliran.jsonl`) |
| Status | Backend dan uji lokal selesai. Uji dengan firmware ESP32 aktual dan broker server target **belum** dilakukan |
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
py -m unittest backend.kendali.tests.test_koordinator -v

# 3a) Jalankan backend dengan CCTV + YOLO
py -m backend.kendali --env-file .env --izinkan-parameter-draft

# 3b) Atau dengan pengukuran replay (tanpa CCTV/YOLO)
py -m backend.kendali --env-file .env --izinkan-parameter-draft \
    --pengukuran-replay configs/mqtt/pengukuran-replay.example.json

# 4) Tanpa ESP32: simulator 3 giliran mulai dari fase C giliran 3, dengan trigger duplikat
py -m backend.kendali.simulasi_esp32 --env-file .env --sesi uji-001 --giliran 3 --fase C --jumlah 3 --duplikat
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

**Batas hasil.** Uji lokal memakai broker Python sementara (amqtt) karena Docker Desktop gagal start di mesin uji, serta CA uji sekali pakai, pengukuran replay sintetis, dan parameter draft. `response_ms` simulator diukur dengan jam PC, bukan jam monotonic ESP32. Hasil ini membuktikan logika backend dan perilaku TLS/autentikasi klien, **bukan** waktu respons perangkat.

## 4. Temuan dan tindak lanjut

| No | Temuan | Dampak | Tindak lanjut / PIC |
|---|---|---|---|
| T1 | Firmware `traffic_light_esp32.ino` belum memiliki kode WiFi/MQTT | Uji ujung-ke-ujung dengan perangkat belum bisa dilakukan | Ramdhani: implementasi trigger/status/ACK sesuai kontrak §4. Simulator dapat dipakai sebagai acuan perilaku |
| T2 | Struktur topik berbeda: kontrak memakai `traffic/{controller_id}/{jenis}` (3 level), sedangkan flow Node-RED berlangganan `traffic/+/+/+` dan bukti W10-T05 memakai `traffic/esp32-01/{session_id}/{jenis}` (4 level) | Node-RED tidak menerima pesan backend dengan topik 3 level | Tim memilih satu struktur. Backend mendukung keduanya lewat `topic_template` di `configs/mqtt/backend.json`. Bila memilih 4 level, perbarui juga kontrak §2 |
| T3 | `configs/control.json` masih `draft_unverified` dan `runtime_enabled: false` | Plan hanya boleh dipakai untuk uji integrasi | Validasi/persetujuan parameter, lalu bekukan (`validated_frozen`) |
| T4 | `infra/mosquitto/config/mosquitto.conf`: listener 1883 tanpa TLS masih terbuka; tidak ada `acl_file`; satu akun bersama (`kelompok10`) | Belum sesuai kontrak §8 (akun terpisah ESP32/backend/Node-RED dengan ACL) | Tambahkan akun dan ACL per peran; tutup 1883 atau batasi ke localhost (terkait W11-T04) |
| T5 | Data di `evidence/S05/mqtt-pemicu-rencana.txt` dan `rekap-integrasi.csv` tidak cocok dengan konfigurasi: `length_m` 100, versi `s04-roi-maps-v2-w10-integrasi`, B berkategori tinggi 30 s, kode `no_valid_candidate`. Di `control.json`, B memakai L = 36 m dengan semua kategori 18 s, dan kode `no_valid_candidate` tidak ada di kontrak | Bukti tersebut tidak bisa dihasilkan oleh backend ini dengan konfigurasi saat ini | Perlu dicek bersama Ikrom: ulang uji W10-T05 setelah T1/T2 selesai |
| T6 | Pemeriksaan umur trigger bergantung pada jam UTC ESP32 | Jika jam ESP32 meleset lebih dari ~4 s, semua trigger ditolak `trigger_stale` | ESP32 mengirim `event_ts: null` selama NTP belum sinkron; atur `trigger_max_age_ms` bila perlu |
| T7 | Pembaca CCTV di penyedia AI belum membuka ulang sumber yang putus | Setelah stream putus, measurement menjadi `frame_stale`/`decode_failed` dan tidak ada plan (ESP32 statis) | Tambahkan reconnect sumber pada iterasi berikutnya (bersama Rizky) |

## 5. Langkah uji dengan perangkat (bersama Ramdhani)

1. Jalankan broker server target (`infra/compose.yaml`) dengan sertifikat untuk hostname server, lalu isi `.env`.
2. Jalankan `py -m backend.kendali --periksa --izinkan-parameter-draft`. Pastikan topik dan broker sesuai.
3. Jalankan backend (replay dulu, lalu CCTV/YOLO).
4. Nyalakan ESP32. Catat status `startup` di log backend (`Sesi aktif ...`).
5. Amati minimal satu siklus A→B→C. Catat `response_ms` dan `response_target_met` dari ACK, serta kecocokan `green_s` plan dengan durasi aktual di status `green_started`.
6. Uji gangguan: matikan backend sebelum trigger (ESP32 harus statis), lalu restart backend saat giliran berjalan (tidak boleh ada plan berbeda).
7. Lampirkan log backend, log serial ESP32, dan `giliran.jsonl` ke `evidence/S05/`.
