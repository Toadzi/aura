#pragma once

// Each strip retains its own settings when switching between lower and upper.
struct BenchLight {
  Strip &strip;
  uint8_t level = 4;
  char color = 'x';
  bool breathing = false;
  uint32_t nextFrame = 0;
};

BenchLight bottomLight{lower}, topLight{upper};
bool enteringCount = false;
unsigned pendingCount = 0;

BenchLight &selectedLight() {
  return selectedMotor == &pan ? bottomLight : topLight;
}

void showLightSettings() {
  const BenchLight &light = selectedLight();
  const Strip &strip = light.strip;
  Serial.printf("%s | GPIO%u | %u Pixel | %s | Helligkeit %u/32\n",
                selectedMotor == &pan ? "Unten" : "Oben", strip.pin,
                strip.count ? strip.count : 1, strip.order, light.level);
}

void renderLight(BenchLight &light) {
  Strip &strip = light.strip;
  if (!strip.count) strip.count = 1;
  if (!initStrip(strip)) {
    Serial.printf("LED-Fehler an GPIO%u: RMT-Initialisierung fehlgeschlagen.\n", strip.pin);
    light.breathing = false;
    return;
  }
  clear(strip);
  unsigned value = light.level;
  if (light.breathing) {
    const uint32_t now = millis();
    const unsigned phase = now % 3000;
    value = value * (phase < 1500 ? phase : 3000 - phase) / 1500;
    light.nextFrame = now + 40;
  }
  switch (light.color) {
    case 'r': strip.color[0] = value; break;
    case 'g': strip.color[1] = value; break;
    case 'b': strip.color[2] = value; break;
    case 'w':
      if (strlen(strip.order) == 4) strip.color[3] = value;
      else strip.color[0] = strip.color[1] = strip.color[2] = value;
      break;
  }
  serviceStrip(strip);
}

void updateLights() {
  // Avoid blocking the step generator on a synchronous RMT write.
  for (BenchLight *light : {&bottomLight, &topLight}) {
    if (light->breathing && int32_t(millis() - light->nextFrame) >= 0)
      renderLight(*light);
  }
}

void lightsOff() {
  enteringCount = false;
  for (BenchLight *light : {&bottomLight, &topLight}) {
    light->color = 'x';
    light->breathing = false;
    clear(light->strip);
    serviceStrip(light->strip);
  }
}

bool readPixelCount(char key) {
  if (!enteringCount) return false;
  if (key >= '0' && key <= '9') {
    if (pendingCount <= MaxPixels) pendingCount = pendingCount * 10 + (key - '0');
    return true;
  }
  // Reject the whole entry on malformed input. Never interpret it as a motor key.
  if (key != '\r' && key != '\n') {
    pendingCount = MaxPixels + 1;
    return true;
  }
  enteringCount = false;
  if (!pendingCount || pendingCount > MaxPixels) {
    Serial.printf("Ungueltige Anzahl. Bitte n, 1 bis %u und Enter.\n", MaxPixels);
    return true;
  }
  Strip &strip = selectedLight().strip;
  strip.count = pendingCount;
  showLightSettings();
  return true;
}

bool lightCommand(char key) {
  BenchLight &light = selectedLight();
  Strip &strip = light.strip;
  switch (key) {
    case 'n':
    case 'c':
      // Blank the old length/order before shrinking or switching RGB/RGBW.
      light.color = 'x';
      light.breathing = false;
      clear(strip);
      serviceStrip(strip);
      if (key == 'n') {
        pendingCount = 0;
        enteringCount = true;
        Serial.printf("Pixelanzahl 1 bis %u eingeben und Enter druecken. s bricht ab.\n", MaxPixels);
      } else {
        if (!strcmp(strip.order, "GRB")) strip.order = "RGB";
        else if (!strcmp(strip.order, "RGB")) strip.order = "GRBW";
        else strip.order = "GRB";
        showLightSettings();
      }
      return true;
    case 'r': case 'g': case 'b': case 'w': case 'x':
      light.color = key;
      light.breathing = false;
      break;
    case '+':
      if (light.level < 32) light.level *= 2;
      break;
    case '-':
      if (light.level > 1) light.level /= 2;
      break;
    case 'f':
      if (light.color == 'x') light.color = 'w';
      light.breathing = !light.breathing;
      break;
    default:
      return false;
  }
  selectedMotor->zeroed = false;
  renderLight(light);
  showLightSettings();
  return true;
}
