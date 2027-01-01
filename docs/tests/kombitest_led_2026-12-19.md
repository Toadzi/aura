# Kombitest LED unten · 19.12.2026

Aufbau: AURA-ESP32-C6 per USB am Raspberry Pi 5, Firmware **AURA Kombitest**, `/dev/ttyACM0`, 115200 Baud. Befehle per Skript gesendet, Beobachtung am Aufbau. Kein Fahrbefehl, keine Motorfreigabe.

## Verdrahtung

- Unterer Streifen: 5-V-Band, +5 V und GND vom 5-V-Pin bzw. GND des ESP.
- Datenleitung **direkt** von GPIO21 an DIN, ohne Pegelwandler und ohne Reihenwiderstand.
- Oberer Streifen (GPIO22): **nicht angeschlossen**.

## Ablauf

1. Erste Versuche ohne angeschlossene Datenleitung. Die beobachteten Pixel waren Zufallszustände nach dem Einschalten. **Diese Beobachtungen sind ungültig.**
2. Datenleitung GPIO21 → DIN angeschlossen.
3. 1 Pixel, Helligkeit 8/32: `r`, `g` und `b` zeigten an der ersten LED Rot, Grün und Blau.
4. 128 Pixel rot (Helligkeit 4): ganzes Band rot.
5. 23 Pixel grün: ganzes Band grün. 22 Pixel grün: nur die letzte LED aus.
6. Stopp `s`: Firmware bestätigt, beide Streifen aus.

## Ergebnis

| | Unten (GPIO21) | Oben (GPIO22) |
|---|---|---|
| Datenempfang | funktioniert mit 3,3-V-Signal direkt | nicht angeschlossen |
| Farbreihenfolge | **GRB** (Firmware-Vorgabe) | offen |
| Pixelzahl | **23** | offen |
| LED-Typ | adressierbar, 800 kHz, 5 V, genaues Modell offen | offen |

## Offen und Risiken

- Kein Pegelwandler: Am 5-V-Band liegt das 3,3-V-Datensignal unter der üblichen Eingangsschwelle vieler 5-V-LEDs (0,7 × VDD). Hier hat es funktioniert. Bei anderer Versorgungsspannung, längerer Leitung oder Störungen durch die Motoren ist das nicht gesichert. Laut Verdrahtungsplan ist ein Pegelwandler (z. B. 74AHCT125) mit 300–500 Ω in Reihe zu DIN vorgesehen.
- Versorgung aus dem 5-V-Pin des ESP (USB-VBUS) nur für den Test mit geringer Helligkeit (max. 32/255 in der Firmware) geeignet. Strom nicht gemessen. Für den Endaufbau laut Plan eigene 5-V-LED-Versorgung mit gemeinsamer Masse.
- LED-Ausgabe während einer Motorfahrt und mit eingeschalteten 12 V nicht geprüft.
- Pixelzahl und GRB sind seit dem Upload am 19.12.2026 im Kombitest als Startwert für unten hinterlegt (`aura_motion.ino`, nur mit `AURA_COMBINED_TEST`). Simulation bestanden, Upload per Hash verifiziert, Kennung, Stopp und `Unten | GPIO21 | 23 Pixel | GRB` nach dem Neustart vom ESP gemeldet. Danach `u` → `r`: alle 23 LEDs rot. Die Pi-Protokoll-Firmware setzt die Länge weiterhin per `LED_CFG`.

## Nachtest 20.12.2026: Farben, Helligkeitsstufen, Atmen (unten)

Aufbau wie oben: AURA-ESP32-C6 am Raspberry Pi 5, `/dev/ttyACM0`, Firmware **AURA Kombitest** mit Startwert `Unten | GPIO21 | 23 Pixel | GRB`. Versorgung des Streifens weiterhin aus dem 5-V-Pin des ESP, Daten direkt von GPIO21, kein Pegelwandler. Die Befehle hat ein Skript gesendet. Erlaubt waren nur `s u r g b w x + - f ?`, keine Motortasten (`z`, `j`, `k`, `1`–`3`). Beobachtung am Aufbau. Keine Motorfreigabe, 12 V nicht geprüft.

### Ablauf

1. **Helligkeitsstufen** (10:26:58–10:28:15): Rot, Grün, Blau, Weiß nacheinander, jeweils Stufe 1 → 2 → 4 → 8 → 16 → 32 (von 32), etwa 2,5 s je Stufe. Danach Weiß 8/32 atmend, etwa 7 s.
2. **Atmen je Farbe** (10:30:19–10:30:56): Stufe 16/32. Rot, Grün, Blau, Weiß nacheinander jeweils etwa 9 s atmend, also 3 Zyklen zu je 3 s (Firmware).
3. Jeweils am Ende Stopp `s`. Firmware bestätigt, LEDs aus.

Skript seit 20.12.2026 im Projekt: `firmware/aura_motion/tests/led_unten.py stufen` bzw. `… atmen`. Ein Kurzlauf (`atmen --dauer 1`) nach dem Verschieben endete mit bestätigtem Stopp.

Der ESP hat jeden Befehl mit der aktuellen Einstellung quittiert (`Unten | GPIO21 | 23 Pixel | GRB | Helligkeit n/32`).

### Ergebnis der Sichtprüfung

- Farben stimmen für Rot, Grün, Blau und Weiß. Das bestätigt die Farbreihenfolge **GRB**.
- Helligkeitsstufen und Atmen verlaufen gleichmäßig.

### Hinweise

- „32/32“ ist die Obergrenze der Kombitest-Firmware und entspricht 32 von 255 (ca. 12,5 %). Volle Helligkeit ist nicht getestet und mit der Versorgung aus dem ESP-5-V-Pin nicht vorgesehen.
- Stromaufnahme nicht gemessen. Grob geschätzt bei 23 Pixeln Weiß und 32/255: 150–200 mA.
- Beim ersten Skriptstart blieb die Stoppbestätigung aus, vermutlich weil direkt nach dem Öffnen des Ports gesendet wurde. Mit 1 s Wartezeit nach dem Öffnen lief es fehlerfrei. Die Konsole `kombitest.py` war davon nicht betroffen, weil sie nicht verwendet wurde.
- Weiterhin offen: LED-Ausgabe bei eingeschalteter 12-V-Versorgung und während einer Motorfahrt, Pegelwandler, eigene 5-V-Versorgung, oberer Streifen (GPIO22).

## Test 22.12.2026: beide Streifen

AURA-ESP32-C6 am Raspberry Pi 5, `/dev/ttyACM0`, Firmware **AURA Kombitest**. Befehle per Skript, Beobachtung am Aufbau. Keine Motorbefehle gesendet. Versorgung des oberen Streifens und Zustand der 12 V nicht erfasst.

1. **Unten** (GPIO21, 23 Pixel, 8/32): Rot, Grün, Blau, Weiß, je 3 s.
2. **Oben** (GPIO22): 1 Pixel bei 8/32 in Rot, Grün, Blau, danach Länge 128 bei 4/32 in Rot, Grün, Blau, Weiß, je 3 s.
3. **Beide zusammen:** unten Blau, oben Rot, 5 s. Danach Stopp bestätigt.

Der erste Lauf brach nach dem unteren Teil ab, weil die Tastensperre des Skripts `o` nicht zuließ. Der obere Teil lief in einem zweiten Lauf fehlerfrei.

**Ergebnis der Sichtprüfung:** Beide Streifen haben geleuchtet, die Farben stimmen. Der obere Streifen hat **16 LEDs** (gezählt). Damit gilt oben ebenfalls **GRB**. Die obigen Angaben „nicht angeschlossen“ und „offen“ für den oberen Streifen sind dadurch überholt.

**Upload am 22.12.2026:** 16 Pixel und GRB als Startwert oben in `aura_motion.ino` (nur mit `AURA_COMBINED_TEST`). 12 V getrennt. Simulation und Build bestanden, vier Flash-Bereiche per Hash verifiziert. Nach dem Neustart meldete der ESP Kennung, Stopp, `Unten | GPIO21 | 23 Pixel | GRB` und `Oben | GPIO22 | 16 Pixel | GRB`. Anschließend 8 s unten Blau und oben Grün bei 4/32 gesendet, um 02:21 Uhr für 12 s wiederholt. **Sichtprüfung bestanden:** Bei der Wiederholung leuchteten alle LEDs, unten 23 blau und oben 16 grün.

**Offen:** genauer LED-Typ, Helligkeiten über 8/32 oben, Pegelwandler, eigene 5-V-Versorgung, LEDs während einer Motorfahrt.

## Test 22.12.2026: Licht passend zu den Emotionen

AURA-ESP32-C6 am Raspberry Pi 5, `/dev/ttyACM0`. Statt des Kombitests wurde die **Protokoll-Firmware** mit `./kombitest.py --flash-pi` installiert, 12 V getrennt. Upload per Hash verifiziert. Danach meldete der ESP Protokoll 1, `muse_c6` und beide Achsen aus.

Ablauf: `python -m backend.aura_display --licht --sekunden 3.5` zeigte alle 17 Emotionen nacheinander auf dem Runddisplay und beide Streifen (unten 23, oben 16 Pixel, GRB) bei Lichtstufe 16 von 255. Es wurden nur LED-Befehle gesendet. Die Augen liefen mit 30 Bildern/s, es gab keinen Verbindungsfehler, `vcgencmd get_throttled` meldete `0x0`.

**Ergebnis der Sichtprüfung:** in Ordnung, beurteilt nach Streifen, Farben, Verlauf und Helligkeit. Keine Anpassung nötig.

**Offen:** Stromaufnahme, Lichtstufen über 16 mit Mischfarben, Dauerbetrieb, Licht bei eingeschalteten 12 V und während einer Motorfahrt, Pegelwandler und eigene 5-V-Versorgung.

## Test 23.12.2026: beide Streifen und Display

AURA-ESP32-C6 am Raspberry Pi 5, `/dev/ttyACM0`, Protokoll-Firmware (Protokoll 1, `muse_c6`). Befehle per Skript, Beobachtung am Aufbau. Keine Motorbefehle gesendet, beide Achsen vor und nach dem LED-Test deaktiviert. Zustand der 12 V nicht erfasst.

1. **Zusammen mit dem Display** (11:04:25): `python -m backend.aura_display neutral freude verliebt traurig veraergert hinweis --licht --sekunden 4`, Lichtstufe 16 von 255. 29,9 Bilder/s, kein Verbindungsfehler.
2. **Einzeln** (ab 11:04:59): unten (23 Pixel), danach oben (16 Pixel), je Rot, Grün, Blau, Weiß mit Kanalwert 16 von 255, 2 s je Farbe. Der ESP hat jeden Befehl quittiert.

`vcgencmd get_throttled` meldete danach `0x0`. Der separate Displaytest steht im [Displayprotokoll](display_gc9b72_pi5.md#wiederholung-23122026).

**Ergebnis der Sichtprüfung:** in Ordnung, beurteilt nach vollständig leuchtenden Streifen, richtigen Farben und Ausrichtung des Testbilds.

**Auffällig:** Der erste Verbindungsversuch um 11:03:57, knapp eine Minute nach dem Start des Pi, brach nach 4 s mit `No protocol reply from the ESP.` ab. Die sieben folgenden Verbindungen klappten, im Kernel-Log steht kein USB-Reset. Ursache offen. Nach einem weiteren Neustart prüfen, ob der Fehler wieder auftritt.

## Test 25.12.2026: beide Streifen und Display

AURA-ESP32-C6 am Raspberry Pi 5, `/dev/ttyACM0`, Protokoll-Firmware (Protokoll 1, `muse_c6`) mit der noch nicht eingecheckten Tasterabfrage (STATUS-Feld `tilt_switch`). Befehle per Skript, Beobachtung am Aufbau. Keine Motorbefehle gesendet, beide Achsen vor und nach dem LED-Einzeltest deaktiviert. Zustand der 12 V nicht erfasst. Kopf und Rumpf waren, wie sich nachträglich zeigte, bereits montiert, aber noch nicht ganz fertig.

Zwei Durchläufe mit denselben Teilen:

1. **Zusammen mit dem Display** (ab 01:11:58 und 01:19:18): `python -m backend.aura_display neutral freude verliebt traurig veraergert hinweis --licht --sekunden 4`, Lichtstufe 16 von 255. 29,9 Bilder/s, kein Verbindungsfehler.
2. **Einzeln** (ab 01:12:23 und 01:18:54): unten (23 Pixel), danach oben (16 Pixel), je Rot, Grün, Blau, Weiß mit Kanalwert 16 von 255, 2 s je Farbe. Der ESP hat jeden Befehl quittiert. Im zweiten Durchlauf lief gleichzeitig der Displaytest.

`vcgencmd get_throttled` meldete beide Male `0x0`. Der separate Displaytest steht im [Displayprotokoll](display_gc9b72_pi5.md#wiederholung-25122026).

**Ergebnis der Sichtprüfung:** in Ordnung, beurteilt nach richtigem Leuchten und Ausrichtung des Testbilds.

**USB-Verbindung:** Der Abbruch vom 23.12.2026 (`No protocol reply from the ESP.`) trat nicht auf. Die erste Verbindung kam aber erst rund drei Minuten nach dem Start des Pi, der Fall ist damit nicht nachgestellt und bleibt offen.

**Offen:** weiterhin Stromaufnahme, Dauerbetrieb, Licht bei eingeschalteten 12 V und während einer Motorfahrt, Pegelwandler und eigene 5-V-Versorgung.

**Nachtrag 30.12.2026:** Licht bei eingeschalteten 12 V und während einer Motorfahrt lief am 25.12.2026 einwandfrei ([Emotionstest](ausdruck_2026-12-25.md)). Am 29.12.2026 leuchtete der obere Streifen im Direkttest in Rot, Grün, Weiß und Blau. Stromaufnahme, Pegelwandler und eigene 5-V-Versorgung bleiben offen.
