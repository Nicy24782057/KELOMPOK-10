# Lingkungan server dan layanan pendukung

| Keterangan | Nilai |
|---|---|
| Versi dan tanggal | 0.3 / 10 Desember 2026 |
| Lingkungan yang tercatat pada bukti S02 | Windows 11, Ubuntu WSL2, Docker Desktop |
| Lingkungan pemeriksaan persistensi S05 | Windows 11, Docker Desktop 29.9.2, Docker Compose v5.6.1 |
| Target implementasi | Satu server Ubuntu/GPU mengikuti SRS; diperiksa pada lingkungan aktual |
| Status panduan | Persistensi volume dan langkah menjalankan ulang diperiksa lokal pada S05-W11-T04; server target belum |

## Acuan bukti dan batasnya

[Laporan S02](../evidence/S02/status-layanan.txt) mencatat Mosquitto, Node-RED dan InfluxDB berjalan secara lokal; publish/subscribe pada 1883 dan TLS pada 8883 berhasil. Versi Docker/Compose lengkap, hasil pada server target, dan kelengkapan konfigurasi lokal tetap dicatat oleh pelaksana. Akses Node-RED/InfluxDB belum menjadi bukti flow pencatatan atau integrasi AI–ESP32 tersedia.

AI dan backend berjalan pada host. Mosquitto, Node-RED, dan InfluxDB dijalankan melalui infra/compose.yaml. Contoh konfigurasi rahasia ada pada .env.example dan diisi pada .env lokal.

## Persiapan dari root repositori

Perintah berikut dijalankan pada shell Linux/WSL dari folder KELOMPOK-10.

```bash
cp .env.example .env
mkdir -p infra/mosquitto/certs
```

Isi nilai kosong pada .env. MQTT_USERNAME/MQTT_PASSWORD dipakai ketika membuat passwordfile dan menguji klien; Mosquitto membaca passwordfile, bukan variabel .env secara otomatis. NODE_RED_CREDENTIAL_SECRET melindungi kredensial flow dan tidak menggantikan pengaturan login editor Node-RED.

Sediakan berkas lokal berikut sesuai identitas host layanan:

| Berkas | Pemakaian |
|---|---|
| infra/mosquitto/config/passwordfile | Database pengguna Mosquitto |
| infra/mosquitto/certs/ca.crt | CA yang dipercaya klien |
| infra/mosquitto/certs/server.crt | Sertifikat server untuk hostname yang diakses klien |
| infra/mosquitto/certs/server.key | Kunci privat server |

Konfigurasi tersebut tidak disertakan dalam ZIP. Putu menyiapkan sertifikat/izin baca sesuai lingkungan dan menyimpan kredensial di luar berkas publik. Klien menggunakan verifikasi CA serta hostname sesuai kontrak. Identitas host dan cara penerbitan sertifikat dicatat pada pelaksanaan.

Untuk membuat file pengguna pada pemasangan baru, isi nama pengguna yang sesuai .env pada perintah berikut. Password diminta secara interaktif oleh mosquitto_passwd.

```bash
docker run --rm -it --mount "type=bind,source=$PWD/infra/mosquitto/config,target=/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd -c /mosquitto/config/passwordfile kelompok10
```

Opsi -c membuat database baru dan digunakan pada pembuatan awal. Untuk menambahkan pengguna pada database yang sudah ada, jalankan perintah yang sama tanpa -c. Periksa pengguna sebelum mengubah file yang telah digunakan oleh tim.

### Akun per layanan dan ACL topik (S05-W11-T04)

`infra/mosquitto/config/aclfile` (di-commit, tanpa rahasia) dipasang pada kedua listener melalui `acl_file`. Akun yang tidak tercantum tidak mendapat akses topik apa pun, jadi setiap akun baru perlu ditambahkan ke `passwordfile` **dan** `aclfile`.

| Peran | Akun | Publish | Baca |
|---|---|---|---|
| ESP32 | `esp32_client`, `esp32_lokal` | `traffic/esp32-01/{trigger,ack,status}` | `traffic/esp32-01/plan` |
| Backend | `kelompok10`, `backend_lokal` | `traffic/esp32-01/{measurement,plan}` | `traffic/esp32-01/{trigger,ack,status}` |
| Node-RED | `nodered_client`, `nodered_lokal` | — | `traffic/+/+` |
| Pemantau (MQTTX) | `pemantau_lokal` | — | `traffic/#` |

Variabel `.env` per peran: `MQTT_USERNAME/PASSWORD` (backend), `ESP32_MQTT_*` (simulator ESP32), `NODERED_MQTT_*` (deploy flow), `PEMANTAU_MQTT_*` (MQTTX). Firmware membaca akunnya dari `rahasia.h`. Perubahan `aclfile` atau `passwordfile` berlaku setelah `docker compose ... restart mosquitto`; klien tersambung ulang otomatis.

Periksa ACL setelah perubahan:

```bash
.venv/Scripts/python infra/periksa-acl.py
```

Hasil 10 Desember 2026: 40/40 lulus (izin publish dan izin baca keempat peran), dengan ESP32 fisik, backend, dan Node-RED tetap berjalan. Bukti: [pemeriksaan-acl-mqtt.txt](../evidence/S05/pemeriksaan-acl-mqtt.txt). Mosquitto 2 menjawab SUBACK sukses walaupun topik tidak boleh dibaca dan menyaring pesannya saat dikirim, sehingga izin baca diuji dari pesan yang benar-benar diterima.

## Pemeriksaan dan menjalankan layanan

```bash
docker --version
docker compose version
docker compose --env-file .env -f infra/compose.yaml config --quiet
docker compose --env-file .env -f infra/compose.yaml up -d
docker compose --env-file .env -f infra/compose.yaml ps
docker compose --env-file .env -f infra/compose.yaml logs --tail 100
```

--env-file menunjuk .env pada root, sedangkan -f menunjuk Compose dalam infra/. Bind mount ./mosquitto/... dalam Compose relatif terhadap folder infra. config --quiet memeriksa konfigurasi tanpa mencetak hasil interpolasi nilai rahasia. Port Node-RED/InfluxDB pada host mengikuti .env; antarkontainer memakai hostname mosquitto, nodered, dan influxdb pada jaringan backend.

| Layanan | Alamat host default |
|---|---|
| MQTT uji lokal | localhost:1883, autentikasi wajib |
| MQTT operasional TLS | Host layanan:8883 dengan CA dan hostname yang sesuai |
| Node-RED | http://localhost:1880 |
| InfluxDB | http://localhost:8086 |

Port 1883 disediakan untuk pemeriksaan lokal pada rancangan S02. Jalur pengendalian operasional mengikuti TLS pada 8883 sesuai SRS/kontrak.

Untuk menghentikan layanan dan mempertahankan volume data:

```bash
docker compose --env-file .env -f infra/compose.yaml down
```

Data layanan memakai volume mosquitto_data, nodered_data, influxdb_data, dan influxdb_config. Setelah setup awal InfluxDB, perubahan kredensial pada .env tidak otomatis menulis ulang akun yang tersimpan dalam volume; perubahan pada instalasi yang sudah berisi data ditangani melalui administrasi layanan.

## Memasang flow pencatatan Node-RED

Flow `backend/node-red/flow.json` memakai hostname Docker (`mosquitto:1883`, `http://influxdb:8086`), bucket `traffic`, dan org `kelompok-10`. Kredensial tidak disimpan di repo. Langkah pada pemasangan baru:

```bash
# 1. Akun MQTT untuk Node-RED (tanpa -c agar akun lain tetap ada), lalu muat ulang broker
docker run --rm -it --mount "type=bind,source=$PWD/infra/mosquitto/config,target=/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd /mosquitto/config/passwordfile nodered_lokal
docker compose --env-file .env -f infra/compose.yaml restart mosquitto
# 2. Isi NODERED_MQTT_USERNAME/NODERED_MQTT_PASSWORD pada .env
# 3. Modul InfluxDB untuk Node-RED (tersimpan di volume nodered_data)
docker exec -w /data kelompok10-nodered npm install --no-fund --no-audit --save node-red-contrib-influxdb
docker compose --env-file .env -f infra/compose.yaml restart nodered
# 4. Deploy flow beserta kredensial dari .env (menggantikan seluruh flow pada instance)
py infra/deploy-nodered.py
```

Log Node-RED harus menampilkan `Connected to broker: nodered-s05-pencatatan@mqtt://mosquitto:1883`. Backend dan simulator memakai `MQTT_HOST`, `MQTT_USERNAME`, `MQTT_PASSWORD`, dan `MQTT_CA_FILE` pada `.env`, serta membutuhkan `paho-mqtt` 2.x pada Python host (mis. `py -m venv .venv` lalu `.venv/Scripts/python -m pip install paho-mqtt==2.2.0`).

Catatan: `settings.js` bawaan image Node-RED tidak membaca `NODE_RED_CREDENTIAL_SECRET` dari Compose. Kredensial flow saat ini dienkripsi dengan kunci yang dibuat otomatis di `/data/.config.runtime.json`; kunci itu ikut tersimpan di volume `nodered_data`, sehingga kredensial tetap terbaca setelah restart. Jika kunci dari `.env` ingin dipakai, set `credentialSecret: process.env.NODE_RED_CREDENTIAL_SECRET` pada `/data/settings.js` lalu deploy ulang flow.

## Volume persisten dan menjalankan ulang layanan (S05-W11-T04)

Compose memberi awalan nama proyek `kelompok-10` sehingga volume di Docker bernama `kelompok-10_<nama>`:

| Volume | Kontainer dan path | Isi |
|---|---|---|
| kelompok-10_influxdb_data | kelompok10-influxdb: /var/lib/influxdb2 | Bucket `traffic` (retensi tak terbatas), measurement `traffic_events` |
| kelompok-10_influxdb_config | kelompok10-influxdb: /etc/influxdb2 | Konfigurasi CLI `influx` dan token hasil setup awal |
| kelompok-10_nodered_data | kelompok10-nodered: /data | flows.json, kredensial flow terenkripsi, modul tambahan |
| kelompok-10_mosquitto_data | kelompok10-mosquitto: /mosquitto/data | Basis persistensi Mosquitto (`persistence true`) |

Image Mosquitto juga membuat volume anonim untuk /mosquitto/log. Volume itu tidak dipakai karena konfigurasi mengarahkan log ke stdout (`log_dest stdout`), sehingga log dibaca dengan `docker compose ... logs`.

Ketiga layanan memakai `restart: unless-stopped`. Layanan otomatis berjalan lagi setelah Docker atau host dinyalakan ulang, kecuali sebelumnya dihentikan manual dengan `stop`/`down`.

| Kebutuhan | Perintah (dari root KELOMPOK-10) | Dampak data |
|---|---|---|
| Menjalankan ulang satu layanan | `docker compose --env-file .env -f infra/compose.yaml restart influxdb` | Volume tetap |
| Menghentikan lalu membuat ulang kontainer | `... down` kemudian `... up -d` | Volume tetap |
| Menerapkan perubahan compose/image | `... pull` (bila perlu) kemudian `... up -d` | Volume tetap |
| Menghapus seluruh data | `... down -v` | **Volume terhapus**; jangan dipakai pada data uji/operasional |

Setelah `up -d`, tunggu status `healthy` pada `docker compose ... ps` sebelum memeriksa data. Pada pemeriksaan lokal, InfluxDB berstatus healthy sekitar 28 detik setelah dibuat ulang. Selama InfluxDB/Node-RED belum siap, pengendalian tetap berjalan: backend dan ESP32 hanya memakai Mosquitto, sedangkan jalur pencatatan tidak menahan rencana.

Pemeriksaan persistensi dapat diulang dengan:

```bash
bash infra/periksa-persistensi.sh
```

Skrip menulis titik penanda `uji_persistensi` (terpisah dari `traffic_events`) ke bucket `traffic`, menjalankan `down` lalu `up -d`, membaca ulang penanda, membandingkan hash `/data/flows.json` Node-RED, lalu mengulang pembacaan setelah `restart influxdb`. Pada Git Bash Windows, skrip memakai `MSYS_NO_PATHCONV=1` agar path di dalam kontainer tidak diubah menjadi path Windows.

Hasil lokal 10 Desember 2026: penanda InfluxDB tetap terbaca setelah `down`/`up -d` dan setelah `restart`, keempat volume tetap ada setelah `down`, dan hash flows.json Node-RED tidak berubah. Bukti lengkap tersedia di [pemeriksaan-persistensi-layanan.txt](../evidence/S05/pemeriksaan-persistensi-layanan.txt). Pemeriksaan data `traffic_events` setelah gangguan menjadi bagian W11-T05 (Ikrom).

## Pemeriksaan pada lingkungan pelaksana

| Pemeriksaan | Bukti terdahulu | Yang dicatat saat pelaksanaan berikutnya |
|---|---|---|
| Layanan berjalan dan dapat diakses | Dilaporkan berhasil lokal pada S02 | Versi Docker/Compose, tanggal, host, status/log aktual |
| MQTT autentikasi/TLS | Dilaporkan berhasil lokal pada S02 | Identitas host/CA, hasil klien sah dan penolakan kredensial tidak sah |
| Persistensi | Lulus lokal pada S05-W11-T04 ([bukti](../evidence/S05/pemeriksaan-persistensi-layanan.txt)) | Ulangi `infra/periksa-persistensi.sh` pada server target |
| AI/ESP32/flow pencatatan | Belum dibuktikan oleh laporan layanan | Bukti integrasi pada sprint terkait |
| Server Ubuntu/GPU target | Belum diverifikasi pada bukti ini | Versi, kapasitas, lingkungan dan hasil beban aktual |

Simpan keluaran aktual pada evidence/S02/ atau bukti sprint pelaksanaan berikutnya. Riwayat laporan lama dipertahankan.
