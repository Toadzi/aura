#include <Arduino.h>
#include <esp32-hal-rmt.h>
#include <errno.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

struct Axis {
  uint8_t step, dir, enable;
  int32_t limitMdeg;
  uint16_t maxHz;
  int32_t ratio = 0, pulsesPerRev = 0;
  bool invert = false;
  bool zeroed = false, armed = false, homing = false, fast = false;
  int32_t position = 0, target = 0, start = 0;
  uint32_t due = 0;
  uint16_t acceleration = 500;  // STEP pulses/s²
};

#if defined(CONFIG_IDF_TARGET_ESP32C6)
constexpr const char *Board = "muse_c6";
Axis pan{18, 19, 20, 35000, 300};
Axis tilt{0, 1, 2, 10000, 160};
constexpr uint8_t LowerLed = 21, UpperLed = 22;
constexpr int TiltSwitchPin = 23;  // Taster gegen GND, interner Pull-up
#elif defined(CONFIG_IDF_TARGET_ESP32S3)
constexpr const char *Board = "xiao_s3";
Axis pan{1, 2, 4, 35000, 300};
Axis tilt{5, 6, 7, 10000, 160};
constexpr uint8_t LowerLed = 8, UpperLed = 9;
constexpr int TiltSwitchPin = -1;  // am XIAO noch nicht zugeordnet
#else
#error "AURA supports MuseLab nanoESP32-C6 or Seeed XIAO ESP32-S3"
#endif

struct Strip {
  uint8_t pin;
  uint16_t count = 0;
  const char *order = "GRB";
  uint8_t color[4] = {};
  bool initialized = false, dirty = false;
};

#ifdef AURA_COMBINED_TEST
// Unterer Streifen am Aufbau gemessen (docs/tests/kombitest_led_2026-12-19.md): 23 Pixel, GRB.
// Oberer Streifen: 16 Pixel, GRB (gleiches Protokoll, Test 22.12.2026).
Strip lower{LowerLed, 23, "GRB"}, upper{UpperLed, 16, "GRB"};
#else
Strip lower{LowerLed}, upper{UpperLed};
#endif
constexpr uint32_t WatchdogMs = 1200;
// Startfahrt: Der vordere Anschlag liegt rund 25° unter der Mitte (am Aufbau in
// 1°-Schritten nach Augenmaß eingestellt, 26.12.2026). HOME TILT hebt den Kopf um 25°. Ohne Strom sinkt er
// nicht immer bis zum Anschlag, deshalb vorher von Hand anlegen.
constexpr int32_t HomeMdeg = 25000;
constexpr int32_t HomeRatio = 1, HomePulsesPerRev = 3200;
constexpr uint16_t HomeHz = 80;  // 9°/s
// FAST PAN: schnelle Schwünge nur unten, Ziel und Start innerhalb von ±10°
// (am 28.12.2026 für beaufsichtigte Tests freigegeben, docs/FAHRGRENZEN.md).
constexpr int32_t FastMdeg = 10000;
constexpr uint16_t FastHz = 600, FastAcceleration = 2000;
constexpr size_t TxBufferBytes = 2048;
constexpr uint16_t MaxPixels = 128;
constexpr uint8_t MaxChannel = 64;
// Je Streifen ein Puffer, weil der Treiber im Hintergrund daraus sendet.
rmt_data_t lowerSymbols[MaxPixels * 32 + 1], upperSymbols[MaxPixels * 32 + 1];
constexpr int32_t LedWindowUs = 1500;  // LED-Daten nur mit so viel Zeit bis zum nächsten Schritt
uint32_t lastPing = 0;
bool session = false;
char input[120];
size_t used = 0;
bool discard = false;

// Nur Anzeige im STATUS. Fahrten reagieren noch nicht auf den Taster.
constexpr uint32_t DebounceMs = 10;
struct Button {
  int pin;
  bool raw = false, pressed = false;
  uint32_t changed = 0, presses = 0, edges = 0;
};
Button tiltSwitch{TiltSwitchPin};

void initButton(Button &button) {
  if (button.pin < 0) return;
  pinMode(button.pin, INPUT_PULLUP);
  delayMicroseconds(50);
  button.raw = button.pressed = digitalRead(button.pin) == LOW;
}
void serviceButton(Button &button, uint32_t now) {
  if (button.pin < 0) return;
  const bool raw = digitalRead(button.pin) == LOW;
  if (raw != button.raw) {
    button.raw = raw;
    button.changed = now;
    ++button.edges;
  } else if (raw != button.pressed && now - button.changed >= DebounceMs) {
    button.pressed = raw;
    if (raw) ++button.presses;
  }
}

void disable(Axis &axis) {
  digitalWrite(axis.enable, HIGH);
  digitalWrite(axis.step, LOW);
  axis.armed = false;
  axis.zeroed = false;
  axis.homing = axis.fast = false;
  axis.target = axis.position;
}
bool moving(const Axis &axis) { return axis.armed && axis.target != axis.position; }

void clear(Strip &strip) {
  memset(strip.color, 0, sizeof(strip.color));
  strip.dirty = strip.initialized && strip.count;
}
void stopAll() {
  disable(pan);
  disable(tilt);
  clear(lower);
  clear(upper);
}

int32_t limitSteps(const Axis &axis) {
  return int64_t(axis.limitMdeg) * axis.ratio * axis.pulsesPerRev / 360000;
}

int32_t stepsFor(const Axis &axis, int32_t mdeg) {
  const int64_t n = int64_t(mdeg) * axis.ratio * axis.pulsesPerRev;
  const int32_t nearest = n >= 0 ? (n + 180000) / 360000 : (n - 180000) / 360000;
  return constrain(nearest, -limitSteps(axis), limitSteps(axis));
}

void serviceAxis(Axis &axis, uint32_t now) {
  if (!moving(axis) || int32_t(now - axis.due) < 0) return;
  const int32_t direction = axis.target > axis.position ? 1 : -1;
  const uint32_t edge = min(abs(axis.position - axis.start), abs(axis.target - axis.position) - 1);
  const uint16_t top = axis.homing ? HomeHz : axis.fast ? FastHz : axis.maxHz;
  const uint16_t acceleration = axis.fast ? FastAcceleration : axis.acceleration;
  const float frequency = fminf(top, sqrtf(70.0f * 70.0f + 2.0f * acceleration * edge));
  digitalWrite(axis.step, HIGH);
  delayMicroseconds(5);
  digitalWrite(axis.step, LOW);
  axis.position += direction;
  axis.due = now + uint32_t(ceilf(1000000.0f / frequency));
}

bool initStrip(Strip &strip) {
  if (strip.initialized) return true;
  if (!rmtInit(strip.pin, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 20000000)) return false;
  strip.initialized = rmtSetEOT(strip.pin, LOW);
  return strip.initialized;
}

size_t encodeStrip(const Strip &strip, rmt_data_t *symbols) {
  size_t cursor = 0;
  for (uint16_t i = 0; i < strip.count; ++i) {
    for (const char *component = strip.order; *component; ++component) {
      size_t channel = *component == 'R' ? 0 : *component == 'G' ? 1 : *component == 'B' ? 2 : 3;
      for (uint8_t mask = 0x80; mask; mask >>= 1) {
        const bool one = strip.color[channel] & mask;
        rmt_data_t &bit = symbols[cursor++];
        bit.level0 = 1;
        bit.level1 = 0;
        bit.duration0 = one ? 14 : 7;  // 20 MHz tick, 800 kHz LED data
        bit.duration1 = one ? 11 : 18;
      }
    }
  }
  rmt_data_t &reset = symbols[cursor++];
  reset.val = 0;
  reset.duration0 = 3200;
  reset.duration1 = 3200;
  return cursor;
}

rmt_data_t *symbolsOf(const Strip &strip) { return &strip == &lower ? lowerSymbols : upperSymbols; }

void reportStrip(const Strip &strip, bool sent) {
  if (!sent) Serial.printf("{\"event\":\"led_error\",\"pin\":%u}\n", strip.pin);
}

// Wartet auf das Ende der Ausgabe, nur bei ruhenden Achsen verwenden.
void serviceStrip(Strip &strip) {
  if (!strip.dirty) return;
  strip.dirty = false;
  for (int i = 0; i < 30 && !rmtTransmitCompleted(strip.pin); ++i) delay(1);
  rmt_data_t *symbols = symbolsOf(strip);
  reportStrip(strip, rmtWrite(strip.pin, symbols, encodeStrip(strip, symbols), 30));
}

// Sendet im Hintergrund, auch während einer Fahrt. Läuft die vorige Ausgabe noch,
// bleibt der Streifen vorgemerkt und der neueste Farbwert folgt danach.
void serviceStripAsync(Strip &strip) {
  if (!strip.dirty || !rmtTransmitCompleted(strip.pin)) return;
  strip.dirty = false;
  rmt_data_t *symbols = symbolsOf(strip);
  reportStrip(strip, rmtWriteAsync(strip.pin, symbols, encodeStrip(strip, symbols)));
}

bool timeForLeds(const Axis &axis) {
  return !moving(axis) || int32_t(axis.due - micros()) > LedWindowUs;
}

bool number(const char *token, long low, long high, long &value) {
  if (!token || !*token) return false;
  char *end;
  errno = 0;
  value = strtol(token, &end, 10);
  return errno == 0 && !*end && value >= low && value <= high;
}
void reply(long id, const char *error = nullptr) {
  if (error) Serial.printf("{\"id\":%ld,\"ok\":false,\"error\":\"%s\"}\n", id, error);
  else Serial.printf("{\"id\":%ld,\"ok\":true}\n", id);
}
const char *jsonBool(bool value) { return value ? "true" : "false"; }
void status(long id) {
  Serial.printf("{\"id\":%ld,\"ok\":true,\"protocol\":1,\"board\":\"%s\","
                "\"pan\":{\"steps\":%ld,\"armed\":%s,\"zeroed\":%s,\"moving\":%s,\"ratio\":%ld,\"pulses_per_rev\":%ld,\"inverted\":%s},"
                "\"tilt\":{\"steps\":%ld,\"armed\":%s,\"zeroed\":%s,\"moving\":%s,\"ratio\":%ld,\"pulses_per_rev\":%ld,\"inverted\":%s},"
                "\"tilt_switch\":{\"pressed\":%s,\"presses\":%lu,\"edges\":%lu},"
                "\"lower_pixels\":%u,\"upper_pixels\":%u,\"led_while_moving\":true}\n",
                id, Board, (long)pan.position, jsonBool(pan.armed), jsonBool(pan.zeroed), jsonBool(moving(pan)),
                (long)pan.ratio, (long)pan.pulsesPerRev, jsonBool(pan.invert),
                (long)tilt.position, jsonBool(tilt.armed), jsonBool(tilt.zeroed), jsonBool(moving(tilt)),
                (long)tilt.ratio, (long)tilt.pulsesPerRev, jsonBool(tilt.invert),
                jsonBool(tiltSwitch.pressed), (unsigned long)tiltSwitch.presses, (unsigned long)tiltSwitch.edges,
                lower.count, upper.count);
}

void handle(char *line) {
  char *save;
  long id = 0;
  if (!number(strtok_r(line, " ", &save), 1, 2147483647L, id)) {
    reply(0, "bad_id");
    return;
  }
  const char *cmd = strtok_r(nullptr, " ", &save);
  const char *args[6];
  size_t n = 0;
  while (const char *token = strtok_r(nullptr, " ", &save)) {
    if (n == 6) { reply(id, "bad_arguments"); return; }
    args[n++] = token;
  }
  if (!cmd) { reply(id, "bad_command"); return; }
  if (!strcmp(cmd, "STOP") && n == 0) { stopAll(); reply(id); return; }
  if (!strcmp(cmd, "HELLO") && n == 0) {
    stopAll(); session = true; lastPing = millis(); status(id); return;
  }
  if (!session) { reply(id, "hello_required"); return; }
  if (!strcmp(cmd, "PING") && n == 0) { lastPing = millis(); reply(id); return; }
  if (!strcmp(cmd, "STATUS") && n == 0) { status(id); return; }
  Axis *axis = n && !strcmp(args[0], "PAN") ? &pan : n && !strcmp(args[0], "TILT") ? &tilt : nullptr;
  if (!strcmp(cmd, "AXIS_CFG") && n == 4 && axis) {
    long ratio, pulses, inverted;
    if (axis->armed) { reply(id, "axis_armed"); return; }
    if (!number(args[1], 1, 3, ratio) || !number(args[2], 200, 51200, pulses) ||
        !number(args[3], 0, 1, inverted)) { reply(id, "bad_axis_config"); return; }
    axis->ratio = ratio;
    axis->pulsesPerRev = pulses;
    axis->invert = inverted;
    axis->zeroed = false;
    reply(id); return;
  }
  if (!strcmp(cmd, "ZERO") && n == 1 && axis) {
    if (axis->armed) { reply(id, "axis_armed"); return; }
    axis->start = axis->target = axis->position = 0;
    axis->zeroed = true;
    reply(id); return;
  }
  if (!strcmp(cmd, "ARM") && n == 1 && axis) {
    if (!axis->pulsesPerRev) { reply(id, "axis_config_required"); return; }
    if (!axis->zeroed) { reply(id, "zero_required"); return; }
    if (!axis->armed) {
      axis->due = micros() + 200000;
      digitalWrite(axis->enable, LOW);
      axis->armed = true;
    }
    reply(id); return;
  }
  // Nur vom vorderen Anschlag aus. Der Zähler startet bei -25° und endet bei 0, danach
  // gelten die normalen Grenzen. Ob der Kopf wirklich dort steht, erkennt der ESP nicht.
  if (!strcmp(cmd, "HOME") && n == 1 && axis) {
    if (axis != &tilt) { reply(id, "home_unsupported"); return; }
    if (axis->armed) { reply(id, "axis_armed"); return; }
    if (axis->ratio != HomeRatio || axis->pulsesPerRev != HomePulsesPerRev || axis->invert) {
      reply(id, "home_config_required"); return;
    }
    axis->start = axis->position = -(HomeMdeg * HomeRatio * HomePulsesPerRev / 360000);
    axis->target = 0;
    axis->zeroed = axis->homing = true;
    digitalWrite(axis->dir, HIGH);
    axis->due = micros() + 200000;
    digitalWrite(axis->enable, LOW);
    axis->armed = true;
    reply(id); return;
  }
  const bool fast = !strcmp(cmd, "FAST");
  if ((fast || !strcmp(cmd, "MOVE")) && n == 2 && axis) {
    long angle;
    if (fast && axis != &pan) { reply(id, "fast_unsupported"); return; }
    const int32_t limit = fast ? FastMdeg : axis->limitMdeg;
    if (!number(args[1], -limit, limit, angle)) { reply(id, "outside_limit"); return; }
    if (!axis->armed) { reply(id, "axis_disarmed"); return; }
    if (moving(*axis)) { reply(id, "axis_busy"); return; }
    if (fast && abs(axis->position) > abs(stepsFor(*axis, FastMdeg))) { reply(id, "outside_limit"); return; }
    axis->homing = false;
    axis->fast = fast;
    axis->start = axis->position;
    axis->target = stepsFor(*axis, angle);
    digitalWrite(axis->dir, (axis->target > axis->position) != axis->invert);
    const uint32_t now = micros();
    if (int32_t(axis->due - now) < 20) axis->due = now + 20;
    reply(id); return;
  }
  Strip *strip = n && !strcmp(args[0], "LOWER") ? &lower : n && !strcmp(args[0], "UPPER") ? &upper : nullptr;
  if (!strcmp(cmd, "LED_CFG") && n == 3 && strip) {
    long count;
    if (!number(args[1], 1, MaxPixels, count)) { reply(id, "bad_pixel_count"); return; }
    const char *order = !strcmp(args[2], "GRB") ? "GRB" :
                        !strcmp(args[2], "RGB") ? "RGB" :
                        !strcmp(args[2], "GRBW") ? "GRBW" : nullptr;
    if (!order) { reply(id, "bad_pixel_order"); return; }
    if (moving(pan) || moving(tilt)) { reply(id, "axis_busy"); return; }
    if (!initStrip(*strip)) { reply(id, "led_setup_failed"); return; }
    clear(*strip); serviceStrip(*strip);
    strip->count = uint16_t(count);
    strip->order = order;
    clear(*strip); reply(id); return;
  }
  if (!strcmp(cmd, "LED") && (n == 4 || n == 5) && strip) {
    if (!strip->initialized) { reply(id, "led_config_required"); return; }
    if (n != 1 + strlen(strip->order)) { reply(id, "bad_color"); return; }
    uint8_t rgbw[4] = {};
    for (size_t i = 1; i < n; ++i) {
      long value;
      if (!number(args[i], 0, MaxChannel, value)) { reply(id, "bad_color"); return; }
      rgbw[i-1] = uint8_t(value);
    }
    memcpy(strip->color, rgbw, sizeof rgbw);
    strip->dirty = true;
    reply(id); return;
  }
  reply(id, "bad_command");
}

#ifdef AURA_COMBINED_TEST
#define AURA_SERIAL_BENCH
#endif

#ifdef AURA_SERIAL_BENCH
#ifndef CONFIG_IDF_TARGET_ESP32C6
#error "The two-motor serial bench requires the MuseLab C6"
#endif
#include "serial_bench.h"
#endif

void setup() {
  for (Axis *axis : {&pan, &tilt}) {
    digitalWrite(axis->enable, HIGH);
    pinMode(axis->enable, OUTPUT);
    digitalWrite(axis->enable, HIGH);
    for (const auto pin : {axis->step, axis->dir}) {
      digitalWrite(pin, LOW);
      pinMode(pin, OUTPUT);
    }
  }
  initButton(tiltSwitch);
  // Mit den voreingestellten 256 Byte blieb STATUS (rund 390 Byte) im USB-Treiber
  // gelegentlich stecken und hielt loop() an.
  Serial.setTxBufferSize(TxBufferBytes);
  Serial.setTxTimeoutMs(5);
  Serial.begin(115200);
#ifdef AURA_SERIAL_BENCH
  benchHelp();
#endif
}

void loop() {
#ifdef AURA_SERIAL_BENCH
  serviceBench();
#else
  if (session && uint32_t(millis() - lastPing) >= WatchdogMs) {
    stopAll();
    session = false;
  }
  for (int i = 0; i < 32 && Serial.available(); ++i) {
    const char c = Serial.read();
    if (c == '\n') {
      if (!discard && used) { input[used] = '\0'; handle(input); }
      used = 0;
      discard = false;
    } else if (c != '\r' && !discard) {
      if (used == sizeof(input) - 1 || c < ' ' || c > '~') discard = true;
      else input[used++] = c;
    }
  }
  serviceButton(tiltSwitch, millis());
  serviceAxis(pan, micros());
  serviceAxis(tilt, micros());
  for (Strip *strip : {&lower, &upper})
    if (timeForLeds(pan) && timeForLeds(tilt)) serviceStripAsync(*strip);
  if (!moving(pan) && !moving(tilt) && !Serial.available()) delay(1);
#endif
}
