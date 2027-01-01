"""Ausdruck gegen die Firmware-Simulation: python -m unittest backend.aura_ausdruck.test_ausdruck

Keine Hardware. Kompiliert den echten Sketch mit simulierten GPIOs (c++ nötig).
"""
import os
import pty
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from backend.aura_control.serial_link import AuraLink, ControllerError
from backend.aura_display.augen import EMOTIONEN

from .__main__ import main
from .ausdruck import Ausdruck
from .bewegung import ACHSE_VON, BEWEGUNGEN, GESTENFOLGEN, Bewegungssteuerung, pruefe

TESTS = Path(__file__).resolve().parents[2] / "firmware/aura_motion/tests"


def ruhender_link():
    link = Mock()
    link.status.return_value = {a: {"armed": True, "moving": False, "steps": 0} for a in ("pan", "tilt")}
    return link


class FolgenTest(unittest.TestCase):
    def test_jede_emotion_legt_beide_achsen_fest(self):
        self.assertEqual(set(BEWEGUNGEN), set(EMOTIONEN))
        for name, folge in BEWEGUNGEN.items():
            self.assertLessEqual({"PAN", "TILT"}, {art for art, _ in folge}, name)

    def test_gesten_enden_in_der_mitte(self):
        self.assertFalse(set(GESTENFOLGEN) & set(EMOTIONEN))
        for name, folge in GESTENFOLGEN.items():
            pruefe(folge)
            for achse in {ACHSE_VON[art] for art, _ in folge if art != "PAUSE"}:
                self.assertEqual([w for a, w in folge if ACHSE_VON.get(a) == achse][-1], 0, name)

    def test_schnell_nur_unten_und_nach_ruhiger_fahrt(self):
        for name, folge in (BEWEGUNGEN | GESTENFOLGEN).items():
            unten = [s for s in folge if ACHSE_VON.get(s[0]) == "PAN"]
            for vor, schritt in zip([None, *unten], unten):
                if schritt[0] == "SCHNELL":
                    self.assertIsNotNone(vor, name)
                    self.assertLessEqual(abs(vor[1]), 10, name)
        link = ruhender_link()
        with Bewegungssteuerung(link, ("TILT",)) as b:
            b.fahre((("SCHNELL", 5),))
            while b.beschaeftigt:
                time.sleep(0.01)
        link.move_fast.assert_not_called()

    def test_grenzen(self):
        for schritt in (("PAN", 21), ("TILT", -11), ("SCHNELL", 11)):
            with self.assertRaises(ValueError):
                pruefe((schritt,))

    def test_gesperrte_achse_wird_nie_gefahren(self):
        link = ruhender_link()
        with Bewegungssteuerung(link, ("PAN",)) as b:
            b.fahre((("TILT", 5), ("PAN", 5)))
            while b.beschaeftigt:
                time.sleep(0.01)
        self.assertEqual([c.args for c in link.move.call_args_list], [("PAN", 5000), ("PAN", 0)])
        link.arm.assert_called_once_with("PAN")
        link.home_tilt.assert_not_called()

    def test_kopf_startet_mit_startfahrt_und_wird_abgesenkt(self):
        link = ruhender_link()
        with Bewegungssteuerung(link, ("PAN", "TILT")):
            link.home_tilt.assert_called_once_with()
        link.zero.assert_called_once_with("PAN")        # Tilt nie von Hand genullt
        self.assertEqual([c.args for c in link.move.call_args_list],
                         [("PAN", 0), ("TILT", 0), ("TILT", -10000)])

    def test_gescheiterte_startfahrt_sperrt_und_faehrt_nicht(self):
        link, anzeige = ruhender_link(), Mock()
        link.home_tilt.side_effect = ControllerError("bad_command")
        aura = Ausdruck(link, anzeige, ("PAN", "TILT"))
        with self.assertRaises(ControllerError), aura:
            pass
        link.move.assert_not_called()
        link.stop.assert_called()
        self.assertFalse(aura._thread.is_alive())

    def test_fehler_sperrt_und_faehrt_nicht_weiter(self):
        link = ruhender_link()
        link.move.side_effect = ControllerError("axis_disarmed")
        with patch("sys.stderr"), Bewegungssteuerung(link, ("PAN", "TILT")) as b:
            b.setze("freude")
            while b.beschaeftigt:
                time.sleep(0.01)
        self.assertIsInstance(b.fehler, ControllerError)
        link.move.assert_called_once()
        link.stop.assert_called()

    def test_abbruch_faehrt_nicht_zur_mitte(self):
        link = ruhender_link()
        with self.assertRaises(KeyboardInterrupt), Bewegungssteuerung(link, ("PAN",)):
            raise KeyboardInterrupt
        link.move.assert_not_called()
        link.stop.assert_called()

    def test_ohne_freigabe_keine_verbindung(self):
        with patch("sys.argv", ["ausdruck"]), patch("builtins.input", return_value=""), \
                patch("builtins.print"), patch("backend.aura_ausdruck.__main__.AuraLink") as link:
            self.assertEqual(main(), 1)
        link.assert_not_called()


class FirmwareTest(unittest.TestCase):
    # AURA_ALLE=1 fährt alles (gut eine Minute), AURA_NAMEN="nein freude" nur diese,
    # sonst eine Auswahl.
    NAMEN = os.environ.get("AURA_NAMEN", "").split() or (
        [*EMOTIONEN, *GESTENFOLGEN] if os.environ.get("AURA_ALLE") else ["freude", "verwirrt", "nein"])

    def test_auf_der_simulierten_firmware(self):
        with tempfile.TemporaryDirectory() as ordner:
            sim = Path(ordner) / "sim"
            subprocess.run(["c++", "-std=c++17", f"-I{TESTS}", str(TESTS / "host_test.cpp"),
                            "-o", str(sim)], check=True)
            master, slave = pty.openpty()
            self.addCleanup(os.close, slave)
            esp = subprocess.Popen([sim, "--stdio"], stdin=master, stdout=master)
            os.close(master)
            anzeige = Mock()
            try:
                with AuraLink(os.ttyname(slave)) as link:
                    with Ausdruck(link, anzeige, ("PAN", "TILT")) as aura:
                        for name in self.NAMEN:
                            folge = (BEWEGUNGEN | GESTENFOLGEN)[name]
                            (aura.geste if name in GESTENFOLGEN else aura.zeige)(name)
                            aura.warte()
                            self.assertIsNone(aura.fehler, name)
                            status = link.status()
                            for achse, je_grad in (("PAN", 9600 / 360), ("TILT", 3200 / 360)):
                                ziele = [w for a, w in folge if ACHSE_VON.get(a) == achse]
                                if not ziele:
                                    continue
                                ziel = ziele[-1]
                                self.assertAlmostEqual(status[achse.lower()]["steps"],
                                                       ziel * je_grad, delta=0.51, msg=name)
                        # Neue Emotion löst eine laufende ab.
                        aura.zeige("nachdenklich")
                        time.sleep(1)
                        aura.geste("ja")
                        aura.warte()
                        self.assertEqual(link.status()["tilt"]["steps"], 0)
                    status = link.status()
            finally:
                esp.terminate()
                esp.wait(timeout=2)
        self.assertIsNone(aura.fehler)
        self.assertGreater(anzeige.zeige.call_count, 30)
        for achse, ende in (("pan", 0), ("tilt", -88)):     # Kopf am Ende abgesenkt
            self.assertEqual((status[achse]["steps"], status[achse]["armed"]), (ende, False))


if __name__ == "__main__":
    unittest.main()
