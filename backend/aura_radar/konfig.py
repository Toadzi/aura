"""LD2412: Einstellungen auslesen oder den leeren Raum einmessen.

python -m backend.aura_radar.konfig lesen
python -m backend.aura_radar.konfig einmessen [--vorlauf 30]   # ändert den Sensor

Befehlscodes nach dem ESPHome-Treiber (esphome/components/ld2412/ld2412.cpp).
"""
from __future__ import annotations

import argparse
import json
import sys
import time

KOPF, FUSS = bytes.fromhex("FDFCFBFA"), bytes.fromhex("04030201")
ABFRAGEN = {"version": 0xA0, "aufloesung": 0x11, "basis": 0x12, "korrektur_aktiv": 0x1B,
            "licht": 0x1C, "schwellen_bewegt": 0x13, "schwellen_ruhig": 0x14}


def befehl(uart, code, wert=b"", versuche=3):
    """Sendet einen Befehl und gibt die Nutzdaten der Bestätigung zurück."""
    for _ in range(versuche):
        uart.reset_input_buffer()
        uart.write(KOPF + (2 + len(wert)).to_bytes(2, "little") + bytes([code, 0]) + wert + FUSS)
        puffer, ende = b"", time.monotonic() + 1
        while time.monotonic() < ende:
            puffer += uart.read(uart.in_waiting or 1)
            i = puffer.find(KOPF)
            while i >= 0 and len(puffer) >= i + 6:
                n = int.from_bytes(puffer[i + 4:i + 6], "little")
                r = puffer[i + 6:i + 10 + n]
                if len(r) < n + 4:
                    break
                if n >= 4 and r.endswith(FUSS) and r[0] == code and r[1] == 1:
                    if r[2:4] != b"\0\0":
                        raise RuntimeError(f"Befehl {code:02X} abgelehnt")
                    return r[4:n]
                i = puffer.find(KOPF, i + 4)
    raise RuntimeError(f"Keine Antwort auf Befehl {code:02X}, Leitung zum Sensor-RX prüfen")


def konfiguriere(uart, funktion):
    """Führt funktion im Konfigurationsmodus aus und verlässt ihn immer."""
    try:
        befehl(uart, 0xFF, b"\1\0")
        return funktion()
    finally:
        befehl(uart, 0xFE)


def lesen(uart):
    d = konfiguriere(uart, lambda: {k: befehl(uart, c).hex() for k, c in ABFRAGEN.items()})
    b = bytes.fromhex(d["basis"])
    d["lesbar"] = {"min_gate": b[0], "max_gate": b[1], "timeout_s": b[2] | b[3] << 8,
                   "out_pegel": b[4], "bewegt": list(bytes.fromhex(d["schwellen_bewegt"])),
                   "ruhig": list(bytes.fromhex(d["schwellen_ruhig"]))}
    return d


def einmessen(uart, vorlauf):
    print(f"Raum verlassen, Start in {vorlauf:.0f} s", flush=True)
    time.sleep(vorlauf)
    konfiguriere(uart, lambda: befehl(uart, 0x0B, versuche=1))
    start = time.monotonic()
    while time.monotonic() - start < 300:
        time.sleep(10)
        status = konfiguriere(uart, lambda: befehl(uart, 0x1B))
        print(f"{time.monotonic() - start:4.0f} s  {'läuft' if status[0] else 'fertig'}", flush=True)
        if not status[0]:
            return
    raise RuntimeError("Hintergrundkorrektur nach 300 s nicht beendet")


def main():
    import serial
    p = argparse.ArgumentParser(description="LD2412 auslesen oder leeren Raum einmessen")
    p.add_argument("aktion", choices=("lesen", "einmessen"))
    p.add_argument("--port", default="/dev/ttyAMA0")
    p.add_argument("--vorlauf", type=float, default=30)
    a = p.parse_args()
    try:
        with serial.Serial(a.port, 115200, timeout=0.05, exclusive=True) as uart:
            if a.aktion == "einmessen":
                einmessen(uart, a.vorlauf)
            print(json.dumps(lesen(uart), indent=1))
    except (OSError, RuntimeError, serial.SerialException) as fehler:
        sys.exit(str(fehler))


if __name__ == "__main__":
    main()
