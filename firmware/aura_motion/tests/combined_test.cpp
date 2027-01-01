#define CONFIG_IDF_TARGET_ESP32C6 1
#define AURA_COMBINED_TEST 1
#include "../aura_motion.ino"

void sendKeys(const std::string &keys) {
  Serial.input.insert(Serial.input.end(), keys.begin(), keys.end());
  loop();
}

void tick(unsigned milliseconds) {
  for (unsigned i = 0; i < milliseconds; ++i) {
    fakeUs += 1000;
    loop();
  }
}

void checkIdle() {
  assert(!pan.armed && !tilt.armed);
  assert(pins[20] == HIGH && pins[2] == HIGH);
}

void checkLights() {
  assert(lower.count == 23 && !strcmp(lower.order, "GRB") && upper.count == 16 && !strcmp(upper.order, "GRB"));
  sendKeys("ur");
  assert(lights.back().first == 21 && lights.back().second.size() == 23 * 24 + 1);
  assert(lights.back().second[13].duration0 == 14);  // GRB, red = 4
  sendKeys("un24\r\ng+");
  assert(lower.count == 24 && lower.color[1] == 8);
  assert(lights.back().second.size() == 24 * 24 + 1);
  sendKeys("on6\nccw");
  assert(lights.back().first == 22 && lights.back().second.size() == 6 * 32 + 1);
  assert(upper.color[3] == 4 && lower.color[1] == 8);
  sendKeys("n129\nn0\nn3zj\n");
  assert(upper.count == 6);
  checkIdle();
  sendKeys("n2\nbf");
  const auto frames = lights.size();
  tick(200);
  assert(lights.size() > frames && topLight.breathing);
  sendKeys("ux");
  assert(lower.color[1] == 0 && topLight.breathing);
  sendKeys("on2s");
  assert(!enteringCount && !selectedMotor && !topLight.breathing);
  for (char side : {'u', 'o'}) {
    sendKeys(std::string(1, side) + "r+++++++");
    assert(selectedLight().level == 32);
    sendKeys("--------");
    assert(selectedLight().level == 1);
  }
  sendKeys(" ");
  for (auto index : {lights.size() - 2, lights.size() - 1}) {
    for (auto bit : lights[index].second) assert(!bit.level0 || bit.duration0 == 7);
  }
  checkIdle();
}

void checkMotor(char side, char profile, char direction, int pulses) {
  Axis &motor = side == 'u' ? pan : tilt;
  Axis &other = side == 'u' ? tilt : pan;
  rises.clear();
  sendKeys(std::string{side, 'r', profile, direction});
  checkIdle();
  sendKeys(std::string{'z', direction});
  assert(motor.armed && !other.armed && pins[other.enable] == HIGH);
  int peak = 0;
  for (unsigned i = 0; i < 5000 && motor.armed; ++i) {
    tick(1);
    peak = std::max(peak, abs(motor.position));
    assert(direction == 'j' ? motor.position <= 0 : motor.position >= 0);
    assert(pins[other.enable] == HIGH);
  }
  checkIdle();
  assert(motor.position == 0 && peak == pulses);
  int edges = 0;
  for (auto edge : rises) {
    assert(edge.first != other.step);
    if (edge.first == motor.step) ++edges;
  }
  assert(edges == 2 * pulses);
  assert((side == 'u' ? lower : upper).color[0] > 0);
}

int main() {
  setup();
  checkIdle();
  sendKeys("?u3jo2kuz3k");
  checkIdle();
  assert(lights.empty());
  checkLights();
  const int bottom[] = {26, 80, 133};
  const int top[] = {4, 8, 16};
  for (char p = '1'; p <= '3'; ++p) {
    for (char direction : {'j', 'k'}) {
      checkMotor('u', p, direction, bottom[p - '1']);
      checkMotor('o', p, direction, top[p - '1']);
    }
  }
  sendKeys("obfur3zj");
  tick(400);
  assert(pan.position < 0);
  sendKeys("suzj");
  checkIdle();
  const auto edges = rises.size();
  tick(2000);
  assert(!topLight.breathing && !selectedMotor && rises.size() == edges);
  puts("PASS: combined C6 bench, two independent LED outputs, all profiles, interlock and STOP.");
}
