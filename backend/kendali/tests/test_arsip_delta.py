from threading import Event, get_ident
from types import SimpleNamespace
from unittest import TestCase

from ai.media_cctv import PekerjaArsipPengukuran


class UjiArsipDelta(TestCase):
    def test_arsip_dikerjakan_di_luar_thread_pengukuran(self):
        selesai = Event()
        hasil = []

        def simpan(*, frame, metadata):
            hasil.append((frame.camera_id, metadata['frame_id'], get_ident()))
            selesai.set()

        arsip = PekerjaArsipPengukuran(SimpleNamespace(simpan_frame_pengukuran=simpan))
        self.addCleanup(arsip.tutup)
        arsip.simpan_frame_pengukuran(frame=SimpleNamespace(camera_id='cctv-A'),
                                     metadata={'frame_id': 'frame-A'})
        self.assertTrue(selesai.wait(2))
        self.assertEqual(hasil[0][:2], ('cctv-A', 'frame-A'))
        self.assertNotEqual(hasil[0][2], get_ident())
