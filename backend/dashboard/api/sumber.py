"""Sumber data dashboard: indeks InfluxDB dan detail resmi API internal Node-RED.

Alur per kamera:
1. InfluxDB (traffic_events) memberi measurement_id terbaru per camera_id.
2. Node-RED GET /api/internal/measurement-plan/:measurement_id memberi detail resmi
   (frame_id, status pengukuran, rencana) -> sumber_detail = "nodered".
3. Bila Node-RED tidak punya data itu (indeksnya di memori, hilang saat restart), ringkasan
   diambil dari InfluxDB -> sumber_detail = "influxdb_cadangan"; frame_id tersedia untuk pengukuran baru yang menyertakannya.
"""
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .influx_events import susun_peristiwa_influx, urai_csv_flux

log = logging.getLogger('api')

POLA_ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$')
POLA_RENTANG = re.compile(r'^-\d{1,4}(m|h|d|w)$')


class SumberTidakTerjangkau(Exception):
    """Layanan sumber tidak menjawab atau menjawab di luar kontrak."""


def id_sah(nilai):
    return isinstance(nilai, str) and bool(POLA_ID.match(nilai))


def _flux_str(nilai):
    return '"' + str(nilai).replace('\\', '\\\\').replace('"', '\\"') + '"'


class NodeRedKlien:
    def __init__(self, base_url, timeout):
        self.base_url = base_url
        self.timeout = timeout

    def measurement_plan(self, measurement_id):
        """Detail measurement+plan; None bila Node-RED menjawab measurement_not_found."""
        if not id_sah(measurement_id):
            return None
        url = f'{self.base_url}/api/internal/measurement-plan/{urllib.parse.quote(measurement_id, safe="")}'
        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise SumberTidakTerjangkau(f'Node-RED HTTP {e.code}') from e
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            raise SumberTidakTerjangkau(f'Node-RED: {e}') from e
        if not isinstance(data, dict) or data.get('ok') is not True:
            raise SumberTidakTerjangkau('Node-RED: respons di luar kontrak')
        return data


class InfluxKlien:
    def __init__(self, base_url, token, org, bucket, rentang, timeout):
        self.base_url = base_url
        self.token = token
        self.org = org
        self.bucket = bucket
        if not POLA_RENTANG.match(str(rentang)):
            raise ValueError(f'rentang_data_influxdb tidak sah: {rentang!r} (contoh: -24h)')
        self.rentang = rentang
        self.timeout = timeout

    @property
    def dikonfigurasi(self):
        return bool(self.token)

    def _query(self, flux):
        if not self.dikonfigurasi:
            raise SumberTidakTerjangkau('InfluxDB: DASHBOARD_INFLUXDB_TOKEN belum diisi')
        url = f'{self.base_url}/api/v2/query?org={urllib.parse.quote(self.org)}'
        req = urllib.request.Request(url, data=flux.encode('utf-8'), method='POST', headers={
            'Authorization': f'Token {self.token}',
            'Content-Type': 'application/vnd.flux',
            'Accept': 'application/csv',
        })
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return urai_csv_flux(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            raise SumberTidakTerjangkau(f'InfluxDB HTTP {e.code}') from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise SumberTidakTerjangkau(f'InfluxDB: {e}') from e

    def _awal(self):
        return f'from(bucket: {_flux_str(self.bucket)}) |> range(start: {self.rentang})'

    def measurement_terbaru(self):
        """{camera_id: {"measurement_id", "waktu"}} dari peristiwa measurement terakhir."""
        flux = (self._awal() + ' |> filter(fn: (r) => r._measurement == "traffic_events"'
                ' and r.message_type == "measurement" and r._field == "measurement_id")'
                ' |> group(columns: ["camera_id"]) |> sort(columns: ["_time"]) |> last()')
        hasil = {}
        for r in self._query(flux):
            cam, mid = r.get('camera_id'), r.get('_value')
            if cam and id_sah(mid):
                hasil[cam] = {'measurement_id': mid, 'waktu': r.get('_time') or None}
        return hasil

    def _query_peristiwa(self, flux):
        try:
            return susun_peristiwa_influx(self._query(flux))
        except ValueError as e:
            raise SumberTidakTerjangkau(f'InfluxDB: {e}') from e

    def peristiwa_siklus(self, controller_id, rentang):
        if not POLA_RENTANG.fullmatch(rentang):
            raise ValueError('Rentang tidak sah.')
        flux = (
            'from(bucket: ' + _flux_str(self.bucket) + ') |> range(start: ' + rentang + ')'
            ' |> filter(fn: (r) => r._measurement == "traffic_events"'
            ' and r.controller_id == ' + _flux_str(controller_id)
            + ' and (r.message_type == "status" or r.message_type == "measurement"))'
            ' |> filter(fn: (r) => contains(value: r._field, set: ["turn_id", "event_id",'
            ' "event", "lamp_state", "mode", "esp_monotonic_ms", "measurement_id",'
            ' "vehicle_count", "valid"]))'
        )
        return self._query_peristiwa(flux)

    def status_lampu(self, controller_id, *, dengan_yolo=False):
        """Baca status dan permintaan YOLO dengan identitas setiap point tetap utuh."""
        flux = (
            'from(bucket: ' + _flux_str(self.bucket) + ') |> range(start: -4m)'
            ' |> filter(fn: (r) => r._measurement == "traffic_events"'
            ' and r.controller_id == ' + _flux_str(controller_id) + ' and r.message_type == "status")'
            ' |> filter(fn: (r) => contains(value: r._field, set: ["event", "lamp_state",'
            ' "remaining_s", "applied_green_s", "mode", "turn_id", "plan_id", "measurement_id"]))'
            ' |> yield(name: "status_mentah")'
        )
        if dengan_yolo:
            flux += (
                '\nfrom(bucket: ' + _flux_str(self.bucket) + ') |> range(start: -15s)'
                ' |> filter(fn: (r) => r._measurement == "traffic_events"'
                ' and r.controller_id == ' + _flux_str(controller_id)
                + ' and (r.message_type == "trigger" or r.message_type == "measurement" or r.message_type == "plan")'
                ' and (r._field == "turn_id" or r._field == "remaining_s"))'
                ' |> yield(name: "yolo")'
            )
        return bentuk_status_lampu(pilih_status_lampu(self._query_peristiwa(flux)), dengan_yolo=dengan_yolo)

    def ringkasan_measurement(self, measurement_id, camera_id):
        """Field measurement dan plan dari InfluxDB untuk satu measurement_id (cadangan)."""
        if not id_sah(measurement_id) or not id_sah(camera_id):
            return None
        flux = ('peristiwa = ' + self._awal() + ' |> filter(fn: (r) => r._measurement == "traffic_events"'
                f' and r.camera_id == {_flux_str(camera_id)}'
                ' and (r.message_type == "measurement" or r.message_type == "plan"))\n'
                'waktu = peristiwa |> filter(fn: (r) => r._field == "measurement_id"'
                f' and r._value == {_flux_str(measurement_id)})'
                ' |> group() |> findColumn(fn: (key) => true, column: "_time")\n'
                'peristiwa |> filter(fn: (r) => contains(value: r._time, set: waktu))')
        per_jenis = {}
        for r in self._query_peristiwa(flux):
            if r.get('measurement_id') != measurement_id:
                continue
            jenis = r['message_type']
            if jenis not in per_jenis or _waktu_point(r) >= _waktu_point(per_jenis[jenis]):
                per_jenis[jenis] = r
        return per_jenis or None


def _waktu_point(row):
    try:
        waktu = datetime.fromisoformat(row['_time'])
        if waktu.tzinfo is not None:
            return waktu
    except (KeyError, TypeError, ValueError):
        pass
    return datetime.min.replace(tzinfo=timezone.utc)


def pilih_status_lampu(rows):
    """Ambil status terakhir dan awal hijau terakhir per fase pada sesi yang sama."""
    urutan_event = {'turn_locked': 0, 'pre_green_started': 2, 'green_started': 2,
                    'yellow_started': 2, 'all_red_started': 2}
    urut = sorted(rows, key=lambda row: (_waktu_point(row), urutan_event.get(row.get('event'), 1)),
                  reverse=True)
    status = [row for row in urut if row.get('message_type') == 'status']
    if not status:
        return []
    terbaru = status[0]
    hijau = {}
    for row in status:
        if (row.get('session_id') == terbaru.get('session_id')
                and row.get('controller_id') == terbaru.get('controller_id')
                and row.get('lamp_state') == 'green' and row.get('applied_green_s')):
            hijau.setdefault(row.get('phase'), dict(row, result='hijau'))
    return [dict(terbaru, result='status'), *hijau.values(),
            *(row for row in urut if row.get('result') == 'yolo')]


def _angka(nilai, jenis=float):
    try:
        return jenis(nilai)
    except (TypeError, ValueError):
        return None


def bentuk_status_lampu(rows, sekarang=None, *, dengan_yolo=False):
    """Keadaan aktif berakhir saat timer status habis, termasuk bila pesan berikutnya hilang."""
    def detik(nilai):
        angka = _angka(nilai)
        return int(angka) if angka is not None and angka.is_integer() and angka >= 0 else None

    def detail(row):
        fase = row.get('phase')
        return {
            'phase': fase if fase in ('A', 'B', 'C') else None,
            'lamp_state': row.get('lamp_state'),
            'mode': row.get('mode') or None,
            'waktu': row.get('_time'),
            'applied_green_s': detik(row.get('applied_green_s')) or None,
            'controller_id': row.get('controller_id'),
            'session_id': row.get('session_id'),
            'turn_id': detik(row.get('turn_id')),
            'plan_id': row.get('plan_id') or None,
            'measurement_id': row.get('measurement_id') or None,
        }

    sekarang = sekarang or datetime.now(timezone.utc)
    data = {'aktif': None, 'terakhir': {}, 'terakhir_diterima': None}
    if dengan_yolo:
        data['yolo'] = None
    terbaru = next((row for row in rows if row.get('result') == 'status'), None)
    if terbaru is None:
        return data

    terakhir = {}
    for row in rows:
        if (row.get('result') == 'hijau' and row.get('session_id') == terbaru.get('session_id')
                and row.get('controller_id') == terbaru.get('controller_id')):
            hijau = detail(row)
            if hijau['phase'] and hijau['applied_green_s'] and hijau['mode'] in ('adaptive', 'static'):
                terakhir[hijau['phase']] = hijau

    aktif = detail(terbaru)
    data['terakhir_diterima'] = aktif['waktu']
    try:
        waktu = datetime.fromisoformat(aktif['waktu'])
        sisa = detik(terbaru.get('remaining_s')) or 0
        akhir_sinyal = waktu + timedelta(seconds=sisa)
        masa_berlaku = akhir_sinyal
        if aktif['lamp_state'] == 'all_red':
            # Firmware lama melewati kuning-awal tanpa mengirim status.
            masa_berlaku += timedelta(seconds=3)
        if waktu <= sekarang < masa_berlaku:
            aktif['berlaku_ms'] = int((masa_berlaku - sekarang).total_seconds() * 1000)
            aktif['lampu_berlaku_ms'] = max(0, int((akhir_sinyal - sekarang).total_seconds() * 1000))
        else:
            aktif = None
    except (ValueError, TypeError, OverflowError):
        aktif = None
    data.update(aktif=aktif, terakhir=terakhir)
    if dengan_yolo and aktif and terbaru.get('event') != 'turn_locked':
        data['yolo'] = permintaan_yolo(rows, aktif, sekarang)
    return data


def permintaan_yolo(rows, aktif, sekarang):
    """Pemicu giliran berikutnya yang belum memiliki hasil di InfluxDB."""
    if aktif['lamp_state'] not in ('green', 'yellow') or aktif['turn_id'] is None:
        return None

    target = {'A': 'B', 'B': 'C', 'C': 'A'}.get(aktif['phase'])
    if target is None:
        return None
    terkait = [
        row for row in rows
        if row.get('result') == 'yolo'
        and row.get('controller_id') == aktif['controller_id']
        and row.get('session_id') == aktif['session_id']
        and row.get('phase') == target
        and _angka(row.get('turn_id')) == aktif['turn_id'] + 1
    ]
    if any(row.get('message_type') in ('measurement', 'plan') for row in terkait):
        return None

    pemicu = next((row for row in terkait if row.get('message_type') == 'trigger'), None)
    if pemicu is None:
        return None

    sisa = _angka(pemicu.get('remaining_s'))
    if sisa is None or not 0 < sisa <= 10:
        return None
    try:
        waktu = datetime.fromisoformat(pemicu['_time'])
        # Giliran dikunci di akhir interval kuning prototipe tiga detik.
        berlaku_ms = int((waktu + timedelta(seconds=sisa + 3) - sekarang).total_seconds() * 1000)
        if waktu <= sekarang and berlaku_ms > 0:
            return {'phase': target, 'berlaku_ms': berlaku_ms}
    except (TypeError, ValueError, OverflowError, KeyError):
        pass
    return None


def detail_dari_influx(per_jenis, measurement_id, camera_id):
    """Bentuk detail mirip kontrak Node-RED dari baris InfluxDB."""
    m, p = per_jenis.get('measurement'), per_jenis.get('plan')
    valid = None if m is None else (m.get('valid') in ('1', '1.0', 'true'))
    status = ('measurement_not_recorded_yet' if m is None else
              'measurement_failed' if not valid else
              'zero_vehicle_valid' if _angka(m.get('vehicle_count'), int) == 0 else 'valid_with_vehicles')
    plan = None
    if p is not None and p.get('plan_id'):
        plan = {
            'plan_id': p.get('plan_id'),
            'planned_at': p.get('_time'),
            'category': p.get('category') or None,
            'green_proposed_s': _angka(p.get('green_proposed_s'), int),
            'green_s': _angka(p.get('green_s'), int),
            'parameter_version': None,
        }
    dasar = m or p or {}
    return {
        'measurement_id': measurement_id,
        'session_id': dasar.get('session_id'),
        'turn_id': _angka(dasar.get('turn_id'), int),
        'controller_id': dasar.get('controller_id'),
        'camera_id': camera_id,
        'frame_id': m['frame_id'] if valid and id_sah(m.get('frame_id')) else None,
        'phase': dasar.get('phase'),
        'measured_at': m.get('_time') if m else None,
        'measurement_valid': valid,
        'measurement_status': status,
        # InfluxDB tidak menyimpan alasan kegagalan; vehicle_count gagal tercatat 0, jadi dikosongkan.
        'failure_reason': 'tidak_tercatat_di_influxdb' if valid is False else None,
        'vehicle_count': _angka(m.get('vehicle_count'), int) if valid else None,
        'density_k': _angka(m.get('density_k')) if valid else None,
        'plan_available': plan is not None,
        'plan_status': 'plan_ready' if plan else 'plan_not_available',
        'plan': plan,
    }


class SumberData:
    def __init__(self, nodered, influx):
        self.nodered = nodered
        self.influx = influx

    def status_lampu(self, controller_id, *, dengan_yolo=False):
        return self.influx.status_lampu(controller_id, dengan_yolo=dengan_yolo)

    def indeks_terbaru(self):
        """(indeks, galat) — galat berupa teks bila InfluxDB tidak dapat dibaca."""
        try:
            return self.influx.measurement_terbaru(), None
        except SumberTidakTerjangkau as e:
            log.warning('Indeks InfluxDB gagal: %s', e)
            return {}, 'influxdb_tidak_terjangkau' if self.influx.dikonfigurasi else 'influxdb_belum_dikonfigurasi'

    def detail(self, measurement_id, camera_id=None):
        """(detail, sumber_detail). sumber_detail: nodered | influxdb_cadangan | tidak_ditemukan | tidak_terjangkau."""
        nodered_galat = False
        try:
            data = self.nodered.measurement_plan(measurement_id)
            if data is not None:
                data.pop('ok', None)
                return data, 'nodered'
        except SumberTidakTerjangkau as e:
            log.warning('Node-RED gagal untuk %s: %s', measurement_id, e)
            nodered_galat = True
        if camera_id and self.influx.dikonfigurasi:
            try:
                per_jenis = self.influx.ringkasan_measurement(measurement_id, camera_id)
            except SumberTidakTerjangkau as e:
                log.warning('Cadangan InfluxDB gagal untuk %s: %s', measurement_id, e)
                per_jenis = None
            if per_jenis:
                return detail_dari_influx(per_jenis, measurement_id, camera_id), 'influxdb_cadangan'
        return None, 'tidak_terjangkau' if nodered_galat else 'tidak_ditemukan'


class SumberReplayLokal:
    """Preview saja; hasil lama tidak dianggap pengukuran aktif."""
    def __init__(self, root, *, sekarang=None):
        self.data = {}
        self.galat = 'replay_menunggu_pengukuran'
        sekarang = sekarang or datetime.now(timezone.utc)
        try:
            path = Path(root) / "pengukuran-replay/terbaru.json"
            raw = json.loads(path.read_text(encoding="utf-8"))
            if raw.get("preview_only") is not True:
                return
            for cam, d in raw["kamera"].items():
                if cam not in ("cctv-A", "cctv-B", "cctv-C"):
                    continue
                if d.get("camera_id") != cam or d.get("preview_only") is not True or not id_sah(d.get("measurement_id")):
                    continue
                t = datetime.fromisoformat(d["measured_at"])
                umur = (sekarang - t).total_seconds()
                if 0 <= umur <= 20:
                    self.data[cam] = d
            if self.data:
                self.galat = None if len(self.data) == 3 else 'replay_pengukuran_tidak_lengkap'
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            self.data = {}
            return

    def status_lampu(self, controller_id, *, dengan_yolo=False):
        data = {'aktif': None, 'terakhir': {}}
        if dengan_yolo:
            data['yolo'] = None
        return data

    def indeks_terbaru(self):
        return {cam: {"measurement_id": d["measurement_id"], "waktu": d["measured_at"]}
                for cam, d in self.data.items()}, self.galat

    def detail(self, measurement_id, camera_id=None):
        for cam, d in self.data.items():
            if (camera_id is None or camera_id == cam) and d["measurement_id"] == measurement_id:
                return d.copy(), 'replay_lokal'
        return None, 'tidak_ditemukan'


def buat_sumber():
    from django.conf import settings
    if getattr(settings, "DASHBOARD_REPLAY_DATA", False):
        return SumberReplayLokal(settings.DASHBOARD_MEDIA_ROOT)
    cfg = settings.DASHBOARD
    timeout = float(cfg.get('batas_waktu_sumber_detik', 3))
    return SumberData(
        NodeRedKlien(settings.DASHBOARD_NODERED_URL, timeout),
        InfluxKlien(settings.DASHBOARD_INFLUXDB_URL, settings.DASHBOARD_INFLUXDB_TOKEN,
                    settings.DASHBOARD_INFLUXDB_ORG, settings.DASHBOARD_INFLUXDB_BUCKET,
                    cfg.get('rentang_data_influxdb', '-24h'), timeout),
    )
