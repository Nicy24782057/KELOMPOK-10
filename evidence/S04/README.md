# Bukti dan catatan review Sprint 4

- **Project Manager** NICY (Nicy Putra Pratama)
- **Tanggal review** 10 Desember 2026
- **Kartu review** [Sprint 04, issue #22](https://github.com/Nicy24782057/KELOMPOK-10/issues/22)
- **Versi yang diperiksa** [`7deeb83`](https://github.com/Nicy24782057/KELOMPOK-10/commit/7deeb830c30cf1498a37f6d998528c13b107ed47)

## Minggu 6

**W06-T04 — Ringkasan bukti untuk ditinjau Nicy**

Ketiga sumber CCTV dibuka dan menghasilkan frame pada uji laptop. Dimensi snapshot dan frame live sesuai pemetaan A/B/C. Bukti ukur Google Maps tersedia untuk APPI 18 m, Pingit 36 m, dan Bugisan 30 m. Umur dalam buffer terukur saat uji. Umur sejak perekaman menunggu timestamp kamera. [Konfigurasi dan sumber](../../docs/operasional/konfigurasi-kamera.md) · [Hasil uji pembacaan](pemeriksaan-sumber.csv) · [Metadata sumber](../../data/metadata/sumber-rekaman.csv)

### Review PM W06-T04

| Fase | Lokasi | Panjang ROI | Lajur searah |
|---|---|---:|---:|
| A | Simpang APPI 2, Jl. Menteri Supeno | 18 m | 1 |
| B | Prapatan Pingit | 36 m | 2 |
| C | Simpang Sugeng Jeroni (Bugisan) 1 | 30 m | 2 |

**Keputusan review.** Sumber dan pemetaan A–C dapat dipakai untuk pengembangan. Tiga sumber lulus uji pembacaan dan pemeriksaan umur frame di buffer. Dasar waktu yang dipakai adalah waktu sejak frame diterima server karena waktu perekaman kamera belum tersedia. [Bukti ROI A](ukur-roi-A.webp) · [Bukti ROI B](ukur-roi-B.webp) · [Bukti ROI C](ukur-roi-C.webp)

**Tindak lanjut.** Bintang dan Ikrom mencocokkan ROI pada rekaman uji serta mencatat keterbatasan timestamp. NICY menyelaraskan panjang ROI fase A di Tabel 5.8 proposal dari 30 m ke 18 m sesuai acuan repo.

**Commit bukti W06** [`83386d7` pembacaan CCTV dan ROI](https://github.com/Nicy24782057/KELOMPOK-10/commit/83386d7838026d96926dceba37758b6c2fe57e00) · [`1731ac0` metadata dan arsip ROI](https://github.com/Nicy24782057/KELOMPOK-10/commit/1731ac0fb07abb8b97064593700260c805c6f675)

## Minggu 7

**W07-T05 — Pemeriksaan teknis pada salinan cadangan**

| Aspek | Hasil pemeriksaan |
|---|---|
| Kandidat dan konfigurasi | YOLO11s tercatat sebagai kandidat pengembangan. SHA-256 bobot dan setelan inferensi cocok dengan bukti uji Windows. [Manifest](../../models/manifest.csv) |
| Kelas kendaraan | Modul dan manifest memuat mobil, motor, bus, dan truk. Pemeriksaan fungsi menghitung satu unit per kotak yang memenuhi aturan ROI. [Modul deteksi](../../ai/deteksi_kendaraan.py) |
| Aturan ROI | Pemeriksaan fungsi mencakup titik tengah sisi bawah kotak di dalam, tepat pada batas, dan di luar poligon. Keluaran nol dicek pada frame tanpa deteksi. [Modul ROI](../../ai/penghitungan_roi.py) |
| Frame pembanding | Dimensi dan SHA-256 ketiga snapshot asli cocok dengan konfigurasi dan keenam baris pembanding. Versi ROI manual dan AI sama. Jumlah empat kelas manual cocok dengan total APPI 1, Pingit 12, dan Bugisan 23. [Pembanding manual](perbandingan-manual.csv) |
| Hasil evaluasi | Jumlah galat absolut pada tiga snapshot adalah 13 kendaraan untuk YOLO11n dan 6 untuk YOLO11s. Pada Bugisan, YOLO11s menghitung 18 dari acuan 23. Galat 21,74% berlaku untuk satu snapshot pengembangan. [Laporan evaluasi](../../docs/pengujian/pemeriksaan-awal-ai.md) |

**Tindak lanjut.** Bintang dan Ikrom membawa kasus becak dan motor di tepi ROI ke evaluasi data independen Sprint 06.

Snapshot pembanding tersedia di [A](snapshot-pengembangan/A.png), [B](snapshot-pengembangan/B.png), dan [C](snapshot-pengembangan/C.png). SHA-256 asli tercatat di konfigurasi dan CSV pembanding.

### Review PM W07-T05

**Keputusan review.** YOLO11s diterima sebagai model untuk pengembangan. Pada tiga snapshot pembanding, hitungan manual A/B/C adalah 1/12/23 dan hasil YOLO11s adalah 1/11/18. Jumlah galat absolutnya 6 kendaraan, dibandingkan 13 pada YOLO11n. Acuan manual dan AI memakai frame serta ROI yang sama. Empat kelas yang diperiksa adalah mobil, motor, bus, dan truk.

**Tindak lanjut.** Bintang mempertahankan versi bobot dan setelan pengembangan untuk integrasi. Ikrom dan Bintang menilai kembali galat per kamera pada data uji terpisah, termasuk Bugisan yang memiliki selisih 5 kendaraan pada snapshot pengembangan.

**Commit bukti W07** [`83386d7` implementasi dan evaluasi kandidat](https://github.com/Nicy24782057/KELOMPOK-10/commit/83386d7838026d96926dceba37758b6c2fe57e00) · [`15a1ace` acuan hitung manual](https://github.com/Nicy24782057/KELOMPOK-10/commit/15a1aceef941c09bd74ca47c46e41a0c48f38ceb)

## Minggu 8

### Review PM W08-T05

| CCTV | Pagi | Siang | Sore | Total kalibrasi |
|---|---:|---:|---:|---:|
| A — APPI 2 | 10 | 10 | 10 | 30 |
| B — Pingit | 10 | 10 | 10 | 30 |
| C — Bugisan | 10 | 10 | 10 | 30 |
| **Total** | **30** | **30** | **30** | **90** |

**Hasil pemeriksaan.** Terdapat 90 ID siklus unik dan semuanya cocok antara data observasi dan audit W08. Prosedur mengacu pada frame sebelum hijau untuk menetapkan kelompok kendaraan awal, kemudian menghitung waktu layanan sejak hijau dimulai. Pada Pingit pagi siklus 6, audit mencatat pencocokan lintas klip dengan waktu layanan 16 detik. Di Bugisan, rekap menandai empat frame dengan kendaraan terpotong pada batas bawah. [Data observasi](../../data/kalibrasi/observasi.csv) · [Audit W08](audit-W08-T01-90-siklus.csv) · [Rekap per CCTV](rekap-kalibrasi.csv)

**Keputusan review.** Dataset 90 siklus diterima sebagai masukan kalibrasi pengembangan. Target evaluasi independen tetap 45 siklus, yaitu 15 per CCTV yang terdiri dari masing-masing lima pagi, siang, dan sore. Metadata masih mencatat arsip hari rekaman uji sebagai tertunda. [Pembagian sampel](../../data/metadata/pembagian-sampel.csv)

**Tindak lanjut.** Ikrom memastikan identitas dan hari rekaman 45 siklus uji dapat ditelusuri dan berbeda dari hari kalibrasi sebelum evaluasi W13. NICY menyelaraskan target 45 siklus kalibrasi di kartu awal dan proposal dengan 90 siklus yang digunakan repo.

**Commit bukti W08** [`8c5c6c5` audit dan sinkronisasi 90 siklus](https://github.com/Nicy24782057/KELOMPOK-10/commit/8c5c6c5fb831f9fd47a923d8782e5d430a0b4026) · [`36a20ca` rekap kalibrasi](https://github.com/Nicy24782057/KELOMPOK-10/commit/36a20ca8364c4726c18b6a66cf4d4aa98f66264b) · [`d9b04af` pembagian kalibrasi dan uji](https://github.com/Nicy24782057/KELOMPOK-10/commit/d9b04af41d0b1e28b9b73685cf1c866dfbb6886a)

## Minggu 9

### Review PM W09-T06

| Pemeriksaan | Hasil review |
|---|---|
| Dasar parameter | K1/K2 diturunkan dari pusat klaster K-means per kamera. Kandidat durasi memakai waktu layanan dan P90. Cakupan pada rekap kalibrasi mencapai target 90% per kategori. Kategori tinggi di Pingit diwakili dua sampel sehingga perlu dicatat saat menilai keterwakilan. |
| Aturan backend | Pemeriksaan aturan durasi menghasilkan 64 dari 64 lulus secara offline. Bukti kasus tambahan mencakup antrean kosong terverifikasi sebagai layanan 0 detik, penyelesaian yang belum pasti, dan penolakan status kosong yang bertentangan dengan hitungan. |
| Kesesuaian AI, backend, dan ESP32 | Pemetaan kamera A–C dan ROI 18/36/30 m menjadi acuan konfigurasi. Durasi statis 27/18/12 detik pada konfigurasi cocok dengan firmware dan rekap Dhani. Uji lokal mencatat urutan A–B–C–A, kuning 3 detik, merah bersama 1 detik, serta satu putaran terukur 69,009 detik dari target 69 detik. |
| Kesiapan konfigurasi | Nilai minimum–maksimum 5–40 detik masih ditandai sementara dan konfigurasi masih berstatus draf. Persetujuan final dicatat sebelum konfigurasi tersebut dipakai untuk operasi atau evaluasi independen. |
| Kriteria pengujian | Revisi Ikrom W09-T05 menyelaraskan 39 ID kasus, UJI-01–UJI-39, dengan Bab 6 proposal. UJI-01 merujuk pemeriksaan perangkat dan UJI-02 merujuk pembacaan tiga CCTV. Rekap parameter memakai UJI-29 untuk pemisahan data, UJI-30 untuk K-means, UJI-31 untuk evaluasi kategori, dan UJI-34 untuk cakupan durasi. Versi 0.3 menjadi acuan pelaksanaan dan pencatatan hasil uji. |

Bukti [hasil kalibrasi](../../docs/kalibrasi/hasil-kalibrasi.md) · [konfigurasi kendali](../../configs/control.json) · [pemeriksaan aturan](pemeriksaan-aturan.csv) · [kasus antrean kosong](pemeriksaan-empty-verified.csv) · [uji statis lokal](pemeriksaan-statis-lokal.csv) · [rencana uji versi 0.3](../../docs/pengujian/rencana-uji.md) · [rekap parameter terbaru](rekap-parameter.csv)

**Keputusan review.** Hasil statis lokal Dhani memenuhi ruang lingkup W09-T04 dan layak **Done**. Penyelarasan nomor kasus dan rujukan rekap parameter pada W09-T05 sudah diperiksa. Persiapan integrasi S05 dapat dilanjutkan, dengan parameter draf sebagai acuan uji lokal. Penggunaan konfigurasi operasional dan evaluasi akhir mengikuti persetujuan parameter final.

| Tindak lanjut | PIC | Waktu |
|---|---|---|
| Tetapkan batas durasi dan versi parameter final. Catat hasil uji Dhani pada status statis lokal. Jika nilai berubah, cocokkan kembali firmware dan ulangi uji yang terdampak. | Putu, Dhani, NICY | Sebelum memakai konfigurasi final |
| Cocokkan langkah UJI-01 dengan pemetaan rakitan yang diuji. [Firmware](../../firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino) dan [dokumen perakitan](../../docs/perangkat/perakitan.md) memakai GPIO A 17/18/19, B 21/22/23, C 25/26/27, serta OLED SDA 32 dan SCL 33. | Ikrom, Dhani | Sebelum menjalankan UJI-01 |
| Verifikasi keterkaitan keluaran AI, rencana backend, dan durasi aktual ESP32 pada satu sesi integrasi dengan konfigurasi yang sama. | Bintang, Putu, Dhani, Ikrom | S05 W10 |

**Commit bukti W09** [`926259a` pemeriksaan antrean kosong](https://github.com/Nicy24782057/KELOMPOK-10/commit/926259a36d838cdd2c3269ba77e71db9a6cedd9a) · [`a3f3305` firmware dan bukti uji Dhani](https://github.com/Nicy24782057/KELOMPOK-10/commit/a3f3305e3ef08411ffa9afa7f16d81ea69a7ff80) · [`9a23475` log pelaporan](https://github.com/Nicy24782057/KELOMPOK-10/commit/9a23475bec1c8807d34a9165fd5ef33eacd6c421) · [`7deeb83` penyelarasan rencana uji dan rekap parameter Ikrom](https://github.com/Nicy24782057/KELOMPOK-10/commit/7deeb830c30cf1498a37f6d998528c13b107ed47)
