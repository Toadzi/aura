"""Ohne Kamera und Chip: python -m unittest backend.aura_vision.test_gesten"""
import math
import unittest

import numpy as np

from . import hand
from .gesten import BEIDE, HAND, WINKEN, Gestenerkenner, schwuenge
from .pose import Koerper, entschluessle


def person(x=320, links=None, rechts=None, breite=80, sicher=0.9):
    """links/rechts: Handgelenk (dx, dy) zur Schultermitte in Schulterbreiten, y nach oben positiv."""
    p = np.zeros((17, 3))
    p[:, 2] = sicher
    p[5, :2], p[6, :2] = (x + breite / 2, 300), (x - breite / 2, 300)
    for nr, hand in ((9, links or (0.6, -1.5)), (10, rechts or (-0.6, -1.5))):
        p[nr, :2] = x + hand[0] * breite, 300 - hand[1] * breite
    return Koerper(0.9, (x - breite, 200, x + breite, 600), p)


def spiele(e, dauer, bild, von=0.0, takt=1 / 15, zeichen=None):
    """bild(t) liefert Körper. Gibt alle gemeldeten Gesten zurück."""
    ergebnis = []
    for i in range(round(dauer / takt)):
        t = i * takt
        g = e.bild(bild(t), von + t, zeichen and (lambda k: [None, zeichen(t)]))
        if g:
            ergebnis.append(g)
    return ergebnis


def winkt(t, hub=0.4, hz=1.5, **k):
    return [person(rechts=(-0.7 + hub * math.sin(2 * math.pi * hz * t), 1.0), **k)]


class GestenTest(unittest.TestCase):
    def test_haende_unten(self):
        self.assertEqual(spiele(Gestenerkenner(), 5, lambda t: [person()]), [])

    def test_winken_genau_einmal_und_unabhaengig_vom_abstand(self):
        for breite in (30, 80, 200):
            self.assertEqual(spiele(Gestenerkenner(), 6, lambda t: winkt(t, breite=breite)), [WINKEN])

    def test_winken_waehrend_der_rumpf_dreht(self):
        self.assertEqual(spiele(Gestenerkenner(), 4, lambda t: winkt(t, x=250 + 40 * t)), [WINKEN])

    def test_hand_und_beide_haende(self):
        self.assertEqual(spiele(Gestenerkenner(), 4, lambda t: [person(links=(0.7, 1))]), [HAND])
        self.assertEqual(spiele(Gestenerkenner(), 4, lambda t: [person(links=(0.7, 1), rechts=(-0.7, 1))]), [BEIDE])
        # Zweite Hand kommt 0,4 s später: nicht vorschnell „Hand heben“ melden
        self.assertEqual(spiele(Gestenerkenner(), 4, lambda t: [
            person(links=(0.7, 1), rechts=(-0.7, 1) if t > 0.4 else None)]), [BEIDE])

    def test_kurzes_heben_zaehlt_nicht(self):
        self.assertEqual(spiele(Gestenerkenner(), 3, lambda t: [person(links=(0.7, 1) if t < 0.7 else None)]), [])

    def test_nach_dem_senken_wieder_moeglich(self):
        self.assertEqual(spiele(Gestenerkenner(), 9, lambda t: [
            person(links=(0.7, 1) if t < 3 or t > 5 else None)]), [HAND, HAND])

    def test_unsichere_punkte_und_kleine_personen(self):
        self.assertEqual(spiele(Gestenerkenner(), 4, lambda t: winkt(t, sicher=0.3)), [])
        self.assertEqual(spiele(Gestenerkenner(), 4, lambda t: winkt(t, breite=8)), [])

    def test_personenwechsel_mischt_keine_spuren(self):
        # Zwei Personen an verschiedenen Orten, jeweils nur kurz mit erhobener Hand
        self.assertEqual(spiele(Gestenerkenner(), 3, lambda t: [
            person(x=120 if int(t / 0.5) % 2 else 520, links=(0.7, 1))]), [])

    def test_schwuenge(self):
        self.assertEqual(schwuenge([0, 0.1, 0, 0.1]), 0)
        self.assertEqual(schwuenge([0, 0.5, 0, 0.5]), 3)
        self.assertEqual(schwuenge([]), 0)


def handpunkte(lang="", daumen=(20, -20), drehung=0.0, groesse=1.0):
    """Handfläche 100 lang, Finger nach oben. lang: gestreckte Finger aus „zmrk“, daumen: Spitze ab Gelenk 2."""
    p = np.zeros((21, 3))
    p[1:4, :2] = (30, -20), (45, -45), (45 + daumen[0] / 2, -45 + daumen[1] / 2)
    p[4, :2] = 45 + daumen[0], -45 + daumen[1]
    for i, (name, x) in enumerate(zip("zmrk", (30, 10, -10, -30))):
        weite = x * 1.6 if name in lang else x
        p[5 + 4 * i:9 + 4 * i, :2] = ((x, -95), (x, -140), (weite, -165), (weite * 1.2, -190)) if name in lang \
            else ((x, -95), (x, -125), (x, -100), (x, -75))
    c, s = math.cos(math.radians(drehung)), math.sin(math.radians(drehung))
    p[:, :2] = p[:, :2] @ np.array(((c, s), (-s, c))) * groesse
    return p


class HandTest(unittest.TestCase):
    def test_zeichen(self):
        ring = handpunkte("mrk")
        ring[8, :2], ring[4, :2] = (45, -120), (50, -115)
        for erwartet, p in ((hand.ZEIGEFINGER, handpunkte("z")), (hand.VICTORY, handpunkte("zm")), (hand.OK, ring),
                            (None, handpunkte()), (None, handpunkte("zmrk")), (None, handpunkte("zk"))):
            self.assertEqual(hand.deute(p), erwartet)
        self.assertIsNone(hand.deute(handpunkte("z", groesse=0.08)))             # zu klein
        self.assertIsNone(hand.deute(handpunkte("z", drehung=90)))               # zeigt zur Seite

    def test_daumen_nur_nach_oben_oder_unten(self):
        # Finger zur Seite, Daumen quer dazu: beide Drehrichtungen
        faust = dict(daumen=(75, 0))
        self.assertEqual(hand.deute(handpunkte(drehung=-90, **faust)), hand.DAUMEN_HOCH)
        self.assertEqual(hand.deute(handpunkte(drehung=90, **faust)), hand.DAUMEN_RUNTER)
        self.assertIsNone(hand.deute(handpunkte(drehung=0, **faust)))
        self.assertIsNone(hand.deute(handpunkte(drehung=-90, daumen=(-10, -40))))       # Daumen angelegt

    def test_ausschnitt_hin_und_zurueck(self):
        a = hand.Ausschnitt(300, 200, 100, math.radians(30))
        p = a.zurueck(np.array([(112, 112, 0), (112, 0, 224)], float))
        np.testing.assert_allclose(p[0], (300, 200, 0), atol=1e-6)
        np.testing.assert_allclose(p[1], (300 + 50 * math.cos(math.pi / 6), 225, 100), atol=1e-6)

    def test_haende_nur_mit_sicherem_arm_ueber_dem_schoss(self):
        rufe = []
        netz = lambda a: rufe.append(a.shape) or (0.9, handpunkte("z", groesse=0.8) + (112, 200, 0))
        k = np.zeros((17, 3))
        k[:, 2] = 0.9
        k[[5, 6], :2], k[[7, 8], :2] = ((400, 300), (300, 300)), ((420, 400), (280, 400))
        k[9, :2], k[10, :2] = (420, 320), (280, 480)              # links erhoben, rechts im Schoß
        haende = hand.Haende(netz)
        from PIL import Image
        bild = Image.new("RGB", (800, 600))
        links, rechts = haende.finde(bild, k)
        self.assertIsNone(rechts)
        self.assertEqual((hand.deute(links), rufe), (hand.ZEIGEFINGER, [(224, 224, 3)] * 2))
        k[7, 2] = 0.1
        self.assertEqual(haende.finde(bild, k), [None, None])
        k[7, 2] = 0.9
        self.assertEqual(hand.Haende(lambda a: (0.1, np.zeros((21, 3)))).finde(bild, k), [None, None])


class FingerzeichenTest(unittest.TestCase):
    def test_gehalten_genau_einmal_und_wieder_nach_loslassen(self):
        e = Gestenerkenner()
        self.assertEqual(spiele(e, 9, lambda t: [person()], zeichen=lambda t: hand.DAUMEN_HOCH if t < 4 or t > 6 else None),
                         [hand.DAUMEN_HOCH] * 2)

    def test_kurz_oder_flackernd_zaehlt_nicht(self):
        for z in (lambda t: hand.OK if t < 0.6 else None, lambda t: hand.OK if int(t * 15) % 2 else None,
                  lambda t: hand.ZEICHEN[int(t / 0.4) % 3]):
            self.assertEqual(spiele(Gestenerkenner(), 5, lambda t: [person()], zeichen=z), [])

    def test_zeichen_mit_erhobener_hand_geht_vor(self):
        # Zeichen erst 0,6 s nach dem Heben geformt, vor Ablauf der Haltezeit von „Hand heben“
        self.assertEqual(spiele(Gestenerkenner(), 5, lambda t: [person(rechts=(-0.7, 0.5))],
                                zeichen=lambda t: hand.VICTORY if t > 0.6 else None), [hand.VICTORY])
        self.assertEqual(spiele(Gestenerkenner(), 5, lambda t: [person(rechts=(-0.7, 0.5))],
                                zeichen=lambda t: None), [HAND])

    def test_winken_mit_offener_hand_bleibt_winken(self):
        self.assertEqual(spiele(Gestenerkenner(), 5, winkt, zeichen=lambda t: None), [WINKEN])


class DecoderTest(unittest.TestCase):
    def test_eine_person_mit_doppeltem_treffer(self):
        boxen, sicher, punkte = np.zeros((20, 20, 64)), np.zeros((20, 20, 1)), np.zeros((20, 20, 51))
        for x, s in ((10, 0.9), (11, 0.7)):
            sicher[8, x] = s
            for k, stufe in enumerate((3 + x - 10, 4, 3 - x + 10, 6)):
                boxen[8, x, 16 * k + stufe] = 50
            punkte[8, x, :3] = 1, -0.5, 10
        k, = entschluessle([boxen, sicher, punkte])
        self.assertEqual(k.sicherheit, 0.9)
        np.testing.assert_allclose(k.box, (240, 144, 432, 464), atol=0.01)
        np.testing.assert_allclose(k.punkte[0], (384, 224, 1), atol=0.01)


if __name__ == "__main__":
    unittest.main()
