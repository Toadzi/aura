# AURA V12 · Runddisplay am Raspberry Pi 5

Einzeltest für V12.4 W. Der Pi sitzt im drehenden Rumpf nahe am Kopf. So bleiben die Displayleitungen oberhalb der Pan-Achse und die [Motor- und LED-Firmware des ESP32-C6](../../firmware/aura_motion/README.md#gpio-zuordnung) bleibt unverändert. Farbfolge und Bildausrichtung am 22.12.2026 bestätigt, siehe [Testergebnis](#testergebnis-22122026).

## Zugang mit montiertem Hailo AI HAT+

Der AI HAT+ ist am Pi 5 montiert. Der Beschleuniger kommuniziert über PCIe. Für die unten vorgesehenen Signale GPIO8, 10, 11, 24 und 25 ist durch diesen HAT kein Konflikt ersichtlich. Die [Montageanleitung von Raspberry Pi](https://www.raspberrypi.com/documentation/accessories/ai-hat-plus.html) sieht die Verbindung über PCIe **und** die 40-polige Leiste vor. Beide im Betrieb beibehalten.

1. Pi herunterfahren, alle Versorgungen einschliesslich USB und Motorversorgung trennen. Prüfen, ob über dem HAT genug Kontaktlänge für sicheren Halt der Buchsen frei ist.
2. Schliessen die Stifte bündig ab, den mitgelieferten Zwischenstecker durch einen [extra langen GPIO-Stacking-Header](https://community.hailo.ai/t/using-the-raspberry-pi-gpios-with-the-hailo-ai-hat/11237) mit 2 × 20 Kontakten ersetzen. Die Stifte müssen bei unveränderten Abstandshaltern durch den HAT reichen und darüber genug Steckfläche bieten. Den HAT weder biegen noch tiefer drücken.
3. Beim [stehenden Einbau in V12.4](../../3d-dateien/anleitungen/rumpf_und_pi.md) liegt die GPIO-Leiste unten. Platz für Buchsen und Kabelbogen am Träger prüfen. Pin 1 am Pi identifizieren und die Zuordnung am durchgeführten Stecker vor dem Anschliessen stromlos prüfen. Freiraum und gemeinsame Funktion von HAT und Display sind am Gerät offen.

## Anschluss

Die Skizze zeigt den Pi 5 von oben mit der GPIO-Leiste oben und den USB- und LAN-Buchsen rechts. **Pin 1 liegt unten links** in der Leiste. Der AI HAT+ ist zur besseren Sicht ausgeblendet. Beim Einbau in AURA zeigt die Leiste nach unten. Für die Zuordnung deshalb an Pin 1 orientieren.

![Acht farblich markierte Verbindungen zwischen der 40-poligen Leiste des Raspberry Pi 5 und der Rückseite des GC9B72](../../elektronik/schaltplaene/pi5_gc9b72.png)

[PNG in voller Auflösung](../../elektronik/schaltplaene/pi5_gc9b72.png) · [SVG zum Vergrössern und Drucken](../../elektronik/schaltplaene/pi5_gc9b72.svg)

Stromlos acht flexible Leitungen an die untere Lochreihe löten, am Pi mit isolierten Buchsen anschliessen. Beide Flachbandbuchsen am Display unverändert lassen. Leitungen kurz halten und am [Neigegelenk mit einem lockeren Bogen entlasten](../../3d-dateien/anleitungen/display_und_kabel.md).

Auf die blaue Rückseite schauen, die Lötleiste unten und das quadratische GND-Lötauge ganz rechts. Die Tabelle folgt der Leiste von links nach rechts. Die zweite Spalte zählt die physischen Kontakte der Pi-Leiste. GPIO-Nummern in der dritten Spalte sind BCM-Nummern.

| Display | Pi-Pin | Anschluss |
|---|---:|---|
| TE | – | offen |
| SDO | – | offen |
| BL | 17 | 3,3 V für dauerhaftes Licht beim Test |
| CS | 24 | GPIO8 · SPI0 CE0 |
| DC | 22 | GPIO25 · Daten/Befehl |
| RST | 18 | GPIO24 · Reset |
| SDA | 19 | GPIO10 · SPI0 MOSI |
| SCL | 23 | GPIO11 · SPI0 SCLK |
| VCC | 1 | 3,3 V |
| GND | 6 | Masse · quadratisches Lötauge ganz rechts |

Vor dem Einschalten jede Verbindung durchmessen und auf Lötbrücken sowie Kurzschluss zwischen 3,3 V und Masse prüfen. Keine 5 V anschliessen. BL liegt hier am Versorgungspin 17, **nicht an GPIO17**. BL nicht zusätzlich mit einem GPIO verbinden. Vor einer späteren Dimmung Schaltung und Eingangsstrom am konkreten Board prüfen.

## Kurzer Farbtest unter Raspberry Pi OS

Motorversorgung aus lassen. Am Pi mit `sudo raspi-config` unter **Interface Options → SPI** die Schnittstelle einschalten, neu starten und mit `ls /dev/spidev0.0` prüfen. Der Eintrag bestätigt nur die SPI-Schnittstelle. Für den Bildtest bei freiem SPI0/CE0 und freien GPIO24/25 folgende Befehle auf dem Pi ausführen.

```bash
sudo apt install python3-venv python3-lgpio python3-spidev python3-numpy python3-pil
python3 -m venv --system-site-packages ~/.venvs/aura-display
~/.venvs/aura-display/bin/python -m pip install gc9b72==0.1.0
~/.venvs/aura-display/bin/python - <<'PY'
from time import sleep
from gc9b72 import GC9B72

with GC9B72(dc=25, rst=24, bl=None, speed_hz=10_000_000) as display:
    for rgb in [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0)]:
        display.fill(display.rgb565(*rgb))
        sleep(2)
PY
```

Erwartet werden nacheinander Rot, Grün, Blau und Schwarz. Die Hintergrundbeleuchtung bleibt mit dieser Verdrahtung auch nach Programmende versorgt. Bei reinem Leuchten zuerst stromlos SDA/SCL, CS, DC und RST prüfen.

## Testergebnis 22.12.2026

Test auf dem Raspberry Pi 5, SPI0/CE0 mit 10 MHz, DC an GPIO25, RST an GPIO24, `bl=None`, Treiber `gc9b72` 0.1.0. SPI wurde mit `sudo raspi-config nonint do_spi 0` eingeschaltet und war ohne Neustart verfügbar.

- **Farben:** Rot, Grün, Blau und Schwarz kamen richtig. Keine Änderung an `bgr` oder `invert` nötig.
- **Ausrichtung:** Das Testbild (Pfeil nach oben, Schrift, L und R) musste um 90° nach rechts gedreht werden. Mit `rotation=90` passt es. Diesen Wert für weitere Anzeigen verwenden und nach dem Einbau in den Kopf erneut prüfen:

```python
GC9B72(dc=25, rst=24, bl=None, speed_hz=10_000_000, rotation=90)
```

- **Wiederholen:** [`tools/display_test.py`](../../tools/display_test.py) zeigt Farbfolge und Testbild mit dieser Ausrichtung. Aufruf im Projektordner: `~/.venvs/aura-display/bin/python tools/display_test.py`.
- **Versorgung:** `vcgencmd get_throttled` meldete nach dem Farbtest `0x0`. Die Stromaufnahme des Displays wurde nicht gemessen.
- **Nicht geprüft:** höherer SPI-Takt, Dauerbetrieb, Betrieb während einer Hailo-Inferenz, Leitungen am Neigegelenk.

## Wiederholung 23.12.2026

`tools/display_test.py --farbe 3 --bild 10` auf dem Raspberry Pi 5, gleiche Einstellungen (10 MHz, `rotation=90`). Rot, Grün, Blau, Schwarz und das Testbild liefen ohne Fehler durch. Danach sechs Emotionen zusammen mit den LED-Streifen bei 29,9 Bildern/s, siehe [LED-Protokoll](kombitest_led_2026-12-19.md#test-23122026-beide-streifen-und-display). **Ergebnis der Sichtprüfung:** in Ordnung, einschliesslich Ausrichtung (Pfeil nach oben, L links, R rechts). `vcgencmd get_throttled` meldete `0x0`. Die oben genannten offenen Punkte bleiben offen.

## Wiederholung 25.12.2026

Zwei Durchläufe (01:11 und 01:18 Uhr) mit `tools/display_test.py --farbe 3 --bild 10` auf dem Raspberry Pi 5, gleiche Einstellungen (10 MHz, `rotation=90`). Beim zweiten Durchlauf lief gleichzeitig der LED-Einzeltest über USB. Danach jeweils sechs Emotionen zusammen mit den LED-Streifen bei 29,9 Bildern/s, siehe [LED-Protokoll](kombitest_led_2026-12-19.md#test-25122026-beide-streifen-und-display). Kein Fehler, `vcgencmd get_throttled` meldete beide Male `0x0`. **Ergebnis der Sichtprüfung:** in Ordnung, beurteilt nach Leuchten und Ausrichtung des Testbilds (Pfeil oben, L links, R rechts). Die oben genannten offenen Punkte bleiben offen.

**Nachtrag 30.12.2026:** Das Display ist im Kopf montiert. Stromaufnahme und Kabelzug beim Neigen sind nicht protokolliert.

## Prüfprotokoll für den Aufbau

Nicht abgehakte Punkte sind offen. Bei der Prüfung Datum, Ergebnis und Abweichungen ergänzen.

- [ ] Die Buchsen sitzen sicher. Der Pi-Träger lässt Platz für Kabel und Stecker. Die Displayleitungen bleiben bei der stromlosen Neigeprobe frei von Zug und Quetschung.
- [ ] Die Versorgung ist für die gemessene Stromaufnahme des Moduls mit eingeschalteter Beleuchtung ausreichend. Messwert und Messbedingungen festhalten.
- [x] (22.12.2026, `rotation=90`) Rot, Grün, Blau und Schwarz erscheinen in dieser Reihenfolge ohne Streifen oder Aussetzer. Die Einbaurichtung mit einer asymmetrischen Testgrafik prüfen, etwa einem Pfeil nach oben.
- [x] (25.12.2026) Bei einer lokalen Hailo-Inferenz bleibt die Anzeige stabil: Im Ablauf „aufmerksam“ lief sie mit laufender Kamera und beiden Motoren mit 30 Bildern/s ([Protokoll](person_drehung_2026-12-25.md#ablauf-aura-macht-auf-sich-aufmerksam)).
- [ ] Vor dem Einsatz im Ruhezustand die Abschaltung der Beleuchtung separat prüfen. Ein schwarzes Bild schaltet die Beleuchtung bei der Testverdrahtung nicht aus.

## Quellen und Grenzen

- [Panel T210B10-C12-04](https://goldenmorninglcd.com/tft-display/2.1-inch-360x360-gc9b72-t210b10-c12-04/) und [die Platinenbeschriftung](../../3d-dateien/anleitungen/display_und_kabel.md) belegen GC9B72, 360 × 360 und SPI.
- [Vergleichsplatine VER TFT 2.10 1.0](https://lewandowscy.pl/wyswietlacz-lcd-tft-okragly-21-360x360-spi-10-pin-gc9b72-%28ard-tft210-10p%29.html) und [BL-Test an 3,3 V](https://github.com/AndreM-1230/esphome-gc9b72) stützen die Testbelegung. Stromaufnahme, genaue Schaltung und verfügbare Versorgungsreserve am Aufbau sind nicht gemessen.
- [Pi-Pinbelegung und SPI0](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) und [Python-Treiber](https://github.com/guillermozuur-design/gc9b72). Der [Treiber](https://github.com/guillermozuur-design/gc9b72/blob/main/gc9b72/__init__.py) überspringt mit `bl=None` die GPIO-Steuerung des Lichts. 10 MHz ist ein Startwert für den Test.
