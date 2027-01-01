"""Ohne Hardware: python -m unittest backend.aura_web.test_web"""
import contextlib
import http.client
import io
import itertools
import json
import tempfile
import threading
import time
import types
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import numpy as np

from backend.aura_context.regeln import Grenzen
from backend.aura_context.speicher import Speicher, tagesgrenzen
from backend.aura_radar.praesenz import ANWESEND, UNBEKANNT
from backend.aura_vision.ziel import Person

from .dienst import Dienst
from .geraete import SIGNALE, Geraete, GeraeteFehler
from .server import Server, heimnetz
from .zugang import FEHLVERSUCHE, SPERRE_S, Gesperrt, Zugang, setze_passwort

PASSWORT = "ein-langes-Passwort"
RAHMEN = bytes.fromhex("F4F3F2F10B0002AA020000004B00645500F8F7F6F5")


def warte(bedingung, frist=5):
    ende = time.monotonic() + frist
    while not bedingung():
        if time.monotonic() > ende:
            raise AssertionError("Frist abgelaufen")
        time.sleep(0.01)


class Aura:
    """Ersatz für Ausdruck, zählt auch das Öffnen und Schließen."""

    def __init__(self):
        self.offen = self.oeffnungen = 0
        self.gezeigt, self.achsen, self.fehler, self.scheitert = [], [], None, None
        self.lichter, self.halte, self.motorfehler, self.bewegt = [], 0, None, False
        self.fahrten, self.motoren, self.signale = [], False, []

    @contextlib.contextmanager
    def oeffne(self):
        if self.scheitert:
            raise self.scheitert
        self.offen, self.fehler = self.offen + 1, None
        self.oeffnungen += 1
        try:
            yield self
        finally:
            self.offen -= 1

    def licht(self, farben, stufe):
        self.lichter.append((farben, stufe))

    def signal(self, farbe, dauer):
        self.signale.append(farbe)

    def halt(self):
        self.halte += 1

    def entsperre(self):
        pass

    def motoren_an(self, achsen):
        self.motoren = True

    def motoren_aus(self, sofort):
        self.motoren = False
        self.fahrten.append("sofort" if sofort else "ruhig")

    def stelle(self, ziele):
        self.fahrten.append(dict(ziele))

    def geste(self, name):
        self.fahrten.append(name)

    def stellung(self, achse):
        return 0.0

    def zeige(self, emotion, achsen=("PAN", "TILT")):
        self.gezeigt.append(emotion)
        self.achsen.append(tuple(achsen))


class MitGeraeten(unittest.TestCase):
    def setUp(self):
        self.aura, self.notizen, self.kamera_laeuft = Aura(), [], False
        self.netz = types.SimpleNamespace(koerper=[], zeichen=lambda k: [None, None])
        self.kamerabild = np.full((640, 640, 3), 90, np.uint8)
        self.geraete = self.baue()
        self.addCleanup(lambda: self.geraete.schliesse())

    def baue(self, **k):
        @contextlib.contextmanager
        def kamera(aura, netz, zeige_bild):
            self.assertTrue(aura.offen)
            self.kamera_laeuft = True
            try:
                def sehen():
                    time.sleep(0.005)
                    zeige_bild(self.kamerabild)
                    return [Person(0.9, 0.1, 0.2, 0.4, 0.9)], 0
                yield sehen
            finally:
                self.kamera_laeuft = False
        return Geraete(**{"oeffne": self.aura.oeffne, "netz": lambda gesten: contextlib.nullcontext(self.netz),
                          "kamera": kamera, "notiere": lambda *a: self.notizen.append(a),
                          "kamera_s": 30, "hinweis_s": 0.05, **k})

    def kamera(self):
        return self.geraete.status()["kamera"]


class GeraeteTest(MitGeraeten):
    def test_gesicht_oeffnet_einmal_und_nie_mit_achsen(self):
        self.geraete.gesicht("freude")
        self.geraete.gesicht("neutral")
        self.assertEqual((self.aura.oeffnungen, self.aura.gezeigt), (1, ["freude", "neutral"]))
        self.assertEqual(set(self.aura.achsen), {()})
        self.geraete.gesicht(None)
        self.assertEqual(self.aura.offen, 0)

    def test_hinweis_kehrt_zur_auswahl_zurueck(self):
        self.geraete.gesicht("freude")
        self.geraete.hinweis()
        warte(lambda: self.aura.gezeigt == ["freude", "hinweis", "freude"])
        self.geraete.gesicht(None)
        self.geraete._hinweis_faden.join()
        self.geraete.hinweis()
        warte(lambda: self.aura.gezeigt[3:] == ["hinweis"] and not self.aura.offen)

    def motoren(self):
        return self.geraete.status()["motoren"]

    def frei(self):
        k = self.geraete.motoren_frei()
        warte(lambda: self.motoren()["zustand"] == "frei")
        return k

    def test_fahrbefehle_nur_mit_kennung(self):
        g = self.geraete
        for aufruf in (lambda: g.bewege("x", {"PAN": 5}), lambda: g.geste("x", "ja"),
                       lambda: g.kamera_start("x"), lambda: g.gesicht("freude", "x")):
            with self.assertRaises(GeraeteFehler):
                aufruf()
        k = self.frei()
        with self.assertRaises(GeraeteFehler):
            g.motoren_frei()
        with self.assertRaises(GeraeteFehler):
            g.bewege("x", {"PAN": 5})
        with self.assertRaises(ValueError):
            g.bewege(k, {"TILT": 11})
        g.bewege(k, {"PAN": 5})
        g.bewege(k, {"TILT": -3})
        self.assertEqual(self.aura.fahrten, [{"PAN": 5}, {"PAN": 5, "TILT": -3}])
        g.geste(k, "ja")
        g.bewege(k, {"TILT": 2})                         # alte Ziele gelten nach der Geste nicht mehr
        self.assertEqual(self.aura.fahrten[2:], ["ja", {"TILT": 2}])
        g.gesicht("traurig")                             # andere Seite: nur Augen und Licht
        self.assertEqual(self.aura.achsen[-1], ())
        g.gesicht("traurig", k)
        self.assertEqual(self.aura.achsen[-1], ("PAN", "TILT"))
        g.hinweis()
        warte(lambda: "hinweis" in self.aura.gezeigt)
        self.assertEqual(self.aura.achsen[self.aura.gezeigt.index("hinweis")], ("PAN", "TILT"))
        g.motoren_sperren()
        warte(lambda: self.motoren()["zustand"] == "aus")
        self.assertEqual(self.aura.fahrten[-1], "ruhig")
        self.assertFalse(g.lebt(k))
        with self.assertRaises(GeraeteFehler):
            g.bewege(k, {"PAN": 5})

    def test_licht_eigene_farbe_ueberlebt_neues_oeffnen(self):
        self.geraete.licht((1, 0, 0), None, 20)
        self.assertEqual((self.aura.offen, self.aura.lichter[-1]), (1, ({"LOWER": (1, 0, 0)}, 20)))
        self.geraete.gesicht("freude")
        self.geraete.gesicht(None)
        self.assertEqual(self.aura.offen, 1)
        self.geraete.licht(None, None, 20)
        self.assertEqual(self.aura.offen, 0)
        self.geraete.gesicht("freude")
        self.assertEqual(self.aura.lichter[-1], ({}, 20))

    def test_kamera_liefert_rahmen_und_geht_aus(self):
        self.geraete.kamera_start()
        warte(lambda: self.kamera()["personen"])
        self.assertEqual(self.kamera()["personen"][0]["x1"], 0.1)
        with self.assertRaises(GeraeteFehler):
            self.geraete.kamera_start()
        self.geraete.gesicht(None)                       # Display bleibt, solange die Kamera läuft
        self.assertEqual(self.aura.offen, 1)
        self.geraete.kamera_stopp()
        warte(lambda: not self.aura.offen)
        self.assertFalse(self.kamera_laeuft)
        self.assertEqual((self.kamera()["zustand"], self.kamera()["personen"]), ("aus", []))

    def test_live_bild_nur_auf_wunsch_und_nur_solange_kamera_an(self):
        g = self.geraete
        with self.assertRaises(GeraeteFehler):
            g.kamera_bild_an(True)
        g.kamera_start()
        warte(lambda: self.kamera()["personen"])
        self.assertIsNone(g.kamera_bild())
        self.assertIsNone(g._bild)
        g.kamera_bild_an(True)
        warte(g.kamera_bild)
        from PIL import Image
        self.assertEqual(Image.open(io.BytesIO(g.kamera_bild())).size, (640, 400))
        g.kamera_bild_an(False)
        self.assertIsNone(g.kamera_bild())
        g.kamera_bild_an(True)
        g.kamera_stopp()
        warte(lambda: self.kamera()["zustand"] == "aus")
        self.assertIsNone(g._bild)
        self.assertFalse(self.kamera()["bild"])
        g.kamera_start()                                  # neuer Lauf beginnt wieder ohne Bild
        warte(lambda: self.kamera()["personen"])
        self.assertIsNone(g.kamera_bild())

    def test_erkannte_geste(self):
        g = self.geraete
        with patch("backend.aura_web.geraete.REAKTION_S", 0.05), \
                patch("backend.aura_vision.gesten.Gestenerkenner") as erkenner:
            erkenner.return_value.bild.side_effect = itertools.chain([None, "winken"], itertools.repeat(None))
            g.kamera_start(gesten=True)
            warte(lambda: ("kamera", "geste_erkannt", "winken") in self.notizen)
            warte(lambda: self.aura.gezeigt == ["aufmerksam", "freude", "aufmerksam"])
            self.assertEqual(self.kamera()["geste"]["name"], "winken")
            self.assertEqual(self.aura.signale, [SIGNALE["winken"]])
            self.assertEqual((self.aura.fahrten, set(self.aura.achsen)), ([], {()}))   # ohne Freigabe nur Licht
            g.kamera_stopp()
            warte(lambda: self.kamera()["zustand"] == "aus" and not self.aura.offen)
            self.frei()
            erkenner.return_value.bild.side_effect = itertools.chain(["beide_haende"], itertools.repeat(None))
            g.kamera_start(gesten=True)
            warte(lambda: self.aura.fahrten == ["verbeugen"])

    def test_jede_geste_hat_antwort_und_namen(self):
        from backend.aura_ausdruck.ausdruck import GESTEN
        from backend.aura_display.augen import EMOTIONEN
        from backend.aura_vision.gesten import ERKENNBAR
        from backend.aura_web.geraete import REAKTIONEN
        self.assertEqual(set(REAKTIONEN), set(ERKENNBAR))
        self.assertEqual(set(SIGNALE), set(ERKENNBAR))
        self.assertEqual(len(set(SIGNALE.values())), len(SIGNALE))
        seite = (Path(__file__).parent / "static/seite.js").read_text()
        for name, (emotion, bewegung) in REAKTIONEN.items():
            self.assertIn(emotion, EMOTIONEN)
            self.assertIn(bewegung, (*GESTEN, None))
            self.assertIn(f"{name}: \"", seite)

    def test_zeichen_ohne_bewegung(self):
        self.frei()
        with patch("backend.aura_vision.gesten.Gestenerkenner") as erkenner:
            erkenner.return_value.bild.side_effect = itertools.chain(["zeigefinger"], itertools.repeat(None))
            self.geraete.kamera_start(gesten=True)
            warte(lambda: ("kamera", "geste_erkannt", "zeigefinger") in self.notizen)
        self.assertEqual((self.aura.fahrten, self.aura.gezeigt[-1]), ([], "neugierig"))

    def test_ohne_gesten_kein_erkenner(self):
        with patch("backend.aura_vision.gesten.Gestenerkenner") as erkenner:
            self.geraete.kamera_start()
            warte(lambda: self.kamera()["personen"])
            erkenner.assert_not_called()

    def test_kamera_endet_von_selbst(self):
        self.geraete = self.baue(kamera_s=0.05)
        self.geraete.kamera_start()
        warte(lambda: self.notizen and self.notizen[-1] == ("web", "kamera_aus", "Zeit abgelaufen"))
        self.assertFalse(self.kamera_laeuft)

    def test_ohne_display_keine_kamera(self):
        self.aura.scheitert = SystemExit("ESP fehlt")
        self.geraete.kamera_start()
        warte(lambda: self.notizen)
        self.assertNotIn("kamera_an", [n[1] for n in self.notizen])
        self.assertIn("ESP fehlt", self.geraete.status()["fehler"])
        with self.assertRaises(GeraeteFehler):
            self.geraete.gesicht("freude")
        self.aura.scheitert = None
        self.geraete.gesicht("freude")
        self.assertIsNone(self.geraete.status()["fehler"])

    def test_stoerung_gibt_alles_frei(self):
        self.geraete.gesicht("freude")
        self.geraete.kamera_start()
        warte(lambda: self.kamera_laeuft)
        self.aura.fehler = "USB weg"
        self.geraete.pruefe()
        self.assertEqual(self.aura.offen, 0)
        warte(lambda: not self.kamera_laeuft)
        self.assertIn("USB weg", self.geraete.status()["fehler"])


class ZugangTest(unittest.TestCase):
    def setUp(self):
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.datei = Path(ordner.name) / "aura" / "web.json"

    def test_hash_rechte_sperre_und_ablauf(self):
        with self.assertRaises(ValueError):
            setze_passwort("kurz", self.datei)
        with self.assertRaises(FileNotFoundError):
            Zugang(self.datei)
        setze_passwort(PASSWORT, self.datei)
        self.assertNotIn(PASSWORT, self.datei.read_text())
        self.assertEqual(self.datei.stat().st_mode & 0o077, 0)
        t = [1000.0]
        z = Zugang(self.datei, lambda: t[0])
        k = z.anmelden(PASSWORT, "a")
        self.assertTrue(z.gueltig(k))
        self.assertFalse(z.gueltig("") or z.gueltig("falsch"))
        for _ in range(FEHLVERSUCHE):
            self.assertIsNone(z.anmelden("falsch", "b"))
        with self.assertRaises(Gesperrt):
            z.anmelden(PASSWORT, "b")
        self.assertTrue(z.anmelden(PASSWORT, "c"))
        t[0] += SPERRE_S
        self.assertTrue(z.anmelden(PASSWORT, "b"))
        t[0] += 8 * 24 * 3600
        self.assertFalse(z.gueltig(k))

    def test_neues_passwort_beendet_sitzungen(self):
        setze_passwort(PASSWORT, self.datei)
        z = Zugang(self.datei)
        k = z.anmelden(PASSWORT, "a")
        setze_passwort(PASSWORT + "2", self.datei)
        self.assertFalse(z.gueltig(k))
        self.assertIsNone(z.anmelden(PASSWORT, "a"))
        self.assertTrue(z.anmelden(PASSWORT + "2", "a"))

    def test_nur_heimnetz(self):
        for ip in ("127.0.0.1", "192.168.0.7", "10.1.2.3", "172.16.0.1", "169.254.1.1"):
            self.assertTrue(heimnetz(ip), ip)
        for ip in ("8.8.8.8", "93.184.216.34", "172.32.0.1"):
            self.assertFalse(heimnetz(ip), ip)


class Uart:
    """Liefert dauerhaft „ruhendes Ziel“, bis der Stecker gezogen wird."""
    in_waiting = len(RAHMEN)

    def __init__(self):
        self.da = True

    def __call__(self):
        if not self.da:
            raise OSError("Stecker ab")
        return contextlib.nullcontext(self)

    def read(self, _):
        if not self.da:
            raise OSError("Stecker ab")
        time.sleep(0.01)
        return RAHMEN


class ServerTest(MitGeraeten):
    def setUp(self):
        super().setUp()
        ordner = tempfile.TemporaryDirectory()
        self.addCleanup(ordner.cleanup)
        self.db = Path(ordner.name) / "k.sqlite"
        datei = Path(ordner.name) / "web.json"
        setze_passwort(PASSWORT, datei)
        with Speicher(self.db) as s:
            s.speichere_einstellungen(Grenzen(None, 0.3, 1800, 6), True)
        self.uart = Uart()
        self.dienst = Dienst(self.db, self.geraete, self.uart)
        self.server = Server(("127.0.0.1", 0), Zugang(datei), self.dienst)
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.dienst.stopp)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.keks = ""

    def rufe(self, pfad, daten=None, roh=None, **koepfe):
        v = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            k = {"Cookie": self.keks, **({"X-AURA": "1"} if daten is not None else {}), **koepfe}
            v.request("GET" if daten is None else "POST", pfad,
                      roh if roh is not None else None if daten is None else json.dumps(daten), k)
            r = v.getresponse()
            self.antwort, inhalt = r, r.read()
            return r.status, json.loads(inhalt) if "json" in r.headers["Content-Type"] else inhalt
        finally:
            v.close()

    def anmelden(self):
        self.assertEqual(self.rufe("/api/anmelden", {"passwort": PASSWORT})[0], 200)
        keks = self.antwort.headers["Set-Cookie"]
        self.assertIn("HttpOnly", keks)
        self.assertIn("SameSite=Strict", keks)
        self.keks = keks.split(";")[0]

    def zustand(self):
        return self.rufe("/api/zustand")[1]

    def test_ohne_anmeldung_nur_die_tuer(self):
        self.assertIn(b'id="anmelden"', self.rufe("/")[1])
        for pfad in ("/api/zustand", "/api/verlauf", "/api/tag?datum=2026-12-29", "/gesicht/freude.png",
                     "/static/index.html", "/static/../server.py", "/etc/passwd"):
            self.assertEqual(self.rufe(pfad)[0], 401, pfad)
        for pfad in ("/api/pause", "/api/kamera", "/api/gesicht", "/api/verlauf_loeschen", "/api/motoren",
                     "/api/motoren/stopp", "/api/motoren/lebt", "/api/motoren/uebernehmen", "/api/bewege", "/api/geste", "/api/person", "/api/licht", "/api/kamera/bild"):
            self.assertEqual(self.rufe(pfad, {"an": True})[0], 401, pfad)
        self.assertEqual(self.rufe("/api/anmelden", {"passwort": "falsch"})[0], 401)
        self.assertEqual(self.aura.oeffnungen, 0)

    def test_schreiben_nur_mit_kopf_und_gueltigem_koerper(self):
        self.anmelden()
        self.assertEqual(self.rufe("/api/pause", {"an": True}, **{"X-AURA": "0"})[0], 403)
        self.assertEqual(self.rufe("/api/pause", {}, roh=b"x" * 5000)[0], 413)
        for roh in (b"[1]", b"{", b"\xff"):
            self.assertEqual(self.rufe("/api/pause", {}, roh=roh)[0], 400)
        self.assertEqual(self.rufe("/api/pause", {"an": 1})[0], 400)
        self.assertFalse(self.zustand()["pause"])
        self.assertIn("frame-ancestors 'none'", self.antwort.headers["Content-Security-Policy"])

    def test_abmelden(self):
        self.anmelden()
        self.assertIn(b'id="seite-uebersicht"', self.rufe("/")[1])
        self.rufe("/api/abmelden", {})
        self.assertEqual(self.rufe("/api/zustand")[0], 401)

    def test_radar_bis_reaktion_ohne_motoren(self):
        self.dienst.start()
        self.anmelden()
        warte(lambda: "hinweis" in self.aura.gezeigt)
        self.assertEqual(set(self.aura.achsen), {()})
        z = self.zustand()
        self.assertEqual((z["radar"]["zustand"], z["heute"]), (ANWESEND, 1))
        self.assertEqual(z["radar"]["ziel"], {"art": "ruhig", "bewegt": 0, "ruhig": 100})
        warte(lambda: any(a["aktion"] == "hinweis" for a in self.rufe("/api/aktionen")[1]) or self.notizen)
        self.uart.da = False
        warte(lambda: self.zustand()["radar"]["zustand"] == UNBEKANNT)
        self.assertIn("Stecker ab", self.zustand()["radar"]["fehler"])
        with Speicher(self.db) as s:
            a, = s.anwesenheit(0, time.time() + 1)
            self.assertEqual(a["zustand"], ANWESEND)
            self.assertGreater(a["bis"] - a["von"], 0.2)

    def test_pause_beendet_und_verhindert_die_kamera(self):
        self.anmelden()
        self.assertEqual(self.rufe("/api/kamera", {"an": True})[0], 200)
        warte(lambda: self.kamera_laeuft)
        self.rufe("/api/pause", {"an": True})
        warte(lambda: not self.kamera_laeuft)
        self.assertEqual(self.rufe("/api/kamera", {"an": True})[0], 409)

    def test_gesicht(self):
        self.anmelden()
        self.assertEqual(self.rufe("/api/gesicht", {"emotion": "freude"})[0], 200)
        self.assertEqual(self.zustand()["geraete"]["auswahl"], "freude")
        for falsch in ("ja", 3, ["freude"], ""):
            self.assertEqual(self.rufe("/api/gesicht", {"emotion": falsch})[0], 400)
        self.assertTrue(self.rufe("/gesicht/freude.png")[1].startswith(b"\x89PNG"))
        self.assertEqual(self.rufe("/gesicht/boese.png")[0], 404)
        self.aura.scheitert = RuntimeError("belegt")
        self.rufe("/api/gesicht", {"emotion": None})
        status, d = self.rufe("/api/gesicht", {"emotion": "freude"})
        self.assertEqual(status, 503)
        self.assertIn("belegt", d["fehler"])

    def test_kamerabild(self):
        self.assertEqual(self.rufe("/api/kamera/bild")[0], 401)
        self.anmelden()
        self.assertEqual(self.rufe("/api/kamera/bild")[0], 404)
        self.assertEqual(self.rufe("/api/kamera/bild", {"an": True})[0], 503)
        self.assertEqual(self.rufe("/api/kamera", {"an": True, "gesten": 1})[0], 400)
        self.assertEqual(self.rufe("/api/kamera", {"an": True, "gesten": False})[0], 200)
        warte(lambda: self.zustand()["geraete"]["kamera"]["zustand"] == "an")
        self.assertEqual(self.rufe("/api/kamera/bild")[0], 404)
        self.assertEqual(self.rufe("/api/kamera/bild", {"an": True})[0], 200)
        warte(lambda: self.rufe("/api/kamera/bild")[0] == 200)
        self.assertEqual(self.rufe("/api/kamera/bild")[1][:2], b"\xff\xd8")
        self.assertEqual(self.rufe("/api/pause", {"an": True})[0], 200)
        warte(lambda: self.rufe("/api/kamera/bild")[0] == 404)

    def test_motoren_licht_und_pause(self):
        self.anmelden()
        self.assertEqual(self.zustand()["motor_min"], 15)
        for m in (None, 0, 7, 100000, 30.0, True, "30", [30]):
            self.assertEqual(self.rufe("/api/motoren/dauer", {"minuten": m})[0], 400, m)
        self.assertEqual(self.rufe("/api/motoren/dauer", {"minuten": 30})[0], 200)
        self.assertEqual(self.zustand()["motor_min"], 30)
        self.assertEqual(self.zustand()["einstellungen"]["verweilen_s"], 0.3)      # Regeln bleiben unberührt
        self.assertEqual(self.rufe("/api/motoren", {"an": 1})[0], 400)
        self.assertFalse(self.aura.offen)
        k = self.rufe("/api/motoren", {"an": True})[1]["kennung"]
        warte(lambda: self.zustand()["geraete"]["motoren"]["zustand"] == "frei")
        warte(lambda: 1700 < (self.zustand()["geraete"]["motoren"]["rest_s"] or 0) <= 1800)
        self.assertNotIn(k, json.dumps(self.zustand()))
        self.assertTrue(self.rufe("/api/motoren/lebt", {"kennung": k})[1]["frei"])
        self.assertFalse(self.rufe("/api/motoren/lebt", {"kennung": "x"})[1]["frei"])
        for d in ({}, {"pan": 21}, {"tilt": -11}, {"pan": "5"}, {"pan": True}, {"pan": float("nan")}):
            self.assertEqual(self.rufe("/api/bewege", {"kennung": k, **d})[0], 400, d)
        self.assertEqual(self.rufe("/api/bewege", {"pan": 5})[0], 400)
        self.assertEqual(self.rufe("/api/bewege", {"kennung": "x", "pan": 5})[0], 503)
        self.assertEqual(self.rufe("/api/bewege", {"kennung": k, "pan": 5})[0], 200)
        self.assertEqual(self.rufe("/api/geste", {"kennung": k, "name": "salto"})[0], 400)
        self.assertEqual(self.rufe("/api/geste", {"kennung": k, "name": "nein"})[0], 200)
        self.assertEqual(self.aura.fahrten, [{"PAN": 5}, "nein"])
        code, antwort = self.rufe("/api/motoren/uebernehmen", {})
        self.assertEqual(code, 200)
        self.assertFalse(self.rufe("/api/motoren/lebt", {"kennung": k})[1]["frei"])
        self.assertTrue(self.rufe("/api/motoren/lebt", {"kennung": antwort["kennung"]})[1]["frei"])
        self.assertEqual(self.rufe("/api/licht", {"unten": None, "oben": "#ff8000", "stufe": 24})[0], 200)
        self.assertEqual(self.zustand()["geraete"]["licht"], {"unten": None, "oben": "#ff8000", "stufe": 24})
        for d in ({"oben": "rot", "stufe": 5}, {"oben": None, "stufe": 25}, {"stufe": 0}):
            self.assertEqual(self.rufe("/api/licht", d)[0], 400)
        self.assertEqual(self.rufe("/api/pause", {"an": True})[0], 200)
        warte(lambda: self.zustand()["geraete"]["motoren"]["zustand"] == "aus")
        self.assertEqual(self.aura.fahrten[-1], "ruhig")
        self.assertEqual(self.rufe("/api/motoren", {"an": True})[0], 409)
        self.assertEqual(self.rufe("/api/motoren/uebernehmen", {})[0], 409)

    def test_einstellungen(self):
        self.anmelden()
        gut = {"ruhe": ["23:00", "06:30"], "verweilen_s": 5, "abstand_min": 45, "max_pro_tag": 3,
               "wiederholen": True, "reagieren": False}
        self.assertEqual(self.rufe("/api/einstellungen", gut)[0], 200)
        self.assertEqual(self.zustand()["einstellungen"], gut)
        for k, v in (("ruhe", ["x", "y"]), ("ruhe", ["22:00"]), ("ruhe", ["22:00", "22:00"]), ("ruhe", 5),
                     ("ruhe", ["22:00+01:00", "07:00"]), ("verweilen_s", -1), ("verweilen_s", True),
                     ("abstand_min", 1441), ("abstand_min", float("nan")), ("max_pro_tag", 2.5), ("max_pro_tag", 1441),
                     ("abstand_min", 0.5), ("wiederholen", None), ("reagieren", 1)):
            self.assertEqual(self.rufe("/api/einstellungen", {**gut, k: v})[0], 400, (k, v))
        self.assertEqual(self.zustand()["einstellungen"], gut)

    def test_verlauf_blaettern_tag_und_loeschen(self):
        from backend.aura_context.regeln import Lage, entscheide
        jetzt = datetime.now().astimezone()
        von, bis = tagesgrenzen(jetzt.date())
        with Speicher(self.db) as s:
            for i in range(35):
                lage = Lage(jetzt.replace(hour=12) + timedelta(seconds=i), ANWESEND, 60, gemeldet=i % 7 > 0)
                s.schreibe(entscheide(lage), lage)
            n = s.beginne_anwesenheit(ANWESEND, von - 600)
            s.verlaengere_anwesenheit(n, von + 3600)
        self.anmelden()
        erste = self.rufe("/api/verlauf")[1]
        zweite = self.rufe(f"/api/verlauf?vor={erste[-1]['id']}")[1]
        self.assertEqual((len(erste), len(zweite)), (30, 5))
        self.assertEqual(len(self.rufe("/api/verlauf?aktion=aufmerksam")[1]), 5)
        d = self.rufe(f"/api/tag?datum={jetzt.date()}")[1]
        self.assertEqual(d["abschnitte"], [{"von": von, "bis": von + 3600, "zustand": ANWESEND}])
        a = self.rufe("/api/auswertung?tage=14")[1]
        self.assertEqual({r["regel"]: r["anzahl"] for r in a["regeln"]}, {"person_da": 5, "schon_gemeldet": 30})
        status, csv = self.rufe("/api/export?was=anwesenheit&tage=7")
        self.assertEqual((status, csv.decode("utf-8-sig").splitlines()[0]), (200, "von;bis;zustand;dauer_s"))
        self.assertEqual(self.rufe("/api/export?was=passwort&tage=7")[0], 400)
        tage = a["tage"]
        self.assertEqual((len(tage), tage[-1]["anwesend_s"], tage[-1]["meldungen"]), (14, 3600, 5))
        self.assertEqual(tage[-2]["anwesend_s"], 600)
        self.assertEqual([t["gemessen"] for t in tage[-3:]], [False, True, True])
        for falsch in ("tag", "tag?datum=0001-01-01x", "verlauf?vor=x", "verlauf?vor=99999999999999999999", "verlauf?aktion=x",
                       "auswertung", "auswertung?tage=8"):
            self.assertEqual(self.rufe("/api/" + falsch)[0], 400, falsch)
        self.rufe("/api/tag?datum=9999-12-31")
        self.assertEqual(self.antwort.status, 400)
        self.dienst.start()
        warte(lambda: self.zustand()["radar"]["zustand"] == ANWESEND)
        self.assertEqual(self.rufe("/api/verlauf_loeschen", {})[0], 200)
        warte(lambda: self.rufe("/api/verlauf")[1])       # die laufende Lage wird neu festgehalten
        self.assertLess(len(self.rufe("/api/verlauf")[1]), 4)
        self.assertEqual(self.rufe("/api/auswertung?tage=7")[1]["tage"][-2]["anwesend_s"], 0)
        self.assertEqual(self.zustand()["einstellungen"]["verweilen_s"], 0.3)


if __name__ == "__main__":
    unittest.main()
