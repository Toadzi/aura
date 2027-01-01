// AURA: unloaded single-axis bench test, MuseLab nanoESP32-C6 + S2209 V4.0.
// Wiring/current-limit prerequisites: elektronik/schaltplaene/nema17_c6_loetliste.md.
// Arduino IDE: ESP32C6 Dev Module, Arduino-ESP32 3.x, USB CDC On Boot enabled.
// Monitor: 115200 baud. GPIO numbers refer to header labels, not pin positions.
// v3: finite 90/180 degree round trips, including 135/180 deg/s bench profiles.
// Angles assume 1.8 degree full steps and MS1=MS2=HIGH (1/16). No position feedback.
// No Wi-Fi, UART configuration, homing, angle tracking or automatic startup.
// EN needs an external 10 kOhm pull-up to VIO for reset/upload safety.
#include <Arduino.h>
#include <math.h>

constexpr uint8_t STEP_PIN = 18; // C6 header GPIO18
constexpr uint8_t DIR_PIN = 19;  // C6 header GPIO19
constexpr uint8_t EN_PIN = 20;   // C6 header GPIO20; HIGH disables driver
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

// Approximate maximum speeds: 15, 45, 90, 135, 180 deg/s at 3200 pulses/rev.
constexpr uint16_t PROFILE_HZ[] = {133, 400, 800, 1200, 1600};
constexpr float START_HZ = 100.0f;
constexpr float ACCEL_HZ_PER_S = 800.0f;
constexpr float FAST_ACCEL_HZ_PER_S = 2400.0f;

uint32_t profilePeriod(uint16_t i, uint16_t pulses, uint16_t maxHz, float acceleration) {
  const uint16_t remaining = pulses - 1 - i;
  const uint16_t edge = i < remaining ? i : remaining;
  const float rampHz = sqrtf(START_HZ * START_HZ + 2.0f * acceleration * edge);
  const float hz = rampHz < maxHz ? rampHz : maxHz;
  return uint32_t(ceilf(1000000.0f / hz));
}

bool moveLeg(bool direction, uint16_t pulses, uint16_t maxHz, float acceleration, uint16_t &sent) {
  digitalWrite(DIR_PIN, direction ? HIGH : LOW);
  // Explicit direction setup time; also accepts Stop before the first pulse.
  if (!waitOrStop(20)) return false;
  for (uint16_t i = 0; i < pulses; ++i) {
    if (stopRequested()) return false;
    const uint32_t period = profilePeriod(i, pulses, maxHz, acceleration);
    digitalWrite(STEP_PIN, HIGH);
    delayMicroseconds(HIGH_US);
    digitalWrite(STEP_PIN, LOW);
    ++sent;
    if (!waitOrStop(period - HIGH_US)) return false;
  }
  return true;
}

void roundTrip(uint8_t mode) {
  // Only eight fixed profiles; no arbitrary or unbounded motion commands.
  if (mode < 1 || mode > 8) return;
  const uint16_t pulses = mode <= 3 ? 800 : 1600;
  const uint16_t maxHz = PROFILE_HZ[mode <= 6 ? (mode - 1) % 3 : mode - 4];
  const float acceleration = mode <= 6 ? ACCEL_HZ_PER_S : FAST_ACCEL_HZ_PER_S;
  Serial.print("Profil "); Serial.print(mode);
  Serial.print(": hin/zurueck, Impulse je Richtung: "); Serial.println(pulses);
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(DIR_PIN, LOW);
  digitalWrite(EN_PIN, LOW);
  uint16_t outward = 0, backward = 0;
  bool completed = waitOrStop(200000);
  if (completed) completed = moveLeg(false, pulses, maxHz, acceleration, outward);
  // Hold briefly between legs. Never return automatically after a Stop.
  if (completed) completed = waitOrStop(500000);
  if (completed) completed = moveLeg(true, pulses, maxHz, acceleration, backward);
  disableMotor();
  Serial.print(completed ? "Fertig" : "Abgebrochen (keine automatische Rueckfahrt)");
  Serial.print(", hin: "); Serial.print(outward);
  Serial.print(", zurueck: "); Serial.println(backward);
  Serial.println("Treiber aus. Neuer Befehl erforderlich.");
}

void printHelp() {
  Serial.println("AURA NEMA17 v3 - NUR freier, befestigter Motor ohne Aufbau!");
  Serial.println("1/2/3: ca. 90 Grad hin + zurueck, langsam/mittel/schnell.");
  Serial.println("4/5/6: ca. 180 Grad hin + zurueck, langsam/mittel/schnell.");
  Serial.println("Tempo maximal ca. 15/45/90 Grad/s, mit Anfahr-/Bremsrampe.");
  Serial.println("7/8: ca. 180 Grad hin + zurueck, maximal ca. 135/180 Grad/s.");
  Serial.println("Winkel nur bei 1.8 Grad und 1/16; keine Positionsrueckmeldung.");
  Serial.println("j/k: kleiner Jog (200 Impulse). s: sofort abbrechen, Treiber aus.");
  Serial.println("?: Hilfe. Keine automatische Fahrt; nach Ablauf kein Haltemoment.");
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
  printHelp();
}

void loop() {
  if (!Serial.available()) { delay(1); return; }
  const char command = Serial.read();
  if (command == 's' || command == 'S') {
    disableMotor(); Serial.println("Stop: Treiber aus.");
  }
  else if (command == 'j') jog(false);
  else if (command == 'k') jog(true);
  else if (command >= '1' && command <= '8') roundTrip(command - '0');
  else if (command == '?') printHelp();
}
