# Entwicklungsgeschichte des Gehäuses

Vom ersten Gehäuseentwurf bis zum aufgebauten Stand V12.4 W. Im Repository liegen nur die [aktuellen 3D-Dateien](../3d-dateien/README.md).

| Stand | Datum | Idee | Was sich änderte |
| --- | --- | --- | --- |
| V8 | 15.11.2026 | Erste Gehäuseversion: fester Fuß mit Lichtring, drehbarer Rumpf, neigbarer Kopf | Zwei flache Schrittmotoren mit Zahnriemen, Kabel durch die Mitte |
| V9 | 20.11.2026 | Monolith: verjüngte Hülle mit fester schräger Deckfläche | Nur das Runddisplay neigt sich innen um ±3° |
| V10 | 29.11.2026 | Monolith mit großem NEMA17 im Fuß | Neuer Pan-Einbau, Halterung für den oberen Motor |
| V11 | 29.11.–02.12.2026 | Monolith als Drucksatz | Verschraubbare Einzelteile, der Fuß wurde gebaut und wird weiterverwendet |
| **V12.4 W** | 20.12.2026 | Aktueller Aufbau: wieder ein neigbarer Kopf, jetzt in einer Gabel | Motor im Kopf ohne Riemen, Pi 5 hochkant im Rumpf |

![AURA V12.4 W von vorne, von der Seite und von hinten, CAD-Ansicht](../3d-dateien/ansichten/AURA_reihe.png)

## Antrieb

Vor dem Gehäuse wurden Antriebe einzeln getestet. Die Servos [DS3225](tests/ds3225_pan_2026-11-28.md) waren beim Drehen zu laut. Ein [NEMA17 mit TMC2209](tests/nema17_c6_2026-11-28.md) lief kaum hörbar, deshalb nutzt AURA Schrittmotoren.
