"""Startfahrt gegen die Firmware-Simulation: python -m unittest backend.aura_control.test_startfahrt

Keine Hardware. Kompiliert den echten Sketch mit simulierten GPIOs (c++ nötig).
"""
import os
import pty
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from .serial_link import AuraLink, ControllerError
from .startfahrt import absenken, ausfuehren, main

TESTS = Path(__file__).resolve().parents[2] / "firmware/aura_motion/tests"


class AblaufTest(unittest.TestCase):
    def test_fehler_und_abbruch_stoppen(self):
        for fehler in (ControllerError("bad_command"), TimeoutError("weg"), KeyboardInterrupt()):
            link = Mock()
            link.home_tilt.side_effect = fehler
            with self.assertRaises(type(fehler)):
                ausfuehren(link)
            link.stop.assert_called_once_with()

    def test_falsche_endstellung_oder_sperre_stoppt(self):
        for tilt in ({"armed": True, "moving": False, "steps": -5},
                     {"armed": False, "moving": False, "steps": 0}):
            link = Mock()
            link.status.return_value = {"tilt": tilt}
            with self.assertRaises(ControllerError):
                ausfuehren(link)
            link.stop.assert_called_once_with()

    def test_ohne_bestaetigung_keine_verbindung(self):
        with patch("sys.argv", ["startfahrt"]), patch("builtins.input", return_value="ja"), \
                patch("builtins.print"), patch("backend.aura_control.startfahrt.AuraLink") as link:
            self.assertEqual(main(), 1)
        link.assert_not_called()


class FirmwareTest(unittest.TestCase):
    def test_heben_und_absenken_auf_der_simulierten_firmware(self):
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
                    ausfuehren(link)
                    oben = link.status()
                    absenken(link)
                    unten = link.status()
            finally:
                esp.terminate()
                esp.wait(timeout=2)
        self.assertEqual(oben["tilt"]["steps"], 0)
        self.assertTrue(oben["tilt"]["armed"] and oben["tilt"]["zeroed"])
        self.assertFalse(oben["pan"]["armed"])
        self.assertEqual(unten["tilt"]["steps"], -88)
        self.assertFalse(unten["tilt"]["armed"] or unten["tilt"]["zeroed"])


if __name__ == "__main__":
    unittest.main()
