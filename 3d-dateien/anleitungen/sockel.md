# Verschraubter Sockel

![Sockel mit drei Schraublaschen](bilder/sockel.png)

[Druckteile](../druckteile/sockel/) · [STEP](../baugruppen/AURA_Sockel_Gehaeuse.step) · [Pan-Antrieb](pan_antrieb.md)

Die neue Fussschale 01 hat drei integrierte Laschen mit Taschen für M3-Muttern. Die Innenauflage 07 ist in die neue Schale integriert. Bodenplatte 05 und Kabelwanne 06 werden von unten mit den drei Laschen verschraubt. Zwei der Schrauben verwenden vorhandene Löcher auf der Motorseite. Das dritte Ø3,4-mm-Loch sitzt gegenüber, 50 mm von der Mitte. Die Ersatz-STLs von 05 und 06 enthalten es bereits. Für vorhandene Druckteile lässt sich das Loch bei Bedarf mit der neuen Schale oder der Ersatzgeometrie übertragen. Vor dem Bohren Wanne und Bodenplatte von Motor, Kabeln und Elektronik trennen.

## Unterer Diffusor 02

Am gedruckten Sockel stösst der bisherige Diffusor an den neuen Halterungen an. Der alte Kragen hatte im CAD nur 0,1 mm Luft unter den Laschen. Der Ersatz hat drei Aussparungen mit nominal 2,2 mm Luft unter den Laschen und einen gekürzten Einsteckkragen. Sein Durchmesser am Einsteckkragen sinkt von Ø147,3 auf Ø146,5 mm. Der sichtbare Ring und der Innendurchmesser für das LED-Band behalten ihre bisherigen Masse.

Für die Passprobe den Diffusor aus `02_Diffusor_unten_mit_Laschenaussparungen.stl` von unten in die gedruckte Fussschale einschieben. Den Kabelschlitz zur hinteren Öffnung und die drei Aussparungen zu den Laschen ausrichten. Zuerst mit leerer Schale ansetzen, danach mit LED-Trägerring und Kabel.

## Zusammenbau

1. Neue Fussschale 01, Bodenplatte 05 und Kabelwanne 06 drucken. Die Auflage 07 ist Teil der neuen Schale. Für das Lichtmodul den korrigierten Diffusor 02 mit LED-Band 03 und Trägerring 04 verwenden.
2. Drei M3-Sechskantmuttern von oben in die Taschen der Schale legen. Kabelauslass an Schale, Wanne und Lichtteilen ausrichten. Den stationären Aufbau von unten an die Schale setzen, solange Drehplattform und Rumpf noch abgenommen sind.
3. Drei M3 × 16 mit flachem Linsenkopf von unten durch 05 und 06 in die Muttern schrauben. Jetzt liegen die Laschen auf der Wanne auf. Die Schrauben sichern den inneren Aufbau gegen Herausfallen. Die bisherigen Schrauben S3 zu den Motorstützen und S4 zum Lagerträger bleiben für deren Montage erforderlich.
4. Zuerst stromlos prüfen, ob der Sockel beim Anheben zusammenbleibt, die Schraubenköpfe oberhalb der Tischfläche liegen und der Diffusor in seiner vorhandenen Aufnahme sicher sitzt. Danach den Drehteller montieren und Bewegungsfreiheit sowie Kabelreserve von Hand prüfen.

Für die Schrauben wurde ein Kopf bis Ø5,7 × 1,65 mm geprüft. Die Mutternaufnahme misst 5,85 mm über die Flächen. [Bossard, Linsenkopf-Bauraum M3](https://www.bossard.com/-/media/bossard-group/website/documents/brochures/brochures_products_english/hexalobular_drive_torx_en.pdf#page=7)

## Druck und Prüfung

Die neuen STLs in mm bei 100 % importieren. Die Schale ist mit der oberen Kante, der Diffusor mit dem sichtbaren Ring als Druckauflage exportiert. Alle vier STLs wurden in Bambu Studio für den X1 Carbon mit 0,4-mm-Düse, 0,20-mm-Schichthöhe und aktivierten Stützen virtuell geslicet. Die hintere Kabelöffnung und die Mutternaufnahmen in der Slicer-Vorschau kontrollieren. Die übrigen Sockelteile liegen im gleichen Ordner.

Im CAD wurden die drei Schraubachsen, der Mutternzugang, die Auflageflächen und der Einschubweg des stationären Aufbaus geprüft. Der Diffusor wurde zusätzlich bei 0,30 mm seitlichem Versatz gegen Schale, LED-Bauraum, LED-Träger, Bodenplatte und Kabelwanne geprüft. Druckpassung, Haltekraft und reale Montage stehen aus.
