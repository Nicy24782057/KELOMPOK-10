import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

import numpy as np

from ai.cctv_reader import PembacaCCTV


class UjiPembacaVideoReplay(unittest.TestCase):
    def test_file_replay_menghasilkan_status_selesai_saat_eof(self):
        capture = Mock()
        image = np.zeros((3, 4, 3), dtype=np.uint8)
        capture.read.side_effect = [(True, image), (False, None)]
        capture.get.return_value = 0
        reader = PembacaCCTV("cctv-A", capture, (4, 3), replay=True, replay_fps=1000)
        self.addCleanup(reader.tutup)

        self.assertEqual(reader.perbarui(), "ok")
        self.assertEqual(reader.replay_frame_index, 0)
        frame, reason = reader.snapshot(1000, age_basis="server_buffer_residence")
        self.assertIsNone(reason)
        self.assertEqual(frame.image.shape, (3, 4, 3))

        self.assertEqual(reader.perbarui(), "video_selesai")
        self.assertEqual(reader.snapshot(1000, age_basis="server_buffer_residence"),
                         (None, "video_selesai"))

    def test_replay_loop_mengulang_hanya_di_eof(self):
        capture = Mock()
        image = np.zeros((3, 4, 3), dtype=np.uint8)
        capture.read.side_effect = [(True, image), (False, None), (True, image)]
        capture.get.side_effect = [0, 1, 1, 0]
        capture.set.return_value = True
        reader = PembacaCCTV("cctv-A", capture, (4, 3), replay=True,
                             replay_fps=1000, replay_loop=True)
        cv2 = SimpleNamespace(CAP_PROP_FRAME_COUNT=7, CAP_PROP_POS_FRAMES=1, CAP_PROP_POS_MSEC=0)
        with patch.dict("sys.modules", {"cv2": cv2}):
            self.assertEqual(reader.perbarui(), "ok")
            pertama, _ = reader.snapshot(1000, age_basis="server_buffer_residence")
            self.assertEqual(reader.perbarui(), "ok")
            kedua, _ = reader.snapshot(1000, age_basis="server_buffer_residence")
        capture.set.assert_called_once_with(1, 0)
        self.assertEqual(reader.replay_frame_index, 0)
        self.assertEqual((pertama.replay_offset_ms, pertama.replay_loop_index), (0, 0))
        self.assertEqual((kedua.replay_offset_ms, kedua.replay_loop_index), (0, 1))
        self.assertNotEqual(pertama.frame_id, kedua.frame_id)

    def test_posisi_frame_tetap_setelah_buffer_diperbarui(self):
        capture = Mock()
        image = np.zeros((3, 4, 3), dtype=np.uint8)
        capture.read.return_value = True, image
        capture.get.side_effect = [0, 37.625, 102.0]
        reader = PembacaCCTV("cctv-A", capture, (4, 3), replay=True, replay_fps=1000)
        self.addCleanup(reader.tutup)
        reader.perbarui()
        reader.perbarui()
        frame, _ = reader.snapshot(1000, age_basis="server_buffer_residence")
        reader.perbarui()
        self.assertEqual(frame.replay_offset_ms, 38)
        self.assertEqual(reader.metadata_frame()["replay_position"]["offset_ms"], 102)

    def test_replay_loop_tidak_menyamarkan_gagal_dekode_di_tengah(self):
        capture = Mock()
        capture.read.return_value = (False, None)
        capture.get.side_effect = [100, 20]
        reader = PembacaCCTV("cctv-A", capture, (4, 3), replay=True,
                             replay_fps=1000, replay_loop=True)
        cv2 = SimpleNamespace(CAP_PROP_FRAME_COUNT=7, CAP_PROP_POS_FRAMES=1)
        with patch.dict("sys.modules", {"cv2": cv2}):
            self.assertEqual(reader.perbarui(), "video_selesai")
        capture.set.assert_not_called()


if __name__ == "__main__":
    unittest.main()
