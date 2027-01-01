# AURA auf dem Raspberry Pi 5

Auf dem Raspberry Pi 5 liegt das Projekt unter `~/AURA`. Auf dem ESP32-C6 läuft seit dem 22.12.2026 die [Protokoll-Firmware für das Pi-Backend](#pi-firmware-für-licht-und-achsen-aus-dem-backend). Im Alltag reicht das [Webinterface](../backend/README.md#webinterface): `http://<hostname>.local:8080`. Es startet mit dem Pi. Die Konsole im nächsten Abschnitt dient der Fehlersuche und braucht den Kombitest, vorher also `./kombitest.py --flash` ausführen.

## Webinterface und andere Programme

Das Webinterface belegt das Radar und zeitweise den ESP. Vor Kombitest, Firmware-Upload oder den Einzelprogrammen aus `backend/` im Webinterface die Motoren ausschalten und den Dienst anhalten, danach wieder starten:

```sh
systemctl --user stop aura-web
systemctl --user start aura-web
systemctl --user status aura-web
```

## Konsole öffnen

Den C6 über seinen nativen USB-Anschluss mit einem Datenkabel am Raspberry Pi 5 anschließen. Andere serielle Monitore für diesen ESP schließen. Im Terminal auf dem Raspberry Pi 5 ausführen.

```sh
cd ~/AURA
./kombitest.py
```

Der Starter prüft die Gerätekennung 303A:1001 und die Seriennummer des AURA-C6. Er öffnet nur den passenden Anschluss, fordert die Kennung **AURA Kombitest** an und wartet auf die Stoppbestätigung. Bei fehlender Übereinstimmung bricht er ab. Mit `python3 -m serial.tools.list_ports -v` lassen sich die USB-Geräte auflisten. Bei einem Ersatzboard die Seriennummer in `kombitest.py` erst nach Überprüfung anpassen.

| Tasten nacheinander | Funktion |
|---|---|
| `?` | Tastenhilfe |
| `u` → `r` | Unten GPIO21, zunächst ein rotes Pixel |
| `o` → `b` | Oben GPIO22, zunächst ein blaues Pixel |
| `u` oder `o` → `n` → Pixelzahl → Enter | Länge des gewählten Streifens festlegen, dann eine Farbe wählen |
| `s` oder Leertaste | Beide Motoren und LEDs stoppen |
| Strg+X | Stopp senden und Konsole schließen |

Vor der ersten Bewegung die [Messanleitung](tests/stepper_platine_messen.md) und den Abschnitt [Kombitest am montierten Aufbau](../firmware/aura_motion/README.md#kombitest-am-montierten-aufbau) lesen. Dort stehen die kleinen Fahrprofile für die 20/60-Untersetzung unten und die obere Motorwelle. Die älteren Freiwellenprofile sind für den montierten Aufbau ungeeignet. Die serielle Verbindung ersetzt keinen physischen Not-Aus.

## ESP32-C6 vom Pi aus programmieren

Arduino CLI, ESP32-Core, Python 3 und pySerial sind auf dem Raspberry Pi 5 vorhanden. Falls Arduino CLI in einer SSH-Sitzung nicht gefunden wird, zuerst `export PATH="$HOME/.local/bin:$PATH"` ausführen. Nur kompilieren, ohne den USB-Port zu öffnen, geht so.

```sh
cd ~/AURA
./kombitest.py --build
```

Für einen neuen Upload zuerst die Konsole schließen. Die 12-V-Motorversorgung und weitere externe Spannungsquellen vom Aufbau trennen. Der ESP soll allein über USB versorgt sein. Der folgende Aufruf ersetzt die bisherige Firmware erst nach Eingabe von `FLASH` und Enter.

```sh
cd ~/AURA
./kombitest.py --flash
```

Der Starter kompiliert `firmware/aura_motion` mit `-DAURA_COMBINED_TEST` für den C6 mit 4 MB, DIO und USB-CDC. Er lädt den Sketch über Arduino CLI hoch und prüft nach dem Neustart die Kennung und den Stopp. Falls das USB-Gerät nach dem Neustart noch fehlt, kurz warten und die Konsole ohne `--flash` öffnen. Die Dateien in `build/kombitest` werden beim Kompilieren neu erzeugt.

### Pi-Firmware für Licht und Achsen aus dem Backend

`backend/` und die [Kopplung von Augen und LED-Streifen](../backend/README.md#licht-passend-zu-den-emotionen) brauchen die Protokoll-Firmware. Sie ist derselbe Sketch ohne Kombitest-Schalter. Vor dem Upload gelten die gleichen Bedingungen wie oben: Konsole geschlossen, 12 V getrennt, ESP allein am USB.

```sh
./kombitest.py --build-pi    # nur kompilieren
./kombitest.py --flash-pi    # nach Eingabe von FLASH installieren
```

Solange diese Firmware installiert ist, funktionieren die Kombitest-Konsole und `led_unten.py` nicht. Zurück zum Kombitest geht es mit `./kombitest.py --flash`.

## Tests ohne angeschlossene Hardware

```sh
cd ~/AURA
./firmware/aura_motion/tests/simulate.sh
```

Die Tests prüfen in Simulation die Schrittfolgen, die LED-Ausgaben, den Stopp, die Auswahl des USB-Geräts und die Konsolenbedienung. Die USB-Tests verwenden virtuelle Terminals. Sie bewegen keine echte Achse.

## Weitere Unterlagen

- [Projektübersicht](../README.md) und [3D-Dateien V12.4 W](../3d-dateien/README.md).
- [Verdrahtung](../elektronik/schaltplaene/aura_esp_verdrahtung.md). Den tatsächlichen Platinenaufdruck beachten, da das ältere MuseLab-Layout abweichen kann.
- [Pi-Backend](../backend/README.md). Dieser Client benötigt die separate Protokoll-Firmware ohne Kombitest-Schalter. Nur den oben beschriebenen Konsolenstarter mit dem Kombitest verwenden.
- [Früherer Einzelmotortest](../firmware/einzeltests/nema17_c6_test/README.md) für freie Wellen. Der separate Sketch `firmware/einzeltests/nema17_einzeltest` ist für den ESP32-S3.
- [Kombitest.command](../firmware/aura_motion/Kombitest.command) gehört zum Mac.

## Prüfergebnis auf dem Raspberry Pi 5

Der Kombitest ließ sich auf dem Raspberry Pi 5 mit Arduino CLI 1.6.0 und Arduino-ESP32 4.0.0 kompilieren. Die vorherige Mac-Version wurde mit Arduino-ESP32 3.3.13 gebaut. Die Simulationen und die Konsolenprüfung mit virtuellen Anschlüssen waren erfolgreich. Der angeschlossene AURA-ESP hat über `/dev/ttyACM0` die Kombitest-Kennung, den Stopp und die Hilfe bestätigt. Die Portnummer kann sich ändern. Seitdem wurde mehrfach vom Pi aus aufgespielt. LEDs und beide Motoren laufen am Aufbau, die Ergebnisse stehen in den [Testprotokollen](tests/).
