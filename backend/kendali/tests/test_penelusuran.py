"""Uji offline S05-W11-T02: pencatatan status/penolakan dan penelusuran per giliran.

  py -m unittest backend.kendali.tests.test_penelusuran -v
"""
import csv
import io
import unittest

from backend.kendali.koordinator import PenyimpananMemori
from backend.kendali.kontrak import tulis_json
from backend.kendali.telusuri import (ADAPTIF_DURASI_BEDA, ADAPTIF_SESUAI, BELUM, KOLOM, STATIS,
                                      ke_csv, ke_tabel, telusuri)
from backend.kendali.tests.test_koordinator import DasarUji


class DasarPenelusuran(DasarUji):
    def st(self, event, turn_id, phase, **isi):
        pesan = self.amplop('status', turn_id=turn_id, phase=phase, event=event,
                            event_id=f'evt-status-{turn_id}-{event}',
                            lamp_state='green' if event == 'green_started' else 'yellow' if phase else 'all_red',
                            remaining_s=None, mode=None, esp_monotonic_ms=1000 * turn_id,
                            plan_id=None, measurement_id=None)
        pesan.update(isi)
        return self.kirim(pesan)

    def hijau(self, turn_id, phase, plan=None, remaining_s=None):
        if plan:
            return self.st('green_started', turn_id, phase, mode='adaptive', plan_id=plan['plan_id'],
                           measurement_id=plan['measurement_id'],
                           remaining_s=plan['green_s'] if remaining_s is None else remaining_s)
        statis = {'A': 27, 'B': 18, 'C': 12}[phase]
        return self.st('green_started', turn_id, phase, mode='static', remaining_s=statis)

    def ack(self, plan, accepted=True, reason='accepted_candidate', response_ms=640):
        return self.kirim(self.amplop('ack', turn_id=plan['turn_id'], event_id=f"evt-ack-{plan['plan_id']}",
                                      plan_id=plan['plan_id'], phase=plan['phase'], accepted=accepted,
                                      reason=reason, response_ms=response_ms,
                                      response_target_met=response_ms <= 3000 if accepted else None,
                                      esp_received_monotonic_ms=5000))

    def kunci(self, turn_id, phase, nxt, plan=None):
        return self.st('turn_locked', turn_id, phase, locked_next_turn_id=turn_id + 1, locked_next_phase=nxt,
                       locked_mode='adaptive' if plan else 'static',
                       locked_plan_id=plan['plan_id'] if plan else None)

    def giliran(self, turn_id, cur, nxt, *, ack=True, **ack_isi):
        pubs = self.proses(self.kirim(self.trigger(turn_id, cur, nxt)))
        plan = next((p.pesan for p in pubs if p.topik.endswith('/plan')), None)
        if plan and ack:
            self.ack(plan, **ack_isi)
        return plan

    def baris(self):
        return {r['turn_id']: r for r in telusuri(self.simpan.catatan)}


class UjiPenelusuran(DasarPenelusuran):
    def setUp(self):
        super().setUp()
        self.assertEqual(self.st('startup', 0, None).alasan, 'status_dicatat')
        self.hijau(1, 'A')

    def test_kuning_fase_atau_waktu_tidak_sesuai(self):
        self.st('yellow_started', 1, 'B', mode='static', esp_monotonic_ms=28000)
        self.st('yellow_started', 1, 'A', mode='static', esp_monotonic_ms=900)
        self.assertIsNone(self.baris()[1]['durasi_aktual_s'])

    def test_durasi_pingit_dan_statis(self):
        plan = self.giliran(2, 'A', 'B')
        self.kunci(1, 'A', 'B', plan)
        self.hijau(2, 'B', plan)
        self.assertIsNone(self.baris()[2]['durasi_aktual_s'])
        akhir_hijau_ms = 2000 + 1000 * plan['green_s'] + 3
        self.st('yellow_started', 2, 'B', mode='adaptive', plan_id=plan['plan_id'],
                measurement_id=plan['measurement_id'], esp_monotonic_ms=akhir_hijau_ms)
        self.st('yellow_started', 1, 'A', mode='static', esp_monotonic_ms=28000)
        r = self.baris()
        self.assertAlmostEqual(r[2]['durasi_aktual_s'], plan['green_s'] + 0.003)
        self.assertEqual(r[2]['selisih_dari_rencana_ms'], 3)
        self.assertEqual(r[2]['waktu_penguncian_ms'], 1000)
        self.assertEqual(r[1]['durasi_aktual_s'], 27)
        self.assertIsNone(r[1]['selisih_dari_rencana_ms'])

    def test_giliran_adaptif_sesuai_plan(self):
        plan = self.giliran(2, 'A', 'B')
        self.kunci(1, 'A', 'B', plan)
        self.hijau(2, 'B', plan)
        r = self.baris()
        self.assertEqual((r[1]['kesimpulan'], r[1]['alasan']), (STATIS, 'giliran_pertama_setelah_boot'))
        b = r[2]
        self.assertEqual(b['kesimpulan'], ADAPTIF_SESUAI)
        self.assertEqual((b['phase'], b['camera_id'], b['length_m'], b['lanes']), ('B', 'cctv-B', 36, 2))
        self.assertEqual((b['plan_id'], b['green_s'], b['green_started_remaining_s']),
                         (plan['plan_id'], plan['green_s'], plan['green_s']))
        self.assertEqual((b['ack_accepted'], b['response_ms'], b['response_target_met']), (True, 640, True))
        self.assertEqual((b['lock_mode'], b['lock_plan_id']), ('adaptive', plan['plan_id']))
        self.assertEqual(b['measurement_id'], plan['measurement_id'])

    def test_statis_karena_measurement_gagal(self):
        m = self.penyedia.replay.ukur(phase='B')
        m.update(valid=False, reason='frame_stale', vehicle_count=None, class_counts=None, density_k=None)
        self.penyedia.ganti['B'] = m
        self.assertIsNone(self.giliran(2, 'A', 'B'))
        self.kunci(1, 'A', 'B')
        self.hijau(2, 'B')
        b = self.baris()[2]
        self.assertEqual((b['kesimpulan'], b['alasan']), (STATIS, 'tanpa_plan:frame_stale'))
        self.assertEqual((b['measurement_valid'], b['measurement_reason'], b['plan_id']), (False, 'frame_stale', None))

    def test_statis_karena_trigger_ditolak(self):
        hasil = self.kirim(self.trigger(2, 'A', 'B', control_config_version='versi-lama'))
        self.assertEqual(hasil.alasan, 'config_mismatch')
        self.hijau(2, 'B')
        b = self.baris()[2]
        self.assertEqual((b['kesimpulan'], b['alasan'], b['trigger_ditolak']),
                         (STATIS, 'trigger_ditolak:config_mismatch', 'config_mismatch'))
        self.assertEqual(b['trigger_event_id'], 'evt-trigger-2')

    def test_statis_karena_kandidat_ditolak_esp32(self):
        self.giliran(2, 'A', 'B', accepted=False, reason='turn_locked')
        self.hijau(2, 'B')
        b = self.baris()[2]
        self.assertEqual((b['kesimpulan'], b['alasan'], b['ack_accepted']),
                         (STATIS, 'kandidat_ditolak:turn_locked', False))

    def test_statis_karena_plan_tanpa_ack(self):
        self.giliran(2, 'A', 'B', ack=False)
        self.hijau(2, 'B')
        self.assertEqual(self.baris()[2]['alasan'], 'plan_tanpa_ack_sebelum_lock')

    def test_adaptif_tetapi_durasi_berbeda(self):
        plan = self.giliran(2, 'A', 'B')
        durasi_aktual = plan['green_s'] - 1
        self.hijau(2, 'B', plan, remaining_s=durasi_aktual)
        b = self.baris()[2]
        self.assertEqual((b['kesimpulan'], b['alasan']),
                         (ADAPTIF_DURASI_BEDA, f"plan {plan['green_s']} s, awal hijau {durasi_aktual} s"))

    def test_belum_terlaksana(self):
        self.giliran(2, 'A', 'B')
        self.assertEqual(self.baris()[2]['kesimpulan'], BELUM)

    def test_satu_putaran_penuh_dan_csv(self):
        rencana = []
        for turn, (cur, nxt) in enumerate([('A', 'B'), ('B', 'C'), ('C', 'A')], start=2):
            plan = self.giliran(turn, cur, nxt)
            rencana.append(plan['green_s'])
            self.kunci(turn - 1, cur, nxt, plan)
            self.hijau(turn, nxt, plan)
        hasil = telusuri(self.simpan.catatan)
        self.assertEqual([r['kesimpulan'] for r in hasil], [STATIS, ADAPTIF_SESUAI, ADAPTIF_SESUAI, ADAPTIF_SESUAI])
        self.assertEqual([r['green_s'] for r in hasil[1:]], rencana)
        rows = list(csv.DictReader(io.StringIO(ke_csv(hasil))))
        self.assertEqual(list(rows[0]), list(KOLOM))
        self.assertEqual(len(rows), 4)
        self.assertIn(f'{ADAPTIF_SESUAI}=3', ke_tabel(hasil))


class UjiPencatatanStatus(DasarPenelusuran):
    def test_status_dicatat_sekali_dan_bertahan_setelah_restart(self):
        self.st('startup', 0, None)
        self.assertEqual(self.st('startup', 0, None).alasan, 'status_duplikat')
        self.assertEqual(sum(c['jenis'] == 'status' for c in self.simpan.catatan), 1)
        ko2 = self.buat(PenyimpananMemori(self.simpan.catatan))
        startup = self.amplop('status', turn_id=0, phase=None, event='startup', event_id='evt-status-0-startup',
                              lamp_state='all_red', remaining_s=None, mode=None, esp_monotonic_ms=0,
                              plan_id=None, measurement_id=None)
        self.assertEqual(self.kirim(startup, ko2).alasan, 'status_duplikat')

    def test_status_sesi_tertutup_dicatat_sebagai_penolakan(self):
        self.siapkan_sesi()
        self.siapkan_sesi(sesi='boot-002')
        lama = self.amplop('status', turn_id=4, phase='A', event='green_started', event_id='evt-lama',
                           lamp_state='green', remaining_s=27, mode='static', esp_monotonic_ms=1,
                           plan_id=None, measurement_id=None)
        self.assertEqual(self.kirim(lama).alasan, 'session_closed')
        tolak = [c for c in self.simpan.catatan if c['jenis'] == 'penolakan']
        self.assertEqual([(t['message_type'], t['session_id'], t['alasan']) for t in tolak],
                         [('status', 'boot-001', 'session_closed')])

    def test_payload_rusak_tidak_dicatat_tanpa_identitas(self):
        self.siapkan_sesi()
        self.assertEqual(self.kirim(b'{rusak', jenis='trigger').alasan, 'malformed_payload')
        self.assertFalse(any(c['jenis'] == 'penolakan' for c in self.simpan.catatan))


if __name__ == '__main__':
    unittest.main()
