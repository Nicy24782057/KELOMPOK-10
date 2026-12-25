"""Pengunggah media lokal ke API Django melalui tunnel SSH privat."""

from pathlib import Path
from urllib.parse import quote
from threading import Lock, Condition, Thread
import logging

log = logging.getLogger(__name__)


class PengunggahMediaHTTP:
    """Unggah media melalui koneksi HTTP persisten yang diteruskan oleh SSH."""

    def __init__(self, base_url, token, *, timeout_video=1800):
        if not isinstance(base_url, str) or not base_url.startswith("http://127.0.0.1:"):
            raise ValueError("URL upload harus menggunakan tunnel localhost.")
        if not isinstance(token, str) or len(token) < 24:
            raise ValueError("Token upload media tidak valid atau terlalu pendek.")
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("Paket requests diperlukan untuk sinkronisasi media.") from exc
        self._requests = requests
        self._session = requests.Session()
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._timeout_video = timeout_video
        self._lock = Lock()

    def unggah(self, path_lokal, relatif, content_type):
        path_lokal = Path(path_lokal)
        with path_lokal.open("rb") as stream:
            return self.unggah_data(stream, relatif, content_type)

    def unggah_data(self, data, relatif, content_type, *, timeout_gambar=45):
        bagian = Path(relatif).parts
        if len(bagian) != 3 or bagian[0] not in (
            "snapshot", "frame", "frame-asli", "frame-deteksi", "rekaman", "frame-replay", "replay"
        ):
            raise ValueError("Tujuan upload media tidak sah.")
        jenis, camera_id, nama = bagian
        url = "/".join((
            self._base_url,
            quote(jenis, safe=""),
            quote(camera_id, safe=""),
            quote(nama, safe=""),
        )) + "/"
        timeout = self._timeout_video if jenis == "rekaman" else timeout_gambar
        with self._lock:
            response = self._session.post(
                url, data=data,
                headers={"X-Upload-Token": self._token, "Content-Type": content_type},
                timeout=(5, timeout),
            )
        response.raise_for_status()
        try:
            hasil = response.json()
        except ValueError as exc:
            raise RuntimeError("API upload media mengembalikan respons non-JSON.") from exc
        if not isinstance(hasil, dict) or hasil.get("ok") is not True:
            raise RuntimeError("API upload media menolak berkas.")
        if jenis != "replay":
            log.info("Media tersinkron ke VPS: %s", relatif)
        return hasil

    def tutup(self):
        self._session.close()

class PengunggahReplayTerbaru:
    """Antrean terbatas dan nonblocking untuk pengukuran; tidak mengunggah video."""
    def __init__(self, uploader):
        self.uploader = uploader
        self._cv = Condition()
        self._pending = {}
        self._stop = False
        self._thread = Thread(target=self._jalan, daemon=True, name="upload-replay")
        self._thread.start()

    def unggah(self, path_lokal, relatif, content_type):
        jenis, camera_id, nama = Path(relatif).parts
        if camera_id not in ("cctv-A", "cctv-B", "cctv-C"):
            raise ValueError("Kamera replay tidak dikenal.")
        if jenis == "frame-replay":
            key = (jenis, camera_id)
        elif jenis == "snapshot" and nama in ("terbaru.jpg", "status.json"):
            key = (jenis, camera_id, nama)
        else:
            raise ValueError("Replay hanya menyinkronkan JPEG dan metadata terbaru.")
        data = Path(path_lokal).read_bytes()
        with self._cv:
            if not self._stop:
                self._pending[key] = (data, relatif, content_type)
                self._cv.notify()

    def _jalan(self):
        try:
            while True:
                with self._cv:
                    self._cv.wait_for(lambda: self._pending or self._stop)
                    if self._stop:
                        return
                    key = next(iter(self._pending))
                    data, relatif, tipe = self._pending.pop(key)
                try:
                    self.uploader.unggah_data(data, relatif, tipe, timeout_gambar=8)
                except Exception:
                    log.exception("Upload replay gagal: %s", relatif)
        finally:
            self.uploader.tutup()

    def tutup(self):
        with self._cv:
            self._stop = True
            self._pending.clear()
            self._cv.notify_all()
        self._thread.join(timeout=15)
