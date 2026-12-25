from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from api.sumber import InfluxKlien, SumberTidakTerjangkau, bentuk_status_lampu

WAKTU = datetime(2026, 12, 19, 17, 30, tzinfo=timezone.utc)


def baris(result='status', **ubah):
    return {
        'result': result, '_time': WAKTU.isoformat(), 'lamp_state': 'green',
        'remaining_s': '8', 'applied_green_s': '8', 'phase': 'A', 'mode': 'adaptive',
        'controller_id': 'esp32-01', 'session_id': 'boot-sekarang', 'turn_id': '7',
        'plan_id': 'plan-7', 'measurement_id': 'ukur-7', **ubah,
    }


def peristiwa_yolo(**ubah):
    return baris('yolo', **{
        'phase': 'B', 'turn_id': '8', 'message_type': 'trigger', 'remaining_s': '5', **ubah,
    })


class UjiBentukStatus(SimpleTestCase):
    def test_durasi_timer_dan_sisa_dibatasi_secara_terpisah(self):
        data = bentuk_status_lampu(
            [baris(remaining_s='3'), baris('hijau')], WAKTU + timedelta(seconds=1),
        )
        self.assertEqual(data['aktif']['applied_green_s'], 8)
        self.assertEqual(data['aktif']['berlaku_ms'], 2000)
        self.assertEqual(data['terakhir']['A']['turn_id'], 7)

    def test_cadangan_tanpa_plan_dan_tanpa_pengukuran(self):
        static = {'mode': 'static', 'plan_id': '', 'measurement_id': '', 'applied_green_s': '30'}
        data = bentuk_status_lampu([baris(remaining_s='30', **static), baris('hijau', **static)], WAKTU)
        self.assertEqual(data['aktif']['applied_green_s'], 30)
        self.assertIsNone(data['aktif']['plan_id'])
        self.assertIsNone(data['aktif']['measurement_id'])

    def test_merah_bersama_hanya_sah_selama_timer_fisik(self):
        data = bentuk_status_lampu(
            [baris(lamp_state='all_red', remaining_s='1')], WAKTU + timedelta(seconds=1),
        )
        self.assertEqual(data['aktif']['lamp_state'], 'all_red')
        self.assertEqual(data['aktif']['berlaku_ms'], 3000)
        self.assertEqual(data['aktif']['lampu_berlaku_ms'], 0)

    def test_kuning_awal_memakai_fase_dan_timer_yang_dilaporkan(self):
        data = bentuk_status_lampu(
            [baris(lamp_state='pre_green', phase='B', mode='transition', remaining_s='3')],
            WAKTU + timedelta(seconds=2),
        )
        self.assertEqual(data['aktif']['phase'], 'B')
        self.assertEqual(data['aktif']['lamp_state'], 'pre_green')
        self.assertEqual(data['aktif']['berlaku_ms'], 1000)
        self.assertEqual(data['aktif']['lampu_berlaku_ms'], 1000)

    def test_status_yang_lewat_dan_hijau_dari_boot_lama(self):
        data = bentuk_status_lampu(
            [baris(), baris('hijau', phase='B', session_id='boot-lama')], WAKTU + timedelta(seconds=8),
        )
        self.assertEqual(data, {'aktif': None, 'terakhir': {}, 'terakhir_diterima': WAKTU.isoformat()})

    def test_firmware_lama_tidak_menyamakan_sisa_dengan_durasi_timer(self):
        data = bentuk_status_lampu([baris(applied_green_s='', remaining_s='8')], WAKTU)
        self.assertIsNone(data['aktif']['applied_green_s'])
        self.assertEqual(data['terakhir'], {})

    def test_yolo_menandai_giliran_berikutnya_selama_belum_ada_hasil(self):
        rows = [baris(), peristiwa_yolo(), peristiwa_yolo(message_type='measurement', turn_id='5')]
        status = bentuk_status_lampu(rows, WAKTU + timedelta(seconds=1), dengan_yolo=True)
        self.assertEqual(status['aktif']['phase'], 'A')
        self.assertEqual(status['yolo'], {'phase': 'B', 'berlaku_ms': 7000})

    def test_yolo_berakhir_saat_plan_atau_measurement_masuk(self):
        for jenis in ('plan', 'measurement'):
            with self.subTest(jenis=jenis):
                rows = [baris(), peristiwa_yolo(), peristiwa_yolo(message_type=jenis)]
                self.assertIsNone(bentuk_status_lampu(rows, WAKTU, dengan_yolo=True)['yolo'])

    def test_yolo_tidak_mengikuti_sesi_lama_pemicu_usang_atau_giliran_terkunci(self):
        for rows in (
            [baris(), peristiwa_yolo(session_id='boot-lama')],
            [baris(), peristiwa_yolo(_time=(WAKTU - timedelta(seconds=9)).isoformat())],
            [baris(event='turn_locked'), peristiwa_yolo()],
            [baris(phase='C'), peristiwa_yolo()],
        ):
            with self.subTest(rows=rows):
                self.assertIsNone(bentuk_status_lampu(rows, WAKTU, dengan_yolo=True)['yolo'])

    def test_status_mentah_memisahkan_id_statis_dari_adaptif(self):
        klien = InfluxKlien('http://127.0.0.1:8086', 'uji', 'org', 'traffic', '-24h', 2)
        lama = baris(mode='static', turn_id='667', remaining_s='30', applied_green_s='30',
                     plan_id='', measurement_id='')
        baru = baris(_time=(WAKTU + timedelta(seconds=30)).isoformat(), turn_id='670',
                     applied_green_s='14', remaining_s='14', plan_id='plan-670',
                     measurement_id='ukur-670')
        tag = ('_time', 'controller_id', 'session_id', 'phase')
        raw = []
        for row in (lama, baru):
            for key in ('mode', 'lamp_state', 'turn_id', 'remaining_s', 'applied_green_s',
                        'plan_id', 'measurement_id'):
                raw.append({**{name: row[name] for name in tag}, 'message_type': 'status',
                            '_field': key, '_value': row[key]})
        with (patch.object(klien, '_query', return_value=list(reversed(raw))),
              patch('api.sumber.datetime', wraps=datetime) as waktu):
            waktu.now.return_value = WAKTU + timedelta(seconds=32)
            data = klien.status_lampu('esp32-01')
        self.assertEqual(data['aktif']['turn_id'], 670)
        self.assertEqual(data['aktif']['plan_id'], 'plan-670')
        self.assertEqual(data['aktif']['measurement_id'], 'ukur-670')
        self.assertEqual(data['terakhir']['A']['applied_green_s'], 14)

    def test_kueri_terbatas_pada_status_kendali(self):
        klien = InfluxKlien('http://127.0.0.1:8086', 'uji', 'org', 'traffic', '-24h', 2)
        with patch.object(klien, '_query', return_value=[]) as query:
            self.assertEqual(klien.status_lampu('esp32-01'), {'aktif': None, 'terakhir': {}, 'terakhir_diterima': None})
        flux = query.call_args.args[0]
        self.assertIn('r.controller_id == "esp32-01"', flux)
        self.assertIn('r.message_type == "status"', flux)
        self.assertIn('"applied_green_s"', flux)
        self.assertNotIn('pivot(', flux)
        self.assertNotIn('yield(name: "yolo")', flux)
        with patch.object(klien, '_query', return_value=[]) as query:
            self.assertIsNone(klien.status_lampu('esp32-01', dengan_yolo=True)['yolo'])
        self.assertIn('yield(name: "yolo")', query.call_args.args[0])


@override_settings(DASHBOARD={
    'grup_petugas': 'petugas_instansi',
    'kamera': [{'camera_id': 'cctv-A', 'phase': 'A', 'snapshot_publik': True},
               {'camera_id': 'cctv-B', 'phase': 'B', 'snapshot_publik': False}],
})
class UjiStatusLampuApi(TestCase):
    def setUp(self):
        self.data = bentuk_status_lampu(
            [baris(), baris('hijau'), baris('hijau', phase='B'), peristiwa_yolo()],
            WAKTU, dengan_yolo=True,
        )

    def test_publik_hanya_fase_diizinkan_tanpa_id_internal(self):
        with patch('api.views.ambil_sumber') as src:
            src.return_value.status_lampu.return_value = self.data
            data = self.client.get(reverse('publik-status-lampu')).json()
        self.assertEqual(data['aktif']['applied_green_s'], 8)
        self.assertNotIn('session_id', data['aktif'])
        self.assertNotIn('plan_id', data['aktif'])
        self.assertNotIn('yolo', data)
        self.assertEqual(list(data['terakhir']), ['A'])

    def test_petugas_menerima_identitas_giliran_dan_fase_cadangan(self):
        url = reverse('instansi-status-lampu')
        self.assertEqual(self.client.get(url).status_code, 401)
        user = get_user_model().objects.create_user(username='petugas-uji')
        user.groups.add(Group.objects.create(name='petugas_instansi'))
        self.client.force_login(user)
        with patch('api.views.ambil_sumber') as src:
            src.return_value.status_lampu.return_value = self.data
            data = self.client.get(url).json()
        self.assertEqual(data['aktif']['session_id'], 'boot-sekarang')
        self.assertEqual(data['aktif']['turn_id'], 7)
        self.assertEqual(data['aktif']['plan_id'], 'plan-7')
        self.assertEqual(data['yolo']['phase'], 'B')
        src.return_value.status_lampu.assert_called_once_with('esp32-01', dengan_yolo=True)
        self.assertEqual(list(data['terakhir']), ['A', 'B'])

    def test_kegagalan_influx_menghasilkan_503(self):
        with patch('api.views.ambil_sumber') as src:
            src.return_value.status_lampu.side_effect = SumberTidakTerjangkau()
            response = self.client.get(reverse('publik-status-lampu'))
        self.assertEqual(response.status_code, 503)
