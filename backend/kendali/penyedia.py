"""Penyedia pengukuran untuk koordinator: AI langsung (CCTV + YOLO) atau replay berkas.

Keduanya menyediakan `ukur(phase=...)` yang mengembalikan dict berformat keluaran
`ai.pengukuran.PengukuranAI.ukur`.
"""
import copy
import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .kontrak import FASE, waktu_iso

log = logging.getLogger('kendali.penyedia')


def _env_wajib(nama):
    nilai = os.environ.get(nama)
    if not nilai:
        raise ValueError(f'Variabel lingkungan {nama} belum diisi.')
    return nilai


class PenyediaReplay:
    """Pengukuran dari berkas JSON per fase, untuk uji integrasi tanpa CCTV/YOLO.

    Hasilnya bukan pengukuran lalu lintas aktual. Berkas wajib menandai dirinya
    dengan `replay_only: true` dan `model_version` yang jelas menyebut replay.
    """

    def __init__(self, path):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if data.get('replay_only') is not True:
            raise ValueError('Berkas replay wajib memuat "replay_only": true.')
        fase = data.get('phases', {})
        if set(fase) - set(FASE) or not fase:
            raise ValueError('Berkas replay perlu memetakan fase A/B/C.')
        self.path = Path(path)
        self._data = fase

    def ukur(self, *, phase):
        if phase not in self._data:
            raise ValueError(f'Fase {phase} tidak ada di berkas replay.')
        hasil = copy.deepcopy(self._data[phase])
        hasil['measurement_id'] = uuid.uuid4().hex
        hasil['frame_selected_ts'] = waktu_iso(datetime.now(timezone.utc))
        return hasil


def _putar_pembaca(pembaca, berhenti):
    """Isi buffer satu frame terbaru per kamera secara terus-menerus."""
    while not berhenti.is_set():
        try:
            status = pembaca.perbarui()
        except Exception:
            log.exception('Pembaca %s gagal.', pembaca.camera_id)
            status = 'error'
        if status != 'ok':
            berhenti.wait(0.5)


class PenyediaAI:
    """Membungkus ai.pengukuran.PengukuranAI beserta pekerja CCTV per kamera."""

    def __init__(self, pengukuran, pembaca, berhenti, pekerja, *, pencatat_waktu=None):
        self._pengukuran = pengukuran
        self._pembaca = pembaca
        self._berhenti = berhenti
        self._pekerja = pekerja
        self._pencatat_waktu = pencatat_waktu

    def ukur(self, *, phase):
        if self._pencatat_waktu is None:
            return self._pengukuran.ukur(phase=phase)
        waktu = {}
        hasil = self._pengukuran.ukur(phase=phase, waktu=waktu)
        try:
            self._pencatat_waktu.catat(hasil, waktu)
        except OSError:
            log.exception("Gagal menulis waktu AI untuk pengukuran %s.", hasil["measurement_id"])
        return hasil

    def tutup(self):
        self._berhenti.set()
        for p in self._pembaca.values():
            p.tutup()


def baca_konfigurasi_kamera(path):
    from ai.hitung_snapshot import baca_konfigurasi
    return baca_konfigurasi(path)


def buat_penyedia_ai(cfg_ai, kamera):
    """Muat detektor sekali dan buka seluruh sumber CCTV dari variabel lingkungan."""
    from ai.cctv_reader import PembacaCCTV
    from ai.deteksi_kendaraan import DetektorKendaraan, KonfigurasiInferensi
    from ai.pengukuran import PengukuranAI
    from ai.waktu_pengukuran import PencatatWaktuAI

    pencatat = None
    if os.environ.get("WAKTU_AI_CSV"):
        pencatat = PencatatWaktuAI(
            os.environ["WAKTU_AI_CSV"], run_id=_env_wajib("WAKTU_AI_RUN_ID"),
            mode_uji=_env_wajib("WAKTU_AI_MODE"),
        )
    pengaturan = KonfigurasiInferensi(device=cfg_ai.get('device', 'cpu'),
                                      imgsz=cfg_ai.get('imgsz', 1280),
                                      agnostic_nms=cfg_ai.get('agnostic_nms', True))
    detektor = DetektorKendaraan(_env_wajib(cfg_ai['weights_env']), pengaturan,
                                 expected_sha256=_env_wajib(cfg_ai['weights_sha256_env']))
    model_version = cfg_ai.get('model_version') or f'yolo-sha256-{detektor.weights_sha256[:12]}'
    berhenti = threading.Event()
    pembaca, pekerja = {}, []
    try:
        for kam in kamera['cameras'].values():
            pembaca[kam['camera_id']] = PembacaCCTV.buka(
                kam['camera_id'], _env_wajib(kam['source_env']), kam['expected_size'])
    except Exception:
        for p in pembaca.values():
            p.tutup()
        raise
    for p in pembaca.values():
        t = threading.Thread(target=_putar_pembaca, args=(p, berhenti), daemon=True,
                             name=f'cctv-{p.camera_id}')
        t.start()
        pekerja.append(t)
    pengukuran = PengukuranAI(kamera, pembaca, detektor, model_version=model_version,
                              inference_version=cfg_ai['inference_version'])
    return PenyediaAI(pengukuran, pembaca, berhenti, pekerja, pencatat_waktu=pencatat)
