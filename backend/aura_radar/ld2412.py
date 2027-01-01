"""HLK-LD2412(S) am UART des Pi 5 lesen. Es wird nichts an den Sensor gesendet.

Rahmenaufbau nach dem ESPHome-Treiber (esphome/components/ld2412 und ld24xx):
F4 F3 F2 F1 | Länge (2, little-endian) | Typ | AA | Ziel | Bewegung cm (2) |
Energie | Ruhe cm (2) | Energie | ... | 55 | 00 | F8 F7 F6 F5

Aufruf: python -m backend.aura_radar.ld2412 [--port /dev/ttyAMA0] [--sekunden 30]
"""
from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass

KOPF, FUSS = bytes.fromhex("F4F3F2F1"), bytes.fromhex("F8F7F6F5")
MAX_LAENGE = 64
ZIELE = {0: "niemand", 1: "bewegt", 2: "ruhig", 3: "bewegt+ruhig"}


@dataclass(frozen=True)
class Messung:
    ziel: int                 # Bit 0 bewegtes, Bit 1 ruhendes Ziel
    bewegt_cm: int
    bewegt_energie: int
    ruhig_cm: int
    ruhig_energie: int

    @property
    def anwesend(self):
        return self.ziel != 0


class Leser:
    """Sammelt Bytes und liefert vollständige, geprüfte Messungen."""

    def __init__(self):
        self._puffer = bytearray()
        self.verworfen = 0

    def lies(self, daten):
        self._puffer += daten
        messungen = []
        while True:
            i = self._puffer.find(KOPF)
            if i < 0:
                del self._puffer[:-3]     # ein Kopf kann angefangen haben
                return messungen
            del self._puffer[:i]
            if len(self._puffer) < 6:
                return messungen
            laenge = int.from_bytes(self._puffer[4:6], "little")
            ende = 6 + laenge + 4
            if 11 <= laenge <= MAX_LAENGE and len(self._puffer) < ende:
                return messungen
            r = bytes(self._puffer[:ende])
            if (11 <= laenge <= MAX_LAENGE and r.endswith(FUSS) and r[6] in (1, 2)
                    and r[7] == 0xAA and r[-6] == 0x55 and r[8] in ZIELE):
                messungen.append(Messung(r[8], r[9] | r[10] << 8, r[11],
                                         r[12] | r[13] << 8, r[14]))
                del self._puffer[:ende]
            else:
                self.verworfen += 1
                del self._puffer[:4]      # nach dem nächsten Kopf suchen


def main():
    import serial
    p = argparse.ArgumentParser(description="LD2412-Messwerte anzeigen, nur lesen")
    p.add_argument("--port", default="/dev/ttyAMA0")
    p.add_argument("--sekunden", type=float, default=30)
    a = p.parse_args()
    leser, anzahl, bytes_, letzte = Leser(), 0, 0, None
    try:
        with serial.Serial(a.port, 115200, timeout=0.2, exclusive=True) as uart:
            start = angezeigt = time.monotonic()
            while (jetzt := time.monotonic()) - start < a.sekunden:
                daten = uart.read(uart.in_waiting or 1)
                bytes_ += len(daten)
                for m in leser.lies(daten):
                    anzahl += 1
                    if letzte is None or m.ziel != letzte.ziel or jetzt - angezeigt >= 1:
                        print(f"{jetzt - start:6.1f} s  {ZIELE[m.ziel]:13} "
                              f"bewegt {m.bewegt_cm:4} cm ({m.bewegt_energie:3})  "
                              f"ruhig {m.ruhig_cm:4} cm ({m.ruhig_energie:3})", flush=True)
                        letzte, angezeigt = m, jetzt
    except KeyboardInterrupt:
        pass
    except (OSError, serial.SerialException) as fehler:
        sys.exit(f"UART nicht lesbar: {fehler}")
    print(f"{anzahl} Messungen, {leser.verworfen} verworfen, {bytes_} Bytes")
    if not anzahl:
        sys.exit("Keine gültigen Messungen. " + ("Daten kommen an, Baudrate oder Format prüfen."
                 if bytes_ else "Keine Daten, TX-Leitung, Versorgung und UART prüfen."))


if __name__ == "__main__":
    main()
