"""Penghitungan kendaraan pada frame asli menggunakan titik tengah sisi bawah."""

from math import isclose, isfinite


KELAS_KENDARAAN = ("car", "motorcycle", "bus", "truck")


def alasan_geometri_tidak_sah(panjang_m, lajur):
    """Pastikan panjang area dan jumlah lajur merupakan bilangan positif."""
    if type(panjang_m) not in (int, float) or not isfinite(panjang_m) or panjang_m <= 0:
        return "panjang_roi_tidak_sah"
    if type(lajur) is not int or lajur <= 0:
        return "jumlah_lajur_tidak_sah"
    return None


def _cross(a, b, point):
    return (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])


def _pada_segmen(a, b, point):
    return (
        isclose(_cross(a, b, point), 0, abs_tol=1e-7)
        and min(a[0], b[0]) <= point[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= point[1] <= max(a[1], b[1])
    )


def _berpotongan(a, b, c, d):
    ab_c, ab_d = _cross(a, b, c), _cross(a, b, d)
    cd_a, cd_b = _cross(c, d, a), _cross(c, d, b)
    return (
        (ab_c * ab_d < 0 and cd_a * cd_b < 0)
        or _pada_segmen(a, b, c)
        or _pada_segmen(a, b, d)
        or _pada_segmen(c, d, a)
        or _pada_segmen(c, d, b)
    )


def validasi_roi(roi, ukuran):
    """Periksa poligon sederhana, berluas positif, dan berada di dalam frame."""
    width, height = ukuran
    if len(roi) < 3 or any(
        len(p) != 2
        or not all(type(v) in (int, float) and isfinite(v) for v in p)
        or not (0 <= p[0] < width and 0 <= p[1] < height)
        for p in roi
    ):
        raise ValueError("Koordinat ROI berada di luar frame atau tidak lengkap.")
    if len({tuple(p) for p in roi}) != len(roi):
        raise ValueError("ROI memiliki titik berulang.")
    edges = list(zip(roi, roi[1:] + roi[:1]))
    area = sum(a[0] * b[1] - a[1] * b[0] for a, b in edges)
    if isclose(area, 0, abs_tol=1e-7):
        raise ValueError("ROI memiliki luas nol.")
    for index, (a, b) in enumerate(edges):
        for other in range(index + 2, len(edges)):
            if index == 0 and other == len(edges) - 1:
                continue
            c, d = edges[other]
            if _berpotongan(a, b, c, d):
                raise ValueError("Sisi ROI saling berpotongan.")


def titik_dalam_roi(point, roi):
    x, y = point
    inside = False
    for a, b in zip(roi, roi[1:] + roi[:1]):
        if _pada_segmen(a, b, point):
            return True
        if (a[1] > y) != (b[1] > y):
            crossing = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x < crossing:
                inside = not inside
    return inside


def hitung_roi(detections, roi):
    counts = dict.fromkeys(KELAS_KENDARAAN, 0)
    inspected = []
    for item in detections:
        label = item["class_name"]
        if label not in counts:
            continue
        x1, y1, x2, y2 = item["bbox_xyxy"]
        if not all(isfinite(v) for v in (x1, y1, x2, y2)) or not (x1 < x2 and y1 < y2):
            raise ValueError("Bounding box deteksi tidak sah.")
        point = ((x1 + x2) / 2, y2)
        counted = titik_dalam_roi(point, roi)
        counts[label] += int(counted)
        inspected.append(dict(item, bottom_center=point, counted=counted))
    return counts, inspected
