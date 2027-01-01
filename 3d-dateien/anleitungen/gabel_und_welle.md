# Kopf an der Gabel

[Druckteile](../druckteile/oberbau/) · [Passproben](../passproben/) · [Wellenklemmung im Schnitt](bilder/wellenklemmung.png)

Die Anleitung beschreibt Kopf, Gabel und Lagerung. Die Arme 41 haben im aktuellen Stand zusätzlich runde Köpfe für die [Gabelkappen](gabelkappen_und_drehscheibe.md), die Montage bleibt gleich.

Die beiden **Lager 42 tragen die Schale**. Der obere NEMA sitzt innen rechts und ist mit der Schale verschraubt. Seine D-Welle steckt durch den hohlen Lagerzapfen und wird aussen an der rechten Gabelwange festgeklemmt. Wenn der Motor arbeitet, bewegt sich sein Gehäuse mit dem Kopf. Die Welle bleibt relativ zur Gabel stehen. Die linke Seite läuft frei im zweiten Lager.

![Gabel und Montagefolge](bilder/gabel.png)

## Montage am stromlosen Prüfstand

Rechts und links gelten von vorn mit Blick auf das Display. Alle Längen sind in mm. Dies ist ein Passprototyp. Die Montagefolge setzt passende, fluchtende Teile und geprüfte Verschraubungen voraus.

1. **Passprobe vor dem grossen Druck.** Zuerst [Wand mit Zapfen](../passproben/Probe_Welle.stl), [Lagersitz rechts](../passproben/Probe_Lager.stl), [Sattel 43](../druckteile/oberbau/43_V_Sattel_1x.stl) und [Backe 44](../druckteile/oberbau/44_Druckbacke_1x.stl) prüfen. Die Proben sind Ausschnitte der neuen Schale und Wange. Rundheit, Spiel, Kanten, Schrauben und Muttern am echten Lager und Motor kontrollieren. Bei Klemmen abbrechen. Die Nennmasse enthalten keine druckerspezifische Passung.
2. **Füsse 46 montieren.** Je zwei M3-Muttern von oben in die Schlitze der Füsse einlegen. Die kurzen Führungsansätze zeigen nach aussen. Je zwei M3 × 20 von oben durch Fuss und Deckel 40 in die vorbereiteten Aufnahmen von 24 führen. Die Ø-2,7-Piloten im bisherigen Rumpf sind noch keine fertigen Gewinde. Gewindeausführung und Tragfähigkeit vor dem Aufbau klären. Die Füsse zuerst befestigen, weil der Kopf den Zugang von oben verdeckt.
3. **Motor einsetzen.** Bei offener Front den Motor von vorn einschieben und dann nach rechts durch den Hohlzapfen führen. Den Zentrierbund in die Tasche setzen. Von der Aussenseite vier M3 × 4 durch die Schale in den Motor führen. Gewindeeingriff am Original prüfen. Die Fläche der Welle bei waagrechtem Kopf nach oben ausrichten. Leitungen durch Kragen 45 und die Schalenöffnung führen. Den freien Bogen für die Neigung erhalten. [Display und Kabelweg](display_und_kabel.md) bleiben erhalten. Die drei Kabelkörper im STEP zeigen Platzbedarf, keine konfektionierten Anschlüsse.
4. **Arme 41 vorbereiten.** In die rechte Wange von innen die zwei Muttern 72 für den Sattel einlegen. Sattel 43 mit den seitlichen Schrauben 71 lose ansetzen. Die zwei Muttern 74 unten am Sattel beim späteren Ansetzen der Backenschrauben festhalten. Je ein Lager 42 von innen bis zum äusseren Absatz in jede Wange setzen. Innen- und Aussenring beim Fügen passend abstützen.
5. **Kopf mittig abstützen.** Beide Arme seitlich auf die integrierten Zapfen der Schale 50 schieben. Die rechte Welle läuft dabei über die offene V-Nut. Unten greifen die Führungsansätze der Füsse in die Armbohrungen. Jeden Arm von aussen mit zwei M3 × 16 an den eingelegten Muttern 49 befestigen. Die Arme dürfen die Lager nicht gegeneinander verspannen. Vor der Klemmung Freigang und Axialspiel kontrollieren.
6. **Welle klemmen.** Den Sattel an der Welle ausrichten. Die Schrauben 71 seitlich sichern, ohne die Welle aus ihrer Achse zu drücken. Druckbacke 44 von oben auf die D-Fläche legen. Die beiden Schrauben 73 gleichmässig in die Muttern 74 eindrehen. Die Backe muss an der Fläche anliegen, mit Restspalt zum Sattel. Bei Schiefstand, Zwang oder Reibung lösen und Passung korrigieren.
7. **Von Hand prüfen.** Bei abgestecktem Motor und abgestütztem Kopf Welle und Sattel mit einem gemeinsamen Strich markieren. Langsam wenige Grad neigen. Der Strich muss deckungsgleich bleiben, beide Lager müssen frei laufen. Auf Reibung, Versatz und Kabelzug achten. Vor dem Zerlegen wieder abstützen und zuerst die Backe lösen.

![Sattel und Backe rechts](bilder/wellenklemmung.png)

## Was den Kopf seitlich hält

Die angeformten Zapfen Ø 20 führen die Innenringe. Die Schultern Ø 22 an der Schale begrenzen die Bewegung nach links und rechts. In den verschraubten Armen halten Absätze mit Ø 25,2 Durchlass die Aussenringe nach aussen. Der linke Arm benötigt keine Klemmung. Die Schultern lassen vor der Wellenklemmung rechnerisch je 0,20 mm Luft, insgesamt 0,40 mm zwischen den Anschlägen. Die Welle axial spannungsfrei klemmen. Das reale Lagerspiel und die Axialkraft auf das Motorlager sind nicht bestimmt.

Das [JTEKT-Datenblatt 6704 2RS](https://koyo.jtekt.co.jp/en/products/detail/?pno=6704+2RS) nennt 20 × 27 × 4, einen inneren Anlage-Ø ab 21,6, äusseren Anlage-Ø bis 25,4 und maximal 0,2 Eckradius. Das CAD zeigt vereinfachte Ringe. Sitz, Dichtungsfreiheit, Kanten und axiale Sicherung müssen mit dem tatsächlich eingesetzten Lager geprüft werden.

## Bauteile und Entwurfsmasse

| Bauteil | Anzahl | Ausführung im CAD |
|---|---:|---|
| 50 Schale mit Zapfen | 1 | Eine Einheit mit beiden Hohlzapfen, Durchlass Ø 12, rechte Bundtasche Ø 22,5 × 2,5 |
| 41 Wangen und 46 Füsse | je 2 | Getrennt montierbar, links und rechts verschieden |
| 42 Lager | 2 | 6704 2RS, Nennsitze Ø 20 und Ø 27 |
| 43 Sattel und 44 Backe | je 1 | V-Nut 120°, 1,4 Restspalt bei nominaler Welle |
| 51 Motorschrauben | 4 | M3 × 4, rechnerisch 2,1 Eingriff bei 1,9 Restwand. Halt noch nachzuweisen |
| 47 Fussschrauben | 4 | M3 × 20, rechnerisch 6 Eingriff unter dem Deckel |
| 48 Arme, 71 Sattel, 73 Backe | 4 + 2 + 2 | M3 × 16 mit je einer M3-Mutter, insgesamt 8 Muttern |
| 40, 45, 55, 61, 62 | je 1, Steg 62 zweimal | Unverändert aus V12.1. Frontbefestigung siehe dort |

Die CAD-Hüllen beruhen auf [Zylinderschrauben nach DIN 912](https://www.tme.eu/Document/c1d485d26702b56da64e9f6b6fd1b7ed/8278563.pdf) und [Sechskantmuttern nach DIN 934](https://www.transhow.net/PDF/DIN934.pdf). M3-Kopf Ø 5,5 × 3, Innensechskant 2,5, Mutter SW 5,5 × 2,4. Die Taschen mit SW 5,8 und die Durchgänge Ø 3,4 sind Entwurfsmasse. Keine echten Gewindegänge modelliert. Die Kerne in Gewindebohrungen dienen nur der Kollisionsprüfung.

Grundlage ist die [Motorzeichnung](motor_oben.md) zum 17HE08-1004S. Die Welle hat Ø 4,988 bis 5,000 und ein Mass über die Abflachung von 4,5 ± 0,1. Die Abflachung ist 17 ± 0,25 lang. Die Zeichnung identifiziert die geplante Variante. Den tatsächlich montierten Motor noch abgleichen.

| Wellenüberstand ab Motorfront | Axiale Überdeckung V-Nut | Axiale Überdeckung Druckbacke |
|---:|---:|---:|
| 19 | 7 | 4,7 |
| 20 | 8 | 5,7 |
| 21 | 9 | 6,7 |

Diese Längen beschreiben die geometrische Überdeckung vor Abzug einer möglichen Endfase. Sie erlauben keine Aussage zum übertragbaren Drehmoment. Die Kappen und losen Zapfen aus V12.1 entfallen. Die Teilenummern 43, 44 und 51 haben hier neue Bedeutungen. Die alte Schale und die bisherigen Gabelarme passen nicht zu dieser Montage.

## Prüfung und Grenzen

- Im Nennmodell keine Überschneidung über 0,001 mm³ bei neun geprüften Neigungen von −12° bis +12°. Kleinster Abstand zwischen Schale und Fussschraubenköpfen in diesen Stellungen rund 2,93 mm. Die Stichproben sind keine Bewegungsfreigabe.
- Zwölf Motorpositionen ohne Stecker, sechs Frontpositionen, neun seitliche Positionen pro Arm und fünf Positionen der Backe geprüft. Gerader Werkzeugzugang für 16 Schrauben mit Ø 4 × 70 im jeweiligen Montagezustand geprüft. Handraum, Bitaufnahme und vollständige Schraubwege sind offen.
- **Nur für Pass- und Handversuche.** Die seitliche Klemmung kann bei Achsversatz die Motorwelle belasten. Druckkriechen, Schraubenvorspannung, Restwand an Muttern, Kabelbewegung, Lagerpassungen und Lasten am auskragenden Fuss sind offen. Für den angetriebenen Versuch Sattel und Backe vorzugsweise in Metall auslegen und gegen das erforderliche Drehmoment prüfen. Schwerpunktslage, Referenzierung, mechanische Anschläge, Softlimits und Klemmstellen vor Motorbetrieb klären. Keine Firmware geändert und kein Motor angesteuert.
