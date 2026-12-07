# Bukti dan catatan review Sprint 4

## Minggu 6

**W06-T04 — Ringkasan bukti untuk ditinjau Nicy**

Ketiga sumber CCTV dibuka dan menghasilkan frame pada uji laptop. Dimensi snapshot dan frame live sesuai pemetaan A/B/C. Bukti ukur Google Maps tersedia untuk APPI 18 m, Pingit 36 m, dan Bugisan 30 m. Umur dalam buffer terukur saat uji. Umur sejak perekaman menunggu timestamp kamera. [Konfigurasi dan sumber](../../docs/operasional/konfigurasi-kamera.md) · [Hasil uji pembacaan](pemeriksaan-sumber.csv) · [Metadata sumber](../../data/metadata/sumber-rekaman.csv)

## Minggu 7

**W07-T05 — Pemeriksaan teknis pada salinan cadangan**

| Aspek | Hasil pemeriksaan |
|---|---|
| Kandidat dan konfigurasi | YOLO11s tercatat sebagai kandidat pengembangan. SHA-256 bobot dan setelan inferensi cocok dengan bukti uji Windows. [Manifest](../../models/manifest.csv) |
| Kelas kendaraan | Modul dan manifest memuat mobil, motor, bus, dan truk. Pemeriksaan fungsi menghitung satu unit per kotak yang memenuhi aturan ROI. [Modul deteksi](../../ai/deteksi_kendaraan.py) |
| Aturan ROI | Pemeriksaan fungsi mencakup titik tengah sisi bawah kotak di dalam, tepat pada batas, dan di luar poligon. Keluaran nol dicek pada frame tanpa deteksi. [Modul ROI](../../ai/penghitungan_roi.py) |
| Frame pembanding | Dimensi dan SHA-256 ketiga snapshot asli cocok dengan konfigurasi dan keenam baris pembanding. Versi ROI manual dan AI sama. Jumlah empat kelas manual cocok dengan total APPI 1, Pingit 12, dan Bugisan 23. [Pembanding manual](perbandingan-manual.csv) |
| Hasil evaluasi | Jumlah galat absolut pada tiga snapshot adalah 13 kendaraan untuk YOLO11n dan 6 untuk YOLO11s. Pada Bugisan, YOLO11s menghitung 18 dari acuan 23. Galat 21,74% berlaku untuk satu snapshot pengembangan. [Laporan evaluasi](../../docs/pengujian/pemeriksaan-awal-ai.md) |

**Tindak lanjut.** Bawa kasus becak dan motor di tepi ROI ke peninjauan Nicy. Uji representatif per kamera mengikuti tahap evaluasi data independen. Status peninjauan tim menunggu Nicy. URL commit dicantumkan setelah hasil salinan cadangan masuk ke repo tim.

Snapshot pembanding tersedia di [A](snapshot-pengembangan/A.png), [B](snapshot-pengembangan/B.png), dan [C](snapshot-pengembangan/C.png). SHA-256 asli tercatat di konfigurasi dan CSV pembanding.
