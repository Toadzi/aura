# LD2412S am Pi 5 · 22./23.12.2026

Aufbau: HLK-LD2412S direkt am UART des Pi 5, GPIO14 (TXD) und GPIO15 (RXD), `/dev/ttyAMA0`, 115200 Baud, `dtparam=uart0=on`. Sensor-TX geht an RXD, Sensor-RX an TXD. Vor dem Anschluss wurden am TX-Pin etwa 2,9 V gemessen. Versorgungsspannung und Stromaufnahme sind nicht dokumentiert.

## Ergebnisse

| Test | Ergebnis |
|---|---|
| Empfang, 20 s | 142 Messungen, etwa 7 pro Sekunde, keine verworfen |
| 60 s, Person verlässt zeitweise den Raum, vor der Korrektur | 427 Messungen, in der Ausgabe nie „niemand“. Zeiten der Abwesenheit nicht erfasst |
| Hintergrundkorrektur (Befehl 0x0B), Person draußen | nach 60 s beendet |
| Leerer Raum, 45 s, direkt danach | 319 von 319 Messungen „niemand“ |
| Person sitzt etwa 50 cm vor dem Sensor, 30 s | 213 Messungen, in der Ausgabe nie „niemand“, gemeldeter Abstand 150 bis 170 cm |
| `praesenz`, 15 s, Person am Platz | ein Ereignis `anwesend`, kein Flackern |

Einstellungen: [vorher](../../elektronik/radar/ld2412_einstellungen_vorher_2026-12-22.json), [nachher](../../elektronik/radar/ld2412_einstellungen_nachher_2026-12-22.json). Die auslesbaren Werte sind in beiden Dateien gleich.

## Nahbereich freigeschaltet (23.12.2026)

Mit den Ausgangswerten meldete der Sensor bei etwa 50 cm mindestens 150 cm. Zone 0 war abgeschaltet (`min_gate` 1), und Zone 1 hatte für ruhende Ziele die Schwelle 100. Eine Zone ist 75 cm tief.

Geändert ([Stand danach](../../elektronik/radar/ld2412_einstellungen_nahbereich_2026-12-23.json)), zurückgelesen und bestätigt:

| Einstellung | vorher | jetzt (Testwert) |
|---|---:|---:|
| `min_gate` | 1 | 0 |
| Zone 0 bewegt / ruhend | 0 / 0 | 35 / 40 |
| Zone 1 ruhend | 100 | 40 |

Schwelle 0 bedeutet maximale Empfindlichkeit, deshalb brauchte Zone 0 eigene Werte. Im 25-s-Test danach wechselte die Anzeige für das ruhende Ziel nach etwa 8 s von rund 150 auf meist 75 cm. Sitzposition in diesem Test nicht nachgemessen. Der Wert liegt näher an den 50 cm, ist aber keine genaue Abstandsmessung. `praesenz` gibt weiterhin keinen Abstand aus. In einer Diagnosemessung vor der Änderung war die Energie in Zone 0 durchgehend 0, in Zone 1 im Median 100.

**Mit diesen Werten ist der leere Raum noch nicht geprüft.** Die Messung mit 319 × „niemand“ gilt für die alten Schwellen.

## Einbauort (Empfehlung)

Vorn im mitdrehenden Rumpf, in einer metallfreien Zone seitlich neben der Kamera, wie im V12-Entwurf vorgesehen. Die UART-Leitung zum Pi überquert dann keine Drehstelle. Weil sich der Sensor beim Schwenken mitbewegt, müssen Radarwerte während und kurz nach einer Pan-Fahrt ignoriert werden (noch nicht umgesetzt). Halter und Platz sind nicht konstruiert.

## Keine Daten, 28.12.2026

In 12 s kam nur 1 Byte an, danach in je 3 s bei 115200, 256000 und 9600 Baud nichts. GPIO15 (RXD) lag bei 40 von 40 Abfragen auf 0, trotz Pull-up. Zwei Wiederholungen um 01:34 und 01:36 Uhr (12 V an): gleich, 0 Bytes. Am Aufbau wurde nichts verändert, UART-Einstellung und Pinbelegung am Pi sind in Ordnung. Ursache am 29.12.2026 gefunden: Der 5-V-Stecker des Radars war ab. Nach dem Einstecken liegt GPIO15 auf 1, in 15 s kamen 107 Messungen, keine verworfen. Ruhendes Ziel durchgehend bei 75 bis 81 cm gemeldet, Sitzabstand nicht nachgemessen.

## Erster Lauf mit Radar als Auslöser, 29.12.2026

`aufmerksam --radar 60`, beaufsichtigt, Person am Platz. Laut Programmausgabe:

- Das Radar meldete Anwesenheit, erst danach starteten Kamera und Motoren.
- Person bei +16,4° im Bild, Drehung auf +16,4°, danach Person bei −3,7° und damit in der Totzone.
- Ablauf beendet, Rumpf in der Mitte, Kopf abgesenkt, Treiber gesperrt, Kamera aus. Display 30 Bilder/s.

Beobachtung: Die Bewegung war gut, die Anfangsposition wurde wieder angefahren. Ein Startversuch davor brach nach der Radarmeldung und vor jeder Bewegung ab, weil er nicht mit der Umgebung `~/.venvs/aura-display` lief. Das Warten im leeren Raum ist damit nicht geprüft.

Die Nahbereichsschwellen haben die Unterbrechung der 5 V überstanden, `konfig lesen` stimmt mit dem Stand vom 23.12.2026 überein.

## Offen

- Leeren Raum mit den neuen Schwellen messen. Am 28.12.2026 vorerst zurückgestellt, weil AURA an wechselnden Orten steht. Ein falscher Radartreffer führt zu keiner Drehung, weil die Kamera die Person bestätigen muss, die Startfahrt des Kopfs läuft dann aber trotzdem.
- Abstand mit Maßband vergleichen.
- Der Wechsel zu `abwesend` kam seit dem 29.12.2026 im Webinterface auch am Sensor vor. Ob er jeweils stimmte, ist nicht abgeglichen.
- Ob die Hintergrundkorrektur gewirkt hat und einen Neustart übersteht, ist nicht belegt.
- `konfig einmessen` ist aus dem Testskript übernommen, in dieser Fassung aber noch nicht am Sensor gelaufen. `konfig lesen` ist geprüft.
- Am endgültigen Einbauort neu einmessen. Einfluss von Gehäuse, Rumpfdrehung und Motoren prüfen.
