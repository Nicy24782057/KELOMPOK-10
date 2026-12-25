"""Rekap tiga giliran yang dibuktikan oleh transisi ESP32 di InfluxDB."""
from collections import defaultdict

from .sumber import _angka, _waktu_point

FASE = ('A', 'B', 'C')
URUTAN = ('green_started', 'yellow_started', 'all_red_started')
WARNA = dict(zip(URUTAN, ('green', 'yellow', 'all_red')))


def rekap(rows, kamera):
    per_sesi = defaultdict(dict)
    pengukuran = defaultdict(dict)
    for row in sorted(rows, key=_waktu_point):
        sesi = (row.get('controller_id'), row.get('session_id'))
        turn = _angka(row.get('turn_id'), int)
        phase = row.get('phase')
        if not all(sesi) or turn is None or turn < 1 or phase not in FASE:
            continue
        mid = row.get('measurement_id')
        if (row.get('message_type') == 'measurement' and mid and kamera.get(phase) == row.get('camera_id')
                and row.get('valid') in ('1', '1.0', 'true')):
            pengukuran[sesi].setdefault((turn, phase), {})[mid] = row
        if row.get('message_type') != 'status':
            continue
        event = row.get('event')
        mono = _angka(row.get('esp_monotonic_ms'), int)
        waktu = _waktu_point(row)
        if event not in WARNA or row.get('lamp_state') != WARNA[event] or mono is None or mono < 0:
            continue
        if waktu.year < 2020:
            continue
        key = (turn, phase, event)
        detail = (mono, waktu, mid, row.get('mode'))
        if key not in per_sesi[sesi]:
            per_sesi[sesi][key] = detail
        elif per_sesi[sesi][key] != detail:
            per_sesi[sesi][key] = None

    for (controller, session), status in per_sesi.items():
        for turn, phase, event in status:
            if phase != 'A' or event != URUTAN[0]:
                continue
            events = [
                status.get((turn + i, p, e))
                for i, p in enumerate(FASE) for e in URUTAN
            ] + [status.get((turn + 3, 'A', URUTAN[0]))]
            if any(item is None for item in events):
                continue
            if any(a[0] >= b[0] or a[1] > b[1] for a, b in zip(events, events[1:])):
                continue

            phases = {}
            for i, p in enumerate(FASE):
                start, end, _ = events[i * 3:i * 3 + 3]
                mid = start[2]
                measurements = pengukuran[(controller, session)].get((turn + i, p), {})
                if mid:
                    row = measurements.get(mid, {})
                else:
                    candidates = [row for row in measurements.values() if _waktu_point(row) <= start[1]]
                    row = candidates[0] if len(candidates) == 1 else {}
                count = _angka(row.get('vehicle_count'), int)
                phases[p] = {
                    'status': 'selesai', 'turn_id': turn + i,
                    'vehicle_count': count if count is not None and count >= 0 else None,
                    'green_ms': end[0] - start[0], 'mode': start[3],
                }
            yield {
                'controller_id': controller, 'session_id': session, 'turn_id_awal': turn,
                'mulai': events[0][1], 'selesai': events[-1][1],
                'durasi_ms': events[-1][0] - events[0][0], 'fase': phases,
            }
