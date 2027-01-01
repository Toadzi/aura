"""AURA-Webinterface im Heimnetz.

python -m backend.aura_web passwort            # einmalig, fragt nach dem Passwort
python -m backend.aura_web starten             # http://<hostname>.local:8080

Liest das Radar und führt die Context Engine aus. Motoren und Kamera bleiben aus, bis sie jemand im Webinterface einschaltet.
"""
from __future__ import annotations

import argparse
import getpass
import secrets
import signal
import socket
import sys
from functools import partial

from backend.aura_context.speicher import STANDARD, Speicher

from .dienst import Dienst, oeffne_radar
from .geraete import Geraete
from .server import Server
from .zugang import DATEI, Zugang, setze_passwort


def passwort(zufall):
    if zufall:
        neu = secrets.token_urlsafe(12)
        print("Neues Passwort (wird nur jetzt angezeigt):", neu)
    else:
        neu = getpass.getpass("Neues Passwort: ")
        if neu != getpass.getpass("Wiederholen: "):
            sys.exit("Die Eingaben sind verschieden, nichts geändert.")
    try:
        setze_passwort(neu)
    except ValueError as fehler:
        sys.exit(str(fehler))
    print("Gespeichert, bestehende Anmeldungen sind beendet.")


def beende(*_):
    raise KeyboardInterrupt


def starten(a):
    try:
        zugang = Zugang()
    except FileNotFoundError:
        sys.exit(f"Noch kein Passwort ({DATEI}). Zuerst: python -m backend.aura_web passwort")

    def notiere(*werte):
        with Speicher(a.db) as s:
            s.notiere(*werte)

    dienst = Dienst(a.db, Geraete(notiere=notiere), partial(oeffne_radar, a.radar_port))
    try:
        server = Server(("127.0.0.1" if a.nur_lokal else "0.0.0.0", a.port), zugang, dienst)
    except OSError as fehler:
        sys.exit(f"Port {a.port} nicht nutzbar: {fehler}")
    signal.signal(signal.SIGTERM, beende)
    dienst.start()
    name = "localhost" if a.nur_lokal else f"{socket.gethostname()}.local"
    print(f"AURA läuft auf http://{name}:{a.port}, Strg+C beendet.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        server.server_close()
        dienst.stopp()
        print("Beendet, Kamera, Display und Licht sind aus.", flush=True)


def main():
    p = argparse.ArgumentParser(prog="python -m backend.aura_web", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("aktion", choices=("starten", "passwort"))
    p.add_argument("--zufall", action="store_true", help="Passwort erzeugen und einmal anzeigen")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--nur-lokal", action="store_true", help="nicht im Heimnetz anbieten")
    p.add_argument("--db", default=STANDARD, help="Verlaufsdatei (Standard: %(default)s)")
    p.add_argument("--radar-port", default="/dev/ttyAMA0")
    a = p.parse_args()
    passwort(a.zufall) if a.aktion == "passwort" else starten(a)


if __name__ == "__main__":
    main()
