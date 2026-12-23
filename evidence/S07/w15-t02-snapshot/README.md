# W15-T02 — Evaluasi lanjutan YOLO pada snapshot

PIC Rizky Bintang Fadilah. Sumber frame dan ROI berasal dari bukti Sprint 6 pada commit `aa769650ab88524cc1617996a166d500a8f3e380`. Eksperimen mencakup model medium, confidence, ukuran input, dan NMS per kelas.

## Hasil

| Kandidat | APPI (3) | Pingit (3) | Jeroni (3) | Gabungan (9) |
| --- | ---: | ---: | ---: | ---: |
| YOLO11s · 1280 · conf 0,15 | 51,43% | 31,58% | 17,74% | 34,71% |
| YOLO11s · 1600 · conf 0,25 | 58,57% | 44,74% | 12,90% | 38,82% |
| YOLO11m · 1280 · conf 0,25 | 61,43% | 47,37% | 17,74% | 42,35% |
| YOLO26m · 1280 · conf 0,25 | 62,86% | 39,47% | 22,58% | 42,94% |
| YOLO11s · 1280 · NMS per kelas | 62,86% | 36,84% | 29,03% | 44,71% |
| YOLO11s · 1280 · conf 0,25 | 62,86% | 42,11% | 29,03% | 45,88% |

| Kandidat | APPI (11) | Pingit (1) | Jeroni (12) | Gabungan (24) | Median CPU lokal |
| --- | ---: | ---: | ---: | ---: | ---: |
| YOLO11s · 1280 · conf 0,25 | 57,27% | 50,00% | 16,49% | 39,24% | 2226,41 ms |
| YOLO11s · 1280 · conf 0,15 | 49,15% | 44,44% | 12,89% | 33,18% | 2289,84 ms |

Semua nilai pada kolom kamera dan gabungan merupakan E_N. E_N adalah jumlah galat absolut hitungan dibagi total manual. Uji membandingkan frame utuh dengan poligon ROI, panjang dan lajur yang sama. Pengukuran di CPU memakai satu pemanasan dan satu pengukuran per frame untuk tiap konfigurasi pada subset tersebut. Latensi perangkat pada beban gabungan diukur dengan pengujian terpisah.

**Peringkat diagnostik.** YOLO11s · 1280 · conf 0,15 dipilih dari sembilan frame menurut galat kamera terburuk, galat gabungan, lalu median waktu. Pada 24 frame pemeriksaan internal W13, E_N kandidat terpilih 33,18% dan E_N acuan 39,24%. Target E_N maksimal 10% per CCTV masih belum tercapai. Hasil dapat dipakai untuk menentukan kandidat uji berikutnya pada data beranotasi dan laptop Dhani.

Sebanyak 102 hasil pengukuran dibuat dari dua subset. Seluruhnya diterima pembentuk plan backend offline tanpa koneksi broker. Pemeriksaan 24 frame memakai ID yang dikeluarkan dari pemilihan kandidat, dengan 11 dari APPI, 1 dari Pingit, dan 12 dari Jeroni. Seluruh frame bersumber dari W13. Laporan kinerja independen versi baru membutuhkan rekaman terpisah, dan satu pasangan Pingit belum memadai untuk menilai penurunan atau kenaikan galat di kamera tersebut.

## Bukti dan fine-tuning

[Pratinjau APPI Siang 05](preview-appi-siang05.jpg) menunjukkan perubahan dari 2 menjadi 4 deteksi motor di dalam ROI dengan penurunan confidence dari 0,25 ke 0,15. Kotak hijau lolos confidence 0,25. Kotak sian muncul pada konfigurasi 0,15. Acuan manual mencatat 17 motor. Pencocokan anotasi per objek diperlukan untuk menilai ketepatan setiap kotak.

- `uji-ulang-ai.csv` memuat perbandingan total, motor, kepadatan, kategori, dan plan per frame.
- `rekap-snapshot.csv` dan `peringkat-diagnostik.csv` memuat agregasi dan aturan pemilihan kandidat.
- `protokol.json` memuat split, kandidat, parameter, bobot serta hash. `kandidat-terpilih.json` memuat konfigurasi pemenang subset diagnosis.
- `deteksi-untuk-audit-appi.jsonl` memuat prediksi kotak model, confidence, titik acuan ROI, dan status ikut dihitung. Berkas ini dapat dipakai untuk pencocokan objek manual. Frame dan hash yang sama tersedia pada ZIP hasil run W13.

Acuan W13 yang tersedia berisi total hitungan per kelas. Kotak kebenaran dasar per kendaraan perlu disiapkan dari frame yang disepakati sebelum fine-tuning. Prioritas anotasi adalah motor kecil, motor saling menutup, dan kendaraan di tepi ROI, dengan contoh positif maupun negatif dari ketiga CCTV. Data evaluasi versi hasil fine-tuning dipisahkan dari data pelatihan. Pembagian data dicatat oleh Ikrom pada W15-T06.

## Ulangi pengukuran

Ekstrak dari root repo. Gunakan bobot resmi dengan nama file `yolo11s.pt`, `yolo11m.pt`, dan `yolo26m.pt` sesuai URL dan SHA-256 di protokol. Jalankan dari PowerShell dengan Python di lingkungan AI tim.

```powershell
$w13 = Read-Host 'Lokasi ZIP hasil run W13 berisi PNG asli'
& .\.venv\Scripts\python.exe .\tests\evaluation\saring_yolo_snapshot_w15.py --repo . --w13-csv .\evidence\S06\W13\evaluasi-sampel.csv --w13-zip $w13 --weights .\models --output .\data\outputs\uji-snapshot-s07
```

Tambahkan `--device 0` untuk pembandingan inferensi pada GPU laptop yang mendukung CUDA. Pada laptop Dhani, ulangi juga UJI-07 dengan frame ROI kosong pada `cctv-C.mp4` posisi 515 detik yang dipakai di W14, kemudian ukur respons sampai ESP32 dalam beban gabungan. Kasus kosong perlu diperiksa karena ambang confidence diturunkan. [Bukti UJI-07 W14](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/evidence/S06/dhani-w12-w14-20261221/w14/hasil-ai.json)

Rujukan [W15-T02](https://github.com/Nicy24782057/KELOMPOK-10/issues/43) dan [hasil W13](https://github.com/Nicy24782057/KELOMPOK-10/tree/aa769650ab88524cc1617996a166d500a8f3e380/evidence/S06/W13).
