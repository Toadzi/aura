"""Augen von AURA: Formen, Bewegung und Zeichnen. Ohne Hardware nutzbar.

Jedes Auge ist ein dicker Strich mit runden Enden durch drei Punkte. Dadurch lassen
sich alle Emotionen fliessend ineinander überführen. Formen gelten für das im Bild
linke Auge, +x zeigt zur Nase, +y nach unten. Das rechte Auge wird gespiegelt.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw

GROESSE = 360
ABSTAND = 72          # Augenmitte zur Bildmitte, aus der V12.4-Ansicht abgeleitet
UEBERGANG_S = 0.32
_SS = 3               # Kantenglättung
_STUFEN = np.linspace(0, 1, 17)[:, None]

WARMWEISS = (255, 248, 236)
GEDIMMT = (112, 100, 86)
BERNSTEIN = (255, 184, 84)
ORANGE = (255, 112, 58)
KORALLE = (255, 104, 112)
BLAU = (136, 178, 226)


def _form(a, m, b, dicke, x=0.0, y=0.0, ecke=0.0):
    """Strich von a über m nach b. ecke=0 ist ein Bogen, ecke=1 ein Knick."""
    return np.array([*a, *m, *b, dicke, ecke, x, y], dtype=float)


def _balken(hoehe, dicke=34, x=0.0, y=0.0):
    """Senkrechter Balken, hoehe inklusive der runden Enden."""
    h = max(0.0, (hoehe - dicke) / 2)
    return _form((0, -h), (0, 0), (0, h), dicke, x, y)


_LIDSTRICH = _form((-20, 0), (0, 0), (20, 0), 9)
_BOGEN = _form((-34, 13), (0, -13), (34, 13), 26)


@dataclass(frozen=True)
class Emotion:
    links: np.ndarray
    rechts: np.ndarray | None = None      # None: Spiegelbild von links
    farbe: tuple[int, int, int] = WARMWEISS
    # Zeit in s, Auge (0 links, 1 rechts) -> x, y in Bildrichtung, Grössenfaktor
    bewegung: Callable[[float, int], tuple[float, float, float]] = lambda t, i: (0, 0, 1)
    blinzeln: tuple[float, float] | None = (2.5, 6.0)   # Pause von/bis in s
    blinzeldauer: float = 0.18
    umherblicken: float = 0.0             # Blicksprünge in Pixeln


def _sin(t, periode, phase=0.0):
    return math.sin(2 * math.pi * (t / periode + phase))


def _zittern(t, i):
    return 1.5 * _sin(t, 0.11), 0, 1


def _denken(t, i):
    return 14, -26 - 9 * max(0.0, _sin(t, 1.4, 0.0 if i == 0 else -0.25)), 1


EMOTIONEN: dict[str, Emotion] = {
    "neutral": Emotion(_balken(134), umherblicken=9),
    "schlafend": Emotion(
        _form((-30, -8), (0, 9), (30, -8), 13, y=18), farbe=GEDIMMT, blinzeln=None,
        bewegung=lambda t, i: (0, 5 * _sin(t, 5.0), 1)),
    "muede": Emotion(
        _balken(58, y=24), farbe=(196, 180, 158), blinzeln=(1.2, 2.6), blinzeldauer=0.7,
        bewegung=lambda t, i: (0, 5 * _sin(t, 4.5), 1)),
    "aufmerksam": Emotion(
        _balken(158, 40, y=-4), blinzeln=(3.5, 7.0), umherblicken=5),
    "neugierig": Emotion(
        _balken(112, 34, y=4), _balken(158, 42, y=-8),
        bewegung=lambda t, i: (20 * math.tanh(3 * _sin(t, 3.6)), -4, 1)),
    "freude": Emotion(
        _BOGEN, blinzeln=None, bewegung=lambda t, i: (0, 4 * _sin(t, 1.8), 1)),
    "lachen": Emotion(
        _form((-26, -28), (22, 0), (-26, 28), 22, ecke=1), blinzeln=None,
        bewegung=lambda t, i: (0, -11 * abs(_sin(t, 0.7)), 1)),
    "verliebt": Emotion(
        _form((-18, -14), (0, 14), (18, -14), 38, ecke=1), farbe=KORALLE, blinzeln=None,
        bewegung=lambda t, i: (0, 0, 1 + 0.13 * max(0.0, _sin(t, 0.95)))),
    "zwinkern": Emotion(_balken(134), _BOGEN, blinzeln=None),
    "ueberrascht": Emotion(
        _balken(84, 78, y=-6), blinzeln=(3.0, 5.0),
        bewegung=lambda t, i: (0, 0, 1 + 0.22 * math.exp(-4 * t) * math.cos(14 * t))),
    "nachdenklich": Emotion(
        _balken(56, 38), bewegung=_denken, blinzeln=(2.0, 4.0)),
    "verwirrt": Emotion(
        _balken(120, 34), _balken(46, 42, y=14), blinzeln=(1.5, 3.0),
        bewegung=lambda t, i: (0, (9 if i == 0 else -9) * _sin(t, 2.2), 1)),
    "skeptisch": Emotion(
        _form((-30, 0), (0, 0), (30, 0), 24, y=8), _balken(104, 34),
        bewegung=lambda t, i: (12, 0, 1), blinzeln=(3.0, 6.0)),
    "traurig": Emotion(
        _form((-28, 17), (0, 1), (28, -15), 26, y=22), farbe=BLAU,
        blinzeln=(2.0, 4.0), blinzeldauer=0.45,
        bewegung=lambda t, i: (0, 4 * _sin(t, 4.0), 1)),
    "besorgt": Emotion(
        _form((-12, 34), (0, 0), (12, -34), 32), farbe=(255, 226, 186),
        blinzeln=(0.9, 2.0),
        bewegung=lambda t, i: (7 * math.tanh(4 * _sin(t, 1.7)), 0, 1)),
    "veraergert": Emotion(
        _form((-30, -19), (0, 0), (30, 19), 28), farbe=ORANGE,
        bewegung=_zittern, blinzeln=(3.0, 5.0)),
    "hinweis": Emotion(
        _balken(112, 38), farbe=BERNSTEIN, blinzeln=(3.0, 5.0),
        bewegung=lambda t, i: (0, -12 * max(0.0, _sin(t, 1.6)) ** 2, 1)),
}


def _weich(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Gesicht:
    """Zustand der Augen. bild(t) liefert für eine Zeit in Sekunden das RGB-Bild."""

    def __init__(self, emotion="neutral", seed=None):
        self._zufall = random.Random(seed)
        self._blick = np.zeros(2)
        self._umher = np.zeros(2)
        self._sprung_t = 0.0
        self._blinzel_t = math.inf
        self._start = -math.inf
        self.emotion = ""
        self._von = self._ziel(EMOTIONEN[emotion])
        self.setze(emotion, 0.0)
        self._start = -math.inf

    @staticmethod
    def _ziel(e):
        rechts = e.links if e.rechts is None else e.rechts
        return np.concatenate([e.links, rechts, np.array(e.farbe, dtype=float)])

    def _form(self, t):
        a = _weich((t - self._start) / UEBERGANG_S)
        return self._von * (1 - a) + self._ziel(EMOTIONEN[self.emotion]) * a

    def setze(self, name, t):
        """Emotion wechseln. Unbekannte Namen lösen KeyError aus."""
        e = EMOTIONEN[name]
        if name == self.emotion:
            return
        if self.emotion:
            self._von = self._form(t)
        self.emotion, self._start = name, t
        self._umher[:] = 0
        self._sprung_t = t + 1.0
        self._blinzel_t = t + self._zufall.uniform(*e.blinzeln) if e.blinzeln else math.inf

    def blick(self, x, y=0.0):
        """Blickrichtung, je -1 bis 1. +x rechts, +y unten im Bild."""
        self._blick = np.clip([x, y], -1, 1) * (24, 18)

    def _lid(self, e, t):
        if t < self._blinzel_t:
            return 0.0
        p = (t - self._blinzel_t) / e.blinzeldauer
        if p >= 1:
            self._blinzel_t = t + self._zufall.uniform(*e.blinzeln)
            return 0.0
        return math.sin(math.pi * p) ** 0.7

    def augen(self, t):
        """[(Punkte, Dicke), ...] in Bildkoordinaten sowie die Farbe."""
        e = EMOTIONEN[self.emotion]
        v = self._form(t)
        if e.umherblicken and t >= self._sprung_t:
            r = e.umherblicken
            self._umher[:] = (self._zufall.uniform(-r, r), self._zufall.uniform(-r / 2, r / 2))
            self._sprung_t = t + self._zufall.uniform(1.2, 3.5)
        lid = self._lid(e, t)
        seit = t - self._start if math.isfinite(self._start) else t
        einblenden = _weich(seit / UEBERGANG_S)
        ergebnis = []
        for i, seite in enumerate((-1, 1)):
            f = v[i * 10:(i + 1) * 10].copy()
            f[:8] = f[:8] * (1 - lid) + _LIDSTRICH[:8] * lid
            p, dicke, ecke = f[:6].reshape(3, 2), f[6], f[7]
            bx, by, skala = e.bewegung(seit, i)
            skala = 1 + (skala - 1) * einblenden
            a, m, b = p * skala
            c = 2 * m - (a + b) / 2          # Bogen läuft durch m
            s = _STUFEN
            bogen = (1 - s) ** 2 * a + 2 * s * (1 - s) * c + s ** 2 * b
            knick = np.where(s < 0.5, a + (m - a) * 2 * s, m + (b - m) * (2 * s - 1))
            q = bogen * (1 - ecke) + knick * ecke + f[8:10]
            q[:, 0] = GROESSE / 2 + seite * (ABSTAND - q[:, 0])
            q[:, 1] += GROESSE / 2
            q += self._blick + self._umher + np.array((bx, by)) * einblenden
            ergebnis.append((q, dicke * skala))
        return ergebnis, v[20:]

    def bild(self, t):
        return zeichne(*self.augen(t))


def zeichne(augen, farbe):
    """RGB-Bild (360, 360, 3) als uint8 auf Schwarz."""
    maske = Image.new("L", (GROESSE * _SS, GROESSE * _SS), 0)
    d = ImageDraw.Draw(maske)
    for q, dicke in augen:
        q, r = q * _SS, dicke * _SS / 2
        for a, b in zip(q[:-1], q[1:]):
            laenge = math.hypot(*(b - a))
            if laenge > 1e-6:
                n = np.array((a[1] - b[1], b[0] - a[0])) * r / laenge
                d.polygon([tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n)], fill=255)
        for x, y in q:
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    m = np.asarray(maske.reduce(_SS), dtype=np.uint16)[:, :, None]
    return (m * np.asarray(farbe, dtype=np.uint16) // 255).astype(np.uint8)
