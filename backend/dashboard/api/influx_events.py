"""Baca hasil Flux dan susun field point berdasarkan waktu serta tag aslinya."""

import csv
import io

KUNCI_POINT = ('_time', '_measurement', 'controller_id', 'session_id', 'camera_id',
               'phase', 'message_type', 'status_event', 'result')


def urai_csv_flux(teks):
    """Baca CSV HTTP atau CSV beranotasi dari influx CLI, termasuk nilai default tabel."""
    hasil, header, default = [], None, []
    for baris in csv.reader(io.StringIO(teks.lstrip('\ufeff'))):
        if not baris or not any(baris):
            header, default = None, []
        elif baris[0] == '#default':
            default = baris
        elif baris[0].startswith('#'):
            continue
        elif '_time' in baris and 'result' in baris:
            header = baris
        elif header and len(baris) == len(header):
            record = dict(zip(header, baris))
            indeks_result = header.index('result')
            if not record['result'] and indeks_result < len(default):
                record['result'] = default[indeks_result]
            hasil.append(record)
    return hasil


def susun_peristiwa_influx(rows):
    """Kelompokkan field mentah dengan kunci point, tanpa pivot lintas waktu."""
    gabungan = {}
    for row in rows:
        field = row.get('_field')
        if not row.get('_time') or not field:
            continue
        kunci = tuple(row.get(key, '') for key in KUNCI_POINT)
        point = gabungan.setdefault(kunci, dict(zip(KUNCI_POINT, kunci)))
        nilai = row.get('_value', '')
        if field in point and point[field] != nilai:
            raise ValueError(f'Field {field} memiliki nilai bertentangan pada point {kunci}.')
        point[field] = nilai
    return list(gabungan.values())
