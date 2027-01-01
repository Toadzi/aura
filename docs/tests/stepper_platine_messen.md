# Stepperplatine mit dem Multimeter prüfen

Für den AURA-Aufbau mit MuseLab nanoESP32-C6 und zwei S2209 V4.0. **U1** treibt den Sockel (Pan), **U2** das Display (Tilt). Die Werte unten sind Sollwerte für die gezeichnete Verdrahtung. Gleiche die Aufdrucke an deinen Modulen vor dem Messen mit der Draufsicht ab. Auf der Lötseite erscheint die Anordnung spiegelverkehrt. [Draufsicht mit Pins](../../elektronik/schaltplaene/aura_esp_pin_draufsicht.png) · [Verdrahtung beider Achsen](../../elektronik/schaltplaene/aura_esp_verdrahtung.md) · [MuseLab-Boardunterlagen](https://github.com/wuxx/nanoESP32-C6)

## 1. Stromlos messen

1. 12-V-Versorgung abschalten und die Platine vom DC-Ausgang trennen. USB und weitere Einspeisungen abziehen. Nur an der Kleinspannungsseite der Platine arbeiten. Das Netzteil mit seinen Netzanschlüssen bleibt geschlossen bzw. berührungssicher abgedeckt.
2. Schwarze Leitung in **COM**, rote in **V/Ω**. Auf **V⎓** stellen, bei manueller Bereichswahl einen Bereich über 12 V wählen. Schwarz an GND, rot nacheinander an VM von U1 und U2 sowie an VIO. Erst wenn die Spannungen auf etwa **0 V** gefallen sind, Motorstecker abziehen und auf Ω/Durchgang umschalten. Elkos über den Aufbau entladen lassen. [Fluke, Durchgang messen](https://www.fluke.com/en-us/learn/blog/digital-multimeters/how-to-test-for-continuity)
3. Messspitzen zusammenhalten und den Eigenwiderstand der Leitungen merken. Bei den folgenden direkten Drahtverbindungen sollte ungefähr dieser Wert erscheinen. Für jede Tabellenzelle vom genannten Startpunkt bis **zum tatsächlichen Treiberanschluss** messen. Ein Piepen irgendwo auf derselben Lötinsel prüft das Kabelende am Treiber nicht.

| Verbindung | U1 · Sockel unten | U2 · Display oben |
|---|---|---|
| Masse | DC-Minus → beide GND-Pins an U1 | DC-Minus → beide GND-Pins an U2 |
| ESP-Masse | ESP-GND → U1-GND | ESP-GND → U2-GND |
| Motorversorgung | Ausgang der Motorsicherung F1 → VM | Ausgang F1 → VM |
| Logikversorgung | ESP-3V3 → VIO | ESP-3V3 → VIO |
| STEP | GPIO18 → STEP | GPIO0 → STEP |
| DIR | GPIO19 → DIR | GPIO1 → DIR |
| EN | GPIO20 → EN | GPIO2 → EN |
| Geplante 1/16-Brücken | VIO → MS1 und VIO → MS2 | VIO → MS1 und VIO → MS2 |

- **Getrennte Netze prüfen.** Jeweils zwischen VM und GND, VM und VIO sowie VIO und GND messen. Ein Elko kann beim Anlegen kurz einen kleinen Wert verursachen. Bleibt der Wert nahe dem der kurzgeschlossenen Messspitzen, ausgeschaltet lassen und die Lötstellen untersuchen. Bei unklarer Anzeige Stecksockel und steckbare Module stromlos getrennt prüfen. Elko-Plus gehört an VM, der Minusstreifen an GND. An jedem EN ist im Plan ein **10-kΩ-Pull-up nach VIO** vorgesehen. Für eine genaue Widerstandsmessung parallele Pfade berücksichtigen.
- **Motorleitungen einzeln prüfen.** Am abgezogenen vierpoligen Kabel einschließlich Motor alle Aderkombinationen in Ω prüfen. Es müssen sich zwei separate Paare mit endlichem, niedrigem Widerstand ergeben. Zwischen den Paaren erwartet man OL/offen. Bei einem Paar leicht am Kabel wackeln und auf Aussetzer achten. Am früher getesteten unteren Motor ergaben **Rot–Blau und Grün–Schwarz jeweils etwa 5,0–5,2 Ω**. Zwischen z. B. Rot und Grün erwartet man **OL**. [Protokoll des Einzelmotortests](nema17_c6_2026-11-28.md) Oben die Paare selbst bestimmen. Jedes Paar muss am zugehörigen Ausgangspaar des Treibers landen. [S2209-V4.0-Pinbild](https://docs.fysetc.com/en/article/silent2209-1bms9h5/)

## 2. Zuerst USB, dann 12 V prüfen

Beide Motoren bleiben abgesteckt. Bei abgeschalteter Versorgung die schwarze Messleitung mit einem Clip an Platinen-GND befestigen. Multimeter wieder auf **V⎓**, rot weiterhin in **V/Ω**. Nur die Spitze der roten Messleitung freilassen. Für eng benachbarte Pins einen isolierten Messclip bei ausgeschalteten Versorgungen ansetzen. [Fluke, Gleichspannung messen](https://www.fluke.com/en-us/learn/blog/digital-multimeters/how-to-measure-dc-voltage-with-a-digital-multimeter)

| Versorgung und Zustand | Rote Messspitze | Erwartung | U1 gemessen | U2 gemessen |
|---|---|---|---|---|
| Nur USB am nativen C6-Port, beide Treiber aus | VIO | ca. +3,3 V | ___ V | ___ V |
| Nur USB, beide Treiber aus | EN | nahe VIO, ca. +3,3 V | ___ V | ___ V |
| Nur USB, Motorversorgung getrennt und Elkos entladen | VM | ca. 0 V | ___ V | ___ V |
| USB und abgesicherte 12 V, beide Treiber aus | VM | ca. +12 V | ___ V | ___ V |
| USB und 12 V, beide Treiber aus | VIO, danach EN | beide weiterhin ca. +3,3 V | ___ / ___ V | ___ / ___ V |
| USB und 12 V, beide Treiber aus | beschrifteter VREF-Messpunkt | Werte getrennt protokollieren | ___ V | ___ V |

**Nur zur nächsten Versorgungsstufe wechseln, wenn die bisherigen Werte passen.** Bei EN nahe 0 V, falscher Polarität, Spannung auf dem getrennten Motorzweig oder falscher Spannung an VIO ausschalten. Erst die Ursache klären. Der TMC2209 schaltet seine Ausgänge bei EN = LOW ein. [FYSETC, Signalpegel und VREF](https://docs.fysetc.com/en/article/silent2209-1bms9h5/)

**VREF ablesen.** Am unteren Treiber wurden früher **0,753 V** gemeldet. Das ist ein Vergleichswert für genau diesen Aufbau. Das Poti für diese Kontrolle in seiner Stellung lassen. Für U2 sind Motor, Messwiderstände und passende Stromgrenze separat abzugleichen, bevor du den oberen Motor freigibst. Bei unklarem Messpunkt den Aufdruck anhand des V4.0-Pinbilds klären. [Anleitung zur Stromgrenze](../../elektronik/schaltplaene/stromgrenze.md) · [TMC2209-Datenblatt](https://www.analog.com/en/products/tmc2209.html)

## 3. Einen Motor testen

1. 12 V ausschalten, dann USB abziehen. An beiden VM-Punkten und VIO erneut etwa 0 V prüfen. Zunächst nur den gemessenen Motor anschließen. Mechanik abstützen, Kabelschlaufe und kleinen Fahrweg um die Mitte prüfen. Messspitzen entfernen.
2. USB anschließen, das [Stepper-Testprogramm](../../backend/README.md#stepper-mit-der-tastatur-testen) starten und die passende Achse wählen. Geprüfte Übersetzung, Impulse und Richtung eingeben. Motorversorgung einschalten. Achse bei deaktiviertem Treiber von Hand mittig stellen, **Z** drücken, dann **A**. Mit **T** fährt die Achse einmal zum kleinen Plus-Ziel und zurück. Anschließend schaltet das Programm beide Treiber aus. Bei Ruckeln, Brummen ohne Bewegung oder Kabelzug sofort **Leertaste**, bei ausbleibender Reaktion die 12-V-Versorgung abschalten.
3. Sichtbare Richtung, Rückkehr zur Markierung und Geräusch notieren. Die Anzeige zählt ausgegebene STEP-Impulse. Die tatsächliche Bewegung lässt sich an einer Markierung am beweglichen und festen Teil vergleichen. Kurze STEP-Pulse lassen sich mit einem gewöhnlichen Multimeter nicht zuverlässig beurteilen.
4. Für den zweiten Motor wieder bei Schritt 1 beginnen. Beim Abbau zuerst 12 V ausschalten, dann USB trennen.
