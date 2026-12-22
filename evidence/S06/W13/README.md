# Sprint 6 · W13 — Laporan akhir evaluasi SmartTraffic

Paket ini memuat 45 siklus uji tanggal **22 Desember 2026 WIB**, masing-masing 15 dari APPI 2, Pingit, dan Sugeng Jeroni. Sumber kalibrasi mencatat 311 siklus pada 3 November, 11 Desember, dan 12 Desember 2026. Hash sumber kalibrasi cocok dengan versi yang dicatat pada ketiga fase. **Hasil pengujian siap direview.** Ada temuan galat hitungan dan cakupan yang belum mencapai sasaran.

## Ringkasan hasil

| Kamera | Frame diproses | Pasangan hitungan | MAE kendaraan/frame | E_N | Kategori cocok | Cakupan durasi kategori manual | Cakupan durasi keluaran AI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| APPI 2 | 15/15 | 14 | 12,71 | 58,55% | 0/15 | 7/15 | 2/15 |
| Pingit | 15/15 | 4 | 6,25 | 44,64% | 2/4 | 4/4 | 4/4 |
| Jeroni | 15/15 | 15 | 3,33 | 19,53% | 7/15 | 15/15 | 15/15 |
| Total | 45/45 | 33 | 7,67 | 41,07% | 9/34 | 26/34 | 21/34 |

E_N adalah jumlah galat absolut dibagi total kendaraan manual pada pasangan hitungan, dikali 100%. MAE adalah jumlah galat absolut dibagi jumlah pasangan hitungan. Ketiga kamera berada di atas sasaran E_N **maksimal 10% per kamera**. Seluruh 34 pasangan kategori memiliki waktu layanan yang dipakai dalam rekap. Cakupan durasi keluaran AI adalah **21/34 (61,76%)**.

Sasaran cakupan **minimal 90%** dinilai per kamera dan kategori manual. APPI 2 berada di bawah sasaran pada kategori sedang (5/10 dengan durasi kategori manual, 1/10 dengan durasi AI) dan tinggi (2/5 dengan durasi kategori manual, 1/5 dengan durasi AI). Cakupan Pingit dan Jeroni tercapai pada pasangan rendah dan sedang yang terukur. Kategori yang tidak mempunyai pasangan dibiarkan kosong.

## Acuan yang disinkronkan

- **APPI 2.** CSV memakai catatan pengamatan yang diterima pengguna, termasuk waktu layanan 13–33 detik dan penyelesaian pada hijau pertama sesuai form. Waktu layanan dihitung dari awal hijau di form sampai jam pelintas terakhir. Awal hijau diperkirakan dari gerak antrean dan akhir hijau tidak terukur. Empat belas siklus punya total manual angka tunggal. Pagi 03 tetap memiliki rentang **18–19 kendaraan**, sehingga hanya masuk pembandingan kategori dan cakupan. Kedua batas rentang memperoleh kategori sedang, dengan durasi 25 detik. Catatan dan label asal disimpan di kolom audit CSV. Pemeriksaan visual terbatas menggunakan cuplikan form dan frame hasil ekstraksi. Pada contoh Sore 02 terdapat perbedaan cap detik antara cuplikan form dan frame ekstraksi. Pasangan APPI menggunakan offset rekaman yang tercantum pada form.
- **Pingit.** Lima siklus siang dipakai, tiga sebelum jeda rekaman dan dua setelahnya. Empat dari 15 siklus punya angka pembanding yang memenuhi syarat. Sebelas lainnya memiliki batas bawah hitungan atau rincian pikap yang belum terklasifikasi untuk pembandingan empat kelas. Semua 15 hasil inferensi tersedia dalam CSV.
- **Jeroni Siang 05.** Hitungan manual 16 dan YOLO 18 dibandingkan pada frame acuan **13:22:20 WIB** (offset 00:31:18). Waktu layanan tercatat 9 detik. Selang 25 detik sebelum hijau dicatat sebagai pengecualian terhadap acuan sekitar 5 detik. Sampel ini masuk rekap hitungan, kategori, dan cakupan Jeroni.

## Inferensi dan parameter kendali

Pada run laptop, kesembilan video ditemukan dan 45 frame berhasil diekstrak. Pemeriksaan dimensi menghentikan semua baris sebelum YOLO berjalan.

| Kamera | Ukuran profil ROI | Ukuran frame yang diekstrak | Inferensi ulang |
| --- | --- | --- | ---: |
| A · APPI 2 | 1280 × 720 | 1920 × 1080 pagi dan siang, 1092 × 614 sore | 15/15 |
| B · Pingit | 1280 × 720 | 1920 × 1080 | 15/15 |
| C · Sugeng Jeroni | 1920 × 1080 | 1280 × 720 | 15/15 |

Titik ROI dipetakan ke setiap frame dengan fitur visual SIFT dan transformasi affine parsial RANSAC. Penghitungan memakai titik tengah bawah kotak deteksi. ROI Jeroni terpotong pada batas gambar. Kolom `roi_terpotong_tepi`, `deteksi_dekat_batas_roi`, dan overlay mendukung pemeriksaan kasus di batas. Run ulang memakai CPU, bobot YOLO11s dengan hash yang sama, empat kelas mobil, motor, bus, dan truk, serta setelan `imgsz=1280`, `conf=0.25`, `iou=0.5`, `agnostic_nms=true`, dan `max_det=300`. Analisis akhir menggunakan hasil inferensi ulang yang sama.

| Kamera | ROI | K1 | K2 | Rendah | Sedang | Tinggi |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| APPI 2 | 18 m · 1 lajur | 905,38 | 1.250,96 | 14 dtk | 25 dtk | 27 dtk |
| Pingit | 36 m · 2 lajur | 206,26 | 324,74 | 17 dtk | 17 dtk | 18 dtk |
| Jeroni | 30 m · 2 lajur | 271,76 | 410,79 | 15 dtk | 16 dtk | 16 dtk |

K1 dan K2 dalam kendaraan/km/lajur. Kepadatan dihitung sebagai `1000 × N / (panjang ROI dalam meter × jumlah lajur)`. Aturan antrean singkat berjalan lebih dulu untuk 0–5 kendaraan dan memberi 8 detik. Perhitungan memakai nilai ambang presisi penuh. Versi `s05-replay-draft-v4` berstatus `draft_unverified`. Rekap ini mengevaluasi konfigurasi tersebut secara offline. Untuk waktu layanan berupa rentang, evaluasi memakai batas atas. Siklus dengan kategori yang bisa dihitung dan layanan belum pasti tetap masuk penyebut.

## Bukti W13

| Kartu | PIC | Bukti |
| --- | --- | --- |
| W13-T01 | Ikrom | `observasi-uji-w13-gabungan.csv` memuat acuan manual, waktu layanan, dan metadata 45 siklus. |
| W13-T02 | Rizky | `evaluasi-sampel.csv` memuat 45 hasil YOLO beserta geometri ROI. `rekap-ai-per-kamera.csv` merangkum MAE dan E_N. |
| W13-T03 | Putu | `rekap-ai-per-kamera.csv` memuat matriks kebingungan kategori. `rekap-cakupan.csv` memuat hasil per kamera dan kategori. |
| W13-T04 | Ikrom | Laporan ini menggabungkan temuan pengujian dan pencapaian terhadap kriteria. |
| W13-T05 | Nicy | Paket tersedia untuk review versi, pemisahan data, dan kesimpulan. |

`overlay/` memuat 45 gambar bukti. Kuning menunjukkan ROI, hijau menunjukkan deteksi yang dihitung, dan abu-abu menunjukkan deteksi di luar ROI. `ringkasan.json` menyimpan hash dan versi. PNG mentah berada pada ZIP hasil run laptop. Kode lengkap dan salinan konfigurasi untuk analisis offline berada di `reproduksi/`.

Untuk commit, ekstrak ZIP dari root repo. Seluruh hasil berada di `evidence/S06/W13/`.

## Reproduksi

Gunakan data dari ekstraksi ZIP hasil run laptop pada `evaluasi-sampel.csv`, `ringkasan.json`, dan folder `frame`. Kedua skrip dapat dijalankan dari folder paket. Gunakan checkout backend cabang `dhani/s05-s06-integrasi` pada commit `bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8` dan Python dengan Ultralytics 8.4.189, OpenCV 5.1.0.95, serta PyTorch CPU. Setel lokasi checkout, ekstraksi ZIP, bobot, dan direktori hasil baru. Contoh PowerShell berikut memakai folder project Dani.

```powershell
$repo = 'D:\KELOMPOK-10'
$run = 'D:\W13\hasil-run-laptop'
$bobot = 'D:\KELOMPOK-10\models\yolo11s-85a76fe86dd8.pt'
$hasil = 'D:\W13\ulang'
& "$repo\.venv\Scripts\python.exe" .\reproduksi\ulangi_w13.py --repo $repo --input "$run\evaluasi-sampel.csv" --frames "$run\frame" --summary "$run\ringkasan.json" --profile .\reproduksi\profil-roi-run-laptop.json --weights $bobot --ref-a .\reproduksi\CCTV_A_APPI2_Frame_Asli.png --ref-b .\reproduksi\CCTV_B_Pingit_Frame_Asli.png --ref-c .\reproduksi\CCTV_C_SugengJeroni1_Frame_Asli.png --output $hasil
& "$repo\.venv\Scripts\python.exe" .\reproduksi\evaluasi_kendali_w13.py --repo $repo --results $hasil --control .\reproduksi\kendali-run-laptop.json --acuan .\observasi-uji-w13-gabungan.csv
```

Acuan kendali dan kalibrasi berasal dari snapshot [cabang Dhani](https://github.com/Nicy24782057/KELOMPOK-10/tree/bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8). Kriteria E_N dan cakupan merujuk dokumen [rencana pengujian](https://github.com/Nicy24782057/KELOMPOK-10/blob/bb872855e95a299c4bc4e1e4c2fc0b22aba68dd8/docs/pengujian/rencana-uji.md).
