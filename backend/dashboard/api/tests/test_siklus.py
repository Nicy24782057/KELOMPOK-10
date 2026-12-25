from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from api.models import Siklus

START = datetime(2026, 12, 25, 10, tzinfo=timezone.utc)


def rows(include_end=True):
    points = []
    for offset, phase in enumerate(('A', 'B', 'C', 'A')):
        if offset == 3 and not include_end:
            break
        turn = offset + 10
        base = offset * 24
        identity = dict(controller_id='esp32-01', session_id='boot-uji', turn_id=str(turn), phase=phase)
        mid = f'meas-{turn}' if phase != 'C' else ''
        for step, (event, lamp) in enumerate((
            ('green_started', 'green'), ('yellow_started', 'yellow'), ('all_red_started', 'all_red')
        )):
            seconds = base + (0, 20, 23)[step]
            points.append(dict(identity, message_type='status', event=event, lamp_state=lamp,
                               esp_monotonic_ms=str(1000 + seconds * 1000),
                               _time=(START + timedelta(seconds=seconds)).isoformat(),
                               mode='adaptive' if mid else 'static', measurement_id=mid))
        if mid and offset < 3:
            points.append(dict(identity, message_type='measurement', camera_id=f'cctv-{phase}',
                               valid='1', measurement_id=mid, vehicle_count=str(offset * 5),
                               _time=(START + timedelta(seconds=base - 1)).isoformat()))
    return points


class UjiSiklus(TestCase):
    def import_rows(self, events):
        with patch('api.management.commands.rekap_siklus.buat_sumber') as source:
            source.return_value.influx.peristiwa_siklus.return_value = events
            call_command('rekap_siklus', stdout=StringIO())

    def test_duplikasi_urutan_dan_refresh(self):
        events = rows()
        self.import_rows(events)
        self.import_rows(list(reversed(events)) + events)
        self.assertEqual(Siklus.objects.count(), 1)
        record = Siklus.objects.get()
        self.assertEqual(record.durasi_ms, 72000)
        self.assertEqual(record.fase['A']['vehicle_count'], 0)
        self.assertEqual(record.fase['B']['vehicle_count'], 5)
        self.assertIsNone(record.fase['C']['vehicle_count'])
        self.assertEqual(record.fase['C']['green_ms'], 20000)

        self.assertEqual(self.client.get('/api/instansi/siklus/').status_code, 401)
        user = get_user_model().objects.create_user(username='pengamat')
        self.client.force_login(user)
        self.assertEqual(self.client.get('/api/instansi/siklus/').status_code, 403)
        user.is_superuser = True
        user.save(update_fields=['is_superuser'])
        for _ in range(2):
            page = self.client.get('/api/instansi/siklus/?limit=1').json()
            self.assertEqual(page['siklus'][0]['total_terukur'], 5)
            self.assertEqual(page['siklus'][0]['lajur_terukur'], 2)
            self.assertIsNone(page['before'])

    def test_siklus_tidak_ditutup_oleh_sesi_baru_atau_fase_yang_hilang(self):
        events = rows()
        for item in events:
            if item['turn_id'] == '13':
                item['session_id'] = 'boot-baru'
        self.import_rows(events)
        self.import_rows(rows(include_end=False))
        self.import_rows([
            event for event in rows() if event.get('event') != 'all_red_started'
        ])
        self.assertFalse(Siklus.objects.exists())
