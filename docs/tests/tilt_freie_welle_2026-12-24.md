# Oberer Motor mit freier Welle · 24.12.2026

Aufbau: AURA-ESP32-C6 per USB am Raspberry Pi 5 (`/dev/ttyACM0`), Protokoll-Firmware mit auf ±10° erweitertem Tilt-Bereich (vorher ±3°). Upload am 24.12.2026 per Hash verifiziert, 12 V dabei getrennt. Bei gesperrten Treibern lag 10° danach im erlaubten Bereich, 10,001° wurde abgelehnt. Befehle per Skript, Messungen und Beobachtung am Aufbau. Die Welle war frei, Kopf und Gabel nicht montiert. Der untere Treiber wurde nicht freigegeben.

**Motor:** STEPPERONLINE 17HE08-1004S, 23 mm hoch. Das entspricht der CAD-Annahme.

## Messwerte am oberen Treiber

| Messpunkt gegen GND | Wert |
|---|---|
| VM | 11,9 V |
| EN, Treiber aus | 3,2 V |
| VREF vorgefunden | 1,2 V |
| VREF eingestellt, alle Fahrten | **0,32 V** (rechnerisch rund 0,23 A RMS bei R110, Phasenstrom nicht gemessen) |

Vor der ersten Fahrt war die Polarität des Elkos (Minusstreifen an GND) zu kontrollieren. Die Prüfung nach den Fahrten ergab: Elko und Motorstecker passen.

## Fahrten

Einstellung: Übersetzung 1:1, 3200 Impulse pro Umdrehung, Richtung normal. 10° ergeben 88 Impulse, also 9,9°. „Schritte“ heißt zehnmal rund 1° mit Pause, dann genauso zurück.

| Uhrzeit | Motor | Fahrt | Beobachtung |
|---|---|---|---|
| 02:31 | 17HE08 | zügig +1,8° und +10°, je hin und zurück | springt eher von einer Richtung in die andere |
| 02:35 | großer Motor zum Vergleich | +10° in Schritten | wandert in zehn kleinen Schritten hin und zurück |
| 09:14 und 09:15 | 17HE08, neu angesteckt | +10° in Schritten | zehn kleine Schritte hin und zurück |
| 09:16 und 09:19 | 17HE08 | −10° in Schritten, danach zügig −10° | lief sauber |

Der ESP meldete in jedem Durchgang 88 Impulse hin, danach wieder 0, keinen Fehler und am Ende gesperrte Treiber. Er zählt nur Impulse.

**Zum Springen bei der ersten Fahrt:** Die Ursache ist nicht geklärt. Nach dem Umstecken trat es nicht mehr auf, auch nicht bei zügiger Fahrt. Ein Wackelkontakt am Motorstecker ist möglich. Der Stecker passt laut späterer Prüfung.

## Wiederholung 25.12.2026

17HE08, 12 V an. **Berichtigung:** Kopf und Rumpf waren, wie sich nachträglich zeigte, bereits montiert, aber noch nicht ganz fertig. Zuerst stand hier „freie Welle“, davon ging der Test vor der Fahrt aus. Gleiche Einstellung (1:1, 3200 Impulse/U). VREF nicht neu gemessen, zuletzt 0,32 V. Auf dem ESP lief die Protokoll-Firmware mit der noch nicht eingecheckten Tasterabfrage. Der Lauf folgte direkt auf den [Test des unteren Motors](pan_montiert_2026-12-24.md#wiederholung-25122026), dessen Treiber dabei wieder gesperrt war.

Fahrt in 1°-Schritten mit je 0,25 s Pause: +10° (88 Impulse, 01:23:03), 0° (01:23:07), −10° (−88 Impulse, 01:23:11), 0° (01:23:14). Kein Fehler, am Ende beide Treiber gesperrt.

**Beobachtung:** in Ordnung, beurteilt nach sauberen kleinen Schritten ohne Springen sowie auffälligen Geräuschen, Wärme oder Kabelzug. Winkel und Temperatur wurden nicht gemessen.

## Geste „ja“ 25.12.2026

Gleicher Aufbau wie bei der Wiederholung, also mit teilmontiertem Kopf (siehe Berichtigung dort), gleiche Einstellung. Mitte eingestellt und 12 V an. Durchgehende Schwünge statt einzelner Schritte: −9°, +4°, −7°, +2°, −4°, 0°. Rampe und Grenze der Firmware: 500 Impulse/s², höchstens 160 Hz (18°/s).

| Uhrzeit | Auslöser | Ergebnis laut ESP |
|---|---|---|
| 01:25:24 und 01:25:29 | einmaliges Skript, zwei Durchgänge | je 3,56 s, Position danach 0 |
| 01:27:50 | `python -m backend.aura_control.geste ja` | Position danach 0 |

Kein Fehler, am Ende beide Treiber gesperrt. Der untere Treiber wurde nicht freigegeben.

**Beobachtung:** Lauf um 01:27:50 in Ordnung, beurteilt nach sauberem, flüssigem Nicken und Rückkehr zur Mitte. Zu den beiden Durchgängen davor ist keine gesonderte Beobachtung festgehalten. Winkel und Temperatur wurden nicht gemessen. Offen ist, ob Minus am montierten Kopf nach unten zeigt.

## Offen

- Aderpaare des 17HE08 mit Ohmwerten, Drehrichtung, gemessener Winkel, Temperatur
- Stromgrenze und Haltemoment mit montiertem Kopf. 0,32 V sind nur für die freie Welle geprüft
- Verhalten nach dem Stopp: Ohne Haltestrom kann der Kopf absacken
- Endanschläge, Nullstellung, Softlimits und Kabelzug beim Neigen

**Nachtrag 25.12.2026:** Der teilmontierte Kopf bewegte sich bis ±9° flüssig, ohne Geräusche, ohne anzuschlagen und ohne heiß zu werden ([Emotionstest](ausdruck_2026-12-25.md)). Die offenen Punkte oben bleiben bestehen.

Am 24.12.2026 galt für den montierten Kopf noch die Grenze von 16 Impulsen. Seit dem 25.12.2026 erlaubt `FAHRGRENZEN.md` auch dort ±10°, nur beaufsichtigt.
