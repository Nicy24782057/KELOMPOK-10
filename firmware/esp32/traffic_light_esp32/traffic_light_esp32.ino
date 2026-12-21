#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <ArduinoJson.h>
#include <esp_timer.h>
#include <esp_random.h>
#include <sys/time.h>
#include <time.h>

#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>

// =====================================
// JARINGAN
// =====================================

#if __has_include("rahasia.h")
#include "rahasia.h"
#define JARINGAN_AKTIF 1
#include <WiFi.h>
#include <mqtt_client.h>
#else
#define JARINGAN_AKTIF 0
#warning "rahasia.h tidak ada: firmware berjalan statis lokal."
#endif

// =====================================
// IDENTITAS & VERSI KONFIGURASI
// =====================================

constexpr char CONTROLLER_ID[] = "esp32-01";

constexpr char LOCAL_STATIC_CONFIG_VERSION[] =
    "s05-replay-draft-v4";

constexpr char CONTROL_CONFIG_VERSION[] =
    "s05-replay-draft-v4";

constexpr char TOPIC_TRIGGER[] = "traffic/esp32-01/trigger";
constexpr char TOPIC_PLAN[] = "traffic/esp32-01/plan";
constexpr char TOPIC_ACK[] = "traffic/esp32-01/ack";
constexpr char TOPIC_STATUS[] = "traffic/esp32-01/status";

// =====================================
// KONFIGURASI GPIO & DURASI STATIS
// =====================================

struct Phase {
  char name;
  uint8_t red;
  uint8_t yellow;
  uint8_t green;
  int64_t staticGreenDuration;
  const char *parameterVersion;
};

constexpr int64_t SECOND = 1000000;

constexpr int64_t GREEN_MIN_DURATION = 5 * SECOND;
constexpr int64_t GREEN_MAX_DURATION = 40 * SECOND;

// Urutan GPIO: MERAH, KUNING, HIJAU
constexpr Phase phases[] = {
  {'A', 17, 18, 19, 30 * SECOND,
   "s05-replay-draft-v4-A"},

  {'B', 21, 22, 23, 30 * SECOND,
   "s05-replay-draft-v4-B"},

  {'C', 25, 26, 27, 30 * SECOND,
   "s05-replay-draft-v4-C"}
};

constexpr size_t PHASE_COUNT = 3;

// Kuning setelah hijau
constexpr int64_t YELLOW_DURATION = 3 * SECOND;

// Semua lampu merah
constexpr int64_t ALL_RED_DURATION = 1 * SECOND;

// Kuning sebelum hijau
constexpr int64_t PRE_GREEN_DURATION = 3 * SECOND;

// Trigger YOLO ketika hijau tersisa 1 detik
constexpr int64_t TRIGGER_REMAINING = 5 * SECOND;
constexpr int64_t RESPONSE_TARGET_MS = 3000;

// OLED I2C
constexpr int OLED_SDA = 32;
constexpr int OLED_SCL = 33;

// =====================================
// STATE
// =====================================

enum Stage {
  ALL_RED,
  GREEN,
  YELLOW,
  PRE_GREEN
};

struct Candidate {
  bool valid;
  uint32_t turnId;
  char phase;
  char planId[64];
  char measurementId[64];
  char category[12];
  char configVersion[64];
  char parameterVersion[64];
  int greenS;
  int greenProposedS;
  int vehicleCount;
  float densityK;
  int64_t ackResponseMs;
  int64_t ackReceivedMs;
};

struct OledFrame {
  Stage stage;
  char phase;
  uint32_t remaining;
  bool adaptive;
  bool hasData;
  int vehicleCount;
  float densityK;
  char category[12];
  bool wifiOk;
  bool mqttOk;
};

size_t currentPhase = 0;
Stage currentStage = ALL_RED;
int64_t deadline = 0;
uint32_t appliedGreenSeconds = 0;

uint32_t turnId = 0;

Candidate running = {};
Candidate pending = {};

bool turnLocked = true;
bool triggerSent = false;

int64_t triggerSentMs = -1;

char sessionId[24];

QueueHandle_t oledQueue = nullptr;

uint32_t lastRemaining = UINT32_MAX;

volatile bool wifiConnected = false;
volatile bool mqttConnected = false;

// =====================================
// UTILITAS WAKTU DAN JSON
// =====================================

int64_t monoMs() {
  return esp_timer_get_time() / 1000;
}

char phaseAfter(size_t index) {
  return phases[(index + 1) % PHASE_COUNT].name;
}

void setEventTs(JsonDocument &doc) {
  struct timeval tv;
  gettimeofday(&tv, nullptr);

  if (tv.tv_sec < 1700000000) {
    doc["event_ts"] = nullptr;
    return;
  }

  struct tm utc;
  gmtime_r(&tv.tv_sec, &utc);

  char buf[32];

  size_t n = strftime(
    buf,
    sizeof(buf),
    "%Y-%m-%dT%H:%M:%S",
    &utc
  );

  snprintf(
    buf + n,
    sizeof(buf) - n,
    ".%03ldZ",
    static_cast<long>(tv.tv_usec / 1000)
  );

  doc["event_ts"] = buf;
}

void fillEnvelope(
  JsonDocument &doc,
  const char *type,
  const char *eventId,
  uint32_t turn
) {
  doc["schema_version"] = "1.0";
  doc["message_type"] = type;
  doc["example_only"] = false;
  doc["event_id"] = eventId;

  setEventTs(doc);

  doc["controller_id"] = CONTROLLER_ID;
  doc["session_id"] = sessionId;
  doc["turn_id"] = turn;
  doc["control_config_version"] = CONTROL_CONFIG_VERSION;
}

// =====================================
// MQTT
// =====================================

#if JARINGAN_AKTIF

struct PlanMessage {
  uint16_t len;
  char data[1024];
};

esp_mqtt_client_handle_t mqttClient = nullptr;

QueueHandle_t planQueue = nullptr;

volatile bool needConnectStatus = false;

bool startupSent = false;

uint32_t reconnectCount = 0;

void publishJson(
  const char *topic,
  JsonDocument &doc
) {
  char buf[1024];

  size_t len = serializeJson(
    doc,
    buf,
    sizeof(buf)
  );

  if (len == 0 || len >= sizeof(buf)) {
    Serial.printf(
      "[MQTT] pesan %s terlalu besar, tidak dikirim\n",
      topic
    );
    return;
  }

  if (!mqttConnected || mqttClient == nullptr) {
    Serial.printf(
      "[MQTT] offline, dilewati: %s\n",
      topic
    );
    return;
  }

  int id = esp_mqtt_client_enqueue(
    mqttClient,
    topic,
    buf,
    len,
    1,
    0,
    true
  );

  Serial.printf(
    "[MQTT] -> %s (%u B, id=%d) %s\n",
    topic,
    static_cast<unsigned>(len),
    id,
    doc["event_id"].as<const char *>()
  );
}

void mqttEvent(
  void *,
  esp_event_base_t,
  int32_t eventId,
  void *eventData
) {
  auto *e =
    static_cast<esp_mqtt_event_handle_t>(eventData);

  switch (
    static_cast<esp_mqtt_event_id_t>(eventId)
  ) {

    case MQTT_EVENT_CONNECTED:

      mqttConnected = true;

      esp_mqtt_client_subscribe_single(
        mqttClient,
        TOPIC_PLAN,
        1
      );

      needConnectStatus = true;

      break;

    case MQTT_EVENT_DISCONNECTED:

      mqttConnected = false;

      break;

    case MQTT_EVENT_DATA:

      if (
        e->current_data_offset == 0 &&
        e->data_len == e->total_data_len &&
        e->data_len <
          static_cast<int>(sizeof(PlanMessage::data)) &&
        e->topic_len ==
          static_cast<int>(strlen(TOPIC_PLAN)) &&
        strncmp(
          e->topic,
          TOPIC_PLAN,
          e->topic_len
        ) == 0
      ) {
        PlanMessage msg;

        msg.len = e->data_len;

        memcpy(
          msg.data,
          e->data,
          e->data_len
        );

        msg.data[msg.len] = '\0';

        if (
          xQueueSend(
            planQueue,
            &msg,
            0
          ) != pdTRUE
        ) {
          Serial.println(
            "[MQTT] antrean plan penuh, plan dibuang"
          );
        }
      }

      break;

    case MQTT_EVENT_ERROR:

      Serial.println(
        "[MQTT] error koneksi/TLS"
      );

      break;

    default:
      break;
  }
}

void wifiEvent(
  WiFiEvent_t event,
  WiFiEventInfo_t info
) {
  if (
    event == ARDUINO_EVENT_WIFI_STA_GOT_IP
  ) {

    wifiConnected = true;

    Serial.printf(
      "[WiFi] terhubung, IP %s, gateway %s\n",
      WiFi.localIP().toString().c_str(),
      WiFi.gatewayIP().toString().c_str()
    );

  } else if (
    event ==
    ARDUINO_EVENT_WIFI_STA_DISCONNECTED
  ) {

    static uint8_t lastReason = 0;

    uint8_t reason =
      info.wifi_sta_disconnected.reason;

    if (
      wifiConnected ||
      reason != lastReason
    ) {

      Serial.printf(
        "[WiFi] terputus/gagal: alasan %u (%s)\n",
        reason,
        WiFi.disconnectReasonName(
          static_cast<wifi_err_reason_t>(reason)
        )
      );
    }

    lastReason = reason;
    wifiConnected = false;
  }
}

void startNetwork() {

  WiFi.mode(WIFI_STA);

  WiFi.setAutoReconnect(true);

  WiFi.onEvent(wifiEvent);

  Serial.printf(
    "[WiFi] menyambung ke \"%s\" ...\n",
    WIFI_SSID
  );

  WiFi.begin(
    WIFI_SSID,
    WIFI_PASSWORD
  );

  configTime(
    0,
    0,
    "pool.ntp.org",
    "time.google.com"
  );

  planQueue = xQueueCreate(
    4,
    sizeof(PlanMessage)
  );

  esp_mqtt_client_config_t cfg = {};

  cfg.broker.address.uri = MQTT_URI;

  cfg.broker.verification.certificate =
    MQTT_CA_PEM;

#ifdef MQTT_TLS_COMMON_NAME

  cfg.broker.verification.common_name =
    MQTT_TLS_COMMON_NAME;

#endif

  cfg.credentials.username =
    MQTT_USERNAME;

  cfg.credentials.client_id =
    CONTROLLER_ID;

  cfg.credentials.authentication.password =
    MQTT_PASSWORD;

  cfg.session.keepalive = 15;

  cfg.session.disable_clean_session = false;

  cfg.network.reconnect_timeout_ms = 3000;

  cfg.network.timeout_ms = 5000;

  cfg.buffer.size = 1024;

  mqttClient = esp_mqtt_client_init(&cfg);

  esp_mqtt_client_register_event(
    mqttClient,
    MQTT_EVENT_ANY,
    mqttEvent,
    nullptr
  );

  esp_mqtt_client_start(mqttClient);

  Serial.printf(
    "[MQTT] broker %s, sesi %s\n",
    MQTT_URI,
    sessionId
  );
}

#else

void publishJson(
  const char *,
  JsonDocument &
) {}

#endif

// =====================================
// STATUS, TRIGGER DAN ACK
// =====================================

const char *lampState(Stage stage) {

  switch (stage) {

    case GREEN:
      return "green";

    case YELLOW:
      return "yellow";

    case ALL_RED:
      return "all_red";

    case PRE_GREEN:
      return "pre_green";
  }

  return "all_red";
}

uint32_t remainingSeconds() {

  int64_t remainingUs =
    deadline - esp_timer_get_time();

  return remainingUs > 0
    ? (remainingUs + SECOND - 1) / SECOND
    : 0;
}

// =====================================
// DATA MODE ADAPTIF ATAU STATIS
// =====================================

void fillRunningData(JsonDocument &doc) {

  if (running.valid) {

    doc["mode"] = "adaptive";

    doc["plan_id"] =
      running.planId;

    doc["measurement_id"] =
      running.measurementId;

    doc["vehicle_count"] =
      running.vehicleCount;

    doc["density_k"] =
      running.densityK;

    doc["density_unit"] =
      "kendaraan/km/lajur";

    doc["category"] =
      running.category;

    doc["config_version"] =
      running.configVersion;

    doc["parameter_version"] =
      running.parameterVersion;

  } else {

    doc["mode"] =
      turnId == 0 ? nullptr : "static";

    doc["plan_id"] = nullptr;

    doc["measurement_id"] = nullptr;

    doc["vehicle_count"] = nullptr;

    doc["density_k"] = nullptr;

    doc["density_unit"] =
      "kendaraan/km/lajur";

    doc["category"] = nullptr;

    doc["config_version"] = nullptr;

    doc["parameter_version"] = nullptr;

    if (turnId > 0) {

      doc["local_static_config_version"] =
        LOCAL_STATIC_CONFIG_VERSION;
    }
  }
}

void publishStatus(
  const char *event,
  uint32_t seq = 0
) {

  const bool praHijau = currentStage == PRE_GREEN;
  const uint32_t giliranStatus = praHijau ? turnId + 1 : turnId;
  JsonDocument doc;

  char eventId[96];

  if (seq > 0) {

    snprintf(
      eventId,
      sizeof(eventId),
      "evt-status-%s-%lu-%s-%lu",
      sessionId,
      static_cast<unsigned long>(giliranStatus),
      event,
      static_cast<unsigned long>(seq)
    );

  } else {

    snprintf(
      eventId,
      sizeof(eventId),
      "evt-status-%s-%lu-%s",
      sessionId,
      static_cast<unsigned long>(giliranStatus),
      event
    );
  }

  fillEnvelope(
    doc,
    "status",
    eventId,
    giliranStatus
  );

  if (giliranStatus == 0) {

    doc["phase"] = nullptr;

  } else {

    size_t idx = currentStage == ALL_RED

      ? (currentPhase + PHASE_COUNT - 1)
        % PHASE_COUNT

      : currentPhase;

    char ph[2] = {
      phases[idx].name,
      '\0'
    };

    doc["phase"] = ph;
  }

  doc["lamp_state"] =
    lampState(currentStage);

  doc["remaining_s"] =
    remainingSeconds();

  if (currentStage == GREEN) {
    doc["applied_green_s"] = appliedGreenSeconds;
  }

  doc["event"] = event;

  doc["esp_monotonic_ms"] =
    monoMs();

  if (praHijau) {
    doc["mode"] = "transition";
    doc["plan_id"] = nullptr;
    doc["measurement_id"] = nullptr;
  } else {
    fillRunningData(doc);
  }

  if (strcmp(event, "turn_locked") == 0) {

    char next[2] = {
      phaseAfter(currentPhase),
      '\0'
    };

    doc["locked_next_turn_id"] =
      turnId + 1;

    doc["locked_next_phase"] =
      next;

    doc["locked_mode"] =
      pending.valid
      ? "adaptive"
      : "static";

    if (pending.valid) {

      doc["locked_plan_id"] =
        pending.planId;

    } else {

      doc["locked_plan_id"] =
        nullptr;
    }
  }

  publishJson(
    TOPIC_STATUS,
    doc
  );
}

// =====================================
// TRIGGER YOLO
// =====================================

void publishTrigger() {

  JsonDocument doc;

  char eventId[80];

  uint32_t next = turnId + 1;

  snprintf(
    eventId,
    sizeof(eventId),
    "evt-trigger-%s-%lu",
    sessionId,
    static_cast<unsigned long>(next)
  );

  fillEnvelope(
    doc,
    "trigger",
    eventId,
    next
  );

  char cur[2] = {
    phases[currentPhase].name,
    '\0'
  };

  char nxt[2] = {
    phaseAfter(currentPhase),
    '\0'
  };

  doc["current_phase"] = cur;

  doc["next_phase"] = nxt;

  doc["current_turn_id"] = turnId;

  doc["remaining_s"] =
    TRIGGER_REMAINING / SECOND;

  triggerSentMs = monoMs();

  doc["esp_monotonic_ms"] =
    triggerSentMs;

  publishJson(
    TOPIC_TRIGGER,
    doc
  );
}

// =====================================
// ACK RENCANA BACKEND
// =====================================

void publishAck(
  uint32_t turn,
  const char *planId,
  const char *phase,
  bool accepted,
  const char *reason,
  int64_t responseMs,
  int64_t receivedMs
) {

  JsonDocument doc;

  char eventId[96];

  snprintf(
    eventId,
    sizeof(eventId),
    "evt-ack-%s",
    planId
  );

  fillEnvelope(
    doc,
    "ack",
    eventId,
    turn
  );

  doc["plan_id"] = planId;

  if (phase != nullptr) {

    doc["phase"] = phase;

  } else {

    doc["phase"] = nullptr;
  }

  doc["accepted"] = accepted;

  doc["reason"] = reason;

  if (responseMs >= 0) {

    doc["response_ms"] =
      responseMs;

  } else {

    doc["response_ms"] =
      nullptr;
  }

  if (accepted && responseMs >= 0) {

    doc["response_target_met"] =
      responseMs <= RESPONSE_TARGET_MS;

  } else {

    doc["response_target_met"] =
      nullptr;
  }

  doc["esp_received_monotonic_ms"] =
    receivedMs;

  publishJson(
    TOPIC_ACK,
    doc
  );

  Serial.printf(
    "[PLAN] %s turn=%lu -> %s (%s) response=%lld ms\n",
    planId,
    static_cast<unsigned long>(turn),
    accepted ? "DITERIMA" : "DITOLAK",
    reason,
    static_cast<long long>(responseMs)
  );
}

// =====================================
// VALIDASI PLAN
// =====================================

bool copyStr(
  JsonVariantConst v,
  char *dst,
  size_t size
) {

  if (!v.is<const char *>()) {
    return false;
  }

  const char *s =
    v.as<const char *>();

  if (
    s[0] == '\0' ||
    strlen(s) >= size
  ) {

    return false;
  }

  strcpy(dst, s);

  return true;
}

bool isNumber(JsonVariantConst v) {

  return
    !v.is<bool>() &&
    v.is<float>() &&
    isfinite(v.as<float>());
}

bool samePlan(
  const Candidate &c,
  const Candidate &p
) {

  return

    c.turnId == p.turnId &&

    c.phase == p.phase &&

    c.greenS == p.greenS &&

    c.vehicleCount == p.vehicleCount &&

    strcmp(
      c.measurementId,
      p.measurementId
    ) == 0 &&

    strcmp(
      c.category,
      p.category
    ) == 0;
}

// =====================================
// TERIMA RENCANA DINAMIS
// =====================================

void handlePlan(
  const char *payload,
  size_t len
) {

  int64_t receivedMs = monoMs();

  JsonDocument in;

  if (
    deserializeJson(
      in,
      payload,
      len
    ) != DeserializationError::Ok ||

    !in.is<JsonObject>()
  ) {

    Serial.println(
      "[PLAN] JSON tidak dapat diparse; ditolak lokal tanpa ACK"
    );

    return;
  }

  Candidate p = {};

  if (
    !copyStr(
      in["plan_id"],
      p.planId,
      sizeof(p.planId)
    )
  ) {

    Serial.println(
      "[PLAN] plan_id tidak ada/tidak sah; ditolak lokal tanpa ACK"
    );

    return;
  }

  uint32_t planTurn =

    in["turn_id"].is<uint32_t>()

    ? in["turn_id"].as<uint32_t>()

    : turnId + 1;

  const char *phaseStr =

    in["phase"].is<const char *>()

    ? in["phase"].as<const char *>()

    : nullptr;

  uint32_t next = turnId + 1;

  int64_t responseMs =

    (
      triggerSent &&
      planTurn == next &&
      triggerSentMs >= 0
    )

    ? receivedMs - triggerSentMs

    : -1;

  auto reject = [&](const char *reason) {

    publishAck(
      planTurn,
      p.planId,
      phaseStr,
      false,
      reason,
      responseMs,
      receivedMs
    );
  };

  const char *schema =

    in["schema_version"].is<const char *>()

    ? in["schema_version"].as<const char *>()

    : "";

  if (

    in["example_only"].is<bool>() == false ||

    in["message_type"] != "plan" ||

    !in["turn_id"].is<uint32_t>() ||

    !in["session_id"].is<const char *>() ||

    !in["controller_id"].is<const char *>() ||

    strchr(schema, '.') == nullptr

  ) {

    return reject("malformed_payload");
  }

  if (
    schema[0] != '1' ||
    schema[1] != '.'
  ) {

    return reject("schema_unsupported");
  }

  if (
    in["example_only"].as<bool>()
  ) {

    return reject("example_payload");
  }

  if (
    in["controller_id"] != CONTROLLER_ID
  ) {

    return reject("controller_mismatch");
  }

  if (
    in["session_id"] != sessionId
  ) {

    return reject("session_mismatch");
  }

  if (
    in["control_config_version"] !=
    CONTROL_CONFIG_VERSION
  ) {

    return reject("config_mismatch");
  }

  // ACK ulang untuk plan yang identik.
  if (
    pending.valid &&

    strcmp(
      pending.planId,
      p.planId
    ) == 0
  ) {

    if (

      !copyStr(
        in["measurement_id"],
        p.measurementId,
        sizeof(p.measurementId)
      ) ||

      !copyStr(
        in["category"],
        p.category,
        sizeof(p.category)
      )

    ) {

      return reject("plan_id_conflict");
    }

    p.turnId = planTurn;

    p.phase =
      phaseStr ? phaseStr[0] : '?';

    p.greenS =

      in["green_s"].is<int>()

      ? in["green_s"].as<int>()

      : -1;

    p.vehicleCount =

      in["vehicle_count"].is<int>()

      ? in["vehicle_count"].as<int>()

      : -1;

    if (!samePlan(pending, p)) {

      return reject("plan_id_conflict");
    }

    publishAck(
      pending.turnId,
      pending.planId,
      phaseStr,
      true,
      "accepted_candidate",
      pending.ackResponseMs,
      pending.ackReceivedMs
    );

    return;
  }

  if (planTurn != next) {

    return reject("turn_mismatch");
  }

  if (turnLocked) {

    return reject("turn_locked");
  }

  char expected[2] = {
    phaseAfter(currentPhase),
    '\0'
  };

  if (

    phaseStr == nullptr ||

    strcmp(
      phaseStr,
      expected
    ) != 0

  ) {

    return reject("phase_mismatch");
  }

  if (

    !copyStr(
      in["measurement_id"],
      p.measurementId,
      sizeof(p.measurementId)
    ) ||

    !copyStr(
      in["category"],
      p.category,
      sizeof(p.category)
    ) ||

    !copyStr(
      in["config_version"],
      p.configVersion,
      sizeof(p.configVersion)
    ) ||

    !copyStr(
      in["parameter_version"],
      p.parameterVersion,
      sizeof(p.parameterVersion)
    ) ||

    in["green_s"].is<bool>() ||

    !in["green_s"].is<int>() ||

    in["green_proposed_s"].is<bool>() ||

    !in["green_proposed_s"].is<int>() ||

    in["vehicle_count"].is<bool>() ||

    !in["vehicle_count"].is<int>() ||

    in["vehicle_count"].as<int>() < 0 ||

    !isNumber(in["density_k"]) ||

    in["density_k"].as<float>() < 0 ||

    in["density_unit"] != "kendaraan/km/lajur" ||

    (

      strcmp(p.category, "singkat") != 0 &&

      strcmp(p.category, "rendah") != 0 &&

      strcmp(p.category, "sedang") != 0 &&

      strcmp(p.category, "tinggi") != 0
    )

  ) {

    return reject("invalid_value");
  }

  p.greenS =
    in["green_s"].as<int>();

  p.greenProposedS =
    in["green_proposed_s"].as<int>();

  if (

    p.greenS * SECOND < GREEN_MIN_DURATION ||

    p.greenS * SECOND > GREEN_MAX_DURATION

  ) {

    return reject("duration_out_of_bounds");
  }

  if (pending.valid) {

    return reject("candidate_already_set");
  }

  p.valid = true;

  p.turnId = planTurn;

  p.phase = expected[0];

  p.vehicleCount =
    in["vehicle_count"].as<int>();

  p.densityK =
    in["density_k"].as<float>();

  p.ackResponseMs =
    responseMs;

  p.ackReceivedMs =
    receivedMs;

  pending = p;

  publishAck(
    planTurn,
    p.planId,
    phaseStr,
    true,
    "accepted_candidate",
    responseMs,
    receivedMs
  );
}

// =====================================
// VALIDASI PARAMETER STATIS
// =====================================

bool validateStaticConfig() {

  if (

    YELLOW_DURATION <= 0 ||

    ALL_RED_DURATION <= 0 ||

    PRE_GREEN_DURATION <= 0

  ) {

    return false;
  }

  for (const Phase &p : phases) {

    if (

      p.staticGreenDuration <
        GREEN_MIN_DURATION ||

      p.staticGreenDuration >
        GREEN_MAX_DURATION

    ) {

      return false;
    }
  }

  return true;
}

// =====================================
// MATIKAN SEMUA LED
// =====================================

void allOff() {

  for (const Phase &p : phases) {

    digitalWrite(p.red, LOW);

    digitalWrite(p.yellow, LOW);

    digitalWrite(p.green, LOW);
  }
}

// =====================================
// SEMUA LAMPU MERAH
// =====================================

void allRed() {

  allOff();

  for (const Phase &p : phases) {

    digitalWrite(p.red, HIGH);
  }
}

// =====================================
// PERUBAHAN STATE LAMPU
// =====================================

void enterStage(Stage next) {

  const Phase &p =
    phases[currentPhase];

  allOff();

  int64_t duration;

  if (next == GREEN) {

    for (
      size_t i = 0;
      i < PHASE_COUNT;
      i++
    ) {

      if (i != currentPhase) {

        digitalWrite(
          phases[i].red,
          HIGH
        );
      }
    }

    digitalWrite(
      p.green,
      HIGH
    );

    duration =

      running.valid

      ? running.greenS * SECOND

      : p.staticGreenDuration;

  } else if (next == YELLOW) {

    for (
      size_t i = 0;
      i < PHASE_COUNT;
      i++
    ) {

      if (i != currentPhase) {

        digitalWrite(
          phases[i].red,
          HIGH
        );
      }
    }

    digitalWrite(
      p.yellow,
      HIGH
    );

    duration = YELLOW_DURATION;

  } else if (next == PRE_GREEN) {

    // Fase berikutnya menyala kuning.
    // Dua fase lain tetap merah.

    for (
      size_t i = 0;
      i < PHASE_COUNT;
      i++
    ) {

      if (i != currentPhase) {

        digitalWrite(
          phases[i].red,
          HIGH
        );
      }
    }

    digitalWrite(
      p.yellow,
      HIGH
    );

    duration =
      PRE_GREEN_DURATION;

  } else {

    allRed();

    duration =
      ALL_RED_DURATION;
  }

  int64_t nowUs =
    esp_timer_get_time();

  currentStage = next;

  deadline =
    nowUs + duration;

  if (next == GREEN) {
    appliedGreenSeconds = duration / SECOND;
  }

  lastRemaining =
    UINT32_MAX;

  const char *stateName =

    next == GREEN
      ? "HIJAU" :

    next == YELLOW
      ? "KUNING" :

    next == PRE_GREEN
      ? "KUNING SIAP" :

    "SEMUA_MERAH";

  Serial.printf(

    "[%lld ms] Giliran %lu Fase %c | %s | target=%lld dtk | mode=%s | plan=%s\n",

    static_cast<long long>(
      nowUs / 1000
    ),

    static_cast<unsigned long>(
      turnId
    ),

    p.name,

    stateName,

    static_cast<long long>(
      duration / SECOND
    ),

    next == PRE_GREEN

      ? "TRANSISI"

      : (
          running.valid
          ? "ADAPTIF"
          : "STATIS"
        ),

    next != PRE_GREEN &&
    running.valid

      ? running.planId

      : "-"
  );
}

// =====================================
// URUTAN FASE A -> B -> C
// =====================================

void advanceStage() {

  switch (currentStage) {

    case ALL_RED:

      enterStage(PRE_GREEN);
      publishStatus("pre_green_started");

      break;

    case PRE_GREEN:

      turnId++;

      running = pending;

      pending = {};

      turnLocked = false;

      triggerSent = false;

      triggerSentMs = -1;

      enterStage(GREEN);

      publishStatus(
        "green_started"
      );

      break;

    case GREEN:

      enterStage(YELLOW);

      publishStatus(
        "yellow_started"
      );

      break;

    case YELLOW:

      // Kunci keputusan sebelum semua merah.
      turnLocked = true;

      publishStatus(
        "turn_locked"
      );

      Serial.printf(

        "[LOCK] giliran %lu fase %c: %s\n",

        static_cast<unsigned long>(
          turnId + 1
        ),

        phaseAfter(currentPhase),

        pending.valid

          ? pending.planId

          : "STATIS (tanpa kandidat sah)"
      );

      currentPhase =

        (currentPhase + 1)
        % PHASE_COUNT;

      enterStage(ALL_RED);

      publishStatus(
        "all_red_started"
      );

      break;
  }
}

// =====================================
// UPDATE OLED
// =====================================

void updateOled() {

  if (oledQueue == nullptr) {
    return;
  }

  uint32_t remaining =
    remainingSeconds();

  static bool lastWifi = false;

  static bool lastMqtt = false;

  if (

    remaining != lastRemaining ||

    lastWifi != wifiConnected ||

    lastMqtt != mqttConnected

  ) {

    OledFrame frame = {};

    frame.stage =
      currentStage;

    frame.phase =
      phases[currentPhase].name;

    frame.remaining =
      remaining;

    frame.adaptive =
      running.valid;

    frame.hasData =

      running.valid &&

      (
        currentStage == GREEN ||

        currentStage == YELLOW
      );

    frame.vehicleCount =
      running.vehicleCount;

    frame.densityK =
      running.densityK;

    strncpy(
      frame.category,
      running.category,
      sizeof(frame.category) - 1
    );

    frame.wifiOk =
      wifiConnected;

    frame.mqttOk =
      mqttConnected;

    xQueueOverwrite(
      oledQueue,
      &frame
    );

    lastRemaining =
      remaining;

    lastWifi =
      wifiConnected;

    lastMqtt =
      mqttConnected;
  }
}

// =====================================
// DETEKSI ALAMAT OLED
// =====================================

uint8_t detectOled() {

  const uint8_t addresses[] = {
    0x3C,
    0x3D
  };

  for (uint8_t address : addresses) {

    Wire.beginTransmission(
      address
    );

    if (
      Wire.endTransmission() == 0
    ) {

      return address;
    }
  }

  return 0;
}

// =====================================
// TAMPILAN OLED
// =====================================

void drawOled(

  Adafruit_SSD1306 &display,

  const OledFrame &frame

) {

  display.clearDisplay();

  display.setTextColor(
    SSD1306_WHITE
  );

  display.setTextSize(1);

  display.setCursor(0, 0);

  if (frame.stage == ALL_RED) {

    display.print(
      "Menuju fase "
    );

  } else {

    display.print(
      "FASE "
    );
  }

  display.print(
    frame.phase
  );

  switch (frame.stage) {

    case ALL_RED:

      display.println(" MERAH");

      break;

    case GREEN:

      display.println(" HIJAU");

      break;

    case YELLOW:

      display.println(" KUNING");

      break;

    case PRE_GREEN:

      display.println(" KUNING SIAP");

      break;
  }

  // Countdown lampu
  display.setTextSize(2);

  display.setCursor(0, 12);

  display.print(
    frame.remaining
  );

  display.print(" dtk");

  // Mode
  display.setTextSize(1);

  display.setCursor(0, 32);

  display.print("MODE: ");

  if (

    frame.stage == ALL_RED ||

    frame.stage == PRE_GREEN

  ) {

    display.print("TRANSISI");

  } else {

    display.print(

      frame.adaptive

      ? "ADAPTIF"

      : "STATIS"
    );
  }

  // Jumlah kendaraan dan kepadatan
  display.setCursor(0, 42);

  if (frame.hasData) {

    display.printf(

      "n=%d k=%.0f %s",

      frame.vehicleCount,

      frame.densityK,

      frame.category
    );

  } else {

    display.print(
      "data: tidak tersedia"
    );
  }

  // Status koneksi
  display.setCursor(0, 54);

#if JARINGAN_AKTIF

  display.printf(

    "WiFi:%s MQTT:%s",

    frame.wifiOk
      ? "OK"
      : "--",

    frame.mqttOk
      ? "OK"
      : "--"
  );

#else

  display.print(
    "tanpa jaringan"
  );

#endif

  display.display();
}

// =====================================
// TASK OLED
// =====================================

void oledTask(void *) {

  Wire.begin(
    OLED_SDA,
    OLED_SCL
  );

  Wire.setTimeOut(25);

  uint8_t address =
    detectOled();

  Adafruit_SSD1306 display(
    128,
    64,
    &Wire,
    -1
  );

  if (

    address == 0 ||

    !display.begin(
      SSD1306_SWITCHCAPVCC,
      address,
      false,
      false
    )

  ) {

    Serial.println(
      "OLED tidak terdeteksi!"
    );

    vTaskDelete(nullptr);

    return;
  }

  Serial.printf(

    "OLED terdeteksi: 0x%02X\n",

    address
  );

  for (;;) {

    OledFrame frame;

    if (

      xQueueReceive(
        oledQueue,
        &frame,
        portMAX_DELAY
      ) == pdTRUE

    ) {

      drawOled(
        display,
        frame
      );
    }
  }
}

// =====================================
// SETUP
// =====================================

void setup() {

  Serial.begin(115200);

  snprintf(

    sessionId,

    sizeof(sessionId),

    "boot-%08lx%04lx",

    static_cast<unsigned long>(
      esp_random()
    ),

    static_cast<unsigned long>(
      esp_random() & 0xFFFF
    )
  );

  Serial.println();

  Serial.println(
    "SMARTTRAFFIC - ESP32 S05 REPLAY V3"
  );

  Serial.println(
    "BUILD: SMARTTRAFFIC-S05-REPLAY-V3-20261219"
  );

  Serial.println(
    "MODE TRANSISI KUNING BERGANTIAN"
  );

  Serial.printf(

    "Controller: %s | Config: %s | Sesi: %s\n",

    CONTROLLER_ID,

    LOCAL_STATIC_CONFIG_VERSION,

    sessionId
  );

  // Inisialisasi GPIO
  for (const Phase &p : phases) {

    pinMode(p.red, OUTPUT);

    pinMode(p.yellow, OUTPUT);

    pinMode(p.green, OUTPUT);
  }

  // Startup semua lampu merah
  allRed();

  if (!validateStaticConfig()) {

    Serial.println(

      "CONFIG_FAULT: Durasi statis lokal di luar batas aman (5-40 dtk)!"
    );

    for (;;) {

      delay(1000);
    }
  }

  Serial.println(

    "Validasi parameter statis OK. Semua lampu merah aktif."
  );

  // Giliran pertama menggunakan statis.
  turnLocked = true;

  enterStage(ALL_RED);

  // OLED berjalan dengan task terpisah
  oledQueue = xQueueCreate(
    1,
    sizeof(OledFrame)
  );

  if (oledQueue != nullptr) {

    BaseType_t result =
      xTaskCreate(
        oledTask,
        "OLED",
        4096,
        nullptr,
        1,
        nullptr
      );

    if (result != pdPASS) {

      vQueueDelete(
        oledQueue
      );

      oledQueue = nullptr;

      Serial.println(

        "Task OLED gagal dibuat."
      );
    }

  } else {

    Serial.println(

      "Queue OLED gagal dibuat."
    );
  }

#if JARINGAN_AKTIF

  startNetwork();

#else

  Serial.println(

    "Jaringan tidak aktif (rahasia.h tidak ada): mode statis lokal."
  );

#endif

  updateOled();
}

// =====================================
// LOOP UTAMA
// =====================================

void loop() {

  int64_t now =
    esp_timer_get_time();

  // Timer lampu tidak menunggu jaringan.
  if (now >= deadline) {

    advanceStage();
  }

#if JARINGAN_AKTIF

  // Status startup atau reconnect
  if (

    needConnectStatus &&

    mqttConnected

  ) {

    needConnectStatus = false;

    if (

      !startupSent &&

      turnId == 0

    ) {

      publishStatus(
        "startup"
      );

    } else {

      publishStatus(
        "reconnected",
        ++reconnectCount
      );
    }

    startupSent = true;
  }

  // Kirim trigger YOLO pada sisa hijau 1 detik.
  if (

    currentStage == GREEN &&

    !triggerSent &&

    deadline - now <= TRIGGER_REMAINING

  ) {

    triggerSent = true;

    if (mqttConnected) {

      publishTrigger();

    } else {

      Serial.println(

        "[TRIGGER] MQTT offline: giliran berikutnya statis lokal"
      );
    }
  }

  // Terima plan dinamis dari backend.
  static PlanMessage msg;

  while (

    planQueue != nullptr &&

    xQueueReceive(
      planQueue,
      &msg,
      0
    ) == pdTRUE

  ) {

    handlePlan(
      msg.data,
      msg.len
    );
  }

#endif

  updateOled();

  delay(1);
}