# -*- coding: utf-8 -*-
"""
SmartTraffic Launcher untuk Windows.
Simpan di root repo D:\\KELOMPOK-10, lalu jalankan:
    py smarttraffic_start.py

Mengikuti SOP Operasional SmartTraffic v2.0.
Parameter draft hanya untuk uji integrasi/prototipe meja, bukan operasi lalu lintas nyata.
ESP32 tetap harus dinyalakan dan tersambung Wi-Fi. Passphrase SSH, password MQTT, dan token media bila diperlukan tetap diminta
secara interaktif; kredensial tidak disimpan dalam launcher.
Mode MP4 otomatis mengaktifkan dashboard dan tunnel upload JPEG.
"""
from __future__ import annotations

import getpass
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
import webbrowser

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
CONFIG = ROOT / "data/outputs/lokal/backend-relay-rtx2050.json"
WEIGHTS = ROOT / "data/outputs/lokal/models/yolo11s-85a76fe86dd8.pt"
LOG = ROOT / "data/outputs/lokal/backend-relay-warmup.log"
MODEL_SHA256 = "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"

SSH_ALIAS = "smarttraffic-vps"
RELAY_COMMAND = (
    "cd /home/smarttraffic/KELOMPOK-10-vps "
    "&& exec python3 -u /home/smarttraffic/cctv-relay-vps.py"
)
CCTV = {
    "A": "http://127.0.0.1:1890/A/playlist.m3u8",
    "B": "http://127.0.0.1:1890/B/playlist.m3u8",
    "C": "http://127.0.0.1:1890/C/playlist.m3u8",
}
VIDEO_INPUT = ROOT / "data" / "videos" / "input"
VIDEO_FILES = {
    "A": VIDEO_INPUT / "cctv-A.mp4",
    "B": VIDEO_INPUT / "cctv-B.mp4",
    "C": VIDEO_INPUT / "cctv-C.mp4",
}
DASHBOARD_TUNNEL_PORT = 18000
DASHBOARD_REMOTE_MEDIA_ROOT = "/home/smarttraffic/KELOMPOK-10-vps/data/media"
CREATE_NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)


def say(tag, message):
    print(f"[{tag}] {message}", flush=True)


def choose_source_mode():
    print("\n[MODE SUMBER VIDEO]")
    missing = [str(path) for path in VIDEO_FILES.values() if not path.is_file()]
    if missing:
        say("INFO", "Video lokal belum lengkap; mode CCTV live dipilih sebagai default.")
        for path in missing:
            say("INFO", f"Belum ditemukan: {path}")
        default_replay = False
    else:
        default_replay = True
    jawaban = input(
        "Gunakan video rekaman lokal untuk YOLO? "
        + ("[Y/n]: " if default_replay else "[y/N]: ")
    ).strip().lower()
    if default_replay:
        replay = jawaban not in ("n", "no", "tidak")
    else:
        replay = jawaban in ("y", "yes", "ya", "iya")
    if replay:
        for fase, path in VIDEO_FILES.items():
            if not path.is_file() or path.stat().st_size <= 0:
                raise RuntimeError(f"Video CCTV {fase} tidak ditemukan/kosong: {path}")
            say("OK", f"Video lokal CCTV {fase}: {path.name}")
    else:
        say("INFO", "Mode CCTV live dipilih.")
    return replay


def ssh_exe():
    path = shutil.which("ssh")
    if not path:
        raise RuntimeError("ssh.exe tidak ditemukan. Aktifkan Windows OpenSSH Client.")
    return path


def ssh_run(remote, timeout=45):
    # stderr dan stdin tetap terhubung ke console agar passphrase SSH dapat dimasukkan.
    return subprocess.run(
        [ssh_exe(), "-o", "ConnectTimeout=15", SSH_ALIAS, remote],
        stdin=None, stdout=subprocess.PIPE, stderr=None,
        text=True, timeout=timeout, check=False,
    )


def ssh_window(args, label):
    say("INFO", f"Membuka jendela SSH: {label}")
    return subprocess.Popen(
        [ssh_exe(), *args],
        stdin=None, stdout=None, stderr=None,
        creationflags=CREATE_NEW_CONSOLE,
    )


def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def playlist_ok(url, timeout=7):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            data = response.read(65536).decode("utf-8", "replace")
            return response.status == 200 and data.lstrip().startswith("#EXTM3U")
    except Exception:
        return False


def wait_cctv(seconds=75):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        states = {phase: playlist_ok(url) for phase, url in CCTV.items()}
        if all(states.values()):
            for phase in ("A", "B", "C"):
                say("OK", f"CCTV {phase}: HTTP 200 / #EXTM3U")
            return True
        say("INFO", "Menunggu playlist CCTV A/B/C...")
        time.sleep(3)
    for phase, url in CCTV.items():
        if not playlist_ok(url, timeout=2):
            say("GAGAL", f"Playlist CCTV {phase} belum tersedia: {url}")
    return False


def remote_container_state(name):
    command = (
        f"docker inspect -f '{{{{.State.Running}}}}' {name} "
        "2>/dev/null || echo MISSING"
    )
    result = ssh_run(command)
    if result.returncode != 0:
        raise RuntimeError(f"Gagal memeriksa container {name} di VPS.")
    return result.stdout.strip().splitlines()[-1]


def ensure_container(name):
    state = remote_container_state(name)
    if state == "true":
        say("OK", f"Container {name} sudah aktif")
    elif state == "false":
        result = ssh_run(f"docker start {name}")
        if result.returncode != 0:
            raise RuntimeError(f"Gagal menjalankan container {name}.")
        say("OK", f"Container {name} berhasil dijalankan")
    else:
        raise RuntimeError(
            f"Container {name} tidak ditemukan. Periksa Docker di VPS secara manual."
        )


def check_vps(*, require_relay=True):
    print("\n[1/6] PEMERIKSAAN VPS")
    remote = (
        "printf 'BROKER='; "
        "docker inspect -f '{{.State.Running}}' kelompok10-mosquitto 2>/dev/null "
        "|| echo MISSING"
    )
    if require_relay:
        remote += (
            "; printf 'RELAY='; "
            "if ss -H -ltn 'sport = :1890' | grep -q LISTEN; "
            "then echo UP; else echo DOWN; fi"
        )
    result = ssh_run(remote)
    if result.returncode != 0:
        raise RuntimeError(
            "SSH gagal. Pastikan alias smarttraffic-vps benar, internet aktif, "
            "dan public key laptop sudah didaftarkan."
        )
    output = result.stdout.strip()
    print(output or "(tidak ada keluaran)")
    if "BROKER=MISSING" in output:
        raise RuntimeError("Container MQTT kelompok10-mosquitto tidak ditemukan/terakses.")
    if "BROKER=false" in output:
        result = ssh_run("docker start kelompok10-mosquitto")
        if result.returncode != 0:
            raise RuntimeError("MQTT broker gagal dinyalakan.")
        say("OK", "MQTT broker berhasil dinyalakan")
    elif "BROKER=true" in output:
        say("OK", "MQTT broker sudah aktif")
    else:
        raise RuntimeError("Status MQTT broker tidak dapat dipastikan.")

    if not require_relay:
        say("INFO", "Mode video lokal: CCTV relay VPS dan tunnel CCTV tidak diperlukan.")
    elif "RELAY=UP" in output:
        say("OK", "CCTV relay VPS sudah aktif")
    else:
        say("INFO", "CCTV relay mati; membuka proses relay pada jendela SSH terpisah.")
        ssh_window([SSH_ALIAS, RELAY_COMMAND], "CCTV relay VPS")


def start_cctv_tunnel():
    print("\n[2/6] TUNNEL CCTV")
    if all(playlist_ok(url, timeout=2) for url in CCTV.values()):
        say("OK", "Playlist A/B/C sudah aktif; tidak membuat tunnel duplikat.")
        return
    if port_open(1890):
        raise RuntimeError(
            "Port lokal 1890 sudah digunakan tetapi bukan playlist CCTV yang valid. "
            "Periksa proses lama; launcher tidak akan membuat tunnel kedua."
        )
    args = [
        "-N", "-o", "ExitOnForwardFailure=yes",
        "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3",
        "-L", "127.0.0.1:1890:127.0.0.1:1890", SSH_ALIAS,
    ]
    proc = ssh_window(args, "SSH tunnel CCTV 1890")
    if not wait_cctv(75):
        if proc.poll() is not None:
            raise RuntimeError("Tunnel CCTV berhenti. Periksa jendela SSH/passphrase.")
        raise RuntimeError(
            "Playlist CCTV gagal. Backend tidak dijalankan agar tidak memicu decode_failed."
        )


def ensure_dashboard():
    print("\n[3/6] DASHBOARD OTOMATIS")
    say("INFO", "Memastikan InfluxDB, Node-RED dan Django aktif di VPS.")

    ensure_container("kelompok10-influxdb")
    ensure_container("kelompok10-nodered")
    service = ssh_run(
        "if systemctl is-active --quiet smarttraffic-dashboard.service; "
        "then echo ACTIVE; else sudo systemctl start smarttraffic-dashboard.service "
        "&& echo STARTED; fi",
        timeout=60,
    )
    if service.returncode != 0:
        raise RuntimeError("Gagal memastikan smarttraffic-dashboard.service aktif.")
    say("OK", "Django dashboard aktif")

    if port_open(1880):
        say("OK", "Port lokal 1880 sudah terbuka; tunnel Node-RED tidak digandakan.")
        webbrowser.open("http://127.0.0.1:1880")
        return True

    args = [
        "-N", "-o", "ExitOnForwardFailure=yes",
        "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3",
        "-L", "127.0.0.1:1880:127.0.0.1:1880", SSH_ALIAS,
    ]
    proc = ssh_window(args, "SSH tunnel Node-RED 1880")
    for _ in range(20):
        if port_open(1880):
            say("OK", "Tunnel Node-RED aktif")
            webbrowser.open("http://127.0.0.1:1880")
            return True
        if proc.poll() is not None:
            raise RuntimeError("Tunnel Node-RED berhenti. Periksa jendela SSH.")
        time.sleep(1)
    say("PERHATIAN", "Tunnel Node-RED belum terdeteksi; backend inti tetap bisa berjalan.")
    return True


def dashboard_api_ok():
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{DASHBOARD_TUNNEL_PORT}/api/auth/saya/", timeout=8
        ) as response:
            data = json.loads(response.read(4096).decode("utf-8", "replace"))
            return response.status == 200 and isinstance(data, dict) and data.get("ok") is True
    except Exception:
        return False


class MediaTunnel:
    """Kelola hanya tunnel SSH media milik launcher, bukan proses SSH lain."""

    def __init__(self):
        self.proc = None
        self.opened_at = None
        self.failures = 0
        self.next_attempt = 0.0
        self.was_ready = False

    def _launch(self):
        args = [
            "-N", "-o", "ExitOnForwardFailure=yes",
            "-o", "ConnectTimeout=15",
            "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=6",
            "-L", f"127.0.0.1:{DASHBOARD_TUNNEL_PORT}:127.0.0.1:8000", SSH_ALIAS,
        ]
        self.proc = ssh_window(args, "SSH tunnel Django media 18000")
        self.opened_at = time.monotonic()
        self.failures = 0
        self.next_attempt = self.opened_at + 15

    def close(self):
        # Jangan menghentikan tunnel manual atau layanan lain.
        proc, self.proc = self.proc, None
        self.opened_at = None
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

    def start(self):
        print("\n[3B/6] TUNNEL UPLOAD MEDIA DJANGO")
        if port_open(DASHBOARD_TUNNEL_PORT):
            if dashboard_api_ok():
                say("OK", "Tunnel media 18000 yang sudah aktif akan digunakan.")
                self.was_ready = True
                return
            raise RuntimeError(
                "Port 18000 terpakai tetapi API Django tidak sehat. "
                "Periksa tunnel/layanan yang ada; launcher tidak akan menutupnya."
            )
        self._launch()
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("Tunnel media berhenti. Periksa SSH/passphrase.")
            if dashboard_api_ok():
                self.was_ready = True
                say("OK", "Tunnel upload media 18000 aktif dan API Django merespons.")
                return
            time.sleep(1)
        raise RuntimeError("Tunnel media belum siap. Periksa jendela SSH dan passphrase.")

    def tick(self):
        """Dipanggil berkala selama backend aktif; tidak memulai backend kedua."""
        now = time.monotonic()
        if dashboard_api_ok():
            if not self.was_ready:
                say("OK", "Koneksi upload media pulih.")
            self.was_ready = True
            self.failures = 0
            self.opened_at = None
            return

        if self.was_ready:
            say("PERHATIAN", "API upload media tidak merespons. Backend tetap aktif.")
        self.was_ready = False
        self.failures += 1
        if self.failures < 3 or now < self.next_attempt:
            return

        # Beri waktu untuk memasukkan passphrase pada jendela SSH baru.
        if (self.proc is not None and self.proc.poll() is None
                and self.opened_at is not None and now - self.opened_at < 120):
            return

        # Ganti hanya proses SSH yang dibuat sendiri jika sudah tidak sehat.
        self.close()
        if port_open(DASHBOARD_TUNNEL_PORT):
            say("PERHATIAN", "Port 18000 masih digunakan proses lain. "
                "Tidak akan dihentikan otomatis; periksa tunnel manual.")
            self.next_attempt = now + 30
            return

        say("INFO", "Mencoba menyambung ulang tunnel media 18000.")
        try:
            self._launch()
        except OSError as exc:
            say("PERHATIAN", f"Gagal membuka SSH media: {exc}")
            self.next_attempt = now + 30


def prepare_env(*, video_mode=False, upload_media=False):
    print("\n[4/6] PEMERIKSAAN FILE, MODEL, CUDA, DAN MQTT")
    for label, path in (
        ("Python .venv", PYTHON),
        ("Konfigurasi", CONFIG),
        ("Model YOLO", WEIGHTS),
    ):
        if not path.is_file():
            raise RuntimeError(f"{label} tidak ditemukan: {path}")
        say("OK", f"{label} ditemukan")

    digest = hashlib.sha256(WEIGHTS.read_bytes()).hexdigest()
    if digest.lower() != MODEL_SHA256.lower():
        raise RuntimeError(
            "SHA256 model YOLO tidak cocok dengan SOP. "
            f"Expected {MODEL_SHA256}, didapat {digest}."
        )
    say("OK", "SHA256 model YOLO cocok")

    cert = subprocess.run(
        [str(PYTHON), "-c", "import certifi; print(certifi.where())"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if cert.returncode != 0 or not cert.stdout.strip():
        raise RuntimeError("certifi tidak tersedia di .venv.")
    ca_file = cert.stdout.strip().splitlines()[-1]
    if not Path(ca_file).is_file():
        raise RuntimeError(f"CA certifi tidak ditemukan: {ca_file}")
    say("OK", "CA certifi tersedia")

    gpu = subprocess.run(
        [
            str(PYTHON), "-c",
            "import torch; print('CUDA_AVAILABLE='+str(torch.cuda.is_available())); "
            "print('TORCH_CUDA='+str(torch.version.cuda)); "
            "print('GPU='+(torch.cuda.get_device_name(0) "
            "if torch.cuda.is_available() else 'TIDAK TERDETEKSI'))",
        ],
        cwd=ROOT, capture_output=True, text=True,
    )
    if gpu.returncode != 0:
        raise RuntimeError("Pemeriksaan PyTorch gagal:\n" + gpu.stderr[-1200:])
    print(gpu.stdout.strip())
    if "CUDA_AVAILABLE=True" not in gpu.stdout:
        say("PERHATIAN", "CUDA tidak tersedia; YOLO mungkin berjalan tanpa GPU.")
        if input("Tetap lanjut? [y/N]: ").strip().lower() not in ("y", "yes", "ya"):
            raise RuntimeError("Startup dibatalkan karena CUDA tidak tersedia.")

    try:
        password = subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                r'$s = Get-Content "$env:LOCALAPPDATA\SmartTraffic\mqtt-password.txt" -ErrorAction Stop | ConvertTo-SecureString; [System.Net.NetworkCredential]::new("", $s).Password'
            ],
            text=True,
            stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        password = ""

    if password:
        say("OK", "Password MQTT dibaca otomatis.")
    else:
        password = getpass.getpass("Masukkan password MQTT kelompok10: ")
    if not password:
        raise RuntimeError("Password MQTT kosong.")

    env = os.environ.copy()
    if video_mode:
        sumber = {fase: str(path.resolve()) for fase, path in VIDEO_FILES.items()}
        say("OK", "Mode replay ringan: loop MP4, snapshot 5 detik, tanpa rekaman anotasi.")
        env.update({
            "CCTV_A_SOURCE": sumber["A"],
            "CCTV_B_SOURCE": sumber["B"],
            "CCTV_C_SOURCE": sumber["C"],
            "SMARTTRAFFIC_VIDEO_MODE": "1",
            "DASHBOARD_MEDIA_ROOT": str(ROOT / "data/outputs/lokal/replay-runtime/media"),
        })
    else:
        sumber = CCTV
        env.update({
            "CCTV_A_SOURCE": sumber["A"],
            "CCTV_B_SOURCE": sumber["B"],
            "CCTV_C_SOURCE": sumber["C"],
            "SMARTTRAFFIC_VIDEO_MODE": "0",
            "OPENCV_FFMPEG_CAPTURE_OPTIONS":
                "live_start_index;-1|analyzeduration;1000000|probesize;131072",
            "OPENCV_FFMPEG_THREADS": "2",
        })

    env.update({
        "YOLO_WEIGHTS": str(WEIGHTS),
        "YOLO_WEIGHTS_SHA256": MODEL_SHA256,
        "MQTT_HOST": "mqtt.smarttrafficiot.my.id",
        "MQTT_TLS_PORT": "8883",
        "MQTT_USERNAME": "kelompok10",
        "MQTT_CA_FILE": ca_file,
        "MQTT_PASSWORD": password,
    })
    env.pop("SMARTTRAFFIC_MEDIA_UPLOAD_URL", None)
    env.pop("SMARTTRAFFIC_MEDIA_UPLOAD_TOKEN", None)
    if video_mode and upload_media:
        try:
            token = subprocess.check_output(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    r'$s = Get-Content "$env:LOCALAPPDATA\SmartTraffic\media-token.txt" -ErrorAction Stop | ConvertTo-SecureString; [System.Net.NetworkCredential]::new("", $s).Password'
                ],
                text=True,
                stderr=subprocess.DEVNULL
            ).strip()
        except (OSError, subprocess.CalledProcessError):
            token = ""

        if token:
            say("OK", "Token upload dibaca otomatis.")
        else:
            token = getpass.getpass("Masukkan token upload dashboard: ")
        if not token:
            raise RuntimeError("Token upload dashboard kosong. Startup dibatalkan.")
        env["SMARTTRAFFIC_MEDIA_UPLOAD_URL"] = f"http://127.0.0.1:{DASHBOARD_TUNNEL_PORT}/api/internal/media"
        env["SMARTTRAFFIC_MEDIA_UPLOAD_TOKEN"] = token
        say("OK", "Sinkronisasi snapshot dan JPEG YOLO terbaru; tanpa upload MP4.")
    return env


def backend_already_running():
    ps = shutil.which("powershell.exe") or shutil.which("powershell")
    if not ps:
        return False
    command = (
        "$p=Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" "
        "| Where-Object {$_.CommandLine -match 'backend\\.kendali'}; "
        "if($p){$p | Select-Object ProcessId,CommandLine | Format-Table -Wrap; exit 9}"
    )
    result = subprocess.run([ps, "-NoProfile", "-Command", command],
                            capture_output=True, text=True)
    if result.returncode == 9:
        print(result.stdout)
        return True
    return False


def run_backend(env, media_tunnel=None):
    print("\n[5/6] CEK BACKEND GANDA")
    if backend_already_running():
        raise RuntimeError(
            "backend.kendali sudah berjalan. Hentikan/cek terminal backend lama "
            "sebelum menjalankan launcher."
        )
    say("OK", "Tidak ditemukan backend kendali lain")

    LOG.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(PYTHON), "-u", "-m", "backend.kendali",
        "--konfigurasi", str(CONFIG.relative_to(ROOT)),
        "--izinkan-parameter-draft", "--verbose",
        "--log-file", str(LOG.relative_to(ROOT)),
    ]

    print("\n[6/6] BACKEND SMARTTRAFFIC DIMULAI")
    print("Biarkan jendela ini terbuka.")
    print("Target: ACK accepted=True lalu green_started mode=adaptive dengan plan_id sama.")
    print("Hentikan backend dengan Ctrl+C.")
    print("PERINGATAN: parameter draft hanya untuk uji integrasi prototipe meja.\n")
    if media_tunnel is None:
        return subprocess.call(command, cwd=ROOT, env=env)

    # Periksa ulang setelah persiapan model/CUDA dan kredensial selesai.
    for attempt in range(3):
        if dashboard_api_ok():
            break
        say("INFO", f"Memeriksa ulang API media ({attempt + 1}/3).")
        time.sleep(2)
    else:
        say("PERHATIAN", "Tunnel media belum sehat. Memulihkan koneksi otomatis.")

        media_tunnel.close()
        time.sleep(2)
        media_tunnel.start()

        if not dashboard_api_ok():
            raise RuntimeError(
                "Pemulihan tunnel gagal: API Django belum merespons."
            )

        say("OK", "Tunnel media berhasil dipulihkan.")

    if backend_already_running():
        raise RuntimeError("Backend kendali lain sudah aktif.")
    backend = subprocess.Popen(command, cwd=ROOT, env=env)
    try:
        while True:
            try:
                return backend.wait(timeout=5)
            except subprocess.TimeoutExpired:
                media_tunnel.tick()
    finally:
        if backend.poll() is None:
            # Ctrl+C diteruskan oleh console ke backend; beri waktu untuk shutdown.
            try:
                backend.wait(timeout=5)
            except subprocess.TimeoutExpired:
                backend.terminate()
                try:
                    backend.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    backend.kill()
                    backend.wait(timeout=5)


def main():
    if os.name != "nt":
        say("GAGAL", "Launcher ini dirancang untuk Windows.")
        return 2

    print("=" * 68)
    print("             SMARTTRAFFIC ONE-CLICK LAUNCHER")
    print("=" * 68)
    print(f"Repo: {ROOT}")
    print("Pastikan ESP32 menyala dan tersambung Wi-Fi.")
    print("Passphrase SSH, password MQTT, dan token upload (jika dipakai) diminta; tidak disimpan.")
    print("Jangan jalankan jika backend kendali sudah aktif di terminal lain.")

    if input("\nMulai startup SmartTraffic? [Y/n]: ").strip().lower() in ("n", "no", "tidak"):
        return 0

    media_tunnel = None
    try:
        if backend_already_running():
            raise RuntimeError("Backend kendali sudah berjalan. Hentikan terminal backend lama dahulu.")
        video_mode = choose_source_mode()
        check_vps(require_relay=not video_mode)
        if not video_mode:
            start_cctv_tunnel()
        ensure_dashboard()
        if video_mode:
            media_tunnel = MediaTunnel()
            media_tunnel.start()
        env = prepare_env(video_mode=video_mode, upload_media=video_mode)
        return run_backend(env, media_tunnel)
    except KeyboardInterrupt:
        say("INFO", "Dihentikan oleh pengguna.")
        return 130
    except subprocess.TimeoutExpired as exc:
        say("GAGAL", f"Perintah timeout: {exc}")
        return 1
    except Exception as exc:
        say("GAGAL", str(exc))
        print("\nPerbaiki komponen tersebut, lalu jalankan launcher lagi.")
        return 1
    finally:
        if media_tunnel is not None:
            media_tunnel.close()
        print(
            "\nCatatan: tunnel media yang dibuat launcher dihentikan otomatis. "
            "Jendela SSH relay/Node-RED dan tunnel manual dapat ditutup setelah backend berhenti."
        )


if __name__ == "__main__":
    raise SystemExit(main())
