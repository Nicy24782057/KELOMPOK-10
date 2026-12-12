#!/usr/bin/env bash
# Terbitkan ulang sertifikat server Mosquitto dengan CA yang sama (S05-W11).
# Dipakai bila IP/hostname broker berubah, mis. ESP32 mengakses laptop lewat IP WiFi.
# Kunci server lama dipakai ulang; CA tidak berubah sehingga klien (backend, MQTTX,
# ESP32) tetap memakai ca.crt yang sama.
#
# Pemakaian (Git Bash/WSL, dari mana saja):
#   bash infra/terbitkan-sertifikat-server.sh IP [IP ...]
#   CA_DIR=~/kelompok10-mqtt-ca bash infra/terbitkan-sertifikat-server.sh 192.168.0.111 192.168.137.1
# Passphrase CA diminta secara interaktif oleh openssl, atau lewat CA_PASSIN:
#   read -rsp 'Passphrase CA: ' CA_PASS; export CA_PASS
#   CA_PASSIN=env:CA_PASS bash infra/terbitkan-sertifikat-server.sh 192.168.137.1
set -euo pipefail
cd "$(dirname "$0")/.."
CA_DIR="${CA_DIR:-$HOME/kelompok10-mqtt-ca}"
CERTS=infra/mosquitto/certs
for f in "$CA_DIR/ca.key" "$CERTS/ca.crt" "$CERTS/server.key"; do
  [ -f "$f" ] || { echo "Tidak ditemukan: $f" >&2; exit 1; }
done

# SAN = localhost + semua IP argumen; CN = IP terakhir (IP broker utama).
[ "$#" -ge 1 ] || { echo "Pemakaian: $0 IP [IP ...]  (mis. 192.168.0.111 192.168.137.1)" >&2; exit 1; }
ip_list=("$@")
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

# Git Bash (MSYS) mengubah argumen berawalan '/' menjadi path Windows, sehingga -subj
# '/C=ID/...' rusak menjadi 'D:/Git/C=ID/...'. Kecualikan hanya pola '/C=' agar path
# mktemp (/tmp/...) tetap dikonversi untuk openssl native. Diabaikan di Linux/WSL.
MSYS2_ARG_CONV_EXCL='/C=' \
  openssl req -new -key "$CERTS/server.key" -subj "/C=ID/O=Kelompok-10/CN=${ip_list[-1]}" -out "$csr"
# CA_PASSIN (opsional), mis. env:CA_PASS: openssl native di mintty sering tidak bisa
# menampilkan prompt passphrase, jadi passphrase dapat dibaca bash lalu diteruskan.
openssl x509 -req -in "$csr" -CA "$CERTS/ca.crt" -CAkey "$CA_DIR/ca.key" -CAserial "$CA_DIR/ca.srl" \
  ${CA_PASSIN:+-passin "$CA_PASSIN"} -days 365 -sha256 -extfile "$ext" -extensions server_cert -out "$baru"
openssl verify -CAfile "$CERTS/ca.crt" "$baru"

cp "$CERTS/server.crt" "$CERTS/server.crt.bak-$(date +%Y%m%d%H%M%S)"
cp "$baru" "$CERTS/server.crt"
openssl x509 -in "$CERTS/server.crt" -noout -subject -ext subjectAltName -enddate
docker compose --env-file .env -f infra/compose.yaml restart mosquitto
echo "Selesai: server.crt diperbarui dan Mosquitto dijalankan ulang."
