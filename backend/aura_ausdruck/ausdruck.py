"""Gemeinsame Schnittstelle für Augen, Licht und Motoren.

    with AuraLink(port) as link, Anzeige() as anzeige, \\
            Ausdruck(link, anzeige, achsen=("PAN", "TILT")) as aura:
        aura.zeige("freude")      # kehrt sofort zurück
        aura.warte()              # bis die Bewegung fertig ist
        aura.geste("ja")

Möglich sind Namen aus EMOTIONEN und GESTEN sowie drehe() bis zur Grenze in
bewegung.py. Weitere freie Motorwerte gibt es nicht.
"""
from __future__ import annotations

import sys
import threading
import time

import numpy as np

from backend.aura_control.serial_link import ControllerError
from backend.aura_display.augen import EMOTIONEN, Gesicht
from backend.aura_display.licht import STUFE, Lichtsteuerung

from .bewegung import ACHSE_VON, ACHSEN, BEWEGUNGEN, GESTENFOLGEN, VORLAUF_S, Bewegungssteuerung

GESTEN = tuple(GESTENFOLGEN)

# Roter Punkt unten in der Mitte: Die Kamera läuft.
_y, _x = np.ogrid[:360, :360]
KAMERAPUNKT = (_x - 180) ** 2 + (_y - 334) ** 2 <= 8 ** 2
ROT = (255, 30, 30)


class Ausdruck:
    def __init__(self, link, anzeige, achsen=(), stufe=STUFE, fps=30):
        self._link, self._anzeige, self._fps = link, anzeige, fps
        self._licht = Lichtsteuerung(link, stufe)
        self._bewegung = Bewegungssteuerung(link, achsen)
        self._gesicht = Gesicht("neutral")
        self._start = time.monotonic()
        self._sperre, self._ende = threading.Lock(), threading.Event()
        self._thread = threading.Thread(target=self._augen, daemon=True)
        self._fehler = None
        self._kamera = False
        self.bilder = 0

    @property
    def fehler(self):
        """Erster Fehler von Display, Licht oder Motoren, sonst None."""
        return self._fehler or self._licht.fehler or self._bewegung.fehler

    def zeige(self, emotion, achsen=("PAN", "TILT")):
        """Emotion wechseln, ohne zu warten. Unbekannte Namen lösen KeyError aus.

        achsen begrenzt die Bewegung auf einen Teil der Achsen, leer heißt nur Augen und Licht.
        """
        EMOTIONEN[emotion]
        with self._sperre:
            self._gesicht.setze(emotion, time.monotonic() - self._start)
        self._licht.setze(emotion)
        folge = tuple(s for s in BEWEGUNGEN[emotion] if s[0] == "PAUSE" or ACHSE_VON[s[0]] in achsen)
        if achsen:
            self._bewegung.fahre(folge, VORLAUF_S)

    def drehe(self, grad):
        """Rumpf auf einen Winkel ab Mitte drehen. Außerhalb der Grenze ValueError."""
        self._bewegung.fahre((("PAN", grad),))

    def stelle(self, ziele):
        """Achsen nacheinander auf Winkel ab Mitte fahren, etwa {"PAN": 10}. Außerhalb der Grenze ValueError."""
        self._bewegung.fahre(tuple(ziele.items()))

    # Motoren im laufenden Betrieb zu- und abschalten, Augen und Licht laufen weiter.

    @property
    def motorfehler(self):
        return self._bewegung.fehler

    @property
    def bewegt(self):
        return self._bewegung.beschaeftigt

    def motoren_an(self, achsen=("PAN", "TILT")):
        """Achsen freigeben. Wartet die Startfahrt ab, der Kopf muss vorn am Anschlag liegen."""
        neu = Bewegungssteuerung(self._link, achsen)
        neu.__enter__()
        alt, self._bewegung = self._bewegung, neu
        alt.__exit__(None, None, None)

    def motoren_aus(self, sofort=False):
        """Zur Mitte fahren, Kopf absenken und sperren. sofort sperrt ohne weitere Fahrt."""
        ohne = Bewegungssteuerung(self._link, ())
        ohne.__enter__()
        alt, self._bewegung = self._bewegung, ohne
        try:
            alt.__exit__(ControllerError if sofort else None, None, None)
        finally:
            self._licht.auffrischen()

    def halt(self):
        """Not-Stopp aus jedem Thread: Beide Treiber sperren, bis entsperre() gilt keine Fahrt mehr."""
        self._link.halt()

    def entsperre(self):
        self._link.resume()

    def licht(self, farben, stufe=STUFE):
        """Feste Farben für LOWER und UPPER, ohne Eintrag folgt der Streifen der Emotion."""
        self._licht.waehle(farben, stufe)

    def signal(self, farbe, dauer):
        """Beide Streifen kurz auffällig blinken lassen, etwa als Antwort auf eine erkannte Geste."""
        self._licht.signal(farbe, dauer)

    def stellung(self, achse):
        """Aktueller Winkel ab Mitte nach gezählten Impulsen."""
        uebersetzung, impulse = ACHSEN[achse]
        return self._link.status()[achse.lower()]["steps"] * 360 / (uebersetzung * impulse)

    def kamerapunkt(self, an, frist_s=1.0):
        """Kamerastatus auf dem Display zeigen. True, sobald das Bild wirklich ausgegeben ist."""
        with self._sperre:
            self._kamera = an
            ab = self.bilder
        ende = time.monotonic() + frist_s
        while self.bilder < ab + 2 and not self._fehler and time.monotonic() < ende:
            time.sleep(0.01)
        return self.bilder >= ab + 2 and not self._fehler

    def geste(self, name):
        """Geste fahren, Augen und Licht bleiben bei der aktuellen Emotion."""
        self._bewegung.fahre(GESTENFOLGEN[name])

    def warte(self, mindestens=0.0):
        """Warten, bis die Bewegung fertig und die Mindestzeit um ist."""
        ende = time.monotonic() + mindestens
        while time.monotonic() < ende or self._bewegung.beschaeftigt:
            time.sleep(0.02)

    def _augen(self):
        try:
            while not self._ende.is_set():
                jetzt = time.monotonic()
                with self._sperre:
                    bild = self._gesicht.bild(jetzt - self._start)
                    if self._kamera:
                        bild[KAMERAPUNKT] = ROT
                self._anzeige.zeige(bild)
                self.bilder += 1
                self._ende.wait(max(0.0, 1 / self._fps - (time.monotonic() - jetzt)))
        except Exception as fehler:
            self._fehler = fehler
            print(f"Display aus: {fehler}", file=sys.stderr)

    def __enter__(self):
        self._licht.__enter__()          # LED_CFG geht nur im Stillstand
        self._thread.start()             # Augen sind schon während der Startfahrt da
        try:
            self._bewegung.__enter__()
        except BaseException:
            self._ende.set()
            self._thread.join()
            self._licht.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *fehler):
        try:
            self._bewegung.__exit__(*fehler)
        finally:
            self._ende.set()
            self._thread.join()
            self._licht.__exit__(None, None, None)
