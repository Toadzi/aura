"""HTTP-Schnittstelle des Webinterface, nur Standardbibliothek.

Nur Adressen aus privaten Netzen werden bedient, alles außer der Anmeldung verlangt eine
Sitzung. Schreibende Anfragen brauchen zusätzlich den Kopf X-AURA, den fremde Seiten nicht
setzen können. Motorbefehle gelten nur mit der Kennung der Seite, die sie freigegeben hat.
"""
from __future__ import annotations

import ipaddress
import json
import re
import sqlite3
import sys
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from backend.aura_ausdruck.ausdruck import GESTEN
from backend.aura_ausdruck.bewegung import GRENZE_GRAD
from backend.aura_context.auswertung import als_csv, auswerten
from backend.aura_context.regeln import AUFMERKSAM, NICHTS, Grenzen
from backend.aura_context.speicher import AUFBEWAHRUNG_TAGE, Speicher, tagesgrenzen
from backend.aura_display.augen import EMOTIONEN, Gesicht

from backend.aura_control.serial_link import ControllerError
from backend.aura_display.licht import STUFE_MAX

from .geraete import ACHSEN, GeraeteFehler
from .zugang import SITZUNG_S, Gesperrt

STATISCH = Path(__file__).parent / "static"
TYPEN = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml"}
DATEIEN = {f"/static/{p.name}": p for p in STATISCH.iterdir() if p.suffix in TYPEN}
MAX_KOERPER = 4096
ZEITRAEUME = (7, 14, 30)
MOTOR_MINUTEN = (5, 15, 30, 60, 120)     # wählbare Zeiten bis zum automatischen Ausschalten
KEKS = "aura_sitzung"
KOPF = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


class Fehler(Exception):
    def __init__(self, status, text):
        super().__init__(text)
        self.status = status


@lru_cache(maxsize=None)
def gesicht_png(name):
    from PIL import Image
    puffer = BytesIO()
    Image.fromarray(Gesicht(name, seed=1).bild(0.6)).resize((180, 180)).save(puffer, "PNG")
    return puffer.getvalue()


def zahl(d, name, von, bis, ganz=False):
    wert = d.get(name)
    if isinstance(wert, bool) or not isinstance(wert, int if ganz else (int, float)) or not von <= wert <= bis:
        raise Fehler(400, f"{name} muss {'eine ganze Zahl' if ganz else 'eine Zahl'} "
                          f"zwischen {von} und {bis} sein.")
    return wert


def schalter(d, name):
    if not isinstance(d.get(name), bool):
        raise Fehler(400, f"{name} muss true oder false sein.")
    return d[name]


def kennung(d):
    if not isinstance(d.get("kennung"), str) or not d["kennung"].isascii():
        raise Fehler(400, "Kennung der Motorfreigabe fehlt.")
    return d["kennung"]


def farbe(d, name):
    """#rrggbb als Kanäle 0 bis 1. Die Kurve gleicht die Bildschirmfarbe an lineare LEDs an."""
    wert = d.get(name)
    if wert is None:
        return None
    if not isinstance(wert, str) or not re.fullmatch("#[0-9a-fA-F]{6}", wert):
        raise Fehler(400, f"{name} muss eine Farbe wie #ffaa00 sein.")
    return tuple((int(wert[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


def als_hex(kanaele):
    return kanaele and "#" + "".join(f"{round(255 * k ** (1 / 2.2)):02x}" for k in kanaele)


def lies_einstellungen(d):
    ruhe = d.get("ruhe")
    if ruhe is not None:
        try:
            von, bis = (time.fromisoformat(t) for t in ruhe)
        except (TypeError, ValueError):
            raise Fehler(400, "Die Ruhezeit braucht zwei Uhrzeiten.") from None
        if von.tzinfo or bis.tzinfo or von == bis:
            raise Fehler(400, "Beginn und Ende der Ruhezeit müssen verschieden sein.")
        ruhe = von, bis
    wiederholen = schalter(d, "wiederholen")
    abstand = zahl(d, "abstand_min", 0, 1440)
    if wiederholen and abstand < 1:
        raise Fehler(400, "Für wiederholte Meldungen muss der Abstand mindestens 1 Minute sein.")
    return (Grenzen(ruhe, zahl(d, "verweilen_s", 0, 3600), 60 * abstand,
                    zahl(d, "max_pro_tag", 0, 1440, ganz=True), wiederholen), schalter(d, "reagieren"))


def zeige_einstellungen(g, reagieren):
    return {"ruhe": [f"{t:%H:%M}" for t in g.ruhe] if g.ruhe else None, "verweilen_s": g.verweilen_s,
            "abstand_min": g.abstand_s / 60, "max_pro_tag": g.max_pro_tag,
            "wiederholen": g.wiederholen, "reagieren": reagieren}


class Anfrage(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "AURA", ""
    timeout = 15

    def log_message(self, *_):
        pass

    # Antworten

    def _sende(self, status, typ, daten, koepfe=()):
        self.send_response(status)
        for name, wert in {**KOPF, **dict(koepfe)}.items():
            self.send_header(name, wert)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(daten)))
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(daten)

    def _json(self, daten, status=200, koepfe=()):
        self._sende(status, "application/json", json.dumps(daten).encode(), koepfe)

    def _mit_fehlern(self, funktion):
        try:
            funktion()
        except Fehler as f:
            self._json({"fehler": str(f)}, f.status)
        except (GeraeteFehler, ControllerError) as f:
            self._json({"fehler": str(f)}, 503)
        except (ConnectionError, TimeoutError):
            self.close_connection = True
        except (sqlite3.Error, OSError) as f:
            print(f"{self.path.split('?')[0]}: {f}", file=sys.stderr, flush=True)
            self._json({"fehler": "Interner Fehler, Einzelheiten stehen im Terminal."}, 500)

    # Zugang

    def _kennzeichen(self):
        try:
            keks = SimpleCookie(self.headers.get("Cookie", "")).get(KEKS)
        except CookieError:
            return ""
        return keks.value if keks else ""

    def _angemeldet(self):
        return self.server.zugang.gueltig(self._kennzeichen())

    def _keks(self, wert, dauer):
        return ("Set-Cookie", f"{KEKS}={wert}; Path=/; Max-Age={dauer}; HttpOnly; SameSite=Strict")

    # Anfragen

    def do_GET(self):
        self._mit_fehlern(self._get)

    def do_POST(self):
        self._mit_fehlern(self._post)

    def _get(self):
        url = urlsplit(self.path)
        if url.path in DATEIEN and url.path != "/static/index.html":
            datei = DATEIEN[url.path]
            return self._sende(200, TYPEN[datei.suffix], datei.read_bytes())
        drin = self._angemeldet()
        if url.path == "/":
            seite = STATISCH / ("index.html" if drin else "anmelden.html")
            return self._sende(200, TYPEN[".html"], seite.read_bytes())
        if not drin:
            raise Fehler(401, "Bitte anmelden.")
        if url.path.startswith("/gesicht/"):
            name = url.path.removeprefix("/gesicht/").removesuffix(".png")
            if name not in EMOTIONEN:
                raise Fehler(404, "Unbekannte Emotion.")
            return self._sende(200, "image/png", gesicht_png(name), [("Cache-Control", "max-age=86400")])
        if url.path == "/api/kamera/bild":
            bild = self.server.dienst.geraete.kamera_bild()
            if bild is None:
                raise Fehler(404, "Kein Live-Bild.")
            return self._sende(200, "image/jpeg", bild)
        frage = {k: v[-1] for k, v in parse_qs(url.query).items()}
        with Speicher(self.server.dienst.db) as s:
            if url.path == "/api/export":
                return self._export(frage, s)
            self._json(self._lies(url.path, frage, s))

    @staticmethod
    def _zeitraum(frage):
        if frage.get("tage") not in map(str, ZEITRAEUME):
            raise Fehler(400, f"tage muss einer von {ZEITRAEUME} sein.")
        return int(frage["tage"])

    def _export(self, frage, s):
        was, heute = frage.get("was"), datetime.now().date()
        if was not in ("anwesenheit", "entscheidungen"):
            raise Fehler(400, "Unbekannter Export.")
        von = tagesgrenzen(heute - timedelta(days=self._zeitraum(frage) - 1))[0]
        self._sende(200, "text/csv; charset=utf-8", als_csv(s, was, von, tagesgrenzen(heute)[1]).encode(),
                    [("Content-Disposition", f'attachment; filename="aura_{was}_{heute}.csv"')])

    def _lies(self, pfad, frage, s):
        if pfad == "/api/zustand":
            grenzen, reagieren = s.einstellungen()
            z = self.server.dienst.zustand()
            licht = z["geraete"]["licht"]
            z["geraete"] = {**z["geraete"], "licht": {**licht, "unten": als_hex(licht["unten"]),
                                                      "oben": als_hex(licht["oben"])}}
            return {**z, "pause": s.pause, "motor_min": s.motor_min,
                    "einstellungen": zeige_einstellungen(grenzen, reagieren)}
        if pfad == "/api/verlauf":
            try:
                vor = int(frage["vor"]) if "vor" in frage else None
                if vor is not None and not 0 <= vor < 2 ** 63:
                    raise ValueError
            except ValueError:
                raise Fehler(400, "vor muss eine Nummer sein.") from None
            aktion = frage.get("aktion")
            if aktion not in (None, AUFMERKSAM, NICHTS):
                raise Fehler(400, "Unbekannter Filter.")
            return s.verlauf(30, vor, aktion)
        if pfad == "/api/aktionen":
            return s.aktionen(30)
        if pfad == "/api/tag":
            try:
                tag = date.fromisoformat(frage.get("datum", ""))
                von, bis = tagesgrenzen(tag)
            except (ValueError, OverflowError, OSError):
                raise Fehler(400, "Ungültiges Datum.") from None
            return {"von": von, "bis": bis, "abschnitte": s.anwesenheit(von, bis),
                    "meldungen": s.meldungen(von, bis)}
        if pfad == "/api/auswertung":
            return auswerten(s, datetime.now().date(), self._zeitraum(frage))
        if pfad == "/api/angaben":
            return {"emotionen": list(EMOTIONEN), "gesten": list(GESTEN), "aufbewahrung_tage": AUFBEWAHRUNG_TAGE,
                    "grenzen": {a: GRENZE_GRAD[a] for a in ACHSEN}, "stufe_max": STUFE_MAX,
                    "motor_minuten": MOTOR_MINUTEN}
        raise Fehler(404, "Nicht gefunden.")

    def _koerper(self):
        # Wird vor dem Lesen abgelehnt, darf der Rest nicht als nächste Anfrage gelten.
        offen, self.close_connection = self.close_connection, True
        if self.headers.get("X-AURA") != "1":
            raise Fehler(403, "Anfrage nicht von der AURA-Seite.")
        try:
            laenge = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise Fehler(411, "Länge fehlt.") from None
        if not 0 <= laenge <= MAX_KOERPER:
            raise Fehler(413, "Anfrage zu groß.")
        roh = self.rfile.read(laenge)
        self.close_connection = offen
        try:
            daten = json.loads(roh)
        except ValueError:
            daten = None
        if not isinstance(daten, dict):
            raise Fehler(400, "JSON-Objekt erwartet.")
        return daten

    def _post(self):
        pfad, d = urlsplit(self.path).path, self._koerper()
        zugang = self.server.zugang
        if pfad == "/api/anmelden":
            passwort = d.get("passwort")
            if not isinstance(passwort, str):
                raise Fehler(400, "Passwort fehlt.")
            try:
                kennzeichen = zugang.anmelden(passwort, self.client_address[0])
            except Gesperrt:
                raise Fehler(429, "Zu viele Versuche. Bitte eine Minute warten.") from None
            if not kennzeichen:
                raise Fehler(401, "Das Passwort stimmt nicht.")
            return self._json({}, koepfe=[self._keks(kennzeichen, SITZUNG_S)])
        if not self._angemeldet():
            raise Fehler(401, "Bitte anmelden.")
        if pfad == "/api/abmelden":
            zugang.abmelden(self._kennzeichen())
            return self._json({}, koepfe=[self._keks("", 0)])
        # Stopp und Lebenszeichen warten nicht auf die Datenbank.
        if pfad == "/api/motoren/stopp":
            self.server.dienst.geraete.motoren_stopp()
            return self._json({})
        if pfad == "/api/motoren/lebt":
            return self._json({"frei": self.server.dienst.geraete.lebt(kennung(d))})
        with Speicher(self.server.dienst.db) as s:
            self._json(self._tue(pfad, d, s) or {})

    def _tue(self, pfad, d, s):
        geraete = self.server.dienst.geraete
        if pfad == "/api/pause":
            s.pause = schalter(d, "an")
            if s.pause:
                geraete.kamera_stopp()
                geraete.motoren_sperren("AURA pausiert")
            s.notiere("web", "pause" if s.pause else "weiter")
        elif pfad == "/api/einstellungen":
            grenzen, reagieren = lies_einstellungen(d)
            s.speichere_einstellungen(grenzen, reagieren)
            s.notiere("web", "einstellungen", json.dumps(zeige_einstellungen(grenzen, reagieren)))
        elif pfad == "/api/gesicht":
            emotion = d.get("emotion")
            if emotion is not None and (not isinstance(emotion, str) or emotion not in EMOTIONEN):
                raise Fehler(400, "Unbekannte Emotion.")
            geraete.gesicht(emotion, kennung(d) if "kennung" in d else None)
            s.notiere("web", "gesicht", emotion or "aus")
        elif pfad == "/api/kamera":
            if not schalter(d, "an"):
                geraete.kamera_stopp()
            elif s.pause:
                raise Fehler(409, "AURA ist pausiert, die Kamera bleibt aus.")
            else:
                geraete.kamera_start(gesten="gesten" in d and schalter(d, "gesten"))
        elif pfad == "/api/kamera/bild":
            geraete.kamera_bild_an(schalter(d, "an"))
            s.notiere("web", "bild_an" if d["an"] else "bild_aus")
        elif pfad == "/api/licht":
            geraete.licht(farbe(d, "unten"), farbe(d, "oben"), zahl(d, "stufe", 1, STUFE_MAX, ganz=True))
            s.notiere("web", "licht", f"unten {d.get('unten') or 'Emotion'}, oben {d.get('oben') or 'Emotion'}, "
                                      f"Helligkeit {d['stufe']}")
        elif pfad == "/api/motoren":
            if not schalter(d, "an"):
                geraete.motoren_sperren()
            elif s.pause:
                raise Fehler(409, "AURA ist pausiert, die Motoren bleiben gesperrt.")
            else:
                return {"kennung": geraete.motoren_frei(60 * s.motor_min)}
        elif pfad == "/api/motoren/uebernehmen":
            if s.pause:
                raise Fehler(409, "AURA ist pausiert, die Motoren bleiben gesperrt.")
            return {"kennung": geraete.uebernehmen()}
        elif pfad == "/api/motoren/dauer":
            minuten = d.get("minuten")
            if type(minuten) is not int or minuten not in MOTOR_MINUTEN:
                raise Fehler(400, "Diese Zeit ist nicht wählbar.")
            s.motor_min = minuten
            s.notiere("web", "motor_dauer", f"{minuten} min")
        elif pfad == "/api/bewege":
            ziele = {a: zahl(d, a.lower(), -GRENZE_GRAD[a], GRENZE_GRAD[a]) for a in ACHSEN if a.lower() in d}
            if not ziele:
                raise Fehler(400, "pan oder tilt fehlt.")
            geraete.bewege(kennung(d), ziele)
            s.notiere("web", "bewegt", ", ".join(f"{'unten' if a == 'PAN' else 'oben'} auf {g:+.0f}°"
                                                 for a, g in ziele.items()))
        elif pfad == "/api/geste":
            if d.get("name") not in GESTEN:
                raise Fehler(400, "Unbekannte Geste.")
            geraete.geste(kennung(d), d["name"])
            s.notiere("web", "geste", d["name"])
        elif pfad == "/api/person":
            if s.pause:
                raise Fehler(409, "AURA ist pausiert, die Kamera bleibt aus.")
            geraete.kamera_start(kennung(d))
        elif pfad == "/api/verlauf_loeschen":
            s.loesche_verlauf()
            self.server.dienst.verlauf_geloescht()
        else:
            raise Fehler(404, "Nicht gefunden.")


def heimnetz(adresse):
    ip = ipaddress.ip_address(adresse)
    return ip.is_loopback or ip.is_link_local or ip.is_private


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, adresse, zugang, dienst):
        self.zugang, self.dienst = zugang, dienst
        super().__init__(adresse, Anfrage)

    def verify_request(self, request, client_address):
        return heimnetz(client_address[0])

    def handle_error(self, request, client_address):
        if not isinstance(sys.exception(), (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)
