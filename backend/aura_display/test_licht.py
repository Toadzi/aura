"""Licht gegen die Firmware-Simulation: python -m unittest backend.aura_display.test_licht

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

from backend.aura_control.serial_link import AuraLink

from .augen import EMOTIONEN
from .licht import LICHTER, STREIFEN, STUFE_MAX, Lichtsteuerung, Lichtverlauf

TESTS = Path(__file__).resolve().parents[2] / "firmware/aura_motion/tests"


class VerlaufTest(unittest.TestCase):
    def test_jede_emotion_hat_licht(self):
        self.assertEqual(set(LICHTER), set(EMOTIONEN))

    def test_werte_begrenzt_und_wechsel_ohne_sprung(self):
        v, t = Lichtverlauf(), 0.0
        for name in LICHTER:
            vorher = v.wert(t)
            v.setze(name, t)
            for a, b in zip(sum(vorher, ()), sum(v.wert(t), ())):
                self.assertAlmostEqual(a, b)
            for _ in range(60):
                t += 0.05
                self.assertTrue(all(0 <= k <= 1 for ring in v.wert(t) for k in ring))

    def test_stufe_begrenzt(self):
        for stufe in (0, STUFE_MAX + 1):
            with self.assertRaises(ValueError):
                Lichtsteuerung(Mock(), stufe)

    def test_signal_blinkt_dreimal_auch_bei_fester_farbe(self):
        link = Mock()
        with Lichtsteuerung(link, 5) as licht:
            licht.waehle(dict.fromkeys(STREIFEN, (1, 0, 0)), 5)
            time.sleep(0.2)
            link.reset_mock()
            licht.signal((0, 1, 0), 2.0)
            time.sleep(2.3)
        for ring in STREIFEN:
            farben = [c.args[1:] for c in link.set_light.call_args_list if c.args[0] == ring]
            self.assertEqual(farben[:6], [(0, 0, 0), (0, STUFE_MAX, 0)] * 3)
            self.assertLessEqual(max(map(max, farben)), STUFE_MAX)
        self.assertEqual(farben[6:], [(5, 0, 0)])        # danach wieder die gewählte Farbe

    def test_fehler_beendet_nur_das_licht(self):
        link = Mock()
        link.set_light.side_effect = TimeoutError("weg")
        with patch("sys.stderr"), Lichtsteuerung(link) as licht:
            licht.setze("freude")
            time.sleep(0.3)
            licht.setze("traurig")
        self.assertIsInstance(licht.fehler, TimeoutError)


class FirmwareTest(unittest.TestCase):
    def test_nur_led_befehle_und_firmware_nimmt_sie_an(self):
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
                    with patch.object(link, "_send", wraps=link._send) as gesendet:
                        with Lichtsteuerung(link) as licht:
                            for name in LICHTER:
                                licht.setze(name)
                                time.sleep(0.15)
                        befehle = [c.args for c in gesendet.call_args_list]
                    status = link.status()
            finally:
                esp.terminate()
                esp.wait(timeout=2)
        self.assertIsNone(licht.fehler)
        self.assertEqual({b[0] for b in befehle}, {"LED_CFG", "LED"})
        self.assertGreater(len(befehle), 40)
        self.assertEqual((status["lower_pixels"], status["upper_pixels"]), (23, 16))
        self.assertFalse(status["pan"]["armed"] or status["tilt"]["armed"])


if __name__ == "__main__":
    unittest.main()
