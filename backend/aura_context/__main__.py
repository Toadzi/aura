"""Context Engine starten, Verlauf ansehen oder pausieren. Sie schlägt nur vor und bewegt nichts.

python -m backend.aura_context laufen [--sekunden 60]
python -m backend.aura_context verlauf [--anzahl 20]
python -m backend.aura_context pause | weiter
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime, time

from .engine import Engine, laufe
from .regeln import Grenzen
from .speicher import STANDARD, Speicher


def ruhezeit(text):
    if text == "aus":
        return None
    try:
        von, bis = (time.fromisoformat(t) for t in text.split("-"))
    except ValueError:
        raise argparse.ArgumentTypeError("Format 22:00-07:00 oder aus") from None
    return von, bis


def nicht_negativ(typ):
    def lies(text):
        wert = typ(text)
        if not 0 <= wert < float("inf"):
            raise ValueError
        return wert
    lies.__name__ = "Zahl ab 0"
    return lies


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m backend.aura_context", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("aktion", choices=("laufen", "verlauf", "pause", "weiter"))
    p.add_argument("--db", default=STANDARD, help="Verlaufsdatei (Standard: %(default)s)")
    p.add_argument("--anzahl", type=nicht_negativ(int), default=20)
    p.add_argument("--port", default="/dev/ttyAMA0")
    p.add_argument("--sekunden", type=nicht_negativ(float), help="ohne Angabe bis Strg+C")
    p.add_argument("--ruhe", type=ruhezeit, default="22:00-07:00", help="Ruhezeit oder aus")
    p.add_argument("--verweilen", type=nicht_negativ(float), default=10, metavar="SEKUNDEN")
    p.add_argument("--abstand", type=nicht_negativ(float), default=30, metavar="MINUTEN")
    p.add_argument("--max-pro-tag", type=nicht_negativ(int), default=6)
    p.add_argument("--wiederholen", action="store_true", help="auch mehrmals melden, solange jemand da ist")
    a = p.parse_args(argv)
    if a.wiederholen and a.abstand < 1:
        p.error("--wiederholen braucht mindestens 1 Minute Abstand")
    try:
        with Speicher(a.db) as speicher:
            if a.aktion == "verlauf":
                for z in reversed(speicher.verlauf(a.anzahl)):
                    print(f"{datetime.fromtimestamp(z['zeit']):%d.%m. %H:%M:%S}  "
                          f"{z['aktion']:10}  {z['regel']:15}  {z['grund']}")
            elif a.aktion in ("pause", "weiter"):
                speicher.pause = a.aktion == "pause"
                print("AURA ist pausiert." if speicher.pause else "AURA entscheidet wieder.")
            else:
                import serial
                speicher.raeume_auf(datetime.now().astimezone())
                engine = Engine(speicher, Grenzen(a.ruhe, a.verweilen, a.abstand * 60, a.max_pro_tag, a.wiederholen))
                print("Context Engine läuft, nur Vorschläge, keine Bewegung.", flush=True)
                with serial.Serial(a.port, 115200, timeout=0.2, exclusive=True) as uart:
                    laufe(uart, engine, a.sekunden, lambda text: print(text, flush=True))
    except KeyboardInterrupt:
        print("Beendet.")
    except (OSError, sqlite3.Error) as fehler:      # SerialException ist ein OSError
        sys.exit(f"Gestoppt: {fehler}")


if __name__ == "__main__":
    main()
