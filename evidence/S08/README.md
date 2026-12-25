# Sprint 8 — Review PM Minggu 16

**PIC** Nicy Putra Pratama  
**Tugas** [S08-W16-T06 — Review paket akhir dan catat pelaksanaan serah terima](https://github.com/Nicy24782057/KELOMPOK-10/issues/46)  
**Paket yang diperiksa** [`main` commit `bed69a8`](https://github.com/Nicy24782057/KELOMPOK-10/commit/bed69a8b6708c6dff134559dd7a68e30b95811e6)  
**Status** Paket teknis siap disahkan PM. Pelaksanaan dan hasil serah terima dicatat pada berita acara.

## Review PM

| Tugas dan PIC | Hasil pemeriksaan | Rekomendasi |
| --- | --- | --- |
| W16-T01 · Bintang | Modul, manifest YOLO, dan panduan AI tersedia. Log demo mencatat Windows, RTX 2050, CUDA 12.6, YOLO11s dengan confidence 0,25, dan tiga MP4 lokal. [Bukti AI](w16-t01/README.md) · [Lingkungan demo](w16-dhani-20261224/lingkungan-ai-w16.json) | Layak Done |
| W16-T02 · Putu | Panduan VPS, MQTT/TLS, operasi, pencadangan, dan pemulihan tersedia. Log sesi mencatat layanan aktif. Pada giliran 114, panel petugas kamera C, rencana, dan status ESP32 menunjukkan hijau 15 detik. [Panduan operasi](../../docs/serah-terima/panduan-operasi.md) · [Bukti integrasi](w16-dhani-20261224/README.md) | Layak Done |
| W16-T03 · Dhani | Firmware, panduan perangkat, foto, dan rekaman demo tersedia. Pada boot yang sama, prototipe beralih dari adaptif ke cadangan nominal 30 detik, lalu kembali adaptif. Lampu dan OLED terlihat pada rekaman. [Foto](prototipe-final.jpg) · [Demo](demonstrasi-final.mp4) · [Rekap giliran](w16-dhani-20261224/rekap-giliran-w16.csv) | Layak Done |
| W16-T04 · Ikrom | Laporan akhir, rekap W13–W16, panduan gabungan, README repositori, dan indeks paket tersedia. Laporan mencantumkan sumber MP4 dan konfigurasi yang dipakai dalam demo. [Laporan akhir](../../docs/laporan/laporan-akhir.docx) · [Rekap versi akhir](../../docs/pengujian/hasil-versi-akhir-w16.md) | Layak Done |
| W16-T05 · Ikrom | Jadwal pemeriksaan server dan perangkat, pembagian penanganan gangguan, serta format log maintenance tersedia. [Panduan maintenance](../../docs/serah-terima/panduan-maintenance.md) · [Format log](../../docs/serah-terima/template-log-maintenance.csv) | Layak Done |

## Kesesuaian paket dengan demo W16

Demo 24 Desember 2026 menggunakan tiga rekaman MP4. Laptop Windows menjalankan AI dan backend kendali. VPS Ubuntu menjalankan broker, pencatatan, dan dashboard. ESP32 mengendalikan lampu prototipe dan OLED. Log sesi mencatat **8/8 ACK dalam target 3.000 ms** dan **6/6 rantai adaptif utama** dapat ditelusuri. Identitas versi laptop, VPS, dan ESP32 tercantum dalam indeks dan metadata sesi. [Bukti demo W16](w16-dhani-20261224/README.md) · [Indeks paket](../../docs/serah-terima/paket-serah-terima.md)

## Batas penggunaan dan pemeliharaan

- Hasil W16 berlaku untuk demonstrasi prototipe. Konfigurasi kendali di repositori berstatus `draft_unverified`. Target galat hitungan maksimal 10% per CCTV belum tercapai pada evaluasi yang dilaporkan. [Rekap pengujian dan keterbatasan](../../docs/pengujian/hasil-versi-akhir-w16.md)
- Panduan menetapkan acuan maintenance **12 bulan sejak tanggal serah terima aktual**. Putu menangani layanan VPS dan cadangan data, Dhani menangani perangkat, Bintang menangani AI dan sumber video, serta Ikrom menelusuri pencatatan dan bukti gangguan. Catat pemeriksaan dan tindak lanjut pada log maintenance. [Panduan maintenance](../../docs/serah-terima/panduan-maintenance.md)

## Pengesahan dan pelaporan

1. Sahkan rekomendasi W16-T01 sampai W16-T05 pada checklist paket.
2. Isi tanggal, pihak yang hadir, paket yang diserahkan, dan keputusan penerima pada [berita acara](../../docs/serah-terima/berita-acara.md) saat serah terima berlangsung.
3. Catat URL commit pelaporan W16 pada [kartu #46](https://github.com/Nicy24782057/KELOMPOK-10/issues/46) setelah dokumen PM diunggah. Tutup W16-T06 setelah hasil serah terima tercatat.

**URL commit pelaporan W16** [Diisi setelah commit pelaporan diunggah]
