"""Regresi pembacaan media yang ditulis AI untuk dashboard."""

import json

from .test_api import DasarUji, JPEG


class UjiMediaRizky(DasarUji):
    def test_snapshot_lama_ditandai_saat_pembaca_gagal(self):
        def status():
            data = self.c.get('/api/publik/kamera/').json()
            return next(item['snapshot'] for item in data['kamera'] if item['camera_id'] == 'cctv-A')

        self.assertEqual(status()['status_sumber'], 'aktif')
        self._tulis('snapshot/cctv-A/status.json', json.dumps({
            'camera_id': 'cctv-A', 'available': False, 'reason': 'decode_failed',
        }).encode())
        lama = status()
        self.assertTrue(lama['tersedia'])
        self.assertEqual(lama['status_sumber'], 'terlambat')
        self.assertNotIn('reason', lama)
        self._tulis('snapshot/cctv-A/status.json', json.dumps({
            'camera_id': 'cctv-A', 'available': True,
        }).encode())
        self.assertEqual(status()['status_sumber'], 'aktif')

    def test_detail_resmi_membaca_frame_id_yang_sama_setelah_snapshot_berganti(self):
        self.c.force_login(self.petugas)
        pengukuran = self.c.get('/api/instansi/pengukuran/meas-w11-203/').json()['pengukuran']
        self.assertEqual(pengukuran['frame_id'], 'frame-w11-A-0203')
        frame_url = pengukuran['frame']['url']
        self.assertEqual(frame_url, '/api/instansi/frame/cctv-A/frame-w11-A-0203.jpg')
        self._tulis('snapshot/cctv-A/terbaru.jpg', b'snapshot-baru')
        response = self.c.get(frame_url)
        self.addCleanup(response.close)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/jpeg')
        self.assertEqual(b''.join(response.streaming_content), JPEG)
        self.c.logout()
        self.assertEqual(self.c.get(frame_url).status_code, 401)
