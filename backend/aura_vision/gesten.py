"""Gesten einer Person erkennen: winken, Hand heben, beide Hände heben, dazu Fingerzeichen aus hand.py.

Feste, nachvollziehbare Regeln, ohne Kamera und Chip testbar. Maßstab ist die Schulterbreite,
die Erkennung hängt deshalb wenig vom Abstand ab. Wer die Person ist, wird nicht bestimmt.
"""
from __future__ import annotations

from collections import deque

import numpy as np

from .hand import ZEICHEN

WINKEN, HAND, BEIDE = "winken", "hand_heben", "beide_haende"
ERKENNBAR = (WINKEN, HAND, BEIDE, *ZEICHEN)

SCHULTERN, HANDGELENKE = (5, 6), (9, 10)
PUNKT_MIN = 0.5            # Mindestsicherheit eines Körperpunkts
FENSTER_S = 2.0
HALTEN_S = 1.0             # so lange ruhig oben für „Hand heben“ und „beide Hände“
RUHIG = 0.35               # Schulterbreiten, darunter gilt die Hand als ruhig
AUSSCHLAG = 0.3            # Schulterbreiten je Schwung beim Winken
SCHWUENGE = 3
ZEICHEN_S = 0.8            # so lange muss ein Fingerzeichen stehen
ANTEIL = 0.75              # und in so vielen Bildern dieser Zeit erkannt sein
PAUSE_S = 2.5              # Mindestabstand zwischen zwei Gesten
LUECKE_S = 0.4             # so lange darf ein Punkt fehlen
SPRUNG = 1.5               # Schulterbreiten: weiter weg ist es eine andere Person


def schwuenge(werte, ausschlag=AUSSCHLAG):
    """Wie oft die Richtung wechselte, Bewegungen unter dem Ausschlag zählen nicht."""
    anzahl, richtung = 0, 0
    tief = hoch = werte[0] if len(werte) else 0
    for w in werte:
        tief, hoch = min(tief, w), max(hoch, w)
        if richtung <= 0 and w - tief >= ausschlag:
            anzahl, richtung, hoch = anzahl + 1, 1, w
        elif richtung >= 0 and hoch - w >= ausschlag:
            anzahl, richtung, tief = anzahl + 1, -1, w
    return anzahl


class Gestenerkenner:
    """Beobachtet die größte Person und bleibt bei ihr. bild() meldet jede Geste genau einmal."""

    def __init__(self):
        self._vergiss()
        self._gemeldet = None        # Zeit der letzten Geste
        self._gesperrt = False       # erst wieder, wenn beide Hände unten waren

    def _vergiss(self):
        self._mitte = self._zuletzt = None
        self._spur = (deque(), deque())            # je Arm (Zeit, x zur Schulter)
        self._zeichen = deque()                    # (Zeit, Zeichen beider Hände)

    def _waehle(self, koerper):
        gut = []
        for k in koerper:
            a, b = k.punkte[list(SCHULTERN)]
            breite = float(np.hypot(*(a - b)[:2]))
            if min(a[2], b[2]) >= PUNKT_MIN and breite >= 12:       # Pixel, sonst zu weit weg
                gut.append((k, (a + b)[:2] / 2, breite))
        if self._mitte is None:
            return max(gut, key=lambda g: g[2], default=None)
        wahl = min(gut, key=lambda g: np.hypot(*(g[1] - self._mitte)), default=None)
        return wahl if wahl and np.hypot(*(wahl[1] - self._mitte)) <= SPRUNG * wahl[2] else None

    def bild(self, koerper, t, zeichen=None):
        """zeichen(körper) liefert die Fingerzeichen beider Hände, siehe Pose.zeichen."""
        if self._zuletzt is not None and t - self._zuletzt > LUECKE_S:
            self._vergiss()
        wahl = self._waehle(koerper)
        if not wahl:
            return None
        k, self._mitte, breite = wahl
        self._zuletzt = t
        for schulter, hand, spur in zip(SCHULTERN, HANDGELENKE, self._spur):
            x, y, s = k.punkte[hand]
            if s >= PUNKT_MIN:
                if y < k.punkte[schulter][1]:                       # Handgelenk über der Schulter
                    spur.append((t, (x - self._mitte[0]) / breite))
                else:
                    spur.clear()
            elif spur and t - spur[-1][0] > LUECKE_S:
                spur.clear()
            while spur and t - spur[0][0] > FENSTER_S:
                spur.popleft()
        if zeichen:
            self._zeichen.append((t, {z for z in zeichen(k) if z}))
            while t - self._zeichen[0][0] > ZEICHEN_S + 0.1:
                self._zeichen.popleft()
        kuerzlich = [z for s, z in self._zeichen if t - s <= LUECKE_S]
        if self._gesperrt:
            # Auch eine Hand außerhalb des Bilds zählt als unten, nur sichtbar oben nicht.
            self._gesperrt = any(self._spur) or any(kuerzlich)
        if self._gesperrt or self._gemeldet is not None and t - self._gemeldet < PAUSE_S:
            return None
        geste = self._gehalten(t) or self._deute(t)
        # Zeigt die erhobene Hand gerade ein Zeichen, erst dieses abwarten.
        if geste in (HAND, BEIDE) and 2 * sum(map(bool, kuerzlich)) >= len(kuerzlich) > 0:
            return None
        if geste:
            self._gemeldet, self._gesperrt = t, True
        return geste

    def _gehalten(self, t):
        if not self._zeichen or t - self._zeichen[0][0] < ZEICHEN_S:
            return None
        return next((z for z in ZEICHEN
                     if sum(z in s for _, s in self._zeichen) >= ANTEIL * len(self._zeichen)), None)

    def _deute(self, t):
        ruhig = 0
        for spur in self._spur:
            if not spur:
                continue
            if schwuenge([x for _, x in spur]) >= SCHWUENGE:
                return WINKEN
            letzte = [x for z, x in spur if t - z <= HALTEN_S]
            ruhig += t - spur[0][0] >= HALTEN_S and max(letzte) - min(letzte) <= RUHIG
        oben = sum(bool(spur) for spur in self._spur)
        if ruhig and ruhig == oben:                # eine zweite, noch bewegte Hand abwarten
            return BEIDE if oben == 2 else HAND
        return None
