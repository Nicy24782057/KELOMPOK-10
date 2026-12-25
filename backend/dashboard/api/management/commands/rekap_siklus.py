from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.models import Siklus
from api.siklus import rekap
from api.sumber import POLA_RENTANG, SumberTidakTerjangkau, buat_sumber


class Command(BaseCommand):
    help = 'Rekap siklus selesai dari telemetri ESP32 di InfluxDB.'

    def add_arguments(self, parser):
        parser.add_argument('--rentang', default='-15m', help='Jendela Flux, misalnya -15m atau -24h.')

    def handle(self, *args, **options):
        rentang = options['rentang']
        if not POLA_RENTANG.fullmatch(rentang):
            raise CommandError('Rentang tidak sah.')
        cfg = settings.DASHBOARD
        try:
            rows = buat_sumber().influx.peristiwa_siklus(cfg.get('controller_id', 'esp32-01'), rentang)
        except SumberTidakTerjangkau as exc:
            raise CommandError(str(exc)) from exc
        kamera = {item['phase']: item['camera_id'] for item in cfg['kamera']}
        records = list(rekap(rows, kamera))
        with transaction.atomic():
            for record in records:
                key = {name: record.pop(name) for name in ('controller_id', 'session_id', 'turn_id_awal')}
                existing = Siklus.objects.filter(**key).first()
                if existing:
                    for phase, data in record['fase'].items():
                        if data['vehicle_count'] is None:
                            data['vehicle_count'] = existing.fase[phase]['vehicle_count']
                Siklus.objects.update_or_create(**key, defaults=record)
        self.stdout.write(f'{len(records)} siklus selesai diperiksa.')
