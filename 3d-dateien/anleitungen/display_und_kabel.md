# Displayhalterung und Leitungen

[Motorzeichnung 17HE08-1004S und Prüfdruck der rechten Seitenwand](motor_oben.md) mit Wellenüberstand, Kappenabstand und Platz für den Kabelabgang.

[Druckteile](../druckteile/oberbau/) · [Explosionsansicht](bilder/display_aufbau.png) · [Offener Kopf](bilder/kopfschale_offen.png)

![Display und Kabel von hinten](bilder/display_von_hinten.png)

Die Anschlusslasche zeigt **von vorn nach links**, auf die motorfreie Seite. Von hinten ist die Lasche rechts im Bild. Die Grafik im Display muss entsprechend um eine Vierteldrehung korrigiert werden.

## Abgeleitete Masse

Grundlage sind die gemessenen 30 mm an der Lasche und zwei Fotos des Moduls. Gemessen wurde in der hochkant orientierten Rückansicht mit 3024 × 4032 Pixeln. Die Breite der blauen Lasche zwischen den Zeilen 2900 und 3380 liegt meist bei 1338 Pixeln. Daraus folgen rund 44,6 Pixel/mm. Der Ellipsenfit der äusseren blauen Kontur oberhalb der Lasche liefert die Mitte (1447, 1764). Die Mittelpunkte der Kupferringe liegen bei (920, 3080) und (1973, 3079). Die Unterkante liegt nahe Zeile 3418.

| Grösse | Bildmessung | Auswertung |
|---|---:|---:|
| Laschenbreite | 1338 px | 30 mm vorgegeben |
| Platine quer / hoch, runder Teil | 2566 / 2580 px | ca. 57,5 / 57,8 mm |
| Gesamthöhe mit Lasche | 2939 px | ca. 65,9 mm |
| Mitte der Platine bis Laschenende | 1654 px | ca. 37,1 mm |
| Bohrungen Mitte–Mitte | 1053 px | ca. 23,6 mm |
| Lochreihe bis Unterkante | 339 px | ca. 7,6 mm |
| Öffnung der beiden Löcher | je nach Ansicht ca. 70–100 px | Grössenordnung 2 mm, Schraubengrösse offen |
| Mitte der Lötaugen bis Unterkante | 156 px | ca. 3,5 mm |
| Zehn Kontakte von Mitte zu Mitte über neun Abstände | 1015 px | ca. 2,53 mm je Kontakt |

Die Messung verwendet einen lokalen Massstab. Perspektive, Objektivverzeichnung und verdeckte Kanten begrenzen ihre Genauigkeit. Die Form der Öffnungen ist auf beiden Fotos durch Schatten und die Innenwand der Bohrungen verzerrt. Das Lochbild dient nur der Darstellung. Die Stege benötigen keine Schrauben durch die Platine.

[GoldenMorning](https://goldenmorninglcd.com/tft-display/2.1-inch-360x360-gc9b72-t210b10-c12-04/) führt das Panel T210B10-C12-04 mit 360 × 360 Pixeln und GC9B72. Ein [Vergleichsmodul mit gleichem Platinenaufdruck](https://lewandowscy.pl/wyswietlacz-lcd-tft-okragly-21-360x360-spi-10-pin-gc9b72-%28ard-tft210-10p%29.html) ist mit Ø 59 mm Platine, Ø 56 mm Display, 6 mm Tiefe und 2,54 mm Raster angegeben. Die Differenz von rund 1,5 mm zwischen Querablesung und Händlerdurchmesser ist ein Grund für eine anpassbare Aufnahme. Für die CAD-Referenz 57 wurde der grössere Durchmesser gewählt. Die Aufteilung von Glas, Leiterplatte und Bauteilhöhen ist schematisch. Tiefe, Versatz zur aktiven Fläche und Stecker lassen sich aus diesen Fotos nicht verlässlich messen.

## Erst die kleine Passprobe

1. **Nur 61 drucken.** In Millimetern bei 100 % importieren. Die offene Seite der Tasche zeigt im STL nach oben. Den losen Rahmen mit der Frontseite auf eine saubere, weiche Unterlage legen. Modul stromlos von hinten einlegen, Lötleiste auf der offenen Seite. Die Tasche hat Ø 60,8 mm, 7 mm Tiefe und einen 32 mm breiten Auslass. Bei Widerstand abbrechen. Die Flexfolie darf weder eingeklemmt werden noch auf einer scharfen Kante aufliegen.
2. **Fenster und Zentrierung prüfen.** Die kreisrunde Öffnung im Rahmen misst Ø 54,4 mm. Die umlaufende Auflage darf nur den inaktiven Rand berühren. Von vorn prüfen, dass das Bildfeld frei bleibt. Spiel am Platinenumfang mit dünnen, lösbaren, isolierenden Beilagen ausgleichen. Bei Versatz zur aktiven Fläche die Lage entsprechend korrigieren. Den Abstand bis zur Stegauflage am unbestückten Platinenrand messen. Die Dicke der rückseitigen Bauteile allein bestimmt diesen Abstand nicht.
3. **55 und zweimal 62 drucken.** Bei 55 liegt die Sichtseite unten. Das V12-Fenster 56 (Ø 59,2 × 1,8 mm) von hinten in die Front einlegen. Dann 61 mit dem schmalen Rand zum Fenster über die vier Dome schieben und Display einlegen. Zwei identische Stege 62 halten den Rahmen und begrenzen das Modul nach hinten. Unter den Stegen auf freien Platinenflächen weiche isolierende Pads nach dem gemessenen Spalt vorsehen. Keine Last auf Bauteile, Glas oder Flexband geben. Das Modul darf weder klappern noch unter Druck stehen. Je zwei M3 × 10 pro Steg sind für die Pilotbohrungen Ø 2,5 mm vorgesehen. Gewindebildung und Schraubenlänge am Druck prüfen.
4. **Erst danach den Kopf ergänzen.** Neue Teile 40, 45, 50 verwenden. In 50 sitzen vier Auflagen. Die Front 55 von vorne mit vier M3 × 12 durch die Ø 3,4-mm-Löcher ansetzen. Die Ø 2,7-mm-Pilotbohrungen sind 11 mm tief. Auch hier sind Schraubentyp und Halt im realen Material zu prüfen. Für die Schale in der gelieferten Drucklage Stützen insbesondere an den inneren Auflagen und der Kabelbefestigung prüfen. 40 liegt auf der Deckeloberseite, 45 auf der Unterseite. Die sechs STL-Typen betreffen die Änderungen an V12. Fenster, LED-Teile, Schrauben, Pads und Leitungen sind separat nötig. Die Befestigung der LED-Baugruppe, des Kragens und der Tilt-Naben ist im Gesamtentwurf weiterhin offen.

![Reihenfolge der Frontteile von hinten](bilder/display_aufbau.png)

## Wie die Leitungen nach oben kommen

- **Fuss → Drehplattform 23.** Von hinten in die vorhandene Kabelwanne 06, dann mittig durch die Hohlwelle 12 mit Ø 14 mm freiem Nennquerschnitt. Die untere Beleuchtung und der untere Motor bleiben am Fuss. Nur Leitungen, die von der festen zur drehenden Seite müssen, durch die Welle führen. Grosse Stecker bei Bedarf erst nach dem Durchführen montieren. Kanten schützen und eine eigene Bewegungsreserve für Pan im Rumpf vorsehen. Nichts durch Riemenraum oder Drehspalt führen. Pi 5 und Kamera sitzen zusammen im Rumpf. Ihr CSI-Kabel bleibt dort.
- **Rumpf → Deckel.** Die Leitungen für Display, oberen LED-Streifen und oberen NEMA im Rumpf zusammenführen. An der Unterseite von 40 die Leitungen am Steg mit den zwei Schlitzen befestigen. Die Öffnung in 40 und im Kragen 45 misst nominal 32 × 22 mm. Der Steg nimmt am hinteren Rand unter dem Deckel einen Teil des Raumes ein. Vor dem Verschrauben des Deckels einfädeln.
- **Deckel → Kopf.** Locker durch den abgerundeten Kragen und das auf 30 × 36 mm erweiterte Bodenfenster von 50 führen. Dort das Bündel nach oben zur zweiten Zugentlastung an der Rückwand auf Höhe der Neigeachse führen. Beide Halter haben je zwei 3,2 × 4,8 mm grosse Durchzüge für eine passende weiche Bindung. Die freie Strecke dazwischen bildet einen Bogen. Er bewegt sich beim Nicken. Erst hinter der oberen Halterung verzweigen die Leitungen zur Lötleiste, zum oberen Licht und zum Stepper. Die kurze Flexfolie des Displays bleibt am Modul. Für die demontierbare Front zusätzlich Reserve hinter der oberen Befestigung lassen.
- **Stromlos testen.** Kabel so führen, dass sie auch bei abgenommener Front keinen Zug auf die Anschlüsse ausüben. Abgestützten Kopf mit gelöster Wellenklemmung langsam von Hand in beide Richtungen neigen, danach Pan getrennt prüfen. Bei Zug, Reibung oder Quetschung sofort stoppen. Den Test mit aufgesetzter Front wiederholen. Keine motorische Freigabe.

![Kopf ohne Front, Blick auf Kabeldurchführung und oberen Haltepunkt](bilder/kopfschale_offen.png)

## Was geprüft ist

- Mechanik · 31 Körper des Unterbaus mit V11 abgeglichen. Die Front lässt sich in sechs untersuchten Stellungen gerade ansetzen. Vier Schraubachsen je Verbindung geprüft. Zwischen Rahmen und LED-Steg bleiben 1,2 mm. Fünf Neige- und drei Pan-Stellungen aus der V12-Prüfung. Sechs STL-Netze auf geschlossene Oberfläche, Orientierung, Zusammenhang, Z0, Masse und Volumen geprüft. Kein realer Druck oder Slicer-Test.
- Kabelmodell · Ø 13,6-mm-Prüfzylinder von Z 15 bis 91 mm frei. Die farbigen CAD-Leitungen beginnen im Rumpf bei Z 91 mm. Drei parallele Prüfstränge Ø 3 mm mit rund 80 mm freier Bogenlänge zwischen den beiden Haltern wurden geometrisch von −12° bis +12° in 2°-Schritten geprüft. Die engste modellierte Reserve im Bodenfenster in Vorwärts-/Rückwärtsrichtung beträgt rund 2,5 mm. Die 80 mm sind **keine Zuschnittlänge**. Der Verlauf stellt mögliche Bogenformen dar. Das tatsächliche Bündel muss für Querschnitt, Biegeradius, Lebensdauer und seine Form unter Bewegung separat geprüft werden. Farbige Enden bezeichnen Zielbereiche und keine elektrischen Anschlusspunkte. Kabelbinder, Stecker, Lötstellen und Führung der einzelnen Adern sind nicht modelliert.
