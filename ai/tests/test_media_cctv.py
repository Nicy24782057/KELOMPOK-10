import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest.mock import Mock, patch

import cv2
import numpy as np

from ai.cctv_reader import FrameCCTV, PembacaCCTV
from ai.media_cctv import PenyimpananMediaCCTV
from ai.pengukuran import PengukuranAI
from backend.kendali.penyedia import _putar_pembaca, _putar_pembaca_replay, _root_media


class UjiMediaCCTV(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.media = PenyimpananMediaCCTV(self.root)
        self.capture = Mock()
        self.pembaca = PembacaCCTV("cctv-A", self.capture, (96, 80))
        self.kamera = {
            "camera_id": "cctv-A", "phase": "A", "expected_size": [96, 80],
            "roi": [[0, 0], [95, 0], [95, 79], [0, 79]], "length_m": 18,
            "lanes": 1, "age_basis": "server_buffer_residence", "max_frame_age_ms": 1000,
        }
        self.detektor = Mock()
        self.detektor.deteksi.return_value = [
            {"class_name": "car", "confidence": 0.9, "bbox_xyxy": [24, 49, 65, 73]},
        ]
        self.api = PengukuranAI(
            {"config_version": "uji-media", "cameras": {"A": self.kamera}},
            {"cctv-A": self.pembaca}, self.detektor, model_version="model-uji",
            inference_version="inferensi-uji", media=self.media,
        )
        self.snapshot = self.root / "snapshot/cctv-A/terbaru.jpg"
        self.metadata = self.snapshot.with_name("status.json")

    def _masukkan_frame(self, warna, *, source_at=None):
        image = np.full((80, 96, 3), warna, dtype=np.uint8)
        self.capture.read.return_value = True, image
        self.assertEqual(self.pembaca.perbarui(source_at=source_at), "ok")
        frame, alasan = self.pembaca.snapshot(1000, age_basis="server_buffer_residence")
        self.assertIsNone(alasan)
        return frame

    def test_frame_resmi_tetap_cocok_setelah_snapshot_berganti(self):
        pertama = self._masukkan_frame(33)
        self.media.simpan_snapshot(pertama)
        hasil = self.api.ukur(phase="A")
        self.assertTrue(hasil["valid"])
        self.assertEqual(hasil["vehicle_count"], 1)
        self.assertEqual(hasil["frame_id"], pertama.frame_id)
        path_asli = self.root / f'frame-asli/cctv-A/{hasil["frame_id"]}.png'
        path_tampil = self.root / f'frame/cctv-A/{hasil["frame_id"]}.jpg'
        arsip_awal = path_tampil.read_bytes(), path_asli.read_bytes()
        self.assertTrue(arsip_awal[0].startswith(b"\xff\xd8"))
        np.testing.assert_array_equal(
            cv2.imread(str(path_asli)), self.detektor.deteksi.call_args.args[0]
        )
        self.assertFalse(np.array_equal(cv2.imread(str(path_tampil)), pertama.image))

        waktu_sumber = datetime(2026, 12, 10, 7, 0, tzinfo=timezone.utc)
        kedua = self._masukkan_frame(149, source_at=waktu_sumber)
        self.media.simpan_snapshot(kedua)
        terbaru = json.loads(self.metadata.read_text(encoding="utf-8"))
        self.assertEqual(terbaru["frame_id"], kedua.frame_id)
        self.assertEqual(terbaru["frame_received_ts"], kedua.received_at.isoformat())
        self.assertEqual(terbaru["frame_source_ts"], waktu_sumber.isoformat())
        self.assertTrue(terbaru["available"])
        self.assertEqual(round(float(cv2.imread(str(self.snapshot)).mean())), 149)
        self.assertEqual((path_tampil.read_bytes(), path_asli.read_bytes()), arsip_awal)
        self.assertEqual(list(self.snapshot.parent.glob("*.jpg")), [self.snapshot])

    def test_gagal_dekode_menandai_snapshot_tanpa_membuat_arsip(self):
        frame = self._masukkan_frame(63)
        self.media.simpan_snapshot(frame)
        sebelum = self.snapshot.read_bytes()
        self.capture.read.return_value = (False, None)
        self.pembaca.perbarui()
        hasil = self.api.ukur(phase="A")
        self.assertEqual(hasil["reason"], "decode_failed")
        self.assertIsNone(hasil["frame_id"])
        self.assertFalse((self.root / "frame").exists())
        self.assertFalse((self.root / "frame-asli").exists())

        self.media.tandai_snapshot_tidak_tersedia(frame.camera_id, "decode_failed")
        metadata = json.loads(self.metadata.read_text(encoding="utf-8"))
        self.assertFalse(metadata["available"])
        self.assertEqual(metadata["frame_id"], frame.frame_id)
        self.assertEqual(metadata["reason"], "decode_failed")
        self.assertEqual(self.snapshot.read_bytes(), sebelum)

    def test_worker_memperbarui_snapshot_tanpa_panggilan_ukur(self):
        self._masukkan_frame(40)
        berhenti = Event()
        worker = Thread(target=_putar_pembaca, args=(self.pembaca, berhenti),
                        kwargs={"media": self.media, "kamera": self.kamera})
        worker.start()
        try:
            for _ in range(100):
                if self.metadata.is_file():
                    break
                berhenti.wait(0.01)
            self.assertTrue(json.loads(self.metadata.read_text(encoding="utf-8"))["available"])
            self.detektor.deteksi.assert_not_called()
        finally:
            berhenti.set()
            worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(json.loads(self.metadata.read_text(encoding="utf-8"))["reason"],
                         "source_stopped")
        self.capture.release.assert_called_once()

    def test_worker_replay_menghasilkan_snapshot_anotasi_dan_menutup_video(self):
        class ReaderReplay:
            camera_id = "cctv-A"
            replay_fps = 30.0
            replay_frame_index = 0

            def __init__(self, frame):
                self.frame = frame
                self.calls = 0
                self.ditutup = False

            def perbarui(self):
                self.calls += 1
                return "ok" if self.calls == 1 else "video_selesai"

            def snapshot(self, max_age_ms, *, age_basis):
                return self.frame, None

            def tutup(self):
                self.ditutup = True

        class Writer:
            nama = "cctv-A-replay-uji.mp4"
            codec = "mp4v"

            def __init__(self):
                self.frames = []
                self.ditutup = False

            def tulis(self, image):
                self.frames.append(image.copy())

            def tutup(self):
                self.ditutup = True
                return Path("hasil-uji.mp4")

        class Media:
            def __init__(self):
                self.writer = Writer()
                self.snapshot = None
                self.status = None

            def buka_penulis_rekaman(self, *args):
                return self.writer

            def simpan_snapshot(self, frame):
                self.snapshot = frame

            def tandai_snapshot_tidak_tersedia(self, camera_id, reason):
                self.status = (camera_id, reason)

        image = np.zeros((80, 96, 3), dtype=np.uint8)
        frame = FrameCCTV(
            "cctv-A", "frame-replay-uji", image,
            datetime.now(timezone.utc), 1.0, None,
        )
        reader = ReaderReplay(frame)
        media = Media()
        detector = Mock()
        detector.deteksi.return_value = [
            {"class_name": "car", "confidence": 0.9, "bbox_xyxy": [24, 49, 65, 73]},
        ]
        stop = Event()

        _putar_pembaca_replay(
            reader, stop, media=media, kamera=self.kamera,
            detektor=detector, frame_stride=1,
        )

        self.assertTrue(reader.ditutup)
        self.assertTrue(media.writer.ditutup)
        self.assertEqual(len(media.writer.frames), 1)
        self.assertIsNotNone(media.snapshot)
        self.assertFalse(np.array_equal(media.snapshot.image, image))
        self.assertEqual(media.status, ("cctv-A", "video_selesai"))

    def test_gagal_menyimpan_media_tidak_membatalkan_pengukuran(self):
        self._masukkan_frame(42)
        with patch.object(self.media, "simpan_frame_pengukuran", side_effect=OSError("media penuh")):
            with self.assertLogs("ai.pengukuran", level="ERROR"):
                hasil = self.api.ukur(phase="A")
        self.assertTrue(hasil["valid"])
        self.assertEqual(hasil["vehicle_count"], 1)

    def test_root_media_mengikuti_variabel_dashboard(self):
        with patch.dict("os.environ", {"DASHBOARD_MEDIA_ROOT": str(self.root)}):
            self.assertEqual(_root_media(), self.root)


if __name__ == "__main__":
    unittest.main()
