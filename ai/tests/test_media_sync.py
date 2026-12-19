import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ai.media_sync import PengunggahMediaHTTP


class UjiPengunggahMediaHTTP(unittest.TestCase):
    @patch("requests.Session")
    def test_upload_mengirim_file_ke_endpoint_dan_token(self, session_factory):
        session = session_factory.return_value
        response = Mock()
        response.json.return_value = {"ok": True}
        session.post.return_value = response
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "terbaru.jpg"
            path.write_bytes(b"jpeg")
            uploader = PengunggahMediaHTTP(
                "http://127.0.0.1:18000/api/internal/media", "x" * 40
            )
            self.addCleanup(uploader.tutup)
            hasil = uploader.unggah(
                path, "snapshot/cctv-A/terbaru.jpg", "image/jpeg"
            )
        self.assertEqual(hasil, {"ok": True})
        args, kwargs = session.post.call_args
        self.assertEqual(
            args[0],
            "http://127.0.0.1:18000/api/internal/media/snapshot/cctv-A/terbaru.jpg/",
        )
        self.assertEqual(kwargs["headers"]["X-Upload-Token"], "x" * 40)
        self.assertEqual(kwargs["headers"]["Content-Type"], "image/jpeg")

    def test_url_upload_wajib_tunnel_localhost(self):
        with self.assertRaises(ValueError):
            PengunggahMediaHTTP("https://example.com/upload", "x" * 40)

    def test_token_pendek_ditolak(self):
        with self.assertRaises(ValueError):
            PengunggahMediaHTTP("http://127.0.0.1:18000/api/internal/media", "short")


if __name__ == "__main__":
    unittest.main()
