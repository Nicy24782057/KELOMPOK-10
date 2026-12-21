"""Uji offline S05-W10-T02 tanpa broker, CCTV, maupun YOLO.

Dari root repositori:
  py -m unittest backend.kendali.tests.test_koordinator -v
"""
import copy
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import tempfile

from backend.kendali.koordinator import (CacheRusak, KoordinatorGiliran, PenyimpananJSONL,
                                         PenyimpananMemori, muat_konfigurasi_kendali)
from backend.kendali.kontrak import PolaTopik, baca_json, tulis_json
from backend.kendali.penyedia import PenyediaReplay

ROOT = Path(__file__).resolve().parents[3]
KONTROL = ROOT / 'configs/control.json'
REPLAY = ROOT / 'configs/mqtt/pengukuran-replay.example.json'
TEMPLAT = 'traffic/{controller_id}/{message_type}'
T0 = datetime(2026, 12, 10, 8, 0, 0, tzinfo=timezone.utc)


class PenyediaUji:
    """Replay yang menghitung panggilan dan dapat diganti hasilnya."""

    def __init__(self):
        self.replay = PenyediaReplay(REPLAY)
        self.panggilan = []
        self.ganti = {}

    def ukur(self, *, phase):
        self.panggilan.append(phase)
        if phase in self.ganti:
            g = self.ganti[phase]
            if isinstance(g, Exception):
                raise g
            return copy.deepcopy(g)
        return self.replay.ukur(phase=phase)


def iso(dt):
    return dt.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


class DasarUji(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kendali = muat_konfigurasi_kendali(KONTROL, izinkan_draft=True)
        cls.versi = cls.kendali.control_config_version

    def setUp(self):
        self.jam = T0
        self.penyedia = PenyediaUji()
        self.simpan = PenyimpananMemori()
        self.ko = self.buat()

    def buat(self, simpan=None):
        return KoordinatorGiliran(self.kendali, self.penyedia, simpan or self.simpan, TEMPLAT,
                                  jam=lambda: self.jam)

    def amplop(self, jenis, **isi):
        pesan = {'schema_version': '1.0', 'message_type': jenis, 'example_only': False,
                 'event_id': f'evt-{jenis}-{isi.get("turn_id", 0)}', 'event_ts': iso(self.jam),
                 'controller_id': 'esp32-01', 'session_id': 'boot-001', 'turn_id': 0,
                 'control_config_version': self.versi}
        pesan.update(isi)
        return pesan

    def status(self, turn_id=0, phase=None, event='startup', **isi):
        return self.amplop('status', turn_id=turn_id, phase=phase, lamp_state='green' if phase else 'all_red',
                           remaining_s=None, mode=None, event=event, esp_monotonic_ms=1000, **isi)

    def trigger(self, turn_id=4, current='C', nxt='A', **isi):
        isi = {'turn_id': turn_id, 'current_phase': current, 'next_phase': nxt,
               'current_turn_id': turn_id - 1, 'remaining_s': 1,
               'esp_monotonic_ms': 100000 + turn_id, **isi}
        return self.amplop('trigger', **isi)

    def kirim(self, pesan, ko=None, jenis=None, topik=None):
        ko = ko or self.ko
        jenis = jenis or pesan['message_type']
        topik = topik or f'traffic/esp32-01/{jenis}'
        payload = pesan if isinstance(pesan, (bytes, str)) else tulis_json(pesan).encode()
        return ko.terima(topik, payload)

    def siapkan_sesi(self, ko=None, sesi='boot-001', giliran_aktif=3, fase='C'):
        self.assertEqual(self.kirim(self.status(session_id=sesi), ko).alasan, 'status_dicatat')
        self.kirim(self.status(giliran_aktif, fase, 'green_started', session_id=sesi), ko)

    def proses(self, hasil):
        self.assertEqual(hasil.alasan, 'diproses')
        return hasil.tugas()


class UjiAlurNormal(DasarUji):
    def test_trigger_menghasilkan_plan_lalu_measurement(self):
        self.siapkan_sesi()
        pubs = self.proses(self.kirim(self.trigger()))
        self.assertEqual([p.topik for p in pubs],
                         ['traffic/esp32-01/plan', 'traffic/esp32-01/measurement'])
        plan, meas = pubs[0].pesan, pubs[1].pesan
        p = self.kendali.parameter['A']
        harapan = p.hitung(1000 * 25 / 18)
        self.assertEqual((plan['category'], plan['green_s'], plan['green_proposed_s']),
                         (harapan['kategori'], harapan['durasi_hijau_detik'], harapan['durasi_usulan_detik']))
        self.assertEqual(plan['category'], 'tinggi')
        self.assertEqual(plan['green_s'], 27)
        for pesan in (plan, meas):
            self.assertEqual((pesan['session_id'], pesan['turn_id'], pesan['controller_id']),
                             ('boot-001', 4, 'esp32-01'))
            self.assertIs(pesan['example_only'], False)
            self.assertEqual(pesan['control_config_version'], self.versi)
        self.assertEqual(plan['measurement_id'], meas['measurement_id'])
        self.assertEqual(plan['plan_id'], 'plan-boot-001-4')
        self.assertEqual((plan['phase'], plan['camera_id']), ('A', 'cctv-A'))
        self.assertEqual(plan['parameter_version'], p.versi)
        self.assertEqual(plan['config_version'], self.kendali.fase['A']['config_version'])
        self.assertIs(meas['valid'], True)
        self.assertTrue(all(pub.qos == 1 and pub.retain is False for pub in pubs))
        self.assertEqual(self.penyedia.panggilan, ['A'])
        baca_json(tulis_json(plan).encode())   # dapat diparse ulang, tanpa NaN

    def test_setiap_fase_memakai_parameter_kameranya(self):
        self.siapkan_sesi(giliran_aktif=1, fase='A')
        hasil = {}
        for giliran, (cur, nxt) in enumerate([('A', 'B'), ('B', 'C'), ('C', 'A')], start=2):
            self.kirim(self.status(giliran - 1, cur, 'green_started'))
            plan = self.proses(self.kirim(self.trigger(giliran, cur, nxt)))[0].pesan
            hasil[nxt] = (plan['category'], plan['green_s'], plan['camera_id'])
        self.assertEqual(hasil, {'B': ('rendah', 17, 'cctv-B'), 'C': ('tinggi', 16, 'cctv-C'),
                                 'A': ('tinggi', 27, 'cctv-A')})


class UjiDuplikasi(DasarUji):
    def test_duplikat_saat_processing_tidak_memicu_ai_kedua(self):
        self.siapkan_sesi()
        pertama = self.kirim(self.trigger())
        kedua = self.kirim(self.trigger())
        self.assertEqual(kedua.alasan, 'duplikat_processing')
        self.assertEqual(kedua.publikasi, [])
        self.assertIsNone(kedua.tugas)
        pertama.tugas()
        self.assertEqual(self.penyedia.panggilan, ['A'])

    def test_duplikat_setelah_selesai_mengirim_ulang_plan_identik(self):
        self.siapkan_sesi()
        plan = self.proses(self.kirim(self.trigger()))[0]
        self.jam += timedelta(milliseconds=500)
        ulang = self.kirim(self.trigger())
        self.assertEqual(ulang.alasan, 'duplikat_kirim_ulang_plan')
        self.assertEqual(ulang.publikasi, [plan])          # event_ts sama, isi sama
        self.assertEqual(self.penyedia.panggilan, ['A'])

    def test_giliran_sama_isi_berbeda_ditolak_konflik(self):
        self.siapkan_sesi()
        self.proses(self.kirim(self.trigger()))
        konflik = self.kirim(self.trigger(event_id='evt-lain'))
        self.assertEqual(konflik.alasan, 'trigger_conflict')
        self.assertEqual(konflik.publikasi, [])

    def test_hasil_gagal_tidak_diinferensi_ulang(self):
        self.siapkan_sesi()
        self.penyedia.ganti['A'] = RuntimeError('kamera mati')
        pubs = self.proses(self.kirim(self.trigger()))
        self.assertEqual([p.topik for p in pubs], ['traffic/esp32-01/measurement'])
        self.assertEqual(pubs[0].pesan['reason'], 'inference_failed')
        self.assertEqual(self.kirim(self.trigger()).alasan, 'duplikat_gagal')
        self.assertEqual(self.penyedia.panggilan, ['A'])

    def test_giliran_lampau_ditolak(self):
        self.siapkan_sesi()
        self.proses(self.kirim(self.trigger(4, 'C', 'A')))
        self.kirim(self.status(4, 'A', 'green_started'))
        self.proses(self.kirim(self.trigger(5, 'A', 'B')))
        self.assertEqual(self.kirim(self.trigger(3, 'B', 'C')).alasan, 'turn_outdated')


class UjiSesi(DasarUji):
    def test_trigger_sebelum_status_ditolak(self):
        self.assertEqual(self.kirim(self.trigger()).alasan, 'session_unknown')
        self.assertEqual(self.penyedia.panggilan, [])

    def test_status_kuning_awal_tidak_memajukan_giliran_aktif(self):
        self.siapkan_sesi()
        status = self.status(4, 'A', 'pre_green_started')
        status.update(lamp_state='pre_green', mode='transition', remaining_s=3)
        self.assertEqual(self.kirim(status).alasan, 'status_dicatat')
        self.assertEqual(self.ko.ringkasan()['giliran_aktif'], 3)
        self.assertEqual(self.kirim(status).alasan, 'status_duplikat')
        selesai = self.status(4, 'A', 'green_started')
        selesai['event_id'] += '-green'
        self.assertEqual(self.kirim(selesai).alasan, 'status_dicatat')
        self.assertEqual(self.ko.ringkasan()['giliran_aktif'], 4)

    def test_boot_baru_menutup_sesi_lama(self):
        self.siapkan_sesi()
        self.siapkan_sesi(sesi='boot-002')
        lama = self.kirim(self.trigger(session_id='boot-001'))
        self.assertEqual(lama.alasan, 'session_mismatch')
        self.assertEqual(self.kirim(self.status(5, 'A', 'green_started')).alasan, 'session_closed')
        self.assertEqual(self.proses(self.kirim(self.trigger(session_id='boot-002')))[0].pesan['session_id'],
                         'boot-002')


class UjiRestart(DasarUji):
    def test_restart_mengirim_ulang_plan_yang_sama_tanpa_inferensi(self):
        self.siapkan_sesi()
        plan = self.proses(self.kirim(self.trigger()))[0]
        ko2 = self.buat(PenyimpananMemori(self.simpan.catatan))
        self.assertEqual(self.kirim(self.trigger(), ko2).alasan, 'session_unknown')
        self.kirim(self.status(3, 'C', 'reconnected'), ko2)
        ulang = self.kirim(self.trigger(), ko2)
        self.assertEqual(ulang.publikasi, [plan])
        self.assertEqual(self.penyedia.panggilan, ['A'])

    def test_restart_saat_processing_menghentikan_penerbitan(self):
        self.siapkan_sesi()
        self.kirim(self.trigger())                 # tugas tidak pernah selesai (proses mati)
        ko2 = self.buat(PenyimpananMemori(self.simpan.catatan))
        self.kirim(self.status(3, 'C', 'reconnected'), ko2)
        hasil = self.kirim(self.trigger(), ko2)
        self.assertEqual(hasil.alasan, 'duplikat_tidak_pasti')
        self.assertEqual(hasil.publikasi, [])
        self.assertEqual(self.penyedia.panggilan, [])

    def test_restart_lalu_boot_baru_menutup_sesi_sebelum_restart(self):
        self.siapkan_sesi()
        ko2 = self.buat(PenyimpananMemori(self.simpan.catatan))
        self.siapkan_sesi(ko2, sesi='boot-002')
        self.assertEqual(self.kirim(self.status(3, 'C', 'reconnected'), ko2).alasan, 'session_closed')


class UjiMeasurementTidakSah(DasarUji):
    def ukur_dengan(self, **ubah):
        m = self.penyedia.replay.ukur(phase='A')
        m.update(ubah)
        self.penyedia.ganti['A'] = m
        self.siapkan_sesi()
        return self.proses(self.kirim(self.trigger()))

    def test_frame_gagal_tidak_diberi_nol_dan_tanpa_plan(self):
        pubs = self.ukur_dengan(valid=False, reason='frame_stale', vehicle_count=None,
                                class_counts=None, density_k=None)
        self.assertEqual(len(pubs), 1)
        m = pubs[0].pesan
        self.assertEqual((m['valid'], m['reason'], m['vehicle_count'], m['density_k']),
                         (False, 'frame_stale', None, None))

    def test_versi_konfigurasi_kamera_berbeda(self):
        m = self.ukur_dengan(config_version='versi-lain')[0].pesan
        self.assertEqual((m['valid'], m['reason']), (False, 'invalid_camera_config'))

    def test_k_tidak_konsisten_dengan_hitungan(self):
        m = self.ukur_dengan(density_k=1.0)[0].pesan
        self.assertEqual(m['reason'], 'inference_failed')

    def test_jumlah_kelas_tidak_sama_dengan_total(self):
        m = self.ukur_dengan(vehicle_count=24, density_k=24000 / 18)[0].pesan
        self.assertEqual(m['reason'], 'inference_failed')

    def test_nol_kendaraan_valid_tetap_membentuk_plan(self):
        pubs = self.ukur_dengan(vehicle_count=0, density_k=0.0,
                                class_counts={'car': 0, 'motorcycle': 0, 'bus': 0, 'truck': 0})
        self.assertEqual((pubs[0].pesan['category'], pubs[0].pesan['green_s']), ('singkat', 8))

    def test_lima_kendaraan_menghasilkan_plan_singkat(self):
        pubs = self.ukur_dengan(vehicle_count=5, density_k=5000/18,
            class_counts={'car': 5, 'motorcycle': 0, 'bus': 0, 'truck': 0})
        self.assertEqual((pubs[0].pesan['category'], pubs[0].pesan['green_s']), ('singkat', 8))

    def test_enam_kendaraan_kembali_ke_klaster(self):
        pubs = self.ukur_dengan(vehicle_count=6, density_k=6000/18,
            class_counts={'car': 6, 'motorcycle': 0, 'bus': 0, 'truck': 0})
        self.assertEqual((pubs[0].pesan['category'], pubs[0].pesan['green_s']), ('rendah', 14))


class UjiPesanTidakSah(DasarUji):
    def setUp(self):
        super().setUp()
        self.siapkan_sesi()

    def cek(self, alasan, pesan=None, **kirim):
        hasil = self.kirim(pesan if pesan is not None else self.trigger(), **kirim)
        self.assertEqual(hasil.alasan, alasan)
        self.assertIsNone(hasil.tugas)

    def test_kasus_penolakan(self):
        t = self.trigger
        kasus = [
            ('malformed_payload', b'{bukan json'),
            ('malformed_payload', b'[1, 2]'),
            ('malformed_payload', b'{"remaining_s": NaN}'),
            ('malformed_payload', tulis_json(t()).replace('"remaining_s":1', '"remaining_s":1e999').encode()),
            ('malformed_payload', {k: v for k, v in t().items() if k != 'event_ts'}),
            ('malformed_payload', t(event_ts='2026-12-10T08:00:00')),
            ('schema_unsupported', t(schema_version='2.0')),
            ('example_payload', t(example_only=True)),
            ('controller_mismatch', t(controller_id='esp32-99')),
            ('config_mismatch', t(control_config_version='versi-lama')),
            ('phase_mismatch', t(4, 'C', 'B')),
            ('turn_mismatch', t(current_turn_id=2)),
            ('invalid_value', t(turn_id=True)),
            ('invalid_value', t(esp_monotonic_ms=-1)),
            ('invalid_value', t(next_phase='D')),
        ]
        for alasan, pesan in kasus:
            with self.subTest(alasan=alasan, pesan=str(pesan)[:60]):
                self.cek(alasan, pesan, jenis='trigger')
        self.assertEqual(self.penyedia.panggilan, [])

    def test_topik_dan_payload_tidak_cocok(self):
        self.cek('controller_mismatch', topik='traffic/esp32-02/trigger')
        self.cek('malformed_payload', topik='traffic/esp32-01/status')
        self.assertEqual(self.kirim(self.trigger(), topik='lain/esp32-01/trigger').alasan,
                         'topik_tidak_dikenal')

    def test_trigger_kedaluwarsa_ditolak(self):
        batas = self.kendali.batas_umur_trigger_ms
        lama = self.trigger(event_ts=iso(self.jam - timedelta(milliseconds=batas + 1)))
        self.cek('trigger_stale', lama)
        tepat = self.trigger(event_ts=iso(self.jam - timedelta(milliseconds=batas)))
        self.assertEqual(self.kirim(tepat).alasan, 'diproses')

    def test_event_ts_null_diterima(self):
        self.assertEqual(self.kirim(self.trigger(event_ts=None)).alasan, 'diproses')


class UjiAck(DasarUji):
    def test_ack_pertama_dipertahankan(self):
        self.siapkan_sesi()
        ack = self.amplop('ack', turn_id=4, plan_id='plan-boot-001-4', phase='A', accepted=True,
                          reason='accepted_candidate', response_ms=900, response_target_met=True,
                          esp_received_monotonic_ms=100900)
        self.assertEqual(self.kirim(ack).alasan, 'ack_dicatat')
        self.assertEqual(self.kirim(dict(ack, response_ms=1500)).alasan, 'ack_duplikat')
        tersimpan = [c for c in self.simpan.catatan if c['jenis'] == 'ack']
        self.assertEqual(len(tersimpan), 1)
        self.assertEqual(tersimpan[0]['ack']['response_ms'], 900)


class UjiKonfigurasi(unittest.TestCase):
    def test_parameter_draft_ditolak_tanpa_izin(self):
        with self.assertRaisesRegex(ValueError, 'izinkan-parameter-draft'):
            muat_konfigurasi_kendali(KONTROL)

    def test_konfigurasi_contoh_ditolak(self):
        with self.assertRaisesRegex(ValueError, 'example_only'):
            muat_konfigurasi_kendali(ROOT / 'configs/control.example.json', izinkan_draft=True)

    def test_pola_topik(self):
        pola = PolaTopik('traffic/{controller_id}/{session_id}/{message_type}')
        self.assertEqual(pola.urai('traffic/esp32-01/boot-1/plan'),
                         {'controller_id': 'esp32-01', 'session_id': 'boot-1', 'message_type': 'plan'})
        self.assertEqual(pola.langganan(controller_id='esp32-01', message_type='trigger'),
                         'traffic/esp32-01/+/trigger')
        for salah in ('traffic/{message_type}', 'traffic/+/{controller_id}/{message_type}',
                      'traffic/{controller_id}/{x}/{message_type}'):
            with self.assertRaises(ValueError):
                PolaTopik(salah)

    def test_contoh_mqtt_lolos_validasi_amplop_kecuali_example_only(self):
        from backend.kendali.kontrak import PesanDitolak, validasi_amplop
        for jenis in ('trigger', 'measurement', 'plan', 'ack', 'status'):
            pesan = json.loads((ROOT / f'configs/mqtt/{jenis}.example.json').read_text(encoding='utf-8'))
            with self.assertRaises(PesanDitolak) as ctx:
                validasi_amplop(pesan, {'controller_id': 'esp32-01', 'message_type': jenis},
                                controller_id='esp32-01',
                                control_config_version=pesan['control_config_version'])
            self.assertEqual(ctx.exception.alasan, 'example_payload')


class UjiCacheJSONL(DasarUji):
    """Proses mati saat menulis baris terakhir giliran.jsonl, lalu backend dijalankan ulang dua kali."""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name) / 'giliran.jsonl'

    def tearDown(self):
        self._tmp.cleanup()

    def baru(self):
        return self.buat(PenyimpananJSONL(self.path))

    def sama_persis(self, hasil, pub):
        """Pengiriman ulang harus identik per byte, bukan hanya setara sebagai dict."""
        self.assertEqual([(p.topik, tulis_json(p.pesan)) for p in hasil.publikasi],
                         [(pub.topik, tulis_json(pub.pesan))])

    def baris_sah(self):
        data = self.path.read_bytes()
        self.assertTrue(data.endswith(b'\n'))
        return [json.loads(b) for b in data.decode('utf-8').splitlines()]

    def test_restart_kedua_setelah_ekor_terpotong(self):
        # Sesi awal: giliran 4 selesai, giliran 5 mati saat menulis catatan hasil.
        ko1 = self.baru()
        self.siapkan_sesi(ko1)
        plan4 = self.proses(self.kirim(self.trigger(4, 'C', 'A'), ko1))[0]
        self.kirim(self.status(4, 'A', 'green_started'), ko1)
        self.proses(self.kirim(self.trigger(5, 'A', 'B'), ko1))
        utuh = self.path.read_bytes()
        self.path.write_bytes(utuh[:-40])          # catatan 'selesai' giliran 5 terpotong
        lama = [json.loads(b) for b in utuh.splitlines()[:-1]]

        # Restart 1: catatan lama terbaca, ekor dibuang, giliran 5 ditandai tidak pasti.
        ko2 = self.baru()
        catatan = self.baris_sah()
        self.assertEqual(catatan[:len(lama)], lama)
        self.assertEqual([(c['turn_id'], c['status']) for c in catatan[len(lama):]],
                         [(5, 'tidak_pasti')])
        self.assertEqual(len(list(self.path.parent.glob('giliran.jsonl.terpotong-*'))), 1)
        self.kirim(self.status(5, 'B', 'reconnected'), ko2)
        self.sama_persis(self.kirim(self.trigger(4, 'C', 'A'), ko2), plan4)
        hasil5 = self.kirim(self.trigger(5, 'A', 'B'), ko2)
        self.assertEqual((hasil5.alasan, hasil5.publikasi), ('duplikat_tidak_pasti', []))
        plan6 = self.proses(self.kirim(self.trigger(6, 'B', 'C'), ko2))[0]

        # Restart 2: seluruh berkas valid, tidak ada catatan hilang, rencana tetap identik.
        ko3 = self.baru()
        catatan = self.baris_sah()
        status6 = [c['status'] for c in catatan if c['jenis'] == 'giliran' and c['turn_id'] == 6]
        self.assertEqual(status6, ['processing', 'selesai'])
        self.kirim(self.status(6, 'C', 'reconnected'), ko3)
        self.sama_persis(self.kirim(self.trigger(4, 'C', 'A'), ko3), plan4)
        self.sama_persis(self.kirim(self.trigger(6, 'B', 'C'), ko3), plan6)
        self.assertEqual(self.kirim(self.trigger(5, 'A', 'B'), ko3).alasan, 'duplikat_tidak_pasti')
        self.assertEqual(self.penyedia.panggilan, ['A', 'B', 'C'])   # tidak ada inferensi ulang
        self.assertEqual(ko3.ringkasan()['jumlah_giliran'], 3)

    def test_terpotong_di_tengah_karakter_utf8(self):
        simpan = PenyimpananJSONL(self.path)
        simpan.tambah({'jenis': 'sesi', 'catatan': 'ok'})
        with self.path.open('ab') as f:
            f.write('{"jenis": "giliran", "alasan": "kendaraan—'.encode('utf-8')[:-1])
        self.assertEqual(PenyimpananJSONL(self.path).pulihkan(), [{'jenis': 'sesi', 'catatan': 'ok'}])
        self.assertEqual(len(self.baris_sah()), 1)

    def test_json_utuh_tanpa_newline_dipertahankan(self):
        self.path.write_bytes(b'{"n": 1}\n{"n": 2}')
        simpan = PenyimpananJSONL(self.path)
        self.assertEqual(simpan.pulihkan(), [{'n': 1}, {'n': 2}])
        simpan.tambah({'n': 3})
        self.assertEqual(PenyimpananJSONL(self.path).pulihkan(), [{'n': 1}, {'n': 2}, {'n': 3}])
        self.assertEqual(list(self.path.parent.glob('*.terpotong-*')), [])

    def test_tambah_sebelum_pulihkan_tetap_memperbaiki_ekor(self):
        self.path.write_bytes(b'{"n": 1}\n{"n": 2')
        PenyimpananJSONL(self.path).tambah({'n': 3})
        self.assertEqual(PenyimpananJSONL(self.path).pulihkan(), [{'n': 1}, {'n': 3}])

    def test_kerusakan_di_tengah_tidak_dibuang_diam_diam(self):
        self.path.write_bytes(b'{"n": 1}\n{"n": 2\n{"n": 3}\n')
        with self.assertRaises(CacheRusak):
            PenyimpananJSONL(self.path).pulihkan()
        self.assertEqual(self.path.read_bytes(), b'{"n": 1}\n{"n": 2\n{"n": 3}\n')

    def test_berkas_kosong_dan_baris_kosong(self):
        self.assertEqual(PenyimpananJSONL(self.path).pulihkan(), [])
        self.path.write_bytes(b'{"n": 1}\n\n')
        self.assertEqual(PenyimpananJSONL(self.path).pulihkan(), [{'n': 1}])


if __name__ == '__main__':
    unittest.main()
