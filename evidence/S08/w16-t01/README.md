# W16-T01 — Persiapan modul dan panduan AI

PIC Rizky Bintang Fadillah. Paket disusun dari `main` pada commit `5acc110b589290707da9a999be96bebb4dc278ea`. Sprint 7 sudah direview menurut konfirmasi tim. Data uji utama yang dibawa ke W16 adalah sesi tiga MP4 lokal dan ESP32 Dhani tanggal 23 Desember 2026.

| Komponen | Hasil |
| --- | --- |
| Kode | `ai.hitung_snapshot` menerima `--conf` untuk mereproduksi 0,25 dan 0,15. Nilai default CLI 0,25. `ai.catat_lingkungan` mencatat verifikasi bobot, versi paket, perangkat, profil kamera, dan setelan inferensi untuk demo. |
| Bobot | YOLO11s aset Ultralytics v8.4.0 dengan SHA-256 `85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5`. Manifest mencatat kedua profil uji fisik W15 beserta sumber buktinya. |
| Konfigurasi | Profil utama repo memakai 0,25. Profil 0,15 telah diuji secara fisik dan berstatus kandidat. Dokumentasikan profil yang dipakai saat demo W16 pada laporan lingkungan. |
| Panduan AI | [Instalasi](../../../docs/serah-terima/panduan-instalasi.md), [operasi](../../../docs/serah-terima/panduan-operasi.md), dan [gangguan](../../../docs/serah-terima/penanganan-gangguan.md). |

## Validasi 24 Desember 2026

1. Lingkungan Linux CPU dengan Python 3.12.16, Torch 2.7.1, Torchvision 0.22.1, Ultralytics 8.4.189, dan OpenCV 5.1.0 lulus pemeriksaan paket serta 13 tes AI repo.
2. Pemeriksaan konfigurasi backend acuan dan kandidat lulus dengan parameter draf pada mode pemeriksaan. Profil ROI A, B, dan C berhasil dibaca.
3. Uji snapshot memakai frame ROI kosong Jeroni dari bukti W15, yang disamakan resolusinya menjadi 1920 × 1080 untuk profil C. Kedua confidence menghasilkan pengukuran valid dengan 0 kendaraan. Input versi 1280 × 720 memicu alasan ketidaksesuaian dimensi. Ambang di luar rentang juga ditolak oleh CLI. [Hasil snapshot](smoke-snapshot.csv) · [Frame sumber W15](../../S07/w15-t02-mqtt/fixtures/jeroni-roi-kosong.png)

Catatan lingkungan Linux pada folder ini berasal dari salinan berkas commit dasar tanpa metadata `.git`, sehingga kolom commit di JSON kosong. Pengujian ini memeriksa fungsi snapshot dan konfigurasi. Versi GPU/CUDA laptop Windows serta profil efektif saat demonstrasi dicatat dengan `ai.catat_lingkungan` pada laptop Dhani. Pengujian snapshot ini memakai frame uji yang sudah ada dan tidak menambahkan klaim akurasi independen. [Sesi fisik W15](../../S07/w15-dhani-20261223/penutupan/README.md) · [Kartu #48](https://github.com/Nicy24782057/KELOMPOK-10/issues/48)
