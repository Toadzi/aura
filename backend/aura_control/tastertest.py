"""Taster am ESP beobachten. Sendet keine Fahrbefehle, beide Treiber bleiben aus."""
import argparse
import sys
import time

import serial

from .serial_link import AuraLink, ControllerError


def beobachten(link, sekunden, ausgabe=print):
    start = link.status().get("tilt_switch")
    if start is None:
        raise ControllerError("Diese Firmware kennt keinen Taster. Erst ./kombitest.py --flash-pi ausführen.")
    zuletzt = start
    ausgabe(f"Start: {'gedrückt' if start['pressed'] else 'losgelassen'}")
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        jetzt = link.status()["tilt_switch"]
        if (jetzt["pressed"], jetzt["presses"]) != (zuletzt["pressed"], zuletzt["presses"]):
            ausgabe(f"{'gedrückt' if jetzt['pressed'] else 'losgelassen'} · "
                    f"{jetzt['presses'] - start['presses']}× gedrückt")
        zuletzt = jetzt
        time.sleep(0.02)
    druck = zuletzt["presses"] - start["presses"]
    flanken = zuletzt["edges"] - start["edges"]
    ausgabe(f"Ergebnis: {druck}× gedrückt, {flanken} Rohflanken (ohne Prellen {2 * druck}).")
    return druck, flanken


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="/dev/ttyACM0")
    parser.add_argument("--sekunden", type=float, default=20)
    args = parser.parse_args()
    try:
        with AuraLink(args.port) as link:
            beobachten(link, args.sekunden)
    except KeyboardInterrupt:
        return 130
    except (OSError, ControllerError, serial.SerialException) as error:
        print(f"Tastertest beendet: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
