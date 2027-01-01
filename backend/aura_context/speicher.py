"""SQLite-Verlauf von Entscheidungen, Anwesenheit und Bedienung, ohne Bilder. Liegt außerhalb des Repos.

Der Verlauf zeigt, wann jemand am Platz war. Die Datei ist deshalb nur für den eigenen
Benutzer lesbar, Einträge werden nach AUFBEWAHRUNG_TAGE gelöscht.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, time, timedelta
from pathlib import Path

from backend.aura_radar.praesenz import ANWESEND, UNBEKANNT

from .regeln import AUFMERKSAM, Grenzen

STANDARD = Path.home() / ".local/share/aura/kontext.sqlite"
AUFBEWAHRUNG_TAGE = 30
SCHEMA = """
CREATE TABLE IF NOT EXISTS entscheidungen (
    id INTEGER PRIMARY KEY, zeit REAL NOT NULL, aktion TEXT NOT NULL, regel TEXT NOT NULL,
    grund TEXT NOT NULL, modus TEXT NOT NULL, lage TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS nach_zeit ON entscheidungen (zeit);
CREATE TABLE IF NOT EXISTS schalter (name TEXT PRIMARY KEY, wert INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS anwesenheit (
    id INTEGER PRIMARY KEY, von REAL NOT NULL, bis REAL NOT NULL, zustand TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS nach_bis ON anwesenheit (bis);
CREATE TABLE IF NOT EXISTS aktionen (
    id INTEGER PRIMARY KEY, zeit REAL NOT NULL, quelle TEXT NOT NULL, aktion TEXT NOT NULL,
    details TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS einstellungen (name TEXT PRIMARY KEY, wert TEXT NOT NULL);
"""


def tagesgrenzen(tag):
    """Beginn und Ende eines lokalen Kalendertags als Zeitstempel, auch bei Zeitumstellung."""
    beginn = datetime(tag.year, tag.month, tag.day)
    return beginn.timestamp(), (beginn + timedelta(days=1)).timestamp()


class Speicher:
    def __init__(self, pfad=STANDARD):
        pfad = Path(pfad)
        pfad.parent.mkdir(parents=True, exist_ok=True)
        os.close(os.open(pfad, os.O_CREAT | os.O_RDWR, 0o600))
        self.db = sqlite3.connect(pfad, timeout=5, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")      # Lesen während die Engine schreibt
        self.db.executescript(SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def schreibe(self, e, lage):
        """Modus „vorschlag“: Die Engine führt nichts aus."""
        details = {"praesenz": lage.praesenz, "seit_s": round(lage.seit_s, 1), "heute": lage.heute}
        self.db.execute(
            "INSERT INTO entscheidungen (zeit, aktion, regel, grund, modus, lage) VALUES (?,?,?,?,?,?)",
            (lage.jetzt.timestamp(), e.aktion, e.regel, e.grund, "vorschlag", json.dumps(details)))

    def letzte_meldung(self):
        zeit = self.db.execute("SELECT max(zeit) FROM entscheidungen WHERE aktion = ?",
                               (AUFMERKSAM,)).fetchone()[0]
        return None if zeit is None else datetime.fromtimestamp(zeit).astimezone()

    def meldungen_am(self, jetzt):
        beginn = datetime(jetzt.year, jetzt.month, jetzt.day).timestamp()   # lokale Mitternacht
        return self.db.execute("SELECT count(*) FROM entscheidungen WHERE aktion = ? AND zeit >= ?",
                               (AUFMERKSAM, beginn)).fetchone()[0]

    def verlauf(self, anzahl=20, vor=None, aktion=None):
        """Neueste zuerst. vor blättert ab dieser id weiter, aktion filtert."""
        return [{**dict(z), "lage": json.loads(z["lage"])} for z in self.db.execute(
            "SELECT * FROM entscheidungen WHERE (?1 IS NULL OR id < ?1) AND (?2 IS NULL OR aktion = ?2) "
            "ORDER BY id DESC LIMIT ?3", (vor, aktion, anzahl))]

    def meldungen(self, von, bis):
        """Zeitpunkte der Entscheidungen für „aufmerksam“ in [von, bis)."""
        return [z[0] for z in self.db.execute(
            "SELECT zeit FROM entscheidungen WHERE aktion = ? AND zeit >= ? AND zeit < ? ORDER BY zeit",
            (AUFMERKSAM, von, bis))]

    def beginne_anwesenheit(self, zustand, t):
        return self.db.execute("INSERT INTO anwesenheit (von, bis, zustand) VALUES (?,?,?)",
                               (t, t, zustand)).lastrowid

    def verlaengere_anwesenheit(self, nummer, t):
        self.db.execute("UPDATE anwesenheit SET bis = ? WHERE id = ?", (t, nummer))

    def anwesenheit(self, von, bis):
        """Radarzustände in [von, bis), an den Rändern abgeschnitten. Lücken heißen: nichts gemessen."""
        return [{"von": max(von, z["von"]), "bis": min(bis, z["bis"]), "zustand": z["zustand"]}
                for z in self.db.execute(
                    "SELECT * FROM anwesenheit WHERE bis > ? AND von < ? AND bis > von ORDER BY von",
                    (von, bis))]

    def tagesuebersicht(self, tag):
        """Anwesenheit in Sekunden und Meldungen für einen lokalen Kalendertag."""
        von, bis = tagesgrenzen(tag)
        teile = [z for z in self.anwesenheit(von, bis) if z["zustand"] != UNBEKANNT]
        return {"datum": tag.isoformat(), "meldungen": len(self.meldungen(von, bis)), "gemessen": bool(teile),
                "anwesend_s": round(sum(z["bis"] - z["von"] for z in teile if z["zustand"] == ANWESEND))}

    def notiere(self, quelle, aktion, details=""):
        """Bedienung und ausgeführte Reaktionen festhalten."""
        self.db.execute("INSERT INTO aktionen (zeit, quelle, aktion, details) VALUES (?,?,?,?)",
                        (datetime.now().timestamp(), quelle, aktion, details))

    def aktionen(self, anzahl=20):
        return [dict(z) for z in self.db.execute(
            "SELECT * FROM aktionen ORDER BY id DESC LIMIT ?", (anzahl,))]

    def einstellungen(self):
        """(Grenzen, reagieren). Ohne gespeicherte Werte gelten die Startwerte, reagieren ist aus."""
        w = {z["name"]: json.loads(z["wert"]) for z in self.db.execute("SELECT * FROM einstellungen")}
        if not w:
            return Grenzen(), False
        ruhe = tuple(time.fromisoformat(t) for t in w["ruhe"]) if w["ruhe"] else None
        return Grenzen(ruhe, w["verweilen_s"], w["abstand_s"], w["max_pro_tag"],
                       w.get("wiederholen", False)), w["reagieren"]

    def speichere_einstellungen(self, g, reagieren):
        ruhe = [t.isoformat("minutes") for t in g.ruhe] if g.ruhe else None
        werte = {"ruhe": ruhe, "verweilen_s": g.verweilen_s, "abstand_s": g.abstand_s,
                 "max_pro_tag": g.max_pro_tag, "wiederholen": g.wiederholen, "reagieren": reagieren}
        with self.db:
            self.db.execute("BEGIN")
            self.db.executemany("INSERT OR REPLACE INTO einstellungen VALUES (?, ?)",
                                [(k, json.dumps(v)) for k, v in werte.items()])

    def loesche_verlauf(self):
        """Alles Personenbezogene löschen. Pause und Einstellungen bleiben."""
        self.db.execute("PRAGMA secure_delete = ON")
        with self.db:
            self.db.execute("BEGIN")
            for tabelle in ("entscheidungen", "anwesenheit", "aktionen"):
                self.db.execute(f"DELETE FROM {tabelle}")
        self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()

    def raeume_auf(self, jetzt):
        grenze = (jetzt - timedelta(days=AUFBEWAHRUNG_TAGE)).timestamp()
        self.db.execute("DELETE FROM anwesenheit WHERE bis < ?", (grenze,))
        self.db.execute("DELETE FROM aktionen WHERE zeit < ?", (grenze,))
        return self.db.execute("DELETE FROM entscheidungen WHERE zeit < ?", (grenze,)).rowcount

    @property
    def pause(self):
        zeile = self.db.execute("SELECT wert FROM schalter WHERE name = 'pause'").fetchone()
        return bool(zeile and zeile[0])

    @pause.setter
    def pause(self, an):
        self.db.execute("INSERT OR REPLACE INTO schalter VALUES ('pause', ?)", (int(an),))

    @property
    def motor_min(self):
        """Minuten bis zum automatischen Ausschalten der Motoren."""
        zeile = self.db.execute("SELECT wert FROM schalter WHERE name = 'motor_min'").fetchone()
        return zeile[0] if zeile else 15

    @motor_min.setter
    def motor_min(self, minuten):
        self.db.execute("INSERT OR REPLACE INTO schalter VALUES ('motor_min', ?)", (minuten,))
