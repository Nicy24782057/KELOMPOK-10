import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.dashboard.api.sumber import SumberReplayLokal
from backend.kendali.koordinator import muat_konfigurasi_kendali
from backend.replay_dashboard import bentuk_detail, simpan_terbaru

ROOT = Path(__file__).resolve().parents[3]


class UjiReplayDashboard(unittest.TestCase):
    def setUp(self):
        self.kendali = muat_konfigurasi_kendali(ROOT / "configs/control.json", izinkan_draft=True)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def hasil(self, n=12, fase="A"):
        p = self.kendali.parameter[fase]
        return {
            "measurement_id": "uji-" + fase,
            "phase": fase, "camera_id": "cctv-" + fase, "valid": True,
            "reason": None, "config_version": self.kendali.fase[fase]["config_version"],
            "length_m": p.panjang_roi, "lanes": p.lajur,
            "vehicle_count": n, "class_counts": {"motorcycle": n, "car": 0, "bus": 0, "truck": 0},
            "density_k": 1000 * n / (p.panjang_roi * p.lajur),
        }

    def test_kategori_dan_durasi_memakai_parameter_asli(self):
        for fase in "ABC":
            for n in (0, 5, 12, 30):
                with self.subTest(fase=fase, n=n):
                    m = self.hasil(n, fase)
                    d = bentuk_detail(m, fase, self.kendali)
                    r = self.kendali.parameter[fase].hitung(m["density_k"], vehicle_count=n)
                    self.assertTrue(d["preview_only"])
                    self.assertEqual(d["plan"]["category"], r["kategori"])
                    self.assertEqual(d["plan"]["green_s"], r["durasi_hijau_detik"])
                    self.assertEqual(d["vehicle_count"], n)

    def test_batas_antrean_singkat_dan_statis(self):
        import json
        cfg = json.loads((ROOT / 'configs/control.json').read_text())
        for fase in "ABC":
            p = self.kendali.parameter[fase]
            for n in range(6):
                plan = bentuk_detail(self.hasil(n, fase), fase, self.kendali)["plan"]
                self.assertEqual((plan["category"], plan["green_s"]), ("singkat", 8))
            plan = bentuk_detail(self.hasil(6, fase), fase, self.kendali)["plan"]
            self.assertNotEqual(plan["category"], "singkat")
            self.assertEqual(cfg["phases"][fase]["green"]["static_s"], 30)
        t = cfg["timing"]
        self.assertEqual(3 * (30 + t["yellow_s"] + t["all_red_s"] + t["pre_green_s"]), 111)

    def test_validasi_gagal_tidak_membentuk_usulan(self):
        m = self.hasil()
        m["class_counts"]["car"] = 99
        d = bentuk_detail(m, "A", self.kendali)
        self.assertFalse(d["measurement_valid"])
        self.assertIsNone(d["vehicle_count"])
        self.assertIsNone(d["plan"])

    def test_sumber_dan_snapshot_ditimpa(self):
        d = {f"cctv-{fase}": bentuk_detail(self.hasil(fase=fase), fase, self.kendali)
             for fase in "ABC"}
        simpan_terbaru(self.root, d)
        src = SumberReplayLokal(self.root)
        indeks, galat = src.indeks_terbaru()
        self.assertIsNone(galat)
        self.assertEqual(len(indeks), 3)
        self.assertEqual(src.detail("uji-B", "cctv-B")[1], "replay_lokal")
        self.assertIsNone(src.detail("uji-B", "cctv-A")[0])
        src_kedaluwarsa = SumberReplayLokal(self.root, sekarang=datetime.now(timezone.utc) + timedelta(seconds=25))
        self.assertEqual(src_kedaluwarsa.indeks_terbaru()[0], {})
        simpan_terbaru(self.root, {})
        self.assertEqual(SumberReplayLokal(self.root).indeks_terbaru()[0], {})
        self.assertEqual(len(list(self.root.rglob("*.json"))), 1)
