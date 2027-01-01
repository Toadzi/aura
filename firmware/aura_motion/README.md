# AURA · Zwei Stepper und zwei Lichtringe

Integrierter Sketch für zwei STEP/DIR/EN-Treiber und die USB-Verbindung zum Raspberry Pi 5. Der bisherige C6-Einzeltest bleibt als eigener Sketch verfügbar.

[MuseLab-Schaltplan und Verbindungsliste für beide Motoren, die zwei Lichtringe und den Pi 5](../../elektronik/schaltplaene/aura_esp_verdrahtung.md)

## Kombitest am montierten Aufbau

[**Kombitest.command**](Kombitest.command) startet auf dem Projekt-Mac die Installation und die serielle Konsole. USB am ESP anschließen, 12-V-Motorversorgung ausschalten und den bisherigen seriellen Monitor schließen. Im Starter installiert Enter den Kombitest. Bei weiteren Starts öffnet `k` die Konsole. Der Starter prüft die Kennung und sendet Stopp. Er benötigt die vorhandene Python-Umgebung mit pySerial und das Arduino-CLI der Arduino IDE. Der Build-Schalter lautet `--build-property compiler.cpp.extra_flags=-DAURA_COMBINED_TEST`.

Die folgenden Tasten gelten nur bei der Kennung **AURA Kombitest**. Der Test startet ohne Fahrbefehl. Die Tasten wirken einzeln. Nur die Pixelzahl wird mit Enter abgeschlossen. Leertaste und `s` stoppen beide Motoren, löschen die Auswahl und schalten beide angesteuerten Streifen aus.

### Licht testen

Für adressierbare 800-kHz-DIN-Streifen. Versorgungsspannung, DIN-Richtung, gemeinsamen Masseanschluss und geeigneten Signalpegel am tatsächlichen Band prüfen. Bei einem 5-V-Band gilt der [Anschlussplan mit Pegelwandler](../../elektronik/schaltplaene/aura_esp_verdrahtung.md). Der Controller erkennt Typ und Länge nicht automatisch.

| Eingabe | Funktion |
|---|---|
| `u` oder `o` | Unten (GPIO21) oder oben (GPIO22) auswählen. Die Auswahl gilt für Motor und Licht. |
| `r`, `g`, `b`, `w` | Rot, Grün, Blau oder Weiß am gewählten Streifen. Start unten mit 23, oben mit 16 Pixeln (beide am Aufbau ermittelt), jeweils GRB, Kanalwert 4 von 255. |
| `c` | Farbreihenfolge GRB → RGB → GRBW → GRB wechseln. Der gewählte Streifen geht dabei aus. |
| `n` + Anzahl + Enter | 1 bis 128 Pixel am gewählten Streifen einstellen. Beispiel `n24` und Enter für 24 Pixel. Danach Farbe wählen. |
| `+`, `-` | Kanalwert verdoppeln oder halbieren, begrenzt auf 1 bis 32 von 255. |
| `f` | Sanftes Auf- und Abblenden der aktuellen Farbe umschalten. Startet aus dem Aus-Zustand weiß. |
| `x` | Nur das gewählte Licht ausschalten. |
| `?` | Tastenhilfe und Impulszahlen anzeigen. |

Zum ersten Lichttest `u` → `r`, dann `o` → `b` drücken. Die Streifen behalten ihre individuellen Einstellungen bis zum Neustart. Nach dem Wechsel der Farbreihenfolge die drei Grundfarben einzeln prüfen. Während einer Fahrt pausiert die Animation, damit die LED-Ausgabe den Schritttakt nicht unterbricht.

**Skript für den unteren Streifen:** [`tests/led_unten.py`](tests/led_unten.py) arbeitet die Tasten automatisch ab, vorher die Konsole schließen. `./firmware/aura_motion/tests/led_unten.py stufen` zeigt Rot, Grün, Blau und Weiß je mit Kanalwert 1 bis 32. `… atmen` lässt jede Farbe bei 16 atmen. Das Skript sendet nur Lichttasten, Motortasten sind gesperrt. Am Ende sendet es immer den Stopp. Ergebnisse stehen in [docs/tests/kombitest_led_2026-12-19.md](../../docs/tests/kombitest_led_2026-12-19.md). Es läuft nur am echten ESP und gehört nicht zu `simulate.sh`.

### Motoren testen

Vor dem ersten Motorlauf beide EN-Pegel im Stoppzustand, die Zuordnung des oberen Elkos, die Stromgrenzen und die Mikroschritte prüfen. Mechanik von Hand mittig ausrichten, Kabel und Fahrweg freihalten. Erst mit Profil 1 testen. Die Tastenfolge `u` → `1` → `z` → `j` bestätigt mit `z` die manuelle Mitte und fährt den Sockel mit `j` einmal hin und zurück. Für den oberen Motor mit `o` beginnen. `k` kehrt die Startrichtung um. Nach einer Fahrt schalten beide Treiber ab, die gewählte Beleuchtung bleibt aktiv. Vor jeder neuen Fahrt erneut auswählen und die Mitte bestätigen.

| Profil | Sockel mit 20/60 | Obere Motorwelle |
|---|---|---|
| `1` (Vorauswahl) | 26 Impulse ≈ 0,98° | 4 Impulse ≈ 0,45° |
| `2` | 80 Impulse = 3° | 8 Impulse = 0,90° |
| `3` | 133 Impulse ≈ 4,99° | 16 Impulse = 1,80° |

Die Werte gelten je Teilfahrt bei 3200 Impulsen pro Motorumdrehung (1,8° Vollschritt und 1/16-Mikroschritte). Der tatsächliche obere Abtriebswinkel hängt von der dortigen Mechanik ab. Die Firmware zählt Impulse ohne Positionssensor. Stopp bricht ohne Rückfahrt ab. Bei USB-Verlust kann die laufende Einzelfahrt noch abschließen. Vor Ctrl+X immer `s` drücken.

## Früherer Zweimotor-Test nur für freie Wellen

<a id="zweimotor-test-mit-der-seriellen-konsole"></a>


Der MuseLab-C6 hat einen eigenen Prüfmodus für zwei fest verkabelte S2209. Der Schalter beim Kompilieren wählt die Einzeltasten-Bedienung. Ohne Schalter baut derselbe Sketch das USB-Protokoll für das Pi-Bedienpult.

```sh
arduino-cli compile --fqbn esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=4M,FlashMode=dio --build-property compiler.cpp.extra_flags=-DAURA_SERIAL_BENCH --output-dir /tmp/aura-serieller-pruefstand firmware/aura_motion
arduino-cli upload --fqbn esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=4M,FlashMode=dio --port /dev/cu.usbmodem101 --input-dir /tmp/aura-serieller-pruefstand firmware/aura_motion
.venv-aura/bin/python -m serial.tools.miniterm --exit-char 24 /dev/cu.usbmodem101 115200
```

Beim Upload ist die Motorversorgung aus. Die Konsole nimmt einzelne Tasten ohne Enter an:

| Taste | Aktion |
|---|---|
| `?` | Hilfe und Pinbelegung |
| `u` / `o` | Unteren bzw. oberen Motor auswählen. Setzt das Profil auf 1. Beide Treiber bleiben aus. |
| `1` / `2` / `3` | Profil für den ausgewählten Motor wählen. Profile 2 und 3 sind nur für befestigte Motoren mit freier Welle. |
| `j` / `k` | Profil mit negativer bzw. positiver Startrichtung ausführen. Jede Runde fährt hinaus und zur Ausgangslage zurück. Nach dem Profil werden beide Treiber deaktiviert. |
| `s` oder Leertaste | Fahrt sofort abbrechen und beide Treiber ausschalten. Nach einem Abbruch die Ausgangslage kontrollieren. |
| Ctrl+X | Terminal schließen. Vorher mit `s` stoppen. |

Beispiel für die freie obere Welle: Nacheinander `o`, `2`, `j` drücken. Zum schnelleren Vergleich nach dem Ende `o`, `3`, `j` drücken. Für unten mit `u` beginnen.

| Profil | Impulse je Teilfahrt | Winkel der Motorwelle je Teilfahrt¹ | Hin und zurück | Höchste Sollfrequenz | Simulierte Gesamtdauer |
|---|---:|---|---:|---:|---:|
| 1 · Kurztest | unten 8 / oben 4 | unten 0,9° / oben 0,45° | 1× | kurze Rampe | 0,67 / 0,58 s |
| 2 · Lang | 800 | 90° | 3× | 600 Hz (67,5°/s) | 12,1 s |
| 3 · Schnell und lang | 1600 | 180° | 5× | 1200 Hz (135°/s) | 20,8 s |

¹ Berechnet bei 1,8° Vollschritt und 1/16-Mikroschritten. Vor den großen Fahrten beide Motoren befestigen, Wellen von Sockel, Riemen und Display entkoppeln sowie Mikroschritte und Stromgrenze am jeweiligen Treiber prüfen. Die Pausen an den Umkehrpunkten betragen 0,3 s. Ein offener Motorlauf hat keine Positionsrückmeldung. Beim Trennen des USB-Kabels ist ein Abbruch vor dem regulären Fahrtende nicht garantiert. Der obere Elko ist richtig gepolt (24.12.2026, Minus an GND, Plus an VM). Nach Umbauten vor 12 V erneut prüfen und EN im Stoppzustand mit USB gegen GND messen (nahe VIO).

## GPIO-Zuordnung

| Signal | XIAO ESP32-S3 Sense | MuseLab nanoESP32-C6 v1.0 |
|---|---|---|
| Unterer Motor STEP / DIR / EN | D0 / D1 / D3 → GPIO1 / 2 / 4 | GPIO18 / 19 / 20 |
| Oberer Motor STEP / DIR / EN | D4 / D5 / D8 → GPIO5 / 6 / 7 | GPIO0 / 1 / 2 |
| LED unten DIN | D9 → GPIO8 | GPIO21 |
| LED oben DIN | D10 → GPIO9 | GPIO22 |
| Taster obere Achse | offen | GPIO23 gegen GND, interner Pull-up |
| Verbindung zum Pi | USB-Datenkabel | Nativer ESP-USB-Port mit Datenkabel |

Beim XIAO ist der SD-Slot der Sense-Erweiterung währenddessen unbenutzt, weil er sich GPIO7/8/9 mit dem obigen Plan teilt. D6 und D7 bleiben für einen späteren UART frei. Beim MuseLab gilt der Pinplan für die dokumentierte Platine mit zwei USB-Ports. [Seeed-Pinout](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [MuseLab-Schaltplan](https://raw.githubusercontent.com/wuxx/nanoESP32-C6/master/hardware/nanoESP32C6.pdf)

- Jede Achse erhält einen eigenen Standalone-STEP/DIR-Treiber. EN ist aktiv LOW. Je ein externer 10-kΩ-Pull-up nach VIO hält den Treiber während Reset und Boot deaktiviert. VIO und Signale verwenden 3,3 V, VM wird separat versorgt, die Masse ist gemeinsam. Die Wicklungspaare und die Stromgrenze am zweiten Motor separat bestimmen. Die bestehende Stromgrenze unverändert lassen. [TMC2209-Datenblatt](https://www.analog.com/media/en/technical-documentation/data-sheets/TMC2209_Datasheet_rev1.09.pdf#page=9)
- LED-Treiber ist für adressierbare 800-kHz-DIN-Streifen mit RGB, GRB oder GRBW vorbereitet. Beide starten ohne Pixelkonfiguration. LED-Typ, Versorgungsspannung, Farbfolge und jeweilige Anzahl anhand der Teile festlegen. Bei 5-V-WS2812/SK6812 zwei passende 5-V-Pegelwandlerkanäle verwenden, je 300–500 Ω in Reihe zu DIN und geregelte LED-Versorgung mit gemeinsamer Masse. Der Pi behält seine eigene Stromversorgung. Analoge RGB-Streifen benötigen eine andere Endstufe und Firmwareanpassung. [Adafruit, Anschluss und Pegel](https://learn.adafruit.com/adafruit-neopixel-uberguide/basic-connections) · [Espressif, RMT](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/rmt.html)

## Kompilieren und in Betrieb nehmen

Arduino-ESP32 3.3.13, Ordner `firmware/aura_motion` öffnen. Diese FQBNs wurden gebaut:

```sh
arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32S3:USBMode=hwcdc firmware/aura_motion
arduino-cli compile --fqbn esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=4M,FlashMode=dio firmware/aura_motion
```

Für das Flashen Motorversorgung ausschalten. Zuerst über den Pi `STATUS` lesen. Vor `ARM` muss je Achse ein `AXIS_CFG` gesendet werden. Beim Riemen ist der Faktor die Zähnezahl der Abtriebs- geteilt durch die der Motorscheibe, also Pan **3** (60/20) und Display **2** (32/16) im V11. Beim direkt gekoppelten Pan und beim direkt angetriebenen Kopf in V12 beträgt er **1**. Die Impulse pro Motorumdrehung aus Motor-Schrittwinkel und der tatsächlichen Einstellung des jeweiligen Treibers berechnen. Bei 1,8° und 1/16 sind es beispielsweise 3200 Impulse. Der letzte Parameter 0/1 gibt die Polarität der Richtung vor. Die Werte liegen bis zum Controller-Reset im RAM.

Mechanik von Hand mittig stellen, eine Achse mit `ZERO` referenzieren und mit `ARM` freigeben. Für die erste Beobachtung maximal ±1° anfordern und Richtung sowie Übersetzung am Aufbau prüfen. Beim Betrieb sind die Softwarebereiche Pan ±35° und Display ±10°. Der Displaybereich wurde am 24.12.2026 von ±3° erweitert. Diese Firmware läuft auf dem Gerät. Der Bereich ist keine Fahrfreigabe, es gelten die engeren Grenzen in docs/FAHRGRENZEN.md. Endanschläge und Nullstellung mit Sensor sind offen. Die Stepper halten nach Ende einer Fahrt ihre Position bis zum Stopp oder Ablauf der Sitzung. Die Position ist aus Pulszahlen abgeleitet. Mit teilmontiertem Kopf und Rumpf liefen beide Achsen, Dauerlast und Temperatur sind nicht gemessen.

`HOME TILT` ersetzt am Kopf `ZERO` und `ARM`: Vom vorderen Anschlag fährt er einmal 25° in Plus-Richtung (222 Impulse, höchstens 80 Hz), danach steht der Zähler auf 0 und die Achse bleibt freigegeben. Nötig ist `AXIS_CFG TILT 1 3200 0` bei gesperrtem Treiber. Ob der Kopf am Anschlag liegt, prüft die Firmware nicht. Nur beaufsichtigt, siehe docs/FAHRGRENZEN.md.

`FAST PAN <Milligrad>` fährt unten schneller als `MOVE`: höchstens 600 Hz und 2000 Impulse/s² statt 300 Hz und 500 Impulse/s². Start und Ziel müssen innerhalb von ±10° liegen, sonst kommt `outside_limit`. Oben antwortet der Befehl mit `fast_unsupported`. Nur beaufsichtigt, siehe docs/FAHRGRENZEN.md.

`STOP` schaltet beide Treiber ab, löscht die Referenzen und schaltet die LEDs aus. Der ESP macht dasselbe nach 1,2 s ohne gültigen `PING`. Die Pi-Bibliothek sendet alle 250 ms. Die Mechanik muss nach jedem Stopp, Reset oder Verbindungsverlust wieder von Hand referenziert werden. LED-Werte 0–64 begrenzen die erste Inbetriebnahme. Die Protokoll-Firmware gibt LED-Werte auch während einer Fahrt aus: Sie sendet im Hintergrund und nur, wenn bis zum nächsten Motorschritt mehr als 1,5 ms Zeit ist. `STATUS` meldet das als `led_while_moving`. `LED_CFG` bleibt auf ruhende Achsen beschränkt. In der Simulation bleiben die Schrittzeiten beider Achsen mit und ohne Licht gleich, am Aufbau liefen LEDs und Motoren zusammen einwandfrei ([Protokoll 25.12.2026](../../docs/tests/ausdruck_2026-12-25.md)). Im Kombitest pausiert die Animation weiterhin während der Fahrt.

**Taster an GPIO23 (nur Anzeige):** Taster zwischen GPIO23 und GND, beim vierbeinigen Drucktaster zwei diagonal gegenüberliegende Beine. `STATUS` meldet unter `tilt_switch` den entprellten Zustand, die Zahl der Drücke und die Rohflanken. Ein nicht angeschlossener Taster oder eine unterbrochene Leitung erscheint als losgelassen. Fahrten reagieren noch nicht darauf, es gibt also weiterhin keine Endlagenabschaltung. Test ohne Motorbewegung: `python3 -m backend.aura_control.tastertest --sekunden 20`.

[Pi-Installations- und Bedienanleitung](../../backend/README.md)

Firmware gegen beide Zielboards kompiliert. Pulszahlen, Endlagen, getrennte LED-Ausgabe, STOP sowie der Verbindungsabbruch sind mit simulierten GPIOs und RMT geprüft. Die USB-Anfragen des Pi-Clients wurden auch gegen denselben Sketch über ein Pseudoterminal ausgeführt.

**MuseLab-USB-Test am 03.12.2026:** Auf den ESP32-C6FH4 (4 MB Flash) über den nativen USB-Port aufgespielt. Esptool bestätigte die Hashes aller vier geschriebenen Bereiche. Die 12-V-Motorversorgung war ausgeschaltet. Der Pi-Client lief für diese Prüfung auf dem Mac und bestätigte Protokoll 1, beide Achsen deaktiviert und beide LED-Ausgänge unkonfiguriert. STOP wurde quittiert. Nach rund 1,45 Sekunden ohne PING verlangte der ESP einen neuen Handshake. Damals standen Motorlauf, LED-Ausgabe und USB-Betrieb am Pi 5 noch aus.

**Stand 30.12.2026:** Die Protokoll-Firmware vom 28.12.2026 (mit `HOME TILT`, `FAST PAN` und Licht während der Fahrt) läuft am Pi 5 mit beiden Motoren und beiden Streifen. Ergebnisse in den Protokollen zu [LEDs](../../docs/tests/kombitest_led_2026-12-19.md), [Emotionen](../../docs/tests/ausdruck_2026-12-25.md) und [Startfahrt und schnellen Schwüngen](../../docs/tests/startfahrt_kopf_2026-12-26.md).
