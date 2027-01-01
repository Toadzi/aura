# NEMA17-C6-Prüfstand v3

Nur befestigter Einzelmotor mit freier Welle, ohne angekoppelten Monolithen. Controller: MuseLab nanoESP32-C6; STEP GPIO18, DIR GPIO19, EN GPIO20. [Verdrahtung](../../../elektronik/schaltplaene/nema17_c6_loetliste.md). VREF zuletzt auf 0,753 V eingestellt; unverändert lassen.

Serieller Monitor: 115200 Baud, eigene Terminalkonsole. Kein automatischer Start. Jede Zahl startet genau einen Hin-/Rücklauf mit 0,5 s Haltepause am Umkehrpunkt. Die Richtung bezieht sich auf die aktuelle Lage, es gibt keine Referenzierung oder Positionsmessung.

| Taste | Weg hin, dann zurück | Maximales Solltempo | Simulierte Gesamtdauer inkl. Rampen/Pause |
|---|---|---|---|
| 1 | 90° + 90° | ca. 15°/s | ca. 12,8 s |
| 2 | 90° + 90° | ca. 45°/s | ca. 5,3 s |
| 3 | 90° + 90° | ca. 90°/s | ca. 4,3 s |
| 4 | 180° + 180° | ca. 15°/s | ca. 24,9 s |
| 5 | 180° + 180° | ca. 45°/s | ca. 9,3 s |
| 6 | 180° + 180° | ca. 90°/s | ca. 6,3 s |
| 7 | 180° + 180° | ca. 135°/s | ca. 4,3 s |
| 8 | 180° + 180° | ca. 180°/s | ca. 4,0 s |

Winkel/Tempo setzen 1,8° Vollschritt und 1/16-Mikroschritte voraus (MS1/MS2 HIGH); keine gemessenen Winkel oder Hardwarezeiten. Maximal 1600 Impulse je Richtung. Rampen mit Start 100 Hz. Profile 1–6 behalten 800 Impulse/s² und Obergrenzen 133/400/800 Hz; neue Profile 7/8 verwenden 2400 Impulse/s² und Obergrenzen 1200/1600 Hz, damit die höhere Zielgeschwindigkeit innerhalb der halben Umdrehung erreicht werden kann. Reale Geschwindigkeiten können durch Programmlaufzeit etwas niedriger sein. Bei Schrittverlusten ist die Rückkehr zur Ausgangslage nicht garantiert.

- `j` / `k`: bisheriger kleiner Jog mit 200 Impulsen.
- `s` / `S`: Abbruch und Treiber aus; keine automatische Rückfahrt nach Abbruch.
- `?`: Hilfe.
- Nach Ablauf ist der Treiber deaktiviert; kein Haltemoment. Während einer Fahrt eingehende weitere Bewegungsbefehle werden verworfen.
- Vor Beenden der Konsole mit Ctrl+C zuerst `s` senden. Ctrl+C allein ist kein Motorstopp. Bei Verbindungsverlust endet der bereits gestartete, begrenzte Ablauf regulär; keine USB-Abbrucherkennung.

Zuerst `1`, dann nach Beobachtung `2` und `3`; anschließend die größeren Varianten `4` bis `6`. Nach stabilem Lauf mit `6` zuerst `7`, danach `8` testen. Bei erneutem Zucken oder Stillstand `s`, Versorgung aus und Kontakte prüfen. Keine Stromerhöhung allein wegen Geräusch-/Geschwindigkeitsvergleich. Die großen Winkel gelten ausschließlich für den Einzelmotor-Test, nicht für die späteren mechanischen Pan-Limits.

## Softwareprüfung

Hostsimulation des tatsächlichen Sketches mit GPIO-/Zeit-/Serial-Ersatz:

```sh
cd <Projektordner>
clang++ -std=c++17 -Wall -Wextra -Werror -I firmware/einzeltests/nema17_c6_test/tests firmware/einzeltests/nema17_c6_test/tests/host_test.cpp -o /tmp/aura_nema17_host_test
/tmp/aura_nema17_host_test
```

Prüft acht endliche Profile, Pulszahlen/Richtungen, Geschwindigkeitsgrenzen, Stillstand beim Start, Stop vor Bewegung/im Hinweg/in Pause/im Rückweg, verworfene Folgekommandos, alte Jog-Befehle und Zeitüberlauf. Keine Prüfung elektrischer Timingwerte oder physischer Motorreaktion. Arduino-ESP32 3.3.13: Build mit `esp32:esp32:esp32c6:CDCOnBoot=cdc,FlashSize=4M,FlashMode=dio`. Upload-/Beobachtungsstatus im [Testprotokoll](../../../docs/tests/nema17_c6_2026-11-28.md).
