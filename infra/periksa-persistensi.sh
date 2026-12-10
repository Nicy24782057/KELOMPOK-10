#!/usr/bin/env bash
# Pemeriksaan persistensi layanan (S05-W11-T04).
# Menulis titik penanda ke InfluxDB, menjalankan "compose down" (tanpa -v) lalu
# "up -d" dan "restart influxdb", kemudian membaca ulang penanda serta
# memeriksa flows.json Node-RED tidak berubah. Jalankan dari mana saja:
#   bash infra/periksa-persistensi.sh
# Titik penanda memakai measurement uji_persistensi, terpisah dari traffic_events.
set -u
# Git Bash (Windows) tidak boleh mengubah path di dalam kontainer seperti /data.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
C="docker compose --env-file .env -f infra/compose.yaml"
ts() { date '+%Y-%m-%dT%H:%M:%S%:z'; }
log() { echo "[$(ts)] $*"; }
wait_healthy() {
  for i in $(seq 1 60); do
    s=$(docker inspect -f '{{.State.Health.Status}}' "$1" 2>/dev/null)
    [ "$s" = healthy ] && { log "$1 healthy setelah $((i*2)) detik"; return 0; }
    sleep 2
  done; log "$1 TIDAK healthy (status=$s)"; return 1
}
q() { docker exec kelompok10-influxdb influx query "from(bucket:\"traffic\") |> range(start: 0) |> filter(fn:(r)=> r._measurement==\"uji_persistensi\" and r.uji_id==\"$UJI\") |> keep(columns:[\"_time\",\"uji_id\",\"tahap\",\"_field\",\"_value\"])" 2>&1; }
UJI="w11t04-$(date +%Y%m%d%H%M%S)"
log "uji_id=$UJI"
log "Docker: $(docker version --format '{{.Server.Version}}'); $(docker compose version)"
$C config --quiet && log "compose config --quiet: OK"
$C up -d 2>&1 | sed 's/^/  /'
wait_healthy kelompok10-influxdb || exit 1
NR_SHA0=$(docker exec kelompok10-nodered sha256sum /data/flows.json | cut -c1-16)
[ -n "$NR_SHA0" ] || { log "flows.json Node-RED tidak terbaca"; exit 1; }
log "Node-RED /data/flows.json sha256 (16 awal) sebelum: $NR_SHA0"
docker exec kelompok10-influxdb influx write -b traffic -p s \
  "uji_persistensi,uji_id=$UJI,tahap=sebelum_down nilai=1i $(date +%s)" && log "titik penanda ditulis"
log "Baca sebelum down:"; q | sed 's/^/  /'
log "== docker compose down (tanpa -v) =="
$C down 2>&1 | sed 's/^/  /'
log "Volume setelah down:"; docker volume ls --format '{{.Name}}' | grep '^kelompok-10_' | sed 's/^/  /'
log "== docker compose up -d =="
$C up -d 2>&1 | sed 's/^/  /'
wait_healthy kelompok10-influxdb || exit 1
wait_healthy kelompok10-nodered
log "Baca setelah up:"; OUT=$(q); echo "$OUT" | sed 's/^/  /'
NR_SHA1=$(docker exec kelompok10-nodered sha256sum /data/flows.json | cut -c1-16)
log "Node-RED /data/flows.json sha256 (16 awal) sesudah: $NR_SHA1"
log "== docker compose restart influxdb =="
$C restart influxdb 2>&1 | sed 's/^/  /'
wait_healthy kelompok10-influxdb || exit 1
OUT2=$(q)
echo "$OUT" | grep -q "$UJI" && R1=LULUS || R1=GAGAL
echo "$OUT2" | grep -q "$UJI" && R2=LULUS || R2=GAGAL
[ -n "$NR_SHA1" ] && [ "$NR_SHA0" = "$NR_SHA1" ] && R3=LULUS || R3=GAGAL
log "HASIL: influx setelah down/up=$R1; influx setelah restart=$R2; flows Node-RED tetap=$R3"
$C ps 2>&1 | sed 's/^/  /'
