#pragma once

// Pulse counts are motor-side. Each cycle returns to the selected starting point.
struct BenchProfile {
  uint16_t panSteps, tiltSteps, panHz, tiltHz, acceleration;
  uint8_t cycles;
};

#ifdef AURA_COMBINED_TEST
// 3200 pulses/rev, 3:1 pan reduction. Tilt uses conservative motor-side distances.
constexpr BenchProfile benchProfiles[] = {
  {26,  4, 130,  90, 300, 1},
  {80,  8, 200, 110, 400, 1},
  {133, 16, 260, 140, 500, 1}
};
#else
constexpr BenchProfile benchProfiles[] = {
  {8,   4, 300, 160,  500, 1},
  {800, 800, 600, 600, 1200, 3},
  {1600, 1600, 1200, 1200, 2400, 5}
};
#endif

enum class BenchPhase { idle, outward, returning };
BenchPhase benchPhase = BenchPhase::idle;
Axis *selectedMotor = nullptr;
unsigned profileIndex = 0;
uint8_t cyclesLeft = 0;
int outwardTarget = 0;

#ifdef AURA_COMBINED_TEST
#include "bench_lights.h"
#endif

void benchHelp() {
#ifdef AURA_COMBINED_TEST
  Serial.printf("AURA Kombitest | u Sockel 3:1 / o oben | LED unten GPIO21, oben GPIO22\n"
                "Licht: r/g/b/w Farbe, +/- Helligkeit, f Atmen, x aus, c Farbfolge, n Anzahl + Enter.\n"
                "Motor: 1/2/3 Weg, z Mitte bestaetigen, j/k einmal hin und zurueck.\n"
                "s oder Leertaste: alles aus. ?: Hilfe. Winkel gelten bei 3200 Impulsen/U.\n");
#else
  Serial.printf("AURA Zweimotor-Test: unten STEP/DIR/EN 18/19/20, oben 0/1/%u.\n", tilt.enable);
  Serial.printf("Profile 2/3: NUR freie Motorwellen ohne angekoppelte Mechanik!\n"
                "u/o: unten/oben waehlen; 1 kurz (Standard), 2 lang, 3 schnell + lang.\n"
                "j/k: Fahrt starten, entgegengesetzte Startrichtungen. s oder Leertaste: Stopp.\n");
#endif
  for (unsigned i = 0; i < sizeof benchProfiles / sizeof benchProfiles[0]; ++i) {
    const auto &p = benchProfiles[i];
    Serial.printf("%u: %u Runden, unten %u / oben %u Impulse je Teilfahrt.\n",
                  i + 1, p.cycles, p.panSteps, p.tiltSteps);
  }
}

void benchStop(bool emergency) {
#ifdef AURA_COMBINED_TEST
  disable(pan);
  disable(tilt);
  if (emergency) lightsOff();
#else
  (void)emergency;
  stopAll();
#endif
  selectedMotor = nullptr;
  profileIndex = 0;
  cyclesLeft = 0;
  benchPhase = BenchPhase::idle;
}

void benchLeg(Axis &motor, BenchPhase phase, int target, uint32_t waitUs) {
  motor.start = motor.position;
  motor.target = target;
  digitalWrite(motor.dir, target > motor.position);
  motor.due = micros() + waitUs;
  benchPhase = phase;
}

void serviceBench() {
  while (Serial.available()) {
    const char key = Serial.read();
    if (key == 's' || key == 'S' || key == ' ') {
      benchStop(true);
      while (Serial.available()) Serial.read();
      Serial.printf("Stopp: beide Treiber aus.\n");
      return;
    }
    if (benchPhase != BenchPhase::idle) continue;
#ifdef AURA_COMBINED_TEST
    if (readPixelCount(key)) continue;
#endif
    if (key == '?') {
      benchHelp();
    } else if (key == 'u' || key == 'o') {
      selectedMotor = key == 'u' ? &pan : &tilt;
      profileIndex = 0;
#ifdef AURA_COMBINED_TEST
      pan.zeroed = tilt.zeroed = false;
      showLightSettings();
      Serial.printf("Profil 1. Licht mit r/g/b/w, Motor erst nach z.\n");
    } else if (selectedMotor && lightCommand(key)) {
      continue;
    } else if (selectedMotor && key == 'z') {
      selectedMotor->zeroed = true;
      Serial.printf("Mitte bestaetigt. j/k startet Profil %u.\n", profileIndex + 1);
#else
      Serial.printf("%s gewaehlt. Profil 1 aktiv. 2/3 waehlt laenger, j/k startet.\n", key == 'u' ? "Unten" : "Oben");
#endif
    } else if (selectedMotor && key >= '1' && key <= '3') {
      profileIndex = key - '1';
#ifdef AURA_COMBINED_TEST
      selectedMotor->zeroed = false;
      Serial.printf("Profil %u. Erst Mitte mit z bestaetigen.\n", profileIndex + 1);
#else
      Serial.printf("Profil %u gewaehlt. Bei 2/3 nur mit freier Welle starten (j/k).\n", profileIndex + 1);
#endif
    } else if (key == 'j' || key == 'k') {
      if (!selectedMotor) {
        Serial.printf("Zuerst u oder o waehlen.\n");
        continue;
      }
#ifdef AURA_COMBINED_TEST
      if (!selectedMotor->zeroed) {
        Serial.printf("Erst die mechanische Mitte mit z bestaetigen.\n");
        continue;
      }
#endif
      Axis &motor = *selectedMotor;
      const auto &p = benchProfiles[profileIndex];
      const bool lower = selectedMotor == &pan;
      outwardTarget = lower ? p.panSteps : p.tiltSteps;
      if (key == 'j') outwardTarget = -outwardTarget;
      cyclesLeft = p.cycles;
      motor.maxHz = lower ? p.panHz : p.tiltHz;
      motor.acceleration = p.acceleration;
      motor.position = 0;
      benchLeg(motor, BenchPhase::outward, outwardTarget, 200000);
      digitalWrite(motor.enable, LOW);
      motor.armed = true;
    }
  }

  if (benchPhase == BenchPhase::idle) {
#ifdef AURA_COMBINED_TEST
    updateLights();
#endif
    delay(1);
    return;
  }
  Axis &motor = *selectedMotor;
  serviceAxis(motor, micros());
  if (moving(motor)) return;
  if (benchPhase == BenchPhase::outward) {
    benchLeg(motor, BenchPhase::returning, 0, 300000);
  } else if (--cyclesLeft > 0) {
    benchLeg(motor, BenchPhase::outward, outwardTarget, 300000);
  } else {
    benchStop(false);
    Serial.printf("Test beendet. Beide Treiber aus.\n");
  }
}
