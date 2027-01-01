"""Ganzer Ablauf gegen die Firmware-Simulation. Keine Hardware, c++ nötig."""
import contextlib
import functools
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from backend.aura_ausdruck.ausdruck import KAMERAPUNKT, ROT, Ausdruck
from backend.aura_control.serial_link import ControllerError
from backend.aura_radar.test_ld2412 import rahmen

from . import aufmerksam, drehtest, test_drehtest
from .aufmerksam import kamera_an, mache_aufmerksam
from .drehtest import Blick
from .kamera import KameraFehler
from .test_drehtest import Welt

MESSUNG = {"richtung": 1, "bildwinkel": 82.0}


class Bildschirm:
    """Merkt sich, ob der rote Punkt gerade auf dem Display steht."""
    punkt = False

    def zeige(self, bild):
        self.punkt = bool((bild[KAMERAPUNKT] == ROT).all())


class AblaufTest(unittest.TestCase):
    setUpClass = classmethod(test_drehtest.SimulationTest.setUpClass.__func__)
    setUp = test_drehtest.SimulationTest.setUp

    def lauf(self, welt, bildschirm=None):
        """Gibt (Ergebnis oder Fehler, Fahrbefehle, Stellungen vor dem Sperren, Kamerabilder) zurück."""
        schirm = bildschirm or Bildschirm()
        fahrten, stellung, punkte = [], [], []
        move, stop = self.link.move, self.link.stop

        def fahre(achse, mdeg):
            fahrten.append((achse, mdeg, schirm.punkt))
            return move(achse, mdeg)

        def halte():
            s = self.link.status()
            stellung.append((s["pan"]["steps"], s["tilt"]["steps"]))
            return stop()

        @contextlib.contextmanager
        def kamera(aura):
            if not aura.kamerapunkt(True):
                raise ControllerError("Punkt fehlt")

            def sehen():
                aufmerksam.pruefe(aura)
                punkte.append(schirm.punkt)
                return welt.sehen()
            try:
                yield sehen
            finally:
                aura.kamerapunkt(False)

        with patch.object(self.link, "move", fahre), patch.object(self.link, "stop", halte), patch("sys.stderr"):
            try:
                with Ausdruck(self.link, schirm, ("PAN", "TILT")) as aura:
                    ergebnis = mache_aufmerksam(aura, lambda: kamera(aura), MESSUNG, lambda *_: None, 0.1,
                                                functools.partial(Blick, ruhe_s=0.05, dauer_s=0.25))
                    self.assertFalse(schirm.punkt)
            except Exception as e:
                ergebnis = e
        if not isinstance(ergebnis, Exception):     # reguläres Ende: Kopf wird abgesenkt
            self.assertEqual(fahrten.pop()[:2], ("TILT", -10000))
        self.assertTrue(all(punkte))            # nie ein Kamerabild ohne sichtbaren Punkt
        s = self.link.status()
        self.assertFalse(s["pan"]["armed"] or s["tilt"]["armed"])
        return ergebnis, fahrten, stellung[0], punkte

    def welt(self, person, **kw):
        return Welt(self.link, person, 82, **kw)

    def pruefe_gefunden(self, person, ziel):
        welt = self.welt(person)
        ergebnis, fahrten, stellung, _ = self.lauf(welt)
        self.assertIs(ergebnis, True)
        self.assertAlmostEqual(fahrten[0][1], ziel * 1000, delta=500)
        self.assertEqual(fahrten[0][0], "PAN")
        self.assertLess(welt.groesste, 20.1)
        nicken = [f for f in fahrten if f[0] == "TILT"]
        self.assertGreater(len(nicken), 3)
        self.assertFalse(any(punkt for *_, punkt in nicken))    # Kamera ist beim Nicken schon aus
        self.assertLessEqual(max(abs(f[1]) for f in nicken), 4000)
        self.assertEqual(stellung, (0, -88))

    def test_person_rechts(self):
        self.pruefe_gefunden(15, 15)

    def test_person_links(self):
        self.pruefe_gefunden(-15, -15)

    def test_person_am_bildrand_haelt_an_der_grenze(self):
        self.pruefe_gefunden(37, 20)

    def test_niemand_da_keine_fahrt(self):
        welt = self.welt(15)
        welt.sichtbar = lambda grad: False
        ergebnis, fahrten, stellung, punkte = self.lauf(welt)
        self.assertIs(ergebnis, False)
        self.assertTrue(punkte)
        self.assertTrue(all(ziel == 0 for _, ziel, _ in fahrten))
        self.assertEqual((welt.groesste, stellung), (0, (0, -88)))

    def test_person_geht_weg_kein_nicken_zur_mitte(self):
        welt = self.welt(15)
        welt.sichtbar = lambda grad: abs(grad) < 1
        ergebnis, fahrten, stellung, _ = self.lauf(welt)
        self.assertIs(ergebnis, False)
        self.assertGreater(welt.groesste, 14)
        self.assertTrue(all(z == 0 for a, z, _ in fahrten if a == "TILT"))
        self.assertEqual(stellung, (0, -88))

    def test_kamerafehler_stoppt_ohne_rueckfahrt(self):
        welt = self.welt(15)

        def weg(grad):
            if abs(grad) > 10:
                raise KameraFehler("Kabel")
            return []
        welt.extra = weg
        schirm = Bildschirm()
        ergebnis, fahrten, stellung, _ = self.lauf(welt, schirm)
        self.assertIsInstance(ergebnis, KameraFehler)
        self.assertEqual(len(fahrten), 1)
        self.assertGreater(stellung[0], 300)
        self.assertFalse(schirm.punkt)

    def test_displayausfall_keine_kamera_keine_fahrt(self):
        schirm = Mock()
        schirm.zeige.side_effect = OSError("SPI")
        schirm.punkt = False
        ergebnis, fahrten, _, punkte = self.lauf(self.welt(15), schirm)
        self.assertIsInstance(ergebnis, ControllerError)
        self.assertEqual((fahrten, punkte), ([], []))


class KameraAnTest(unittest.TestCase):
    def test_ohne_punkt_bleibt_die_kamera_aus(self):
        aura, kamera = Mock(fehler=None), Mock()
        aura.kamerapunkt.return_value = False
        with self.assertRaises(ControllerError), kamera_an(aura, None, kamera=kamera):
            pass
        kamera.assert_not_called()
        aura.kamerapunkt.assert_called_with(False)

    def test_punkt_geht_erst_nach_der_kamera_aus(self):
        ablauf = []
        aura = Mock(fehler=None)
        aura.kamerapunkt.side_effect = lambda an: ablauf.append(("punkt", an)) or True

        @contextlib.contextmanager
        def kamera(_):
            ablauf.append("an")
            yield Mock(neuestes=lambda: (None, time.monotonic()))
            ablauf.append("aus")
        netz = lambda bild: [np.array([[0.2, 0.4, 0.8, 0.6, 0.9]])]
        with kamera_an(aura, netz, kamera=kamera, einschwingen_s=0.01) as sehen:
            self.assertEqual(len(sehen()[0]), 1)
        self.assertEqual(ablauf, [("punkt", True), "an", "aus", ("punkt", False)])

    def test_vollbild_nur_fuer_netze_die_es_wollen_und_nur_solange_die_kamera_laeuft(self):
        aura, bild = Mock(fehler=None), object()

        class Netz:
            vollbild = None

            def __call__(self, _):
                assert self.vollbild is bild
                return [np.empty((0, 5))]

        @contextlib.contextmanager
        def kamera(_, voll):
            self.assertTrue(voll)
            yield Mock(neuestes=lambda: (None, time.monotonic()), vollbild=bild)
        netz = Netz()
        with kamera_an(aura, netz, kamera=kamera, einschwingen_s=0.01) as sehen:
            sehen()
        self.assertIsNone(netz.vollbild)


class Uart:
    """Liefert alle 20 ms denselben Rahmen, ohne Rahmen nur Stille."""
    in_waiting = 0

    def __init__(self, daten=b""):
        self.daten = daten

    def read(self, _):
        time.sleep(0.02)
        return self.daten

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class RadarTest(unittest.TestCase):
    def start(self, uart, *optionen):
        """Hauptprogramm bis zum Öffnen von Chip und ESP. (Rückgabe, Chip geöffnet, ESP geöffnet)"""
        with patch("sys.argv", ["aufmerksam", "--port", "x", *optionen]), \
                patch("builtins.input", return_value="FREI"), patch("builtins.print"), \
                patch.object(aufmerksam, "lade_messung", return_value=MESSUNG), \
                patch.object(aufmerksam.serial, "Serial", return_value=uart), \
                patch.dict("sys.modules", {"backend.aura_display.anzeige": Mock()}), \
                patch.object(aufmerksam, "Hailo", side_effect=aufmerksam.HailoFehler("Test")) as chip, \
                patch.object(aufmerksam, "AuraLink") as link:
            return aufmerksam.main(), chip.called, link.called

    def test_anwesenheit_startet_den_ablauf(self):
        self.assertTrue(aufmerksam.warte_auf_radar(Uart(rahmen()), 3))
        self.assertEqual(self.start(Uart(rahmen()), "--radar", "3")[1], True)

    def test_niemand_da_startet_nichts(self):
        self.assertEqual(self.start(Uart(rahmen(0)), "--radar", "4"), (0, False, False))

    def test_stummes_radar_ist_ein_fehler(self):
        self.assertEqual(self.start(Uart(), "--radar", "1"), (1, False, False))

    def test_frist_begrenzt(self):
        for wert in ("0", "301"):
            with patch("sys.stderr"), self.assertRaises(SystemExit):
                self.start(Uart(), "--radar", wert)


class FreigabeTest(unittest.TestCase):
    def test_ohne_frei_startet_nichts(self):
        with patch("sys.argv", ["aufmerksam"]), patch("builtins.input", return_value=""), \
                patch("builtins.print"), patch.object(aufmerksam, "lade_messung", return_value=MESSUNG), \
                patch.object(aufmerksam, "Hailo") as h, patch.object(aufmerksam, "AuraLink") as l:
            self.assertEqual(aufmerksam.main(), 1)
        h.assert_not_called()
        l.assert_not_called()

    def test_ohne_messung_keine_frage(self):
        with tempfile.TemporaryDirectory() as d, patch("sys.argv", ["aufmerksam"]), \
                patch.object(drehtest, "MESSDATEI", Path(d) / "fehlt.json"), patch("builtins.input") as frage:
            with self.assertRaises(SystemExit):
                aufmerksam.main()
        frage.assert_not_called()


if __name__ == "__main__":
    unittest.main()
