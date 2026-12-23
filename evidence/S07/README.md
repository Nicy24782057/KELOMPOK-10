# Sprint 7 — W15-T02 Rizky Bintang Fadilah

**Status** Bukti W15-T02 siap direview setelah diunggah. Kandidat YOLO11s confidence 0,15 telah menjalani pengujian fungsional lokal. Pengesahan akurasi dan pengukuran pada laptop Dhani bersama ESP32 fisik masih terbuka.

| Bukti | Isi |
| --- | --- |
| [Audit model](w15-t02-yolo/README.md) | Perbandingan YOLOv8s, YOLO11s, dan YOLO26s. |
| [Seleksi snapshot](w15-t02-snapshot/README.md) | Perbandingan confidence, resolusi, model medium, dan NMS. |
| [Regresi MQTT](w15-t02-mqtt/README.md) | YOLO, backend aktual, MQTT loopback, simulator ESP32, dan JPEG yang sesuai dengan ID frame. |
| [Riwayat perubahan](w15-t02-mqtt/RIWAYAT-PERUBAHAN.md) | Perubahan kode lengkap, konfigurasi kandidat, dan manifest. |

Ekstrak isi ZIP ke root repo pada cabang kerja yang memuat commit dasar `aa769650ab88524cc1617996a166d500a8f3e380`. Cek `git status --short` dan perubahan tiga berkas repo yang diperbarui sebelum commit. Konfigurasi kendali yang aktif dan firmware berada pada berkas proyek yang sudah ada. Profil kandidat disediakan pada `configs/mqtt/backend.s07-w15-t02-kandidat.json` untuk uji terisolasi.

Judul commit usulan

```
S07-W15-T02: Uji ulang YOLO11s pada snapshot dan MQTT
```

[Kartu W15-T02](https://github.com/Nicy24782057/KELOMPOK-10/issues/43)

## Penutupan W15

[Laporan penutupan dan bukti 6/6 rantai adaptif](w15-dhani-20261223/penutupan/README.md) merangkum koreksi pencatatan, pengujian lokal, dan cek dashboard setelah deploy. [Rekap per PIC](verifikasi-perbaikan.csv) mencatat hasil T02–T06.
