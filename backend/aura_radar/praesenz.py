"""Entprellte Anwesenheit aus LD2412-Messungen, Ausgabe als JSON-Zeilen.

Aufruf: python -m backend.aura_radar.praesenz [--port /dev/ttyAMA0] [--sekunden 60]
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from .ld2412 import Leser

ANWESEND, ABWESEND, UNBEKANNT = "anwesend", "abwesend", "unbekannt"


class Praesenz:
    """Meldet einen Zustand erst, wenn er lange genug ununterbrochen anliegt.

    Der Sensor hält ein Ziel selbst schon 10 s nach (Einstellung timeout_s).
    Der Abstand wird nicht gemeldet, er stimmt am Aufbau bisher nicht.
    Ohne gültige Messungen wird der Zustand unbekannt, nicht abwesend.
    """

    def __init__(self, kommt_s=0.5, geht_s=3.0, ausfall_s=2.0):
        self.kommt_s, self.geht_s, self.ausfall_s = kommt_s, geht_s, ausfall_s
        self.zustand = UNBEKANNT
        self._roh = None
        self._seit = self._zuletzt = 0.0

    def messung(self, m, t):
        """Messung zur Zeit t (monoton, Sekunden). Neuer Zustand oder None."""
        if self._roh is None or m.anwesend != self._roh or t - self._zuletzt > self.ausfall_s:
            self._roh, self._seit = m.anwesend, t
        self._zuletzt = t
        if t - self._seit >= (self.kommt_s if self._roh else self.geht_s):
            return self._wechsel(ANWESEND if self._roh else ABWESEND)
        return None

    def pruefe_ausfall(self, t):
        """Regelmäßig aufrufen, auch wenn keine Daten kommen."""
        if self._roh is not None and t - self._zuletzt > self.ausfall_s:
            self._roh = None
            return self._wechsel(UNBEKANNT)
        return None

    def _wechsel(self, neu):
        if neu == self.zustand:
            return None
        self.zustand = neu
        return neu


def ereignisse(uart, sekunden=None, praesenz=None):
    """Liefert je Zustandswechsel ein dict. uart braucht einen kurzen Lese-Timeout."""
    leser, p, start = Leser(), praesenz or Praesenz(), time.monotonic()
    while sekunden is None or time.monotonic() - start < sekunden:
        messungen = leser.lies(uart.read(uart.in_waiting or 1))
        t = time.monotonic()
        for neu in [p.messung(m, t) for m in messungen] or [p.pruefe_ausfall(t)]:
            if neu:
                yield {"quelle": "radar", "ereignis": neu, "zeit": round(time.time(), 1)}


def main():
    import serial
    p = argparse.ArgumentParser(description="Anwesenheit als JSON-Zeilen ausgeben, nur lesen")
    p.add_argument("--port", default="/dev/ttyAMA0")
    p.add_argument("--sekunden", type=float, help="ohne Angabe bis Strg+C")
    a = p.parse_args()
    try:
        with serial.Serial(a.port, 115200, timeout=0.2, exclusive=True) as uart:
            for e in ereignisse(uart, a.sekunden):
                print(json.dumps(e), flush=True)
    except KeyboardInterrupt:
        pass
    except (OSError, serial.SerialException) as fehler:
        sys.exit(f"UART nicht lesbar: {fehler}")


if __name__ == "__main__":
    main()
