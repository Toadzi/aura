// AURA: unloaded single-axis bench test,  ESP32-S3 + S2209 V4.0.
// Wiring/current-limit prerequisites: elektronik/schaltplaene/nema17_c6_loetliste.md.
// Arduino IDE: _ESP32S3, USB CDC On Boot enabled, monitor 115200 baud.
// No Wi-Fi, UART configuration, homing, angle tracking or automatic startup.
// EN needs an external 10 kOhm pull-up to VIO for reset/upload safety.
#include <Arduino.h>

constexpr uint8_t STEP_PIN = 1; //  D0 (not C6 pin 1)
constexpr uint8_t DIR_PIN = 2;  //  D1
constexpr uint8_t EN_PIN = 4;   //  D3; avoid strapping GPIO3/D2
constexpr uint16_t PULSES = 200;
constexpr uint16_t RAMP = 50;
constexpr uint32_t SLOW_US = 10000; // 100 input pulses/s
constexpr uint32_t FAST_US = 2500;  // 400 input pulses/s
constexpr uint32_t HIGH_US = 5;

bool stopRequested() {
  bool stop = false;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == 's' || c == 'S') stop = true;
    // Discard queued jogs: a new command is required after each move.
  }
  return stop;
}

bool waitOrStop(uint32_t duration) {
  const uint32_t start = micros();
  while (uint32_t(micros() - start) < duration) {
    if (stopRequested()) return false;
    delayMicroseconds(50);
  }
  return true;
}

void disableMotor() {
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(EN_PIN, HIGH);
}

void jog(bool direction) {
  digitalWrite(DIR_PIN, direction ? HIGH : LOW);
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(EN_PIN, LOW);
  // Brief standstill for current establishment/StealthChop tuning.
  bool completed = waitOrStop(200000);
  uint16_t sent = 0;
  for (uint16_t i = 0; completed && i < PULSES; ++i) {
    if (stopRequested()) { completed = false; break; }
    const uint16_t edge = (i < PULSES - 1 - i) ? i : PULSES - 1 - i;
    const uint16_t rampIndex = (edge < RAMP) ? edge : RAMP;
    const uint32_t period = SLOW_US - (SLOW_US - FAST_US) * rampIndex / RAMP;
    digitalWrite(STEP_PIN, HIGH);
    delayMicroseconds(HIGH_US);
    digitalWrite(STEP_PIN, LOW);
    ++sent;
    completed = waitOrStop(period - HIGH_US);
  }
  disableMotor(); // Unloaded test only: no holding torque after this.
  Serial.print(completed ? "Fertig, Impulse: " : "Abgebrochen, Impulse: ");
  Serial.println(sent);
}

void setup() {
  digitalWrite(EN_PIN, HIGH);
  pinMode(EN_PIN, OUTPUT);
  digitalWrite(STEP_PIN, LOW);
  pinMode(STEP_PIN, OUTPUT);
  digitalWrite(DIR_PIN, LOW);
  pinMode(DIR_PIN, OUTPUT);
  Serial.begin(115200);
  delay(1200);
  Serial.println("Lastfreier Einzeltest: j/k = 200 Impulse, s = Stop, ? = Hilfe.");
  Serial.println("Vor j/k: Verkabelung, VREF und 12-V-Versorgung pruefen.");
}

void loop() {
  if (!Serial.available()) { delay(1); return; }
  const char command = Serial.read();
  if (command == 's' || command == 'S') disableMotor();
  else if (command == 'j') jog(false);
  else if (command == 'k') jog(true);
  else if (command == '?') Serial.println("j/k: je 200 Impulse. s: Stop. Keine Last montieren.");
}
