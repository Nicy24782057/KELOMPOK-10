"""Periksa ACL Mosquitto per peran (S05-W11-T04; kontrak MQTT §8).

Untuk setiap peran yang kredensialnya ada di .env, skrip menerbitkan pesan uji ke
topik yang diizinkan dan yang dilarang, lalu memeriksa dari akun pemantau apakah
pesan itu benar-benar sampai. Langganan yang dilarang diperiksa dari kode SUBACK.

Pesan uji berisi {"uji_acl": ...} sehingga ditolak sebagai malformed_payload oleh
backend, firmware, dan Node-RED; tidak ada keputusan kendali yang terpengaruh.

Pemakaian (dari root KELOMPOK-10, layanan Docker berjalan):
  .venv/Scripts/python infra/periksa-acl.py [--env-file .env] [--host localhost] [--port 8883]
"""
import argparse
import json
import ssl
import sys
import threading
import time
import uuid
from pathlib import Path

import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parent.parent
CID = 'esp32-01'
T = {j: f'traffic/{CID}/{j}' for j in ('trigger', 'measurement', 'plan', 'ack', 'status')}

# peran -> (variabel username, variabel password, topik boleh publish, topik boleh subscribe)
PERAN = {
    'esp32': ('ESP32_MQTT_USERNAME', 'ESP32_MQTT_PASSWORD',
              {'trigger', 'ack', 'status'}, {'plan'}),
    'backend': ('MQTT_USERNAME', 'MQTT_PASSWORD',
                {'measurement', 'plan'}, {'trigger', 'ack', 'status'}),
    'nodered': ('NODERED_MQTT_USERNAME', 'NODERED_MQTT_PASSWORD', set(), set(T)),
}


def baca_env(path):
    env = {}
    for baris in Path(path).read_text(encoding='utf-8-sig').splitlines():
        baris = baris.strip()
        if baris and not baris.startswith('#') and '=' in baris:
            k, v = baris.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def klien(nama, user, sandi, a):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f'acl-uji-{nama}-{uuid.uuid4().hex[:6]}',
                    clean_session=True, protocol=mqtt.MQTTv311)
    c.username_pw_set(user, sandi)
    c.tls_set(ca_certs=a.ca, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    siap = threading.Event()
    hasil = {}
    c.on_connect = lambda k, u, f, rc, p: (hasil.__setitem__('rc', rc), siap.set())
    c.connect(a.host, a.port, keepalive=30)
    c.loop_start()
    if not siap.wait(10) or hasil['rc'].is_failure:
        c.loop_stop()
        raise RuntimeError(f'{nama}: koneksi gagal ({hasil.get("rc")})')
    return c


def langganan(c, topik):
    """Kembalikan True bila broker mengizinkan langganan (SUBACK bukan 0x80)."""
    selesai, kode = threading.Event(), []
    c.on_subscribe = lambda k, u, mid, rcs, p: (kode.extend(rcs), selesai.set())
    c.subscribe(topik, qos=1)
    selesai.wait(5)
    return bool(kode) and not kode[0].is_failure


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--env-file', default=str(ROOT / '.env'))
    ap.add_argument('--host', default='localhost')
    ap.add_argument('--port', type=int, default=8883)
    ap.add_argument('--ca', default=str(ROOT / 'infra/mosquitto/certs/ca.crt'))
    a = ap.parse_args()
    env = baca_env(a.env_file)

    pu, pp = env.get('PEMANTAU_MQTT_USERNAME'), env.get('PEMANTAU_MQTT_PASSWORD')
    if not pu or not pp:
        sys.exit('Isi PEMANTAU_MQTT_USERNAME/PEMANTAU_MQTT_PASSWORD di .env (akun pemantau read-only).')

    diterima, kunci = [], threading.Lock()
    pemantau = klien('pemantau', pu, pp, a)
    def saat_pesan(_k, _u, m):
        with kunci:
            diterima.append((m.topic, m.payload.decode('utf-8', 'replace')))

    pemantau.on_message = saat_pesan
    if not langganan(pemantau, 'traffic/#'):
        sys.exit('Akun pemantau tidak boleh membaca traffic/#; periksa aclfile.')

    baris, gagal = [], 0

    def catat(peran, aksi, topik, harap, hasil):
        nonlocal gagal
        ok = harap == hasil
        gagal += not ok
        baris.append(f'{"LULUS" if ok else "GAGAL":5}  {peran:8} {aksi:9} {topik:32} '
                     f'harap={"izin" if harap else "tolak":5} hasil={"izin" if hasil else "tolak"}')

    # Pemantau juga diuji: boleh membaca semua, tidak boleh menerbitkan apa pun.
    semua = dict(PERAN, pemantau=('PEMANTAU_MQTT_USERNAME', 'PEMANTAU_MQTT_PASSWORD', set(), set(T)))
    for nama, (vu, vp, boleh_pub, boleh_sub) in semua.items():
        if not env.get(vu) or not env.get(vp):
            baris.append(f'LEWAT  {nama:8} kredensial {vu} tidak ada di .env')
            continue
        c = klien(nama, env[vu], env[vp], a)
        for jenis, topik in T.items():
            penanda = json.dumps({'uji_acl': f'{nama}-{jenis}-{uuid.uuid4().hex[:8]}'})
            c.publish(topik, penanda, qos=1).wait_for_publish(5)
            time.sleep(0.4)
            with kunci:
                sampai = any(p == penanda for _, p in diterima)
            catat(nama, 'publish', topik, jenis in boleh_pub, sampai)
        c.loop_stop()
        c.disconnect()

    # Izin baca: Mosquitto 2 tetap menjawab SUBACK sukses, lalu menyaring tiap pesan
    # berdasarkan izin baca. Jadi yang diuji adalah pesan benar-benar sampai atau tidak.
    penerbit = {'trigger': 'esp32', 'ack': 'esp32', 'status': 'esp32',
                'measurement': 'backend', 'plan': 'backend'}
    if all(env.get(semua[p][0]) for p in ('esp32', 'backend')):
        pub = {p: klien(f'pub-{p}', env[semua[p][0]], env[semua[p][1]], a) for p in ('esp32', 'backend')}
        for nama, (vu, vp, _bp, boleh_sub) in semua.items():
            if not env.get(vu) or not env.get(vp):
                continue
            masuk, kunci_c = [], threading.Lock()
            c = klien(f'sub-{nama}', env[vu], env[vp], a)

            def simpan(_k, _u, m, masuk=masuk, kunci_c=kunci_c):
                with kunci_c:
                    masuk.append(m.payload.decode('utf-8', 'replace'))

            c.on_message = simpan
            for topik in T.values():
                langganan(c, topik)
            for jenis, topik in T.items():
                penanda = json.dumps({'uji_acl': f'baca-{nama}-{jenis}-{uuid.uuid4().hex[:8]}'})
                pub[penerbit[jenis]].publish(topik, penanda, qos=1).wait_for_publish(5)
                time.sleep(0.4)
                with kunci_c:
                    sampai = penanda in masuk
                catat(nama, 'baca', topik, jenis in boleh_sub, sampai)
            c.loop_stop()
            c.disconnect()
        for p in pub.values():
            p.loop_stop()
            p.disconnect()
    else:
        baris.append('LEWAT  uji baca: perlu kredensial ESP32 dan backend sebagai penerbit')

    pemantau.loop_stop()
    pemantau.disconnect()
    print(f'Broker {a.host}:{a.port} (TLS) | {time.strftime("%Y-%m-%dT%H:%M:%S%z")}')
    print('\n'.join(baris))
    print(f'RINGKASAN: {sum(b.startswith("LULUS") for b in baris)} lulus, {gagal} gagal')
    return 1 if gagal else 0


if __name__ == '__main__':
    sys.exit(main())
