"""S04/W06: tandai ROI poligon pada satu frame asli, lalu simpan untuk review."""

import argparse
import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
BASE = "https://cctvjss.jogjakota.go.id/atcs/"
CAMERAS = {
    "A": {
        "location": "Simpang APPI 2, Jl. Menteri Supeno",
        "stream": BASE + "ATCS_Lampu_Merah_JlMentriSupeno2.stream/chunklist_w1806892166.m3u8",
        "length_m": 30, "lanes": 1,
        "front_boundary": "Batas depan zebra cross", "rear_boundary": "Gang",
    },
    "B": {
        "location": "Prapatan Pingit, Yogyakarta",
        "stream": BASE + "ATCS_Lampu_Merah_Pingit1.stream/chunklist_w2080237356.m3u8",
        "length_m": 36, "lanes": 2,
        "front_boundary": "Zebra Cross", "rear_boundary": "Dealer Yamaha",
    },
    "C": {
        "location": "Simpang Sugeng Jeroni (Bugisan) 1",
        "stream": BASE + "ATCS_Lampu_Merah_SugengJeroni1.stream/chunklist_w1559672471.m3u8",
        "length_m": 30, "lanes": 2,
        "front_boundary": "Zebra cross", "rear_boundary": "Trotoar merah",
    },
}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def load_frame(phase, image_path=None, source=None):
    """Ambil satu frame BGR; waktu penerimaan bukan timestamp sumber CCTV."""
    received_ts = None
    if image_path is not None:
        path = Path(image_path).expanduser()
        frame = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
        kind, reference = "image", str(path)
    else:
        reference = source or CAMERAS[phase]["stream"]
        if not reference.startswith(("https://", "http://")):
            raise ValueError("Sumber stream harus berupa URL http atau https")
        capture = cv2.VideoCapture(reference, cv2.CAP_FFMPEG, [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000,
        ])
        try:
            if not capture.isOpened():
                raise ValueError("Stream gagal dibuka. Periksa koneksi dan tautan m3u8 terbaru.")
            ok, frame = capture.read()
            received_ts = utc_now()
            if not ok:
                raise ValueError("Stream terbuka tetapi frame gagal dibaca")
        finally:
            capture.release()
        kind = "stream"
    if frame is None or frame.size == 0 or frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError("Sumber tidak menghasilkan gambar BGR yang dapat dibaca")
    return frame, {
        "input_kind": kind, "source_reference": reference,
        "frame_source_ts": None, "frame_received_ts": received_ts,
        "frame_loaded_ts": utc_now(),
    }


def display_to_original(x, y, display_size, original_size):
    dw, dh = display_size
    width, height = original_size
    if not (0 <= x < dw and 0 <= y < dh):
        return None
    return [round(x * (width - 1) / max(1, dw - 1)),
            round(y * (height - 1) / max(1, dh - 1))]


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(a, b, c, d):
    def on_segment(p, q, r):
        return (cross(p, q, r) == 0
                and min(p[0], q[0]) <= r[0] <= max(p[0], q[0])
                and min(p[1], q[1]) <= r[1] <= max(p[1], q[1]))

    ac, ad, ca, cb = cross(a, b, c), cross(a, b, d), cross(c, d, a), cross(c, d, b)
    return ((ac * ad < 0 and ca * cb < 0)
            or on_segment(a, b, c) or on_segment(a, b, d)
            or on_segment(c, d, a) or on_segment(c, d, b))


def validate_polygon(points, width, height):
    if len(points) < 3:
        raise ValueError("Minimal tiga titik; umumnya empat sudut area jalan")
    for p in points:
        if (len(p) != 2 or any(type(v) is not int for v in p)
                or not (0 <= p[0] < width and 0 <= p[1] < height)):
            raise ValueError("Koordinat harus integer dan berada di dalam frame asli")
    if len({tuple(p) for p in points}) != len(points):
        raise ValueError("Ada titik berulang. Jangan klik ulang titik pertama.")
    n = len(points)
    area_twice = sum(points[i][0] * points[(i + 1) % n][1]
                     - points[(i + 1) % n][0] * points[i][1] for i in range(n))
    if area_twice == 0:
        raise ValueError("ROI tidak mempunyai luas")
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            if segments_intersect(points[i], points[(i + 1) % n],
                                  points[j], points[(j + 1) % n]):
                raise ValueError("Sisi ROI berpotongan. Klik sudut mengikuti keliling area.")


def draw_roi(frame, points):
    result = frame.copy()
    if len(points) >= 3:
        overlay = frame.copy()
        cv2.fillPoly(overlay, [np.array(points, np.int32)], (0, 255, 255))
        result = cv2.addWeighted(overlay, 0.20, result, 0.80, 0)
    if len(points) >= 2:
        cv2.polylines(result, [np.array(points, np.int32)], len(points) >= 3,
                      (0, 255, 255), 2, cv2.LINE_AA)
    for index, point in enumerate(points, 1):
        p = tuple(point)
        cv2.circle(result, p, 5, (0, 0, 255), -1)
        cv2.putText(result, str(index), (p[0] + 7, max(18, p[1] - 7)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 255), 2, cv2.LINE_AA)
    return result


def select_polygon(frame, phase):
    height, width = frame.shape[:2]
    scale = min(1.0, 1100 / width, 600 / height)
    display_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    points = []
    message = "Klik sudut berurutan mengikuti keliling ROI. S untuk simpan."
    window = f"ROI {phase} - {CAMERAS[phase]['location']}"

    def mouse(event, x, y, flags, param):
        point = display_to_original(x, y, display_size, (width, height))
        if point is None:
            return
        if event == cv2.EVENT_LBUTTONDOWN:
            points.append(point)
        elif event == cv2.EVENT_RBUTTONDOWN and points:
            points.pop()

    try:
        cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(window, mouse)
        while True:
            preview = cv2.resize(draw_roi(frame, points), display_size,
                                 interpolation=cv2.INTER_AREA)
            canvas = cv2.copyMakeBorder(preview, 0, 84, 0, 0,
                                        cv2.BORDER_CONSTANT, value=(30, 30, 30))
            lines = ["Klik kiri: tambah | Klik kanan/U: urungkan | R: ulang | S: simpan | Q/Esc: batal",
                     f"Frame asli: {width} x {height} | Titik: {len(points)}", message]
            for row, line in enumerate(lines):
                cv2.putText(canvas, line, (8, display_size[1] + 22 + row * 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.43, (255, 255, 255), 1)
            cv2.imshow(window, canvas)
            key = cv2.waitKey(20) & 0xFF
            if key in (27, ord("q"), ord("Q")):
                return None
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                return None
            if key in (ord("u"), ord("U"), 8) and points:
                points.pop()
            elif key in (ord("r"), ord("R")):
                points.clear()
            elif key in (ord("s"), ord("S")):
                try:
                    validate_polygon(points, width, height)
                    return [p.copy() for p in points]
                except ValueError as error:
                    message = str(error)
    finally:
        try:
            cv2.destroyWindow(window)
        except cv2.error:
            pass


def png_bytes(frame):
    ok, data = cv2.imencode(".png", frame)
    if not ok:
        raise ValueError("Gagal mengenkode gambar PNG")
    return data.tobytes()


def save_result(frame, points, phase, frame_metadata, output_root):
    height, width = frame.shape[:2]
    validate_polygon(points, width, height)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    version = f"roi-{phase}-{stamp}-{uuid.uuid4().hex[:8]}"
    target = Path(output_root) / version
    original = png_bytes(frame)
    marked = png_bytes(draw_roi(frame, points))
    camera = CAMERAS[phase]
    result = {
        "schema_version": "1.0", "status": "draft_waiting_review",
        "camera_id": f"cctv-{phase}", "phase": phase, "location": camera["location"],
        "roi_version": version, "coordinate_space": "original_frame_pixels",
        "expected_size": [width, height], "roi": points,
        "length_m": camera["length_m"], "lanes": camera["lanes"],
        "front_boundary": camera["front_boundary"], "rear_boundary": camera["rear_boundary"],
        "geometry_basis": "lembar_pengamatan_tim", "geometry_verified": False,
        "frame_metadata": frame_metadata, "selected_at": utc_now(),
        "original_image": "frame-asli.png", "annotated_image": "roi.png",
        "original_sha256": hashlib.sha256(original).hexdigest(),
    }
    target.mkdir(parents=True, exist_ok=False)
    try:
        (target / "frame-asli.png").write_bytes(original)
        (target / "roi.png").write_bytes(marked)
        (target / "roi.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)
                                        + "\n", encoding="utf-8")
    except OSError:
        print(f"Penyimpanan belum lengkap. Periksa folder: {target}")
        raise
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", required=True, choices=CAMERAS)
    input_group = parser.add_mutually_exclusive_group()
    input_group.add_argument("--image", type=Path, help="Frame asli yang sudah tersimpan")
    input_group.add_argument("--source", help="Tautan m3u8 pengganti jika tautan awal berubah")
    parser.add_argument("--output", type=Path, default=ROOT / "evidence/S04/roi")
    args = parser.parse_args()
    try:
        print(f"Membuka {args.camera}: {CAMERAS[args.camera]['location']} ...", flush=True)
        frame, metadata = load_frame(args.camera, args.image, args.source)
        print("Tandai area yang sama dengan hitungan manual. Frame sudah dibekukan.")
        points = select_polygon(frame, args.camera)
        if points is None:
            print("Dibatalkan; hasil ROI tidak disimpan.")
            return 0
        target = save_result(frame, points, args.camera, metadata, args.output)
        print(f"Tersimpan: {target.resolve()}")
        print("Kirim frame-asli.png, roi.png, dan roi.json dari folder tersebut untuk diperiksa.")
        return 0
    except (OSError, ValueError, cv2.error) as error:
        print(f"Gagal: {error}")
        print("Jalankan di desktop dengan opencv-python yang mendukung jendela GUI.")
        return 1
    except KeyboardInterrupt:
        print("Dibatalkan.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
