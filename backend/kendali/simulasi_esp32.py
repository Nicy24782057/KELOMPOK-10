"""Simulator sisi ESP32 untuk uji integrasi backend tanpa perangkat.

Menerbitkan status startup + green_started, lalu trigger giliran berikutnya,
menunggu plan, memeriksa identitasnya, dan membalas ACK. Opsi --duplikat
mengirim ulang trigger yang sama untuk memeriksa deduplikasi.

Bukan pengganti uji perangkat: response_ms di sini memakai jam PC, bukan
jam monotonic ESP32.

  py -m backend.kendali.simulasi_esp32 --env-file .env --sesi uji-001 --giliran 3 --fase C
"""
import argparse
import json
import os
import ssl
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from .__main__ import ROOT, muat_env
from .kontrak import PolaTopik, baca_json, tulis_json, waktu_iso


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--konfigurasi', type=Path, default=ROOT / 'configs/mqtt/backend.json')
    ap.add_argument('--env-file', type=Path)
    ap.add_argument('--sesi', required=True, help='session_id boot simulasi')
    ap.add_argument('--giliran', type=int, default=1, help='turn_id giliran aktif saat ini')
    ap.add_argument('--fase', choices='ABC', default='A', help='fase aktif saat ini')
    ap.add_argument('--jumlah', type=int, default=1, help='jumlah giliran berurutan yang dipicu')
    ap.add_argument('--duplikat', action='store_true', help='kirim ulang setiap trigger sekali')
    ap.add_argument('--tanpa-startup', action='store_true', help='lewati status startup')
    ap.add_argument('--tunggu-s', type=float, default=4.0, help='batas menunggu plan (sebelum lock)')
    ap.add_argument('--izinkan-tanpa-tls', action='store_true')
    args = ap.parse_args(argv)
    if args.env_file:
        muat_env(args.env_file)

    import paho.mqtt.client as mqtt

    cfg = json.loads(args.konfigurasi.read_text(encoding='utf-8'))
    kontrol = json.loads((ROOT / cfg['control_config_path']).read_text(encoding='utf-8'))
    m = kontrol['mqtt']
    pola = PolaTopik(cfg['topic_template'])
    cid, versi, urutan = kontrol['controller_id'], kontrol['control_config_version'], kontrol['phase_order']
    tls = m['tls_required'] and not args.izinkan_tanpa_tls
    host = os.environ.get(cfg['host_env']) or m['host']
    port = int(os.environ.get(cfg['port_env'] if tls else cfg['port_plain_env']) or (8883 if tls else 1883))

    diterima, ada_plan = [], threading.Condition()
    klien = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f'sim-{args.sesi}',
                        clean_session=True, protocol=mqtt.MQTTv311)
    klien.username_pw_set(os.environ.get(m['username_env']), os.environ.get(m['password_env']))
    if tls:
        klien.tls_set(ca_certs=os.environ.get(m['ca_file_env']), tls_version=ssl.PROTOCOL_TLS_CLIENT)

    def saat_pesan(_k, _u, pesan):
        with ada_plan:
            diterima.append((time.monotonic(), pesan.topic, baca_json(pesan.payload)))
            ada_plan.notify_all()

    terhubung = threading.Event()
    klien.on_message = saat_pesan
    klien.on_connect = lambda k, u, f, rc, p: (k.subscribe(
        [(pola.langganan(controller_id=cid, message_type=j), 1) for j in ('plan', 'measurement')]),
        terhubung.set()) if not rc.is_failure else print('koneksi ditolak:', rc, file=sys.stderr)
    klien.connect(host, port, keepalive=30)
    klien.loop_start()
    if not terhubung.wait(10):
        print('Gagal terhubung ke broker.', file=sys.stderr)
        return 2
    time.sleep(0.3)   # beri waktu SUBACK

    t0 = time.monotonic()
    def mono():
        return int((time.monotonic() - t0) * 1000)

    def terbit(jenis, **isi):
        pesan = {'schema_version': '1.0', 'message_type': jenis, 'example_only': False,
                 'event_ts': waktu_iso(datetime.now(timezone.utc)), 'controller_id': cid,
                 'session_id': args.sesi, 'control_config_version': versi, **isi}
        topik = pola.bentuk(controller_id=cid, message_type=jenis, session_id=args.sesi)
        klien.publish(topik, tulis_json(pesan), qos=1, retain=False).wait_for_publish(5)
        return pesan

    def status(event, giliran, fase, **isi):
<<<<<<< HEAD
        return terbit('status', event_id=f'evt-status-{args.sesi}-{giliran}-{event}', turn_id=giliran,
                      phase=fase, lamp_state='green' if fase else 'all_red', remaining_s=None,
                      mode='static' if fase else None, event=event, esp_monotonic_ms=mono(),
                      plan_id=None, measurement_id=None, **isi)
=======
        dasar = dict(event_id=f'evt-status-{args.sesi}-{giliran}-{event}', turn_id=giliran, phase=fase,
                     lamp_state='green' if fase else 'all_red', remaining_s=None,
                     mode='static' if fase else None, event=event, esp_monotonic_ms=mono(),
                     plan_id=None, measurement_id=None, vehicle_count=None, density_k=None,
                     density_unit='kendaraan/km/lajur', category=None, config_version=None,
                     parameter_version=None)
        return terbit('status', **{**dasar, **isi})

    def mulai_hijau(giliran, fase, plan):
        """green_started sesuai kandidat terkunci: adaptif memakai plan, statis memakai durasi lokal."""
        if plan:
            return status('green_started', giliran, fase, mode='adaptive', remaining_s=plan['green_s'],
                          **{k: plan[k] for k in ('plan_id', 'measurement_id', 'vehicle_count',
                                                   'density_k', 'category', 'config_version',
                                                   'parameter_version')})
        return status('green_started', giliran, fase, mode='static',
                      remaining_s=kontrol['phases'][fase]['green']['static_s'],
                      local_static_config_version=versi)
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb

    if not args.tanpa_startup:
        status('startup', 0, None)
    giliran, fase, laporan = args.giliran, args.fase, []
<<<<<<< HEAD
    status('green_started', giliran, fase)
=======
    mulai_hijau(giliran, fase, None)
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
    for _ in range(args.jumlah):
        berikut = urutan[(urutan.index(fase) + 1) % len(urutan)]
        kirim_ms = mono()
        trig = dict(event_id=f'evt-trigger-{args.sesi}-{giliran + 1}', turn_id=giliran + 1,
                    current_phase=fase, next_phase=berikut, current_turn_id=giliran,
                    remaining_s=1, esp_monotonic_ms=kirim_ms)
        terbit('trigger', **trig)
        if args.duplikat:
            terbit('trigger', **trig)
        batas = time.monotonic() + args.tunggu_s
        with ada_plan:
            while True:
                plans = [d for _, t, d in diterima if d['message_type'] == 'plan'
                         and d['turn_id'] == giliran + 1 and d['session_id'] == args.sesi]
                sisa = batas - time.monotonic()
                if plans or sisa <= 0:
                    break
                ada_plan.wait(sisa)
        hasil = {'turn_id': giliran + 1, 'fase': berikut, 'plan_diterima': bool(plans)}
<<<<<<< HEAD
=======
        kandidat = None
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        if plans:
            plan = plans[0]
            respons = mono() - kirim_ms
            cocok = (plan['phase'] == berikut and plan['controller_id'] == cid
                     and plan['control_config_version'] == versi)
            terbit('ack', event_id=f'evt-ack-{plan["plan_id"]}', turn_id=giliran + 1,
                   plan_id=plan['plan_id'], phase=berikut, accepted=cocok,
                   reason='accepted_candidate' if cocok else 'phase_mismatch', response_ms=respons,
                   response_target_met=respons <= kontrol['timing']['response_target_ms'] if cocok else None,
                   esp_received_monotonic_ms=mono())
            hasil.update(plan_id=plan['plan_id'], kategori=plan['category'], green_s=plan['green_s'],
                         vehicle_count=plan['vehicle_count'], density_k=plan['density_k'],
                         response_ms_pc=respons, identitas_cocok=cocok)
<<<<<<< HEAD
        else:
            hasil['mode'] = 'static (tidak ada kandidat sebelum batas)'
        laporan.append(hasil)
        giliran, fase = giliran + 1, berikut
        status('green_started', giliran, fase)
=======
            kandidat = plan if cocok else None
        # Kunci sebelum merah bersama: kandidat sah dipakai, selain itu statis lokal.
        status('turn_locked', giliran, fase, lamp_state='yellow', remaining_s=0,
               locked_next_turn_id=giliran + 1, locked_next_phase=berikut,
               locked_mode='adaptive' if kandidat else 'static',
               locked_plan_id=kandidat['plan_id'] if kandidat else None)
        hasil['mode'] = 'adaptive' if kandidat else 'static (tidak ada kandidat sah sebelum lock)'
        laporan.append(hasil)
        giliran, fase = giliran + 1, berikut
        mulai_hijau(giliran, fase, kandidat)
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
    time.sleep(1.0)   # tunggu salinan measurement dan plan duplikat
    with ada_plan:
        for h in laporan:
            h['jumlah_plan_diterima'] = sum(1 for _, _, d in diterima if d['message_type'] == 'plan'
                                            and d['turn_id'] == h['turn_id'])
            h['jumlah_measurement_diterima'] = sum(1 for _, _, d in diterima
                                                   if d['message_type'] == 'measurement'
                                                   and d['turn_id'] == h['turn_id'])
    klien.loop_stop()
    klien.disconnect()
    print(json.dumps(laporan, ensure_ascii=False, indent=2))
    return 0 if all(h['plan_diterima'] for h in laporan) else 1


if __name__ == '__main__':
    sys.exit(main())
