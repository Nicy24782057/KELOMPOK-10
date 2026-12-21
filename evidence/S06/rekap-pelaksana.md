# Sprint 6 — Serah hasil Rizky, Putu, Dhani, dan Ikrom

Paket ini memakai `main` pada `d43a007` sebagai acuan dan menggabungkan arsip tim dengan hasil uji lokal. Jalankan validasi awal dari laptop Dani pada prototipe. Catatan penerimaan sprint tetap di kartu Nicy.

| Minggu | Hasil tersedia | Penyelesaian oleh PIC |
| --- | --- | --- |
| W12 | [Kondisi uji](kondisi-pengujian.md), [12 giliran](w12-awal-20261220T141530Z/rekap-w12.csv), [waktu AI](waktu-ai.csv), [waktu backend](waktu-backend.csv), [respons ESP32](respons-esp32.csv), dan sampel [Windows](sumber-daya.csv) serta [VPS](sumber-daya-vps.csv). | Putu menyiapkan run pelengkap bersama Rizky, Dhani, dan Ikrom. Catat versi firmware yang terpasang, buktikan pemutaran MP4 pada halaman petugas dan hubungkan waktu tiap PIC dengan satu run dan nomor giliran. |
| W13 | [Audit pemisahan tanggal dan format pengamatan](../../data/uji/README.md) serta [skrip evaluasi](../../tests/performance/evaluasi_sampel.py). Realisasi 0 dari 45 siklus. | Ikrom menyiapkan rekaman independen dan acuan manual, Rizky mengukur frame yang sama, Putu mencocokkan kategori dan cakupan layanan memakai versi parameter yang dicatat. |
| W14 | [Rekap 39 kasus](rekap-kasus-uji.csv), [kasus AI](kasus-ai.csv), [kasus MQTT](kasus-mqtt.csv), [kasus ESP32](kasus-esp32.csv), [OLED/pencatatan](kasus-pencatatan-oled.csv) serta [log uji lokal](w14-uji-lokal-dan-telusur/). | Lanjutkan kasus perangkat dan layanan aktual yang bukti lengkapnya belum terpasang, termasuk skenario lock, OLED, restart pencatatan, dan akses dashboard sesuai versi deployment. |

## Mengambil dan mengekspor sesi pelengkap W12

Gunakan `ukur_w12.py` dari paket yang sudah dipakai tim, `SmartTraffic-W12-Otomatis-MP4.zip`. Putar rekaman di halaman petugas sepanjang pengukuran dan rekam bukti yang memuat identitas sesi serta waktu pemutaran. Pakai opsi `--mp4-petugas ya` sesuai pengamatan dan isi identitas firmware yang benar-benar terpasang.

```powershell
py .\ukur_w12.py --repo 'D:\KELOMPOK-10' --sumber mp4 --giliran 12 --mp4-petugas ya --firmware 'VERSI-FIRMWARE-TERPASANG'
```

Jalankan ekspor dari repo dengan mengganti `ID-RUN-BARU` sesuai folder hasil. Ekspor mendukung arsip ZIP atau folder hasil sesi. Berkas sumber daya dipotong ke jendela giliran. Simpan keluaran run pelengkap pada folder baru agar run awal bisa diaudit.

```powershell
py tests/performance/ekspor_bukti_w12.py --sumber 'data\outputs\w12\ID-RUN-BARU' --keluaran 'evidence\S06\ID-RUN-BARU'
```

Sertakan bukti pemutar dashboard, versi firmware, dan cuplikan log serial untuk keterlacakan. Jika suatu percobaan belum punya pasangan ID, pertahankan statusnya dalam rekap.

## Pengambilan sampel W13

Ikrom memilih 5 siklus pagi, 5 siang, dan 5 sore per kamera dari hari di luar tanggal kalibrasi. Catat tanggal yang tampil di rekaman, frame acuan sebelum hijau, hitungan manual dalam ROI, dan status kelompok antrean awal. Rizky dan Putu melengkapi hasil pada baris yang sama. Jalankan evaluasi ketika sampel dan pasangan AI tersedia.

```powershell
py tests/performance/evaluasi_sampel.py
```

## Mengulang pemeriksaan W14

Uji lokal memakai input terkontrol. Pengujian perangkat, layanan VPS, dan tampilan dashboard aktual tetap direkam per skenario di [rencana uji](../../docs/pengujian/rencana-uji.md). Gunakan prototipe dan lingkungan uji khusus untuk skenario gangguan.

```powershell
py -m unittest discover -s tests/integration -v
py -m unittest discover -s ai/tests -v
py -m unittest discover -s backend/kendali/tests -v
```

Simpan video atau jejak GPIO untuk timing dan OLED, pasangan kueri InfluxDB untuk persistensi, serta hasil pemantauan yang dapat direkonsiliasi melalui satu ID pengukuran. [Laporan fungsi dan gangguan](../../docs/pengujian/fungsi-gangguan-keamanan.md) mencatat batas bukti yang tersedia saat ini.

## Bukti pelengkap W12 dan W14

[Laporan dan bukti Dhani](dhani-w12-w14-20261221/README.md) mencakup koreksi urutan perekaman W12, hasil W14 terbaru, serta UJI-16 dan UJI-17 dari ESP32 fisik. Keputusan penerimaan W12 tetap tercatat di kartu review PM.
