# Mode Video Replay Lokal SmartTraffic

Mode ini menggunakan rekaman MP4 di laptop sebagai sumber frame YOLO. Mode CCTV live
tetap tersedia dan tidak dihapus.

## Input dan output

Input:
- `data/videos/input/cctv-A.mp4`
- `data/videos/input/cctv-B.mp4`
- `data/videos/input/cctv-C.mp4`

Output lokal:
- `data/media/snapshot/<camera_id>/terbaru.jpg`
- `data/media/snapshot/<camera_id>/status.json`
- `data/media/rekaman/<camera_id>/<camera_id>-replay-<timestamp>-<id>.mp4`

Untuk video sumber 30 FPS, launcher menggunakan stride 6 sebagai default: satu frame dari
setiap enam frame sumber masuk inferensi YOLO (sekitar 5 frame deteksi per detik). Video
hasil deteksi ditulis pada FPS yang sama dengan laju sampel sehingga durasi playback
mendekati durasi rekaman sumber. Pengukuran kendali tetap mengambil frame terbaru dari
buffer pembaca dan menjalankan inferensi melalui `PengukuranAI`.

Snapshot JPG diperbarui kira-kira satu kali per detik dari frame yang sama dengan hasil
anotasi YOLO. Penulis mencoba H.264; jika encoder OpenCV tidak tersedia, hasil MP4V
ditranskode ke H.264 memakai executable `ffmpeg` bila tersedia. Video MP4 baru terdaftar
setelah file selesai ditutup. Saat video mencapai
akhir, sumber ditandai `video_selesai`; pengukuran berikutnya tidak lagi dianggap valid
dan pengendali akan mengikuti kebijakan fallback yang sudah ada. Jalankan ulang launcher
untuk memulai replay dari awal.

## Menjalankan

1. Pastikan tiga MP4 ada di `data/videos/input/` dan ukuran frame cocok dengan ROI:
   - A: 1280x720
   - B: 1280x720
   - C: 1920x1080
2. Pastikan `.venv`, model YOLO, dan konfigurasi runtime lokal yang biasa dipakai launcher
   masih tersedia.
3. Deploy perubahan backend dashboard ini ke VPS terlebih dahulu (commit/push lalu pull
   pada VPS, atau prosedur deploy tim).
4. Buat token di laptop:
   `py -c "import secrets; print(secrets.token_urlsafe(32))"`
5. Di VPS, masuk ke root repo dan tambahkan token ke `.env` tanpa memasukkannya ke shell history:
   ```bash
   cd /home/smarttraffic/KELOMPOK-10-vps
   read -rsp "Token upload media: " TOKEN; echo
   export TOKEN
   python3 - <<'PY'
   import os
   from pathlib import Path
   p = Path(".env")
   lines = p.read_text().splitlines() if p.exists() else []
   lines = [line for line in lines if not line.startswith("DASHBOARD_MEDIA_UPLOAD_TOKEN=")]
   lines.append("DASHBOARD_MEDIA_UPLOAD_TOKEN=" + os.environ["TOKEN"])
   p.write_text("\\n".join(lines) + "\\n")
   p.chmod(0o600)
   PY
   unset TOKEN
   sudo systemctl restart smarttraffic-dashboard.service
   ```
6. Jalankan `py .\\smarttraffic_start.py`, pilih video replay, aktifkan dashboard, lalu
   masukkan token yang sama saat diminta.

Jangan commit token ke Git. Jangan kirim token ke chat atau screenshot.

## Upload media

Launcher membuat SSH tunnel lokal:
`127.0.0.1:18000 -> VPS 127.0.0.1:8000`

Backend lokal mengunggah snapshot, metadata, frame resmi, dan MP4 melalui endpoint internal
Django yang memerlukan header `X-Upload-Token`. Upload file dilakukan streaming dan ditulis
atomik di VPS. Jika token belum diatur atau tunnel tidak aktif, file tetap dibuat lokal di
`data/media`; upload ke VPS akan dilewati/gagal dengan log.

Media VPS disimpan di:
`/home/smarttraffic/KELOMPOK-10-vps/data/media`

## Akses dashboard

- User publik tetap menggunakan endpoint snapshot publik.
- Petugas tetap menggunakan endpoint daftar rekaman dan pemutaran MP4 yang sudah tersedia:
  `GET /api/instansi/rekaman/` dan `GET /api/instansi/rekaman/<camera_id>/<nama>`.
- Endpoint upload internal tidak boleh ditampilkan di frontend publik.

Catatan: source ZIP awal tidak menyertakan folder frontend, sehingga perubahan paket ini
menambahkan pipeline video, sinkronisasi media, dan endpoint backend. Bila halaman petugas
belum menampilkan daftar/video dari API rekaman, source frontend perlu diperbarui terpisah
agar memanggil endpoint tersebut dan menampilkan elemen `<video>`.

## Batasan pengujian

Mode ini untuk demonstrasi/prototipe. Konfigurasi kendali yang berstatus draft tetap hanya
untuk pengujian integrasi, bukan operasi lampu lalu lintas nyata. Pastikan uji perangkat
fisik dilakukan dengan pengawasan dan prosedur keselamatan tim.
