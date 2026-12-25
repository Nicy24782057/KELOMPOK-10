import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import TestCase


class UjiFrameDelta(TestCase):
    def test_arsip_dan_metadata_frame_memakai_identitas_sama(self):
        tok = 'token-fixture-bukan-kredensial'
        deteksi = {
            'camera_id': 'cctv-A', 'frame_id': 'frame-1', 'width': 640, 'height': 480,
            'roi': [[0, 0], [640, 0], [640, 480]],
            'detections': [{'class_name': 'car', 'bbox_xyxy': [3, 4, 50, 60],
                            'confidence': 0.9, 'counted': True}],
        }
        with TemporaryDirectory() as media, self.settings(
            DASHBOARD_MEDIA_ROOT=Path(media), DASHBOARD_MEDIA_UPLOAD_TOKEN=tok
        ):
            upload = '/api/internal/media/frame-deteksi/cctv-A/'
            self.assertEqual(self.client.post(upload + 'frame-1.json/', json.dumps(deteksi),
                                              content_type='application/json').status_code, 403)
            self.assertEqual(self.client.post(upload + 'frame-2.json/', json.dumps(deteksi),
                                              content_type='application/json',
                                              HTTP_X_UPLOAD_TOKEN=tok).status_code, 400)
            self.assertEqual(self.client.post(upload + 'frame-1.json/', json.dumps(deteksi),
                                              content_type='application/json',
                                              HTTP_X_UPLOAD_TOKEN=tok).status_code, 200)
            original = '/api/internal/media/frame-asli/cctv-A/frame-1.png/'
            self.assertEqual(self.client.post(original, b'\x89PNG\r\n\x1a\n',
                                              content_type='image/png',
                                              HTTP_X_UPLOAD_TOKEN=tok).status_code, 200)
            url = '/api/instansi/frame-deteksi/cctv-A/frame-1/'
            self.assertEqual(self.client.get(url).status_code, 401)
            user = get_user_model().objects.create_superuser(username='petugas-frame')
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).json()['detections'][0]['confidence'], 0.9)
            self.assertEqual(self.client.get('/api/instansi/frame-deteksi/cctv-A/frame-2/').status_code, 404)
            response = self.client.get('/api/instansi/frame-asli/cctv-A/frame-1.png')
            try:
                self.assertEqual(response['Content-Type'], 'image/png')
                self.assertEqual(b''.join(response.streaming_content), b'\x89PNG\r\n\x1a\n')
            finally:
                response.close()
