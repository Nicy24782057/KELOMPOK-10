"""Uji kontrak keluaran AI dengan buffer CCTV lokal dan detektor terkontrol."""

import unittest
from unittest.mock import Mock, patch

import numpy as np

from ai.cctv_reader import PembacaCCTV
from ai.pengukuran import PengukuranAI


class UjiKondisiAI(unittest.TestCase):
    def setUp(self):
        self.video = Mock()
        self.video.read.return_value = True, np.zeros((48, 64, 3), dtype=np.uint8)
        self.pembaca = PembacaCCTV("cctv-A", self.video, (64, 48))
        self.detektor = Mock()
        self.detektor.deteksi.return_value = []
        self.kamera = {
            "phase": "A",
            "camera_id": "cctv-A",
            "expected_size": [64, 48],
            "roi": [[0, 0], [63, 0], [63, 47], [0, 47]],
            "length_m": 18,
            "lanes": 1,
            "age_basis": "server_buffer_residence",
            "max_frame_age_ms": 1000,
        }
        self.ai = PengukuranAI(
            {"config_version": "uji-w14", "cameras": {"A": self.kamera}},
            {"cctv-A": self.pembaca},
            self.detektor,
            model_version="detektor-uji",
            inference_version="uji-lokal",
        )

    def periksa_gagal(self, hasil, alasan):
        self.assertFalse(hasil["valid"])
        self.assertEqual(hasil["reason"], alasan)
        self.assertIsNone(hasil["vehicle_count"])
        self.assertIsNone(hasil["density_k"])
        self.detektor.deteksi.assert_not_called()

    def test_roi_valid_tanpa_kendaraan(self):
        with patch("ai.cctv_reader.monotonic", side_effect=(10, 10.5)):
            self.pembaca.perbarui()
            hasil = self.ai.ukur(phase="A")
        self.assertTrue(hasil["valid"])
        self.assertIsNone(hasil["reason"])
        self.assertEqual(hasil["vehicle_count"], 0)
        self.assertEqual(hasil["density_k"], 0)
        self.detektor.deteksi.assert_called_once()

    def test_belum_ada_frame(self):
        self.periksa_gagal(self.ai.ukur(phase="A"), "frame_unavailable")

    def test_dekode_gagal(self):
        self.video.read.return_value = False, None
        self.pembaca.perbarui()
        self.periksa_gagal(self.ai.ukur(phase="A"), "decode_failed")

    def test_frame_kedaluwarsa(self):
        with patch("ai.cctv_reader.monotonic", side_effect=(10, 11.25)):
            self.pembaca.perbarui()
            hasil = self.ai.ukur(phase="A")
        self.periksa_gagal(hasil, "frame_stale")
        self.assertEqual(hasil["frame_age_ms"], 1250)

    def test_roi_tidak_valid(self):
        self.kamera["roi"] = [[0, 0], [80, 0], [60, 47], [0, 47]]
        self.periksa_gagal(self.ai.ukur(phase="A"), "invalid_camera_config")
