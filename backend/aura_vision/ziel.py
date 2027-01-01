"""Aus Personenboxen einen ruhigen horizontalen Zielwinkel bilden. Ohne Kamera und Chip testbar."""
from __future__ import annotations

from typing import NamedTuple

PERSON = 0  # Klasse im COCO-Datensatz


class Person(NamedTuple):
    """Box in Anteilen des Kamerabilds, 0 bis 1."""
    sicherheit: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def mitte(self):
        return (self.x1 + self.x2) / 2

    @property
    def flaeche(self):
        return (self.x2 - self.x1) * (self.y2 - self.y1)


def personen(ausgabe, breite, hoehe, schwelle=0.5):
    """Personen aus der YOLO-Ausgabe (je Klasse Zeilen y1, x1, y2, x2, Sicherheit).

    Das Kamerabild sitzt mittig in einem quadratischen Modellbild, der Rand wird herausgerechnet.
    """
    seite = max(breite, hoehe)
    fx, fy = breite / seite, hoehe / seite

    def anteil(wert, f):
        return min(1.0, max(0.0, (float(wert) - (1 - f) / 2) / f))

    gefunden = []
    for y1, x1, y2, x2, s in ausgabe[PERSON]:
        if s >= schwelle:
            p = Person(float(s), anteil(x1, fx), anteil(y1, fy), anteil(x2, fx), anteil(y2, fy))
            if p.flaeche > 0:
                gefunden.append(p)
    return gefunden


def winkel(x, bildwinkel):
    """Grad neben der Bildmitte, plus = rechts im Bild.

    Nimmt an, dass der Winkel gleichmäßig über die Bildbreite wächst (Näherung für
    Weitwinkel). Bildwinkel und Verzeichnung sind an der Kamera nicht gemessen.
    """
    return (x - 0.5) * bildwinkel


class Zielfolger:
    """Bleibt bei einer Person, glättet den Winkel und meldet den Verlust.

    Neu gewählt wird die größte Box, also meist die nächste Person.
    """

    def __init__(self, bildwinkel, totzone=5.0, glaettung_s=0.3, bestaetigt_s=0.3,
                 verloren_s=1.0, sprung=0.25):
        self.bildwinkel, self.totzone = bildwinkel, totzone
        self.glaettung_s, self.bestaetigt_s = glaettung_s, bestaetigt_s
        self.verloren_s, self.sprung = verloren_s, sprung
        self._vergessen()

    def _vergessen(self):
        self._x = self._winkel = self._seit = self._zuletzt = None
        self.person = None  # im letzten Bild gewählte Box

    def bild(self, gefunden, t):
        """Ein ausgewertetes Bild zur Zeit t (Sekunden). Geglätteter Winkel oder None."""
        if self._zuletzt is not None and t - self._zuletzt > self.verloren_s:
            self._vergessen()
        if self._x is None:
            person = max(gefunden, key=lambda p: p.flaeche, default=None)
        else:
            person = min(gefunden, key=lambda p: abs(p.mitte - self._x), default=None)
            if person and abs(person.mitte - self._x) > self.sprung:
                person = None
        self.person = person
        if person:
            neu = winkel(person.mitte, self.bildwinkel)
            if self._winkel is None:
                self._winkel, self._seit = neu, t
            else:
                dt = t - self._zuletzt
                self._winkel += (neu - self._winkel) * dt / (self.glaettung_s + dt)
            self._x, self._zuletzt = person.mitte, t
        if self._zuletzt is None or self._zuletzt - self._seit < self.bestaetigt_s:
            return None
        return self._winkel

    def drehung(self, w):
        """Vorgeschlagene Drehung in Grad, 0 in der Totzone. Bewegt nichts."""
        return 0.0 if w is None or abs(w) <= self.totzone else w
