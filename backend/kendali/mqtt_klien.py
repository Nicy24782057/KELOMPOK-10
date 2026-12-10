"""Adapter paho-mqtt (2.x) untuk KoordinatorGiliran.

- MQTT 3.1.1, QoS 1, retain false, clean session: trigger lama yang tertahan
  di broker selama backend mati tidak diproses ulang (sudah lewat batas lock).
- TLS dengan verifikasi CA dan hostname; username/password dari variabel lingkungan.
- Pemrosesan trigger berjalan di worker tunggal agar callback jaringan tidak terblokir.
- Loop jaringan memakai loop_start() (thread milik paho). Dengan loop_forever(),
  publish() dari thread worker menulis langsung ke soket sementara thread utama
  membacanya; pada TLS ini merusak sesi SSL dan memutus koneksi (uji Docker
  S05-W11, 10 Des 2026). Dengan loop_start(), publish dari thread lain hanya
  mengantre dan semua I/O soket tetap di satu thread.
"""
import logging
import ssl
import threading
from concurrent.futures import ThreadPoolExecutor

from .kontrak import tulis_json

log = logging.getLogger('kendali.mqtt')


class KlienMQTT:
    def __init__(self, koordinator, *, host, port, client_id, username, password,
                 ca_file=None, tls=True, keepalive=30):
        if tls and not ca_file:
            raise ValueError('TLS wajib: isi berkas CA (MQTT_CA_FILE).')
        if not username or not password:
            raise ValueError('Broker tidak mengizinkan anonim: isi MQTT_USERNAME dan MQTT_PASSWORD.')
        self.koordinator = koordinator
        self.host, self.port, self.keepalive = host, port, keepalive
        self._eksekutor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='giliran')

        import paho.mqtt.client as mqtt
        self._mqtt = mqtt
        self.klien = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id,
                                 clean_session=True, protocol=mqtt.MQTTv311)
        self.klien.username_pw_set(username, password)
        if tls:
            # tls_set memakai CERT_REQUIRED dan pemeriksaan hostname secara default.
            self.klien.tls_set(ca_certs=ca_file, tls_version=ssl.PROTOCOL_TLS_CLIENT)
            self.klien.tls_insecure_set(False)
        else:
            log.warning('TLS DIMATIKAN. Hanya untuk uji lokal; tidak sesuai kontrak operasi.')
        self.klien.reconnect_delay_set(min_delay=1, max_delay=30)
        self.klien.on_connect = self._saat_terhubung
        self.klien.on_disconnect = self._saat_terputus
        self.klien.on_message = self._saat_pesan

    def jalankan(self):
        """Blok sampai hentikan() dipanggil. Koneksi awal yang gagal dicoba ulang."""
        log.info('Menghubungkan ke %s:%s ...', self.host, self.port)
        self._berhenti = threading.Event()
        self.klien.connect_async(self.host, self.port, keepalive=self.keepalive)
        self.klien.loop_start()
        try:
            # wait() bertenggat agar handler SIGINT tetap dapat berjalan di thread utama.
            while not self._berhenti.wait(0.5):
                pass
        finally:
            self.klien.disconnect()
            self.klien.loop_stop()
            self._eksekutor.shutdown(wait=False, cancel_futures=True)

    def hentikan(self):
        berhenti = getattr(self, '_berhenti', None)
        if berhenti is not None:
            berhenti.set()
        else:
            self.klien.disconnect()

    def _saat_terhubung(self, klien, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error('Koneksi ditolak broker: %s', reason_code)
            return
        topik = self.koordinator.langganan()
        klien.subscribe([(t, 1) for t in topik])
        log.info('Terhubung; berlangganan %s', ', '.join(topik))

    def _saat_terputus(self, klien, userdata, flags, reason_code, properties):
        log.warning('Terputus dari broker: %s (akan mencoba ulang)', reason_code)

    def _saat_pesan(self, klien, userdata, pesan):
        hasil = self.koordinator.terima(pesan.topic, pesan.payload)
        log.debug('%s -> %s', pesan.topic, hasil.alasan)
        self._terbitkan(hasil.publikasi)
        if hasil.tugas is not None:
            self._eksekutor.submit(self._jalankan_tugas, hasil.tugas)

    def _jalankan_tugas(self, tugas):
        try:
            self._terbitkan(tugas())
        except Exception:
            log.exception('Tugas giliran gagal.')

    def _terbitkan(self, daftar):
        for pub in daftar:
            info = self.klien.publish(pub.topik, tulis_json(pub.pesan), qos=pub.qos, retain=pub.retain)
            if info.rc != self._mqtt.MQTT_ERR_SUCCESS:
                log.warning('Publish %s belum terkirim (rc=%s); paho mengantrekan QoS 1.', pub.topik, info.rc)
            else:
                log.info('Terbit %s event_id=%s', pub.topik, pub.pesan['event_id'])
