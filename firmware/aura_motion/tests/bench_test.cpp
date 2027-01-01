#define CONFIG_IDF_TARGET_ESP32C6 1
#define AURA_SERIAL_BENCH 1
#include "../aura_motion.ino"

void key(char c) {
  Serial.input.push_back(c);
  loop();
}
size_t pulseCount(int pin) {
  return std::count_if(rises.begin(), rises.end(), [pin](const auto &edge) { return edge.first == pin; });
}
void tick(unsigned count) {
  for (unsigned i = 0; i < count; ++i) {
    fakeUs += 1000;
    loop();
  }
}
void idle() {
  assert(!pan.armed && !tilt.armed && !selectedMotor);
  assert(pins[20] == HIGH && pins[2] == HIGH);
}
void testProfiles(char axis) {
  Axis &motor = axis == 'u' ? pan : tilt;
  Axis &other = axis == 'u' ? tilt : pan;
  uint64_t previousDuration = 0;
  uint64_t previousInterval = UINT64_MAX;
  for (char level : {'1', '2', '3'}) {
    const unsigned pulses = level == '1' ? (axis == 'u' ? 8 : 4) : level == '2' ? 800 : 1600;
    const unsigned cycles = level == '1' ? 1 : level == '2' ? 3 : 5;
    rises.clear();
    key(axis); key(level);
    assert(!motor.armed && !other.armed);
    key('j');
    const uint64_t start = fakeUs;
    uint64_t lastPulse = 0, shortestInterval = UINT64_MAX;
    unsigned count = 0;
    while (motor.armed) {
      fakeUs += 20;
      const auto before = rises.size();
      loop();
      assert(fakeUs - start < 60000000);
      assert(motor.position <= 0 && motor.position >= -int(pulses));
      if (rises.size() > before && rises[before].first == motor.step) {
        const auto time = rises[before].second;
        if (count % pulses != 0) shortestInterval = std::min(shortestInterval, time - lastPulse);
        lastPulse = time;
        ++count;
      }
    }
    const auto duration = fakeUs - start;
    assert(count == 2 * cycles * pulses && motor.position == 0);
    assert(pulseCount(other.step) == 0 && pulseCount(other.enable) == 0);
    assert(duration > previousDuration && shortestInterval < previousInterval);
    previousDuration = duration;
    previousInterval = shortestInterval;
    idle();
    printf("%c Profil %c: %.2f s, kuerzester Pulsabstand %llu us\n", axis, level,
           duration / 1e6, (unsigned long long)shortestInterval);
  }
  // Cancel a large profile during a later cycle. Inputs queued after STOP are discarded.
  key(axis); key('3'); key('k');
  while (cyclesLeft == 5) { fakeUs += 100; loop(); }
  Serial.input = {'s', axis, '3', 'j'};
  loop();
  idle();
  const auto stopped = pulseCount(motor.step);
  tick(1000);
  assert(stopped == pulseCount(motor.step));
}

int main() {
  setup();
  idle();
  for (char c : std::string("?j12345678k")) key(c);
  assert(!pulseCount(18) && !pulseCount(0));
  for (char axis : {'o', 'u'}) {
    Axis &motor = axis == 'u' ? pan : tilt;
    Axis &other = axis == 'u' ? tilt : pan;
    size_t expected = axis == 'u' ? 8 : 4;
    for (char dir : {'j', 'k'}) {
      rises.clear();
      key(axis);
      assert(!motor.armed && !other.armed);
      key(dir);
      assert(motor.armed && pins[other.enable] == HIGH);
      assert(pins[motor.dir] == (dir == 'k'));
      key(axis == 'u' ? 'o' : 'u'); key('j'); // Discard input during the run.
      tick(380);
      assert(pulseCount(motor.step) == expected && pins[motor.dir] == (dir == 'j'));
      tick(600);
      idle();
      assert(motor.position == 0 && pulseCount(motor.step) == 2 * expected);
      assert(!pulseCount(other.step) && !pulseCount(other.enable));
    }
    for (unsigned elapsed : {0, 215, 380, 605}) {
      rises.clear();
      key(axis); key('j');
      tick(elapsed);
      Serial.input = {'s', axis, 'k'};
      loop();
      const auto count = pulseCount(motor.step);
      tick(1000);
      idle();
      assert(pulseCount(motor.step) == count && !pulseCount(other.step));
    }
  }
  testProfiles('u'); testProfiles('o');
  puts("PASS: both motors individually, bounded round trips, direction, stop and idle.");
}
