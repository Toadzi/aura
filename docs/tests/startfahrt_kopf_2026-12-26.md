# Kopf: Halten und Startfahrt · 26.12.2026

Aufbau: AURA-ESP32-C6 per USB am Raspberry Pi 5, Protokoll-Firmware vom 25.12.2026. Kopf und Rumpf teilmontiert, unverändert seit dem 25.12.2026. Unten 3:1, oben 1:1, je 3200 Impulse/U. VREF nicht neu gemessen, oben zuletzt 0,32 V. Befehle per Skript, Beobachtung am Aufbau, jede Fahrt einzeln freigegeben. Es war immer nur ein Treiber an.

Alle Winkel sind aus gezählten Impulsen berechnet. Gemessen wurden weder Winkel noch Temperatur.

## Läufe

| Beginn | Fahrt | Ergebnis laut ESP |
|---|---|---|
| 02:03:20 | unten ±5° und ±20° ab Mitte | ±133 und ±533 Impulse, danach 0 |
| 02:03:43 | oben ±1,8° und ±10° ab Mitte | ±16 und ±88 Impulse, danach 0 |
| 02:05:13 und 02:09:11 | oben, Wiederholungen | gleich |
| 02:11:48 | oben 60 s in der Mitte halten, ohne Fahrt | durchgehend freigegeben |
| 02:15:52 | oben ab abgesackter Stellung | nach +2° abgebrochen, falscher Sollwert im Testskript (17 statt 18 Impulse) |
| 02:16:38 | oben 10° aus der abgesackten Stellung, 5 s halten, zurück | 88 Impulse, danach 0 |
| 02:17:52 | oben 15° aus der abgesackten Stellung, 5 s halten, zurück | 88 + 44 Impulse (14,9°) und zurück |
| 02:18:58 bis 02:19:50 | fünfmal 15°, je 3 s halten, dazwischen Treiber aus | jedes Mal gleich |

Kein Verbindungsfehler, am Ende jeweils beide Treiber gesperrt, `throttled=0x0`.

Für die 15° wurde nach 10° der Nullpunkt neu gesetzt. Damit griff die 10°-Grenze der Firmware nicht. Das war als Ausnahme erlaubt. Der Treiber war dabei je Wechsel höchstens 6 ms aus.

## Beobachtungen am Aufbau

- Erster Lauf beider Achsen: alles in Ordnung.
- Nach dem Abschalten sinkt der Kopf nach vorn.
- Bei +10° ging der Kopf nach oben (nicht ganz sicher beobachtet).
- Haltetest: Der Kopf blieb stehen, keine Geräusche, Motor kalt.
- 10° aus der abgesackten Stellung waren zu wenig, es fehlten etwa 5° (Augenmaß).
- Nach den fünf Wiederholungen mit 15°: in Ordnung, beurteilt nach gleicher und richtiger Stellung.
- **Nachtrag:** Der Kopf lag bei diesen Fahrten nicht ganz am vorderen Anschlag. Vom Anschlag aus sind mindestens 20° nötig. Die 15° gelten also nur für die damalige Ausgangsstellung, und der Kopf sinkt ohne Strom nicht zuverlässig bis zum Anschlag.

## Daraus: Startfahrt in der Firmware

`HOME TILT` hebt den Kopf vom vorderen Anschlag einmal um 222 Impulse (25°) mit höchstens 80 Hz (9°/s). Diese Stellung gilt danach als Mitte mit den normalen Grenzen ±10°. Der Aussetzer beim Nullpunktwechsel entfällt. Bedienung in der [Backend-Anleitung](../../backend/README.md#startfahrt-des-kopfs).

**Feinabstimmung am Aufbau, 02:36:00:** Die Firmware lief zuerst mit 20° (177 Impulse, Upload per Hash verifiziert, 12 V dabei getrennt). Kopf von Hand vorn angelegt. Nach der Startfahrt wurde bei gehaltenem Kopf nachgestellt: +3°, +4°, +5° (44 Impulse). Bei +5° passte die Stellung. Zusammen sind das 221 Impulse, rund 25° über dem Anschlag. Ein Lauf davor (02:35:07) zählt nicht, die 12 V waren aus.

**Endwert 25° in einem Zug:** Upload per Hash verifiziert, 12 V dabei getrennt. Zwei Fahrten mit `python -m backend.aura_control.startfahrt` um 02:43:02 und 02:44:44, der Kopf vorher jeweils von Hand vorn angelegt, 5 s gehalten, dann abgesenkt. Kein Fehler, am Ende beide Treiber gesperrt. **Beobachtung:** Stellung nach beiden Fahrten passend.

**Stand:** Diese Firmware läuft auf dem ESP.

## Geste und Emotion mit Startfahrt

Geste, Emotionen und „aufmerksam“ beginnen selbst mit der Startfahrt und senken den Kopf am Ende um 10° ab. Kopf vor jedem Lauf von Hand vorn angelegt, gleiche Firmware.

| Beginn | Lauf | Ergebnis laut ESP |
|---|---|---|
| 02:50:28 | `aura_control.geste ja` | kein Fehler, Ende bei −88 Impulsen (abgesenkt) |
| 02:51:32 | `aura_ausdruck freude`, beide Motoren, Augen und Licht | kein Fehler, unten 0, oben −88, 29,9 Bilder/s |
| 02:52:43 | `aura_ausdruck freude`, Wiederholung | gleich |

Danach jeweils beide Treiber gesperrt, `throttled=0x0`. **Beobachtung:** nach allen drei Läufen in Ordnung.

**„aufmerksam“ um 09:34:59:** Startfahrt, Augen, Licht, Kamera und beide Motoren, gleiche Firmware, rund 20 s. Vor diesem Lauf wurde die Lage des Kopfs nicht einzeln geprüft.

| Schritt | Person im Bild | Drehung unten |
|---|---|---|
| Suche | −9,6° | auf −9,6° |
| Nachmessung | −5,2° | auf −14,8° |
| Kontrolle | +1,6° | keine weitere |

Danach Nicken, Rückfahrt zur Mitte und Absenken. Kein Fehler, Display 30 Bilder/s, `throttled=0x0`, laut Programm Treiber gesperrt und Kamera aus. **Beobachtung:** in Ordnung.

## Übrige 16 Emotionen, 28.12.2026

`aura_ausdruck` mit allen Emotionen außer „freude“, eine Startfahrt am Anfang, 00:49:18 bis 00:50:20 Uhr. Kein Fehler, rund 30 Bilder/s, Ende unten bei 0 und oben bei −88 Impulsen (abgesenkt), beide Treiber gesperrt, `throttled=0x0`. Lage des Kopfs vor dem Lauf nicht einzeln geprüft.

**Beobachtung:** in Ordnung, beurteilt nach Stellung des Kopfs, Geräuschen, Anschlagen, Kabelzug, Erwärmung und passender Bewegung. Einzige Änderung: „verärgert“ soll mehr hin und her wackeln, deshalb von drei Schwüngen bis ±3° auf sechs bis ±5° geändert.

## Neue Gesten, 28.12.2026

00:53:22 bis 00:53:59 Uhr, eine Startfahrt, dann „verärgert“ (±5°), „neutral“, „nein“ (±6°), „umschauen“, „verbeugen“, „nachdenklich“ und „nachdenken“. Kein Fehler, rund 30 Bilder/s, Ende unten bei 0 und oben bei −88 Impulsen, beide Treiber gesperrt, `throttled=0x0`.

**Beobachtung:** „verärgert“ soll noch stärker und schneller werden, „nein“ größer. „umschauen“, „verbeugen“ und „nachdenken“ passen. „nein“ danach auf ±10° geändert, am Aufbau noch nicht gefahren. Danach wurde für schnelle Schwünge unten eine höhere Grenze freigegeben (`FAST PAN`, 600 Hz, bis ±10°). „verärgert“ (±8°) und „nein“ (±10°) nutzen sie, siehe nächster Abschnitt.

## Schnelle Schwünge unten, 28.12.2026

Firmware mit `FAST PAN` um 00:59 Uhr aufgespielt, per Hash verifiziert, 12 V dabei getrennt. Diese Firmware läuft auf dem ESP. VREF nicht neu gemessen. Bei den Schwüngen bis ±8° war nur der untere Treiber an.

| Beginn | Fahrt | Zeit je Fahrt laut Pi | Ergebnis laut ESP |
|---|---|---|---|
| 00:59:36 | schnell +3° und zurück | 0,34 s und 0,35 s | 80 Impulse, danach 0 |
| 01:00:34 und 01:01:36 | je zweimal 3° normal, zweimal 3° schnell | normal 0,57 s, schnell 0,35 s | gleich |
| 01:02:27 | schnell −8°, +8°, 0° | 0,60 s, 0,97 s, 0,61 s | ±213 Impulse, danach 0 |
| 01:02:52 | Startfahrt, „verärgert“ (±8°), „neutral“, „nein“ (±10°) mit Augen, Licht und beiden Motoren | 6,6 s und 4,5 s je Bewegung | unten 0, oben −88 (abgesenkt) |

Kein Fehler, danach jeweils beide Treiber gesperrt, `throttled=0x0`.

**Beobachtung:** Der erste kleine Schwung war nicht zu sehen, bei der zweiten Wiederholung alle vier Schwünge. Markierung am Sockel danach und nach ±8° passend. „verärgert“ und „nein“ in Ordnung, beurteilt nach Stärke, Markierung, Rattern, Kabelzug und Wackeln des Kopfs.

## Offen

- Mehr Wiederholungen der Startfahrt, bisher zwei mit dem Endwert
- `FAST PAN` im Dauerbetrieb: Temperatur, Schrittverlust über viele Schwünge, Kabelzug mit fertig montiertem Kopf. Bisher ein Lauf je Bewegung
- Mehr Läufe des Ablaufs „aufmerksam“ mit Startfahrt, bisher einer
- Der ESP erkennt nicht, ob der Kopf beim Start am Anschlag liegt. Liegt er höher, fährt er zu weit nach oben. Abhilfe: Taster als Referenz
- Halten über 60 s, in geneigter Stellung und mit fertig montiertem Kopf, gemessene Temperatur
- Gemessene Endstellung und Wiederholgenauigkeit, Kabelzug in der abgesackten Stellung
- Balance des Kopfs um die Querachse, damit er ohne Strom weniger absinkt
