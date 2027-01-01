"""Gesten mit dem oberen Motor, nur beaufsichtigt (docs/FAHRGRENZEN.md).

Aufruf: python -m backend.aura_control.geste ja
"""
import argparse
import sys
import time

import serial

from . import startfahrt
from .serial_link import AuraLink, ControllerError

GRENZE_MDEG = 10000  # wie der Tilt-Bereich der Firmware
# Ziele in Milligrad ab Mitte, Plus ist nach oben. Jede Geste endet bei 0.
GESTEN = {
    "ja": (-9000, 4000, -7000, 2000, -4000, 0),
}


def _fahre(link, ziel, frist_s=3):
    """Ziel senden, sobald der vorige Schwung fertig ist."""
    ende = time.monotonic() + frist_s
    while True:
        try:
            link.move("TILT", ziel)
            return
        except ControllerError as fehler:
            if str(fehler) != "axis_busy" or time.monotonic() > ende:
                raise
            time.sleep(0.004)


def ausfuehren(link, name):
    """Geste fahren und danach in der Mitte halten.

    Der Tilt muss freigegeben sein und in der Mitte stehen. Bei Fehler oder
    Abbruch stoppt STOP beide Achsen und löscht die Referenzen.
    """
    ziele = GESTEN[name]
    tilt = link.status()["tilt"]
    if not (tilt["armed"] and tilt["zeroed"]) or tilt["moving"] or tilt["steps"] != 0:
        raise ControllerError("Tilt muss freigegeben sein und in der Mitte stehen.")
    try:
        for ziel in ziele:
            _fahre(link, ziel)
        ende = time.monotonic() + 3
        while (tilt := link.status()["tilt"])["moving"]:
            if time.monotonic() > ende:
                raise ControllerError("Geste nicht rechtzeitig beendet.")
            time.sleep(0.02)
        if not tilt["armed"] or tilt["steps"] != 0:
            raise ControllerError("Geste endete nicht in der Mitte.")
    except BaseException:
        link.stop()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geste", choices=GESTEN)
    parser.add_argument("--port", default="/dev/ttyACM0")
    args = parser.parse_args()
    try:
        print("Aufbau beobachten, Hände und Kabel weg, 12 V jederzeit trennbar.")
        print("Der Kopf fährt zuerst 25° nach oben in die Mitte, dann die Geste bis ±10°.")
        if input("Kopf von Hand VORN AM ANSCHLAG (nicht in der Mitte), seit dem letzten Umbau klein getestet? Mit FREI bestätigen: ").strip() != "FREI":
            print("Abgebrochen, nichts bewegt.")
            return 1
        with AuraLink(args.port) as link:
            startfahrt.ausfuehren(link)
            time.sleep(0.5)
            ausfuehren(link, args.geste)
            startfahrt.absenken(link)
        print("Fertig, beide Treiber gesperrt.")
    except (KeyboardInterrupt, EOFError):
        return 130
    except (OSError, ControllerError, serial.SerialException) as error:
        print(f"Geste beendet: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
