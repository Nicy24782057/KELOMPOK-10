"""Kontrak pesan MQTT schema 1.0 untuk jalur kendali backend.

Acuan: docs/operasional/konfigurasi-backend-dan-mqtt.md Bagian 2-5.
Modul ini tidak bergantung pada paho-mqtt agar dapat diuji tanpa broker.
"""
import json
import math
import re
from datetime import datetime, timezone

FASE = ('A', 'B', 'C')
KELAS = ('car', 'motorcycle', 'bus', 'truck')
SATUAN_K = 'kendaraan/km/lajur'
LAMPU = ('green', 'yellow', 'all_red', 'pre_green', 'config_fault')
FIELD_AMPLOP = ('schema_version', 'message_type', 'example_only', 'event_id', 'event_ts',
                'controller_id', 'session_id', 'turn_id', 'control_config_version')
FIELD_MEASUREMENT = ('measurement_id', 'camera_id', 'phase', 'valid', 'reason', 'vehicle_count',
                     'class_counts', 'density_k', 'density_unit', 'length_m', 'lanes', 'frame_id',
                     'frame_source_ts', 'frame_received_ts', 'frame_selected_ts', 'frame_age_basis',
                     'frame_age_ms', 'source_age_known', 'config_version', 'model_version',
                     'inference_version')


class PesanDitolak(ValueError):
    """Pesan tidak memenuhi kontrak. `alasan` memakai kode kontrak bila tersedia."""

    def __init__(self, alasan, detail=''):
        super().__init__(f'{alasan}: {detail}' if detail else alasan)
        self.alasan = alasan
        self.detail = detail


def waktu_iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def baca_waktu(nilai, nama='event_ts'):
    """RFC3339 dengan offset/Z, atau None. Waktu tanpa zona ditolak."""
    if nilai is None:
        return None
    if not isinstance(nilai, str):
        raise PesanDitolak('malformed_payload', nama)
    try:
        dt = datetime.fromisoformat(nilai)
    except ValueError:
        raise PesanDitolak('malformed_payload', nama) from None
    if dt.tzinfo is None:
        raise PesanDitolak('malformed_payload', f'{nama} tanpa zona waktu')
    return dt


def _tolak_konstanta(nama):
    raise ValueError(f'konstanta {nama} tidak diizinkan')


def _float_hingga(teks):
    nilai = float(teks)
    if not math.isfinite(nilai):
        raise ValueError('angka tidak berhingga')
    return nilai


def baca_json(payload):
    """Objek JSON UTF-8; NaN/Infinity (termasuk 1e999) ditolak sesuai kontrak."""
    try:
        teks = payload.decode('utf-8') if isinstance(payload, (bytes, bytearray)) else payload
        data = json.loads(teks, parse_constant=_tolak_konstanta, parse_float=_float_hingga)
    except (UnicodeDecodeError, ValueError):
        raise PesanDitolak('malformed_payload', 'JSON tidak dapat diparse') from None
    if not isinstance(data, dict):
        raise PesanDitolak('malformed_payload', 'payload bukan objek JSON')
    return data


def tulis_json(pesan):
    return json.dumps(pesan, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def bilangan_bulat(v, minimum=0):
    return type(v) is int and v >= minimum


def bilangan(v):
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)


def identitas(v):
    """Nama yang aman dipakai di topik: tidak kosong, tanpa slash/wildcard/spasi tepi."""
    return isinstance(v, str) and v != '' and v.strip() == v and not any(c in v for c in '/+#')


class PolaTopik:
    """Templat topik, mis. `traffic/{controller_id}/{message_type}` (kontrak Bagian 2).

    `{session_id}` boleh dipakai bila tim menyepakati topik per sesi; bila ada,
    nilainya wajib sama dengan payload.
    """

    _NAMA = {'controller_id', 'message_type', 'session_id'}

    def __init__(self, templat):
        nama = re.findall(r'\{(\w+)\}', templat)
        if {'controller_id', 'message_type'} - set(nama) or set(nama) - self._NAMA \
                or len(nama) != len(set(nama)) or any(c in templat for c in '+#'):
            raise ValueError(f'Templat topik tidak sah: {templat}')
        regex = ''
        for bagian in re.split(r'(\{\w+\})', templat):
            regex += f'(?P<{bagian[1:-1]}>[^/]+)' if bagian.startswith('{') else re.escape(bagian)
        self.templat = templat
        self._re = re.compile(f'^{regex}$')

    def bentuk(self, *, controller_id, message_type, session_id):
        return self.templat.format(controller_id=controller_id, message_type=message_type,
                                   session_id=session_id)

    def langganan(self, *, controller_id, message_type):
        return self.templat.format(controller_id=controller_id, message_type=message_type,
                                   session_id='+')

    def urai(self, topik):
        cocok = self._re.match(topik)
        return cocok.groupdict() if cocok else None


def validasi_amplop(data, topik, *, controller_id, control_config_version):
    for nama in FIELD_AMPLOP:
        if nama not in data:
            raise PesanDitolak('malformed_payload', f'{nama} tidak ada')
    versi = data['schema_version']
    if not isinstance(versi, str) or not re.fullmatch(r'\d+\.\d+', versi):
        raise PesanDitolak('malformed_payload', 'schema_version')
    if versi.split('.')[0] != '1':
        raise PesanDitolak('schema_unsupported', versi)
    if data['message_type'] != topik['message_type']:
        raise PesanDitolak('malformed_payload', 'message_type berbeda dari topik')
    if type(data['example_only']) is not bool:
        raise PesanDitolak('malformed_payload', 'example_only')
    if data['example_only']:
        raise PesanDitolak('example_payload')
    if not isinstance(data['event_id'], str) or not data['event_id'].strip():
        raise PesanDitolak('malformed_payload', 'event_id')
    baca_waktu(data['event_ts'])
    if not identitas(data['controller_id']):
        raise PesanDitolak('malformed_payload', 'controller_id')
    if data['controller_id'] != topik['controller_id'] or data['controller_id'] != controller_id:
        raise PesanDitolak('controller_mismatch', data['controller_id'])
    if not identitas(data['session_id']):
        raise PesanDitolak('malformed_payload', 'session_id')
    if 'session_id' in topik and topik['session_id'] != data['session_id']:
        raise PesanDitolak('session_mismatch', 'session_id topik berbeda dari payload')
    if not bilangan_bulat(data['turn_id'], 0):
        raise PesanDitolak('invalid_value', 'turn_id')
    if data['control_config_version'] != control_config_version:
        raise PesanDitolak('config_mismatch', str(data['control_config_version']))


def validasi_trigger(data, urutan_fase):
    sekarang, berikut = data.get('current_phase'), data.get('next_phase')
    if sekarang not in urutan_fase or berikut not in urutan_fase:
        raise PesanDitolak('invalid_value', 'current_phase/next_phase')
    penerus = urutan_fase[(urutan_fase.index(sekarang) + 1) % len(urutan_fase)]
    if berikut != penerus:
        raise PesanDitolak('phase_mismatch', f'{sekarang}->{berikut}')
    if not bilangan_bulat(data.get('current_turn_id'), 1):
        raise PesanDitolak('invalid_value', 'current_turn_id')
    if data['turn_id'] != data['current_turn_id'] + 1:
        raise PesanDitolak('turn_mismatch', 'turn_id harus current_turn_id + 1')
    if not bilangan(data.get('remaining_s')) or data['remaining_s'] < 0:
        raise PesanDitolak('invalid_value', 'remaining_s')
    if not bilangan_bulat(data.get('esp_monotonic_ms'), 0):
        raise PesanDitolak('invalid_value', 'esp_monotonic_ms')


def validasi_status(data):
    if data.get('phase') not in (*FASE, None):
        raise PesanDitolak('invalid_value', 'phase')
    if data.get('lamp_state') not in LAMPU:
        raise PesanDitolak('invalid_value', 'lamp_state')
    if not isinstance(data.get('event'), str) or not data['event']:
        raise PesanDitolak('invalid_value', 'event')


def validasi_ack(data):
    if type(data.get('accepted')) is not bool:
        raise PesanDitolak('invalid_value', 'accepted')
    if not isinstance(data.get('reason'), str) or not data['reason']:
        raise PesanDitolak('invalid_value', 'reason')
    plan_id = data.get('plan_id')
    if plan_id is not None and (not isinstance(plan_id, str) or not plan_id):
        raise PesanDitolak('invalid_value', 'plan_id')
