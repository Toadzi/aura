"""Fingerzeichen: 21 Handpunkte vom Hailo-8 und feste Regeln, was sie bedeuten.

Das Körpermodell liefert Ellbogen und Handgelenk, daraus entsteht ein gedrehter Ausschnitt mit
Fingern nach oben. So kommt das Handmodell (MediaPipe Hand Landmark Lite) ohne Handsuche aus.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

MODELL = Path(os.environ.get("AURA_HAND_MODELL", "~/.local/share/aura/models/hand_landmark_lite_h8.hef")).expanduser()
SEITE = 224
HAND_MIN = 0.6             # Mindestsicherheit, dass im Ausschnitt eine Hand ist
PUNKT_MIN = 0.4            # Mindestsicherheit von Ellbogen und Handgelenk
HAND_PIXEL = 10            # kleinere Handflächen (Kamerapixel) sind nicht mehr zu deuten
TIEFE = 1.4                # so viele Schulterbreiten unter den Schultern endet der Bereich für Zeichen

DAUMEN_HOCH, DAUMEN_RUNTER, VICTORY, ZEIGEFINGER, OK = (
    "daumen_hoch", "daumen_runter", "victory", "zeigefinger", "ok")
ZEICHEN = (DAUMEN_HOCH, DAUMEN_RUNTER, VICTORY, ZEIGEFINGER, OK)


class Ausschnitt(NamedTuple):
    """Quadrat im Kamerabild. winkel (Bogenmaß) zeigt vom Handgelenk zu den Fingern."""
    x: float
    y: float
    groesse: float
    winkel: float

    def abbildung(self):
        """Matrix vom Ausschnitt ins Kamerabild, zeilenweise wie für PIL."""
        f = self.groesse / SEITE
        c, s = math.cos(self.winkel) * f, math.sin(self.winkel) * f
        m = SEITE / 2
        return -s, -c, self.x + m * (s + c), c, -s, self.y - m * (c - s)

    def schneide(self, bild):
        return np.asarray(bild.transform((SEITE, SEITE), Image.AFFINE, self.abbildung(), Image.BILINEAR))

    def zurueck(self, punkte):
        """Punkte (21 × x, y, z) des Modells in Kamerapixel, z im gleichen Maßstab."""
        a, b, c, d, e, f = self.abbildung()
        x, y, z = punkte.T
        return np.column_stack((a * x + b * y + c, d * x + e * y + f, z * self.groesse / SEITE))


def aus_arm(ellbogen, gelenk, breite):
    """Erster Ausschnitt aus dem Unterarm. breite: Schulterbreite im Bild."""
    dx, dy = gelenk[0] - ellbogen[0], gelenk[1] - ellbogen[1]
    arm = math.hypot(dx, dy)
    # Zeigt der Unterarm zur Kamera, ist seine Richtung im Bild zufällig. Dann Finger nach oben annehmen.
    winkel = math.atan2(dy, dx) if arm > 0.25 * breite else -math.pi / 2
    mass = max(breite, 1.2 * arm)
    return Ausschnitt(gelenk[0] + 0.25 * mass * math.cos(winkel), gelenk[1] + 0.25 * mass * math.sin(winkel),
                      0.95 * mass, winkel)


def aus_punkten(p):
    """Genauerer Ausschnitt aus gefundenen Handpunkten."""
    mitte = (p[5, :2] + p[9, :2] + p[13, :2] + p[17, :2]) / 4
    winkel = math.atan2(*(mitte - p[0, :2])[::-1])
    vor = np.array((math.cos(winkel), math.sin(winkel)))
    quer = np.array((-vor[1], vor[0]))
    u, v = p[:, :2] @ vor, p[:, :2] @ quer
    x, y = (u.min() + u.max()) / 2 * vor + (v.min() + v.max()) / 2 * quer
    return Ausschnitt(float(x), float(y), 1.7 * float(max(np.ptp(u), np.ptp(v))), winkel)


def _abstand(p, a, b):
    return float(np.linalg.norm(p[a] - p[b]))


def _winkel_zu_oben(vektor):
    """0° nach oben, 180° nach unten."""
    return math.degrees(math.acos(max(-1.0, min(1.0, -vektor[1] / (math.hypot(*vektor[:2]) or 1)))))


def deute(p):
    """Zeichen einer Hand oder None. p: 21 Punkte (x, y, z), y nach unten."""
    flaeche = _abstand(p, 0, 9)
    if flaeche < HAND_PIXEL:
        return None
    # Spitze gegen Mittelgelenk, jeweils zum Handgelenk: unabhängig von der Drehung der Hand
    lang = [_abstand(p, g + 2, 0) / _abstand(p, g, 0) for g in (6, 10, 14, 18)]
    gestreckt, gebeugt = [v > 1.15 for v in lang], [v < 1.0 for v in lang]
    if all(gebeugt):
        richtung = _winkel_zu_oben(p[4] - p[2])
        frei = _abstand(p, 4, 5) > 0.55 * flaeche and _abstand(p, 4, 10) > 0.5 * flaeche
        andere = np.delete(p[:, 1], (3, 4))
        if frei and richtung < 55 and p[4, 1] < andere.min() - 0.15 * flaeche:
            return DAUMEN_HOCH
        if frei and richtung > 105 and p[4, 1] > andere.max():
            return DAUMEN_RUNTER
        return None
    if all(gestreckt[1:]) and _abstand(p, 4, 8) < 0.3 * flaeche:
        return OK
    if not gestreckt[0] or not all(gebeugt[2:]) or _winkel_zu_oben(p[8] - p[5]) > 45:
        return None
    if gebeugt[1]:
        return ZEIGEFINGER
    if gestreckt[1] and _abstand(p, 8, 12) > 1.4 * _abstand(p, 5, 9):
        return VICTORY
    return None


class Haende:
    """Sucht die Hände einer Person. netz(ausschnitt) liefert (Sicherheit, 21 × 3 Punkte)."""

    def __init__(self, netz):
        self._netz = netz

    def _lies(self, bild, a):
        sicherheit, punkte = self._netz(a.schneide(bild))
        return sicherheit, a.zurueck(punkte)

    def finde(self, bild, koerper):
        """bild: PIL-Bild, koerper: Punkte (17 × x, y, Sicherheit) in dessen Pixeln. Punkte je Arm oder None."""
        schultern = koerper[[5, 6]]
        breite = float(np.hypot(*(schultern[0] - schultern[1])[:2]))
        tiefste = schultern[:, 1].mean() + TIEFE * breite
        return [self._hand(bild, koerper[e], koerper[h], breite)
                if min(koerper[e][2], koerper[h][2]) >= PUNKT_MIN and koerper[h][1] < tiefste else None
                for e, h in ((7, 9), (8, 10))]

    def _hand(self, bild, ellbogen, gelenk, breite):
        sicherheit, p = self._lies(bild, aus_arm(ellbogen, gelenk, breite))
        if sicherheit < HAND_MIN / 2:
            return None
        sicherheit, p = self._lies(bild, aus_punkten(p))       # genau zugeschnitten noch einmal
        # Die gefundene Hand muss am Handgelenk dieses Arms sitzen.
        return p if sicherheit >= HAND_MIN and np.hypot(*(p[0, :2] - gelenk[:2])) < 0.6 * breite else None
