// Salin menjadi rahasia.h (di folder yang sama) lalu isi. rahasia.h tidak di-commit.
// Tanpa rahasia.h firmware tetap dapat di-compile dan berjalan statis lokal.
#pragma once

// WiFi 2.4 GHz yang sama dengan host broker.
#define WIFI_SSID "ISI_NAMA_WIFI"
#define WIFI_PASSWORD "ISI_PASSWORD_WIFI"

// Broker Mosquitto (TLS 8883). Host harus tercantum di SAN sertifikat server;
// terbitkan ulang dengan: bash infra/terbitkan-sertifikat-server.sh <IP_HOST>
#define MQTT_URI "mqtts://192.168.0.111:8883"

// Opsional, hanya bila sertifikat belum memuat IP host: periksa sertifikat
// terhadap nama lain yang ada di SAN (mis. "localhost"). Rantai CA tetap diverifikasi.
// #define MQTT_TLS_COMMON_NAME "localhost"

// Akun ESP32 pada infra/mosquitto/config/passwordfile.
#define MQTT_USERNAME "esp32_client"
#define MQTT_PASSWORD "ISI_PASSWORD_MQTT"

// Isi infra/mosquitto/certs/ca.crt (CA publik, bukan kunci privat).
static const char MQTT_CA_PEM[] = R"PEM(
-----BEGIN CERTIFICATE-----
...
-----END CERTIFICATE-----
)PEM";
