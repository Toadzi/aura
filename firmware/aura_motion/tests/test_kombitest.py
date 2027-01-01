"""Launcher tests using only synthetic device lists and pseudo-terminals."""
import os
import pty
import select
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import kombitest as app


class LauncherTest(unittest.TestCase):
    def test_device_selection(self):
        stick = SimpleNamespace(vid=0x1A86, pid=0x55D4, device="/dev/ttyACM0")
        esp = SimpleNamespace(vid=0x303A, pid=0x1001, device="/dev/ttyACM1",
                              serial_number="54:32:04:3E:23:88")
        other = SimpleNamespace(vid=esp.vid, pid=esp.pid, device="/dev/ttyACM2",
                                serial_number="other")
        with patch.object(app.list_ports, "comports") as ports:
            ports.return_value = [stick, other]
            with self.assertRaises(SystemExit):
                app.find_esp()
            ports.return_value = [stick, other, esp]
            self.assertEqual(app.find_esp(), esp.device)

    def test_flash_gate(self):
        with patch.object(app, "find_esp", return_value="/dev/fake"), \
                patch("builtins.input", return_value=""), patch("subprocess.run") as run:
            for pi in (False, True):
                with self.assertRaises(SystemExit):
                    app.flash(pi)
            run.assert_not_called()

    def test_firmware_variants(self):
        for pi, ordner in ((False, app.BUILD), (True, app.BUILD_PI)):
            with patch("subprocess.run") as run, patch("pathlib.Path.mkdir"):
                app.build(pi)
            befehl = run.call_args.args[0]
            self.assertIn(str(ordner), befehl)
            self.assertEqual(any("AURA_COMBINED_TEST" in teil for teil in befehl), not pi)

    def test_terminal(self):
        device, slave = pty.openpty()
        keys, keyboard = pty.openpty()
        for fd in (device, slave, keys, keyboard):
            self.addCleanup(os.close, fd)
        proc = subprocess.Popen([sys.executable, "-c",
                                 "import kombitest,sys; kombitest.console(sys.argv[1])",
                                 os.ttyname(slave)], stdin=keyboard, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)

        def expect(key, reply=b""):
            self.assertTrue(select.select([device], [], [], 3)[0])
            self.assertEqual(os.read(device, 1), key)
            if reply:
                os.write(device, reply + b"\n")

        expect(b"?", b"AURA Kombitest")
        expect(b"s", app.STOP)
        expect(b"?", b"AURA Kombitest")
        os.write(keys, b"ur\x18")
        expect(b"u")
        expect(b"r")
        expect(b"s", app.STOP)
        result = proc.communicate(timeout=3)[0]
        self.assertEqual(proc.returncode, 0, result)
        self.assertIn(b"Konsole geschlossen", result)
