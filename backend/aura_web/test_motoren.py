"""Motorfreigabe gegen die Firmware-Simulation, mit echtem Ausdruck. Keine Hardware, c++ nötig."""
import contextlib
import functools
import threading
import time
import unittest
from unittest.mock import patch

from backend.aura_ausdruck.ausdruck import Ausdruck
from backend.aura_control.serial_link import ControllerError
from backend.aura_vision import test_drehtest
from backend.aura_vision.aufmerksam import mache_aufmerksam
from backend.aura_vision.drehtest import Blick
from backend.aura_vision.test_drehtest import Welt

from .geraete import Geraete, GeraeteFehler
from .test_web import warte


class Schirm:
    bilder = 0

    def zeige(self, _):
        self.bilder += 1


class SimulationTest(unittest.TestCase):
    setUpClass = classmethod(test_drehtest.SimulationTest.setUpClass.__func__)

    def setUp(self):
        test_drehtest.SimulationTest.setUp(self)
        self.schirm, self.notizen = Schirm(), []
        patcher = patch("sys.stderr")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.g = self.baue()
        self.addCleanup(lambda: self.g.schliesse())
        self.lebt = True

    def baue(self, **k):
        @contextlib.contextmanager
        def oeffne():
            with Ausdruck(self.link, self.schirm, ()) as aura:
                yield aura
        return Geraete(**{"oeffne": oeffne, "netz": contextlib.nullcontext,
                          "notiere": lambda *a: self.notizen.append(a), **k})

    def achse(self, name):
        s = self.link.status()[name]
        return s["steps"], s["armed"]

    def zustand(self):
        return self.g.status()["motoren"]["zustand"]

    def frei(self, warten=True, **k):
        k = self.g.motoren_frei(**k)

        def herz():
            while self.lebt and self.g.lebt(k):
                time.sleep(0.1)
        threading.Thread(target=herz, daemon=True).start()
        if warten:
            warte(lambda: self.zustand() == "frei", 10)
        return k

    def ziel(self, pan, tilt):
        warte(lambda: (self.achse("pan")[0], self.achse("tilt")[0]) == (pan, tilt), 10)

    def test_freigabe_fahren_absenken(self):
        self.g.gesicht("freude")
        k = self.frei()
        self.assertEqual((self.achse("pan"), self.achse("tilt")), ((0, True), (0, True)))
        self.g.bewege(k, {"PAN": 6})
        self.g.bewege(k, {"TILT": -9})                    # verdrängt die Drehung nicht
        self.ziel(160, -80)
        self.g.motoren_sperren()
        warte(lambda: self.zustand() == "aus", 10)
        self.assertEqual((self.achse("pan"), self.achse("tilt")), ((0, False), (-88, False)))
        bilder = self.schirm.bilder                       # Augen und Licht laufen weiter
        warte(lambda: self.schirm.bilder > bilder + 3)
        self.assertIsNone(self.g.status()["fehler"])

    def test_stopp_in_der_startfahrt_und_neue_freigabe(self):
        self.frei(warten=False)
        warte(lambda: self.link.status()["tilt"]["moving"])
        t = time.monotonic()
        self.g.motoren_stopp()
        self.assertLess(time.monotonic() - t, 0.3)
        steht = self.achse("tilt")
        self.assertFalse(steht[1])
        self.assertLess(steht[0], 0)
        warte(lambda: self.zustand() == "aus")
        self.assertEqual(self.achse("tilt"), steht)
        self.assertEqual(self.g.status()["motoren"]["grund"], "STOPP gedrückt")
        for befehl in (lambda: self.link.arm("PAN"), self.link.home_tilt, lambda: self.link.move("PAN", 5000)):
            with self.assertRaisesRegex(ControllerError, "motion_halted"):
                befehl()
        self.frei()
        self.assertEqual(self.achse("tilt"), (0, True))

    def test_stopp_in_der_drehung_ohne_rueckfahrt(self):
        k = self.frei()
        self.g.bewege(k, {"PAN": 20})
        warte(lambda: self.achse("pan")[0] > 60)
        self.g.motoren_stopp()
        steht = self.achse("pan")
        self.assertFalse(steht[1] or self.achse("tilt")[1])
        self.assertLess(steht[0], 533)
        warte(lambda: self.zustand() == "aus")
        self.assertEqual(self.achse("pan"), steht)

    def test_sofortiger_stopp_vor_dem_oeffnen(self):
        self.frei(warten=False)
        self.g.motoren_stopp()
        warte(lambda: self.zustand() == "aus")
        self.assertFalse(self.achse("tilt")[1] or self.achse("pan")[1])

    def test_seite_weg_sperrt_sofort(self):
        self.g = self.baue(lebt_s=0.6)
        k = self.frei()
        self.g.bewege(k, {"PAN": 20})
        self.lebt = False
        warte(lambda: self.zustand() == "aus")
        self.assertFalse(self.achse("pan")[1])
        self.assertIn("meldet sich nicht", self.g.status()["motoren"]["grund"])

    def test_uebernehmen(self):
        with self.assertRaises(GeraeteFehler):
            self.g.uebernehmen()
        self.g = self.baue(lebt_s=0.6)
        alt = self.frei()
        bis = self.g._freigabe.bis
        self.g.bewege(alt, {"PAN": 6})
        self.ziel(160, 0)
        neu = self.g.uebernehmen()
        self.assertFalse(self.g.lebt(alt))
        with self.assertRaises(GeraeteFehler):
            self.g.bewege(alt, {"PAN": 0})
        self.assertEqual(self.achse("pan"), (160, True))       # Übernahme bewegt und sperrt nichts
        self.assertEqual(self.g._freigabe.bis, bis)
        self.g.bewege(neu, {"TILT": 5})
        warte(lambda: self.zustand() == "aus")                 # neue Seite ohne Lebenszeichen
        self.assertIn("meldet sich nicht", self.g.status()["motoren"]["grund"])
        with self.assertRaises(GeraeteFehler):
            self.g.uebernehmen()

    def test_eingestellte_zeit_senkt_ruhig_ab(self):
        t = time.monotonic()
        k = self.frei(dauer_s=6)
        self.g.bewege(k, {"PAN": 6})
        self.assertLessEqual(self.g.status()["motoren"]["rest_s"], 6)
        warte(lambda: self.zustand() == "aus", 15)
        self.assertGreater(time.monotonic() - t, 6)
        self.assertEqual(self.g.status()["motoren"]["grund"], "Eingestellte Zeit abgelaufen")
        self.assertEqual((self.achse("pan"), self.achse("tilt")), ((0, False), (-88, False)))

    def test_jede_geste_endet_in_der_mitte(self):
        k = self.frei()
        for name in ("ja", "nein"):
            self.g.geste(k, name)
            time.sleep(0.3)
            warte(lambda: not self.g._aura.bewegt, 15)
            self.assertIsNone(self.g._aura.fehler)
            self.assertEqual((self.achse("pan")[0], self.achse("tilt")[0]), (0, 0), name)

    def person(self, welt):
        @contextlib.contextmanager
        def kamera(aura, netz, zeige_bild):
            yield welt.sehen
        blick = functools.partial(Blick, ruhe_s=0.05, dauer_s=0.25)
        self.g = self.baue(kamera=kamera, zur_person=lambda aura, kam, melde: mache_aufmerksam(
            aura, kam, {"richtung": 1, "bildwinkel": 82.0}, melde, 0.1, blick))
        k = self.frei()
        self.g.kamera_start(k)
        return k

    def test_zur_person(self):
        welt = Welt(self.link, 14, 82)
        self.person(welt)
        warte(lambda: self.g.status()["kamera"]["zustand"] == "aus", 20)
        self.assertGreater(welt.groesste, 8)
        warte(lambda: ("web", "person", "Person gefunden") in self.notizen)
        self.ziel(0, 0)
        self.assertEqual(self.zustand(), "frei")

    def test_stopp_beim_drehen_zur_person(self):
        self.person(Welt(self.link, 18, 82))
        warte(lambda: self.achse("pan")[0] > 30, 10)
        self.g.motoren_stopp()
        steht = self.achse("pan")
        warte(lambda: self.zustand() == "aus" and self.g.status()["kamera"]["zustand"] == "aus", 10)
        self.assertEqual(self.achse("pan"), steht)
        self.assertFalse(steht[1])


if __name__ == "__main__":
    unittest.main()
