#!/usr/bin/env python3
"""AURA: einfacher serieller Monitor fuer den ESP32.

Befehl eintippen + Enter -> wird an den ESP32 geschickt.
Beenden: q + Enter oder Strg+C.

Aufruf: python3 ~/AURA/tools/aura_monitor.py [/dev/ttyACM0]
"""
import sys
import threading
import time

import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"


def reader(ser, stop):
    while not stop.is_set():
        try:
            data = ser.read(256)
        except serial.SerialException:
            print("\n[Verbindung verloren]")
            stop.set()
            return
        if data:
            sys.stdout.write(data.decode(errors="replace").replace("\r\n", "\n"))
            sys.stdout.flush()


def main():
    ser = serial.Serial()
    ser.port = PORT
    ser.baudrate = 115200
    ser.timeout = 0.1
    ser.dtr = False  # kein Reset / Download-Modus beim Oeffnen
    ser.rts = False
    try:
        ser.open()
    except serial.SerialException as e:
        print(f"Kann {PORT} nicht oeffnen: {e}")
        print("Laeuft noch ein anderer Monitor (z.B. Arduino IDE)? Dann diesen schliessen.")
        return 1

    print(f"Verbunden mit {PORT}. Befehl + Enter, '?' = Hilfe, 'q' = Beenden.\n")
    stop = threading.Event()
    threading.Thread(target=reader, args=(ser, stop), daemon=True).start()
    time.sleep(0.3)
    ser.write(b"?\n")

    try:
        while not stop.is_set():
            line = input()
            if line.strip().lower() == "q":
                break
            ser.write(line.encode() + b"\n")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        stop.set()
        ser.close()
        print("\nMonitor beendet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
