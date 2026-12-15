import csv
import json
import tempfile
import unittest
from pathlib import Path
from threading import Event

from ai.cctv_reader import PembacaCCTV
from ai.pengukuran import PengukuranAI
from ai.waktu_pengukuran import KOLOM, PencatatWaktuAI
from backend.kendali.penyedia import PenyediaAI


ROOT = Path(__file__).resolve().parents[2]


class FrameUji:
    shape = (720, 1280, 3)
    size = 1

    def copy(self):
        return self


class CaptureUji:
    def read(self):
        return True, FrameUji()


class DetektorUji:
    def deteksi(self, frame, *, waktu=None):
        if waktu is not None:
            waktu.update(prapemrosesan_ms=1, inferensi_ms=2, pascapemrosesan_ms=3)
        return []


class UjiWaktuAI(unittest.TestCase):
    def test_pengukuran_valid_dan_gagal_tercatat_dengan_id_yang_sama(self):
        cfg = json.loads((ROOT / "configs/cameras.s05-integrasi.json").read_text())
        reader = PembacaCCTV("cctv-A", CaptureUji(), (1280, 720))
        readers = {"cctv-A": reader}
        pengukuran = PengukuranAI(cfg, readers, DetektorUji(),
                                 model_version="model-uji", inference_version="inferensi-uji")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "waktu-ai.csv"
            pencatat = PencatatWaktuAI(path, run_id="w12-uji", mode_uji="lokal_rekaman")
            provider = PenyediaAI(pengukuran, readers, Event(), [], pencatat_waktu=pencatat)
            gagal = provider.ukur(phase="A")
            self.assertEqual(reader.perbarui(), "ok")
            valid = provider.ukur(phase="A")
            PencatatWaktuAI(path, run_id="w12-uji", mode_uji="lokal_rekaman")
            with path.open(encoding="utf-8", newline="") as stream:
                parser = csv.DictReader(stream)
                self.assertEqual(parser.fieldnames, list(KOLOM))
                rows = list(parser)
        self.assertEqual(len(rows), 2)
        self.assertFalse(gagal["valid"])
        self.assertEqual(gagal["reason"], "frame_unavailable")
        self.assertEqual(rows[0]["measurement_id"], gagal["measurement_id"])
        self.assertEqual(rows[0]["inferensi_ms"], "")
        self.assertGreaterEqual(float(rows[0]["total_ai_ms"]), 0)
        self.assertTrue(valid["valid"])
        self.assertEqual(valid["vehicle_count"], 0)
        self.assertNotIn("total_ai_ms", valid)
        self.assertEqual(rows[1]["measurement_id"], valid["measurement_id"])
        self.assertEqual(rows[1]["inferensi_ms"], "2")
        self.assertGreaterEqual(float(rows[1]["total_ai_ms"]), float(rows[1]["deteksi_total_ms"]))


if __name__ == "__main__":
    unittest.main()
