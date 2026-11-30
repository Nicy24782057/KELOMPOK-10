
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <esp_timer.h>

#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>

// =====================================
// KONFIGURASI GPIO
// Urutan: MERAH, KUNING, HIJAU
// =====================================

struct Phase {
  char name;
  uint8_t red;
  uint8_t yellow;
  uint8_t green;
  int64_t greenDuration;
};

constexpr int64_t SECOND = 1000000;

constexpr Phase phases[] = {
  {'A', 17, 18, 19, 15 * SECOND},
  {'B', 21, 22, 23, 15 * SECOND},
  {'C', 25, 26, 27, 15 * SECOND}
};

constexpr size_t PHASE_COUNT = 3;

constexpr int64_t YELLOW_DURATION = 3 * SECOND;
constexpr int64_t ALL_RED_DURATION = 1 * SECOND;

// OLED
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

    duration = p.greenDuration;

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

  currentStage = next;

  deadline = esp_timer_get_time() + duration;

  lastRemaining = UINT32_MAX;

  const char *stateName =
    next == GREEN ? "HIJAU" :
    next == YELLOW ? "KUNING" :
    "SEMUA MERAH";

  Serial.printf(
    "Fase %c | %s | %lld detik\n",
    p.name,
    stateName,
    static_cast<long long>(duration / SECOND)
  );
}

// =====================================
// PERPINDAHAN FASE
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

      currentPhase =
        (currentPhase + 1) % PHASE_COUNT;

      enterStage(ALL_RED);
      break;
  }
}

// =====================================
// UPDATE OLED QUEUE
// =====================================

void updateOled() {

  if (oledQueue == nullptr) return;

  int64_t remainingUs =
    deadline - esp_timer_get_time();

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

  const uint8_t addresses[] = {
    0x3C,
    0x3D
  };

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

  display.print("MODE: STATIS S03");

  display.display();
}

// =====================================
// TASK OLED
// =====================================

void oledTask(void *) {

  Wire.begin(OLED_SDA, OLED_SCL);

  Wire.setTimeOut(25);

  uint8_t address = detectOled();

  Adafruit_SSD1306 display(
    128, 64, &Wire, -1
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

    Serial.println("OLED tidak terdeteksi!");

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
  Serial.println("SISTEM LAMPU LALU LINTAS S03");

  for (const Phase &p : phases) {

    pinMode(p.red, OUTPUT);
    pinMode(p.yellow, OUTPUT);
    pinMode(p.green, OUTPUT);
  }

  allRed();

  Serial.println("Semua lampu merah aktif.");

  enterStage(ALL_RED);

  oledQueue = xQueueCreate(
    1,
    sizeof(OledFrame)
  );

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
