"""Koordinator giliran: trigger ESP32 -> satu pengukuran AI -> kategori/durasi -> plan.

Urutan mengikuti kontrak Bagian 5: parse/amplop/topik -> sesi/giliran/next_phase
-> kunci deduplikasi -> pengukuran sekali -> pilih parameter kamera -> kategori/durasi
-> simpan hasil -> kirim plan -> kirim salinan measurement.

Kelas ini tidak memakai paho-mqtt. Adapter MQTT memanggil `terima()` untuk setiap
pesan masuk, menjalankan `Hasil.tugas` di worker, lalu menerbitkan `Publikasi`.
"""
import json
import logging
import math
import os
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType
from typing import Callable

from backend.aturan_durasi import muat_parameter

from .kontrak import (FIELD_MEASUREMENT, KELAS, SATUAN_K, PesanDitolak, PolaTopik, baca_json,
                      baca_waktu, bilangan, bilangan_bulat, identitas, validasi_ack,
                      validasi_amplop, validasi_status, validasi_trigger, waktu_iso)

log = logging.getLogger('kendali')
JENIS_PESAN = ('trigger', 'measurement', 'plan', 'ack', 'status')


@dataclass(frozen=True)
class KonfigurasiKendali:
    controller_id: str
    control_config_version: str
    urutan_fase: tuple
    fase: MappingProxyType          # fase -> camera_id, config_version, parameter_version
    parameter: MappingProxyType     # fase -> aturan_durasi.ParameterFase (dibekukan)
    batas_umur_trigger_ms: int      # trigger_remaining_s + yellow_s: sisa waktu sebelum lock
    mqtt: MappingProxyType
    draft: bool


def muat_konfigurasi_kendali(path, *, izinkan_draft=False):
    """Baca configs/control.json sekali saat start; parameter tidak dibaca ulang per trigger."""
    cfg = json.loads(Path(path).read_text(encoding='utf-8'))
    if cfg.get('example_only') is not False:
        raise ValueError('Konfigurasi contoh (example_only) tidak boleh dipakai jalur kendali.')
    try:
        parameter = muat_parameter(path, offline=izinkan_draft)
    except ValueError as e:
        raise ValueError(f'{e} Parameter belum tervalidasi menghentikan pembentukan plan adaptif; '
                         'untuk uji integrasi gunakan --izinkan-parameter-draft.') from None
    if not identitas(cfg.get('controller_id')) or not isinstance(cfg.get('control_config_version'), str):
        raise ValueError('controller_id/control_config_version tidak sah.')
    fase = {}
    for f in cfg['phase_order']:
        c = cfg['phases'][f]
        fase[f] = MappingProxyType({k: c[k] for k in ('camera_id', 'config_version', 'parameter_version')})
    for jenis in JENIS_PESAN:
        kirim = cfg['mqtt']['delivery'][jenis]
        if kirim.get('qos') != 1 or kirim.get('retain') is not False:
            raise ValueError(f'Kontrak mewajibkan QoS 1 dan retain false untuk {jenis}.')
    t = cfg['timing']
    draft = not (cfg.get('runtime_enabled') is True and cfg.get('config_status') == 'validated_frozen')
    return KonfigurasiKendali(
        controller_id=cfg['controller_id'],
        control_config_version=cfg['control_config_version'],
        urutan_fase=tuple(cfg['phase_order']),
        fase=MappingProxyType(fase),
        parameter=parameter,
        batas_umur_trigger_ms=int((t['trigger_remaining_s'] + t['yellow_s']) * 1000),
        mqtt=MappingProxyType(cfg['mqtt']),
        draft=draft,
    )


<<<<<<< HEAD
class PenyimpananJSONL:
    """Catatan append-only agar restart tidak menghasilkan rencana berbeda (kontrak Bagian 5)."""
=======
class CacheRusak(ValueError):
    """Catatan rusak di tengah berkas: bukan akibat penulisan terakhir yang terputus."""


class PenyimpananJSONL:
    """Catatan append-only agar restart tidak menghasilkan rencana berbeda (kontrak Bagian 5).

    Proses dapat mati saat menulis baris terakhir. `pulihkan()` memotong berkas kembali
    ke akhir catatan valid terakhir sebelum catatan baru ditulis; tanpa ini catatan
    berikutnya akan menyambung ke potongan rusak dan hilang/merusak restart berikutnya.
    """
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
<<<<<<< HEAD

    def baca(self):
        if not self.path.exists():
            return []
        baris = self.path.read_text(encoding='utf-8').splitlines()
        hasil = []
        for i, teks in enumerate(baris):
            if not teks.strip():
                continue
            try:
                hasil.append(json.loads(teks))
            except json.JSONDecodeError:
                if i == len(baris) - 1:   # baris terakhir terpotong karena proses mati saat menulis
                    log.warning('Baris terakhir %s rusak dan diabaikan.', self.path)
                    continue
                raise
        return hasil

    def tambah(self, catatan):
        with self.path.open('a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(catatan, ensure_ascii=False, sort_keys=True, allow_nan=False) + '\n')
=======
        self._dipulihkan = False

    def pulihkan(self):
        """Baca semua catatan valid dan perbaiki ekor berkas yang terpotong."""
        self._dipulihkan = True
        if not self.path.exists():
            return []
        data = self.path.read_bytes()
        bagian = data.split(b'\n')        # elemen terakhir = sisa setelah '\n' terakhir
        hasil, akhir_sah, posisi = [], 0, 0
        perlu_newline = False
        for i, baris in enumerate(bagian):
            terakhir = i == len(bagian) - 1
            posisi += len(baris) + (0 if terakhir else 1)
            if not baris.strip():
                if not terakhir:
                    akhir_sah = posisi
                continue
            try:
                hasil.append(json.loads(baris.decode('utf-8')))
            except (UnicodeDecodeError, json.JSONDecodeError):
                if terakhir:
                    break                  # terputus saat menulis: dipotong di bawah
                raise CacheRusak(f'Catatan rusak di tengah {self.path} (baris {i + 1}); '
                                 'periksa manual, jangan dihapus otomatis.') from None
            akhir_sah = posisi
            perlu_newline = terakhir       # JSON utuh tetapi '\n' belum sempat ditulis
        if akhir_sah < len(data):
            sisa = data[akhir_sah:]
            cap = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            cadangan = self.path.with_name(f'{self.path.name}.terpotong-{cap}')
            cadangan.write_bytes(sisa)
            log.warning('Ekor %s terpotong (%d byte) dibuang; salinan: %s',
                        self.path.name, len(sisa), cadangan.name)
        if akhir_sah < len(data) or perlu_newline:
            with self.path.open('r+b') as f:
                f.truncate(akhir_sah)
                if perlu_newline:
                    f.seek(0, os.SEEK_END)
                    f.write(b'\n')
                f.flush()
                os.fsync(f.fileno())
        return hasil

    def tambah(self, catatan):
        if not self._dipulihkan:
            self.pulihkan()               # jangan pernah menulis di atas ekor yang belum diperiksa
        with self.path.open('a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(catatan, ensure_ascii=False, allow_nan=False) + '\n')
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
            f.flush()
            os.fsync(f.fileno())


class PenyimpananMemori:
    def __init__(self, catatan=None):
        self.catatan = list(catatan or [])

<<<<<<< HEAD
    def baca(self):
=======
    def pulihkan(self):
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        return [json.loads(json.dumps(c)) for c in self.catatan]

    def tambah(self, catatan):
        self.catatan.append(json.loads(json.dumps(catatan, allow_nan=False)))


@dataclass(frozen=True)
class Publikasi:
    topik: str
    pesan: dict
    qos: int = 1
    retain: bool = False


@dataclass
class Hasil:
    alasan: str
    publikasi: list = field(default_factory=list)
    tugas: Callable[[], list] | None = None   # dijalankan di worker; mengembalikan list[Publikasi]


class KoordinatorGiliran:
    def __init__(self, konfigurasi, penyedia, penyimpanan, pola_topik, *,
                 batas_umur_trigger_ms=None, jam=None):
        self.k = konfigurasi
        self.penyedia = penyedia
        self.simpan = penyimpanan
        self.pola = pola_topik if isinstance(pola_topik, PolaTopik) else PolaTopik(pola_topik)
        self.batas_umur_ms = (konfigurasi.batas_umur_trigger_ms
                              if batas_umur_trigger_ms is None else batas_umur_trigger_ms)
        self._jam = jam or (lambda: datetime.now(timezone.utc))
        self._kunci = threading.Lock()
        self._sesi_aktif = None        # hanya diisi dari status ESP32 pada proses ini
        self._sesi_terakhir = None     # sesi aktif sebelum restart; ditutup bila boot baru muncul
        self._sesi_ditutup = set()
        self._giliran_aktif = None
        self._giliran_terakhir = {}    # session_id -> turn_id trigger terbesar yang pernah ditangani
        self._giliran = {}             # (session_id, turn_id) -> catatan
        self._ack = {}                 # (session_id, turn_id, plan_id) -> ACK pertama
<<<<<<< HEAD
=======
        self._status_event = set()     # (session_id, event_id) status yang sudah dicatat (QoS 1 dapat mengulang)
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        self._pulihkan()

    # ------------------------------------------------------------------ status
    def ringkasan(self):
        with self._kunci:
            return {'sesi_aktif': self._sesi_aktif, 'giliran_aktif': self._giliran_aktif,
                    'sesi_ditutup': sorted(self._sesi_ditutup), 'jumlah_giliran': len(self._giliran)}

    def langganan(self):
        return [self.pola.langganan(controller_id=self.k.controller_id, message_type=j)
                for j in ('trigger', 'ack', 'status')]

    # -------------------------------------------------------------- pemulihan
    def _pulihkan(self):
<<<<<<< HEAD
        for c in self.simpan.baca():
=======
        for c in self.simpan.pulihkan():
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
            if c.get('controller_id') != self.k.controller_id:
                continue
            if c['jenis'] == 'sesi':
                if c.get('ditutup'):
                    self._sesi_ditutup.add(c['ditutup'])
                self._sesi_terakhir = c['session_id']
            elif c['jenis'] == 'giliran':
                kunci = (c['session_id'], c['turn_id'])
                self._giliran[kunci] = c
                self._giliran_terakhir[c['session_id']] = max(
                    self._giliran_terakhir.get(c['session_id'], 0), c['turn_id'])
            elif c['jenis'] == 'ack':
                self._ack.setdefault((c['session_id'], c['turn_id'], c['ack'].get('plan_id')), c['ack'])
<<<<<<< HEAD
=======
            elif c['jenis'] == 'status':
                self._status_event.add((c['session_id'], c['status']['event_id']))
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        for kunci, c in list(self._giliran.items()):
            if c['status'] == 'processing':
                # Hasil tidak pasti: jangan inferensi ulang atau terbitkan plan berbeda.
                c = dict(c, status='tidak_pasti', alasan='restart_saat_processing')
                self._giliran[kunci] = c
                self.simpan.tambah(c)
                log.warning('Giliran %s/%s tidak pasti setelah restart; penerbitan dihentikan.', *kunci)

    # ----------------------------------------------------------- pesan masuk
    def terima(self, topik, payload, diterima=None):
        diterima = diterima or self._jam()
        info = self.pola.urai(topik)
        if info is None:
            return Hasil('topik_tidak_dikenal')
<<<<<<< HEAD
=======
        data = None
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        try:
            data = baca_json(payload)
            validasi_amplop(data, info, controller_id=self.k.controller_id,
                            control_config_version=self.k.control_config_version)
            with self._kunci:
                if info['message_type'] == 'trigger':
                    return self._trigger(data, diterima)
                if info['message_type'] == 'status':
                    return self._status(data)
                if info['message_type'] == 'ack':
                    return self._ack_masuk(data)
            return Hasil('jenis_tidak_ditangani')
        except PesanDitolak as e:
            log.warning('Ditolak %s: %s', topik, e)
<<<<<<< HEAD
            return Hasil(e.alasan)

=======
            self._catat_penolakan(info['message_type'], data, e)
            return Hasil(e.alasan)

    def _catat_penolakan(self, jenis, data, galat):
        """Simpan alasan penolakan bila identitas sesi/giliran dapat dibaca (penelusuran W11-T02).

        Payload yang tidak dapat diparse hanya dicatat di log karena identitasnya tidak diketahui.
        """
        if not isinstance(data, dict) or not isinstance(data.get('session_id'), str) \
                or type(data.get('turn_id')) is not int:
            return
        with self._kunci:
            self.simpan.tambah({'jenis': 'penolakan', 'controller_id': self.k.controller_id,
                                'controller_id_pesan': data.get('controller_id'),
                                'message_type': jenis, 'session_id': data['session_id'],
                                'turn_id': data['turn_id'], 'event_id': data.get('event_id'),
                                'alasan': galat.alasan, 'detail': galat.detail,
                                'server_ts': waktu_iso(self._jam())})

>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
    def _status(self, data):
        validasi_status(data)
        sesi = data['session_id']
        if sesi in self._sesi_ditutup:
<<<<<<< HEAD
            return Hasil('session_closed')
=======
            raise PesanDitolak('session_closed', sesi)
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        if sesi != self._sesi_aktif:
            lama = self._sesi_aktif or self._sesi_terakhir
            ditutup = lama if lama not in (None, sesi) else None
            if ditutup:
                self._sesi_ditutup.add(ditutup)
            self._sesi_aktif, self._sesi_terakhir, self._giliran_aktif = sesi, sesi, None
            self.simpan.tambah({'jenis': 'sesi', 'controller_id': self.k.controller_id,
                                'session_id': sesi, 'ditutup': ditutup,
                                'event': data['event'], 'server_ts': waktu_iso(self._jam())})
            log.info('Sesi aktif %s (event %s); sesi ditutup: %s', sesi, data['event'], ditutup)
        if self._giliran_aktif is None or data['turn_id'] > self._giliran_aktif:
            self._giliran_aktif = data['turn_id']
<<<<<<< HEAD
=======
        if (sesi, data['event_id']) in self._status_event:
            return Hasil('status_duplikat')
        self._status_event.add((sesi, data['event_id']))
        self.simpan.tambah({'jenis': 'status', 'controller_id': self.k.controller_id,
                            'session_id': sesi, 'turn_id': data['turn_id'], 'status': data,
                            'server_ts': waktu_iso(self._jam())})
        log.info('Status giliran %s fase %s: %s mode=%s plan=%s sisa=%s', data['turn_id'],
                 data.get('phase'), data['event'], data.get('mode'), data.get('plan_id'),
                 data.get('remaining_s'))
>>>>>>> aaed56eda0e9f4e7a6dbee3abfc79c94b30b9cdb
        return Hasil('status_dicatat')

    def _ack_masuk(self, data):
        validasi_ack(data)
        kunci = (data['session_id'], data['turn_id'], data.get('plan_id'))
        if kunci in self._ack:
            return Hasil('ack_duplikat')   # ACK pertama dipertahankan
        self._ack[kunci] = data
        self.simpan.tambah({'jenis': 'ack', 'controller_id': self.k.controller_id,
                            'session_id': kunci[0], 'turn_id': kunci[1], 'ack': data,
                            'server_ts': waktu_iso(self._jam())})
        log.info('ACK giliran %s plan %s: accepted=%s reason=%s response_ms=%s', kunci[1],
                 kunci[2], data['accepted'], data['reason'], data.get('response_ms'))
        return Hasil('ack_dicatat')

    def _trigger(self, data, diterima):
        validasi_trigger(data, self.k.urutan_fase)
        sesi, giliran = data['session_id'], data['turn_id']
        if self._sesi_aktif is None:
            raise PesanDitolak('session_unknown', 'tunggu status ESP32; ESP32 tetap statis')
        if sesi != self._sesi_aktif:
            raise PesanDitolak('session_mismatch', sesi)
        sidik = {k: data[k] for k in ('event_id', 'current_phase', 'next_phase',
                                      'current_turn_id', 'control_config_version')}
        catatan = self._giliran.get((sesi, giliran))
        if catatan is not None:
            if catatan['sidik'] != sidik:
                raise PesanDitolak('trigger_conflict', f'giliran {giliran} sudah tercatat dengan isi lain')
            if catatan['status'] == 'selesai':
                return Hasil('duplikat_kirim_ulang_plan', [self._publikasi('plan', catatan['plan'])])
            return Hasil(f"duplikat_{catatan['status']}")
        if giliran <= self._giliran_terakhir.get(sesi, 0):
            raise PesanDitolak('turn_outdated', f'giliran {giliran}')
        if self._giliran_aktif is not None and data['current_turn_id'] < self._giliran_aktif:
            raise PesanDitolak('turn_outdated', f'current_turn_id {data["current_turn_id"]} < {self._giliran_aktif}')
        waktu_esp = baca_waktu(data['event_ts'])
        if waktu_esp is not None and self.batas_umur_ms is not None:
            umur = (diterima - waktu_esp).total_seconds() * 1000
            if umur > self.batas_umur_ms:
                raise PesanDitolak('trigger_stale', f'umur {umur:.0f} ms > {self.batas_umur_ms} ms')
        catatan = {'jenis': 'giliran', 'controller_id': self.k.controller_id, 'session_id': sesi,
                   'turn_id': giliran, 'status': 'processing', 'sidik': sidik, 'trigger': data,
                   'trigger_diterima_ts': waktu_iso(diterima), 'selesai_ts': None,
                   'measurement': None, 'plan': None, 'alasan': None}
        self._giliran[(sesi, giliran)] = catatan
        self._giliran_terakhir[sesi] = giliran
        if self._giliran_aktif is None or data['current_turn_id'] > self._giliran_aktif:
            self._giliran_aktif = data['current_turn_id']
        self.simpan.tambah(catatan)
        return Hasil('diproses', tugas=lambda: self._proses((sesi, giliran)))

    # ------------------------------------------------------------- pemrosesan
    def _proses(self, kunci):
        with self._kunci:
            catatan = self._giliran[kunci]
        trigger = catatan['trigger']
        fase = trigger['next_phase']
        try:
            try:
                hasil_ai = self.penyedia.ukur(phase=fase)
            except Exception:
                log.exception('Pengukuran AI gagal untuk fase %s.', fase)
                hasil_ai = None
            measurement, plan, alasan = self._bentuk_pesan(trigger, fase, hasil_ai)
            status = 'selesai' if plan else 'gagal'
        except Exception:
            log.exception('Kesalahan internal saat memproses giliran %s/%s.', *kunci)
            measurement, plan, alasan, status = None, None, 'kesalahan_internal', 'gagal'
        catatan = dict(catatan, status=status, measurement=measurement, plan=plan, alasan=alasan,
                       selesai_ts=waktu_iso(self._jam()))
        with self._kunci:
            self._giliran[kunci] = catatan
            self.simpan.tambah(catatan)     # simpan sebelum kirim agar pengiriman ulang identik
        if plan:
            log.info('Plan giliran %s fase %s: n=%s k=%.3f %s %s s', kunci[1], fase,
                     plan['vehicle_count'], plan['density_k'], plan['category'], plan['green_s'])
        else:
            log.warning('Tanpa plan giliran %s fase %s: %s', kunci[1], fase, alasan)
        hasil = [self._publikasi('plan', plan)] if plan else []
        if measurement:
            hasil.append(self._publikasi('measurement', measurement))
        return hasil

    def _amplop(self, trigger, jenis):
        sesi, giliran = trigger['session_id'], trigger['turn_id']
        return {'schema_version': '1.0', 'message_type': jenis, 'example_only': False,
                'event_id': f'evt-{jenis}-{sesi}-{giliran}', 'event_ts': waktu_iso(self._jam()),
                'controller_id': self.k.controller_id, 'session_id': sesi, 'turn_id': giliran,
                'control_config_version': self.k.control_config_version}

    def _bentuk_pesan(self, trigger, fase, hasil_ai):
        fc, p = self.k.fase[fase], self.k.parameter[fase]
        if not isinstance(hasil_ai, dict):
            hasil_ai = {'measurement_id': uuid.uuid4().hex, 'camera_id': fc['camera_id'],
                        'phase': fase, 'valid': False, 'reason': 'inference_failed',
                        'density_unit': SATUAN_K, 'source_age_known': False,
                        'config_version': fc['config_version']}
        measurement = {**self._amplop(trigger, 'measurement'),
                       **{f: hasil_ai.get(f) for f in FIELD_MEASUREMENT}}
        measurement['density_unit'] = SATUAN_K
        if not isinstance(measurement['measurement_id'], str) or not measurement['measurement_id']:
            measurement['measurement_id'] = uuid.uuid4().hex
        alasan = periksa_measurement(hasil_ai, fase, fc, p)
        if alasan:
            measurement.update(valid=False, reason=alasan, vehicle_count=None,
                               class_counts=None, density_k=None)
            return measurement, None, alasan
        hasil = p.hitung(measurement['density_k'])
        sesi, giliran = trigger['session_id'], trigger['turn_id']
        plan = {**self._amplop(trigger, 'plan'),
                'plan_id': f'plan-{sesi}-{giliran}',
                'measurement_id': measurement['measurement_id'],
                'phase': fase,
                'camera_id': fc['camera_id'],
                'vehicle_count': measurement['vehicle_count'],
                'density_k': measurement['density_k'],
                'density_unit': SATUAN_K,
                'category': hasil['kategori'],
                'green_proposed_s': hasil['durasi_usulan_detik'],
                'green_s': hasil['durasi_hijau_detik'],
                'config_version': fc['config_version'],
                'parameter_version': p.versi}
        return measurement, plan, None

    def _publikasi(self, jenis, pesan):
        topik = self.pola.bentuk(controller_id=pesan['controller_id'], message_type=jenis,
                                 session_id=pesan['session_id'])
        return Publikasi(topik, pesan, qos=1, retain=False)


def periksa_measurement(m, fase, fc, p):
    """None bila measurement layak membentuk plan; selain itu kode alasan invalid."""
    if m.get('valid') is not True:
        return m.get('reason') or 'inference_failed'
    if m.get('reason') is not None:
        return 'inference_failed'
    if m.get('phase') != fase or m.get('camera_id') != fc['camera_id'] \
            or m.get('config_version') != fc['config_version'] \
            or m.get('length_m') != p.panjang_roi or m.get('lanes') != p.lajur:
        return 'invalid_camera_config'
    n, kelas, k = m.get('vehicle_count'), m.get('class_counts'), m.get('density_k')
    if not bilangan(k):
        return 'non_finite_result'
    if not bilangan_bulat(n, 0) or k < 0 or not isinstance(kelas, dict) \
            or set(kelas) != set(KELAS) or not all(bilangan_bulat(v, 0) for v in kelas.values()) \
            or sum(kelas.values()) != n:
        return 'inference_failed'
    k_harapan = 1000 * n / (p.panjang_roi * p.lajur)
    if not math.isclose(k, k_harapan, rel_tol=1e-9, abs_tol=1e-9):
        return 'inference_failed'
    return None
