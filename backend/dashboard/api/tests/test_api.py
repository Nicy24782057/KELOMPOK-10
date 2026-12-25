"""Uji API dashboard S05-W11-T07 tanpa Node-RED, InfluxDB, maupun media asli.

Dari root repositori:
  py backend/dashboard/manage.py test api --settings=situs.settings_uji -v 2
"""
import io
import json
import os
import shutil
import tempfile
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from api import sumber
from api.sumber import (InfluxKlien, NodeRedKlien, SumberData, SumberTidakTerjangkau,
                        detail_dari_influx, urai_csv_flux)

KONFIG = {
    'versi': 'uji',
    'snapshot_segar_detik': 120,
    'rentang_data_influxdb': '-24h',
    'batas_waktu_sumber_detik': 1,
    'grup_petugas': 'petugas_instansi',
    'kamera': [
        {'camera_id': 'cctv-A', 'phase': 'A', 'nama': 'Kamera A', 'snapshot_publik': True},
        {'camera_id': 'cctv-B', 'phase': 'B', 'nama': 'Kamera B', 'snapshot_publik': True},
        {'camera_id': 'cctv-C', 'phase': 'C', 'nama': 'Kamera C', 'snapshot_publik': False},
    ],
}

# Bentuk respons mengikuti evidence/S05/pemeriksaan-dashboard-lokal.md (kontrak Ikrom).
DETAIL_A = {
    'measurement_id': 'meas-w11-203', 'session_id': 'ses-s05-w11-001', 'turn_id': 203,
    'controller_id': 'esp32-01', 'camera_id': 'cctv-A', 'frame_id': 'frame-w11-A-0203',
    'phase': 'A', 'measured_at': '2026-12-10T13:05:00.400+07:00', 'measurement_valid': True,
    'measurement_status': 'valid_with_vehicles', 'failure_reason': None, 'vehicle_count': 9,
    'density_k': 45, 'plan_available': True, 'plan_status': 'plan_ready',
    'plan': {'plan_id': 'plan-w11-203', 'planned_at': '2026-12-10T13:05:00.550+07:00',
             'category': 'sedang', 'green_proposed_s': 25, 'green_s': 25,
             'parameter_version': 'param-s04-A-v1'},
}
DETAIL_B_GAGAL = {
    'measurement_id': 'meas-w11-204', 'session_id': 'ses-s05-w11-001', 'turn_id': 204,
    'controller_id': 'esp32-01', 'camera_id': 'cctv-B', 'frame_id': 'frame-w11-B-0204',
    'phase': 'B', 'measured_at': '2026-12-10T13:06:00.000+07:00', 'measurement_valid': False,
    'measurement_status': 'measurement_failed', 'failure_reason': 'frame_age_exceeded',
    'vehicle_count': None, 'density_k': None, 'plan_available': False,
    'plan_status': 'plan_not_available', 'plan': None,
}
JPEG = b'\xff\xd8\xff\xe0' + b'0' * 64 + b'\xff\xd9'
MP4 = bytes(range(256)) * 4  # 1024 byte


class SumberPalsu:
    """Pengganti SumberData: indeks dan detail dari dict."""

    def __init__(self, indeks=None, detail=None, galat_indeks=None):
        self.indeks = indeks or {}
        self.detail_map = detail or {}
        self.galat_indeks = galat_indeks

    def indeks_terbaru(self):
        return dict(self.indeks), self.galat_indeks

    def detail(self, measurement_id, camera_id=None):
        hasil = self.detail_map.get(measurement_id)
        if hasil is None:
            return None, 'tidak_ditemukan'
        return dict(hasil[0]), hasil[1]


def sumber_standar():
    return SumberPalsu(
        indeks={'cctv-A': {'measurement_id': 'meas-w11-203'},
                'cctv-B': {'measurement_id': 'meas-w11-204'},
                'cctv-C': {'measurement_id': 'meas-w11-205'}},
        detail={'meas-w11-203': (DETAIL_A, 'nodered'),
                'meas-w11-204': (DETAIL_B_GAGAL, 'nodered'),
                'meas-w11-205': ({**DETAIL_A, 'measurement_id': 'meas-w11-205', 'camera_id': 'cctv-C',
                                  'frame_id': 'frame-w11-C-0205', 'phase': 'C'}, 'nodered')},
    )


class DasarUji(TestCase):
    def setUp(self):
        self.media = Path(tempfile.mkdtemp(prefix='dashboard-uji-'))
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        for cam in ('cctv-A', 'cctv-B', 'cctv-C'):
            self._tulis(f'snapshot/{cam}/terbaru.jpg', JPEG)
        self._tulis('frame/cctv-A/frame-w11-A-0203.jpg', JPEG)
        self._tulis('rekaman/cctv-A/cctv-a-uji.mp4', MP4)
        self._tulis('rahasia.txt', b'tidak boleh terbaca')
        pengaturan = override_settings(DASHBOARD=KONFIG, DASHBOARD_MEDIA_ROOT=self.media)
        pengaturan.enable()
        self.addCleanup(pengaturan.disable)
        patch = mock.patch('api.views.ambil_sumber', side_effect=sumber_standar)
        patch.start()
        self.addCleanup(patch.stop)

        User = get_user_model()
        grup = Group.objects.create(name='petugas_instansi')
        self.petugas = User.objects.create_user('petugas_uji', password='Rahasia-Uji-123')
        self.petugas.groups.add(grup)
        self.warga = User.objects.create_user('bukan_petugas', password='Rahasia-Uji-456')
        self.c = Client()

    def _tulis(self, rel, data):
        p = self.media / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def masuk_petugas(self):
        self.c.force_login(self.petugas)


class UjiPublik(DasarUji):
    def test_daftar_hanya_kamera_publik_dan_tanpa_data_internal(self):
        r = self.c.get('/api/publik/kamera/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Cache-Control'], 'no-store')
        data = r.json()
        self.assertEqual([k['camera_id'] for k in data['kamera']], ['cctv-A', 'cctv-B'])
        teks = r.content.decode()
        for terlarang in ('measurement_id', 'frame_id', 'meas-w11', 'frame-w11', 'vehicle_count',
                          'density_k', 'session_id', 'plan_id'):
            self.assertNotIn(terlarang, teks)

    def test_ringkasan_valid_gagal_dan_belum_tersedia(self):
        kam = {k['camera_id']: k for k in self.c.get('/api/publik/kamera/').json()['kamera']}
        a = kam['cctv-A']['ringkasan']
        self.assertEqual((a['kondisi'], a['kategori'], a['rekomendasi_hijau_s'], a['status_rencana']),
                         ('data_tersedia', 'sedang', 25, 'tersedia'))
        b = kam['cctv-B']['ringkasan']
        self.assertEqual((b['kondisi'], b['kategori'], b['status_rencana']),
                         ('pengukuran_gagal', None, 'belum_tersedia'))
        with mock.patch('api.views.ambil_sumber', return_value=SumberPalsu(galat_indeks='influxdb_tidak_terjangkau')):
            kosong = self.c.get('/api/publik/kamera/').json()['kamera'][0]['ringkasan']
        self.assertEqual(kosong['kondisi'], 'data_belum_tersedia')

    def test_status_snapshot_aktif_terlambat_dan_tidak_tersedia(self):
        lama = time.time() - 600
        os.utime(self.media / 'snapshot/cctv-B/terbaru.jpg', (lama, lama))
        kam = {k['camera_id']: k for k in self.c.get('/api/publik/kamera/').json()['kamera']}
        self.assertEqual(kam['cctv-A']['snapshot']['status_sumber'], 'aktif')
        self.assertEqual(kam['cctv-A']['snapshot']['url'], '/api/publik/kamera/cctv-A/snapshot.jpg')
        self.assertEqual(kam['cctv-B']['snapshot']['status_sumber'], 'terlambat')
        (self.media / 'snapshot/cctv-A/terbaru.jpg').unlink()
        snap = self.c.get('/api/publik/kamera/').json()['kamera'][0]['snapshot']
        self.assertEqual((snap['tersedia'], snap['status_sumber'], snap['url']), (False, 'tidak_tersedia', None))

    def test_snapshot_publik(self):
        r = self.c.get('/api/publik/kamera/cctv-A/snapshot.jpg')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'image/jpeg')
        self.assertEqual(b''.join(r.streaming_content), JPEG)
        r.close()
        # Kamera tanpa izin tayang, kamera tak dikenal, dan berkas hilang -> 404
        self.assertEqual(self.c.get('/api/publik/kamera/cctv-C/snapshot.jpg').status_code, 404)
        self.assertEqual(self.c.get('/api/publik/kamera/cctv-Z/snapshot.jpg').status_code, 404)
        (self.media / 'snapshot/cctv-B/terbaru.jpg').unlink()
        self.assertEqual(self.c.get('/api/publik/kamera/cctv-B/snapshot.jpg').status_code, 404)

    def test_publik_hanya_baca(self):
        self.assertEqual(self.c.post('/api/publik/kamera/').status_code, 405)
        self.assertEqual(self.c.delete('/api/publik/kamera/cctv-A/snapshot.jpg').status_code, 405)


class UjiAutentikasi(DasarUji):
    URL_INSTANSI = ['/api/instansi/kamera/', '/api/instansi/pengukuran/meas-w11-203/',
                    '/api/instansi/frame/cctv-A/frame-w11-A-0203.jpg', '/api/instansi/rekaman/',
                    '/api/instansi/rekaman/cctv-A/cctv-a-uji.mp4', '/api/instansi/kamera/cctv-C/snapshot.jpg']

    def test_anonim_401_bukan_petugas_403_petugas_200(self):
        for url in self.URL_INSTANSI:
            with self.subTest(url=url, peran='anonim'):
                r = self.c.get(url)
                self.assertEqual(r.status_code, 401)
                self.assertEqual(r.json()['error'], 'login_diperlukan')
        self.c.force_login(self.warga)
        for url in self.URL_INSTANSI:
            with self.subTest(url=url, peran='bukan_petugas'):
                self.assertEqual(self.c.get(url).status_code, 403)
        self.masuk_petugas()
        for url in self.URL_INSTANSI:
            with self.subTest(url=url, peran='petugas'):
                r = self.c.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r['Cache-Control'], 'private, no-store')
                if hasattr(r, 'streaming_content'):
                    r.close()

    def test_login_logout_dengan_csrf(self):
        c = Client(enforce_csrf_checks=True)
        body = json.dumps({'username': 'petugas_uji', 'password': 'Rahasia-Uji-123'})
        self.assertEqual(c.post('/api/auth/login/', body, content_type='application/json').status_code, 403)
        token = c.get('/api/auth/csrf/').json()['csrf_token']
        h = {'HTTP_X_CSRFTOKEN': token}
        salah = json.dumps({'username': 'petugas_uji', 'password': 'salah'})
        r = c.post('/api/auth/login/', salah, content_type='application/json', **h)
        self.assertEqual((r.status_code, r.json()['error']), (401, 'login_gagal'))
        r = c.post('/api/auth/login/', body, content_type='application/json', **h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {'ok': True, 'login': True, 'petugas': True, 'username': 'petugas_uji'})
        self.assertTrue(r.cookies['sessionid']['httponly'])
        self.assertEqual(c.get('/api/instansi/kamera/').status_code, 200)
        token = c.cookies['csrftoken'].value  # token berganti setelah login
        self.assertEqual(c.post('/api/auth/logout/', HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.assertEqual(c.get('/api/instansi/kamera/').status_code, 401)
        self.assertEqual(c.get('/api/auth/saya/').json()['login'], False)

    def test_login_input_tidak_sah(self):
        self.assertEqual(self.c.post('/api/auth/login/', 'bukan json', content_type='application/json').status_code, 400)
        self.assertEqual(self.c.post('/api/auth/login/', '{}', content_type='application/json').status_code, 400)
        self.assertEqual(self.c.post('/api/auth/login/', '[]', content_type='application/json').status_code, 400)
        self.assertEqual(self.c.get('/api/auth/login/').status_code, 405)

    def test_saya_bukan_petugas(self):
        self.c.force_login(self.warga)
        self.assertEqual(self.c.get('/api/auth/saya/').json(),
                         {'ok': True, 'login': True, 'petugas': False, 'username': 'bukan_petugas'})


class UjiInstansi(DasarUji):
    def setUp(self):
        super().setUp()
        self.masuk_petugas()

    def test_kamera_instansi_lengkap_dengan_frame(self):
        r = self.c.get('/api/instansi/kamera/')
        kam = {k['camera_id']: k for k in r.json()['kamera']}
        self.assertEqual(set(kam), {'cctv-A', 'cctv-B', 'cctv-C'})
        a = kam['cctv-A']
        self.assertEqual(a['sumber_detail'], 'nodered')
        self.assertEqual(a['pengukuran']['vehicle_count'], 9)
        self.assertEqual(a['pengukuran']['frame'],
                         {'tersedia': True, 'url': '/api/instansi/frame/cctv-A/frame-w11-A-0203.jpg'})
        self.assertEqual(a['snapshot']['url'], '/api/instansi/kamera/cctv-A/snapshot.jpg')
        # Frame B belum ada di media -> ditandai tidak tersedia, bukan URL rusak
        self.assertEqual(kam['cctv-B']['pengukuran']['frame'], {'tersedia': False, 'url': None})
        self.assertEqual(kam['cctv-B']['pengukuran']['failure_reason'], 'frame_age_exceeded')
        self.assertFalse(kam['cctv-C']['snapshot_publik'])

    def test_replay_lokal_hanya_petugas_dan_bukan_data_resmi_publik(self):
        d = dict(DETAIL_A, preview_only=True, measured_at=datetime.now(timezone.utc).isoformat(),
                 plan_status='preview_ready')
        self._tulis('pengukuran-replay/terbaru.json',
                    json.dumps({'preview_only': True, 'kamera': {'cctv-A': d}}).encode())
        with override_settings(DASHBOARD_REPLAY_DATA=True), mock.patch(
                'api.views.ambil_sumber', side_effect=sumber.buat_sumber):
            kamera = self.c.get('/api/instansi/kamera/').json()['kamera']
            a = next(k for k in kamera if k['camera_id'] == 'cctv-A')
            self.assertEqual(a['sumber_detail'], 'replay_lokal')
            self.assertTrue(a['pengukuran']['preview_only'])
            self.assertEqual(a['pengukuran']['vehicle_count'], DETAIL_A['vehicle_count'])
            publik = self.c.get('/api/publik/kamera/').json()['kamera']
            self.assertIsNone(publik[0]['ringkasan']['rekomendasi_hijau_s'])
            self.c.logout()
            self.assertEqual(self.c.get('/api/instansi/kamera/').status_code, 401)

    def test_detail_pengukuran(self):
        r = self.c.get('/api/instansi/pengukuran/meas-w11-203/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['pengukuran']['frame_id'], 'frame-w11-A-0203')
        self.assertEqual(self.c.get('/api/instansi/pengukuran/tidak-ada/').status_code, 404)
        self.assertEqual(self.c.get('/api/instansi/pengukuran/.tersembunyi/').status_code, 400)
        self.assertEqual(self.c.get('/api/instansi/pengukuran/a%20b/').status_code, 400)
        self.assertEqual(self.c.get('/api/instansi/pengukuran/..%2Fx/').status_code, 404)  # ditolak routing
        self.assertEqual(self.c.get('/api/instansi/pengukuran/meas-w11-203/?camera_id=cctv-Z').status_code, 400)
        mati = SumberPalsu()
        mati.detail = lambda mid, cam=None: (None, 'tidak_terjangkau')
        with mock.patch('api.views.ambil_sumber', return_value=mati):
            self.assertEqual(self.c.get('/api/instansi/pengukuran/meas-w11-203/').status_code, 503)

    def test_frame_dan_upaya_keluar_folder_media(self):
        r = self.c.get('/api/instansi/frame/cctv-A/frame-w11-A-0203.jpg')
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'image/jpeg'))
        r.close()
        for url in ['/api/instansi/frame/cctv-A/..%2F..%2Frahasia.jpg',
                    '/api/instansi/frame/cctv-A/....jpg',
                    '/api/instansi/frame/cctv-Z/frame-w11-A-0203.jpg',
                    '/api/instansi/frame/cctv-A/tidak-ada.jpg',
                    '/api/instansi/rekaman/cctv-A/..%2F..%2Frahasia.txt',
                    '/api/instansi/rekaman/cctv-A/cctv-a-uji.MP4.txt']:
            with self.subTest(url=url):
                self.assertEqual(self.c.get(url).status_code, 404)

    def test_daftar_rekaman(self):
        r = self.c.get('/api/instansi/rekaman/').json()['rekaman']
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]['camera_id'], r[0]['nama'], r[0]['ukuran_byte']), ('cctv-A', 'cctv-a-uji.mp4', 1024))
        self.assertEqual(r[0]['url'], '/api/instansi/rekaman/cctv-A/cctv-a-uji.mp4')

    def test_upload_frame_replay_dan_retensi(self):
        root = self.media / 'input'
        root.mkdir()
        with override_settings(DASHBOARD_REPLAY_INPUT_ROOT=root,
                               DASHBOARD_MEDIA_UPLOAD_TOKEN='x' * 40):
            for i in range(3):
                fid = f'{i:032x}'
                url = f'/api/internal/media/frame-replay/cctv-A/{fid}.jpg/'
                r = self.c.post(url, JPEG, content_type='image/jpeg', HTTP_X_UPLOAD_TOKEN='x' * 40)
                self.assertEqual(r.status_code, 200)
            folder = self.media / 'frame-replay/cctv-A'
            self.assertEqual(len(list(folder.glob('*.jpg'))), 2)
            r = self.c.get(f'/api/instansi/frame/cctv-A/{fid}.jpg')
            self.assertEqual(r.status_code, 200)
            r.close()
            self.assertEqual(self.c.get('/api/instansi/frame/cctv-A/' + '0'*32 + '.jpg').status_code, 404)
            self.assertEqual(self.c.post('/api/internal/media/snapshot/cctv-A/terbaru.jpg/',
                                         JPEG, content_type='image/jpeg',
                                         HTTP_X_UPLOAD_TOKEN='x' * 40).status_code, 200)

    def test_replay_menyajikan_hanya_video_asli_dengan_range(self):
        input_root = self.media / 'input'
        input_root.mkdir()
        for kamera in ('cctv-A', 'cctv-B', 'cctv-C'):
            (input_root / f'{kamera}.mp4').write_bytes(MP4)
        (input_root / 'lain.mp4').write_bytes(MP4)
        with override_settings(DASHBOARD_REPLAY_INPUT_ROOT=input_root):
            daftar = self.c.get('/api/instansi/rekaman/').json()['rekaman']
            self.assertEqual({r['nama'] for r in daftar},
                             {'cctv-A.mp4', 'cctv-B.mp4', 'cctv-C.mp4'})
            r = self.c.get('/api/instansi/rekaman/cctv-A/cctv-A.mp4', HTTP_RANGE='bytes=0-9')
            self.assertEqual(r.status_code, 206)
            self.assertEqual(b''.join(r.streaming_content), MP4[:10])
            r.close()
            for nama in ('cctv-B.mp4', 'lain.mp4', 'cctv-a-uji.mp4'):
                self.assertEqual(self.c.get(f'/api/instansi/rekaman/cctv-A/{nama}').status_code, 404)

    def test_rekaman_mendukung_range(self):
        url = '/api/instansi/rekaman/cctv-A/cctv-a-uji.mp4'
        r = self.c.get(url)
        self.assertEqual((r.status_code, r['Accept-Ranges'], r['Content-Type']), (200, 'bytes', 'video/mp4'))
        self.assertEqual(b''.join(r.streaming_content), MP4)
        r.close()
        kasus = [('bytes=0-9', 'bytes 0-9/1024', MP4[0:10]),
                 ('bytes=1000-', 'bytes 1000-1023/1024', MP4[1000:]),
                 ('bytes=-5', 'bytes 1019-1023/1024', MP4[-5:]),
                 ('bytes=1020-5000', 'bytes 1020-1023/1024', MP4[1020:])]
        for rentang, content_range, isi in kasus:
            with self.subTest(rentang=rentang):
                r = self.c.get(url, HTTP_RANGE=rentang)
                self.assertEqual(r.status_code, 206)
                self.assertEqual(r['Content-Range'], content_range)
                self.assertEqual(b''.join(r.streaming_content), isi)
                self.assertEqual(int(r['Content-Length']), len(isi))
        for rentang in ('bytes=2000-', 'bytes=5-1', 'items=0-1', 'bytes=-', 'bytes=0-1,5-6'):
            with self.subTest(rentang=rentang):
                r = self.c.get(url, HTTP_RANGE=rentang)
                self.assertEqual((r.status_code, r['Content-Range']), (416, 'bytes */1024'))


class UjiSumber(TestCase):
    def test_urai_csv_flux_beberapa_tabel(self):
        teks = (',result,table,_time,_value,camera_id\r\n'
                ',_result,0,2026-12-10T13:11:23Z,id-a,cctv-A\r\n'
                '\r\n'
                ',result,table,_time,_value,camera_id\r\n'
                ',_result,1,2026-12-10T13:10:45Z,id-b,cctv-B\r\n\r\n')
        baris = urai_csv_flux(teks)
        self.assertEqual([(b['camera_id'], b['_value']) for b in baris], [('cctv-A', 'id-a'), ('cctv-B', 'id-b')])

    def test_urai_csv_flux_membaca_default_tabel(self):
        teks = (
            '#datatype,string,long,dateTime:RFC3339,string,string,string\n'
            '#default,urut_waktu,,,,,\n'
            ',result,table,_time,_value,_field,camera_id\n'
            ',,0,2026-12-23T15:09:41.590Z,ukur-672,measurement_id,cctv-C\n'
        )
        hasil, = urai_csv_flux(teks)
        self.assertEqual(hasil['result'], 'urut_waktu')
        self.assertEqual(hasil['_value'], 'ukur-672')

    def test_ringkasan_mentah_memilih_rencana_milik_pengukuran(self):
        klien = InfluxKlien('http://127.0.0.1:8086', 'uji', 'org', 'traffic', '-24h', 2)
        tag = {'_time': '2026-12-23T15:09:41.590Z', 'camera_id': 'cctv-C',
               'phase': 'C', 'controller_id': 'esp32-01'}
        baris = [
            dict(tag, session_id=sesi, message_type=jenis, _field=kolom, _value=nilai)
            for sesi, jenis, kolom, nilai in (
                ('boot-lain', 'plan', 'measurement_id', 'ukur-lain'),
                ('boot-lain', 'plan', 'green_s', '15'),
                ('boot-uji', 'measurement', 'measurement_id', 'ukur-672'),
                ('boot-uji', 'measurement', 'vehicle_count', '17'),
                ('boot-uji', 'plan', 'measurement_id', 'ukur-672'),
                ('boot-uji', 'plan', 'green_s', '16'),
            )
        ]
        with mock.patch.object(klien, '_query', return_value=baris) as query:
            hasil = klien.ringkasan_measurement('ukur-672', 'cctv-C')
        self.assertEqual(hasil['measurement']['vehicle_count'], '17')
        self.assertEqual(hasil['plan']['green_s'], '16')
        self.assertNotIn('pivot(', query.call_args.args[0])

    def test_measurement_terbaru_mengabaikan_id_tidak_sah(self):
        k = InfluxKlien('http://x', 'token', 'org', 'traffic', '-24h', 1)
        with mock.patch.object(k, '_query', return_value=[
                {'camera_id': 'cctv-A', '_value': 'abc123', '_time': 't1'},
                {'camera_id': 'cctv-B', '_value': '../jahat', '_time': 't2'}]) as query:
            self.assertEqual(k.measurement_terbaru(), {'cctv-A': {'measurement_id': 'abc123', 'waktu': 't1'}})
        self.assertIn('group(columns: ["camera_id"]) |> sort(columns: ["_time"]) |> last()', query.call_args.args[0])

    def test_rentang_tidak_sah_ditolak(self):
        for buruk in ('-24h) |> drop()', '24h', '-1y', ''):
            with self.subTest(rentang=buruk), self.assertRaises(ValueError):
                InfluxKlien('http://x', 't', 'o', 'b', buruk, 1)

    def test_frame_influx_hanya_dari_pengukuran_valid(self):
        for valid, fid, expected in [('1', 'frame-A', 'frame-A'), ('0', 'frame-A', None),
                                     ('1', None, None), ('1', '../foto', None)]:
            with self.subTest(valid=valid, frame=fid):
                data = {'measurement': {'valid': valid, 'frame_id': fid},
                        'plan': {'plan_id': 'p1', 'frame_id': 'lain'}}
                self.assertEqual(detail_dari_influx(data, 'm1', 'cctv-A')['frame_id'], expected)

    def test_detail_dari_influx(self):
        gagal = detail_dari_influx({'measurement': {'valid': '0', 'vehicle_count': '0', 'density_k': '0',
                                                     '_time': 't', 'turn_id': '7', 'session_id': 's'}},
                                   'm1', 'cctv-A')
        self.assertEqual((gagal['measurement_status'], gagal['vehicle_count'], gagal['failure_reason'],
                          gagal['frame_id'], gagal['plan_available']),
                         ('measurement_failed', None, 'tidak_tercatat_di_influxdb', None, False))
        nol = detail_dari_influx({'measurement': {'valid': '1', 'vehicle_count': '0', 'density_k': '0'}}, 'm2', 'cctv-A')
        self.assertEqual((nol['measurement_status'], nol['vehicle_count']), ('zero_vehicle_valid', 0))
        lengkap = detail_dari_influx({
            'measurement': {'valid': '1', 'vehicle_count': '9', 'density_k': '45.5', '_time': 't'},
            'plan': {'plan_id': 'p1', 'category': 'tinggi', 'green_s': '40', 'green_proposed_s': '42', '_time': 't2'},
        }, 'm3', 'cctv-A')
        self.assertEqual((lengkap['vehicle_count'], lengkap['density_k'], lengkap['plan']['category'],
                          lengkap['plan']['green_s'], lengkap['plan_status']), (9, 45.5, 'tinggi', 40, 'plan_ready'))

    def test_sumber_data_memilih_nodered_lalu_cadangan(self):
        nr = mock.Mock()
        ix = mock.Mock(dikonfigurasi=True)
        src = SumberData(nr, ix)
        nr.measurement_plan.return_value = {'ok': True, **DETAIL_A}
        d, s = src.detail('meas-w11-203', 'cctv-A')
        self.assertEqual((s, d['frame_id']), ('nodered', 'frame-w11-A-0203'))
        self.assertNotIn('ok', d)
        nr.measurement_plan.return_value = None
        ix.ringkasan_measurement.return_value = {'measurement': {'valid': '1', 'vehicle_count': '3'}}
        d, s = src.detail('meas-w11-203', 'cctv-A')
        self.assertEqual((s, d['vehicle_count'], d['frame_id']), ('influxdb_cadangan', 3, None))
        nr.measurement_plan.side_effect = SumberTidakTerjangkau('mati')
        ix.ringkasan_measurement.return_value = None
        self.assertEqual(src.detail('meas-w11-203', 'cctv-A'), (None, 'tidak_terjangkau'))
        ix.dikonfigurasi = False
        nr.measurement_plan.side_effect = None
        nr.measurement_plan.return_value = None
        self.assertEqual(src.detail('meas-w11-203', 'cctv-A'), (None, 'tidak_ditemukan'))

    def test_indeks_tanpa_token(self):
        src = SumberData(mock.Mock(), InfluxKlien('http://x', '', 'o', 'b', '-24h', 1))
        self.assertEqual(src.indeks_terbaru(), ({}, 'influxdb_belum_dikonfigurasi'))

    def test_nodered_404_dan_respons_rusak(self):
        k = NodeRedKlien('http://nodered', 1)
        e404 = urllib.error.HTTPError('u', 404, 'nf', {}, io.BytesIO(b'{}'))
        with mock.patch('urllib.request.urlopen', side_effect=e404):
            self.assertIsNone(k.measurement_plan('meas-1'))
        e500 = urllib.error.HTTPError('u', 500, 'err', {}, io.BytesIO(b'{}'))
        with mock.patch('urllib.request.urlopen', side_effect=e500), self.assertRaises(SumberTidakTerjangkau):
            k.measurement_plan('meas-1')
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = b'{"ok": false}'
        with mock.patch('urllib.request.urlopen', return_value=resp), self.assertRaises(SumberTidakTerjangkau):
            k.measurement_plan('meas-1')
        with mock.patch('urllib.request.urlopen') as urlopen:
            self.assertIsNone(k.measurement_plan('../x'))
            urlopen.assert_not_called()


@override_settings(DASHBOARD=KONFIG)
class UjiPerintahAkunUji(TestCase):
    def test_buat_akun_lalu_tidak_mengubah_tanpa_reset(self):
        out = io.StringIO()
        call_command('siapkan_akun_uji', stdout=out)
        user = get_user_model().objects.get(username='petugas_uji')
        self.assertTrue(user.groups.filter(name='petugas_instansi').exists())
        self.assertFalse(user.is_staff or user.is_superuser)
        password = out.getvalue().split('simpan di tempat aman): ')[1].strip()
        self.assertTrue(user.check_password(password))
        out2 = io.StringIO()
        call_command('siapkan_akun_uji', stdout=out2)
        self.assertIn('password tidak diubah', out2.getvalue())
        user.refresh_from_db()
        self.assertTrue(user.check_password(password))

    def test_password_dari_env(self):
        with mock.patch.dict(os.environ, {'PW_UJI': 'Kata-Sandi-Uji-789'}):
            call_command('siapkan_akun_uji', '--password-env', 'PW_UJI', stdout=io.StringIO())
        self.assertTrue(get_user_model().objects.get(username='petugas_uji').check_password('Kata-Sandi-Uji-789'))
