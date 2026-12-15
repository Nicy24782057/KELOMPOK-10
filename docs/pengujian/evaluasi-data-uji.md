# W13-T04 — Evaluasi sampel terpisah

Ikrom Safei • 15 Desember 2026

A, B dan C masing-masing memiliki 0 dari 15 sampel. Belum ada pasangan yang dapat dinilai. [Rekap](../../evidence/S06/evaluasi-sampel.csv) hanya berisi judul kolom. Lihat [audit hari rekaman](../../data/uji/README.md).

Setelah data manual, AI dan durasi akhir digabungkan di observasi.csv, jalankan `py tests/performance/evaluasi_sampel.py` dari root. Skrip memperbarui rekap per sampel dan menampilkan hasil per kamera. Periksa versi dan bukti setiap baris sebelum menetapkan keputusan.

| Ukuran | Cara membaca hasil |
|---|---|
| Hitungan | MAE adalah rata-rata galat absolut pasangan valid. E_N adalah 100 × jumlah galat absolut / jumlah manual. Target ≤10% per kamera. Penyebut nol menghasilkan None. |
| Kategori | Baris matriks mewakili manual, kolom mewakili AI. Urutannya rendah, sedang, tinggi. Akurasi dihitung dari diagonal dibagi seluruh pasangan kategori sah. |
| Layanan | Target ≥90% per kamera dan kategori manual. Penyelesaian tidak pasti tetap masuk penyebut. Kategori kosong atau durasi evaluasi belum lengkap belum dapat dinilai. |

Laporkan jumlah sampel tanpa pasangan, kondisi pengamatan, alasan kegagalan, versi parameter, batas durasi dan perubahan cakupan setelah pembatasan sesuai [rencana uji](rencana-uji.md). Jangan gunakan hasil kalibrasi sebagai hasil uji independen.
