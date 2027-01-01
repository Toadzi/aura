"""Integration test over a POSIX pseudo-terminal, using the actual host sketch."""
import os
import pty
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import Mock, patch

import serial

from backend.aura_control.serial_link import AuraLink, ControllerError
from backend.aura_control.steppertest import panel
from backend.aura_control.tastertest import beobachten


class PiLinkTest(unittest.TestCase):
    def setUp(self):
        master, slave = pty.openpty()
        self.slave = slave
        self.addCleanup(os.close, slave)
        self.port = os.ttyname(slave)
        self.host = subprocess.Popen([os.environ["AURA_HOST_SKETCH"], "--stdio"],
                                     stdin=master, stdout=master)
        self.addCleanup(self._close_host)
        os.close(master)

    def _close_host(self):
        self.host.terminate()
        self.host.wait(timeout=2)

    def test_move_light_and_stop(self):
        with AuraLink(self.port) as link:
            self.assertEqual(link.board, "muse_c6")
            with self.assertRaisesRegex(ControllerError, "axis_disarmed"):
                link.move("PAN", 10)
            link.configure_led("LOWER", 2, "GRB")
            link.configure_led("UPPER", 3, "GRBW")
            link.set_light("LOWER", 12, 4, 0)
            link.set_light("UPPER", 0, 0, 0, 8)
            link.configure_axis("PAN", 3, 3200)
            link.configure_axis("TILT", 2, 3200)
            for axis, target in (("PAN", 2400), ("TILT", -1000)):
                link.zero(axis)
                link.arm(axis)
                link.move(axis, target)
            time.sleep(1.7)
            data = link.status()
            self.assertEqual(data["pan"]["steps"], 64)
            self.assertEqual(data["tilt"]["steps"], -18)
            self.assertFalse(data["pan"]["moving"])
            self.assertEqual(data["upper_pixels"], 3)
            link.stop()
            self.assertFalse(link.status()["pan"]["zeroed"])

    def test_switch_status_without_motion(self):
        zeilen = []
        with AuraLink(self.port) as link:
            self.assertEqual(beobachten(link, .1, zeilen.append), (0, 0))
            self.assertFalse(link.status()["tilt"]["armed"])
        self.assertEqual(zeilen[0], "Start: losgelassen")

    def test_stuck_reply_is_released_without_repeating_the_command(self):
        """Der ESP hält Antworten zurück, bis die nächste Zeile eintrifft."""
        master, slave = pty.openpty()
        self.addCleanup(os.close, slave)
        lines = []

        def esp():
            held, buffer = b"", b""
            while True:
                try:
                    buffer += os.read(master, 256)
                except OSError:
                    return
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line:
                        continue
                    lines.append(line.decode())
                    number, command = line.decode().split(" ", 1)
                    reply = f'{{"id":{number},"ok":true,"protocol":1,"board":"x"}}\n'.encode()
                    if command.startswith("MOVE"):
                        held = reply[20:]
                        os.write(master, reply[:20])
                    else:
                        os.write(master, held + reply)
                        held = b""

        threading.Thread(target=esp, daemon=True).start()
        with AuraLink(os.ttyname(slave)) as link:
            self.assertTrue(link.move("TILT", 1000)["ok"])
            self.assertEqual(link.nudges, 1)
            self.assertTrue(link.status()["ok"])
        self.assertEqual(sum("MOVE" in line for line in lines), 1)

    def test_esp_watchdog_without_pi_keepalive(self):
        with serial.Serial(self.port, 115200, timeout=.5, write_timeout=.2) as port:
            for i, command in enumerate(("HELLO", "AXIS_CFG PAN 3 3200 0", "ZERO PAN", "ARM PAN", "MOVE PAN 35000"), 1):
                port.write(f"{i} {command}\n".encode())
                self.assertIn(b'"ok":true', port.readline())
            time.sleep(1.5)
            port.write(b"6 STATUS\n")
            self.assertIn(b"hello_required", port.readline())

    def test_reenter_link_restarts_keepalive(self):
        link = AuraLink(self.port)
        with link:
            self.assertEqual(link.status()["protocol"], 1)
        with link:
            time.sleep(1.35)
            self.assertFalse(link.status()["pan"]["armed"])

    def test_keyboard_round_trip_and_stop(self):
        screen = Mock()
        screen.getmaxyx.return_value = (24, 90)
        with AuraLink(self.port) as link, patch("curses.flushinp"):
            for axis, keys, targets in (
                ("PAN", "tazat", [1000, 0]),
                ("TILT", "zats", [500]),
            ):
                link.configure_axis(axis, 2, 3200)
                presses = iter(map(ord, keys))
                deadline = time.monotonic() + 3

                def key():
                    try:
                        return next(presses)
                    except StopIteration:
                        self.assertLess(time.monotonic(), deadline)
                        if not link.status()[axis.lower()]["armed"]:
                            return ord("q")
                        time.sleep(.025)
                        return -1

                screen.getch.side_effect = key
                with patch.object(link, "move", wraps=link.move) as move:
                    panel(screen, link, axis)
                    self.assertEqual([call.args for call in move.call_args_list],
                                     [(axis, target) for target in targets])
                state = link.status()[axis.lower()]
                self.assertFalse(state["armed"] or state["zeroed"])
                if axis == "PAN":
                    self.assertEqual(state["steps"], 0)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
