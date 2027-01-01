"""Tests ohne Hardware: python -m unittest backend.aura_display.test_augen"""
import unittest

import numpy as np

from .anzeige import geaenderte_bereiche
from .augen import EMOTIONEN, Gesicht

Y, X = np.mgrid[:360, :360]
AUSSERHALB = (X - 179.5) ** 2 + (Y - 179.5) ** 2 > 178 ** 2


class AugenTest(unittest.TestCase):
    def test_sichtbar_und_im_runden_bereich(self):
        for name in EMOTIONEN:
            for blick in ((0, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                g = Gesicht(name, seed=3)
                g.blick(*blick)
                for t in np.arange(0, 6, 0.37):
                    b = g.bild(t)
                    with self.subTest(name=name, blick=blick, t=t):
                        self.assertTrue(b[:, :180].any() and b[:, 180:].any())
                        self.assertFalse(b[AUSSERHALB].any())

    def test_wechsel_ohne_sprung(self):
        g = Gesicht("neutral", seed=1)
        vorher = g._form(1.0)
        g.setze("freude", 1.0)
        np.testing.assert_allclose(g._form(1.0), vorher)
        mitte = g._form(1.1)
        g.setze("traurig", 1.1)          # Wechsel mitten im Übergang
        np.testing.assert_allclose(g._form(1.1), mitte)

    def test_teilbilder_ergeben_ganzes_bild(self):
        g, panel = Gesicht(seed=2), np.zeros((360, 360, 3), np.uint8)
        alt = panel.copy()
        t = 0.0
        for name in EMOTIONEN:
            g.setze(name, t)
            for _ in range(8):
                neu = g.bild(t)
                for x, y, b, h in geaenderte_bereiche(alt, neu):
                    panel[y:y + h, x:x + b] = neu[y:y + h, x:x + b]
                np.testing.assert_array_equal(panel, neu)
                alt, t = neu, t + 0.06

    def test_unbekannte_emotion(self):
        with self.assertRaises(KeyError):
            Gesicht().setze("gibtsnicht", 0)


if __name__ == "__main__":
    unittest.main()
