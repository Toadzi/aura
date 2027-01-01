# AURA – Lötverbindungen für einen NEMA17 mit S2209 V4.0

Stand: 28.11.2026. [Schaltplan SVG](esp32c6_tmc2209_nema17_470uf.svg), [PNG](esp32c6_tmc2209_nema17_470uf.png).

Gilt für externen MuseLab nanoESP32-C6 und unverändertes FYSETC S2209 V4.0 mit R110. Das alte C3-Board vollständig elektrisch abtrennen; C6 über USB versorgen. Alte Verbindungen der wiederverwendeten Platine zuerst entfernen bzw. eindeutig nachmessen. Der Plan zeigt elektrische Verbindungen, keine Lochkoordinaten oder Steckorientierung. Reale Pinnamen prüfen.

## Vollständige Verbindungsliste

Alle Anschlüsse derselben Tabellenzeile gehören zum selben Netz. R1 ist ein Widerstand, keine direkte Brücke zwischen 3V3 und EN. Die beiden GND-Pins des Treibers sind unten ausdrücklich gemeinsam aufgeführt.

| Netz | Miteinander verbinden |
|---|---|
| 12-V-Eingang | Netzteil +12 V → Eingang F1 |
| VM | Ausgang F1 → S2209 VM → C1 Plus |
| GND | Netzteil −V → beide S2209-GND → C1 Minus → C6 GND |
| 3V3 | C6 3V3 → S2209 VIO → MS1 → MS2 → erstes Ende R1 |
| EN | C6 GPIO20 → S2209 EN → zweites Ende R1 |
| STEP | C6 GPIO18 → S2209 STEP |
| DIR | C6 GPIO19 → S2209 DIR |
| Motor A1 | S2209 A1 → erste Ader der gemessenen Wicklung A |
| Motor A2 | S2209 A2 → zweite Ader der gemessenen Wicklung A |
| Motor B1 | S2209 B1 → erste Ader der gemessenen Wicklung B |
| Motor B2 | S2209 B2 → zweite Ader der gemessenen Wicklung B |

Frei lassen: TX, RX, CK/TYPE, DIAG und INDEX. VREF ist ein Messpunkt; nicht mit 3V3 oder 12 V verbinden. Keine Lötbrücken am Treibermodul verändern. Die V4.0-CK/TYPE-Beschriftung nicht mit dem Chip-Takteingang gleichsetzen.

## Bauteile und Aufbau

- **C1: 470 µF / 50 V**, direkt zwischen VM und GND, kurze Anschlüsse. Minusstreifen am tatsächlichen Elko beachten. Vorhanden; ESR und zulässiger Ripple-Strom des konkreten Teils noch nicht belegt.
- **R1: 10 kΩ**, von EN nach 3V3; hält die Endstufe bei hochohmigem Controllerpin deaktiviert.
- **F1: DC-Abgangssicherung**, Wert anhand realer Leitungen/Stecker und Einschaltstrom noch zu bestimmen. Keine erfundene Strombelastbarkeit aus Fotos; eine im Netzteil integrierte Überlastabschaltung ersetzt nicht automatisch den Leitungsschutz des kleinen Abgangs.
- Vier separate Kontakte für die Motoradern. Die zwei Wicklungspaare mit dem Ohmmeter am vollständig abgesteckten Motor bestimmen; keine Kabelfarben voraussetzen.
- Motorleistung über geeignete feste Draht-/Klemmverbindungen führen, nicht durch C6 oder USB. GND ist hier DC-Minus, nicht die Schutzleiterklemme des Netzteils.
- Poti und VREF zugänglich lassen. Treiber steckbar montieren und richtige Orientierung am Sockel markieren. Nicht auf der leitfähigen Metallunterlage aus den Fotos einschalten.

## Reihenfolge bis zum ersten Test

1. Netzteil/USB/Motor trennen, alten Elko auf Restspannung prüfen. Module vor Lötarbeiten abziehen, sofern steckbar. Alte Verdrahtung bereinigen, neue Netze löten, mit abgezogenen Modulen stromlos jede Verbindung und unerwünschte Brücken prüfen. Elko-Ladeeffekt bei Widerstandsmessung berücksichtigen.
2. C6-Testsketch bei abgeschalteter Motorversorgung laden. Board `ESP32C6 Dev Module`, USB CDC On Boot aktiviert. [Sketch](../../firmware/einzeltests/nema17_c6_test/nema17_c6_test.ino).
3. **Motor bleibt abgesteckt.** Für VREF-Einstellung GPIO20-Verbindung stromlos lösen und EN direkt mit VIO verbinden. USB einschalten, dann 12 V; VREF gegen GND mit DC-Voltmeter messen. Ziel **ca. 0,70 V** für die dokumentierte R110-Variante, etwa 0,50 A RMS als reduzierter Teststart. Zum Verstellen ausschalten und Entladung prüfen; mit isoliertem Werkzeug kleine Änderungen, dann erneut messen. Vollständige Anleitung im [Blatt zur Stromgrenze](stromgrenze.md).
4. Beide Versorgungen ausschalten und Entladung prüfen. Temporäre EN–VIO-Direktbrücke entfernen, EN wieder an GPIO20 anschließen; R1 bleibt. Motor anschließen. Nie Stecker unter Spannung wechseln.
5. Befestigter Motor, freie Welle: USB, dann 12 V einschalten; serieller Monitor 115200 Baud. `j` / `k` je 200 Impulse, `s` stoppt und deaktiviert. Kein automatischer Start, nach jedem Jog Endstufe aus. Bei Zittern stoppen und Wicklungspaare/Kontakte stromlos prüfen.

## Quellen und Prüfstatus

- [FYSETC S2209, V4.0-Pinbild und Schaltplan](https://wiki.fysetc.com/docs/Silent2209), erneut geprüft 28.11.2026. MS1/MS2 beide HIGH und V4.0-Anschlüsse abgeglichen.
- [TMC2209 Rev.1.09](https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2209_datasheet_rev1.09.pdf), Abschnitte 3.1, 3.4 und 9: Pufferung, Konfiguration und Stromgrenze. 470 µF / 50 V ist unsere Auswahl für den vorhandenen 12-V-Prüfstand.
- [MuseLab nanoESP32-C6](https://github.com/wuxx/nanoESP32-C6), Board-Schaltplan: GPIO18/19/20 am Header; nicht auf C3 übertragen.

Schaltplan und Liste mit bestehender C6-Firmware abgeglichen. Firmware zuvor mit Arduino-ESP32 3.3.13 erfolgreich kompiliert. Keine Verdrahtungs-, VREF- oder Motorprüfung durchgeführt. Reale Sicherungs-/Leitungsdimensionierung, Elko-Eigenschaften und Modulübereinstimmung bleiben offen. SVG/PNG sind Anschlusszeichnungen, keine nachgemessene Leiterplattenfreigabe.
