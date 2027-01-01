# Stromgrenze vor Anschluss des Motors einstellen

Anleitung aus dem Einzeltest mit dem XIAO ESP32-S3 (EN an D3). Am ESP32-C6 gelten die Anschlüsse der [Lötliste](nema17_c6_loetliste.md).

Firmware zuerst mit allein per USB angeschlossenem XIAO laden. Dann USB trennen und obige Verdrahtung ohne Motor herstellen. EN für die Einstellung sicher HIGH halten, beispielsweise D3 vorübergehend stromlos abtrennen und EN direkt mit VIO verbinden. Nicht gleichzeitig einen aktiv LOW treibenden GPIO mit VIO kurzschließen.

Für den passenden V4.0-Schaltplan mit R110 gilt im unveränderten Standalone-Betrieb näherungsweise:

`I_RMS = (0,325 V / (0,11 Ohm + 0,02 Ohm)) / sqrt(2) * VREF / 2,5 V ≈ 0,707 A/V * VREF`

**Startwert VREF = 0,70 V**, daraus etwa **0,50 A RMS / 0,70 A Spitzenstrom**. Bewusst reduzierte Versuchseinstellung für den als 1,5-A-Motor angebotenen NEMA17, kein verifizierter Nennbetriebspunkt. Nicht die A4988-Formel benutzen und nicht nach Potiwinkel einstellen. Abweichende Sense-Widerstände oder geänderte OTP-Konfiguration erfordern Neubewertung.

Multimeter auf DC-Spannung, schwarze Leitung in COM, rote in V/Ohm, **nicht** in A/mA. Messpunkt ist VREF bzw. der nach Schaltplan damit verbundene Potischleifer; die FYSETC-Anleitung misst am leitenden Potizentrum. Wenn nicht sicher erreichbar: keine benachbarten Bauteile mit der Spitze überbrücken, stattdessen geeigneten Messadapter verwenden.

Schwarzen Clip bei ausgeschaltetem Aufbau an GND befestigen. USB/Logik einschalten, dann 12 V; ohne Motor VREF messen. Sicherste Justagefolge: ausschalten, Entladung abwarten/prüfen, Poti geringfügig verstellen, wieder einschalten und messen. Drehrichtung nicht pauschal annehmen. Wiederholen bis ungefähr 0,70 V. Messung nur auf isoliert aufgebauter DC-Seite.

Danach 12 V ausschalten, USB trennen und Kondensatorentladung prüfen. EN wieder an D3 mit Pull-up anschließen, Motorpaare an A/B anschließen. Niemals Motor/Modul unter Spannung umstecken.
