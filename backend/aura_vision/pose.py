"""Zwei Modelle auf dem Hailo-8: YOLOv8m-pose für 17 Körperpunkte (COCO-Reihenfolge), dazu Handpunkte."""
from __future__ import annotations

import os
from pathlib import Path
from typing import NamedTuple

import numpy as np

from . import hand
from .hailo import Hailo, HailoFehler

MODELL = Path(os.environ.get("AURA_POSE_MODELL", "~/.local/share/aura/models/yolov8m_pose_h8.hef")).expanduser()
SEITE = 640
PUNKTE = 17


class Koerper(NamedTuple):
    """Koordinaten in Pixeln des quadratischen Modellbilds."""
    sicherheit: float
    box: tuple[float, float, float, float]      # x1, y1, x2, y2
    punkte: np.ndarray                          # 17 × (x, y, Sicherheit)


def _iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    s = w * h
    return s / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - s)


def entschluessle(felder, schwelle=0.5, ueberlappung=0.6):
    """Rohausgaben (h, w, 64 | 1 | 51) je Raster in Körper umrechnen, doppelte Treffer entfernen."""
    raster = {}
    for f in felder:
        raster.setdefault(f.shape[0], {})[f.shape[2]] = f
    treffer = []
    for h, teile in raster.items():
        weite = SEITE / h
        for y, x in zip(*np.nonzero(teile[1][..., 0] >= schwelle)):
            # Kantenabstände als Verteilung über 16 Stufen
            v = teile[64][y, x].reshape(4, 16)
            v = np.exp(v - v.max(axis=1, keepdims=True))
            links, oben, rechts, unten = (v / v.sum(axis=1, keepdims=True)) @ np.arange(16)
            box = tuple(float(k * weite) for k in (x + .5 - links, y + .5 - oben, x + .5 + rechts, y + .5 + unten))
            p = teile[3 * PUNKTE][y, x].reshape(PUNKTE, 3).astype(float)
            punkte = np.column_stack(((p[:, 0] * 2 + x) * weite, (p[:, 1] * 2 + y) * weite, 1 / (1 + np.exp(-p[:, 2]))))
            treffer.append(Koerper(float(teile[1][y, x, 0]), box, punkte))
    ergebnis = []
    for t in sorted(treffer, key=lambda t: -t.sicherheit):
        if all(_iou(t.box, e.box) < ueberlappung for e in ergebnis):
            ergebnis.append(t)
    return ergebnis


class Pose(Hailo):
    """Liefert Boxen wie Hailo, die Körperpunkte des letzten Bilds stehen in koerper.

    zeichen() liest dazu die Hände aus vollbild, dem Kamerabild in voller Auflösung.
    """

    def __init__(self, modell=MODELL, handmodell=hand.MODELL):
        super().__init__(modell)
        self.handmodell = Path(handmodell)
        self.koerper, self.vollbild = [], None
        self._hand = None

    def _lade_weitere(self):
        from hailo_platform import FormatType
        if not self.handmodell.exists():
            raise HailoFehler(f"Modell fehlt: {self.handmodell}")
        plan = self._chip.create_infer_model(str(self.handmodell))
        plan.set_batch_size(1)
        plan.input().set_format_type(FormatType.UINT8)
        for ausgang in plan.outputs:
            ausgang.set_format_type(FormatType.FLOAT32)
        felder = {o.name.split("/")[-1]: np.empty(o.shape, np.float32) for o in plan.outputs}
        if {n: f.size for n, f in felder.items()} != {"fc1": 63, "fc2": 1, "fc3": 63, "fc4": 1}:
            raise HailoFehler("Handmodell hat nicht die erwarteten Ausgaben")
        netz = plan.configure()
        eingang = np.empty(plan.input().shape, np.uint8)
        puffer = netz.create_bindings()
        puffer.input().set_buffer(eingang)
        for o in plan.outputs:
            puffer.output(o.name).set_buffer(felder[o.name.split("/")[-1]])
        self._hand = plan, netz, puffer, eingang, felder

    def _loese_weitere(self):
        if self._hand:
            plan, netz, puffer, *_ = self._hand
            self._hand = None
            del puffer, netz, plan             # gleiche Reihenfolge wie beim Körpermodell

    def _lies_hand(self, ausschnitt):
        """(Sicherheit, 21 Handpunkte in Pixeln des Ausschnitts). fc3 und fc4 werden nicht gebraucht."""
        _, netz, puffer, eingang, felder = self._hand
        np.copyto(eingang, ausschnitt)
        try:
            netz.run([puffer], 2000)
        except Exception as e:
            raise HailoFehler(f"Handauswertung fehlgeschlagen: {e}") from e
        return float(felder["fc2"][0]), felder["fc1"].reshape(21, 3).copy()

    def zeichen(self, koerper):
        """Fingerzeichen beider Hände eines Körpers aus dem letzten Bild, je Arm Name oder None."""
        punkte = koerper.punkte.copy()
        faktor = self.vollbild.width / SEITE
        rand = (SEITE - self.vollbild.height / faktor) / 2
        punkte[:, :2] = (punkte[:, :2] - (0, rand)) * faktor
        return [p if p is None else hand.deute(p)
                for p in hand.Haende(self._lies_hand).finde(self.vollbild, punkte)]

    def _binde_ausgaenge(self, plan, puffer):
        self._ausgang = {o.name: np.empty(o.shape, np.float32) for o in plan.outputs}
        if sorted(f.shape[2] for f in self._ausgang.values()) != [1] * 3 + [51] * 3 + [64] * 3:
            raise HailoFehler("Modell hat nicht die erwarteten Ausgaben für Körperpunkte")
        for name, feld in self._ausgang.items():
            puffer.output(name).set_buffer(feld)

    def _ergebnis(self):
        self.koerper = entschluessle(self._ausgang.values())
        boxen = np.array([(k.box[1], k.box[0], k.box[3], k.box[2], k.sicherheit) for k in self.koerper])
        return [boxen.reshape(-1, 5) / (SEITE, SEITE, SEITE, SEITE, 1)]
