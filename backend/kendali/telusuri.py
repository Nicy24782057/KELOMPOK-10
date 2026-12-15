"""S05-W11-T02: penelusuran per giliran dari cache backend (data/outputs/backend/giliran.jsonl).

Menggabungkan trigger -> measurement -> plan -> ACK -> status ESP32 untuk setiap
(session_id, turn_id), lalu menyimpulkan apakah giliran dijalankan adaptif sesuai
plan atau memakai statis cadangan, beserta alasannya.

  py -m backend.kendali.telusuri
  py -m backend.kendali.telusuri --sesi boot-7f3a9c21 --format csv --output evidence/S05/penelusuran-giliran.csv
"""
import argparse
import csv
import io
import json
import sys
from pathlib import Path


KOLOM = ('session_id', 'turn_id', 'phase', 'camera_id', 'trigger_event_id', 'trigger_diterima_server_ts',
         'trigger_ditolak', 'measurement_id', 'measurement_valid', 'measurement_reason', 'vehicle_count',
         'density_k', 'length_m', 'lanes', 'config_version', 'model_version', 'plan_id', 'category',
         'green_proposed_s', 'green_s', 'parameter_version', 'ack_accepted', 'ack_reason', 'response_ms',
         'response_target_met', 'lock_mode', 'lock_plan_id', 'green_started_mode', 'green_started_plan_id',
         'green_started_remaining_s', 'green_started_esp_ms', 'kesimpulan', 'alasan',
         'controller_id', 'frame_id', 'waktu_penguncian_ms', 'yellow_started_esp_ms',
         'durasi_aktual_s', 'selisih_dari_rencana_ms')

# Kesimpulan pelaksanaan satu giliran.
ADAPTIF_SESUAI = 'adaptif_sesuai_plan'          # ID dan sisa awal cocok, durasi aktual dinilai terpisah
ADAPTIF_DURASI_BEDA = 'adaptif_durasi_berbeda'  # plan_id cocok tetapi remaining_s awal hijau berbeda
ADAPTIF_PLAN_ASING = 'adaptif_plan_tidak_dikenal'
STATIS = 'statis_cadangan'
BELUM = 'belum_terlaksana'                      # belum ada status green_started untuk giliran ini


def _indeks(catatan, controller_id=None, session_id=None):
    giliran, ack, status, kunci_lock, tolak = {}, {}, {}, {}, {}
    for c in catatan:
        if controller_id and c.get('controller_id') != controller_id:
            continue
        if session_id and c.get('session_id') != session_id:
            continue
        k = (c.get('session_id'), c.get('turn_id'))
        if c['jenis'] == 'giliran':
            giliran[k] = c                                  # catatan terakhir = status akhir
        elif c['jenis'] == 'ack':
            ack.setdefault(k, []).append(c['ack'])
        elif c['jenis'] == 'status':
            s = c['status']
            status.setdefault(k, []).append(s)
            if s.get('event') == 'turn_locked' and type(s.get('locked_next_turn_id')) is int:
                kunci_lock.setdefault((k[0], s['locked_next_turn_id']), s)
        elif c['jenis'] == 'penolakan' and c.get('message_type') == 'trigger':
            tolak.setdefault(k, []).append(c)
    return giliran, ack, status, kunci_lock, tolak


def _alasan_statis(turn_id, g, tolak, a):
    if tolak:
        return 'trigger_ditolak:' + tolak[0]['alasan']
    if g is None:
        return 'giliran_pertama_setelah_boot' if turn_id <= 1 else 'trigger_tidak_diterima_backend'
    if g['status'] != 'selesai':
        return 'tanpa_plan:' + (g.get('alasan') or g['status'])
    if a is None:
        return 'plan_tanpa_ack_sebelum_lock'
    if not a.get('accepted'):
        return 'kandidat_ditolak:' + str(a.get('reason'))
    return 'kandidat_diterima_tetapi_statis'


def akhir_hijau(awal, daftar):
    # Kedua batas berasal dari jam perangkat yang sama. Abaikan duplikat MQTT.
    if not awal or awal.get('lamp_state') != 'green':
        return None
    mulai = awal.get('esp_monotonic_ms')
    if type(mulai) is not int or mulai < 0:
        return None
    kunci = ('controller_id', 'session_id', 'turn_id', 'phase', 'mode', 'plan_id', 'measurement_id')
    akhir = {s['esp_monotonic_ms'] for s in daftar
             if s.get('event') == 'yellow_started' and s.get('lamp_state') == 'yellow'
             and all(s.get(k) == awal.get(k) for k in kunci)
             and type(s.get('esp_monotonic_ms')) is int and s['esp_monotonic_ms'] > mulai}
    return akhir.pop() if len(akhir) == 1 else None


def telusuri(catatan, *, controller_id=None, session_id=None):
    giliran, ack, status, kunci_lock, tolak = _indeks(catatan, controller_id, session_id)
    mulai = {}
    for k, daftar in status.items():
        for s in daftar:
            if s.get('event') == 'green_started':
                mulai.setdefault(k, s)
    semua = set(giliran) | set(mulai) | set(tolak)
    baris = []
    for k in sorted(semua, key=lambda x: (str(x[0]), x[1])):
        sesi, turn = k
        g = giliran.get(k)
        trig = g['trigger'] if g else None
        m = (g or {}).get('measurement') or {}
        p = (g or {}).get('plan')
        acks = ack.get(k, [])
        a = next((x for x in acks if p and x.get('plan_id') == p['plan_id']), acks[0] if acks else None)
        gs, lk, tl = mulai.get(k), kunci_lock.get(k), tolak.get(k, [])
        if gs is None:
            kesimpulan, alasan = BELUM, None
        elif gs.get('mode') == 'adaptive':
            if p is None or gs.get('plan_id') != p['plan_id']:
                kesimpulan, alasan = ADAPTIF_PLAN_ASING, f"plan_id status {gs.get('plan_id')}"
            elif gs.get('remaining_s') != p['green_s']:
                kesimpulan = ADAPTIF_DURASI_BEDA
                alasan = f"plan {p['green_s']} s, awal hijau {gs.get('remaining_s')} s"
            else:
                kesimpulan, alasan = ADAPTIF_SESUAI, None
        elif gs.get('mode') == 'static':
            kesimpulan, alasan = STATIS, _alasan_statis(turn, g, tl, a)
        else:
            kesimpulan, alasan = 'mode_tidak_dikenal', str(gs.get('mode'))
        akhir = akhir_hijau(gs, status.get(k, []))
        durasi_ms = akhir - gs['esp_monotonic_ms'] if akhir is not None else None
        cocok = (gs and p and gs.get('mode') == 'adaptive' and gs.get('plan_id') == p['plan_id']
                 and gs.get('measurement_id') == p.get('measurement_id') and gs.get('phase') == p.get('phase'))
        baris.append({
            'controller_id': (gs or trig or {}).get('controller_id'),
            'frame_id': m.get('frame_id'),
            'waktu_penguncian_ms': (lk or {}).get('esp_monotonic_ms'),
            'yellow_started_esp_ms': akhir,
            'durasi_aktual_s': durasi_ms / 1000 if durasi_ms is not None else None,
            'selisih_dari_rencana_ms': durasi_ms - 1000 * p['green_s'] if cocok and durasi_ms is not None else None,
            'session_id': sesi, 'turn_id': turn,
            'phase': (trig or {}).get('next_phase') or (gs or {}).get('phase'),
            'camera_id': m.get('camera_id'),
            'trigger_event_id': (trig or {}).get('event_id') or (tl[0]['event_id'] if tl else None),
            'trigger_diterima_server_ts': (g or {}).get('trigger_diterima_ts'),
            'trigger_ditolak': ';'.join(t['alasan'] for t in tl) or None,
            'measurement_id': m.get('measurement_id'), 'measurement_valid': m.get('valid'),
            'measurement_reason': m.get('reason'), 'vehicle_count': m.get('vehicle_count'),
            'density_k': m.get('density_k'), 'length_m': m.get('length_m'), 'lanes': m.get('lanes'),
            'config_version': m.get('config_version'), 'model_version': m.get('model_version'),
            'plan_id': (p or {}).get('plan_id'), 'category': (p or {}).get('category'),
            'green_proposed_s': (p or {}).get('green_proposed_s'), 'green_s': (p or {}).get('green_s'),
            'parameter_version': (p or {}).get('parameter_version'),
            'ack_accepted': (a or {}).get('accepted'), 'ack_reason': (a or {}).get('reason'),
            'response_ms': (a or {}).get('response_ms'),
            'response_target_met': (a or {}).get('response_target_met'),
            'lock_mode': (lk or {}).get('locked_mode'), 'lock_plan_id': (lk or {}).get('locked_plan_id'),
            'green_started_mode': (gs or {}).get('mode'), 'green_started_plan_id': (gs or {}).get('plan_id'),
            'green_started_remaining_s': (gs or {}).get('remaining_s'),
            'green_started_esp_ms': (gs or {}).get('esp_monotonic_ms'),
            'kesimpulan': kesimpulan, 'alasan': alasan,
        })
    return baris


def ke_csv(baris):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=KOLOM, lineterminator='\n')
    w.writeheader()
    w.writerows(baris)
    return buf.getvalue()


def ke_tabel(baris):
    if not baris:
        return 'Tidak ada giliran tercatat.'
    kol = ('turn_id', 'phase', 'vehicle_count', 'category', 'green_s', 'ack_accepted', 'response_ms',
           'green_started_mode', 'green_started_remaining_s', 'durasi_aktual_s',
           'selisih_dari_rencana_ms', 'kesimpulan', 'alasan')
    isi = [[('' if r[c] is None else str(r[c])) for c in kol] for r in baris]
    lebar = [max(len(c), *(len(x[i]) for x in isi)) for i, c in enumerate(kol)]
    garis = lambda xs: '  '.join(x.ljust(lebar[i]) for i, x in enumerate(xs))
    keluar = [f"Sesi {baris[0]['session_id']}" if len({r['session_id'] for r in baris}) == 1 else 'Beberapa sesi',
              garis(kol), garis(['-' * n for n in lebar])]
    keluar += [garis(x) for x in isi]
    hitung = {}
    for r in baris:
        hitung[r['kesimpulan']] = hitung.get(r['kesimpulan'], 0) + 1
    keluar.append('Ringkasan: ' + ', '.join(f'{k}={v}' for k, v in sorted(hitung.items())))
    return '\n'.join(keluar)


def main(argv=None):
    from .__main__ import ROOT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', type=Path, help='berkas cache; bawaan dari configs/mqtt/backend.json')
    ap.add_argument('--konfigurasi', type=Path, default=ROOT / 'configs/mqtt/backend.json')
    ap.add_argument('--sesi', help='hanya session_id ini')
    ap.add_argument('--format', choices=('tabel', 'csv', 'json'), default='tabel')
    ap.add_argument('--output', type=Path)
    args = ap.parse_args(argv)
    state = args.state
    if state is None:
        cfg = json.loads(args.konfigurasi.read_text(encoding='utf-8'))
        state = ROOT / cfg['state_path']
    if not state.exists():
        print(f'Cache belum ada: {state}', file=sys.stderr)
        return 2
    # Baca tanpa memperbaiki berkas: alat ini boleh dijalankan saat backend masih berjalan.
    catatan = []
    for baris in state.read_text(encoding='utf-8').splitlines():
        try:
            catatan.append(json.loads(baris))
        except json.JSONDecodeError:
            continue
    hasil = telusuri(catatan, session_id=args.sesi)
    teks = (ke_csv(hasil) if args.format == 'csv' else
            json.dumps(hasil, ensure_ascii=False, indent=2) + '\n' if args.format == 'json' else
            ke_tabel(hasil) + '\n')
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(teks, encoding='utf-8', newline='\n')
        print(f'{len(hasil)} giliran ditulis ke {args.output}')
    else:
        sys.stdout.write(teks)
    return 0


if __name__ == '__main__':
    sys.exit(main())
