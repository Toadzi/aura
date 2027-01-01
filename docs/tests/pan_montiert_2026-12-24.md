# Unterer Motor am montierten Sockel · 24.12.2026

Aufbau: AURA-ESP32-C6 per USB am Raspberry Pi 5 (`/dev/ttyACM0`), Protokoll-Firmware (Protokoll 1, `muse_c6`). Befehle per Skript über `backend/aura_control/serial_link.py`, Beobachtung am Aufbau. Mitte von Hand eingestellt, 12 V bereit. Der obere Treiber wurde nicht freigegeben.

Einstellung: Übersetzung 3:1, 3200 Impulse pro Motorumdrehung (Annahme 1,8° und 1/16-Mikroschritte), Richtung normal. Rampe und Grenze der Firmware: 500 Impulse/s², höchstens 300 Hz.

| Uhrzeit | Sollwinkel ab Mitte | Gezählte Position | Dauer |
|---|---:|---:|---:|
| 00:07:34 | +5° | 133 | 1,03 s |
| 00:07:36 | 0° | 0 | 0,82 s |
| 00:07:41 | +20° | 533 | 2,16 s |
| 00:07:44 | 0° | 0 | 2,17 s |
| 00:08:10 | −20° | −533 | 2,37 s |
| 00:08:12 | 0° | 0 | 2,17 s |

Nach beiden Durchgängen meldete der ESP nach dem Stopp beide Achsen als deaktiviert. Es gab keinen Verbindungsfehler.

**Beobachtung:** Die Fahrten auf +5°, +20° und −20° haben geklappt. Danach stand der Sockel wieder auf der Markierung. Der Drehwinkel wurde nicht gemessen, die Tabelle zeigt nur die vom ESP gezählten Impulse.

## Wiederholung: zehn Runden zwischen −20° und +20°

Ab ca. 01:56 Uhr, gleiche Einstellung. Jede Runde fuhr auf −20° und dann auf +20°, mit je 0,5 s Pause. Nach Runde 10 ging es zurück zur Mitte. Der Treiber blieb während des gesamten Laufs von rund 1,5 Minuten freigegeben.

- Gezählte Position in allen zehn Runden −533 und +533, am Ende 0. Dauer je 40°-Fahrt 3,95 bis 4,00 s.
- Kein Verbindungsfehler, nach dem Stopp beide Achsen deaktiviert.
- **Beobachtung:** Der Sockel stand danach wieder auf der Markierung. Nichts wurde heiß (ohne Messung). Zu Geräuschen und Kabelzug liegt keine Angabe vor.

## Wiederholung 25.12.2026

Gleiche Einstellung (3:1, 3200 Impulse/U, höchstens 300 Hz). Mitte von Hand eingestellt, Kabelweg frei und 12 V an. Kopf und Rumpf waren, wie sich nachträglich zeigte, bereits montiert, aber noch nicht ganz fertig. Auf dem ESP lief die Protokoll-Firmware mit der noch nicht eingecheckten Tasterabfrage. Der obere Treiber war während dieser Fahrten gesperrt. Direkt danach folgte der [Test des oberen Motors](tilt_freie_welle_2026-12-24.md#wiederholung-25122026).

| Uhrzeit | Sollwinkel ab Mitte | Gezählte Position | Dauer |
|---|---:|---:|---:|
| 01:22:44 | +5° | 133 | 0,82 s |
| 01:22:46 | 0° | 0 | 0,82 s |
| 01:22:47 | +20° | 533 | 2,19 s |
| 01:22:50 | 0° | 0 | 2,16 s |
| 01:22:52 | −20° | −533 | 2,18 s |
| 01:22:55 | 0° | 0 | 2,18 s |

Kein Verbindungsfehler, am Ende beide Treiber gesperrt. **Beobachtung:** in Ordnung, beurteilt nach Rückkehr zur Markierung sowie auffälligen Geräuschen, Wärme oder Kabelzug. Winkel und Temperatur wurden nicht gemessen.

**Offen:**
- Tatsächlicher Winkel und Drehrichtung von oben gesehen
- Bereich zwischen 20° und 35° in beide Richtungen
- Gemessene Wiederholgenauigkeit (bisher nur Sichtprüfung an der Markierung), längerer Dauerlauf, gemessene Temperatur von Motor und Treiber, Kabelzug, endgültige Körperlast
- Referenzierung und Softlimits

Die 20° und die zehn Runden waren für diese Tests ausdrücklich freigegeben. Danach wurde die Regel in `FAHRGRENZEN.md` für den unteren Motor auf ±20° bei beaufsichtigten Tests gelockert. Für den oberen Motor gelten weiter die kleinen Teilfahrten.
