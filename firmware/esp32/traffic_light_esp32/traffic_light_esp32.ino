#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <esp_timer.h>

#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>

// =====================================
// IDENTITAS & VERSI KONFIGURASI LOKAL
// Acuan: configs/control.json (S04-W09-T04)
// =====================================

constexpr char CONTROLLER_ID[] = "esp32-01";
constexpr char LOCAL_STATIC_CONFIG_VERSION[] = "s04-w09-t02-draft-v2";

// =====================================
// KONFIGURASI GPIO & DURASI STATIS LOKAL
// Urutan pin: MERAH, KUNING, HIJAU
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

constexpr Phase phases[] = {
  {'A', 17, 18, 19, 27 * SECOND, "s04-w09-t02-draft-v2-A"},
  {'B', 21, 22, 23, 18 * SECOND, "s04-w09-t02-draft-v2-B"},
  {'C', 25, 26, 27, 12 * SECOND, "s04-w09-t02-draft-v2-C"}
};

constexpr size_t PHASE_COUNT = 3;

constexpr int64_t YELLOW_DURATION = 3 * SECOND;
constexpr int64_t ALL_RED_DURATION = 1 * SECOND;

// OLED I2C
constexpr int OLED_SDA = 32;
constexpr int OLED_SCL = 33;

// =====================================
// STATE
// =====================================

enum Stage {
  ALL_RED,
  GREEN,
  YELLOW
};

struct OledFrame {
  Stage stage;
  char phase;
  uint32_t remaining;
};

size_t currentPhase = 0;
Stage currentStage = ALL_RED;
int64_t deadline = 0;

QueueHandle_t oledQueue = nullptr;
uint32_t lastRemaining = UINT32_MAX;

// =====================================
// VALIDASI PARAMETER STATIS LOKAL
// =====================================

bool validateStaticConfig() {
  if (YELLOW_DURATION <= 0 || ALL_RED_DURATION <= 0) {
    return false;
  }

  for (const Phase &p : phases) {
    if (
      p.staticGreenDuration < GREEN_MIN_DURATION ||
      p.staticGreenDuration > GREEN_MAX_DURATION
    ) {
      return false;
    }
  }

  return true;
}

// =====================================
// MATIKAN SELURUH LED
// =====================================

void allOff() {
  for (const Phase &p : phases) {
    digitalWrite(p.red, LOW);
    digitalWrite(p.yellow, LOW);
    digitalWrite(p.green, LOW);
  }
}

// =====================================
// ATUR SEMUA MERAH
// =====================================

void allRed() {
  allOff();

  for (const Phase &p : phases) {
    digitalWrite(p.red, HIGH);
  }
}

// =====================================
// MASUK KE STATE BARU
// =====================================

void enterStage(Stage next) {
  const Phase &p = phases[currentPhase];

  allOff();

  int64_t duration;

  if (next == GREEN) {
    for (size_t i = 0; i < PHASE_COUNT; i++) {
      if (i != currentPhase) {
        digitalWrite(phases[i].red, HIGH);
      }
    }

    digitalWrite(p.green, HIGH);
    duration = p.staticGreenDuration;

  } else if (next == YELLOW) {
    for (size_t i = 0; i < PHASE_COUNT; i++) {
      if (i != currentPhase) {
        digitalWrite(phases[i].red, HIGH);
      }
    }

    digitalWrite(p.yellow, HIGH);
    duration = YELLOW_DURATION;

  } else {
    allRed();
    duration = ALL_RED_DURATION;
  }

  int64_t nowUs = esp_timer_get_time();
  currentStage = next;
  deadline = nowUs + duration;
  lastRemaining = UINT32_MAX;

  const char *stateName =
    next == GREEN ? "HIJAU" :
    next == YELLOW ? "KUNING" :
    "SEMUA_MERAH";

  Serial.printf(
    "[%lld ms] Fase %c | %s | target=%lld dtk | param=%s\n",
    static_cast<long long>(nowUs / 1000),
    p.name,
    stateName,
    static_cast<long long>(duration / SECOND),
    p.parameterVersion
  );
}

// =====================================
// PERPINDAHAN FASE (A -> B -> C -> A)
// =====================================

void advanceStage() {
  switch (currentStage) {
    case ALL_RED:
      enterStage(GREEN);
      break;

    case GREEN:
      enterStage(YELLOW);
      break;

    case YELLOW:
      currentPhase = (currentPhase + 1) % PHASE_COUNT;
      enterStage(ALL_RED);
      break;
  }
}

// =====================================
// UPDATE OLED QUEUE
// =====================================

void updateOled() {
  if (oledQueue == nullptr) return;

  int64_t remainingUs = deadline - esp_timer_get_time();

  uint32_t remaining =
    remainingUs > 0
    ? (remainingUs + SECOND - 1) / SECOND
    : 0;

  if (remaining != lastRemaining) {
    OledFrame frame = {
      currentStage,
      phases[currentPhase].name,
      remaining
    };

    xQueueOverwrite(oledQueue, &frame);
    lastRemaining = remaining;
  }
}

// =====================================
// DETEKSI OLED
// =====================================

uint8_t detectOled() {
  const uint8_t addresses[] = {0x3C, 0x3D};

  for (uint8_t address : addresses) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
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
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);
  display.setCursor(0, 0);

  if (frame.stage == ALL_RED) {
    display.print("Menuju fase ");
  } else {
    display.print("FASE ");
  }

  display.println(frame.phase);

  switch (frame.stage) {
    case ALL_RED:
      display.println("SEMUA MERAH");
      break;

    case GREEN:
      display.println("LAMPU HIJAU");
      break;

    case YELLOW:
      display.println("LAMPU KUNING");
      break;
  }

  display.setTextSize(2);
  display.setCursor(0, 25);
  display.print(frame.remaining);
  display.print(" dtk");

  display.setTextSize(1);
  display.setCursor(0, 54);
  display.print("MODE: STATIS LOKAL");

  display.display();
}

// =====================================
// TASK OLED
// =====================================

void oledTask(void *) {
  Wire.begin(OLED_SDA, OLED_SCL);
  Wire.setTimeOut(25);

  uint8_t address = detectOled();
  Adafruit_SSD1306 display(128, 64, &Wire, -1);

  if (
    address == 0 ||
    !display.begin(SSD1306_SWITCHCAPVCC, address, false, false)
  ) {
    Serial.println("OLED tidak terdeteksi!");
    vTaskDelete(nullptr);
    return;
  }

  Serial.printf("OLED terdeteksi: 0x%02X\n", address);

  for (;;) {
    OledFrame frame;
    if (xQueueReceive(oledQueue, &frame, portMAX_DELAY) == pdTRUE) {
      drawOled(display, frame);
    }
  }
}

// =====================================
// SETUP
// =====================================

void setup() {
  Serial.begin(115200);

  Serial.println();
  Serial.println("SISTEM LAMPU LALU LINTAS - MODE STATIS LOKAL S04");
  Serial.printf(
    "Controller: %s | Config: %s\n",
    CONTROLLER_ID,
    LOCAL_STATIC_CONFIG_VERSION
  );

  for (const Phase &p : phases) {
    pinMode(p.red, OUTPUT);
    pinMode(p.yellow, OUTPUT);
    pinMode(p.green, OUTPUT);
  }

  allRed();

  if (!validateStaticConfig()) {
    Serial.println("CONFIG_FAULT: Durasi statis lokal di luar batas aman (5-40 dtk)!");
    for (;;) {
      delay(1000);
    }
  }

  Serial.println("Validasi parameter statis OK. Semua lampu merah aktif.");

  enterStage(ALL_RED);

  oledQueue = xQueueCreate(1, sizeof(OledFrame));

  if (oledQueue != nullptr) {
    BaseType_t result = xTaskCreate(
      oledTask,
      "OLED",
      4096,
      nullptr,
      1,
      nullptr
    );

    if (result != pdPASS) {
      vQueueDelete(oledQueue);
      oledQueue = nullptr;
      Serial.println("Task OLED gagal dibuat.");
    }
  } else {
    Serial.println("Queue OLED gagal dibuat.");
  }

  updateOled();
}

// =====================================
// LOOP
// =====================================

void loop() {
  int64_t now = esp_timer_get_time();

  if (now >= deadline) {
    advanceStage();
  }

  updateOled();
  delay(1);
}