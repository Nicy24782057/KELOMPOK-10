# Sprint 6 W12 dan W14 · Bukti Dhani

Paket ini mencatat pengukuran gabungan W12 dan pengujian W14 pada prototipe meja. Acuan repositori adalah commit [c58651d](https://github.com/Nicy24782057/KELOMPOK-10/commit/c58651d583dd067df43d871fd2ca81d48b69859e). Waktu rekaman dan arsip di bawah memakai WIB.

## W12 · Beban gabungan dan pemutaran MP4

- [Laporan review UJI-24](w12/Review-W12-UJI24.md) memakai run **20 Desember, 23.18–23.22 WIB**, sesi `boot-22b02129cedf`, giliran 5–16. Sebelas rencana valid diterima dalam **301–2.078 ms**. Satu giliran menjalankan cadangan **30,001 detik**. [Arsip pengukuran W12](../w12-pelengkap-20261220T161734Z/README.md).
- Operator mencatat MP4 diputar saat pengukuran. Tim mengonfirmasi bahwa fase dashboard cocok dengan lampu fisik saat diamati langsung. Video dashboard direkam setelah video alat dan memperlihatkan giliran 33–42 dari boot yang sama. Frame OBS pada [02:25](w12/obs-02m25s.jpg) dan [02:29](w12/obs-02m29s.jpg) memperlihatkan rekaman Pingit bergerak selama fase B hijau pada giliran 38. Sumber arsip `w12-bener.zip` berisi video asli dan log serial.
- [Run pembanding 21 Desember](w12/ringkasan-run-21-desember.json) memakai sesi `boot-b9763537948c`, giliran 509–520. Dari [12 giliran tersebut](w12/rekap-run-21-desember.csv), 11 respons valid memenuhi target dan satu giliran memakai cadangan. Metadata pemutaran pada halaman petugas tercatat `tidak_diketahui` untuk run pembanding. Keputusan penerimaan UJI-24 menunggu [review PM pada #36](https://github.com/Nicy24782057/KELOMPOK-10/issues/36).

## W14 · AI, perangkat dan pencatatan

Run `w14-20261221T141436366314Z` pada 21 Desember menggunakan sesi `boot-b9763537948c`. [Ringkasan W14](w14/ringkasan-w14.json).

| Pemeriksaan | Bukti yang dicatat |
|---|---|
| Runtime AI | [Lima skenario pada laptop Dhani](w14/hasil-ai.json) sesuai. MP4 Bugisan pada detik 515 menghasilkan ROI kosong valid dengan N/k=0. Stimulus sumber tidak terbuka, gagal dekode, ROI invalid dan frame kedaluwarsa memberikan alasan masing-masing. |
| InfluxDB | [Ekspor](w14/influx.csv) memuat 80 peristiwa. [Korelasi giliran](w14/korelasi-giliran.csv) memuat 8 rantai adaptif lengkap. [Metadata kueri](w14/influx.json) mencatat sesi dan jendela waktu. |
| Fallback dan pemulihan | [Korelasi broker dan serial](w14/korelasi.csv) mencatat waktu putus dan masuk kembali, berjarak 26,457 detik pada broker. [Jejak terpilih](w14/jejak-putus-pulih.csv) memperlihatkan C statis **30,001 detik** pada giliran 480 dan A kembali adaptif **14,001 detik** pada giliran 481. |
| Tampilan perangkat | Video W14 terbaru sekitar 03:17 menunjukkan C aktif dengan durasi terakhir 30 detik. Sekitar 03:43, panel menunjukkan giliran 481 dan A menjalankan 14 detik adaptif. Pada sesi terbaru video dan log digunakan bersama untuk UJI-18/19 dan mendukung pengecekan OLED UJI-20. [Video W14 terbaru](https://drive.google.com/file/d/1Bn0bkq7xias-nFLErML0arqoNMnNj8gf/view) |
| Unggahan media | Log mencatat 10 JPEG berhasil, A4/B4/C2. Probe HTTP Django mencatat 96 berhasil dan 3 gagal. [Ringkasan pencatatan ulang](w14/ringkasan-w14.json). |

Sesi W14 pembanding lebih awal tercatat dengan 94 peristiwa dan 11 rantai adaptif lengkap dalam ekspornya sendiri. Bukti UJI-21 formatter dari [sesi MQTT utama](../uji21-mqtt-20261221T112600Z-fc1c3e04/README.md) tetap menjadi rujukan untuk ROI kosong valid dan frame kedaluwarsa. [Video W14 pembanding](https://drive.google.com/file/d/1pyUw_oKjpjMTNjrG6Io1s3u77RERW6jc/view)

## UJI-16 dan UJI-17 · Penguncian rencana ESP32

Pengujian terpisah pada prototipe meja memakai fixture replay dan sesi `boot-aff0ed7d5e18`. Interval penerimaan dan penguncian dihitung dari stempel waktu perangkat.

| Kasus | Giliran | Hasil aktual |
|---|---:|---|
| UJI-16 · Rencana terlambat sebelum lock | 24 · C | Rencana diterima **4.408 ms** setelah trigger dan **3.593 ms** sebelum lock. ACK `accepted_candidate` dengan `response_target_met=false`. ID yang sama dikunci dan dijalankan adaptif selama **16,001 detik**. |
| UJI-17 · Dikirim pada status merah bersama | 26 · B | Laptop mengirim setelah menerima status merah bersama. ESP32 menerima rencana **29 ms setelah kuning siap mulai** dan menolaknya dengan `turn_locked`. Hijau statis yang sudah terkunci berlangsung **30,001 detik**. |
| UJI-17 · Rencana pada hijau aktif | 28 · A | Rencana diterima **659 ms setelah hijau mulai**. ESP32 menolaknya dengan `turn_mismatch`. Hijau statis berlangsung **30,001 detik**. |

Label skenario `UJI-17-merah-bersama` pada hasil asli menunjukkan pemicu pengiriman di laptop. Tahap penerimaan di ESP32 tercatat sebagai **kuning siap** pada rekap. Bukti ini mendokumentasikan penolakan setelah penguncian dan setelah hijau dimulai. Jika review mensyaratkan penerimaan selama merah bersama, subkasus tersebut masih perlu bukti.

[Rekap timing](uji16-17/rekap-timing.csv) · [Hasil alat uji asli](uji16-17/hasil-lock-asli.json) · [Cuplikan pesan MQTT](uji16-17/jejak-mqtt-terpilih.jsonl) · [Video perangkat](https://drive.google.com/file/d/1g5ngfsygb0dgTEDVrJ6B5O4QqtCFQlaE/view)

## Rekap pengujian

[Rekap seluruh kasus](../rekap-kasus-uji.csv) · [AI](../kasus-ai.csv) · [ESP32](../kasus-esp32.csv) · [MQTT](../kasus-mqtt.csv) · [Pencatatan dan OLED](../kasus-pencatatan-oled.csv)
