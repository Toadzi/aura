# Pan-Antrieb: Lagerung, Befestigung und Riemenscheiben

![Montage des Pan-Antriebs](bilder/pan_antrieb.png)

[Druckteile](../druckteile/sockel/) · [Metallteile als STEP](../metallteile/) · [Baugruppe](../baugruppen/AURA_Sockel_mit_Antrieb.step)

Der Pan-Antrieb behält den gedruckten Lagerträger **08**, die beiden Radiallagerringe **10**, die Motorplatte **14** und die Drehplattform **23**. Die neue Hohlwelle ersetzt das glatte Rohr aus dem Einbaumodell. Sie hat einen unteren Anschlagbund und zwei Abflachungen für das Riemenrad und den Flansch.

## Einzelteile

| Teil | Stück | Ausführung und Funktion |
|---|---:|---|
| 11a | 1 | Metall-Auflagescheibe Ø26,9/24 × 1 mm unter dem Aussenring des oberen 6704. Schliesst den im V11-Träger vorhandenen 1-mm-Spalt unter dessen Nennlage |
| 11b | 1 | Metall-Distanzring Ø22,2/20,15 × 3 mm zwischen oberem Lagerinnenring und Riemenrad |
| 12 | 1 | Hohlwelle aus Metall, 67 mm lang, Lagerzapfen nominal Ø20 mm, Kabelbohrung Ø14 mm, Bund Ø22,2 mm, über die beiden Abflachungen 18,2 mm. Zwei radiale Zapfentaschen an den Abflachungen |
| 13 | 1 | Mitnehmerflansch aus Metall. Doppelabflachung zur Hohlwelle, drei axiale M2,5-Gewinde zum Drehteller und zwei radiale M3-Gewinde für die Axialsicherung |
| 20 | 1 | 20-Zahn-Motorritzel aus Metall mit Ø5-mm-Bohrung und zwei radialen M3-Gewinden. STEP-Entwurf mit angenähertem Zahnprofil |
| 21a | 1 | 60-Zahn-Riemenrad mit Doppelabflachung, unterer Bordscheibe und Nabe. STL für die Passprobe |
| 21b | 1 | Abnehmbare obere Bordscheibe, STL |
| 21c | 1 | Distanzring zwischen oberer Bordscheibe und Mitnehmerflansch, STL |

Die Metall-STEPs enthalten die Kernbohrungen. Am Flansch **13** drei axiale M2,5×0,45-Gewinde und zwei radiale M3×0,5-Gewinde herstellen. Beim Ritzel **20** sind es zwei radiale M3×0,5-Gewinde. An **12** sind die Zapfentaschen blind modelliert. Die Ø14-mm-Kabelführung bleibt durchgängig. Die Passung von 12 zu den konkreten Lagerinnenringen und zu Flansch 13 vor der Bearbeitung abstimmen. Kanten zum Kabel hin entgraten. [JTEKT, Einbaumasse des 6704](https://koyo.jtekt.co.jp/en/products/detail/?pno=6704)

Von der unteren Stirnfläche der Hohlwelle gemessen liegt der Bund auf den ersten 2,8 mm. Die Abflachungen beginnen bei 41,25 mm. Die beiden Zapfentaschen mit Ø2,26 mm und 0,75 mm Nenn-Eingriffstiefe sitzen bei 60,25 mm. Beim Flansch liegen die drei M2,5-Gewinde auf Ø25 mm Lochkreis. Die Zapfenachsen stehen senkrecht zu den Abflachungen.

### Verbindungsmittel und Zukaufteile

- **Flansch 13 zur Hohlwelle 12:** 2× M3×8-Gewindestift mit Zapfen nach DIN 915. Zapfen Ø1,75–2,00 mm in den gegenüberliegenden Blindtaschen. [Böllhoff, Zapfengeometrie](https://eshop.boellhoff.de/out/media/pdf/ISO_4028_Edelstahl_A2___en.pdf#page=1)
- **Drehplattform 23 zum Flansch 13:** 3× M2,5×8 und 3 kleine Unterlegscheiben bis Ø5,2 mm. Die Plattform hat das passende Dreilochbild bereits.
- **Motorritzel 20:** 2× M3-Gewindestift. Bei der modellierten Nabe ist M3×5 ein Startwert. Schraubensitz und Lage der Abflachung an der echten Motorwelle prüfen. Als Profilreferenz ist ein 20-Zahn-Kaufrad mit Ø5-mm-Klemmnabe verfügbar. Dessen Bordscheiben und axiale Einbaulage anhand seiner Zeichnung prüfen. [SDP/SI, 20-Zahn-Ritzel](https://shop.sdp-si.com/a-6d51m020df0605.html)
- **Riemen:** 174-2GT-06, 87 Zähne, 2 mm Teilung. Der Riemen ist ein Zukaufteil. [Power Drive, Riemenkatalog](https://www.powerdrive.com/Downloads/ECatalogs/TimingBeltDrive/Timing%20Pulley%20Belts.pdf#page=30)

## Zusammenbau

1. **08** vom Sockel abnehmen. Unteres 6704 von unten in seinen Sitz legen, mit dem unteren **10** abschliessen. **11a** von oben in die Ausdrehung legen, dann oberes 6704 und oberen **10** einsetzen.
2. **12** von unten durch beide Lager schieben. Der Bund bleibt unterhalb des unteren Innenrings. **11b** von oben über die Welle auf den oberen Innenring absetzen. **08** wieder am Sockel befestigen. Die Welle von Hand drehen und den Kabelweg unten freihalten.
3. Ritzel lose auf die Motorwelle setzen und die Motorbefestigung in den Langlöchern lösen. Den Riemen um das Ritzel und auf **21a** legen, während die obere Bordscheibe abgenommen ist. **21a** und das Ritzel vollständig in ihre Lage schieben. Den Riemen über die Langlöcher einstellen. Die Zähne müssen sich von Hand über den ganzen Bewegungsbereich setzen lassen.
4. **21b**, **21c** und **13** von oben aufsetzen. Die Abflachungen von Welle, Riemenrad und Flansch ausrichten. Beide Zapfenstifte in die Taschen der Hohlwelle greifen lassen. Erst danach **23** mit den drei M2,5-Schrauben auf **13** befestigen. Beim Anheben der Welle fängt der untere Bund die axiale Bewegung ab. Der Nennabstand zum unteren Lager beträgt 0,2 mm.
5. Am offenen Aufbau Axialspiel, Zahnkontakt, Riemenspannung, Schraubensitz und beide Pan-Endlagen von Hand prüfen. Die drehende Einheit soll den Riemen über die ganze Breite führen und frei laufen.

## Prüfumfang

Die Druckdateien liegen in `druckteile/sockel/`, die Metallteile in `metallteile/`. Die gesamte Sockelbaugruppe lässt sich über `baugruppen/AURA_Sockel_mit_Antrieb.step` prüfen. Der dort zusätzlich enthaltene Riemenkörper zeigt den ungefähren Umlauf. Den Riemen und die Verzahnung im realen Aufbau aufeinander abstimmen. Die Zahngeometrie verwendet 2 mm Teilung und 0,254 mm Teilkreisabstand zur Kopfkreisfläche. Die gerundeten Nuten sind für die Passprobe angenähert. [SDP/SI, 2-mm-Zahnriemenprofil](https://www.sdp-si.com/products/details/timing-belt-detail.php?hsLang=en)

Die drei STLs des Riemenrads wurden einzeln in Bambu Studio mit dem X1-Carbon-Profil für 0,4-mm-Düse und einer Schichthöhe von 0,20 mm virtuell geslicet. In mm bei 100 % importieren. Das 60-Zahn-Rad liegt mit der integrierten unteren Bordscheibe auf dem Druckbett. Vor dem Anreissen der Metallteile die Sitze und die Anlage der Distanzscheiben am realen Lager prüfen.

Die vollständige Hohlwelle liegt zusätzlich als `passproben/12_Hohlwelle_Passprobe.stl` für die stromlose Passprobe vor. Der Bund ist unten auf Z0 ausgerichtet. Den Sitz in beiden Lagern sowie das Aufschieben von Riemenrad und Flansch von Hand prüfen. Für den angetriebenen Aufbau ist die Hohlwelle als Metallteil ausgelegt.

