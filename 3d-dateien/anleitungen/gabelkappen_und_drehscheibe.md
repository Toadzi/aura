# Runde Gabelkappen und Anschluss an die Drehscheibe

[Druckteile](../druckteile/oberbau/) · [Kopf und Gabel](gabel_und_welle.md) · [Rumpf und Pi](rumpf_und_pi.md)

## Gabel

![Linke und rechte Seite mit abnehmbaren Kappen](bilder/gabelkappen.png)

An jeder Seite verdeckt dieselbe runde Kappe die Neigeachse. Rechts bleibt darunter die [Wellenklemmung](gabel_und_welle.md) erhalten. Der neue Rand der Arme reicht nach innen bis vor die Motorschrauben. Die Schrauben unten an den Gabelfüssen bleiben für die Montage frei. Die Kappen sind reine Verkleidungen und tragen keine Last.

| Teil | Stück | Ausführung |
|---|---:|---|
| [41 links](../druckteile/oberbau/41_Gabelarm_links_1x.stl) und [41 rechts](../druckteile/oberbau/41_Gabelarm_rechts_1x.stl) | je 1 | Beide Arme erhalten einen runden Kopf Ø 54 mit Innenrand und zwei Taschen. Nur rechts gibt es Befestigungen für den Sattel. |
| [75 Kappe](../druckteile/oberbau/75_Rundkappe_2x.stl) | 2 | Ø 48,6, ab Armfläche 14 tief, mit Führungen insgesamt 14,9. Der gleiche Druck passt beidseits. |
| 76 und 77, runde Magnete | 8 | Vorgesehener Bauraum je Ø 5 × 2. Zwei Magnete im Arm und zwei in der Kappe pro Seite. Keine Magnete mitdrucken. |

Beim Druck der Arme die nach unten offenen Taschen und Absätze im Slicer auf Stützbedarf prüfen.

1. Zunächst rechts einen Arm und eine Kappe trocken anpassen. Die beiden Führungen haben Ø 6,9, die Gegenbohrungen Ø 7,3. Führungsabstand 35. Magnettaschen Ø 5,2 × 2,1. Das sind Entwurfsmasse in mm. Druckabweichungen, Klebstoff und reale Magnetmasse vor dem Einsetzen prüfen.
2. Die Arme nach der [Gabelanleitung](gabel_und_welle.md) montieren. Die Klemmung zuerst ausrichten. Den Kopf stromlos abstützen und vorsichtig von Hand bewegen. Der innere Rand darf die Schraubenköpfe auch bei axialem Spiel nicht streifen.
3. Gleiche Polarität an den beiden Armen nach aussen, entgegengesetzte an den beiden Kappen nach innen vorsehen. So bleiben die Kappen austauschbar. Erst nach der Polprobe die Magnete jeweils in ihren Taschen sichern. Nominal sind 0,2 mm Luft zwischen den Magnetflächen vorgesehen. Vor dem Anbringen festen Sitz und Aushärtung prüfen.
4. Beide Kappen von der Seite gerade ansetzen. Prüfen, dass sie plan anliegen und sich bei Bewegung nicht lösen. Zur Wartung axial abziehen. Haltekraft, Magneteinfluss und Lauf unter Last sind offen.

Der kleinste CAD-Abstand von der rechten Kappe zur Klemmung ist 0,959 mm. Im Nullstand liegen zwischen Wange und Motorschrauben mindestens 0,930 mm und zwischen Wange und Schale 0,55 mm. Geprüft wurden neun axiale Kappenpositionen, der Einschub beider Arme und neun Neigewinkel von −12° bis +12°. Das sind Geometrieprüfungen, keine mechanische Freigabe.

## Unteres Gehäuse

![Vier Schrauben an der V11-Plattform und Montage von unten](bilder/drehscheibe.png)

**Der Rumpf 24 passt im CAD auf die [Drehscheibe 23](../druckteile/sockel/23_Drehplattform_1x.stl).** Der Montagestand des realen Druckteils lässt sich daraus nicht ablesen. Die Masse unten wurden am Kurzrumpf V12.3 geprüft, die vier Schraubachsen hat V12.4 W übernommen.

| Merkmal | Ergebnis in mm |
|---|---|
| Scheibe | Ø 138, Dicke 4 |
| Vier äussere Schraubachsen | Lochkreis Ø 130, Winkel 45°, 135°, 225°, 315° |
| Mittenabstand | 91,92 zwischen Nachbarn, 130 gegenüber. X und Y jeweils ±45,962 zum Zentrum. |
| Bohrungen | Scheibe Ø 3,3, Rumpf Ø 2,7 Pilotbohrungen mit 8 Tiefe |
| Geometrischer Abgleich | Vier deckungsgleiche Achsen in STEP. Abweichung im separaten STL-Vergleich unter 0,001 je Achse. |
| Aussen, von unten | 4 × M3 × 10, bei 4 Scheibendicke nominell 6 Eingriff und 2 Resttiefe |
| Innen, von oben | 3 × M2,5 × 8 mit kleinen Unterlegscheiben bis Ø 5,2 auf Lochkreis Ø 25 in Flansch 13 |

**Montage bei bereits angebauter Scheibe.** Aufbau stromlos abstützen, Leitungen entlasten und die drei mittleren Flanschschrauben lösen. Die Scheibe abnehmen. Am fertig montierten Sockel versperren Bodenplatte und Fuss den geraden Zugang zu den vier äusseren Schrauben.

1. Den Rumpf zum Elektronikausschnitt der Scheibe ausrichten. Die vier Pilotbohrungen müssen für die gewählte M3-Verschraubung vorbereitet sein. Sie enthalten im CAD keine fertigen Gewinde. Bei abgenommener Scheibe alle vier M3 × 10 von unten ansetzen, Sitz prüfen und gleichmässig über Kreuz anlegen.
2. Beim verwendeten Zylinderkopf Ø 5,5 ragt hinten auf jeder Seite ein Segment um 0,288 mm in die Öffnung. Je 96,87 % der idealen ringförmigen Auflagefläche liegen auf der Scheibe, vorn jeweils 100 %. Die Schraubenköpfe kollidieren im CAD mit keinem anderen Bauteil. Reale Schraubenauflage, Gewindehalt, Platine und Kabel am Ausschnitt prüfen. Der Flächenanteil ist kein Festigkeitsnachweis.
3. Leitungen durch die Hohlwelle führen, vormontierte Einheit auf den Flansch setzen und oben offen lassen. Die drei inneren Schrauben von oben einsetzen. Die [Flanschbefestigung](pan_antrieb.md) bleibt erhalten. Erst danach Deckel und Kopf montieren.

Geprüft sind die Einsetzwege der nackten Scheibe und der vormontierten Einheit in diskreten Positionen, der gerade Zugang von unten vor der Montage und ein Ø-5,2-Freiraum über jeder Flanschbohrung. Rumpf und vier M3-Schrauben wurden in 15 Schwenkstellungen zwischen −35° und +35° gegen den festen Sockel geprüft. Die vier M3 sind als vereinfachte Körper im STEP enthalten, die drei Flanschschrauben als Montageangaben dokumentiert. Die Durchmesser der Schraubenkerne im CAD dienen der Kollisionsprüfung.
