import argparse
import json
import shlex

import serial

from .serial_link import AuraLink, ControllerError


def main():
    parser = argparse.ArgumentParser(description="AURA: local USB controller session")
    parser.add_argument("--port", required=True, help="ESP USB device, preferably /dev/serial/by-id/…")
    args = parser.parse_args()
    try:
        with AuraLink(args.port) as link:
            print(f"AURA {link.board}. Axes disabled.")
            print("STATUS | STOP | ZERO PAN/TILT | ARM PAN/TILT | MOVE PAN/TILT <millidegrees>")
            print("AXIS_CFG PAN/TILT <ratio> <pulses per motor revolution> <direction: 0 or 1>")
            print("LED_CFG LOWER/UPPER <count> GRB/RGB/GRBW | LED LOWER/UPPER <R G B [W]> | QUIT")
            while True:
                try:
                    command = shlex.split(input("aura> ").upper())
                    if not command:
                        continue
                    op, *values = command
                    if op == "QUIT" and not values:
                        return 0
                    if op == "STATUS" and not values:
                        result = link.status()
                    elif op == "STOP" and not values:
                        result = link.stop()
                    elif op in ("ARM", "ZERO") and len(values) == 1:
                        result = (link.arm if op == "ARM" else link.zero)(values[0])
                    elif op == "AXIS_CFG" and len(values) == 4 and values[3] in ("0", "1"):
                        result = link.configure_axis(values[0], int(values[1]), int(values[2]), values[3] == "1")
                    elif op == "MOVE" and len(values) == 2:
                        result = link.move(values[0], int(values[1]))
                    elif op == "LED_CFG" and len(values) == 3:
                        result = link.configure_led(values[0], int(values[1]), values[2])
                    elif op == "LED" and len(values) in (4, 5):
                        result = link.set_light(values[0], *(int(v) for v in values[1:]))
                    else:
                        print("Unknown command or invalid arguments.")
                        continue
                    print(json.dumps(result, ensure_ascii=False))
                except (ValueError, ControllerError) as error:
                    print(error)
    except (KeyboardInterrupt, EOFError):
        return 0
    except (ControllerError, serial.SerialException, TimeoutError) as error:
        print(f"AURA USB: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
