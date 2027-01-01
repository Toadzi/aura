// One unloaded DS3225 position servo; MuseLab nanoESP32-C6.
// Arduino-ESP32 3.x. Wiring and procedure: docs/tests/ds3225_c6.md.
#include <Arduino.h>

constexpr uint8_t SERVO_PIN = 18; // GPIO number, NOT header position.
constexpr uint8_t PWM_BITS = 14;
constexpr uint32_t PWM_HZ = 50;
constexpr uint32_t PERIOD_US = 1000000 / PWM_HZ;
constexpr float MIN_US = 1400.0f, CENTER_US = 1500.0f, MAX_US = 1600.0f;
constexpr float WIDE_MIN_US = 1200.0f, WIDE_MAX_US = 1800.0f;
constexpr float HOLD_TEST_MIN_US = 1250.0f, HOLD_TEST_MAX_US = 1750.0f;
// About 180 degrees total ONLY under the uncalibrated 270 deg / 2000 us assumption.
// Keep clear of the nominal 500/2500 us endpoints; never use on attached head mechanics.
constexpr float HALF_TURN_MIN_US = 833.0f, HALF_TURN_MAX_US = 2167.0f;
constexpr uint32_t HOLD_TIMEOUT_MS = 20000, SESSION_TIMEOUT_MS = 120000;
bool enabled = false, moving = false;
float currentUs = CENTER_US, fromUs = CENTER_US, targetUs = CENTER_US;
float sweepMinUs = MIN_US, sweepMaxUs = MAX_US;
bool returnAcross = false;
uint8_t stage = 0;
uint32_t legMs = 10000, legStarted = 0, armedAt = 0;
uint32_t holdStarted = 0, lastUpdate = 0;
uint32_t holdTimeoutMs = HOLD_TIMEOUT_MS;

void disableServo() {
  moving = false;
  if (enabled) {
    ledcWrite(SERVO_PIN, 0);
    ledcDetach(SERVO_PIN);
  }
  enabled = false;
  pinMode(SERVO_PIN, OUTPUT);
  digitalWrite(SERVO_PIN, LOW);
  // No-pulse behaviour is servo-dependent. Supply removal guarantees off.
}

bool writePulse(float pulseUs) {
  pulseUs = constrain(pulseUs, HALF_TURN_MIN_US, HALF_TURN_MAX_US);
  const uint32_t duty = static_cast<uint32_t>(
      pulseUs * (1UL << PWM_BITS) / PERIOD_US + 0.5f);
  if (!ledcWrite(SERVO_PIN, duty)) {
    disableServo();
    Serial.println("PWM error: switch off servo supply.");
    return false;
  }
  currentUs = pulseUs; // Command only: actual shaft position is unknown.
  return true;
}

void help() {
  Serial.println("AURA DS3225 v4 - bounded position-servo tests");
  Serial.println("a: enable at centre; first motion may be FAST!");
  Serial.println("1/2/3: small 1400-1600 us sweep, 3/10/30 seconds per leg");
  Serial.println("4: WIDE 1200-1800 us sweep, 1.5 seconds per leg (4.5 s total)");
  Serial.println("5: 833-2167 us out AND back, 3 s per leg (12 s total)");
  Serial.println("   About 180 deg total span ONLY for assumed 270-deg servo; not calibrated.");
  Serial.println("6: 1250-1750 us sweep, 1.5 s per leg, then HOLD 5 s and PWM off");
  Serial.println("s: hold last command; x: remove PWM; ?: help");
  Serial.println("POWER SWITCH is physical stop. Hold 20 s / session 120 s max.");
}

void startLeg(float target, uint32_t now) {
  fromUs = currentUs;
  targetUs = target;
  legStarted = lastUpdate = now;
  moving = true;
}

void handleCommand(char command) {
  const uint32_t now = millis();
  if (command == 'x') {
    disableServo();
    Serial.println("PWM off. Switch off supply to guarantee no torque.");
    return;
  }
  if (command == '?') { help(); return; }
  if (command == 'a') {
    if (enabled) { Serial.println("Already enabled."); return; }
    if (!ledcAttach(SERVO_PIN, PWM_HZ, PWM_BITS)) {
      disableServo();
      Serial.println("LEDC setup failed; no test started.");
      return;
    }
    enabled = true;
    if (!writePulse(CENTER_US)) return;
    armedAt = holdStarted = now;
    holdTimeoutMs = HOLD_TIMEOUT_MS;
    Serial.println("Centre commanded. Allow settling before 1/2/3/4/5/6.");
    return;
  }
  if (command == 's' && enabled) {
    moving = false;
    holdStarted = now;
    Serial.println("Holding last COMMAND, not measured shaft position.");
    return;
  }
  if (command >= '1' && command <= '6') {
    if (!enabled) { Serial.println("First enable with a."); return; }
    if (moving) { Serial.println("Sweep active; use s or x first."); return; }
    const bool wide = command == '4';
    const bool holdTest = command == '6';
    returnAcross = command == '5';
    holdTimeoutMs = holdTest ? 5000 : HOLD_TIMEOUT_MS;
    legMs = returnAcross ? 3000 : ((wide || holdTest) ? 1500 : (command == '1' ? 3000 : (command == '2' ? 10000 : 30000)));
    sweepMinUs = holdTest ? HOLD_TEST_MIN_US : (returnAcross ? HALF_TURN_MIN_US : (wide ? WIDE_MIN_US : MIN_US));
    sweepMaxUs = holdTest ? HOLD_TEST_MAX_US : (returnAcross ? HALF_TURN_MAX_US : (wide ? WIDE_MAX_US : MAX_US));
    stage = 0;
    startLeg(sweepMinUs, now);
    if (holdTest)
      Serial.println("HOLD TEST: 1250 -> 1750 -> 1500 us, then hold 5 s. One cycle only.");
    else if (returnAcross)
      Serial.println("HALF-TURN: 833 -> 2167 -> 833 -> 1500 us. One cycle only.");
    else
      Serial.println(wide
          ? "WIDE sweep: 1200 -> 1800 -> 1500 us. No automatic repeat."
          : "Sweep: 1400 -> 1600 -> 1500 us. No automatic repeat.");
  }
}

void setup() {
  disableServo(); // No pulses at boot, including without serial monitor.
  Serial.begin(115200);
  help();
}

void loop() {
  // Bounded input processing keeps timeouts and motion responsive.
  for (uint8_t n = 0; n < 16 && Serial.available(); ++n)
    handleCommand(static_cast<char>(Serial.read()));
  const uint32_t now = millis();
  if (enabled && (now - armedAt >= SESSION_TIMEOUT_MS ||
      (!moving && now - holdStarted >= holdTimeoutMs))) {
    disableServo();
    Serial.println("Timeout: PWM off. New test requires a.");
  }
  if (!enabled || !moving || now - lastUpdate < 20) return;
  lastUpdate = now;
  const uint32_t elapsed = now - legStarted;
  const float t = elapsed >= legMs ? 1.0f : float(elapsed) / legMs;
  const float eased = t * t * (3.0f - 2.0f * t);
  if (!writePulse(fromUs + (targetUs - fromUs) * eased)) return;
  if (elapsed < legMs) return;
  ++stage;
  if (stage == 1) startLeg(sweepMaxUs, now);
  else if (stage == 2) startLeg(returnAcross ? sweepMinUs : CENTER_US, now);
  else if (stage == 3 && returnAcross) startLeg(CENTER_US, now);
  else {
    moving = false;
    holdStarted = now;
    Serial.println(holdTimeoutMs == 5000
        ? "Complete; HOLD 5 s at centre, then automatic PWM off."
        : "Complete; listen to holding noise (20 s max).");
  }
}
