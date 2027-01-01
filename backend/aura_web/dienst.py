"""Hintergrunddienst: liest das Radar, lässt die Context Engine laufen und merkt sich den Zustand."""
from __future__ import annotations

import sys
import threading
import time
from datetime import datetime

from backend.aura_context.engine import Engine, radarzustaende
from backend.aura_context.regeln import AUFMERKSAM
from backend.aura_context.speicher import Speicher
from backend.aura_radar.ld2412 import ZIELE
from backend.aura_radar.praesenz import UNBEKANNT

SICHERN_S = 30         # so oft wird die laufende Anwesenheit fortgeschrieben
NEUVERSUCH_S = 5


def oeffne_radar(port="/dev/ttyAMA0"):
    import serial
    return serial.Serial(port, 115200, timeout=0.2, exclusive=True)


class Dienst:
    def __init__(self, db, geraete, radar=oeffne_radar):
        self.db, self.geraete, self._radar = db, geraete, radar
        self._sperre, self._ende = threading.Lock(), threading.Event()
        self._faden = threading.Thread(target=self._lauf, daemon=True)
        self._ziel = None
        self._loeschen = False
        self._zustand, self._abschnitt, self._gesichert, self._tag = None, None, 0.0, None
        self._entscheidung = None
        self._bild = {"radar": {"zustand": UNBEKANNT, "seit": None, "ziel": None, "fehler": None},
                      "entscheidung": None, "heute": 0, "letzte": None}

    def start(self):
        self._faden.start()

    def stopp(self):
        self._ende.set()
        if self._faden.is_alive():
            self._faden.join(8)
        self.geraete.schliesse()

    def zustand(self):
        with self._sperre:
            bild = dict(self._bild)
        return {"zeit": time.time(), **bild, "geraete": self.geraete.status(),
                "laeuft": self._faden.is_alive()}

    def verlauf_geloescht(self):
        with self._sperre:
            self._loeschen = True

    def _messung(self, m):
        self._ziel = {"art": ZIELE[m.ziel], "bewegt": m.bewegt_energie if m.ziel & 1 else 0,
                      "ruhig": m.ruhig_energie if m.ziel & 2 else 0}

    def _lauf(self):
        while not self._ende.is_set():
            try:
                with Speicher(self.db) as speicher:
                    engine = Engine(speicher)
                    self._zustand = None
                    while not self._ende.is_set():
                        try:
                            with self._radar() as uart:
                                for zustand in radarzustaende(uart, beobachte=self._messung):
                                    if self._ende.is_set():
                                        break
                                    self._takt(engine, zustand, None)
                        except OSError as fehler:            # auch SerialException
                            self._ziel = None
                            self._takt(engine, UNBEKANNT, f"Radar nicht lesbar: {fehler}")
                            self._ende.wait(NEUVERSUCH_S)
                    if self._abschnitt:
                        speicher.verlaengere_anwesenheit(self._abschnitt, time.time())
            except Exception as fehler:      # zum Beispiel Datenträger voll: melden und neu versuchen
                print(f"Dienst gestört: {fehler}", file=sys.stderr, flush=True)
                with self._sperre:
                    self._bild["radar"] = {"zustand": UNBEKANNT, "seit": None, "ziel": None,
                                           "fehler": f"Dienst gestört: {fehler}"}
                self._ende.wait(NEUVERSUCH_S)

    def _takt(self, engine, zustand, fehler):
        speicher, t, mono = engine.speicher, time.time(), time.monotonic()
        jetzt = datetime.fromtimestamp(t).astimezone()
        self.geraete.pruefe()
        with self._sperre:
            loeschen, self._loeschen = self._loeschen, False
        if loeschen:
            self._zustand = None
            engine.vergiss()
        if jetzt.date() != self._tag:
            speicher.raeume_auf(jetzt)
            self._tag = jetzt.date()
        if zustand != self._zustand:
            if self._zustand is not None:
                speicher.verlaengere_anwesenheit(self._abschnitt, t)
            self._abschnitt = speicher.beginne_anwesenheit(zustand, t)
            self._zustand, self._seit, self._gesichert = zustand, t, mono
        elif mono - self._gesichert >= SICHERN_S:
            speicher.verlaengere_anwesenheit(self._abschnitt, t)
            self._gesichert = mono
        engine.grenzen, reagieren = speicher.einstellungen()
        e = engine.takt(zustand, jetzt, mono)
        if e:
            self._entscheidung = {"zeit": t, "aktion": e.aktion, "regel": e.regel, "grund": e.grund}
            if e.aktion == AUFMERKSAM and reagieren:
                self.geraete.hinweis()
        letzte = speicher.letzte_meldung()
        with self._sperre:
            self._bild = {
                "radar": {"zustand": zustand, "seit": self._seit, "ziel": self._ziel, "fehler": fehler},
                "entscheidung": self._entscheidung, "heute": speicher.meldungen_am(jetzt),
                "letzte": letzte.timestamp() if letzte else None}
