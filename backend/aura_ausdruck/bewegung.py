"""Motorbewegung je Emotion. Es fährt immer nur eine Achse gleichzeitig."""
from __future__ import annotations

import sys
import threading
import time

from backend.aura_control import startfahrt
from backend.aura_control.geste import GESTEN
from backend.aura_control.serial_link import ControllerError

ACHSEN = {"PAN": (3, 3200), "TILT": (1, 3200)}      # Übersetzung, Impulse/U
GRENZE_GRAD = {"PAN": 20, "TILT": 10, "SCHNELL": 10}  # docs/FAHRGRENZEN.md, beaufsichtigte Tests
ACHSE_VON = {"PAN": "PAN", "TILT": "TILT", "SCHNELL": "PAN"}
TILT_HOCH = 1      # Plus hebt den Kopf, am Aufbau gesehen (Startfahrt 26.12.2026).
# Augen und Licht reagieren zuerst, der Körper folgt kurz danach.
VORLAUF_S = 0.15


def P(grad):
    return "PAN", grad


def S(grad):
    """Schneller Schwung unten. Davor P(0), weil er nur innerhalb von ±10° starten darf."""
    return "SCHNELL", grad


def T(grad):
    """Kopfneigung, plus ist nach oben."""
    return "TILT", grad * TILT_HOCH


def W(sekunden):
    return "PAUSE", sekunden


# Ziele in Grad ab Mitte. Jede Folge legt am Ende beide Achsen fest, damit die
# Haltung nicht von der vorigen Emotion abhängt.
BEWEGUNGEN = {
    "neutral": (T(0), P(0)),
    "schlafend": (P(0), T(-4), W(0.4), T(-8)),
    "muede": (P(0), T(-3), W(0.4), T(-7), W(0.3), T(-5)),
    "aufmerksam": (P(0), T(5)),
    "neugierig": (T(3), P(8), W(0.4), P(-4)),
    "freude": (P(0), T(5), T(-2), T(5), T(-1), T(4)),
    "lachen": (P(0), T(6), T(2), T(6), T(2), T(6), T(3)),
    "verliebt": (T(3), P(-4), P(4), P(0)),
    "zwinkern": (P(4), T(-3), W(0.2), T(1)),
    "ueberrascht": (T(8), W(0.6), T(4), P(0)),
    "nachdenklich": (T(6), P(8)),
    "verwirrt": (T(0), P(-5), P(5), P(-3), P(0)),
    "skeptisch": (T(-2), P(-8)),
    "traurig": (P(0), T(-5), W(0.4), T(-9)),
    "besorgt": (T(-3), P(-3), P(3), P(-2), P(0)),
    "veraergert": (T(-5), P(0), S(-8), S(8), S(-8), S(8), S(-8), S(8), S(0)),
    "hinweis": (P(0), T(-4), T(4), T(-4), T(4), T(0)),
}


# Gesten nur mit dem oberen Motor stehen in aura_control/geste.py. Jede Geste endet auf
# den Achsen, die sie bewegt, in der Mitte.
GESTENFOLGEN = {name: tuple(("TILT", ziel / 1000) for ziel in ziele)
                for name, ziele in GESTEN.items()} | {
    "nein": (P(0), S(-10), S(10), S(-10), S(6), S(0)),
    "umschauen": (T(2), P(-15), W(0.6), P(15), W(0.6), P(0), T(0)),
    "verbeugen": (P(0), T(-9), W(0.8), T(0)),
    "nachdenken": (T(6), P(10), W(1.0), P(6), W(0.6), P(0), T(0)),
}


def pruefe(folge):
    for art, wert in folge:
        if art != "PAUSE" and abs(wert) > GRENZE_GRAD[art]:
            raise ValueError(f"{art} {wert}° liegt ausserhalb von ±{GRENZE_GRAD[art]}°.")


for _folge in (*BEWEGUNGEN.values(), *GESTENFOLGEN.values()):
    pruefe(_folge)


class Bewegungssteuerung:
    """Fährt Bewegungsfolgen in einem eigenen Thread.

    link ist eine geöffnete AuraLink-Sitzung, achsen die freigegebenen Achsen. Beim
    Betreten gilt unten die aktuelle Stellung als Mitte. Oben muss der Kopf vorn am
    Anschlag liegen, die Startfahrt hebt ihn in die Mitte. Nach regulärem Ende fahren
    beide Achsen zur Mitte und der Kopf wird abgesenkt. Eine neue Folge löst die laufende
    nach dem aktuellen Schwung ab. Bei einem Fehler werden beide Treiber gesperrt.
    """

    def __init__(self, link, achsen):
        self._link, self._achsen = link, tuple(achsen)
        self._neu = threading.Condition()
        self._folge = None
        self._arbeitet = False
        self._ende = threading.Event()
        self._thread = threading.Thread(target=self._lauf, daemon=True)
        self.fehler = None

    def fahre(self, folge, vorlauf=0.0):
        pruefe(folge)
        with self._neu:
            self._folge = (W(vorlauf), *folge)
            self._neu.notify_all()

    def setze(self, emotion):
        self.fahre(BEWEGUNGEN[emotion], VORLAUF_S)

    @property
    def beschaeftigt(self):
        with self._neu:
            return self.fehler is None and (self._arbeitet or self._folge is not None)

    def _abgeloest(self):
        return self._ende.is_set() or self._folge is not None

    def _warte_stillstand(self, frist_s=6):
        ende = time.monotonic() + frist_s
        while True:
            status = self._link.status()
            for achse in self._achsen:
                if not status[achse.lower()]["armed"]:
                    raise ControllerError(f"{achse} ist unerwartet gesperrt.")
            if not any(status[a.lower()]["moving"] for a in self._achsen):
                return
            if time.monotonic() > ende:
                raise ControllerError("Fahrt nicht rechtzeitig beendet.")
            time.sleep(0.008)

    def _schritt(self, art, wert):
        if art == "PAUSE":
            ende = time.monotonic() + wert
            while time.monotonic() < ende and not self._abgeloest():
                time.sleep(0.01)
        elif ACHSE_VON[art] in self._achsen:
            if art == "SCHNELL":
                self._link.move_fast(round(wert * 1000))
            else:
                self._link.move(art, round(wert * 1000))
            self._warte_stillstand()

    def _lauf(self):
        try:
            while True:
                with self._neu:
                    self._arbeitet = False
                    while self._folge is None and not self._ende.is_set():
                        self._neu.wait()
                    if self._ende.is_set():
                        return
                    folge, self._folge, self._arbeitet = self._folge, None, True
                for art, wert in folge:
                    if self._abgeloest():
                        break
                    self._schritt(art, wert)
        except Exception as fehler:      # Augen sollen weiterlaufen
            self.fehler = fehler
            print(f"Motoren aus: {fehler}", file=sys.stderr)
            self._sperren()

    def _sperren(self):
        try:
            self._link.stop()
        except Exception:
            pass                         # Der ESP sperrt nach 1,2 s selbst.

    def __enter__(self):
        try:
            if "PAN" in self._achsen:
                self._link.configure_axis("PAN", *ACHSEN["PAN"])
                self._link.zero("PAN")
                self._link.arm("PAN")
            if "TILT" in self._achsen:
                startfahrt.ausfuehren(self._link)
        except BaseException:
            self._sperren()
            raise
        self._thread.start()
        return self

    def __exit__(self, art, *_):
        if art is not None:
            self._sperren()              # Fehler oder Strg+C: sofort halten
        with self._neu:
            self._ende.set()
            self._neu.notify_all()
        self._thread.join()
        if art is None and self.fehler is None and self._achsen:
            try:
                for achse in self._achsen:
                    self._schritt(achse, 0)
                self._schritt("TILT", startfahrt.ABSENKEN_MDEG / 1000)
            finally:
                self._sperren()
