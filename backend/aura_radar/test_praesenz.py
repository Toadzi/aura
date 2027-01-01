"""Ohne Hardware: python -m unittest backend.aura_radar.test_praesenz"""
import unittest

from .ld2412 import Messung
from .praesenz import ABWESEND, ANWESEND, UNBEKANNT, Praesenz

DA, WEG = Messung(2, 0, 0, 150, 100), Messung(0, 0, 0, 0, 0)


def spiele(p, m, von, bis):
    """Messungen alle 0,125 s, gibt die gemeldeten Wechsel zurück."""
    return [e for i in range(int((bis - von) * 8)) if (e := p.messung(m, von + i / 8))]


class PraesenzTest(unittest.TestCase):
    def test_kommen_und_gehen(self):
        p = Praesenz()
        self.assertEqual(spiele(p, DA, 0, 5), [ANWESEND])
        self.assertEqual(spiele(p, WEG, 5, 7), [])
        self.assertEqual(spiele(p, WEG, 7, 10), [ABWESEND])

    def test_kurze_wechsel_werden_ignoriert(self):
        p = Praesenz()
        spiele(p, DA, 0, 5)
        self.assertEqual(spiele(p, WEG, 5, 7) + spiele(p, DA, 7, 8) + spiele(p, WEG, 8, 10), [])
        self.assertEqual(p.zustand, ANWESEND)

    def test_ausfall_ist_unbekannt_und_nicht_abwesend(self):
        p = Praesenz()
        spiele(p, DA, 0, 5)
        self.assertIsNone(p.pruefe_ausfall(5.5))
        self.assertEqual(p.pruefe_ausfall(8), UNBEKANNT)
        self.assertIsNone(p.pruefe_ausfall(9))
        self.assertEqual(spiele(p, DA, 10, 12), [ANWESEND])

    def test_datenluecke_zaehlt_nicht_als_dauer(self):
        p = Praesenz()
        p.messung(WEG, 0)
        self.assertIsNone(p.messung(WEG, 60))


if __name__ == "__main__":
    unittest.main()
