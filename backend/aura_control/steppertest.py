"""Manueller USB-Prüfstand für die beiden AURA-Achsen (macOS und Linux)."""
import argparse
import curses
import sys

import serial
from serial.tools import list_ports

from .serial_link import AuraLink, ControllerError


NAMES = {"PAN": "Pan · Sockel unten", "TILT": "Tilt · Display oben"}


def choose_port():
    ports = sorted(list_ports.comports())
    for number, port in enumerate(ports, 1):
        print(f"  {number}  {port.device}  {port.description}")
    if not ports:
        print("Kein Port erkannt. USB-Datenkabel am nativen ESP-Anschluss prüfen.")
    while True:
        value = input("USB-Port wählen (Nummer, Gerätepfad oder q): ").strip()
        if value.lower() == "q":
            return None
        if value.startswith("/"):
            return value
        if value.isascii() and value.isdigit() and 1 <= int(value) <= len(ports):
            return ports[int(value) - 1].device


def number_in_range(prompt, low, high):
    while True:
        value = input(prompt).strip()
        if value.lower() == "q":
            return None
        try:
            number = int(value)
            if low <= number <= high:
                return number
        except ValueError:
            pass
        print(f"Bitte eine ganze Zahl von {low} bis {high} eingeben oder q für zurück.")


def configure(link, axis):
    print(f"\n{NAMES[axis]} · Einstellungen am Aufbau abgleichen. q geht zurück.")
    example = "Direktantrieb 1, V11-Riemen 3" if axis == "PAN" else "V11-Riemen 2"
    ratio = number_in_range(f"Motorumdrehungen pro Achsumdrehung ({example}): ", 1, 3)
    if ratio is None:
        return False
    pulses = number_in_range("Impulse pro Motorumdrehung (bei 1,8° und 1/16: 3200): ", 200, 51200)
    if pulses is None:
        return False
    reverse = number_in_range("Richtung (0 = normal, 1 = umgekehrt): ", 0, 1)
    if reverse is None:
        return False
    link.configure_axis(axis, ratio, pulses, bool(reverse))
    return True


def panel(screen, link, axis):
    """One key per action. Each motion targets an absolute angle around manual zero."""
    screen.timeout(150)
    target = 1000 if axis == "PAN" else 500
    return_pending = False
    stopping_at_center = False
    message = "Achse von Hand mittig stellen, dann Z drücken."
    while True:
        status = link.status()[axis.lower()]
        if status["moving"]:
            state = "fährt"
        elif status["armed"]:
            state = "hält Position"
        else:
            state = "aus"
        rows = [f"AURA   {NAMES[axis]}",
                f"Treiber {state}   |   Mitte {'gesetzt' if status['zeroed'] else 'offen'}",
                f"{status['steps']} gezählte Impulse   |   Übersetzung {status['ratio']}:1   |   {status['pulses_per_rev']} Imp./U",
                "", "Z  Hier ist die mechanische Mitte     A  Treiber freigeben",
                f"-/+  Ziel -/+{target / 1000:g}° ab Mitte      0  Zur Mitte fahren",
                "T  Einmal zum Plus-Ziel und zurück, dann aus",
                "", "LEERTASTE oder S  Beide Motoren stoppen     Q  Zur Achswahl",
                "", message]
        screen.erase()
        height, width = screen.getmaxyx()
        for y, row in enumerate(rows[:height]):
            if width > 1:
                screen.addnstr(y, 0, row, width - 1)
        screen.refresh()
        key = screen.getch()
        if key in (ord('q'), ord('Q')):
            link.stop()
            return
        if key in (ord(' '), ord('s'), ord('S')):
            link.stop()
            curses.flushinp()
            return_pending = stopping_at_center = False
            message = "STOP bestätigt. Vor der nächsten Freigabe wieder von Hand mittig stellen."
            continue
        if return_pending or stopping_at_center:
            if not status['moving']:
                if return_pending:
                    link.move(axis, 0)
                    message = "Rückfahrt zur Mitte."
                    return_pending, stopping_at_center = False, True
                else:
                    link.stop()
                    stopping_at_center = False
                    message = "Einzeltest beendet. Beide Treiber aus."
            continue
        if key < 0 or key > 127:
            continue
        action = chr(key).lower()
        if action == 'z' and not status['armed']:
            link.zero(axis)
            message = "Mitte gesetzt. A schaltet den Haltestrom ein."
        elif action == 'a' and status['zeroed'] and not status['armed']:
            link.arm(axis)
            message = "Freigegeben. Fahrziel wählen oder mit Leertaste stoppen."
        elif action in ('+', '-', '0', 't'):
            if not status['armed'] or status['moving']:
                message = "Fahrt erst bei freigegebener, ruhender Achse möglich."
                continue
            if action == 't' and status['steps'] != 0:
                message = "Für den Einzeltest zuerst mit 0 zur Mitte fahren."
                continue
            angle = {'+': target, '-': -target, '0': 0, 't': target}[action]
            if angle and 2 * abs(angle) * status['ratio'] * status['pulses_per_rev'] < 360000:
                message = "Das Testziel ergibt 0 Impulse. Einstellung am Treiber prüfen."
                continue
            link.move(axis, angle)
            message = f"Sollwinkel {angle / 1000:+g}° ab Mitte."
            return_pending = action == 't'
        elif action == 'a' and not status['zeroed']:
            message = "Z bestätigt die von Hand eingestellte Mitte."


def main():
    parser = argparse.ArgumentParser(description="AURA-Stepper einzeln per Tastatur testen")
    parser.add_argument("--port", help="USB-Gerätepfad (sonst Auswahl aus Liste)")
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.exit(1, "Bitte in einem interaktiven Terminal starten.\n")
    try:
        port = args.port or choose_port()
        if not port:
            return 0
        with AuraLink(port) as link:
            print(f"Verbunden mit {link.board}. Beide Treiber aus.")
            configured = set()
            while True:
                choice = input("\n1 Sockel (Pan)   2 Display (Tilt)   Q Beenden > ").strip().lower()
                if choice == 'q':
                    return 0
                if choice not in ('1', '2'):
                    continue
                axis = 'PAN' if choice == '1' else 'TILT'
                reuse = False
                if axis in configured:
                    status = link.status()[axis.lower()]
                    print(f"{NAMES[axis]}: {status['ratio']}:1, {status['pulses_per_rev']} Imp./U, "
                          f"Richtung {'umgekehrt' if status['inverted'] else 'normal'}.")
                    reuse = input("Enter übernimmt, jede andere Eingabe ändert: ").strip() == ""
                if not reuse:
                    if not configure(link, axis):
                        continue
                    configured.add(axis)
                curses.wrapper(panel, link, axis)
    except (EOFError, KeyboardInterrupt):
        return 0
    except (OSError, ControllerError, serial.SerialException, curses.error) as error:
        print(f"Testsitzung beendet: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
