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
        capture.get.side_effect = [1, 1]
        capture.set.return_value = True
        reader = PembacaCCTV("cctv-A", capture, (4, 3), replay=True,
                             replay_fps=1000, replay_loop=True)
        cv2 = SimpleNamespace(CAP_PROP_FRAME_COUNT=7, CAP_PROP_POS_FRAMES=1)
        with patch.dict("sys.modules", {"cv2": cv2}):
            self.assertEqual(reader.perbarui(), "ok")
            self.assertEqual(reader.perbarui(), "ok")
        capture.set.assert_called_once_with(1, 0)
        self.assertEqual(reader.replay_frame_index, 0)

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
