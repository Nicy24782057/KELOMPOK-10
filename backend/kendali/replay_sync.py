"""Laporkan posisi rekaman untuk petugas tanpa menahan pembacaan atau inferensi."""

import hashlib
import json
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, Lock, Thread
from uuid import uuid4

log = logging.getLogger(__name__)
INTERVAL_S = 0.75
MAKS_FRAME = 8


class SinkronisasiReplay:
    """Terbitkan posisi terkini dan posisi frame pengukuran yang masih dapat ditampilkan."""

    def __init__(self, root, pembaca, sumber, uploader=None):
        self._uploader = uploader
        self._root = Path(root)
        self._pembaca = pembaca
        self._sumber = sumber
        self._run_id = uuid4().hex
        self._frames = {cam: {} for cam in sumber}
        self._lock = Lock()
        self._berhenti = Event()
        self._thread = Thread(target=self._jalan, daemon=True, name='posisi-replay')
        self._thread.start()

    def catat_pengukuran(self, pengukuran):
        camera_id = pengukuran.get('camera_id')
        posisi = pengukuran.get('replay_position')
        if not (pengukuran.get('valid') and camera_id in self._frames
                and pengukuran.get('frame_id') and posisi is not None):
            return
        with self._lock:
            frames = self._frames[camera_id]
            frames[pengukuran['frame_id']] = posisi
            if len(frames) > MAKS_FRAME:
                del frames[next(iter(frames))]

    def _jalan(self):
        try:
            identitas = {}
            for camera_id, source in self._sumber.items():
                path = Path(source)
                try:
                    with path.open('rb') as stream:
                        rekaman_id = hashlib.file_digest(stream, 'sha256').hexdigest()
                    identitas[camera_id] = {
                        'camera_id': camera_id, 'recording_id': rekaman_id,
                        'recording_name': path.name, 'run_id': self._run_id,
                    }
                    (self._root / 'replay' / camera_id).mkdir(parents=True, exist_ok=True)
                except OSError:
                    log.exception('Gagal menyiapkan sinkronisasi MP4 untuk %s.', camera_id)
                if self._berhenti.is_set():
                    return
            while not self._berhenti.is_set() and identitas:
                for camera_id, info in identitas.items():
                    self._terbitkan(camera_id, info)
                    if self._berhenti.is_set():
                        return
                self._berhenti.wait(INTERVAL_S)
        finally:
            if self._uploader is not None:
                self._uploader.tutup()

    def _terbitkan(self, camera_id, identitas):
        metadata = self._pembaca[camera_id].metadata_frame()
        posisi = metadata.get('replay_position')
        with self._lock:
            frames = self._frames[camera_id].copy()
        playhead = {**posisi, 'received_at': metadata['frame_received_ts']} if posisi else None
        data = json.dumps(dict(identitas, frames=frames, playhead=playhead)).encode('utf-8')
        relatif = f'replay/{camera_id}/posisi.json'
        tujuan = self._root / relatif
        sementara = None
        try:
            with NamedTemporaryFile(dir=tujuan.parent, delete=False) as file:
                sementara = Path(file.name)
                file.write(data)
            sementara.replace(tujuan)
        except OSError:
            log.warning('Gagal memperbarui berkas posisi replay %s.', camera_id)
        finally:
            if sementara is not None:
                sementara.unlink(missing_ok=True)
        if self._uploader is not None:
            try:
                self._uploader.unggah_data(data, relatif, 'application/json', timeout_gambar=1)
            except Exception:
                log.warning('Gagal mengirim posisi replay %s ke dashboard.', camera_id)

    def tutup(self):
        self._berhenti.set()
        self._thread.join(timeout=6)
