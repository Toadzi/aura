# Personenerkennung und erste Drehung zur Person · 25.12.2026

Aufbau: USB-Kamera (0c45:636d, `/dev/video0`) fest im drehenden Rumpf, kopfüber montiert. Hailo-8 am Pi 5, HailoRT 4.23.0, Modell YOLOv8s (640 × 640). Unterer Motor wie im [Pan-Protokoll](pan_montiert_2026-12-24.md). Programme und Bedienung: [`backend/README.md`](../../backend/README.md#person-mit-der-kamera-finden).

Jeder Kamera- und Motorlauf war einzeln freigegeben. Bilder wurden nur im Arbeitsspeicher ausgewertet, nicht gespeichert. Es wird niemand identifiziert.

## Erkennung ohne Motor

| Messung | Ergebnis |
|---|---|
| Auswertung | 601 Bilder in 20 s, 30,0/s, entspricht der Kamerarate |
| Chip | 10,3 ms je Bild (Median) |
| Prozessor | 59 % eines Kerns samt ffmpeg |
| Person erkannt | in 561 von 601 Bildern |
| Danach | 56 °C, `throttled=0x0` |

- In diesem Lauf wechselte das gewählte Ziel zwischen zwei Stellen im Bild. Die Ursache ist nicht geklärt.
- Zweiter Lauf, 22 s, eine Person in etwa 80 cm Abstand: großes Ziel über 40 bis 66 % der Bildbreite, zeitweise ein zweites kleines Ziel am unteren Bildrand.
- Live-Vorschau mit Rahmen: Der Rahmen des gewählten Ziels lag auf der Person. Das Bild stand auf dem Kopf und wird seitdem in der Software um 180° gedreht.

## Schritt 1: Drehrichtung und Bildwinkel

`drehtest messen`, Person sitzt still, Bilder nur im Stillstand:

| Rumpf | Person, Anteil der Bildbreite von links |
|---|---:|
| Mitte | 0,520 |
| +5° | 0,457 |
| −5° | 0,578 |
| wieder Mitte | 0,529 |

Daraus: Plus dreht nach rechts im Bild. Bildwinkel rund **82°** horizontal, hochgerechnet aus ±5° nahe der Bildmitte. Am Bildrand ist er ungeprüft. Die Herstellerangabe für die vermutete Kamera (148°) passt nicht dazu. Die Fahrt war in Ordnung.

## Schritt 2: einmal zur Person drehen

`drehtest person`, Grenze ±10°:

| | |
|---|---|
| Person vor der Drehung | −5,9° (links im Bild) |
| Drehung | −5,9° |
| Rest danach | −0,5°, kein Nachstellen nötig |
| Ende | Rückfahrt zur Mitte, Treiber gesperrt, Kamera aus |

Endstellungen beruhen auf den gezählten Impulsen, nicht auf einer Winkelmessung. Die Kamera drehte sich sanft und ging wieder zur Mitte.

## Ablauf: AURA macht auf sich aufmerksam

`aufmerksam`, beide Motoren, Display, Licht, Kamera und Chip gleichzeitig, Grenze unten ±20°, Nicken bis ±4°:

| | Lauf 1 | Lauf 2, Person seitlich |
|---|---|---|
| Person vor der Drehung | +0,1° | +24,1° (rechts im Bild) |
| Drehung | keine, unter 5° | +20,0° (Grenze) |
| Rest danach | – | −0,3° |
| Display | 30 Bilder/s | 30 Bilder/s |
| Ende | Mitte, Treiber gesperrt, Kamera aus | ebenso |

- Nach Lauf 1: alles in Ordnung, auch die Bewegungen. Nach Lauf 2: alles ruhig, Motoren leise mit sanften Bewegungen, Nicken vorhanden, roter Punkt sichtbar.
- In Lauf 2 wären rechnerisch 4,1° Rest zu erwarten gewesen. Ursache der Abweichung offen, möglich sind ein ungenauer Winkel abseits der Bildmitte oder eine Bewegung der Person.
- Nach beiden Läufen 51 °C und `throttled=0x0`.

## Automatische Tests

12 Tests für Bildweg und Zielauswahl, 13 Tests für die Drehung, 11 Tests für den Ablauf, bestanden. Die Drehung läuft dabei gegen die echte Firmware in der Simulation: beide Richtungen, Nachstellen, Grenze ±10°, Zielverlust, Zielsprung, falsche Richtung und Kameraausfall.

## Bekannte Probleme

- HailoRT 4.23.0 stürzte beim Freigeben des Chips zeitweise ab oder hing, weil ein interner Faden noch arbeitete. Mit 0,3 s Pause davor liefen 25 von 25 Durchgängen sauber.
- Der Hailo-Treiber musste für Kernel 6.18.65 neu gebaut werden. Nach einem Kernel-Update ist das wieder nötig, DKMS ist nicht eingerichtet.
- Der Treiber löst auf diesem Kernel Warnungen aus (`find_vma` ohne Sperre in `hailo_vdma_buffer_map`). Auswirkungen im Dauerbetrieb sind nicht geprüft.

## Offen

- Nachstellen und Zielverlust am echten Aufbau, Wiederholungen.
- Mehrere Personen, wenig Licht, größere Abstände, Bildwinkel am Rand.
- Sichtbarer Kamerastatus auch bei Vorschau und Drehtest, bisher nur im Ablauf und im Webinterface (roter Punkt auf dem Display).
- Kopplung an das Radar: erledigt am 29.12.2026 ([Radarprotokoll](radar_ld2412_pi5.md#erster-lauf-mit-radar-als-auslöser-29122026)).
- Bereich über ±20°, Referenzierung für unbeaufsichtigten Betrieb.
