"""LED-Licht passend zu den Emotionen, über die Protokoll-Firmware des ESP32.

Sendet ausschliesslich LED-Befehle, keine Motorbefehle. Je Streifen leuchten alle
Pixel in derselben Farbe, mehr kann das Protokoll 1 nicht.
"""
from __future__ import annotations

import math
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable

# Am Aufbau ermittelt: docs/tests/kombitest_led_2026-12-19.md
STREIFEN = {"LOWER": (23, "GRB"), "UPPER": (16, "GRB")}
STUFE = 16        # Kanalwert (von 255) bei voller Helligkeit
STUFE_MAX = 24    # Vorläufig, die Streifen hängen am 5-V-Pin des ESP
UEBERGANG_S = 0.6
RATE_HZ = 25

SIGNAL_TAKT_S = 0.5       # zweimal je Sekunde, schnelleres Blitzen vermeiden
SIGNAL_BLINKEN = 3

AUS = (0.0, 0.0, 0.0)
WARM = (1.0, 0.62, 0.30)
BERNSTEIN = (1.0, 0.45, 0.0)
ORANGE = (1.0, 0.20, 0.0)
KORALLE = (1.0, 0.12, 0.16)
BLAU = (0.10, 0.30, 1.0)


def _mal(farbe, faktor):
    return tuple(k * faktor for k in farbe)


def _atmen(periode, tief=0.3):
    """Weich zwischen tief und 1, beginnt in der Mitte."""
    return lambda t: tief + (1 - tief) * (0.5 + 0.5 * math.sin(2 * math.pi * t / periode))


@dataclass(frozen=True)
class Licht:
    unten: tuple[float, float, float]
    oben: tuple[float, float, float]
    verlauf: Callable[[float], float] = lambda t: 1.0


# Perioden mit Bewegung entsprechen denen der Augen in augen.py.
LICHTER: dict[str, Licht] = {
    "neutral": Licht(_mal(WARM, 0.35), _mal(WARM, 0.35)),
    "schlafend": Licht(_mal(WARM, 0.35), AUS, _atmen(5.0, 0.0)),
    "muede": Licht(_mal(WARM, 0.3), _mal(WARM, 0.2), _atmen(4.5, 0.4)),
    "aufmerksam": Licht(_mal(WARM, 0.5), WARM),
    "neugierig": Licht(_mal(WARM, 0.4), _mal(WARM, 0.8), _atmen(3.6, 0.6)),
    "freude": Licht(_mal(BERNSTEIN, 0.8), WARM, _atmen(1.8, 0.7)),
    "lachen": Licht(BERNSTEIN, WARM, _atmen(1.4, 0.5)),
    "verliebt": Licht(KORALLE, KORALLE, _atmen(0.95, 0.4)),
    "zwinkern": Licht(_mal(WARM, 0.5), WARM),
    "ueberrascht": Licht(WARM, WARM, lambda t: 0.5 + 0.5 * math.exp(-2.5 * t)),
    "nachdenklich": Licht(_mal(WARM, 0.2), _mal(WARM, 0.7), _atmen(2.8, 0.3)),
    "verwirrt": Licht(_mal(WARM, 0.3), _mal(BERNSTEIN, 0.6), _atmen(2.2, 0.4)),
    "skeptisch": Licht(_mal(WARM, 0.2), _mal(WARM, 0.5)),
    "traurig": Licht(_mal(BLAU, 0.7), _mal(BLAU, 0.4), _atmen(4.0, 0.4)),
    "besorgt": Licht(_mal(BERNSTEIN, 0.4), _mal(BERNSTEIN, 0.5), _atmen(1.7, 0.5)),
    "veraergert": Licht(ORANGE, ORANGE),
    "hinweis": Licht(_mal(BERNSTEIN, 0.5), BERNSTEIN, _atmen(1.6, 0.25)),
}


def signal_an(seit):
    """Kurz dunkel, dreimal blinken, danach an bleiben."""
    return seit >= SIGNAL_BLINKEN * SIGNAL_TAKT_S or seit % SIGNAL_TAKT_S >= SIGNAL_TAKT_S / 2


class Lichtverlauf:
    """Farbwerte 0 bis 1 für (unten, oben) zu einer Zeit in Sekunden."""

    def __init__(self):
        self._name, self._start, self._von = None, 0.0, (AUS, AUS)

    def setze(self, name, t):
        LICHTER[name]                    # KeyError bei unbekanntem Namen
        if name != self._name:
            self._von = self.wert(t)
            self._name, self._start = name, t

    def wert(self, t):
        if self._name is None:
            return AUS, AUS
        licht, seit = LICHTER[self._name], max(0.0, t - self._start)
        a = min(1.0, seit / UEBERGANG_S)
        a = a * a * (3 - 2 * a)
        f = licht.verlauf(seit)
        return tuple(tuple(v * (1 - a) + z * f * a for v, z in zip(von, ziel))
                     for von, ziel in zip(self._von, (licht.unten, licht.oben)))


class Lichtsteuerung:
    """Gibt den Lichtverlauf in einem eigenen Thread aus, die Augen laufen ungebremst.

    link ist eine geöffnete AuraLink-Sitzung. Beim Schliessen der Sitzung sendet sie
    STOP, dadurch gehen die LEDs aus. Bei einem Fehler endet nur das Licht.
    """

    def __init__(self, link, stufe=STUFE):
        if not 1 <= stufe <= STUFE_MAX:
            raise ValueError(f"Lichtstufe muss zwischen 1 und {STUFE_MAX} liegen.")
        self._link, self._stufe = link, stufe
        self._verlauf, self._sperre = Lichtverlauf(), threading.Lock()
        self._ende = threading.Event()
        self._thread = threading.Thread(target=self._lauf, daemon=True)
        self._farben, self._neu = {}, False
        self._signal = None              # (Farbe, Beginn, Ende)
        self.fehler = None

    def setze(self, name):
        with self._sperre:
            self._verlauf.setze(name, time.monotonic())

    def waehle(self, farben, stufe=STUFE):
        """Feste Farben je Streifen (Kanäle 0 bis 1), ohne Eintrag gilt weiter die Emotion."""
        if not 1 <= stufe <= STUFE_MAX or not set(farben) <= set(STREIFEN):
            raise ValueError(f"Lichtstufe 1 bis {STUFE_MAX}, Streifen {', '.join(STREIFEN)}.")
        with self._sperre:
            self._farben, self._stufe = dict(farben), stufe

    def signal(self, farbe, dauer):
        """Beide Streifen blinken mit höchster erlaubter Stufe, danach gilt wieder das Licht von vorher."""
        jetzt = time.monotonic()
        with self._sperre:
            self._signal = farbe, jetzt, jetzt + dauer

    def auffrischen(self):
        """Nach einem STOP hat der ESP die Farben gelöscht: alles neu senden."""
        with self._sperre:
            self._neu = True

    def _lauf(self):
        zuletzt = {}
        try:
            while not self._ende.wait(1 / RATE_HZ):
                with self._sperre:
                    werte = [self._farben.get(ring, farbe) for ring, farbe in
                             zip(STREIFEN, self._verlauf.wert(time.monotonic()))]
                    stufe = self._stufe
                    if self._signal:
                        farbe, beginn, ende = self._signal
                        jetzt = time.monotonic()
                        if jetzt < ende:
                            werte = [farbe if signal_an(jetzt - beginn) else AUS] * len(STREIFEN)
                            stufe = STUFE_MAX
                        else:
                            self._signal = None
                    if self._neu:
                        zuletzt, self._neu = {}, False
                for ring, farbe in zip(STREIFEN, werte):
                    kanaele = tuple(min(stufe, max(0, round(k * stufe))) for k in farbe)
                    if zuletzt.get(ring) != kanaele:
                        self._link.set_light(ring, *kanaele)
                        zuletzt[ring] = kanaele
        except Exception as fehler:      # Verbindung weg: Augen sollen weiterlaufen
            self.fehler = fehler
            print(f"Licht aus, Verbindung zum ESP gestört: {fehler}", file=sys.stderr)

    def __enter__(self):
        for ring, (anzahl, reihenfolge) in STREIFEN.items():
            self._link.configure_led(ring, anzahl, reihenfolge)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._ende.set()
        self._thread.join()
