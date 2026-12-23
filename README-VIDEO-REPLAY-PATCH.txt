SMARTTRAFFIC VIDEO REPLAY PATCH
================================

Isi ZIP ini adalah patch untuk ditimpa ke root repository D:\KELOMPOK-10.
Ekstrak ZIP dengan opsi Replace/Overwrite. Tidak mengandung video, bobot YOLO,
.env, password, token, database, atau folder .git.

PERUBAHAN UTAMA
---------------
- Launcher dapat memilih sumber MP4 lokal atau CCTV live.
- Mode MP4 membaca file sesuai FPS dan menghentikan replay saat EOF.
- YOLO membuat video anotasi MP4 (default satu frame dari setiap enam frame sumber).
- Snapshot publik diperbarui dari frame hasil anotasi.
- File hasil replay disimpan ke data/media/rekaman/<camera_id>/.
- Media dapat diunggah ke VPS melalui SSH tunnel + endpoint Django bertoken.
- API dashboard petugas yang sudah ada tetap dipakai untuk daftar dan playback MP4.
- CCTV live lama tetap dipertahankan sebagai pilihan.

LANGKAH PAKAI
-------------
1. Pastikan backup repo sudah ada.
2. Ekstrak ZIP ini ke D:\KELOMPOK-10 dan izinkan overwrite.
3. Jangan commit isi data/videos/input atau data/media. File .gitignore sudah ditambahkan
   untuk dua folder tersebut.
4. Commit/push perubahan repository.
5. Deploy versi terbaru backend/dashboard ke VPS.
6. Atur DASHBOARD_MEDIA_UPLOAD_TOKEN di .env VPS sesuai panduan:
   docs/operasional/video-replay-lokal.md
7. Jalankan py .\smarttraffic_start.py.
8. Pilih mode video lokal, aktifkan dashboard, lalu masukkan token yang sama.

PENTING TENTANG FRONTEND
------------------------
ZIP sumber yang dikirim tidak menyertakan source frontend. Backend Django sudah punya
endpoint daftar rekaman dan playback petugas, dan patch ini menambahkan endpoint upload
internal. Jika halaman petugas belum menampilkan daftar video, frontend perlu disertakan
pada iterasi berikutnya agar dapat memanggil GET /api/instansi/rekaman/ dan menampilkan
elemen video untuk URL rekaman yang dikembalikan API.

VERIFIKASI YANG SUDAH DILAKUKAN
-------------------------------
- Python compileall: lulus.
- 10 unit tests AI/replay/uploader: lulus.
- Uji pembuatan MP4 lokal dengan OpenCV: berhasil memakai codec mp4v pada lingkungan uji.
- Django API tests belum dijalankan di lingkungan pembuatan ZIP karena Django tidak terpasang
  di sandbox ini. Test upload ditambahkan ke backend/dashboard/api/tests/test_api.py.

BATASAN
-------
Ini mode replay untuk demo/pengujian prototipe. Saat video selesai, sumber ditandai
video_selesai sehingga pengukuran selanjutnya tidak valid dan kendali mengikuti fallback
yang sudah ada. Konfigurasi parameter draft tetap bukan untuk operasi lalu lintas nyata.
