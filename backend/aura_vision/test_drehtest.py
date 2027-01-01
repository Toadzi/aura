"""Drehung nach Kamerabild gegen die Firmware-Simulation. Keine Hardware, c++ nötig.

Die simulierte Person steht fest im Raum, ihre Bildposition folgt den Motorimpulsen.
"""
import os
import pty
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from backend.aura_control.serial_link import AuraLink

from . import drehtest
from .drehtest import Abbruch, Blick, Pan, messen, zur_person
from .kamera import KameraFehler
from .ziel import Person

TESTS = Path(__file__).resolve().parents[2] / "firmware/aura_motion/tests"
STILL = lambda *_: None


def box(x, breite=0.3, s=0.9):
    return Person(s, x - breite / 2, 0.1, x + breite / 2, 0.9)


class Welt:
    """Person bei `person` Grad, Kamera mit wahrem Bildwinkel und wahrer Drehrichtung."""

    def __init__(self, link, person, bildwinkel=120, richtung=1):
        self.link, self.person = link, person
        self.bildwinkel, self.richtung = bildwinkel, richtung
        self.groesste = 0.0
        self.extra = lambda grad: []
        self.sichtbar = lambda grad: True

    def sehen(self):
        time.sleep(0.01)
        grad = self.link.status()["pan"]["steps"] * 360 / 9600
        self.groesste = max(self.groesste, abs(grad))
        x = 0.5 + (self.person - self.richtung * grad) / self.bildwinkel
        return ([box(x)] if self.sichtbar(grad) else []) + self.extra(grad), time.monotonic()


class SimulationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ordner = tempfile.TemporaryDirectory()
        cls.addClassCleanup(ordner.cleanup)
        cls.sim = Path(ordner.name) / "sim"
        subprocess.run(["c++", "-std=c++17", f"-I{TESTS}", str(TESTS / "host_test.cpp"), "-o", str(cls.sim)],
                       check=True)

    def setUp(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, slave)
        esp = subprocess.Popen([self.sim, "--stdio"], stdin=master, stdout=master)
        os.close(master)
        self.addCleanup(lambda: (esp.terminate(), esp.wait(timeout=2)))
        self.link = self.enterContext(AuraLink(os.ttyname(slave)))

    def lauf(self, welt, aktion):
        """Führt aktion(blick, pan) aus und gibt (Ergebnis, Stellung vor dem Sperren) zurück."""
        stellung = []
        stop = self.link.stop

        def merke():
            stellung.append(self.link.status()["pan"]["steps"])
            return stop()

        with patch.object(self.link, "stop", merke):
            try:
                with Pan(self.link) as pan:
                    ergebnis = aktion(Blick(welt.sehen, 0.05, 0.25), pan)
            except Exception as e:
                ergebnis = e
        self.assertFalse(self.link.status()["pan"]["armed"])
        self.assertFalse(self.link.status()["tilt"]["armed"])
        return ergebnis, stellung[0]

    def test_messen_findet_richtung_und_bildwinkel(self):
        for wahr, richtung in ((120, 1), (148, -1)):
            welt = Welt(self.link, 8, wahr, richtung)
            m, stellung = self.lauf(welt, lambda b, p: messen(b, p, STILL))
            self.assertEqual(m["richtung"], richtung)
            self.assertAlmostEqual(m["bildwinkel"], wahr, delta=2)
            self.assertEqual(stellung, 0)
            self.assertLess(welt.groesste, 5.1)

    def test_dreht_in_beiden_richtungen_zur_person(self):
        for person, richtung in ((9, 1), (-9, 1), (9, -1)):
            welt = Welt(self.link, person, richtung=richtung)
            rest, stellung = self.lauf(welt, lambda b, p: zur_person(b, p, richtung, 120, STILL))
            self.assertLess(abs(rest), 1)
            self.assertEqual(stellung, 0)

    def test_bewegung_waehrend_der_fahrt_wird_einmal_nachgestellt(self):
        welt = Welt(self.link, 6)

        def ruecken(grad):
            if abs(grad) > 3:
                welt.person = 11.5
            return []
        welt.extra = ruecken       # wirkt ab dem nächsten Bild
        fahrten = []

        def aktion(b, p):
            fahre = p.fahre
            p.fahre = lambda g, *a: (fahrten.append(g), fahre(g, *a))
            return zur_person(b, p, 1, 120, STILL)
        rest, stellung = self.lauf(welt, aktion)
        self.assertEqual(len(fahrten), 3)       # hindrehen, nachstellen, zurück
        self.assertAlmostEqual(rest, 1.5, delta=0.5)
        self.assertEqual(stellung, 0)

    def test_grenze_gilt_auch_bei_weit_entfernter_person(self):
        welt = Welt(self.link, 40)
        rest, stellung = self.lauf(welt, lambda b, p: zur_person(b, p, 1, 120, STILL))
        self.assertAlmostEqual(rest, 30, delta=1)
        self.assertLess(welt.groesste, 10.1)
        self.assertEqual(stellung, 0)

    def test_person_in_der_mitte_keine_fahrt(self):
        welt = Welt(self.link, 3)
        self.lauf(welt, lambda b, p: zur_person(b, p, 1, 120, STILL))
        self.assertEqual(welt.groesste, 0)

    def test_verlust_springen_und_falsche_richtung_enden_in_der_mitte(self):
        weg = Welt(self.link, 9)
        weg.sichtbar = lambda grad: abs(grad) < 1
        sprung = Welt(self.link, 9)
        sprung.sichtbar = weg.sichtbar
        sprung.extra = lambda grad: [box(0.2)] if abs(grad) >= 1 else []
        falsch = Welt(self.link, 9, richtung=-1)
        for welt in (weg, sprung, falsch):
            fehler, stellung = self.lauf(welt, lambda b, p: zur_person(b, p, 1, 120, STILL))
            self.assertIsInstance(fehler, Abbruch)
            self.assertGreater(welt.groesste, 1)
            self.assertEqual(stellung, 0)

    def test_kamerafehler_stoppt_ohne_rueckfahrt(self):
        welt = Welt(self.link, 9)

        def weg(grad):
            if abs(grad) > 8:
                raise KameraFehler("Kabel")
            return []
        welt.extra = weg
        fehler, stellung = self.lauf(welt, lambda b, p: zur_person(b, p, 1, 120, STILL))
        self.assertIsInstance(fehler, KameraFehler)
        self.assertGreater(stellung, 200)

    def test_grenze_im_antrieb(self):
        fehler, _ = self.lauf(Welt(self.link, 0), lambda b, p: p.fahre(10.5))
        self.assertIsInstance(fehler, ValueError)


class BlickTest(unittest.TestCase):
    def miss(self, *bilder, erwartet=None):
        n = iter(range(10 ** 6))

        def sehen():
            time.sleep(0.002)
            return bilder[next(n) % len(bilder)], time.monotonic()
        return Blick(sehen, 0, 0.08).miss(erwartet)

    def test_messung(self):
        self.assertAlmostEqual(self.miss([box(0.6), box(0.1, 0.1)]), 0.6)
        self.assertAlmostEqual(self.miss([box(0.6), box(0.2, 0.1)], erwartet=0.22), 0.2)

    def test_unklares_bild(self):
        for bilder in ([[]], [[box(0.5)], []], [[box(0.3)], [box(0.6)]], [[box(0.86)]]):
            with self.assertRaises(Abbruch):
                self.miss(*bilder)


class FreigabeTest(unittest.TestCase):
    def test_ohne_frei_weder_kamera_noch_motor(self):
        with patch("sys.argv", ["drehtest", "messen"]), patch("builtins.input", return_value="ja"), \
                patch("builtins.print"), patch.object(drehtest, "Hailo") as h, \
                patch.object(drehtest, "Kamera") as k, patch.object(drehtest, "AuraLink") as l:
            self.assertEqual(drehtest.main(), 1)
        for m in (h, k, l):
            m.assert_not_called()

    def test_person_braucht_eine_messung(self):
        with tempfile.TemporaryDirectory() as d, patch("sys.argv", ["drehtest", "person"]), \
                patch.object(drehtest, "MESSDATEI", Path(d) / "fehlt.json"), patch("builtins.input") as frage:
            with self.assertRaises(SystemExit):
                drehtest.main()
        frage.assert_not_called()

    def test_strg_c_stoppt_ohne_rueckfahrt(self):
        link = Mock()
        with self.assertRaises(KeyboardInterrupt), Pan(link):
            raise KeyboardInterrupt
        link.move.assert_not_called()
        link.stop.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
