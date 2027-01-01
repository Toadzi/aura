"""Ohne Hardware: python -m unittest backend.aura_context.test_auswertung"""
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from backend.aura_radar.praesenz import ABWESEND, ANWESEND, UNBEKANNT

from .auswertung import als_csv, aufenthalte, auswerten
from .regeln import Lage, entscheide
from .speicher import Speicher

MONTAG = date(2026, 12, 21)


class AuswertungTest(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.s = Speicher(Path(ordner.name) / "k.sqlite")
        self.addCleanup(self.s.db.close)

    def rein(self, tag, von, bis, zustand):
        """Uhrzeiten in Stunden, tag als Abstand zu MONTAG."""
        null = datetime(2026, 12, 21) + timedelta(days=tag)
        n = self.s.beginne_anwesenheit(zustand, (null + timedelta(hours=von)).timestamp())
        self.s.verlaengere_anwesenheit(n, (null + timedelta(hours=bis)).timestamp())

    def test_leer(self):
        a = auswerten(self.s, MONTAG, 7)
        self.assertEqual((a["gemessene_tage"], len(a["tage"]), a["kennzahlen"]["je_tag_s"]), (0, 7, None))
        self.assertTrue(all(w is None for z in a["raster"] for w in z))

    def test_kennzahlen(self):
        self.rein(0, 8, 9, ABWESEND)
        self.rein(0, 9, 10, ANWESEND)
        self.rein(0, 10, 10.05, ABWESEND)          # 3 min, gleicher Aufenthalt
        self.rein(0, 10.05, 11, ANWESEND)
        self.rein(0, 11, 12.5, ABWESEND)
        self.rein(0, 12.5, 13, ANWESEND)
        self.rein(1, 11, 12, ANWESEND)
        self.rein(1, 12, 13, UNBEKANNT)            # Ausfall ist keine Pause
        self.rein(1, 13, 14, ANWESEND)
        self.rein(-7, 9, 10, ANWESEND)             # Zeitraum davor
        a = auswerten(self.s, MONTAG + timedelta(days=6), 7)
        k = a["kennzahlen"]
        self.assertEqual(a["gemessene_tage"], 2)
        self.assertEqual((k["anwesend_s"], k["je_tag_s"], k["je_tag_vorher_s"]),
                         (round(4.45 * 3600), round(4.45 * 1800), 3600))
        self.assertEqual((k["aufenthalte"], k["laengster_s"], k["pause_s"]), (4, 7200, 5400))
        self.assertEqual((k["beginn_min"], k["ende_min"]), (10 * 60, 13 * 60 + 30))
        self.assertEqual(a["raster"][0][8:13], [0, 1, 0.95, 0, 0.5])
        self.assertEqual(a["raster"][1][11:14], [1, None, 1])

    def test_aufenthalt_ueber_mitternacht(self):
        self.rein(0, 23, 25, ANWESEND)
        a = auswerten(self.s, MONTAG + timedelta(days=1), 7)
        self.assertEqual([t["anwesend_s"] for t in a["tage"][-2:]], [3600, 3600])
        self.assertEqual((a["kennzahlen"]["aufenthalte"], a["kennzahlen"]["beginn_min"]), (1, 23 * 60))
        self.assertEqual((a["raster"][0][23], a["raster"][1][0]), (1, 1))

    def test_regeln_und_csv(self):
        t = datetime(2026, 12, 21, 12).astimezone()
        for lage in (Lage(t, ANWESEND, 60), Lage(t, ABWESEND), Lage(t, ABWESEND)):
            self.s.schreibe(entscheide(lage), lage)
        self.rein(0, 9, 10, ANWESEND)
        self.assertEqual(auswerten(self.s, MONTAG, 7)["regeln"],
                         [{"regel": "niemand_da", "anzahl": 2}, {"regel": "person_da", "anzahl": 1}])
        zeilen = als_csv(self.s, "anwesenheit", 0, 1e11).lstrip("\ufeff").splitlines()
        self.assertEqual(zeilen[1], "2026-12-21 09:00:00;2026-12-21 10:00:00;anwesend;3600")
        self.assertEqual(len(als_csv(self.s, "entscheidungen", 0, 1e11).splitlines()), 4)

    def test_aufenthalte_ohne_anwesenheit(self):
        self.assertEqual(aufenthalte([{"von": 0, "bis": 9, "zustand": ABWESEND}]), [])


if __name__ == "__main__":
    unittest.main()
