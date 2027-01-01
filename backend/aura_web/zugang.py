"""Passwort und Sitzungen für das Webinterface. Gespeichert wird nur ein scrypt-Hash."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

DATEI = Path.home() / ".config/aura/web.json"
MIN_LAENGE = 10
SITZUNG_S = 7 * 24 * 3600
FEHLVERSUCHE, SPERRE_S = 5, 60


def _hash(passwort, salz):
    return hashlib.scrypt(passwort.encode(), salt=salz, n=2 ** 14, r=8, p=1).hex()


def setze_passwort(passwort, datei=DATEI):
    if len(passwort) < MIN_LAENGE:
        raise ValueError(f"Das Passwort braucht mindestens {MIN_LAENGE} Zeichen.")
    datei = Path(datei)
    datei.parent.mkdir(parents=True, exist_ok=True)
    salz = secrets.token_bytes(16)
    neu = datei.with_suffix(".neu")
    neu.unlink(missing_ok=True)
    with os.fdopen(os.open(neu, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
        json.dump({"salz": salz.hex(), "hash": _hash(passwort, salz)}, f)
    neu.replace(datei)


class Gesperrt(Exception):
    pass


class Zugang:
    def __init__(self, datei=DATEI, uhr=time.monotonic):
        self._datei, self._uhr = Path(datei), uhr
        self._sperre = threading.Lock()
        self._stand = self._datei.stat().st_mtime_ns     # fehlt die Datei: kein Start
        self._sitzungen, self._versuche = {}, {}

    def _pruefe_stand(self):
        """Ein neues Passwort beendet alle Sitzungen."""
        try:
            stand = self._datei.stat().st_mtime_ns
        except OSError:
            stand = None
        if stand != self._stand:
            self._stand = stand
            self._sitzungen.clear()

    def anmelden(self, passwort, adresse):
        """Neues Sitzungskennzeichen oder None. Nach mehreren Fehlern Gesperrt.

        Der Lock lässt immer nur eine Prüfung laufen, das begrenzt auch die Rechenlast.
        """
        with self._sperre:
            jetzt = self._uhr()
            self._pruefe_stand()
            self._versuche = {a: (n, t) for a, (n, t) in self._versuche.items() if jetzt - t < SPERRE_S}
            anzahl = self._versuche.get(adresse, (0, 0))[0]
            if anzahl >= FEHLVERSUCHE:
                raise Gesperrt
            try:
                d = json.loads(self._datei.read_text())
            except OSError:
                return None
            if not hmac.compare_digest(_hash(passwort, bytes.fromhex(d["salz"])), d["hash"]):
                self._versuche[adresse] = anzahl + 1, jetzt
                return None
            self._versuche.pop(adresse, None)
            self._sitzungen = {k: e for k, e in self._sitzungen.items() if e > jetzt}
            kennzeichen = secrets.token_urlsafe(32)
            self._sitzungen[kennzeichen] = jetzt + SITZUNG_S
            return kennzeichen

    def gueltig(self, kennzeichen):
        with self._sperre:
            self._pruefe_stand()
            return self._sitzungen.get(kennzeichen, 0) > self._uhr()

    def abmelden(self, kennzeichen):
        with self._sperre:
            self._sitzungen.pop(kennzeichen, None)
