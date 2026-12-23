# Dasar pemilihan detektor SmartTraffic

## Penjelasan untuk dosen

> SmartTraffic perlu mengetahui jenis dan posisi beberapa kendaraan dari satu frame CCTV. YOLO mengeluarkan kotak dan kelas objek dalam satu inferensi, sehingga posisi setiap kendaraan bisa diperiksa terhadap ROI. Pada uji awal tiga snapshot, YOLO11s menghasilkan total selisih 6 kendaraan dari hitungan manual, sedangkan YOLO11n menghasilkan 13. Itu yang mendasari pilihan YOLO11s untuk prototipe meski lebih berat. Hasil W13 menunjukkan banyak motor masih kurang terhitung, terutama di APPI. Pada W15 kami membandingkan varian small YOLOv8, YOLO11, dan YOLO26 pada frame dan ROI yang sama. Kriteria pemilihannya adalah galat hitung per kamera dan waktu respons sistem pada perangkat yang dipakai.

## Mengapa YOLO sesuai dengan kebutuhan

- **Posisi dan kelas dalam satu keluaran.** Kategori gambar saja tidak memberi posisi kendaraan. Deteksi objek menghasilkan kotak, kelas, dan confidence per objek. Literatur YOLO menjelaskan prediksi kotak dan kelas dari satu evaluasi gambar. SmartTraffic memakai kelas mobil, motor, bus, dan truk. [Makalah YOLO, CVPR 2016](https://www.cv-foundation.org/openaccess/content_cvpr_2016/html/Redmon_You_Only_Look_CVPR_2016_paper.html)
- **ROI menentukan kendaraan yang dihitung.** Sistem menghitung satu unit untuk setiap hasil deteksi yang titik tengah sisi bawah kotaknya berada di dalam atau pada batas ROI. Jumlah itu masuk rumus `k = 1000 × N / (panjang ROI dalam meter × jumlah lajur)`. Backend memakai kepadatan untuk menentukan kategori dan rencana hijau. [Spesifikasi SmartTraffic](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/docs/perencanaan/srs.md)
- **Satu pengambilan per pemicu.** Model dimuat sekali lalu dipakai pada snapshot berikutnya. Kecepatan inferensi lokal dan waktu respons dari pemicu hingga plan diterima ESP32 dicatat dengan pengukuran berbeda. Target tiga detik berlaku untuk jalur respons sistem. [Rencana pengujian](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/docs/pengujian/rencana-uji.md)

## Mengapa varian YOLO11s dipilih ketika implementasi

| Uji pengembangan S04 | YOLO11n | YOLO11s |
| --- | ---: | ---: |
| Hitungan APPI, Pingit, dan Bugisan | 1, 7, 15 | 1, 11, 18 |
| Total galat absolut terhadap 1, 12, dan 23 kendaraan | 13 kendaraan | 6 kendaraan |
| Rentang median waktu inferensi per snapshot, CPU laptop Windows | 55,68–57,30 ms | 141,94–146,82 ms |
| Puncak memori proses | 469,26 MiB | 600,57 MiB |

Huruf **s** berarti *small*. Pada uji tiga snapshot itu, YOLO11s lebih mendekati acuan manual dengan biaya waktu dan RAM lebih besar. Keputusan awal berlaku untuk prototipe tim. Tiga snapshot cukup untuk menyaring kandidat awal. Keandalan per kamera diperiksa pada W13 dan pada uji ulang kandidat. [Bukti pembandingan S04](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/docs/pengujian/pemeriksaan-awal-ai.md)

## Apakah versi lain bisa dipakai?

| Kandidat | Pertimbangan untuk SmartTraffic |
| --- | --- |
| **YOLOv8s** | Pembanding varian small dengan bobot deteksi resmi. Menjalankan empat kelas kendaraan dan dapat masuk ke adapter yang sama saat hasil kotaknya sesuai kontrak. [Dokumentasi YOLOv8](https://docs.ultralytics.com/models/yolov8/) |
| **YOLO11s** | Acuan versi prototipe. Bobot dan setelan tercatat, serta ada bukti pembandingan S04 dan evaluasi W13. [Dokumentasi YOLO11](https://docs.ultralytics.com/models/yolo11/) |
| **YOLO26s** | Kandidat generasi lebih baru dengan opsi inferensi end-to-end tanpa NMS. Jalur inferensi yang dipakai perlu dicatat karena memengaruhi penyaringan kotak dan perbandingan waktu. [Dokumentasi YOLO26](https://docs.ultralytics.com/models/yolo26/) |

Versi model dapat diganti selama adapter menghasilkan empat kelas dan koordinat kotak yang konsisten. Pilihan untuk prototipe mengikuti hasil hitungan pada CCTV tim dan waktu respons pada perangkat yang dipakai. Angka mAP COCO dari vendor mengukur deteksi pada benchmark umum. E_N proyek mengukur jumlah galat absolut hitungan kendaraan dibagi jumlah kendaraan manual pada frame dan ROI yang sama.

## Hasil audit dan pembandingan W15

### Temuan pada acuan W13

Pada APPI, total manual 304 dan YOLO11s 126 kendaraan pada 14 pasangan, dengan galat E_N 58,55%. Hitungan motor 257 manual dan 84 dari YOLO. Galat Pingit 44,64% pada 4 pasangan dan Jeroni 19,53% pada 15 pasangan. Ketiganya berada di atas sasaran E_N maksimal 10% per kamera. [Rekap W13](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/evidence/S06/W13/rekap-ai-per-kamera.csv)

### Hasil uji lokal W15

Sembilan PNG W13 dipakai untuk diagnosis, masing-masing tiga dari APPI, Pingit, dan Jeroni. Sampel dipilih untuk memeriksa kasus kurang hitung dan variasi kamera. Uji memakai frame dan ROI W13 yang sama, empat kelas, ukuran inferensi 1280, confidence 0,25, dan maksimal 300 deteksi. Adapter mengirim IoU 0,50 dan agnostic NMS dengan jalur inferensi bawaan setiap model. Crop percobaan memotong sekitar ROI dengan margin 15% per sisi, lalu mengembalikan koordinat kotak ke frame asli sebelum menghitung ROI.

| Kandidat | E_N APPI | E_N Pingit | E_N Jeroni | E_N 9 frame | Median AI | P95 AI |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| YOLO11s · frame utuh | 62,86% | 42,11% | 29,03% | 45,88% | 2225,3 ms | 4578,0 ms |
| YOLOv8s · frame utuh | 65,71% | 42,11% | 29,03% | 47,06% | 1317,1 ms | 2105,1 ms |
| YOLO26s · frame utuh | 62,86% | 50,00% | 24,19% | 45,88% | 2252,0 ms | 6634,2 ms |
| YOLO11s · crop sekitar ROI | 61,43% | 47,37% | 35,48% | 48,82% | 1090,4 ms | 4429,9 ms |

Waktu berasal dari tiga pengulangan per frame pada CPU AMD EPYC 9V74 dengan empat thread PyTorch dan satu pemanasan per kandidat. Nilainya mencakup tahap pengukuran AI dengan frame yang sudah tersedia di memori. Sebanyak 36 keluaran pengukuran diterima pembentuk plan backend offline. Bobot ketiga model yang dimuat menunjukkan head end-to-end nonaktif pada versi pustaka yang diuji. Hasil YOLO26s di sini berasal dari jalur NMS. Pengujian ini belum mencakup putaran MQTT dan ESP32 fisik. Versi perangkat lunak dan hash bobot tercatat pada bukti.

### Arti hasilnya untuk pilihan model

YOLO11s dan YOLO26s sama pada E_N gabungan 45,88%. YOLO26s menurunkan E_N Jeroni dari 29,03% ke 24,19%, dengan E_N Pingit naik dari 42,11% ke 50,00%. E_N APPI keduanya 62,86%. YOLOv8s memiliki median waktu AI lebih rendah pada CPU pengujian, dengan E_N gabungan 47,06%. Crop YOLO11s menurunkan E_N APPI dari 62,86% ke 61,43%, tetapi menaikkan E_N gabungan ke 48,82%. Waktu CPU di lingkungan pengujian ini berlaku untuk run lokal. Pengukuran perangkat Dhani perlu memakai beban dan jalur kendali aktual.

### Penyebab yang masih perlu dilokalisasi

- Pada **APPI Siang 05**, manual mencatat 17 motor. YOLO11s menghitung 2 di ROI dan mendeteksi 5 motor di luar ROI setelah postprocessing. [Frame dan ROI](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/evidence/S06/W13/overlay/W13-A-SIANG-05.jpg)
- Pada **APPI Sore 02**, manual mencatat 22 motor. YOLO11s menghitung 5 di ROI dan mendeteksi 8 motor di luar ROI. Catatan W13 menunjukkan selisih satu detik antara cap frame ekstraksi dan form pada kasus ini. [Frame dan ROI](https://github.com/Nicy24782057/KELOMPOK-10/blob/aa769650ab88524cc1617996a166d500a8f3e380/evidence/S06/W13/overlay/W13-A-SORE-02.jpg)

Jumlah kotak motor di luar ROI tidak cukup menjelaskan selisih pada kedua kasus. Pencocokan per objek diperlukan untuk membedakan motor yang belum terdeteksi, salah kelas, dan kelompok manual yang berbeda. Perluasan ROI akan mengubah area hitung yang menjadi dasar geometri kalibrasi.

{KEPUTUSAN}


## Alur pembuktian untuk kandidat pengganti

1. Selaraskan frame, ROI, dan hitungan manual pada sampel ramai. Gunakan bukti per kendaraan untuk memisahkan masalah deteksi, salah kelas, dan posisi titik terhadap batas ROI.
2. Bandingkan kandidat dengan ukuran inferensi, kelas, perangkat, dan data yang terdokumentasi. Catat E_N dan MAE per kamera, serta galat hitung per kelas untuk kasus dominan.
3. Ukur waktu pengukuran AI pada laptop Dhani dalam beban gabungan, lalu cocokkan pengiriman plan, waktu penerimaan, serta pelaksanaannya pada ESP32.
4. Gunakan sampel terpisah untuk evaluasi independen apabila sampel diagnostik dipakai memilih atau menyetel kandidat. Ikrom mencatat pembagian sampel dan versi yang memakai setiap sampel. [Tugas W15-T05/T06](https://github.com/Nicy24782057/KELOMPOK-10/issues/44)
