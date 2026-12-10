#!/usr/bin/env bash
# Terbitkan ulang sertifikat server Mosquitto dengan CA yang sama (S05-W11).
# Dipakai bila IP/hostname broker berubah, mis. ESP32 mengakses laptop lewat IP WiFi.
# Kunci server lama dipakai ulang; CA tidak berubah sehingga klien (backend, MQTTX,
# ESP32) tetap memakai ca.crt yang sama.
#
# Pemakaian (Git Bash/WSL, dari mana saja):
#   bash infra/terbitkan-sertifikat-server.sh [IP_TAMBAHAN ...]
#   CA_DIR=~/kelompok10-mqtt-ca bash infra/terbitkan-sertifikat-server.sh 192.168.0.111
# Passphrase CA diminta secara interaktif oleh openssl.
set -euo pipefail
cd "$(dirname "$0")/.."
CA_DIR="${CA_DIR:-$HOME/kelompok10-mqtt-ca}"
CERTS=infra/mosquitto/certs
for f in "$CA_DIR/ca.key" "$CERTS/ca.crt" "$CERTS/server.key"; do
  [ -f "$f" ] || { echo "Tidak ditemukan: $f" >&2; exit 1; }
done

ip_list=("192.168.1.11" "$@")
ext=$(mktemp); csr=$(mktemp); baru=$(mktemp)
trap 'rm -f "$ext" "$csr" "$baru"' EXIT
{
  echo "[server_cert]"
  echo "basicConstraints=critical,CA:FALSE"
  echo "keyUsage=critical,digitalSignature,keyEncipherment"
  echo "extendedKeyUsage=serverAuth"
  echo "subjectKeyIdentifier=hash"
  echo "authorityKeyIdentifier=keyid,issuer"
  echo "subjectAltName=@alt_names"
  echo "[alt_names]"
  echo "DNS.1=localhost"
  i=1; declare -A seen=()
  for ip in "${ip_list[@]}"; do
    [ -n "${seen[$ip]:-}" ] && continue; seen[$ip]=1
    echo "IP.$i=$ip"; i=$((i+1))
  done
} > "$ext"

openssl req -new -key "$CERTS/server.key" -subj "/C=ID/O=Kelompok-10/CN=${ip_list[-1]}" -out "$csr"
openssl x509 -req -in "$csr" -CA "$CERTS/ca.crt" -CAkey "$CA_DIR/ca.key" -CAserial "$CA_DIR/ca.srl" \
  -days 365 -sha256 -extfile "$ext" -extensions server_cert -out "$baru"
openssl verify -CAfile "$CERTS/ca.crt" "$baru"

cp "$CERTS/server.crt" "$CERTS/server.crt.bak-$(date +%Y%m%d%H%M%S)"
cp "$baru" "$CERTS/server.crt"
openssl x509 -in "$CERTS/server.crt" -noout -subject -ext subjectAltName -enddate
docker compose --env-file .env -f infra/compose.yaml restart mosquitto
echo "Selesai: server.crt diperbarui dan Mosquitto dijalankan ulang."
