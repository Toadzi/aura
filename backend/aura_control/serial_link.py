"""Bounded request/response transport for AURA firmware protocol 1."""
from __future__ import annotations

import json
import threading
import time
from itertools import count

import serial


class ControllerError(RuntimeError):
    """The controller rejected a command or the transport stopped responding."""


# Bleibt eine Antwort im USB-Treiber des ESP stecken, setzt die nächste Ausgabe sie
# wieder in Gang. Ein PING löst das aus, ohne den eigentlichen Befehl zu wiederholen.
NUDGE_S = 0.12
MOTION = ("ARM", "HOME", "MOVE", "FAST")


class AuraLink:
    def __init__(self, port: str):
        self.port = port
        self._lock = threading.Lock()
        self._ids = count(1)
        self._quit = threading.Event()
        self._worker = None
        self._error = None
        self._device = None
        self._rx = bytearray()
        self._halted = False
        self.nudges = 0      # Zahl der nötigen Anstösse, zur Diagnose

    def __enter__(self):
        if self._device is not None:
            raise ControllerError("An ESP session is already open.")
        self._quit.clear()
        self._error = None
        self._rx.clear()
        try:
            self._device = serial.Serial(self.port, 115200, timeout=0.07,
                                         write_timeout=0.25, exclusive=True)
            until = time.monotonic() + 4
            while True:
                try:
                    self._device.write(b"\n")
                    hello = self._request("HELLO", timeout=0.35)
                    break
                except TimeoutError:
                    if time.monotonic() >= until:
                        raise ControllerError("No protocol reply from the ESP.") from None
            if hello.get("protocol") != 1:
                raise ControllerError(f"Unsupported ESP protocol: {hello.get('protocol')}")
            self.board = hello["board"]
            self._worker = threading.Thread(target=self._keep_alive, daemon=True)
            self._worker.start()
            return self
        except BaseException:
            if self._device is not None:
                self._device.close()
                self._device = None
            raise

    def __exit__(self, *_):
        self._quit.set()
        if self._worker:
            self._worker.join()
        try:
            self._request("STOP")
        except (serial.SerialException, TimeoutError, ControllerError):
            pass  # The ESP independently expires the session.
        finally:
            self._device.close()
            self._device = None
            self._worker = None

    def _request(self, *parts, timeout=0.45):
        with self._lock:
            if self._device is None:
                raise ControllerError("Open an ESP session first.")
            # Unter demselben Lock wie das Senden: Nach halt() folgt kein Fahrbefehl mehr auf STOP.
            if self._halted and parts[0] in MOTION:
                raise ControllerError("motion_halted")
            request_id = next(self._ids)
            wire = " ".join((str(request_id), *(str(part) for part in parts)))
            sent = (wire + "\n").encode("ascii")
            if self._device.write(sent) != len(sent):
                raise ControllerError("Incomplete write to the ESP.")
            now = time.monotonic()
            until, nudge = now + timeout, now + NUDGE_S
            while (now := time.monotonic()) < until:
                if now >= nudge and parts[0] != "HELLO":
                    self._device.write(f"{next(self._ids)} PING\n".encode("ascii"))
                    self.nudges += 1
                    nudge = now + NUDGE_S
                if b"\n" not in self._rx:
                    self._rx.extend(self._device.read_until(b"\n", 512))
                if b"\n" not in self._rx:
                    if len(self._rx) > 1024:
                        self._rx.clear()
                    continue
                line, rest = self._rx.split(b"\n", 1)
                self._rx[:] = rest
                try:
                    response = json.loads(line)
                except (UnicodeDecodeError, ValueError):
                    continue
                if not isinstance(response, dict) or response.get("id") != request_id:
                    continue
                if response.get("ok") is not True:
                    raise ControllerError(response.get("error", "unknown error"))
                return response
            raise TimeoutError(f"No reply to {parts[0]}.")

    def _keep_alive(self):
        while not self._quit.wait(0.25):
            try:
                self._request("PING")
            except (serial.SerialException, TimeoutError, ControllerError) as error:
                self._error = error
                self._quit.set()

    def _send(self, *parts):
        if self._error is not None:
            raise ControllerError("ESP link expired. Open a new session and re-zero.") from self._error
        return self._request(*parts)

    @staticmethod
    def _choice(value, choices):
        if value not in choices:
            raise ValueError(f"Expected one of {', '.join(choices)}.")
        return value

    def status(self):
        return self._send("STATUS")

    def stop(self):
        # A STOP is attempted even after a keepalive error.
        return self._request("STOP")

    def halt(self):
        """STOP senden und weitere Fahrbefehle ablehnen, bis resume() aufgerufen wird.

        Antwortet der ESP nicht, sperrt er ohne PING nach 1,2 s selbst: Die Sitzung wird beendet.
        """
        self._halted = True
        for _ in range(3):
            try:
                return self._request("STOP")
            except (serial.SerialException, TimeoutError) as error:
                last = error
        self._error = last
        self._quit.set()
        raise ControllerError("STOP not confirmed, session closed.") from last

    def resume(self):
        self._halted = False

    def zero(self, axis):
        return self._send("ZERO", self._choice(axis, ("PAN", "TILT")))

    def configure_axis(self, axis, ratio, pulses_per_rev, inverted=False):
        if type(ratio) is not int or not 1 <= ratio <= 3:
            raise ValueError("Gear ratio must be 1, 2 or 3.")
        if type(pulses_per_rev) is not int or not 200 <= pulses_per_rev <= 51200:
            raise ValueError("Pulses per motor revolution must be between 200 and 51200.")
        if type(inverted) is not bool:
            raise ValueError("Inverted must be a boolean.")
        return self._send("AXIS_CFG", self._choice(axis, ("PAN", "TILT")), ratio, pulses_per_rev, int(inverted))

    def arm(self, axis):
        return self._send("ARM", self._choice(axis, ("PAN", "TILT")))

    def home_tilt(self):
        """Kopf vom vorderen Anschlag 25° in die Mitte heben, siehe startfahrt.py."""
        return self._send("HOME", "TILT")

    def move(self, axis, mdeg):
        axis = self._choice(axis, ("PAN", "TILT"))
        limit = 35000 if axis == "PAN" else 10000
        if type(mdeg) is not int or abs(mdeg) > limit:
            raise ValueError(f"{axis} target must be within ±{limit} millidegrees.")
        return self._send("MOVE", axis, mdeg)

    def move_fast(self, mdeg):
        """Schneller Schwung unten (600 Hz), Start und Ziel innerhalb von ±10°."""
        if type(mdeg) is not int or abs(mdeg) > 10000:
            raise ValueError("Fast PAN target must be within ±10000 millidegrees.")
        return self._send("FAST", "PAN", mdeg)

    def configure_led(self, ring, count, order):
        if type(count) is not int or not 1 <= count <= 128:
            raise ValueError("Pixel count must be between 1 and 128.")
        return self._send("LED_CFG", self._choice(ring, ("LOWER", "UPPER")), count,
                          self._choice(order, ("RGB", "GRB", "GRBW")))

    def set_light(self, ring, *components):
        if len(components) not in (3, 4) or any(type(c) is not int or not 0 <= c <= 64 for c in components):
            raise ValueError("Use three or four components between 0 and 64.")
        return self._send("LED", self._choice(ring, ("LOWER", "UPPER")), *components)
