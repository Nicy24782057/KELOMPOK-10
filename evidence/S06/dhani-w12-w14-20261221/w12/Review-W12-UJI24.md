# Sprint 6 W12 · Review uji beban gabungan

**UJI-24 · Siap untuk review**  
**Run** `w12-20261220T161734Z` · **Sesi** `boot-22b02129cedf` · **Perangkat** `esp32-01`

Pengukuran 20 Desember 2026 berlangsung **23.18.15,657–23.22.24,424 WIB**, mencakup giliran **5–16**. AI memakai rekaman MP4 lokal dengan pemanasan GPU tercatat. Backend berjalan pada laptop Windows, layanan pendukung pada VPS Ubuntu, dan waktu respons diperoleh dari jam ESP32. Konfigurasi kendali `s05-replay-draft-v4` dan sidik berkas tercatat sama sebelum dan sesudah sesi. [Kondisi dan arsip W12](https://github.com/Nicy24782057/KELOMPOK-10/blob/c58651d583dd067df43d871fd2ca81d48b69859e/evidence/S06/w12-pelengkap-20261220T161734Z/README.md)

## Hasil per PIC

| PIC | Pemeriksaan | Hasil |
|---|---|---|
| Rizky | Waktu AI per kamera | 11 pengukuran cocok dengan giliran sasaran. Median total A **170,662 ms** (4), B **146,483 ms** (3), dan C **240,878 ms** (4). Satu pengukuran B terjadi di giliran 17 dan berada di luar jendela analisis. |
| Putu | Backend hingga publikasi rencana | 11 rencana diterbitkan dalam **96–427 ms**, median **235 ms**. |
| Dhani | Respons dan durasi ESP32 | 11 dari 12 giliran menerima rencana valid dalam **301–2.078 ms**, median **826 ms**. Satu giliran tanpa rencana mendapat penolakan `session_unknown` dan menjalankan hijau statis **30,001 detik**. Seluruh 11 durasi adaptif berbeda **+1 ms** dari rencana menurut jam ESP32. |
| Ikrom | Beban laptop Windows | **72 sampel**. CPU median **48%**, puncak **77%**. RAM terpakai puncak **14,92/15,82 GiB**. Penghitung mesin GPU tersibuk mencapai **67%**. |
| Ikrom | Beban VPS Ubuntu | **124 sampel**. CPU median **11,505%**, puncak **38,19%**. RAM terpakai puncak **0,64/1,92 GiB**. |

Target 3.000 ms terpenuhi oleh **semua 11 respons valid dari 12 giliran**. Giliran yang memakai cadangan tetap tercatat dalam total percobaan. Laptop menyelesaikan sesi dengan ruang RAM tersisa sekitar **0,90 GiB** pada puncak pemakaian. Penilaian ini berlaku untuk konfigurasi dan beban MP4 lokal pada run tersebut. [Rekap 12 giliran](https://github.com/Nicy24782057/KELOMPOK-10/blob/c58651d583dd067df43d871fd2ca81d48b69859e/evidence/S06/w12-pelengkap-20261220T161734Z/rekap-w12.csv)

## Bukti pemutaran MP4 dan kecocokan dengan alat

Tim mengonfirmasi bahwa status fase pada dashboard cocok dengan lampu fisik saat diamati langsung. Video dashboard direkam setelah perekaman alat. Karena itu, video memperlihatkan giliran yang berbeda meski berasal dari boot ESP32 yang sama. Kecocokan fase pada saat uji dicatat berdasarkan pengamatan langsung tim.

- **Selama giliran yang diukur**, operator menetapkan `mp4_petugas=ya`. Nilai `mp4_playing=ya` pada 72 sampel Windows merekam deklarasi tersebut. Pemutaran di dashboard belum teramati langsung pada video untuk giliran 5–16.
- **Video OBS `UJI-24-Dashboard-MP4.mkv` di dalam `w12-bener.zip`** menunjukkan ID boot yang sama pada giliran 33–42. Pada **02:25–02:29** terlihat rekaman Pingit bergerak saat penanda fase B hijau aktif. Pada **03:45** terlihat giliran 42. Sekitar **03:52** sempat muncul label playback `Rekaman berjalan · Belum sinkron`. Video OBS menjadi bukti visual pelengkap pada boot yang sama.
- **Run 21 Desember giliran 509–520** merupakan pengukuran tambahan. Metadata playback petugas pada run itu tercatat `tidak_diketahui`. Tiga video pada folder Drive terbaru berkaitan dengan sesi W14 dan UJI-16/17. [Indeks video Drive](https://drive.google.com/drive/u/0/folders/1AUdetb4dKoYCsqrpQWnvMd4xcJGeI_2l)

## Keputusan untuk review W12

Ajukan log giliran 5–16, deklarasi operator saat pengukuran, dan video pelengkap pada boot yang sama. Sertakan konfirmasi tim bahwa fase dashboard cocok dengan lampu fisik saat diamati langsung, serta bahwa video dashboard direkam setelah video alat. Nicy perlu mencatat keputusan penerimaan **UJI-24** berdasarkan bukti tersebut. Jika bukti visual pada jendela pengukuran diperlukan, Ikrom dapat melampirkan potongan OBS 20 Desember sekitar **23.18–23.22 WIB** yang menunjukkan pemutaran dan ID sesi atau nomor giliran. Status penerimaan tetap **menunggu review** sampai keputusan tercatat. [Kartu review W12 #36](https://github.com/Nicy24782057/KELOMPOK-10/issues/36) · [Kriteria UJI-24](https://github.com/Nicy24782057/KELOMPOK-10/blob/c58651d583dd067df43d871fd2ca81d48b69859e/docs/pengujian/rencana-uji.md#uji-24--beban-server-gabungan)
