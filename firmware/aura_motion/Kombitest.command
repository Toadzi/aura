#!/bin/zsh
set -eu
cd "${0:A:h}/../.."
python=.venv-aura/bin/python
cli="/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli"
board='esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=4M,FlashMode=dio'

find_port() {
  "$python" - <<'PY'
from serial.tools import list_ports
import sys
ports = [p.device for p in list_ports.comports()
         if (p.vid, p.pid) == (0x303a, 0x1001) and p.device.startswith('/dev/cu.')]
if len(ports) != 1:
    sys.exit("Bitte genau einen ESP per nativem USB anschließen.")
print(ports[0])
PY
}

port=$(find_port)
echo "AURA · Kombitest am ESP ($port)"
echo "Enter = Kombitest installieren und Konsole öffnen"
echo "k = vorhandenen Kombitest öffnen      q = beenden"
echo "Vor der Installation 12-V-Motorversorgung ausschalten. USB bleibt verbunden."
read -r 'choice?Auswahl > '
case "$choice" in
  '') 
    build_dir=$(mktemp -d /tmp/aura-kombitest.XXXXXX)
    trap 'rm -rf -- "$build_dir"' EXIT
    "$cli" compile --fqbn "$board" --build-property compiler.cpp.extra_flags=-DAURA_COMBINED_TEST \
      --output-dir "$build_dir" firmware/aura_motion
    "$cli" upload --fqbn "$board" --port "$port" --input-dir "$build_dir" firmware/aura_motion
    sleep 2
    port=$(find_port)
    ;;
  k|K) ;;
  *) exit 0 ;;
esac

"$python" - "$port" <<'PY'
import serial
import sys
import time

with serial.Serial(sys.argv[1], 115200, timeout=.2, write_timeout=.5, exclusive=True) as device:
    for attempt in range(3):
        device.write(b'?')
        reply = device.read_until(b'AURA Kombitest', 1024)
        if b'AURA Kombitest' in reply:
            break
        time.sleep(.5)
    else:
        sys.exit("Kombitest nicht erkannt. Bitte den Starter erneut öffnen und installieren.")
    device.write(b's')
    if b'Stopp: beide Treiber aus.' not in device.read_until(b'Stopp: beide Treiber aus.', 2048):
        sys.exit("Stopp nicht bestätigt. USB-Verbindung prüfen.")
PY
echo "Kombitest erkannt. ? für Hilfe, s für Stopp, Ctrl+X zum Schließen."
echo "LED zuerst: u r (unten rot), o b (oben blau). Tasten einzeln ohne Leerzeichen drücken."
"$python" -m serial.tools.miniterm --exit-char 24 "$port" 115200
