"""Ohne Hardware: python -m unittest backend.aura_context.test_context"""
import contextlib
import io
import tempfile
import unittest
from datetime import datetime, time, timedelta
from pathlib import Path

from backend.aura_radar.praesenz import ABWESEND, ANWESEND, UNBEKANNT

from .__main__ import main
from .engine import Engine, radarzustaende
from .regeln import AUFMERKSAM, NICHTS, Grenzen, Lage, entscheide, in_ruhezeit
from .speicher import Speicher

MITTAG = datetime(2026, 12, 29, 12).astimezone()


def lage(**k):
    return Lage(**{"jetzt": MITTAG, "praesenz": ANWESEND, "seit_s": 60, **k})


class RegelTest(unittest.TestCase):
    def test_jede_regel(self):
        faelle = [
            ("person_da", {}),
            ("pause", {"pause": True}),
            ("radar_unbekannt", {"praesenz": UNBEKANNT}),
            ("niemand_da", {"praesenz": ABWESEND}),
            ("ruhezeit", {"jetzt": MITTAG.replace(hour=23)}),
            ("schon_gemeldet", {"gemeldet": True}),
            ("zu_kurz_da", {"seit_s": 9.9}),
            ("tageslimit", {"heute": 6}),
            ("abstand", {"letzte": MITTAG - timedelta(minutes=29)}),
            ("person_da", {"letzte": MITTAG - timedelta(minutes=30), "heute": 5, "seit_s": 10}),
            ("abstand", {"letzte": MITTAG + timedelta(hours=1)}),
        ]
        for regel, k in faelle:
            with self.subTest(regel, **k):
                e = entscheide(lage(**k))
                self.assertEqual(e.regel, regel)
                self.assertEqual(e.aktion, AUFMERKSAM if regel == "person_da" else NICHTS)
                self.assertTrue(e.grund)

    def test_pause_geht_vor(self):
        self.assertEqual(entscheide(lage(pause=True, praesenz=UNBEKANNT)).regel, "pause")

    def test_ruhezeit_grenzen(self):
        nacht, tag = (time(22), time(7)), (time(12), time(13))
        for uhr, ruhe, soll in [(time(22), nacht, True), (time(0), nacht, True), (time(6, 59), nacht, True),
                                (time(7), nacht, False), (time(21, 59), nacht, False),
                                (time(12), tag, True), (time(13), tag, False),
                                (time(3), None, False), (time(8), (time(8), time(8)), False)]:
            with self.subTest(uhr=uhr, ruhe=ruhe):
                self.assertEqual(in_ruhezeit(uhr, ruhe), soll)


class MitSpeicher(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.pfad = Path(ordner.name) / "neu" / "k.sqlite"
        self.speicher = Speicher(self.pfad)
        self.addCleanup(self.speicher.db.close)


class EngineTest(MitSpeicher):
    def spiele(self, engine, praesenz, von, bis):
        """Ein Takt je Sekunde, gibt die geänderten Regeln zurück."""
        return [e.regel for s in range(von, bis)
                if (e := engine.takt(praesenz, MITTAG + timedelta(seconds=s), s))]

    def test_ein_besuch_eine_meldung_dann_mindestabstand(self):
        e = Engine(self.speicher)
        self.assertEqual(self.spiele(e, ABWESEND, 0, 5), ["niemand_da"])
        self.assertEqual(self.spiele(e, ANWESEND, 5, 3000), ["zu_kurz_da", "person_da", "schon_gemeldet"])
        self.assertEqual(self.spiele(e, ABWESEND, 3000, 3010), ["niemand_da"])
        self.assertEqual(self.spiele(e, ANWESEND, 3010, 3100), ["zu_kurz_da", "person_da", "schon_gemeldet"])
        self.assertEqual(self.spiele(e, ABWESEND, 3100, 3110), ["niemand_da"])
        self.assertEqual(self.spiele(e, ANWESEND, 3110, 3200), ["zu_kurz_da", "abstand"])
        self.assertEqual(self.speicher.meldungen_am(MITTAG), 2)

    def test_wiederholt_melden_solange_jemand_da_ist(self):
        e = Engine(self.speicher, Grenzen(None, 10, 600, 3, True))
        self.assertEqual(self.spiele(e, ANWESEND, 0, 3000),
                         ["zu_kurz_da", "person_da", "abstand", "person_da", "abstand", "person_da", "tageslimit"])
        zeiten = [v["zeit"] - MITTAG.timestamp() for v in self.speicher.verlauf(aktion=AUFMERKSAM)]
        self.assertEqual(zeiten, [1210, 610, 10])

    def test_wiederholen_ueberlebt_speichern_und_fehlt_in_alten_daten(self):
        self.speicher.speichere_einstellungen(Grenzen(wiederholen=True), True)
        self.assertTrue(self.speicher.einstellungen()[0].wiederholen)
        self.speicher.db.execute("DELETE FROM einstellungen WHERE name = 'wiederholen'")
        self.assertFalse(self.speicher.einstellungen()[0].wiederholen)

    def test_neustart_umgeht_den_abstand_nicht(self):
        self.spiele(Engine(self.speicher), ANWESEND, 0, 20)
        self.assertEqual(self.spiele(Engine(self.speicher), ANWESEND, 20, 60), ["zu_kurz_da", "abstand"])

    def test_pause_wirkt_im_laufenden_betrieb(self):
        e = Engine(self.speicher)
        self.spiele(e, ANWESEND, 0, 5)
        with Speicher(self.pfad) as anderer:
            anderer.pause = True
        self.assertEqual(self.spiele(e, ANWESEND, 5, 60), ["pause"])
        self.speicher.pause = False
        self.assertEqual(self.spiele(e, ANWESEND, 60, 62), ["person_da", "schon_gemeldet"])


class SpeicherTest(MitSpeicher):
    def test_verlauf_und_dateirechte(self):
        Engine(self.speicher).takt(ANWESEND, MITTAG, 0)
        z, = self.speicher.verlauf()
        self.assertEqual((z["aktion"], z["regel"], z["modus"]), (NICHTS, "zu_kurz_da", "vorschlag"))
        self.assertEqual(z["lage"]["praesenz"], ANWESEND)
        self.assertEqual(self.pfad.stat().st_mode & 0o077, 0)

    def test_tag_beginnt_um_mitternacht_und_altes_wird_geloescht(self):
        e = entscheide(lage())
        for vorher in (timedelta(days=31), timedelta(hours=12, seconds=1), timedelta(hours=12)):
            self.speicher.schreibe(e, lage(jetzt=MITTAG - vorher))
        self.assertEqual(self.speicher.meldungen_am(MITTAG), 1)
        self.assertEqual(self.speicher.raeume_auf(MITTAG), 1)
        self.assertEqual(len(self.speicher.verlauf()), 2)


class StummerUart:
    in_waiting = 0

    def read(self, _):
        return b""


class DaUart(StummerUart):
    def read(self, _):
        return bytes.fromhex("F4F3F2F1 0B00 02AA 02 000000 4B0064 5500 F8F7F6F5".replace(" ", ""))


class AblaufTest(MitSpeicher):
    def test_ausfall_erst_nach_dem_anlauf(self):
        self.assertEqual(list(radarzustaende(StummerUart(), 0.1, anlauf_s=5)), [])
        self.assertEqual(list(radarzustaende(StummerUart(), 0.1, anlauf_s=0)), [UNBEKANNT])

    def test_anwesend_aus_rahmen(self):
        self.assertEqual(list(radarzustaende(DaUart(), 0.8)), [ANWESEND])

    def test_befehle(self):
        def rufe(*a):
            with contextlib.redirect_stdout(io.StringIO()) as aus:
                main([*a, "--db", str(self.pfad)])
            return aus.getvalue()
        Engine(self.speicher).takt(ABWESEND, MITTAG, 0)
        self.assertIn("niemand_da", rufe("verlauf"))
        rufe("pause")
        self.assertTrue(self.speicher.pause)
        rufe("weiter")
        self.assertFalse(self.speicher.pause)
        for falsch in (["--ruhe", "abends"], ["--abstand", "-1"], ["--verweilen", "nan"],
                       ["--wiederholen", "--abstand", "0"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                rufe("laufen", *falsch)


if __name__ == "__main__":
    unittest.main()
