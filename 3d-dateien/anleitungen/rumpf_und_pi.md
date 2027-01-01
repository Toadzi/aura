# Rumpf und Pi 5 oberhalb der Drehscheibe

Variante **V12.4 W** für Winkelstecker, aktueller Stand. [Druckteile und Druckliste](../druckteile/oberbau/) · [STEP-Baugruppe](../baugruppen/AURA_V12_4_W_Oberbau.step) · [Explosionszeichnung](../explosionszeichnung/AURA_V12_4_W_Explosion.pdf)

![Massbild mit dem aufrecht eingebauten Pi 5 und AI HAT+](bilder/rumpf_einbau.png)

Das Massbild zeigt die Ausgangsversion V12.4. Die Variante W unterscheidet sich nur im Rumpf 24: Beide Seiten sind geschlossen, und der Kabelauslass sitzt hinten in der Mitte.

Der Pi 5 steht mit dem AI HAT+ auf einer herausnehmbaren Halterung über der schwarzen Drehscheibe. Im alten Modell lagen die Unterkanten des Halters und der Platine 15 bzw. 14 mm unterhalb der Scheibenoberseite. Dort liegen am echten Aufbau bereits Motor und Stecker. Der Abgleich des V12.3-Lochbilds mit der alten CAD-Scheibe konnte diese Kollision am realen Aufbau nicht ausschliessen.

## Kabelauslass und Winkelstecker

Die Seitenfenster für USB/LAN und den PCIe-Bogen entfallen. Der hintere Auslass sitzt mittig über den sieben Lüftungsschlitzen bei X = 0 und Z = 76 mm über der Scheibe. Zwischen Schlitzen und Auslass bleiben 7 mm. Der Prüfraum für die Leitung vom Pi ist ebenfalls zentriert. Die Ausschnittkontur ist 44 × 12 mm mit 4 mm Eckenradius. Die Kabel zum Kopf führen weiterhin innen durch den Deckel.

![Rückansicht des oberen Rumpfs](bilder/rumpf_rueckansicht.png)

Für die Passprobe den Träger mit den vorgesehenen Winkelsteckern und dem PCIe-Kabel von oben einsetzen. An den Deckellaschen bei Y = 7 bis 17 mm liegen zwischen Platinenrand und Lasche rechnerisch 7,5 mm pro Seite. Das ist nur die Engstelle beim geraden Einschub. Die Prüfkörper 37 und 38 reichen je 6,5 mm über die Platinenkante. Den tatsächlichen Überstand der Buchse samt Stecker, Kabelbogen und Platz zum Einstecken am Original prüfen. Die Kühlluft mit geschlossenen Seiten im Betrieb prüfen.

## Bezug und Höhen

Alle Masse in mm. Z = 0 liegt im STEP auf der Oberseite der Drehscheibe. Der Tisch liegt damit bei Z = −85. Der kupferfarbene Sockel und der weisse Ring in der Abbildung zeigen die ungefähre Form. Die alte, abweichende Motormechanik unter der Scheibe ist bewusst aus der STEP-Baugruppe herausgenommen.

| Höhe oder Abstand | Wert | Grundlage |
|---|---:|---|
| Tisch bis Oberseite Scheibe | 85 | Messung am Aufbau |
| Tisch bis Oberkante LED-Ring | ca. 19 | Ablesung am Foto, Kontaktstellen und Perspektive überprüfen |
| Überstand der Schürze nach unten | 62 | Entwurf. Unterkante 23 über Tisch, damit voraussichtlich 4 über dem Ring |
| Scheibe bis Unterkante Pi-Platine | 10 | V12.4, Grundschiene liegt direkt auf der Scheibe |
| Scheibe bis Oberkante Pi-Platine | 66 | 56 hohe Platine, hochkant eingebaut |
| Scheibe bis Deckelunterseite | 90 | 41 mehr als beim alten Rumpf. Die zweite Platte ist 4 dick |
| Scheibe bis Unterkante der zentralen Kabelhalterung | 76 | 14 unter dem Deckel. Die seitlichen Auflagen beginnen bei 80 |
| Tisch bis Deckelunterseite / Oberseite | 175 / 179 | CAD plus 85 |
| Tisch bis Kopfachse / Oberkante in Neutralstellung | 246 / 292 | CAD plus 85 |

Die 70 mm Mindestabstand beziehen sich auf die schwarze Scheibe und die zweite Plattform. Die zusätzliche Höhe berücksichtigt die nach unten ragende Kabelhalterung und den Steckerraum über der Platine. Bei 70 mm bis zur Deckelunterseite blieben unter der Kabelhalterung nur 56 mm.

## Was zuerst zu prüfen ist

1. **Sockel.** Den [12 mm hohen Prüfring](../passproben/Pruefring_Drehscheibe.stl) und [Schiene 34](../druckteile/oberbau/34_Grundschiene_1x.stl) am Original anhalten. Der Ring bildet die vier Rumpflaschen ab. Die Scheibenreferenz hat Ø 138 und ist 4 dick. Das äussere Vierlochbild liegt auf Ø 130. Die zwei separaten Pi-Bohrungen Ø 3,4 liegen bei X ±26 und Y +54, also 52 auseinander. Falls sie fehlen oder der Abstand abweicht, die neue Schiene vor dem Druck des Rumpfs anpassen. Aus den seitlichen Fotos lässt sich das Lochbild nicht bestätigen.
2. **Unterer Drehraum.** Vor dem grossen Druck die 62 mm von der Oberseite der Scheibe nach unten übertragen. An der Unterkante hat die Hülle innen etwa Ø 152,3, auf Scheibenhöhe etwa Ø 141,1. Motorrahmen, vorstehende Schrauben und die Kabel am Rand müssen beim Schwenken innerhalb des freien Raums bleiben. Der kurze Prüfring erfasst nur die Montagezone. Den tatsächlichen Ringspalt am höchsten Punkt kontrollieren. Die abgelesenen 4 mm sind ein rechnerischer Wert.
3. **Pi und HAT.** [Träger 30](../druckteile/oberbau/30_Pi5_Traeger_1x.stl) und [vier 4-mm-Distanzen 31](../druckteile/oberbau/31_Distanz_4mm_4x.stl) mit dem kompletten Stapel trocken zusammensetzen. Auf dem Foto steht der Messschieber bei etwa 22,5–23 mm. Die genaue Berührung der Messbacken und der höchste Aufbau sind nicht vollständig erkennbar. Vom Rücken der Platine bis zur vorderen Bauraumgrenze sind 29 mm reserviert. Rund 6 mm Differenz an der Messstelle sagen nichts über Steckerüberstände, Lötstellen oder Luftdurchsatz aus.
4. **Stecker und Leitungen.** USB und LAN zeigen von vorn nach links, GPIO nach unten. Beide Seiten sind geschlossen, deshalb sind Winkelstecker nötig. Hinten liegt oberhalb der Lüftung ein 44 × 12 grosser Kabelauslass. Die Teile 37 bis 39 im STEP sind Prüfräume, keine vermessenen Stecker. Vor dem Einbau die Lage mit dem echten USB-Stecker, dem PCIe-Flex und der Stromleitung vergleichen. Die mittlere Durchführung bleibt für die Leitungen zum Kopf verfügbar. Das CSI-Kabel der Kamera bleibt im Rumpf. Das nach hinten herausgeführte Anschlusskabel braucht bei Drehung ausreichend freie Länge und Zugentlastung.

![Grundschiene mit herausnehmbarem Halter und Montage von oben](bilder/pi_traeger.png)

## Montagefolge für die stromlose Passprobe

- **Zuerst die Grundschiene.** Auf der abgenommenen Scheibe 23 die Schiene 34 mit dem durchgehenden Balken nach hinten ausrichten. Zwei M3 × 10 von unten in die Schiene einsetzen. Die Köpfe stehen im Entwurf 3 mm unter der Scheibe. Ihre Bahn über Motor, Riemen und Leitungen am tatsächlichen Aufbau prüfen. Bei Kontakt nicht montieren.
- **Rumpf und Flansch.** [Rumpf 24](../druckteile/oberbau/24_Rumpf_H90_Seiten_geschlossen_1x.stl) mit vier M3 × 10 von unten anschrauben. Die [V12.3-Hinweise zum Schraubenkopf am Ausschnitt](gabelkappen_und_drehscheibe.md) gelten für die V11-Referenzscheibe weiter. Danach die Scheibe mit den drei inneren Schrauben am vorhandenen Flansch befestigen. Die Pi-Einheit bleibt dabei draussen.
- **Pi-Träger.** Die vier 4-mm-Distanzen zwischen Träger und Platinenrückseite setzen. Die zum HAT gehörenden Abstandhalter zwischen den Platinen beibehalten. Die nutzbare Länge der Befestigungen am realen Stapel kontrollieren. Das Lochbild des Trägers liegt gegenüber der Platinenmitte um 10 mm nach rechts versetzt. Halter mit Platine von oben einsetzen und mit zwei weiteren M3 × 10 von oben auf der Schiene sichern. Die 2,7-mm-Piloten sind keine fertigen Gewinde.
- **Leitungen und Kopf.** Den Pi ohne abstehende externe Stecker einsetzen. Das kurze PCIe-Kabel darf dabei nicht eingeklemmt werden. Falls es seitlich herausragt, den Einsetzweg mit dem realen Kabel zuerst testen. Leitungen erst danach anschliessen. Kabel, Kühlung und Deckelauflage kontrollieren. [Kopf und Gabel](gabel_und_welle.md) sowie [Rundkappen](gabelkappen_und_drehscheibe.md) bleiben ab Deckel 40 unverändert.

## Druck und Prüfung

Der Satz für den Oberbau umfasst 19 STL-Dateien für 24 Stück ([Druckliste](../druckteile/oberbau/00_Druckliste.txt)). Die erste Probe umfasst 30, 31, 34 und den separaten Prüfring. Die grosse Hülle benötigt eine Kontrolle der Überhänge, insbesondere an den Laschen. Die Passung von 43 und 44 ist kein Belastungsnachweis der Wellenklemmung.

Das CAD prüft im Nennmodell die neuen Teile gegen die Referenzscheibe, die Steckerreserven, den Kabelweg und die Nachbarteile. Der Halter samt Platinen- und Kühlkörperreserven wurde ohne externe Stecker in 15 Einsetzpositionen untersucht. Die drei Flanschachsen bleiben vor Einsetzen des Pi zugänglich. Unterbau, Kabelbiegung, realer Steckerzugang, Schraubenhalt, Kühlung, Balance, Motorlast, Druck und Bewegung am Original bleiben ungeprüft.

**Quellen.** Die [mechanische Zeichnung des Raspberry Pi 5](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008347-DS-1-raspberry-pi-5-mechanical-drawing.pdf) liefert 85 × 56, Lochbild 58 × 49 und 3,5 Randabstand zur ersten Lochmitte als Referenz. Die [Produktseite des Raspberry Pi AI HAT+](https://www.raspberrypi.com/products/ai-hat/) beschreibt den 26-TOPS-Aufbau mit Abstandhaltern und Kühleroption. Die Gehäusekonturen, Halter, Steckerfreiräume und HAT-Volumen sind Entwurfsmasse.

