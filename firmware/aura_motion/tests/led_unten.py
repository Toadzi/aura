#!/usr/bin/env python3
"""Hardwaretest LED unten (GPIO21) mit der Firmware AURA Kombitest.

  stufen  Rot, Gruen, Blau, Weiss je Helligkeit 1-2-4-8-16-32/32, danach Weiss 8/32 atmend
  atmen   Rot, Gruen, Blau, Weiss je ca. 9 s atmend (3 Zyklen) bei 16/32

Sendet nur Lichttasten. Motortasten (z, j, k, 1-3) sind gesperrt. Am Ende immer Stopp.
Die Konsole kombitest.py und andere serielle Monitore vorher schliessen.
Protokoll: docs/tests/kombitest_led_2026-12-19.md
"""
import argparse
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import serial  # noqa: E402
from kombitest import find_esp, stop  # noqa: E402

ALLOWED = set(b"surgbwx+-f?")
COLORS = [(b"r", "Rot"), (b"g", "Gruen"), (b"b", "Blau"), (b"w", "Weiss")]


def send(dev, keys, label):
    if not all(k in ALLOWED for k in keys):
        raise ValueError(f"Nicht erlaubte Taste: {keys!r}")
    dev.reset_input_buffer()
    dev.write(keys)
    time.sleep(0.3)
    out = dev.read(dev.in_waiting or 1).decode(errors="replace").strip().splitlines()
    print(f"{time.strftime('%H:%M:%S')}  {label:<20} -> {out[-1] if out else '(keine Antwort)'}",
          flush=True)


def stufen(dev, hold):
    send(dev, b"-----", "Helligkeit 1/32")
    for key, name in COLORS:
        send(dev, key, f"{name} 1/32")
        time.sleep(hold)
        for level in (2, 4, 8, 16, 32):
            send(dev, b"+", f"{name} {level}/32")
            time.sleep(hold)
        send(dev, b"-----", "zurueck auf 1/32")
    send(dev, b"+++", "Weiss 8/32")
    send(dev, b"f", "Weiss atmen 8/32")
    time.sleep(7)
    send(dev, b"f", "Atmen aus")


def atmen(dev, hold):
    send(dev, b"-----++++", "Helligkeit 16/32")
    for key, name in COLORS:
        send(dev, key + b"f", f"{name} atmen")  # Farbwahl beendet Atmen, f startet es neu
        time.sleep(hold)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("modus", choices=["stufen", "atmen"])
    parser.add_argument("--dauer", type=float,
                        help="Sekunden je Stufe bzw. Farbe (Standard 2,5 / 9)")
    args = parser.parse_args()
    hold = args.dauer or (2.5 if args.modus == "stufen" else 9.0)

    with serial.Serial(find_esp(), 115200, timeout=0.6, write_timeout=0.5,
                       exclusive=True) as dev:
        # Direkt nach dem Oeffnen blieb die Stoppbestaetigung einmal aus.
        time.sleep(1.0)
        dev.reset_input_buffer()
        try:
            stop(dev)
            send(dev, b"u", "unten waehlen")
            (stufen if args.modus == "stufen" else atmen)(dev, hold)
        finally:
            stop(dev)
            print(f"{time.strftime('%H:%M:%S')}  Stopp bestaetigt, LEDs aus.")


if __name__ == "__main__":
    main()
