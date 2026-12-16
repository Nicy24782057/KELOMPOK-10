# Checkpoint S05 — revisi sesuai card Kendali ESP32 dan OLED

Tanggal 17 Desember 2026. Sprint 4 selesai menurut anggota tim; Sprint 5 sebagian selesai. Paket ini menggantikan ZIP checkpoint sebelumnya, bukan seluruh repository.

## Berkas wajib card yang ditambahkan

- `docs/pengujian/integrasi-mqtt.md`: hasil pengujian T03/T04/T01, putaran 472–475, fallback dan pemulihan, rekomendasi checklist dan kekurangan bukti.
- `evidence/S05/oled-status.jpg`: foto aktual fase B dari pengguna (konversi JPEG). Foto A/B/C asli tetap ada pada subfolder checkpoint.
- Dua cuplikan log backend pada `evidence/S05/checkpoint-20261217/` (bukan log serial).

Source `firmware/esp32/` tidak disertakan karena source aktual tidak tersedia. Jangan mengganti atau mengarang firmware. PIC perlu memeriksa/menambahkan source aktual dari laptop atau repo bila belum tercatat. Log serial fisik, uji duplikasi/lock, dan konfirmasi pengujian bersama Putu belum tersedia.

## Cara memasukkan

Ekstrak ke folder sementara, lalu salin isi ZIP ke root `D:\KELOMPOK-10`. Gabungkan folder `docs` dan `evidence`. Jika sudah menyalin paket pertama, README dan dokumen checkpoint umum dalam paket ini adalah versi revisi; cek diff sebelum mengganti. Jangan timpa file lain yang ternyata telah diedit anggota tim; gabungkan isinya terlebih dahulu.

Patch timeout dan warm-up hanya rekonstruksi dari perubahan yang sudah diterapkan. **Jangan apply ulang** pada laptop yang sudah dipatch. Salinan relay adalah bukti kode VPS, bukan installer. Panduan PDF/Word v2 tetap tersedia.

## Commit dan push dari PowerShell

```powershell
cd D:\KELOMPOK-10
git status --short --branch
git diff -- backend/kendali/penyedia.py
git add -- README-CHECKPOINT-S05-20261217.md docs/pengujian/integrasi-mqtt.md docs/operasional/s05-checkpoint-20261217 evidence/S05/oled-status.jpg evidence/S05/checkpoint-20261217
git diff --cached --stat
git diff --cached --name-status
```

Jika perubahan backend memang milik pekerjaan ini dan sudah diperiksa, tambahkan `git add -- backend/kendali/penyedia.py`. Periksa source firmware lokal secara terpisah (`git status --short -- firmware/esp32`); stage hanya file firmware aktual yang sudah diverifikasi bebas kredensial. Jangan gunakan `git add .` atau paksa file ignored. Jangan commit token, password, private key, `.env`, model, venv, atau state lokal. Tinjau seluruh staging sebelum commit.

```powershell
git commit -m "docs(s05): record ESP32 adaptive fallback and OLED evidence"
git push
```

Jika branch belum memiliki upstream, tentukan branch yang disepakati tim terlebih dahulu; jangan force push. Paket belum di-commit/push oleh pembuat. Status card belum diubah. Baca laporan untuk kriteria yang masih kurang.
