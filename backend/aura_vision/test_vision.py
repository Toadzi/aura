"""Tests ohne Kamera und ohne Chip."""
import os
import unittest
from unittest import mock

import numpy as np

from .kamera import SEITE, Kamera, KameraFehler, befehl
from .ziel import Person, Zielfolger, personen, winkel
from .__main__ import suche


def ausgabe(*zeilen):
    """Wie vom Chip: 80 Klassen, Klasse 0 = Person."""
    leer = np.empty((0, 5), np.float32)
    return [np.array(zeilen, np.float32).reshape(-1, 5)] + [leer] * 79


def box(mitte, breite=0.2):
    return Person(0.9, mitte - breite / 2, 0.2, mitte + breite / 2, 0.9)


class Boxen(unittest.TestCase):
    def test_rand_wird_herausgerechnet(self):
        # 1280 x 800 füllt im Quadrat die Höhe von 0,1875 bis 0,8125
        p, = personen(ausgabe([0.1875, 0.25, 0.8125, 0.75, 0.9]), 1280, 800)
        for ist, soll in zip(p[1:], (0.25, 0, 0.75, 1)):
            self.assertAlmostEqual(ist, soll, places=5)

    def test_unsichere_und_andere_klassen_zaehlen_nicht(self):
        a = ausgabe([0.2, 0.2, 0.8, 0.8, 0.4])
        a[15] = np.array([[0.2, 0.2, 0.8, 0.8, 0.99]], np.float32)  # Katze
        self.assertEqual(personen(a, 1280, 800), [])

    def test_winkel(self):
        self.assertEqual([winkel(x, 120) for x in (0, 0.5, 1)], [-60, 0, 60])


class Folgen(unittest.TestCase):
    def setUp(self):
        self.f = Zielfolger(100)

    def lauf(self, gefunden, von, bis):
        w = None
        for i in range(round(von * 20), round(bis * 20)):
            w = self.f.bild(gefunden, i / 20)
        return w

    def test_einzelnes_bild_reicht_nicht(self):
        self.assertIsNone(self.f.bild([box(0.8)], 0))
        self.assertIsNone(self.lauf([], 0.05, 0.9))

    def test_winkel_und_totzone(self):
        w = self.lauf([box(0.8)], 0, 1)
        self.assertAlmostEqual(w, 30)
        self.assertAlmostEqual(self.f.drehung(w), 30)
        self.assertEqual(self.f.drehung(4), 0)
        self.assertEqual(self.f.drehung(None), 0)

    def test_bleibt_bei_der_person(self):
        self.lauf([box(0.2, 0.3)], 0, 1)
        self.assertAlmostEqual(self.lauf([box(0.2, 0.3), box(0.8, 0.4)], 1, 2), -30)

    def test_kurze_luecke_haelt_langer_verlust_nicht(self):
        self.lauf([box(0.8)], 0, 1)
        self.assertAlmostEqual(self.lauf([], 1, 1.5), 30)
        self.assertIsNone(self.lauf([], 1.5, 2.5))

    def test_bewegung_wird_geglaettet(self):
        self.lauf([box(0.5)], 0, 1)
        w = self.f.bild([box(0.6)], 1)
        self.assertTrue(0 < w < 5)
        self.assertAlmostEqual(self.lauf([box(0.6)], 1.05, 4), 10, places=1)


def testquelle(dauer, montage=0, voll=False):
    """ffmpeg erzeugt Testbilder im selben Format wie die Kamera."""
    b = befehl("x", montage, voll)
    return b[:b.index("-f")] + ["-re", "-f", "lavfi", "-i", f"testsrc=size=1280x800:rate=30:duration={dauer}"] \
        + b[b.index("-vf"):]


class Bildweg(unittest.TestCase):
    def test_kette_mit_testbildern(self):
        with Kamera(kommando=testquelle(5)) as k:
            bild, _ = k.neuestes()
            self.assertEqual(bild.shape, (SEITE, SEITE, 3))
            self.assertLess(abs(int(bild[0, 0, 0]) - 0x72), 4)  # grauer Rand
            texte = []
            netz = lambda b: ausgabe([0.3, 0.7, 0.8, 0.9, 0.9])
            m = suche(netz, k, Zielfolger(100), 1.2, 0.5, texte.append)
        self.assertGreater(m["bilder_s"], 20)
        self.assertIn("30° rechts", texte[-1])
        self.assertIsNotNone(k._prozess.returncode)

    def test_kopfueber_dreht_oben_unten_und_links_rechts(self):
        bilder = []
        for montage in (0, 180):
            with Kamera(kommando=testquelle(2, montage)) as k:
                bilder.append(k.neuestes()[0][120:520].astype(int))
        self.assertLess(np.abs(bilder[0][::-1, ::-1] - bilder[1]).mean(), 3)
        self.assertGreater(np.abs(bilder[0] - bilder[1]).mean(), 20)

    def test_volle_aufloesung_passt_zum_modellbild(self):
        for montage in (0, 180):
            with Kamera(kommando=testquelle(2, montage)) as a, Kamera(kommando=testquelle(2, montage, True), voll=True) as b:
                klein, (bild, _) = a.neuestes()[0], b.neuestes()
                self.assertEqual((b.vollbild.size, bild.shape), ((1280, 800), (SEITE, SEITE, 3)))
                self.assertLess(np.abs(klein.astype(int) - bild).mean(), 4)
            self.assertIsNone(b.vollbild)

    def test_vorschau_zeichnet_und_beendet(self):
        with mock.patch.dict(os.environ, SDL_VIDEODRIVER="dummy"):
            from . import vorschau as v
            ziel, unsicher = box(0.3), box(0.8)._replace(sicherheit=0.35)
            bild = np.full((SEITE, SEITE, 3), 90, np.uint8)
            with v.Vorschau(0.03) as f:
                self.assertTrue(f.zeige(bild, [ziel, unsicher], ziel, 0.5, "Person 30° rechts"))
                farbe = lambda x, y: tuple(f.flaeche.get_at((round(x * 1280) + 1, round(y * 800) - 100)))[:3]
                self.assertEqual(farbe(ziel.x1, ziel.y2), v.GRUEN)
                self.assertEqual(farbe(unsicher.x1, unsicher.y2), v.GRAU)
                self.assertEqual(farbe(0.6, 0.9), (90, 90, 90))
                v.pygame.event.post(v.pygame.event.Event(v.pygame.KEYDOWN, key=v.pygame.K_q))
                self.assertFalse(f.zeige(bild, [], None, 0.5, ""))

    def test_fehlende_kamera(self):
        with self.assertRaises(KameraFehler), Kamera("/dev/gibtsnicht") as k:
            k.neuestes()


if __name__ == "__main__":
    unittest.main()
