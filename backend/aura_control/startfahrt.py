"""Startfahrt des Kopfs, nur beaufsichtigt (docs/FAHRGRENZEN.md).

Hebt den Kopf vom vorderen Anschlag einmal um 25°. Diese Stellung gilt danach als Mitte.
Aufruf: python -m backend.aura_control.startfahrt
"""
import argparse
import sys
import time

import serial

from .serial_link import AuraLink, ControllerError

FRIST_S = 5
ABSENKEN_MDEG = -10000  # weiter lässt die Firmware ab der Mitte nicht zu


def _warte(link):
    ende = time.monotonic() + FRIST_S
    while True:
        tilt = link.status()["tilt"]
        if not tilt["armed"]:
            raise ControllerError("Tilt ist unerwartet gesperrt.")
        if not tilt["moving"]:
            return tilt
        if time.monotonic() > ende:
            raise ControllerError("Fahrt nicht rechtzeitig beendet.")
        time.sleep(0.02)


def ausfuehren(link):
    """Kopf heben und in der Mitte halten. Er muss vorher vorn am Anschlag liegen.

    Bei Fehler oder Abbruch stoppt STOP beide Achsen, der Kopf sinkt dann ab.
    """
    try:
        link.configure_axis("TILT", 1, 3200)
        link.home_tilt()
        if _warte(link)["steps"] != 0:
            raise ControllerError("Startfahrt endete nicht in der Mitte.")
    except BaseException:
        link.stop()
        raise


def absenken(link):
    """Kopf so weit wie erlaubt senken, dann beide Treiber sperren."""
    try:
        link.move("TILT", ABSENKEN_MDEG)
        _warte(link)
    finally:
        link.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="/dev/ttyACM0")
    parser.add_argument("--sekunden", type=float, default=5, help="Haltezeit in der Mitte, höchstens 60")
    args = parser.parse_args()
    if not 0 <= args.sekunden <= 60:
        parser.error("--sekunden muss zwischen 0 und 60 liegen.")
    try:
        print("Der Kopf fährt 25° nach oben. Er muss vorn am Anschlag liegen, sonst fährt er zu weit.")
        if input("Kopf von Hand vorn angelegt, Hände und Kabel weg, 12 V jederzeit trennbar? Mit FREI bestätigen: ").strip() != "FREI":
            print("Abgebrochen, nichts bewegt.")
            return 1
        with AuraLink(args.port) as link:
            ausfuehren(link)
            print("Mitte erreicht, Kopf wird gehalten.")
            time.sleep(args.sekunden)
            absenken(link)
        print("Fertig, beide Treiber gesperrt.")
    except (KeyboardInterrupt, EOFError):
        return 130
    except (OSError, ControllerError, serial.SerialException) as error:
        print(f"Startfahrt beendet: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
