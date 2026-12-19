import runpy
from pathlib import Path
from collections import Counter
from http.server import ThreadingHTTPServer

mod = runpy.run_path(
    str(Path.home() / "s05-uji-cctv-relay.py")
)

base = "https://cctvjss.jogjakota.go.id/atcs/"

sources = {
    "A": base + "ATCS_Lampu_Merah_JlMentriSupeno2.stream/playlist.m3u8",
    "B": base + "ATCS_Lampu_Merah_Pingit1.stream/playlist.m3u8",
    "C": base + "ATCS_Lampu_Merah_SugengJeroni1.stream/playlist.m3u8"
}

transport = {phase: Counter() for phase in sources}

handler = mod["relay_handler"](
    sources,
    Path("/etc/ssl/certs/ca-certificates.crt"),
    transport
)

with ThreadingHTTPServer(("127.0.0.1", 1890), handler) as server:
    print("===== SMARTTRAFFIC CCTV RELAY =====", flush=True)
    print("Relay aktif: 127.0.0.1:1890", flush=True)
    print("CCTV A, B, C siap menerima permintaan", flush=True)
    server.serve_forever()
