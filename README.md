# AURA

**Leroy Overdick** · Semesterprojekt Interaktive Medien 5 · HS 2026

AURA ist ein Tischassistent mit einem drehbaren Rumpf und einem neigbaren Kopf. Er bemerkt per Radar, ob jemand da ist, und entscheidet nach nachvollziehbaren Regeln, ob er sich meldet oder bewusst nichts tut. Er drückt sich mit Augen auf einem Runddisplay, zwei LED-Streifen und kleinen Bewegungen aus.

Ein Raspberry Pi 5 mit AI HAT+ wertet Radar und Kamera lokal aus. Ein ESP32-C6 steuert die beiden Schrittmotoren und die LED-Streifen.

![AURA mit dem vorhandenen Sockel von vorne, von der Seite und von hinten – CAD-Ansichten](3d-dateien/ansichten/AURA_reihe.png)

## Stand am 30.12.2026

| Bereich | Stand |
| --- | --- |
| Radar LD2412S | meldet Anwesenheit direkt am Pi, Verhalten im leeren Raum noch nicht abschließend geprüft |
| Context Engine | entscheidet mit festen Regeln und speichert jede Begründung |
| Augen und Licht | 17 Emotionen auf dem Runddisplay, passend dazu beide LED-Streifen |
| Bewegung | unten bis ±20°, oben bis ±10°, fünf Gesten, **nur beaufsichtigt** |
| Kamera | findet Personen und erkennt acht Gesten, lokal auf dem Hailo-8. Derzeit eine USB-Kamera in Schwarz-Weiß, die Camera Module 3 Wide fehlt noch |
| Webinterface | zeigt Entscheidungen und Verlauf, steuert Motoren, Augen, Licht und Kamera |
| Offen | Endanschläge und Referenzierung, automatisches Verfolgen, eigene LED-Versorgung, Kühltest |

Einzelheiten stehen in der [Projektdokumentation](docs/PROJEKT.md), Messungen in den [Testprotokollen](docs/tests/).

## Aufbau des Repositorys

| Ordner | Inhalt |
| --- | --- |
| [3d-dateien](3d-dateien/README.md) | Druckteile, Baugruppen, Ansichten und Bauanleitungen von V12.4 W |
| [elektronik](elektronik/) | Schaltpläne, Verdrahtung, Radar-Einstellungen |
| [firmware](firmware/) | Firmware des ESP32-C6 in `aura_motion`, frühere Einzeltests in `einzeltests` |
| [backend](backend/README.md) | Programme auf dem Raspberry Pi: Webinterface, Context Engine, Radar, Kamera, Augen, Bewegung |
| [docs](docs/README.md) | Projektdokumentation, Inbetriebnahme, Fahrgrenzen und [Testprotokolle](docs/tests/README.md) |
| [tools](tools/) | Hilfsprogramme für Displaytest und serielle Überwachung |

`kombitest.py` im Hauptordner spielt die Firmware auf und öffnet die Testkonsole.

## Webinterface starten

Auf dem eingerichteten Pi läuft das Webinterface nach dem Hochfahren von selbst. Im Heimnetz `http://<hostname>.local:8080` öffnen und mit dem Passwort anmelden. [Bedienung, Einrichtung und Sicherheit](backend/README.md#webinterface)

Es gelten die [Fahrgrenzen](docs/FAHRGRENZEN.md). Vor dem Einschalten der Motoren den Kopf von Hand vorn an den Anschlag legen und den Sockel auf die Markierung drehen. STOPP sperrt beide Motoren sofort.

**Privatsphäre:** Die Kamera ist standardmäßig aus und läuft nur auf Knopfdruck, ein roter Punkt auf dem Display zeigt sie an. Bilder werden nicht gespeichert und nicht in eine Cloud übertragen, niemand wird identifiziert.

## Mechanik · V12.4 W

Die Drehscheibe liegt 85 mm über dem Tisch. Im CAD ist AURA in Neutralstellung 292 mm hoch. Kopf und Rumpf sind montiert, das Display sitzt im Kopf (Stand 30.12.2026).

[Alle 3D-Dateien und Anleitungen](3d-dateien/README.md) · [Druckliste](3d-dateien/druckteile/oberbau/00_Druckliste.txt) · [Explosionszeichnung als PDF](3d-dateien/explosionszeichnung/AURA_V12_4_W_Explosion.pdf)

Der Kühltest mit geschlossenem Gehäuse steht aus.

Wie das Gehäuse entstanden ist, zeigt die [Entwicklungsgeschichte](docs/ENTWICKLUNG.md).

## Runddisplay im Kopf

Der Raspberry Pi 5 steuert das 2,1-Zoll-Runddisplay (GC9B72, 360 × 360 Pixel) über SPI0 an. So bleiben die Bilddaten auf dem Pi und der ESP32-C6 steuert die Motoren und LED-Streifen. Die Augen laufen mit 30 Bildern/s, auch während Kamera und Hailo-Chip arbeiten.

Anschluss und Messungen stehen im [Displayprotokoll](docs/tests/display_gc9b72_pi5.md), der Einbau in der [Anleitung zu Halterung und Kabelführung](3d-dateien/anleitungen/display_und_kabel.md). Stromaufnahme und Kabelweg am Neigegelenk sind noch zu prüfen.

## Steuerung und Tests

- [Einstieg auf dem Raspberry Pi](docs/INBETRIEBNAHME.md) mit Anleitung für die Kombitest-Konsole
- [Firmware und Fahrprofile](firmware/aura_motion/README.md) für den Prüfaufbau
- [Pi-Backend](backend/README.md) mit Webinterface, Context Engine, Radar, Kamera, Augen und Bewegung
- [Testprotokolle und Messanleitungen](docs/tests/)

### Simulation ohne Hardware

Auf macOS oder Linux mit Python 3, dem Modul venv und einem C++17-Compiler im Projektordner ausführen.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r backend/requirements.txt
./firmware/aura_motion/tests/simulate.sh
```

Die Simulation prüft unter anderem Schrittfolgen, LEDs, Stoppbefehle und die serielle Konsole. Die Tests verwenden virtuelle Anschlüsse und bewegen keine reale Achse.

## Probleme und Erkenntnisse

- **USB-Aussetzer:** Antworten des ESP blieben hängen, weil sie größer als der Sendepuffer waren. Mit einem Puffer von 2048 Byte liefen alle 17 Emotionen durch ([Protokoll](docs/tests/ausdruck_2026-12-25.md#usb-aussetzer-ursache-und-korrektur)).
- **Kopf ohne Endschalter:** Ohne Strom sinkt der Kopf nach vorn, aber nicht immer bis zum Anschlag. Die Startfahrt braucht deshalb eine von Hand eingestellte Ausgangslage ([Protokoll](docs/tests/startfahrt_kopf_2026-12-26.md)).
- **Radar im Nahbereich:** Mit den Ausgangswerten war die nächste Zone abgeschaltet. Eigene Schwellen helfen, der gemeldete Abstand bleibt ungenau ([Protokoll](docs/tests/radar_ld2412_pi5.md)).
- **Hailo-Treiber:** Nach einem Kernel-Update muss er neu gebaut werden ([Protokoll](docs/tests/person_drehung_2026-12-25.md#bekannte-probleme)).
