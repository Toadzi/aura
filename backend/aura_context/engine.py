"""Context Engine: Radarzustand und Verlauf zur Lage zusammenfassen und entscheiden.

Sie schlägt nur vor. Hier gibt es bewusst keine Verbindung zu Motoren, Licht oder Kamera.
"""
from __future__ import annotations

import time
from datetime import datetime

from backend.aura_radar.ld2412 import Leser
from backend.aura_radar.praesenz import ANWESEND, UNBEKANNT, Praesenz

from .regeln import AUFMERKSAM, Grenzen, Lage, entscheide


class Engine:
    def __init__(self, speicher, grenzen=Grenzen()):
        self.speicher, self.grenzen = speicher, grenzen
        self._praesenz, self._seit = None, 0.0
        self._gemeldet, self._zuletzt = False, None

    def vergiss(self):
        """Nach dem Löschen des Verlaufs: die nächste Entscheidung wieder festhalten."""
        self._zuletzt = None

    def takt(self, praesenz, jetzt, mono):
        """Bewertet die Lage. Gibt die Entscheidung zurück, wenn sich etwas geändert hat, sonst None.

        jetzt ist die Ortszeit mit Zeitzone, mono eine monotone Zeit in Sekunden.
        """
        if praesenz != self._praesenz:
            self._praesenz, self._seit = praesenz, mono
            if praesenz != ANWESEND:
                self._gemeldet = False
        lage = Lage(jetzt, praesenz, mono - self._seit, self.speicher.letzte_meldung(),
                    self.speicher.meldungen_am(jetzt), self._gemeldet, self.speicher.pause)
        e = entscheide(lage, self.grenzen)
        if e.aktion != AUFMERKSAM and (e.aktion, e.regel) == self._zuletzt:
            return None
        self.speicher.schreibe(e, lage)
        self._zuletzt = e.aktion, e.regel
        if e.aktion == AUFMERKSAM:
            self._gemeldet = True
        return e


def radarzustaende(uart, sekunden=None, anlauf_s=5.0, takt_s=1.0, beobachte=lambda m: None):
    """Liefert den entprellten Zustand bei jedem Wechsel und sonst jede Sekunde.

    Zu Beginn ist er kurz unbekannt, das gilt erst nach anlauf_s als Ausfall.
    beobachte erhält jede einzelne Messung.
    """
    leser, p, start = Leser(), Praesenz(), time.monotonic()
    zuletzt, geliefert = None, start
    while (t := time.monotonic()) - start < (float("inf") if sekunden is None else sekunden):
        for m in leser.lies(uart.read(uart.in_waiting or 1)):
            p.messung(m, time.monotonic())
            beobachte(m)
        p.pruefe_ausfall(time.monotonic())
        if p.zustand == UNBEKANNT and t - start < anlauf_s:
            continue
        if p.zustand != zuletzt or t - geliefert >= takt_s:
            zuletzt, geliefert = p.zustand, t
            yield p.zustand


def laufe(uart, engine, sekunden=None, melde=print):
    for zustand in radarzustaende(uart, sekunden):
        jetzt = datetime.now().astimezone()
        e = engine.takt(zustand, jetzt, time.monotonic())
        if e:
            melde(f"{jetzt:%H:%M:%S}  {e.aktion:10}  {e.regel:15}  {e.grund}")
