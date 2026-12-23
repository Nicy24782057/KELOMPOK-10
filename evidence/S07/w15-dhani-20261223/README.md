# W15 — Pemeriksaan bukti uji laptop Dhani

Temuan pada ekspor awal telah ditelusuri dengan field mentah. Lihat [penutupan W15 dan korelasi 6/6](penutupan/README.md). Dokumen ini menyimpan hasil pemeriksaan awal serta bukti fisiknya.

Pengambilan 23 Desember 2026, pukul 22.04.50–22.10.10 WIB. ESP32 `esp32-01`, sesi `boot-3f6e39076a77`. Input tiga MP4 lokal. Kendali `s05-replay-draft-v4`. Pengukuran meliputi YOLO11s confidence 0,25, jeda backend 90 detik, lalu YOLO11s confidence 0,15.

## Hasil yang terukur

| Kondisi | Giliran | Hijau aktual dari jam ESP32 | Respons dari trigger ke ACK |
| --- | --- | ---: | ---: |
| Acuan C | 663 | 8,001 detik | 1.225 ms |
| Acuan A | 664 | 14,001 detik | 676 ms |
| Acuan B | 665 | 17,001 detik | 1.544 ms |
| Cadangan A | 667 | 30,001 detik | — |
| Cadangan B | 668 | 30,001 detik | — |
| Cadangan C sebelum pulih | 669 | 30,001 detik | — |
| Kandidat A | 670 | 14,001 detik | 1.137 ms |
| Kandidat B | 671 | 17,001 detik | 594 ms |
| Kandidat C | 672 | 16,001 detik | 1.267 ms |

Acuan dan kandidat masing-masing memenuhi tiga giliran adaptif lengkap pada ESP32 menurut log backend. Keempat plan kandidat mendapat ACK dalam target 3.000 ms, termasuk giliran 673 dengan respons 779 ms. Status mulai dan akhir hijau 673 berada di luar bukti yang tersedia. Median waktu AI kandidat 125,234 ms dari empat pengukuran. Angka itu berbeda dari waktu trigger hingga ACK yang mencakup jalur komunikasi dan backend.

Untuk giliran 666, ekspor Influx mencatat status hijau 15,001 detik setelah logger backend acuan berhenti. Giliran 668 mulai ketika backend dijeda dan status akhir hijau terekam beberapa detik setelah batas jeda. Karena itu CSV hasil otomatis menandai batas akhir 668 kosong, sedangkan ekspor peristiwa lengkap memuat kedua batas. Pada sesi boot yang sama, giliran 669 masih statis dan 670–672 kembali adaptif. Durasi diukur dari selisih `esp_monotonic_ms` antara status `green_started` dan `yellow_started`. Konfigurasi sesi menetapkan durasi nominal dan target respons. Toleransi durasi belum diisi, sehingga selisih +1 ms dilaporkan sebagai pengukuran.

## Temuan pencatatan dan versi

- **Pencatatan 667 dan 670.** `green_started` giliran 670 ada pada JSONL backend, mode adaptif dengan plan dan measurement yang tepat. Pada ekspor Influx, kedua ID kosong pada peristiwa 670. Kedua ID justru muncul pada status statis 667. Audit mempertahankan angka asli **5 dari 6 rantai adaptif utama lengkap** dan mencatat perbedaan ini secara eksplisit. [Kueri field mentah](cek/README.md)
- **Identitas build.** Uji melaporkan Git HEAD lokal `308f8bb`. Hash kendali, profil kamera, dan **berkas sumber** firmware cocok dengan salinan CRLF dari commit `9c34fb7`. Hash `backend/kendali/penyedia.py` runtime berbeda dari versi GitHub dalam format LF maupun CRLF. Untuk mengaitkan hasil uji dengan commit GitHub, lampirkan sumber atau diff penyedia yang dipakai saat sesi. [Perbandingan hash](perbandingan-sha256.csv)
- **Batas inferensi.** Acuan dan kandidat mengambil frame pada posisi putar yang berbeda. Hasil menunjukkan perilaku integrasi dan waktu respons perangkat pada sesi ini. Akurasi kandidat tetap mengacu pada evaluasi snapshot terpisah dengan batasan data W13 yang sudah dicatat.

[Lembar audit per giliran](audit-giliran-w15.csv) · [Rekap per PIC](rekap-tindak-lanjut-w15.csv) · [Ekspor asli](asli/ringkasan.json)

## Bukti visual dan sinkronisasi dashboard

| Posisi dalam video | Yang terlihat |
| --- | --- |
| 02:05 | Terminal menunjukkan jeda 90 detik. LED A hijau dan OLED menampilkan mode statis. Kartu kamera masih menampilkan rencana hasil pengukuran sebelumnya. [Cuplikan](visual/w15-02m05s-cadangan.jpg) |
| 04:35 | LED C hijau dan OLED menampilkan mode adaptif. Kartu A dan B menampilkan hitungan kandidat 16 dan 11 kendaraan. Kartu C masih menampilkan 14 kendaraan dan rencana 15 detik, sama dengan hasil acuan 666. Jejak perangkat kandidat C 672 mencatat 17 kendaraan dan 16,001 detik hijau. Label rekaman terlihat “Belum sinkron”. [Cuplikan](visual/w15-04m35s-adaptif.jpg) |
| 04:53 | Terminal sudah menampilkan ringkasan akhir. Kartu C masih terlihat menampilkan rencana 15 detik. |

Log laptop melaporkan unggahan JPEG pengukuran kandidat C berhasil pada 22.09.41 WIB. Tampilan video memperlihatkan bahwa unggahan JPEG dan pembaruan rencana pada kartu kamera perlu diverifikasi secara terpisah. Untuk menelusuri pembaruan kartu C, cocokkan ID pengukuran `41a3362bddac4195b017d60d0250454d` dan plan `plan-boot-3f6e39076a77-672` pada data yang dibaca dashboard. Akar keterlambatan tampilan belum ditetapkan.

[Rekaman W15](https://drive.google.com/file/d/13t4g24avLYiMi1Qaap3ti4UN7dEf65mW/view)
