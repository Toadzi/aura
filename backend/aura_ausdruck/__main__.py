"""Emotionen und Gesten mit Augen, Licht und Motoren zeigen. Hilfe: python -m backend.aura_ausdruck -h"""
import argparse
import signal
import sys
import time

import serial

from backend.aura_control.serial_link import AuraLink, ControllerError
from backend.aura_display.augen import EMOTIONEN
from backend.aura_display.licht import STUFE, STUFE_MAX

from .ausdruck import GESTEN, Ausdruck

MOTOREN = {"beide": ("PAN", "TILT"), "unten": ("PAN",), "oben": ("TILT",), "keine": ()}


def freigabe(achsen):
    print("Aufbau beobachten, 12 V jederzeit trennbar.")
    if "PAN" in achsen:
        print("Unten: Sockel auf der Markierung, Kabelweg frei. Fahrt bis ±20°.")
    if "TILT" in achsen:
        print("Oben: Kopf von Hand VORN AM ANSCHLAG (nicht in der Mitte), Kabelweg frei, seit dem letzten "
              "Umbau klein getestet. Er fährt zuerst 25° nach oben, danach bis ±10°.")
    return input("Alles erfüllt? Mit FREI bestätigen: ").strip() == "FREI"


def durchlauf(aura, namen, sekunden):
    for name in namen:
        beginn, bilder = time.monotonic(), aura.bilder
        if name in GESTEN:
            aura.geste(name)
        else:
            aura.zeige(name)
        aura.warte(sekunden)
        dauer = time.monotonic() - beginn
        print(f"{name:13} {dauer:4.1f} s  {(aura.bilder - bilder) / dauer:4.1f} Bilder/s", flush=True)
        if aura.fehler:
            return


def auswahl(aura):
    alle = [*EMOTIONEN, *GESTEN]
    print("  ".join(f"{i} {n}" for i, n in enumerate(alle, 1)))
    print("Nummer oder Name und Enter, q beendet.")
    while not aura.fehler:
        zeile = sys.stdin.readline()
        wahl = zeile.strip().lower()
        if not zeile or wahl == "q":
            return
        if wahl.isdecimal() and 1 <= int(wahl) <= len(alle):
            wahl = alle[int(wahl) - 1]
        if wahl in EMOTIONEN:
            aura.zeige(wahl)
        elif wahl in GESTEN:
            aura.geste(wahl)
        elif wahl:
            print("unbekannt:", wahl)


def main():
    p = argparse.ArgumentParser(prog="python -m backend.aura_ausdruck", description=__doc__)
    p.add_argument("emotionen", nargs="*", metavar="NAME",
                   help="nacheinander zeigen, ohne Angabe alle Emotionen: " + ", ".join(EMOTIONEN)
                   + ". Gesten: " + ", ".join(GESTEN))
    p.add_argument("--motoren", choices=MOTOREN, default="beide")
    p.add_argument("--sekunden", type=float, default=3.5, help="Mindestdauer je Emotion")
    p.add_argument("--auswahl", action="store_true", help="Emotion oder Geste per Eingabe wählen")
    p.add_argument("--licht", type=int, default=STUFE, metavar="STUFE", help=f"1 bis {STUFE_MAX}")
    p.add_argument("--port", help="ohne Angabe wird der AURA-ESP gesucht")
    a = p.parse_args()
    unbekannt = [n for n in a.emotionen if n not in EMOTIONEN and n not in GESTEN]
    if unbekannt:
        p.error("unbekannt: " + ", ".join(unbekannt))
    if not 1 <= a.licht <= STUFE_MAX:
        p.error(f"--licht muss zwischen 1 und {STUFE_MAX} liegen")
    if a.sekunden <= 0:
        p.error("--sekunden muss grösser als 0 sein")
    achsen = MOTOREN[a.motoren]
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        if achsen and not freigabe(achsen):
            print("Abgebrochen, nichts bewegt.")
            return 1
        from backend.aura_display.anzeige import Anzeige
        if a.port is None:
            from kombitest import find_esp
            a.port = find_esp()
        with AuraLink(a.port) as link, Anzeige() as anzeige, \
                Ausdruck(link, anzeige, achsen, a.licht) as aura:
            if a.auswahl:
                auswahl(aura)
            else:
                durchlauf(aura, a.emotionen or list(EMOTIONEN), a.sekunden)
        if aura.fehler:
            print(f"Mit Fehler beendet: {aura.fehler}", file=sys.stderr)
            return 1
        print("Fertig, Treiber gesperrt.")
    except (KeyboardInterrupt, EOFError):
        return 130
    except (OSError, ControllerError, serial.SerialException) as fehler:
        print(f"Beendet: {fehler}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
