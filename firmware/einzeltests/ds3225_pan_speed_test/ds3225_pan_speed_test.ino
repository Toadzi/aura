// AURA: Testprogramm fuer horizontale Drehung (Pan) mit verschiedenen Geschwindigkeiten.
// One unloaded DS3225 position servo; MuseLab nanoESP32-C6, Signal an GPIO18.
// Arduino IDE: ESP32-Core 3.x (fuer C6 Pflicht), Board "ESP32C6 Dev Module",
// "USB CDC On Boot" aktiviert, Monitor 115200 Baud, Zeilenende "Neue Zeile".
// Keine Zusatzbibliothek noetig: PWM direkt ueber LEDC.
//
// Versorgung: DS3225 braucht 4,8-6,8 V und zieht bis ca. 3 A (Blockierstrom).
// Eigenes Netzteil (z.B. 6 V / 3 A), NIE ueber den ESP32 versorgen.
// GND von Netzteil und ESP32 verbinden. Ohne Last testen.
//
// Befehle (jeweils mit Enter abschliessen):
//   <Winkel>    z.B. 30 oder -45 -> mit aktueller Geschwindigkeit dorthin fahren
//   v <Grad/s>  Geschwindigkeit setzen, z.B. v 7.5
//   + / -       naechste / vorherige Geschwindigkeitsstufe
//   l           Stufen auflisten
//   p           Pendel: zwischen -A und +A hin und her mit aktueller Geschwindigkeit
//   t           Geschwindigkeitstest: alle Stufen nacheinander durchfahren
//   a <Grad>    Amplitude A fuer Pendel und Test setzen, z.B. a 30
//   e           Rampe ein/aus (weich anfahren/bremsen oder konstante Geschwindigkeit)
//   c           zur Mitte (0 Grad)
//   s           Stop: anhalten, Servo haelt Position
//   r           Entspannen: kein Signal mehr
//   ?           Hilfe

#include <Arduino.h>
#include <math.h>

// ---------------- Einstellungen ----------------
constexpr uint8_t  SERVO_PIN       = 18;
constexpr uint32_t PWM_FREQ_HZ     = 50;      // 20 ms Periode
constexpr uint8_t  PWM_RES_BITS    = 14;      // ~1,2 us Aufloesung
// DS3225: 500-2500 us. Es gibt eine 180-Grad- und eine 270-Grad-Version.
constexpr float    SERVO_RANGE_DEG = 270.0f;  // 180.0f bei der 180-Grad-Version
constexpr float    PULSE_MIN_US    = 500.0f;  // Puls am linken Ende des Servobereichs
constexpr float    PULSE_MAX_US    = 2500.0f; // Puls am rechten Ende des Servobereichs
constexpr float    LIMIT_DEG       = 120.0f;  // Fahrbereich +/-; Abstand zu den Anschlaegen
constexpr uint32_t UPDATE_MS       = 20;      // = 1 PWM-Periode
constexpr uint16_t TEST_PAUSE_MS   = 1500;    // Pause zwischen Teststufen

// Geschwindigkeitsstufen in Grad/s (langsam -> schnell)
const float SPEEDS[] = {2, 5, 10, 20, 40, 80, 150};
constexpr size_t SPEED_COUNT = sizeof(SPEEDS) / sizeof(SPEEDS[0]);
constexpr size_t DEFAULT_SPEED_IDX = 3; // 20 Grad/s
// ------------------------------------------------

float currentDeg = 0.0f;
float startDeg = 0.0f;
float targetDeg = 0.0f;
float speedDegS = SPEEDS[DEFAULT_SPEED_IDX];
size_t speedIdx = DEFAULT_SPEED_IDX;
float amplitudeDeg = 45.0f;
bool easing = true;

uint32_t moveStartMs = 0;
uint32_t moveDurationMs = 0;
bool moving = false;
bool attached = false;

enum Mode { IDLE, PENDULUM, SPEEDTEST };
Mode mode = IDLE;
uint8_t leg = 0;            // Etappe innerhalb Pendel/Test
size_t testIdx = 0;         // aktuelle Teststufe
float savedSpeed = 0.0f;    // Geschwindigkeit vor dem Test
uint32_t pauseUntil = 0;
bool pausing = false;
uint32_t legStartMs = 0;    // fuer gemessene Fahrzeit

String inputLine;

// ---------------- PWM ----------------
void pwmAttach() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(SERVO_PIN, PWM_FREQ_HZ, PWM_RES_BITS);
#else
  ledcSetup(0, PWM_FREQ_HZ, PWM_RES_BITS);
  ledcAttachPin(SERVO_PIN, 0);
#endif
  attached = true;
}

void pwmWriteDuty(uint32_t duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(SERVO_PIN, duty);
#else
  ledcWrite(0, duty);
#endif
}

void writeAngle(float deg) {
  if (!attached) pwmAttach();
  const float half = SERVO_RANGE_DEG / 2.0f;
  const float pulseUs = PULSE_MIN_US + (deg + half) / SERVO_RANGE_DEG * (PULSE_MAX_US - PULSE_MIN_US);
  const float periodUs = 1000000.0f / PWM_FREQ_HZ;
  const uint32_t maxDuty = (1UL << PWM_RES_BITS) - 1;
  pwmWriteDuty(uint32_t(pulseUs / periodUs * maxDuty + 0.5f));
  currentDeg = deg;
}

// ---------------- Bewegung ----------------
float clampDeg(float d) {
  if (d < -LIMIT_DEG) return -LIMIT_DEG;
  if (d > LIMIT_DEG) return LIMIT_DEG;
  return d;
}

// Weiche Kurve 0..1 -> 0..1. Spitzengeschwindigkeit = 1,57 x Mittelwert.
float easeInOut(float t) {
  return 0.5f - 0.5f * cosf(PI * t);
}

void startMove(float target) {
  target = clampDeg(target);
  startDeg = currentDeg;
  targetDeg = target;
  const float distance = fabsf(targetDeg - startDeg);
  moveDurationMs = uint32_t(distance / speedDegS * 1000.0f);
  moveStartMs = millis();
  legStartMs = moveStartMs;
  // Auch bei Distanz 0 als Bewegung (Dauer 0) fuehren, damit Ablaeufe weiterlaufen.
  moving = true;
  if (distance >= 0.1f) {
    Serial.print("Fahre ");
    Serial.print(startDeg, 0);
    Serial.print(" -> ");
    Serial.print(targetDeg, 0);
    Serial.print(" Grad mit ");
    Serial.print(speedDegS, 1);
    Serial.print(" Grad/s, erwartet ");
    Serial.print(moveDurationMs / 1000.0f, 1);
    Serial.println(" s ...");
  }
}

void reportLeg();

// true, wenn die Bewegung gerade fertig geworden ist
bool updateMove() {
  static uint32_t lastUpdate = 0;
  if (!moving) return false;
  const uint32_t now = millis();
  if (now - lastUpdate < UPDATE_MS) return false;
  lastUpdate = now;

  const uint32_t elapsed = now - moveStartMs;
  if (elapsed >= moveDurationMs) {
    writeAngle(targetDeg);
    moving = false;
    if (fabsf(targetDeg - startDeg) >= 0.1f) reportLeg();
    return true;
  }
  float t = float(elapsed) / float(moveDurationMs);
  if (easing) t = easeInOut(t);
  writeAngle(startDeg + (targetDeg - startDeg) * t);
  return false;
}

// ---------------- Ausgabe ----------------
void printSpeed() {
  Serial.print("Geschwindigkeit: ");
  Serial.print(speedDegS, 1);
  Serial.print(" Grad/s");
  if (easing) {
    Serial.print(" (Spitze ");
    Serial.print(speedDegS * 1.571f, 1);
    Serial.print(", mit Rampe)");
  } else {
    Serial.print(" (konstant)");
  }
  Serial.println();
}

void printSpeeds() {
  Serial.print("Stufen (Grad/s):");
  for (size_t i = 0; i < SPEED_COUNT; ++i) {
    Serial.print(i == speedIdx ? " [" : " ");
    Serial.print(SPEEDS[i], 0);
    if (i == speedIdx) Serial.print("]");
  }
  Serial.println();
}

void printHelp() {
  Serial.println();
  Serial.println("AURA Pan-Geschwindigkeitstest: DS3225 an GPIO18, nanoESP32-C6");
  Serial.println("  <Winkel>  hinfahren      v <Grad/s> Geschwindigkeit");
  Serial.println("  + / -     Stufe hoch/runter  l  Stufen anzeigen");
  Serial.println("  p  Pendel (hin und her)  t  alle Stufen testen");
  Serial.println("  a <Grad>  Amplitude      e  Rampe ein/aus");
  Serial.println("  c Mitte | s Stop | r Entspannen | ? Hilfe");
  Serial.print  ("  Amplitude: +/-");
  Serial.print(amplitudeDeg, 0);
  Serial.print(" Grad, Bereich: +/-");
  Serial.print(LIMIT_DEG, 0);
  Serial.println(" Grad");
  printSpeed();
}

// ---------------- Ablaeufe ----------------
void stopAll() {
  if (mode == SPEEDTEST) speedDegS = savedSpeed;
  moving = false;
  pausing = false;
  mode = IDLE;
}

void announceTestStep() {
  Serial.print("Stufe ");
  Serial.print(testIdx + 1);
  Serial.print("/");
  Serial.print(SPEED_COUNT);
  Serial.print(": ");
  Serial.print(SPEEDS[testIdx], 0);
  Serial.println(" Grad/s");
}

void reportLeg() {
  const float seconds = (millis() - legStartMs) / 1000.0f;
  Serial.print("  fertig: ");
  Serial.print(startDeg, 0);
  Serial.print(" -> ");
  Serial.print(targetDeg, 0);
  Serial.print(" Grad in ");
  Serial.print(seconds, 2);
  Serial.println(" s");
}

// Pendel: -A -> +A -> -A ... ; Test: pro Stufe -A -> +A -> -A, Pause, naechste Stufe
void updateSequence(bool moveDone) {
  if (mode == IDLE) return;

  if (pausing) {
    if (int32_t(millis() - pauseUntil) < 0) return;
    pausing = false;
    if (mode == SPEEDTEST) {
      if (++testIdx >= SPEED_COUNT) {
        Serial.println("Geschwindigkeitstest fertig. Zurueck zur Mitte.");
        speedDegS = savedSpeed;
        mode = IDLE;
        startMove(0);
        return;
      }
      speedDegS = SPEEDS[testIdx];
      announceTestStep();
      leg = 1;
      startMove(amplitudeDeg); // steht bereits auf -A
    }
    return;
  }

  if (!moveDone) return;

  if (mode == PENDULUM) {
    leg = (leg == 1) ? 2 : 1;
    startMove(leg == 1 ? amplitudeDeg : -amplitudeDeg);
  } else { // SPEEDTEST
    if (leg == 0) { // Anfahrt fertig -> erste Teststufe
      speedDegS = SPEEDS[testIdx];
      announceTestStep();
      leg = 1;
      startMove(amplitudeDeg);
    }
    else if (leg == 1) { leg = 2; startMove(-amplitudeDeg); }
    else               { pausing = true; pauseUntil = millis() + TEST_PAUSE_MS; }
  }
}

void setSpeed(float v) {
  speedDegS = v;
  // Neue Geschwindigkeit sofort fuer laufende Bewegung uebernehmen
  if (moving) startMove(targetDeg);
  printSpeed();
}

// ---------------- Befehle ----------------
void handleCommand(String cmd) {
  cmd.trim();
  cmd.toLowerCase();
  cmd.replace(',', '.');
  if (cmd.length() == 0) return;

  if (cmd == "s") {
    stopAll();
    Serial.print("Stop bei ");
    Serial.print(currentDeg, 1);
    Serial.println(" Grad");
  } else if (cmd == "r") {
    stopAll();
    pwmWriteDuty(0);
    Serial.println("Servo entspannt. Naechster Fahrbefehl aktiviert ihn wieder.");
  } else if (cmd == "c") {
    stopAll();
    startMove(0);
  } else if (cmd == "?") {
    printHelp();
  } else if (cmd == "l") {
    printSpeeds();
  } else if (cmd == "+" || cmd == "-") {
    if (mode == SPEEDTEST) { Serial.println("Test laeuft. Erst mit s stoppen."); return; }
    if (cmd == "+" && speedIdx + 1 < SPEED_COUNT) ++speedIdx;
    if (cmd == "-" && speedIdx > 0) --speedIdx;
    setSpeed(SPEEDS[speedIdx]);
  } else if (cmd == "e") {
    easing = !easing;
    printSpeed();
  } else if (cmd == "p") {
    stopAll();
    mode = PENDULUM;
    leg = 0;
    Serial.print("Pendel +/-");
    Serial.print(amplitudeDeg, 0);
    Serial.println(" Grad. Mit + / - oder v Geschwindigkeit aendern, s = Stop.");
    printSpeed();
    startMove(-amplitudeDeg);
  } else if (cmd == "t") {
    stopAll();
    savedSpeed = speedDegS;
    mode = SPEEDTEST;
    testIdx = 0;
    leg = 0;
    Serial.print("Geschwindigkeitstest: je Stufe -");
    Serial.print(amplitudeDeg, 0);
    Serial.print(" -> +");
    Serial.print(amplitudeDeg, 0);
    Serial.print(" -> -");
    Serial.print(amplitudeDeg, 0);
    Serial.println(" Grad. s = Abbruch.");
    Serial.println("Anfahrt zur Startposition mit aktueller Geschwindigkeit.");
    startMove(-amplitudeDeg);
  } else if (cmd.startsWith("v")) {
    if (mode == SPEEDTEST) { Serial.println("Test laeuft. Erst mit s stoppen."); return; }
    const float v = cmd.substring(1).toFloat();
    if (v >= 0.5f && v <= 300.0f) setSpeed(v);
    else Serial.println("Beispiel: v 10  (erlaubt 0.5..300)");
  } else if (cmd.startsWith("a")) {
    const float a = cmd.substring(1).toFloat();
    if (a >= 5.0f && a <= LIMIT_DEG) {
      amplitudeDeg = a;
      Serial.print("Amplitude: +/-");
      Serial.print(amplitudeDeg, 0);
      Serial.println(" Grad (gilt ab naechster Etappe)");
    } else {
      Serial.print("Beispiel: a 30  (erlaubt 5..");
      Serial.print(LIMIT_DEG, 0);
      Serial.println(")");
    }
  } else {
    char *end = nullptr;
    const float deg = strtof(cmd.c_str(), &end);
    if (end == cmd.c_str() || *end != '\0') {
      Serial.println("Unbekannter Befehl. ? fuer Hilfe.");
      return;
    }
    if (clampDeg(deg) != deg) {
      Serial.print("Begrenzt auf ");
      Serial.print(clampDeg(deg), 0);
      Serial.println(" Grad");
    }
    stopAll();
    startMove(deg);
  }
}

void readSerial() {
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n' || c == '\r') {
      handleCommand(inputLine);
      inputLine = "";
    } else if (inputLine.length() < 32) {
      inputLine += c;
    }
  }
}

// ---------------- Setup / Loop ----------------
void setup() {
  Serial.begin(115200);
  delay(1200);
  // Beim Start springt der Servo einmal auf 0 Grad (keine Positionsrueckmeldung).
  writeAngle(0.0f);
  printHelp();
}

void loop() {
  readSerial();
  const bool done = updateMove();
  updateSequence(done);
}
