"""Rekap W13-T04 dari observasi yang sudah digabungkan dengan hasil AI dan backend."""
import csv
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATEGORIES = ('rendah', 'sedang', 'tinggi')
FIELDS = ('sample_id camera_id recording_id recording_date period frame_path frame_offset_s '
          'config_version roi_version model_version inference_version parameter_version '
          'frame_valid invalid_reason manual_total ai_valid ai_reason ai_total manual_density_k '
          'ai_density_k manual_category ai_category completion_status service_time_s '
          'evaluated_green_s service_evidence_path').split()


def read(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def evaluate(rows, blocked):
    result = []
    ids, frames = set(), set()
    for r in rows:
        key = r['sample_id']
        day = date.fromisoformat(r['recording_date'])
        cam = r['camera_id']
        frame = cam, r['recording_id'], float(r['frame_offset_s'])
        if not key or key in ids or frame in frames or day in blocked:
            raise ValueError(f'{key}: duplikasi atau hari kalibrasi')
        if (cam not in ('cctv-A', 'cctv-B', 'cctv-C') or not frame[1]
                or r['dataset_group'] != 'pengujian' or r['period'] not in ('pagi','siang','sore')):
            raise ValueError(f'{key}: periksa sumber dan periode')
        ids.add(key)
        frames.add(frame)
        row = {k: r[k] for k in FIELDS}
        valid = r['frame_valid'].lower() == 'true'
        paired = valid and r['ai_valid'].lower() == 'true'
        row['galat_absolut'] = abs(int(r['ai_total']) - int(r['manual_total'])) if paired else ''
        row['terlayani'] = ''
        if valid and r['manual_category'] in CATEGORIES and r['evaluated_green_s']:
            complete = r['completion_status'] in ('complete_green', 'empty_verified')
            row['terlayani'] = int(complete and float(r['service_time_s']) <= int(r['evaluated_green_s']))
        result.append(row)
    return result


def metrics(rows):
    pairs = [r for r in rows if r['galat_absolut'] != '']
    error = sum(r['galat_absolut'] for r in pairs)
    total = sum(int(r['manual_total']) for r in pairs)
    matrix = [[sum(r['manual_category'] == a and r['ai_category'] == b for r in pairs)
               for b in CATEGORIES] for a in CATEGORIES]
    count = sum(map(sum, matrix))
    coverage = {}
    for category in CATEGORIES:
        group = [r['terlayani'] for r in rows if r['frame_valid'].lower() == 'true'
                 and r['manual_category'] == category]
        coverage[category] = 100 * sum(group) / len(group) if group and '' not in group else None
    return dict(n=len(pairs), tanpa_pasangan=len(rows)-len(pairs),
                MAE=error / len(pairs) if pairs else None,
                E_N_pct=100 * error / total if total else None, matriks=matrix,
                akurasi_pct=100 * sum(matrix[i][i] for i in range(3)) / count if count else None,
                cakupan_pct=coverage)


if __name__ == '__main__':
    blocked = {datetime.strptime(r['tanggal_rekaman'], '%d-%m-%Y').date()
               for r in read('data/metadata/pembagian-sampel.csv') if r['jenis_sampel'] == 'Kalibrasi'}
    results = evaluate(read('data/uji/observasi.csv'), blocked)
    out = ROOT / 'evidence/S06/evaluasi-sampel.csv'
    if not results and out.exists() and read(out):
        raise ValueError('Observasi kosong. Rekap lama dipertahankan.')
    with out.open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, FIELDS + ['galat_absolut', 'terlayani'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
    for camera in ('cctv-A', 'cctv-B', 'cctv-C'):
        print(camera, metrics([r for r in results if r['camera_id'] == camera]))
