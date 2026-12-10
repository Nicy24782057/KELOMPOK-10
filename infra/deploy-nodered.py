"""Deploy flow pencatatan S05 ke Node-RED kontainer dengan kredensial dari .env.

Kredensial tidak disimpan di backend/node-red/flow.json. Skrip ini membaca:
  NODERED_MQTT_USERNAME, NODERED_MQTT_PASSWORD  -> node mqtt-broker
  INFLUXDB_ADMIN_TOKEN                          -> node influxdb (v2)
lalu mengirim flow ke Admin API Node-RED (POST /flows, deployment full).
Node-RED mengenkripsi kredensial itu dengan NODE_RED_CREDENTIAL_SECRET.

Deployment full MENGGANTI seluruh flow pada instance; flow sebelumnya
disimpan dulu ke folder temp sistem dan path-nya dicetak.

Pemakaian (dari root KELOMPOK-10):
  py infra/deploy-nodered.py [--env-file .env] [--url http://localhost:1880]
"""
import argparse
import json
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLOW = ROOT / 'backend' / 'node-red' / 'flow.json'


def baca_env(path):
    env = {}
    for baris in Path(path).read_text(encoding='utf-8-sig').splitlines():
        baris = baris.strip()
        if baris and not baris.startswith('#') and '=' in baris:
            k, v = baris.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def minta(url, data=None):
    req = urllib.request.Request(url, data=data, method='POST' if data else 'GET', headers={
        'Content-Type': 'application/json',
        'Node-RED-API-Version': 'v2',
        'Node-RED-Deployment-Type': 'full',
    })
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status, r.read().decode('utf-8')


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--env-file', default=str(ROOT / '.env'))
    ap.add_argument('--url', default='http://localhost:1880')
    a = ap.parse_args()

    env = baca_env(a.env_file)
    wajib = ['NODERED_MQTT_USERNAME', 'NODERED_MQTT_PASSWORD', 'INFLUXDB_ADMIN_TOKEN']
    kosong = [k for k in wajib if not env.get(k)]
    if kosong:
        sys.exit(f'Isi dulu di {a.env_file}: {", ".join(kosong)}')

    flow = json.loads(FLOW.read_text(encoding='utf-8-sig'))
    for n in flow:
        if n['type'] == 'mqtt-broker':
            n['credentials'] = {'user': env['NODERED_MQTT_USERNAME'],
                                'password': env['NODERED_MQTT_PASSWORD']}
        elif n['type'] == 'influxdb':
            n['credentials'] = {'token': env['INFLUXDB_ADMIN_TOKEN']}

    _, lama = minta(a.url + '/flows')
    cadangan = Path(tempfile.gettempdir()) / f'nodered-flows-{time.strftime("%Y%m%d-%H%M%S")}.json'
    cadangan.write_text(lama, encoding='utf-8')
    print(f'Flow sebelumnya disimpan: {cadangan}')

    status, isi = minta(a.url + '/flows', json.dumps({'flows': flow}).encode('utf-8'))
    print(f'Deploy {FLOW.relative_to(ROOT)} -> {a.url}: HTTP {status} {isi}')


if __name__ == '__main__':
    main()
