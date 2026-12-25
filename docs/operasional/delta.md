# Deployment DELTA ke VPS Ubuntu

Build produksi berasal dari `smarttraffic-frontend/`. Gunakan `smarttraffic-frontend/dist/` sebagai artefak rilis Nginx. Simpan rilis Vue aktif untuk rollback. Simulasi Three.js tetap tersedia pada landing page dan login.

Prosedur ini dijalankan oleh operator **setelah persetujuan deployment**. Lokasi unit systemd, vhost, environment, dan rilis aktif harus dicocokkan di VPS. Repository tidak memuat salinan vhost dan unit VPS yang aktif. Panduan serah terima W16 mencatat tree VPS `~/KELOMPOK-10-vps`, Django/Gunicorn melalui `smarttraffic-dashboard` pada loopback port 8000, dan Compose untuk `mosquitto`, `nodered`, dan `influxdb`. Domain web adalah `smarttrafficiot.my.id`. [API dashboard](dashboard-lokal.md) · [Infrastruktur server](../../infra/lingkungan-server.md) · [Instalasi W16](../serah-terima/panduan-instalasi.md)

## 1. Inventaris dan prasyarat

```bash
cd ~/KELOMPOK-10-vps
git status --short --branch
git log -1 --oneline
sudo systemctl show smarttraffic-dashboard -p FragmentPath -p WorkingDirectory -p User -p Group
sudo systemctl is-active smarttraffic-dashboard nginx
sudo nginx -t
sudo ss -ltn
```

Periksa vhost, unit beserta drop-in, dan Compose override aktif di terminal operator. Simpan secara privat jika berisi nilai rahasia. Catat bind Gunicorn, interpreter/venv, environment yang dipakai unit, path SQLite, media, root Nginx lama, dan versi kerja masing-masing. Untuk Compose yang dicatat W16, gunakan `infra/compose.yaml` bersama `~/backup-smarttraffic/compose.vps.yaml` jika itu override aktif. Gunakan `docker compose … config --quiet` dan `docker compose … ps` dengan berkas yang sama. Hindari mengganti Compose atau konfigurasi yang sedang digunakan hanya untuk rilis frontend.

Di Django produksi, pastikan `DASHBOARD_DEBUG=0`, `DASHBOARD_HTTPS=1`, `DASHBOARD_ALLOWED_HOSTS` mencakup domain yang dipakai, serta `DASHBOARD_CSRF_TRUSTED_ORIGINS` hanya memuat origin HTTPS yang dibutuhkan. `DASHBOARD_SECRET_KEY` tetap konsisten antar rilis. Tetapkan `DASHBOARD_DB_PATH` dan `DASHBOARD_MEDIA_ROOT` sebagai path absolut yang stabil antar rilis. Pastikan user unit dapat membaca media dan menulis database beserta direktori induknya. Django membaca Node-RED dan InfluxDB melalui konfigurasi `DASHBOARD_NODERED_URL`, `DASHBOARD_INFLUXDB_URL`, dan token InfluxDB baca-saja. Pakai konfigurasi kamera backend yang memuat A Barat Daya, B Utara, dan C Timur.

Jika AI berjalan di host lain, pertahankan jalur SSH forward ke Gunicorn loopback. Launcher W16 memakai `SMARTTRAFFIC_MEDIA_UPLOAD_URL` dan `SMARTTRAFFIC_MEDIA_UPLOAD_TOKEN` pada proses AI. Django memeriksa token dari `DASHBOARD_MEDIA_UPLOAD_TOKEN`. URL klien berakhir dengan `/api/internal/media`. Mode replay W16 mempertahankan JPEG anotasi ringan dan rekaman yang tersedia. Toggle ROI independen serta CSV deteksi terstruktur memerlukan arsip frame asli dan JSON dari pengukuran yang sama; opsi ini terbatas saat pipeline hanya menghasilkan JPEG replay. Catat sumber CCTV atau MP4 yang dipakai saat uji. [Pengaturan proxy aman Django](https://docs.djangoproject.com/en/6.1/ref/settings/#secure-proxy-ssl-header)

## 2. Cadangan pra-rilis

Buat direktori cadangan privat yang baru. Variabel di bawah adalah contoh. Gunakan path SQLite yang **sudah diverifikasi** dari environment unit.

```bash
umask 077
backup="$HOME/backup-smarttraffic/delta-$(date -u +%Y%m%dT%H%M%SZ)"
install -d -m 700 "$backup"
db="/PATH/ABSOLUT/dashboard.sqlite3"
test -f "$db"
sqlite3 -readonly "$db" ".backup '$backup/dashboard.sqlite3'"
sqlite3 -readonly "$backup/dashboard.sqlite3" 'PRAGMA integrity_check;'
```

Gunakan `.backup` untuk snapshot konsisten dan pastikan pemeriksaan menghasilkan `ok`. Jalankan dengan akses operator yang sah. Simpan salinan vhost, unit dan drop-in Django, referensi rilis frontend lama, serta konfigurasi/manifest media sesuai cakupan rollback. Simpan environment yang berisi rahasia hanya di cadangan privat terenkripsi. Jika flow Node-RED akan berubah, ekspor flow aktif, siapkan cadangan volume Node-RED beserta material pemulihan kredensial, dan cadangkan InfluxDB sesuai prosedur yang sudah dipakai tim. Uji restore ke lokasi terisolasi. [Cadangan SQLite](https://www.sqlite.org/backup.html) · [Cadangan W16](../serah-terima/panduan-maintenance.md)

## 3. Siapkan rilis backend dan build frontend

Gunakan commit branch integrasi yang sudah direview dalam checkout rilis terpisah. Pertahankan checkout VPS yang sedang aktif dan catat hash rilis baru. Gunakan Node/npm yang sesuai dengan lockfile.

```bash
cd /PATH/RILIS/REPOSITORY/smarttraffic-frontend
npm ci
node --test tests/traffic.test.js
npm run build
test -f dist/index.html
test -f dist/models/SmartTraffic_YOLO.glb
```

Salin isi `dist/` ke direktori berversi, contoh `/var/www/delta/releases/<commit>/`. Pastikan Nginx dapat membaca aset. `DELTA_API_PROXY_TARGET` hanya diperlukan untuk proxy Vite development. Build produksi memakai URL relatif `/api/`. Simpan hash serta lokasi build dan root lama.

Di staging, instal dependensi dari `backend/dashboard/requirements.txt` pada venv yang kompatibel. Gunakan venv, direktori kerja, user, dan mekanisme environment yang sama dengan unit dashboard saat menjalankan perintah produksi berikut. Jangan mencetak isi environment.

```bash
cd /PATH/RILIS/REPOSITORY
/PATH/VENV/bin/python backend/dashboard/manage.py check --deploy
/PATH/VENV/bin/python backend/dashboard/manage.py migrate --plan
/PATH/VENV/bin/python backend/dashboard/manage.py migrate --noinput
/PATH/VENV/bin/python backend/dashboard/manage.py showmigrations api
/PATH/VENV/bin/python backend/dashboard/manage.py rekap_siklus --rentang=-15m
```

Tinjau hasil `check --deploy` bersama pengaturan TLS/Nginx aktual. Migrasi `api.0001_initial` membuat tabel rekap siklus. API rekap memakai SQLite yang sama dengan dashboard. Uji migrasi pada salinan sebelum menerapkannya ke database aktif. Jadwalkan restart Django setelah migrasi selesai dan setelah unit menunjuk ke kode baru.

## 4. Jadwalkan rekap siklus

Buat `/etc/systemd/system/smarttraffic-rekap-siklus.service`. Ganti placeholder di bawah dengan nilai unit aktif. Jika unit Django memakai `DASHBOARD_ENV_FILE` dan loader Django, tiru mekanisme tersebut. Jika memakai `EnvironmentFile=`, gunakan file yang sama. Jangan menyalin nilai rahasia langsung ke unit.

```ini
[Unit]
Description=Rekap siklus DELTA dari InfluxDB

[Service]
Type=oneshot
User=USER_UNIT_DJANGO
WorkingDirectory=/PATH/RILIS/REPOSITORY
EnvironmentFile=/PATH/ENVIRONMENT_UNIT_DJANGO
ExecStart=/PATH/VENV/bin/python backend/dashboard/manage.py rekap_siklus --rentang=-15m
```

Buat `/etc/systemd/system/smarttraffic-rekap-siklus.timer`.

```ini
[Unit]
Description=Jadwal rekap siklus DELTA

[Timer]
OnCalendar=*-*-* *:*:00
AccuracySec=5s
Persistent=true
Unit=smarttraffic-rekap-siklus.service

[Install]
WantedBy=timers.target
```

```bash
sudo systemd-analyze verify /etc/systemd/system/smarttraffic-rekap-siklus.service /etc/systemd/system/smarttraffic-rekap-siklus.timer
sudo systemctl daemon-reload
sudo systemctl start smarttraffic-rekap-siklus.service
sudo systemctl enable --now smarttraffic-rekap-siklus.timer
systemctl list-timers smarttraffic-rekap-siklus.timer
sudo journalctl -u smarttraffic-rekap-siklus.service -n 30 --no-pager
```

Rekap berjalan dengan jendela 15 menit dan kunci unik berdasarkan perangkat, sesi, dan giliran awal. Satu siklus ditutup pada awal hijau A berikutnya setelah ketiga fase memiliki bukti hijau, kuning, dan semua merah. Peristiwa yang kurang tidak menghasilkan siklus selesai. Jika downtime melampaui jendela rutin, jalankan backfill dengan environment yang sama, misalnya `rekap_siklus --rentang=-24h`, sesuai retensi InfluxDB. [Timer systemd](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html)

## 5. Nginx, Cloudflare, dan aktivasi

Gunakan fragmen berikut **di dalam blok server HTTPS yang aktif**. Pertahankan sertifikat, redirect HTTP ke HTTPS, dan konfigurasi domain yang sudah terpasang. Ganti root dan bind upstream berdasarkan inventaris. Periksa lokasi yang sudah ada sebelum menyisipkan fragmen.

```nginx
root /var/www/delta/current;
index index.html;

location = /api/internal { return 404; }

location ^~ /api/internal/ {
    return 404;
}

location ^~ /api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_cache off;
}

location / {
    try_files $uri $uri/ /index.html;
}
```

Tanpa URI tambahan di `proxy_pass`, prefiks `/api/` sampai ke Django. Pertahankan `Range` untuk MP4. Media petugas tetap dilayani Django; direktori media privat berada di luar root Nginx. Di Cloudflare, pertahankan HTTPS ke origin dan bypass cache untuk `/api/*`. Pertahankan DNS MQTT langsung untuk `mqtt.smarttrafficiot.my.id` sesuai konfigurasi W16. Pastikan hanya Nginx tepercaya yang meneruskan skema ke Gunicorn. Terapkan pembatasan percobaan login pada `POST /api/auth/login/` di edge atau Nginx. Jika memakai batas per IP saat di balik Cloudflare, verifikasi konfigurasi IP klien dari proxy tepercaya sebelum mengaktifkannya. [Proxy Nginx](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass)

Uji staging lewat HTTPS terlebih dahulu. Jika rilis memperbarui flow, bandingkan perubahan dua fungsi pencatatan dengan flow aktif. Gabungkan perubahan dan validasi di staging, lalu terapkan flow yang sudah direview pada jendela aktivasi. `infra/deploy-nodered.py` mengganti flow lengkap; jangan menjalankannya langsung terhadap flow aktif yang belum dibandingkan. Periksa bahwa InfluxDB mencatat peristiwa status dari perangkat, termasuk giliran, `esp_monotonic_ms`, dan jenis transisi.

Siapkan path `/var/www/delta/current` sebagai symlink yang dikelola operator. Untuk rilis pertama, simpan root lama. Pada pergantian rilis, buat symlink baru dengan nama sementara di direktori yang sama, lalu ganti `current` dengan `mv -T` sesuai izin operator. Validasi vhost sebelum reload. Jalankan restart berikut hanya bila masing-masing komponen berubah.

```bash
sudo nginx -t
sudo systemctl restart smarttraffic-dashboard
sudo systemctl reload nginx
sudo systemctl is-active smarttraffic-dashboard nginx
```

Restart Django diperlukan saat kode atau environment Django diganti. Reload Nginx diperlukan saat konfigurasi Nginx diganti. Rilis React saja tidak memerlukan restart Django. Jika kode AI di laptop diperbarui, lakukan restart proses AI pada jendela yang disepakati operator. Layanan Mosquitto dan InfluxDB tidak perlu di-restart untuk rilis DELTA.

## 6. Uji penerimaan dan rollback

- Periksa `GET /api/publik/kamera/` dan `GET /api/publik/status-lampu/` dari HTTPS. Verifikasi label, waktu data, warna, dan countdown terhadap prototipe meja. Pastikan countdown kedaluwarsa saat status berhenti. Jangan mengirim perintah lampu dari browser atau broker produksi.
- Akses `/#admin` tanpa sesi. Pastikan halaman meminta login dan `GET /api/instansi/kamera/` menghasilkan `401`. Uji akun petugas, login dengan CSRF, refresh, logout, dan sesi kedaluwarsa. Akun nonpetugas harus mendapat `403` pada API privat. Periksa cookie Secure dan cache API privat.
- Uji akses langsung JPEG/PNG/metadata dan MP4 dengan akun petugas. Verifikasi `206` untuk Range yang sah dan `401` setelah logout. Cocokkan ROI dan bbox dengan ID frame pengukuran. Uji kunjungan desktop/mobile, mode siang/malam, tampilan WebGL, data kosong, kamera terlambat, dan layanan sumber yang tidak terjangkau.
- Cocokkan tiga giliran dan timestamp WIB dengan satu baris riwayat. Pada flow baru, tag `status_event` memisahkan transisi yang jatuh pada milidetik sama. Uji filter dan CSV, ulangi rekap, dan pastikan refresh tidak menduplikasi data. Periksa log Django, Nginx, timer, dan status Compose sesudah aktivasi.

Jika staging atau produksi gagal, arahkan kembali root Nginx atau symlink ke build Vue sebelumnya, jalankan `sudo nginx -t`, lalu reload Nginx. Hentikan timer dengan `sudo systemctl disable --now smarttraffic-rekap-siklus.timer` bila rekap yang bermasalah. Pulihkan versi kode/unit Django sebelumnya dan restart jika diperlukan. Migrasi rekap menambah tabel; pertahankan tabel saat rollback kode jika rilis lama telah diuji kompatibel. Jika benar-benar harus memulihkan SQLite, hentikan semua penulis termasuk timer dan Django, simpan salinan database pascagagal, pulihkan cadangan tervalidasi dan izin file, lalu start Django serta verifikasi lagi. Pulihkan flow Node-RED dari cadangan hanya jika flow baru menyebabkan masalah. Ulangi pemeriksaan HTTP, media, login, MQTT, dan persistensi InfluxDB.

## Development lokal

Atur `DELTA_API_PROXY_TARGET=http://127.0.0.1:8000` saat menguji Django lokal dan sesuaikan origin Vite pada pengaturan CSRF Django uji. Jalankan `python backend/dashboard/manage.py test api --settings=situs.settings_uji` dan `node --test tests/traffic.test.js` dari folder React. Gunakan data uji dan akun petugas uji.
