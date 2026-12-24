# Panduan maintenance SmartTraffic

Gunakan [log maintenance](template-log-maintenance.csv) sejak serah terima. Gunakan jadwal ini sebagai acuan maintenance selama 12 bulan sejak tanggal serah terima. Sesuaikan frekuensi pemeriksaan dengan jadwal operasi yang disepakati tim.

| Frekuensi | Pemeriksaan | PIC teknis | Catat |
| --- | --- | --- | --- |
| Sebelum demo | Status broker dan dashboard, boot ESP32, OLED, jalur A–B–C, media dan konfigurasi yang akan dipakai | Putu, Dhani, Rizky | Commit dan versi, sesi/giliran, satu rantai lengkap |
| Mingguan saat dipakai | Ruang disk, status container dan unit, umur data terbaru, TLS, pencadangan basis data | Putu | Hasil pemeriksaan, identitas backup, dan anomali |
| Bulanan saat dipakai | Volume dan log, hasil restore terisolasi, kabel USB, LED, sambungan OLED, pembacaan frame A/B/C dan ROI | Putu, Dhani, Rizky | Tanggal, komponen, bukti perubahan dan tindak lanjut |
| Setelah perubahan | Cocokkan versi laptop, VPS dan firmware. Uji ulang fungsi yang berubah dan periksa korelasi dari trigger sampai hijau aktual | PIC terkait dan Ikrom | Versi lama/baru, hasil, lingkup uji dan celah bukti |

## Cadangkan dan periksa pemulihan server

1. Simpan backup InfluxDB 2.x secara berkala memakai `influx backup` dengan kredensial operator yang berwenang. Periksa CLI dan versi server sebelum menjalankan. Contoh di bawah memakai konfigurasi CLI aktif dalam container. Untuk otorisasi yang belum tersedia, operator menyiapkannya lewat mekanisme rahasia setempat.
2. Simpan juga flow Node-RED, konfigurasi aktif, inventaris media dan isi volume sesuai kebutuhan pemulihan. Kredensial Node-RED terenkripsi bergantung pada kunci runtime, sehingga sertakan material pemulihan tersebut hanya pada cadangan privat terenkripsi. Simpan daftar volume dan hash arsip terpisah. Terapkan akses pengguna terbatas pada seluruh cadangan.
3. Verifikasi arsip dapat dibaca. Lakukan `influx restore` hanya ke lingkungan uji terisolasi. Cocokkan bucket `traffic`, retensi, jumlah record, dan korelasi beberapa sesi/giliran terhadap ekspor sebelum backup. Catat tanggal restore dan hasil. UJI-22 mengukur persistensi restart. Restore dari arsip dicatat sebagai pemeriksaan terpisah.

```bash
umask 077
wadah=kelompok10-influxdb
tujuan="$HOME/backup-smarttraffic/influx-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$tujuan" || exit 1
sementara=$(docker exec "$wadah" mktemp -d /tmp/smarttraffic-backup.XXXXXX) || exit 1
docker exec "$wadah" influx backup "$sementara" || exit 1
docker cp "$wadah:$sementara/." "$tujuan/" || exit 1
printf 'Cadangan tersalin ke %s\n' "$tujuan"
```

Setelah membuat dan memeriksa salinan, bersihkan direktori sementara khusus backup tersebut di container. Dokumentasi CLI [backup InfluxDB](https://docs.influxdata.com/influxdb/v2/reference/cli/influx/backup/) dan [restore InfluxDB](https://docs.influxdata.com/influxdb/v2/reference/cli/influx/restore/).

## Tangani laporan gangguan

1. Catat waktu WIB, pemeriksa, gejala, komponen, versi, sesi/giliran dan lokasi bukti. Hubungkan ID insiden bila sudah ada.
2. Arahkan ke Dhani untuk GPIO, timer atau OLED, Putu untuk backend/broker/VPS, Rizky untuk frame/ROI/YOLO, dan Ikrom untuk korelasi, pencatatan dan bukti.
3. Simpan log sebelum memperbaiki. Catat tindakan, ulangi skenario yang terdampak dan isi tindak lanjut. Pilih status `terbuka`, `diproses`, atau `terverifikasi` berdasarkan hasil pemeriksaan.
