"""Gesten gegen die Firmware-Simulation: python -m unittest backend.aura_control.test_geste

Keine Hardware. Kompiliert den echten Sketch mit simulierten GPIOs (c++ nötig).
"""
import os
import pty
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from . import startfahrt
from .geste import GESTEN, GRENZE_MDEG, ausfuehren, main
from .serial_link import AuraLink, ControllerError

TESTS = Path(__file__).resolve().parents[2] / "firmware/aura_motion/tests"
BEREIT = {"armed": True, "zeroed": True, "moving": False, "steps": 0}


class AblaufTest(unittest.TestCase):
    def test_gesten_im_bereich_und_enden_in_der_mitte(self):
        for ziele in GESTEN.values():
            self.assertTrue(all(abs(z) <= GRENZE_MDEG for z in ziele))
            self.assertEqual(ziele[-1], 0)

    def test_ohne_freigabe_oder_mitte_keine_fahrt(self):
        for abweichung in ({"armed": False}, {"zeroed": False}, {"moving": True}, {"steps": 5}):
            link = Mock()
            link.status.return_value = {"tilt": BEREIT | abweichung}
            with self.assertRaises(ControllerError):
                ausfuehren(link, "ja")
            link.move.assert_not_called()

    def test_fehler_und_abbruch_stoppen(self):
        for fehler in (ControllerError("axis_disarmed"), TimeoutError("weg"), KeyboardInterrupt()):
            link = Mock()
            link.status.return_value = {"tilt": BEREIT}
            link.move.side_effect = fehler
            with self.assertRaises(type(fehler)):
                ausfuehren(link, "ja")
            link.stop.assert_called_once_with()

    def test_ohne_bestaetigung_keine_verbindung(self):
        with patch("sys.argv", ["geste", "ja"]), patch("builtins.input", return_value=""), \
                patch("builtins.print"), patch("backend.aura_control.geste.AuraLink") as link:
            self.assertEqual(main(), 1)
        link.assert_not_called()

    def test_programm_startfahrt_geste_absenken(self):
        with patch("sys.argv", ["geste", "ja"]), patch("builtins.input", return_value="FREI"), \
                patch("builtins.print"), patch("backend.aura_control.geste.AuraLink") as verbindung:
            link = verbindung.return_value.__enter__.return_value
            link.status.return_value = {"tilt": BEREIT}
            self.assertEqual(main(), 0)
        link.home_tilt.assert_called_once_with()
        link.zero.assert_not_called()
        self.assertEqual([c.args[1] for c in link.move.call_args_list], [*GESTEN["ja"], -10000])
        link.stop.assert_called_once_with()


class FirmwareTest(unittest.TestCase):
    def test_ja_auf_der_simulierten_firmware(self):
        with tempfile.TemporaryDirectory() as ordner:
            sim = Path(ordner) / "sim"
            subprocess.run(["c++", "-std=c++17", f"-I{TESTS}", str(TESTS / "host_test.cpp"),
                            "-o", str(sim)], check=True)
            master, slave = pty.openpty()
            self.addCleanup(os.close, slave)
            esp = subprocess.Popen([sim, "--stdio"], stdin=master, stdout=master)
            os.close(master)
            try:
                with AuraLink(os.ttyname(slave)) as link:
                    startfahrt.ausfuehren(link)
                    ausfuehren(link, "ja")
                    status = link.status()
            finally:
                esp.terminate()
                esp.wait(timeout=2)
        self.assertEqual(status["tilt"]["steps"], 0)
        self.assertTrue(status["tilt"]["armed"])
        self.assertFalse(status["pan"]["armed"])


if __name__ == "__main__":
    unittest.main()
