"""S04-W09-T03: kategori/durasi hijau dari parameter tetap.
CLI hanya untuk pengujian offline. Tidak mengirim MQTT atau mengendalikan ESP32.
Dari root repository:
  python backend/aturan_durasi.py --uji
  python backend/aturan_durasi.py --fase A --k 1200
"""
import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from types import MappingProxyType

KATEGORI = ('rendah', 'sedang', 'tinggi')
STATUS_SELESAI = ('complete_green', 'complete_later_green')


def angka(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('Nilai numerik harus berhingga.')
    return value


def detik(value):
    if type(value) is not int or value < 0:
        raise ValueError('Durasi harus bilangan bulat nonnegatif.')
    return value


def batasi_durasi(usulan, minimum, maksimum):
    detik(usulan); detik(minimum); detik(maksimum)
    if not 0 < minimum <= maksimum:
        raise ValueError('Batas durasi tidak sah.')
    return min(maksimum, max(minimum, usulan))


@dataclass(frozen=True)
class ParameterFase:
    fase: str
    versi: str
    k1: float
    k2: float
    dasar: int
    tambahan: tuple
    minimum: int
    maksimum: int
    panjang_roi: float
    lajur: int
    dataset_version: str
    short_queue_max: int | None = None
    short_queue_s: int | None = None

    def __post_init__(self):
        if not 0 < angka(self.k1) < angka(self.k2):
            raise ValueError('Ambang harus memenuhi 0 < K1 < K2.')
        if angka(self.panjang_roi) <= 0 or type(self.lajur) is not int or self.lajur <= 0:
            raise ValueError('ROI tidak sah.')
        detik(self.dasar)
        if not isinstance(self.tambahan, tuple) or len(self.tambahan) != 3:
            raise ValueError('Diperlukan tiga tambahan kategori.')
        for v in self.tambahan:
            detik(v)
        if not 0 == self.tambahan[0] <= self.tambahan[1] <= self.tambahan[2]:
            raise ValueError('Tambahan harus mulai dari nol dan tidak menurun.')
        batasi_durasi(self.dasar, self.minimum, self.maksimum)
        if self.short_queue_max is not None or self.short_queue_s is not None:
            detik(self.short_queue_max); detik(self.short_queue_s)
            if not self.minimum <= self.short_queue_s <= self.maksimum:
                raise ValueError('Durasi antrean singkat di luar batas.')

    def hitung(self, k, *, vehicle_count=None):
        """Tanpa jumlah: evaluasi tiga klaster kalibrasi; dengan jumlah: aturan runtime."""
        k = angka(k)
        if k < 0:
            raise ValueError('Kepadatan negatif tidak sah.')
        if vehicle_count is not None:
            detik(vehicle_count)
            if not math.isclose(k, 1000 * vehicle_count / (self.panjang_roi * self.lajur),
                                rel_tol=1e-9, abs_tol=1e-9):
                raise ValueError('Kepadatan tidak konsisten dengan jumlah.')
            if self.short_queue_max is not None and vehicle_count <= self.short_queue_max:
                return {'fase': self.fase, 'parameter_version': self.versi,
                        'k': k, 'kategori': 'singkat', 'durasi_usulan_detik': self.short_queue_s,
                        'durasi_hijau_detik': self.short_queue_s}
        i = 0 if k < self.k1 else 1 if k < self.k2 else 2
        usulan = self.dasar + self.tambahan[i]
        return {'fase': self.fase, 'parameter_version': self.versi,
                'k': k, 'kategori': KATEGORI[i], 'durasi_usulan_detik': usulan,
                'durasi_hijau_detik': batasi_durasi(usulan, self.minimum, self.maksimum)}


def muat_parameter(path, *, offline=False):
    """Baca sekali saat inisialisasi; simpan snapshot immutable, bukan baca per trigger.
    offline=True membolehkan konfigurasi kandidat hanya untuk simulasi.
    Fungsi ini bukan persetujuan deployment atau pengganti validasi integrasi.
    """
    cfg = json.loads(Path(path).read_text(encoding='utf-8'))
    if not offline and (cfg.get('runtime_enabled') is not True or cfg.get('example_only') is not False
                        or cfg.get('config_status') != 'validated_frozen'):
        raise ValueError('Konfigurasi belum diaktifkan dan dibekukan secara resmi.')
    if cfg['phase_order'] != ['A', 'B', 'C'] or set(cfg['phases']) != {'A','B','C'}:
        raise ValueError('Pemetaan fase tidak sah.')
    result = {}
    for fase, c in cfg['phases'].items():
        t, g, o, cal = c['thresholds'], c['green'], c['observation_example'], c['calibration']
        if t['unit'] != 'kendaraan/km/lajur' or c['camera_id'] != f'cctv-{fase}':
            raise ValueError('Satuan atau kamera tidak konsisten.')
        if not offline and (cal.get('parameter_frozen_for_runtime') is not True
                            or g.get('static_verified') is not True
                            or o.get('geometry_verified') is not True
                            or c.get('parameter_status') != 'validated_frozen'):
            raise ValueError(f'Parameter fase {fase} belum tervalidasi.')
        short = g.get('short_queue')
        if short is not None and (not isinstance(short, dict) or
                                  set(short) != {'max_vehicle_count', 'green_s'} or
                                  short['max_vehicle_count'] is None or short['green_s'] is None):
            raise ValueError(f'Aturan antrean singkat fase {fase} tidak sah.')
        p = ParameterFase(fase, c['parameter_version'], t['k1'], t['k2'], g['base_s'],
                          tuple(g['add_s'][n] for n in KATEGORI), g['min_s'], g['max_s'],
                          o['length_m'], o['lanes'], cal['dataset_version'],
                          (short or {}).get('max_vehicle_count'), (short or {}).get('green_s'))
        if not p.versi:
            raise ValueError('Versi parameter wajib tersedia.')
        final = {n: batasi_durasi(p.dasar + a, p.minimum, p.maksimum) for n,a in zip(KATEGORI,p.tambahan)}
        if final != g['final_category_s']:
            raise ValueError(f'Durasi akhir tidak sesuai konfigurasi fase {fase}.')
        result[fase] = p
    return MappingProxyType(result)


def uji(config, dataset, output):
    params = muat_parameter(config, offline=True)
    cfg = json.loads(Path(config).read_text(encoding='utf-8'))
    calibration = {fase: c['calibration'] for fase, c in cfg['phases'].items()}
    if dataset is None:
        paths = {cal.get('dataset_path', 'data/kalibrasi/observasi.csv') for cal in calibration.values()}
        if len(paths) != 1:
            raise ValueError('Seluruh fase harus merujuk dataset kalibrasi yang sama.')
        dataset = Path(config).parent.parent / paths.pop()
    content = Path(dataset).read_bytes()
    # Terima versi yang sama pada checkout dengan LF atau CRLF.
    digests = {'observasi-sha256-' + hashlib.sha256(data).hexdigest()
               for data in (content, content.replace(b'\r\n', b'\n'))}
    if any(p.dataset_version not in digests for p in params.values()):
        raise ValueError('Dataset berbeda dari versi kalibrasi. Jangan mencampur versi.')
    rows = []
    def catat(fase, jenis, kasus, expected, actual, ok, *, p=None, k='', n='', sukses='', cakupan='', catatan=''):
        rows.append(dict(fase=fase, jenis=jenis, kasus=kasus, versi_parameter=p.versi if p else '',
                         k=k, harapan=expected, aktual=actual, status='PASS' if ok else 'FAIL',
                         jumlah_sampel=n, jumlah_selesai=sukses, cakupan_persen=cakupan, catatan=catatan))
    try:
        muat_parameter(config)
    except ValueError:
        catat('ALL','keamanan','blokir konfigurasi kandidat','ditolak','ditolak',True,
              catatan='Konfigurasi draft tidak boleh dipakai untuk operasi.')
    else:
        catat('ALL','keamanan','blokir konfigurasi kandidat','ditolak','diterima',False)
    grouped = defaultdict(list)
    ids = set()
    with Path(dataset).open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            fase, sid = row['fase_virtual'], row['id_siklus']
            p = params[fase]
            if not sid or sid in ids or row['id_kamera'] != f'CAM-{fase}':
                raise ValueError('Identitas siklus/kamera tidak sah.')
            ids.add(sid)
            n = int(row['jumlah_kendaraan_frame'])
            if n < 0 or (float(row['panjang_roi_m']), int(row['jumlah_lajur'])) != (p.panjang_roi,p.lajur):
                raise ValueError('ROI atau hitungan tidak cocok.')
            status = row['status_penyelesaian']
            service = None
            if status == 'empty_verified':
                if n != 0 or int(row['jumlah_kelompok_awal']) != 0:
                    raise ValueError(f'Status empty_verified mensyaratkan hitungan manual dan kelompok awal sama-sama 0: {sid}')
                service = 0.0
            elif status in STATUS_SELESAI:
                if int(row['jumlah_kelompok_awal']) != n:
                    raise ValueError('Kelompok awal berbeda dari hitungan manual.')
                service = angka(float(row['waktu_layanan_detik']))
                if service < 0 or (status=='complete_green' and service > float(row['lama_hijau_detik'])):
                    raise ValueError('Waktu layanan tidak sah.')
            cutoff = calibration[fase].get('min_vehicle_count_exclusive')
            if cutoff is not None and n <= cutoff:
                continue
            k = 1000*n/(p.panjang_roi*p.lajur)
            result = p.hitung(k)
            grouped[fase,result['kategori']].append((service,result['durasi_hijau_detik']))
    for fase,p in params.items():
        points = [('nol',0,'rendah'),('sebelum K1',math.nextafter(p.k1,-math.inf),'rendah'),
                  ('tepat K1',p.k1,'sedang'),('setelah K1',math.nextafter(p.k1,math.inf),'sedang'),
                  ('sebelum K2',math.nextafter(p.k2,-math.inf),'sedang'),('tepat K2',p.k2,'tinggi'),
                  ('setelah K2',math.nextafter(p.k2,math.inf),'tinggi'),('tinggi jauh',p.k2*2,'tinggi')]
        expected_durations = dict(zip(KATEGORI,[min(p.maksimum,max(p.minimum,p.dasar+a)) for a in p.tambahan]))
        for name,k,expected_cat in points:
            actual = p.hitung(k)
            expected = f'{expected_cat};{expected_durations[expected_cat]} s'
            value = f"{actual['kategori']};{actual['durasi_hijau_detik']} s"
            catat(fase,'kategori',name,expected,value,expected==value,p=p,k=repr(k))
        for name,k in [('negatif',-1),('NaN',float('nan')),('infinity',float('inf')),('tidak tersedia',None),('boolean',True)]:
            try:
                p.hitung(k)
            except ValueError:
                actual = 'ditolak'
            else:
                actual = 'diterima'
            catat(fase,'input_invalid',name,'ditolak',actual,actual=='ditolak',p=p,k=str(k))
        dur = [p.hitung(k)['durasi_hijau_detik'] for k in (0,p.k1,p.k2)]
        ok = p.minimum <= dur[0] <= dur[1] <= dur[2] <= p.maksimum
        catat(fase,'durasi','monoton dan dalam batas','min <= rendah <= sedang <= tinggi <= max',str(dur),ok,p=p)
        # Parameter sintetis hanya untuk melatih cabang clamp; kandidat asli tidak berubah.
        test = replace(p,dasar=0,tambahan=(0,p.minimum,p.maksimum+1))
        for name,k,expected in [('di bawah minimum',0,p.minimum),('tepat minimum',p.k1,p.minimum),('di atas maksimum',p.k2,p.maksimum)]:
            actual = test.hitung(k)['durasi_hijau_detik']
            catat(fase,'batas_sintetis',name,expected,actual,actual==expected,p=p,k=repr(k),catatan='Simulasi; bukan perubahan konfigurasi.')
        test = replace(p,dasar=p.maksimum,tambahan=(0,0,0))
        actual = test.hitung(0)['durasi_hijau_detik']
        catat(fase,'batas_sintetis','tepat maksimum',p.maksimum,actual,actual==p.maksimum,p=p,catatan='Simulasi; bukan perubahan konfigurasi.')
        for cat in KATEGORI:
            samples = grouped[fase,cat]; n=len(samples)
            success=sum(t is not None and t<=d for t,d in samples)
            cov=100*success/n if n else None
            unknown=sum(t is None for t,d in samples)
            catat(fase,'cakupan_kalibrasi',cat,'>=90%',f'{cov:.6f}%' if n else 'N/A',bool(n and success*10>=9*n),p=p,
                  n=n,sukses=success,cakupan=f'{cov:.6f}' if n else '',
                  catatan=f'Durasi akhir {expected_durations[cat]} s; belum pasti {unknown}; berdasarkan rekap/laporan pengamat, bukti independen belum diperiksa; bukan evaluasi data uji.')
    out=Path(output); out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    return rows


def main():
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=root)
    parser.add_argument('--uji',action='store_true')
    parser.add_argument('--fase',choices=['A','B','C'])
    parser.add_argument('--k',type=float)
    parser.add_argument('--jumlah',type=int,help='Jumlah kendaraan untuk menguji aturan antrean singkat.')
    args=parser.parse_args()
    config=args.root/'configs/control.json'
    if args.uji:
        rows=uji(config,None,args.root/'evidence/S04/pemeriksaan-aturan.csv')
        passed=sum(r['status']=='PASS' for r in rows)
        print(f'Pengujian offline: {passed}/{len(rows)} PASS. Cakupan bersifat sementara berdasarkan rekap.')
        return 0 if passed==len(rows) else 1
    if args.fase is None or args.k is None:
        parser.error('Gunakan --uji atau --fase A/B/C --k nilai.')
    print(json.dumps(muat_parameter(config,offline=True)[args.fase].hitung(args.k,vehicle_count=args.jumlah),ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
