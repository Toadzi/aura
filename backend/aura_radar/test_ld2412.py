"""Ohne Hardware: python -m unittest backend.aura_radar.test_ld2412"""
import unittest

from .ld2412 import FUSS, KOPF, Leser, Messung


def rahmen(ziel=3, typ=2, extra=b""):
    inhalt = (bytes([typ, 0xAA, ziel]) + (75).to_bytes(2, "little") + bytes([60])
              + (300).to_bytes(2, "little") + bytes([42]) + extra + b"\x55\x00")
    return KOPF + len(inhalt).to_bytes(2, "little") + inhalt + FUSS


ERWARTET = Messung(3, 75, 60, 300, 42)


class LeserTest(unittest.TestCase):
    def test_byteweise_und_im_block(self):
        daten = b"\x00\xf4\xf3" + rahmen() + rahmen(0) + rahmen(typ=1, extra=bytes(31))
        einzeln, block = Leser(), Leser()
        a = [m for b in daten for m in einzeln.lies(bytes([b]))]
        self.assertEqual(a, block.lies(daten))
        self.assertEqual([m.anwesend for m in a], [True, False, True])
        self.assertEqual(a[0], ERWARTET)

    def test_defekte_rahmen_werden_uebersprungen(self):
        gut = rahmen()
        for stelle, wert in ((4, 255), (4, 2), (6, 9), (7, 0), (8, 7), (len(gut) - 6, 0), (len(gut) - 1, 0)):
            kaputt = bytearray(gut)
            kaputt[stelle] = wert
            leser = Leser()
            with self.subTest(stelle=stelle, wert=wert):
                self.assertEqual(leser.lies(bytes(kaputt) + gut), [ERWARTET])
                self.assertEqual(leser.verworfen, 1)


if __name__ == "__main__":
    unittest.main()
