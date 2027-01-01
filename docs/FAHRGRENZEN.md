# Fahrgrenzen und Elektrosicherheit

Diese Grenzen gelten für alle Fahrten am montierten Aufbau. Firmware und Backend setzen sie zusätzlich im Code durch.

## Fahrgrenzen

Am montierten Sockel unten höchstens **±20° ab der von Hand eingestellten Mitte** fahren (±533 Impulse bei 3:1 und 3200 Impulsen/U, höchstens 300 Hz). Das gilt nur für beaufsichtigte Tests mit freiem Kabelweg und jederzeit trennbaren 12 V ([Protokoll 24.12.2026](tests/pan_montiert_2026-12-24.md)).

**Ausnahme schnelle Schwünge unten:** Der Firmwarebefehl `FAST PAN` darf innerhalb von ±10° (±267 Impulse) bis 600 Hz mit 2000 Impulsen/s² fahren, am 28.12.2026 freigegeben, unter denselben Bedingungen. Zuerst ein einzelner Schwung mit ±3°, danach die Markierung am Sockel prüfen.

Oben am montierten Kopf höchstens **±10° ab der von Hand eingestellten Mitte** (±88 Impulse bei 1:1 und 3200 Impulsen/U, höchstens 160 Hz), unter denselben Bedingungen ([Protokoll 25.12.2026](tests/ausdruck_2026-12-25.md)).

**Ausnahme Startfahrt:** Vom vorderen Anschlag aus darf `HOME TILT` den Kopf einmal um 25° (222 Impulse, höchstens 80 Hz) heben. Diese Stellung gilt danach als Mitte. Nur beaufsichtigt und nur, wenn der Kopf vorher von Hand vorn am Anschlag angelegt wurde ([Protokoll 26.12.2026](tests/startfahrt_kopf_2026-12-26.md)).

**Fahrten über das Webinterface** (am 29.12.2026 gewünscht) gelten in denselben Grenzen und nur beaufsichtigt: Freigabe über den Einschaltknopf (Kopf vorher von Hand vorn am Anschlag, Sockel auf der Markierung), STOPP auf jeder Seite, sofortige Sperre, wenn die steuernde Seite 5 s kein Lebenszeichen sendet (das ist die freigebende oder eine, die mit „Steuerung hierher übernehmen“ abgelöst hat, am 30.12.2026 gewünscht, die Zeit läuft dabei unverändert weiter), Absenken nach der im Webinterface gewählten Zeit (5 bis 120 min, Vorgabe 15 min, am 29.12.2026 gewünscht, Erwärmung über 15 min nicht geprüft). Die Context Engine und erkannte Gesten der Person dürfen nur während einer solchen Freigabe bewegen. Diese Schranken nicht umgehen oder verlängern.

Nach jedem Umbau am Kopf zuerst eine kleine Fahrt bis 16 Impulse (1,8°).

Unbeaufsichtigter Betrieb bleibt gesperrt, solange Endanschläge und Referenzierung fehlen. **Die großen Profile des Freiwellentests nicht am montierten Aufbau starten.**

## Elektrosicherheit

Motoren nur über TMC2209 an separater 12-V-Versorgung, nie aus GPIO oder 3,3-V-Regler; 12 V nicht an ESP/XIAO-Logik. Gemeinsame Signalmasse vorsehen, Motorstrom per VREF begrenzen, Elko am Treiber auf Polarität prüfen. Pi-5-Stromversorgung (Referenz 27 W, 5,1 V / 5 A) und Kühlung separat dimensionieren. Netzteil berührungssicher einbauen.
