#!/usr/bin/env python3
"""Bedienung des AURA-Kombitests unter Linux. Ohne Option kein Flashen."""
import argparse
import os
from pathlib import Path
import select
import subprocess
import sys
import termios
import time
import tty

import serial
from serial.tools import list_ports

ROOT = Path(__file__).resolve().parent
SKETCH = ROOT / "firmware/aura_motion"
BUILD = ROOT / "build/kombitest"
BUILD_PI = ROOT / "build/pi"  # Protokoll-Firmware für backend/
BOARD = "esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=4M,FlashMode=dio"
USB_SERIAL = "5432043e2388"  # AURA ESP32-C6, native USB
STOP = b"Stopp: beide Treiber aus."


def find_esp():
    devices = [p.device for p in list_ports.comports()
               if (p.vid, p.pid) == (0x303A, 0x1001)
               and (p.serial_number or "").lower().replace(":", "").replace("-", "") == USB_SERIAL]
    if len(devices) != 1:
        raise SystemExit("AURA-ESP nicht eindeutig gefunden. USB-Datenkabel und Seriennummer "
                         "mit python3 -m serial.tools.list_ports -v prüfen. Kein Port geöffnet.")
    return devices[0]


def build(pi=False):
    ziel = BUILD_PI if pi else BUILD
    ziel.mkdir(parents=True, exist_ok=True)
    schalter = [] if pi else ["--build-property",
                              "compiler.cpp.extra_flags=-DAURA_COMBINED_TEST"]
    subprocess.run(["arduino-cli", "compile", "-j", "2", "--fqbn", BOARD, *schalter,
                    "--output-dir", str(ziel), str(SKETCH)], check=True)


def flash(pi=False):
    port = find_esp()
    print(f"Ziel {port} · AURA ESP32-C6 · Die bisherige Firmware wird ersetzt durch: "
          + ("Protokoll-Firmware für den Pi." if pi else "Kombitest."))
    if input("12 V getrennt, ESP allein am USB? Zum Hochladen FLASH eingeben > ") != "FLASH":
        raise SystemExit("Abgebrochen. Kein Upload.")
    build(pi)
    if find_esp() != port:
        raise SystemExit("USB-Anschluss hat sich geändert. Kein Upload.")
    subprocess.run(["arduino-cli", "upload", "--fqbn", BOARD, "--port", port,
                    "--input-dir", str(BUILD_PI if pi else BUILD), str(SKETCH)], check=True)
    time.sleep(2)


def check_pi():
    from backend.aura_control.serial_link import AuraLink, ControllerError
    try:
        with AuraLink(find_esp()) as link:
            status = link.status()
    except ControllerError as error:
        raise SystemExit(f"Protokoll-Firmware antwortet nicht: {error}")
    print(f"Protokoll {status['protocol']} · {status['board']} · Achsen "
          + ("FREIGEGEBEN" if status["pan"]["armed"] or status["tilt"]["armed"] else "aus"))


def stop(device):
    device.write(b"s")
    if STOP not in device.read_until(STOP, 4096):
        raise SystemExit("Stopp nicht bestätigt. Motorversorgung prüfen und abschalten.")


def console(port):
    if not sys.stdin.isatty():
        raise SystemExit("Bitte in einem interaktiven Terminal starten.")
    with serial.Serial(port, 115200, timeout=0.6, write_timeout=0.5, exclusive=True) as device:
        for _ in range(4):
            device.write(b"?")
            if b"AURA Kombitest" in device.read_until(b"AURA Kombitest", 2048):
                break
        else:
            raise SystemExit("Keine Kombitest-Kennung. Bedienung gesperrt.")
        stop(device)
        print(f"AURA Kombitest · {port} · Stopp bestätigt.\n"
              "? Hilfe | u unten | o oben | s Stopp | Strg+X beenden")
        fd = sys.stdin.fileno()
        original = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            device.write(b"?")
            while True:
                ready, _, _ = select.select([fd, device], [], [])
                if fd in ready:
                    key = os.read(fd, 1)
                    if key in (b"", b"\x18", b"\x04"):
                        break
                    if key in b"?uorgbwcnfx+-0123456789zjksS \r\n":
                        device.write(key)
                if device in ready:
                    sys.stdout.buffer.write(device.read(device.in_waiting or 1))
                    sys.stdout.buffer.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, original)
            stop(device)
            print("\nStopp bestätigt. Konsole geschlossen.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true", help="nur kompilieren, kein USB-Zugriff")
    mode.add_argument("--flash", action="store_true", help="nach Bestätigung kompilieren und installieren")
    mode.add_argument("--build-pi", action="store_true", help="Protokoll-Firmware nur kompilieren")
    mode.add_argument("--flash-pi", action="store_true",
                      help="nach Bestätigung die Protokoll-Firmware für das Pi-Backend installieren")
    args = parser.parse_args()
    if args.build or args.build_pi:
        build(pi=args.build_pi)
        return
    if args.flash_pi:
        flash(pi=True)
        check_pi()
        return
    if args.flash:
        flash()
    console(find_esp())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, serial.SerialException, subprocess.CalledProcessError) as error:
        sys.exit(f"Fehler: {error}")
