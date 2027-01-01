# AURA-Backend auf dem Raspberry Pi 5

| Paket | Aufgabe |
|---|---|
| [`aura_web`](#webinterface) | Webinterface, läuft auf dem Raspberry Pi 5 als Dienst |
| [`aura_context`](#context-engine) | entscheidet zwischen Melden und Nichtstun |
| [`aura_radar`](#anwesenheit-per-radar) | Anwesenheit vom LD2412S |
| [`aura_vision`](#person-mit-der-kamera-finden) | Personen und Handgesten auf dem Hailo-8 |
| [`aura_ausdruck`](#augen-licht-und-motoren-zusammen) | Augen, Licht und Bewegung zusammen |
| [`aura_display`](#augen-auf-dem-runddisplay) | Augen auf dem Runddisplay, passendes Licht |
| [`aura_control`](#usb-verbindung-zum-esp) | USB-Verbindung zum ESP, Einzeltests der Motoren |

Die Einzelprogramme brauchen das Radar oder den ESP für sich allein. Läuft das Webinterface, vorher dort die Motoren ausschalten und den Dienst anhalten: `systemctl --user stop aura-web`.

## USB-Verbindung zum ESP

Den ESP per USB-Datenkabel mit dem Pi verbinden. USB dient der lokalen Kommunikation. Für die Bedieneinheit Raspberry Pi OS mit Python 3 verwenden.

```sh
python3 -m venv .venv-aura
. .venv-aura/bin/activate
pip install -r backend/requirements.txt
ls -l /dev/serial/by-id/
python -m backend.aura_control --port /dev/serial/by-id/DEIN-ESP
```

Falls der ESP keinen Eintrag in `/dev/serial/by-id/` bekommt, das beim Einstecken neu erscheinende Gerät unter `/dev/ttyACM*` verwenden. Falls Raspberry Pi OS den Zugang verweigert, Geräteberechtigung und Benutzergruppe des Ports prüfen. Es soll jeweils nur ein Prozess den Port öffnen. Beim Öffnen deaktiviert der ESP beide Achsen. Beim Verlassen sendet der Client `STOP`. Der ESP-Timeout arbeitet unabhängig.

Vom Prompt aus zuerst `STATUS` verwenden. Dann die tatsächliche Übersetzung, die Impulse pro Motorumdrehung und die Richtung mit `AXIS_CFG` einstellen. Am aktuellen Aufbau (Sockel 3:1, Kopf direkt angetrieben, 3200 Impulse pro Motorumdrehung) lauten sie `AXIS_CFG PAN 3 3200 0` und `AXIS_CFG TILT 1 3200 0`. Bei mechanisch mittig gestellter Achse `ZERO PAN`, `ARM PAN` und für die erste kleine Prüfung `MOVE PAN 1000` eingeben. Für den zweiten Motor `ZERO TILT`, `ARM TILT` und beispielsweise `MOVE TILT 500`. Werte sind Milligrad. `STOP` schaltet beide Treiber und Lichter ab.

Nach Prüfung des tatsächlichen Digitalstreifens stellt `LED_CFG LOWER 23 GRB` den unteren Streifen mit 23 Pixeln ein (oben `LED_CFG UPPER 16 GRB`). `LED LOWER 20 7 0` setzt ein schwaches oranges Licht. Für oben beginnt der Befehl mit `LED_CFG UPPER` beziehungsweise `LED UPPER`. Bei GRBW gehört ein vierter Farbwert dazu. Anzahl und Farbfolge jeweils durch die tatsächlichen Werte ersetzen.

## Stepper mit der Tastatur testen

Auf dem Mac und dem Pi läuft ein geführter Einzeltest für die bereits installierte Firmware `aura_motion`. Vor dem ersten Motorlauf die [Multimeter-Anleitung für U1 und U2](../docs/tests/stepper_platine_messen.md) durchgehen. Den seriellen Monitor schließen. Im AURA-Projektordner mit der oben eingerichteten Umgebung starten:

```sh
.venv-aura/bin/python -m backend.aura_control.steppertest
```

Den USB-Port in der Liste auswählen oder mit `--port /dev/…` angeben. **1** wählt den Sockel, **2** das Display. Die Eingaben bis zum Bedienpult mit Enter bestätigen. Übersetzung und Impulse entsprechend der tatsächlichen Mechanik und den MS-Brücken angeben. Der erste Start übernimmt keine Werte aus einer früheren Sitzung.

| Taste im Bedienpult | Wirkung ohne Enter |
|---|---|
| **Z** | Von Hand eingestellte mechanische Mitte als Nullpunkt übernehmen |
| **A** | Ausgewählten Treiber freigeben, Haltestrom aktiv |
| **+** / **-** | Festes Ziel relativ zur Mitte anfahren, Pan ±1°, Tilt ±0,5° |
| **0** | Zur gesetzten Mitte fahren und halten |
| **T** | Aus der Mitte einmal zum Plus-Ziel und zurück fahren, anschließend beide Treiber ausschalten |
| **Leertaste** / **S** | Beide Treiber sofort per USB stoppen und Referenzen löschen |
| **Q** | Beide Treiber stoppen und zur Achswahl zurückkehren |

Einzelne Zielfahrten halten bis zum Stopp. Bei erneutem Druck auf dieselbe Richtung bleibt das Ziel gleich. Die Anzeige zeigt gezählte Impulse. Am Aufbau Richtung und Rückkehr zur markierten Mitte beobachten. Nach einem Stopp die Mitte von Hand wieder einstellen. Nach einem USB-Fehler das Programm erneut starten. Für den Verbindungsverlust gilt der 1,2-s-Watchdog der Firmware.

## Startfahrt des Kopfs

Ohne Strom sinkt der Kopf nach vorn, aber nicht immer bis zum Anschlag. Deshalb vorher von Hand vorn anlegen. `startfahrt.py` hebt ihn mit dem Firmwarebefehl `HOME TILT` einmal um 25° in die Mitte, hält ihn dort 5 s, senkt ihn um 10° und sperrt die Treiber. Die letzten rund 15° sinkt er von selbst. **Nur beaufsichtigt** und nur, wenn der Kopf vorn am Anschlag liegt: Der ESP erkennt die Ausgangsstellung nicht. Es fährt erst nach Eingabe von `FREI`.

```sh
PY=~/.venvs/aura-display/bin/python
$PY -m backend.aura_control.startfahrt                 # Haltezeit mit --sekunden, höchstens 60
$PY -m unittest backend.aura_control.test_startfahrt   # gegen die Firmware-Simulation
```

Aus Python hebt `startfahrt.ausfuehren(link)` den Kopf und lässt ihn in der Mitte freigegeben. Danach sind `MOVE TILT` und Gesten in derselben Sitzung möglich. Geste, Emotionen und „aufmerksam“ beginnen selbst mit der Startfahrt und senken den Kopf am Ende ab. **Vor jedem dieser Programme den Kopf vorn anlegen, nicht mehr auf die Mitte stellen.** Aus der Mitte würde er 25° zu weit nach oben fahren. Der Tastaturtest arbeitet weiter mit der von Hand eingestellten Mitte. Eine ältere Firmware antwortet mit `bad_command`, dann bewegt sich nichts. [Protokoll](../docs/tests/startfahrt_kopf_2026-12-26.md)

## Geste „ja“

`backend/aura_control/geste.py` lässt den oberen Motor in kleiner werdenden Schwüngen nicken (−9°, +4°, −7°, +2°, −4°, 0°, rund 3,6 s). Auch am montierten Kopf erlaubt, aber **nur beaufsichtigt**: Kopf vorn am Anschlag anlegen (es beginnt mit der [Startfahrt](#startfahrt-des-kopfs)), Kabelweg frei, 12 V jederzeit trennbar. Nach einem Umbau am Kopf zuerst eine kleine Fahrt, etwa ±0,5° mit dem [Tastaturtest](#stepper-mit-der-tastatur-testen). Das Programm fährt erst nach Eingabe von `FREI`.

```sh
PY=~/.venvs/aura-display/bin/python
$PY -m backend.aura_control.geste ja
$PY -m unittest backend.aura_control.test_geste        # gegen die Firmware-Simulation
```

Aus Python fährt `geste.ausfuehren(link, "ja")` die Geste in einer offenen `AuraLink`-Sitzung. Der Tilt muss dafür freigegeben sein und in der Mitte stehen, danach hält er dort. Bei einem Fehler stoppt die Funktion beide Achsen. Plus hebt den Kopf. Mit Augen und Licht läuft sie über [`aura_ausdruck`](#augen-licht-und-motoren-zusammen), dort gibt es auch Gesten mit dem unteren Motor. Im [Webinterface](#webinterface) lassen sich alle Gesten nach der Motorfreigabe auslösen.

## Verwendung aus Python

```python
from backend.aura_control.serial_link import AuraLink

with AuraLink("/dev/serial/by-id/DEIN-ESP") as aura:
    print(aura.status())
```

Die Verbindung dient der manuellen Inbetriebnahme und als Bibliothek für die übrigen Pakete. Das serielle Protokoll sendet eine nummerierte ASCII-Zeile je Anfrage und erhält eine JSON-Zeile mit derselben ID und `ok`. Der Handshake meldet Protokollversion 1. Der Client hält die Sitzungsüberwachung im Hintergrund aufrecht. [pySerial-Zugriff](https://pyserial.readthedocs.io/en/latest/pyserial_api.html)

## Augen auf dem Runddisplay

`backend/aura_display` zeichnet 17 animierte Emotionen auf das GC9B72. Verdrahtung und Einrichtung der Umgebung stehen im [Displayprotokoll](../docs/tests/display_gc9b72_pi5.md). Aufruf im Projektordner:

```sh
PY=~/.venvs/aura-display/bin/python
$PY -m backend.aura_display                            # alle nacheinander
$PY -m backend.aura_display freude traurig --sekunden 6
$PY -m backend.aura_display --auswahl                  # per Nummer oder Name wählen
$PY -m backend.aura_display --vorschau augen.png       # Übersichtsbild ohne Display
$PY -m unittest backend.aura_display.test_augen        # Tests ohne Display
```

Formen, Farben und Bewegungen stehen in `EMOTIONEN` in `aura_display/augen.py`. `Gesicht.setze(name, t)` wechselt die Emotion mit weichem Übergang, `Gesicht.blick(x, y)` lenkt den Blick. Die LED-Streifen lassen sich mitsteuern (nächster Abschnitt). Im [Webinterface](#webinterface) reagieren die Augen auf die Context Engine und auf erkannte Gesten. Am 22.12.2026 liefen alle Emotionen bei 10 MHz SPI-Takt mit 30 Bildern/s (eingestellte Obergrenze).

### Licht passend zu den Emotionen

Mit `--licht` leuchten beide LED-Streifen passend zur Emotion, zum Beispiel blau atmend bei `traurig` und unten schwach atmend bei `schlafend`. Auf dem ESP muss dafür die [Protokoll-Firmware](../docs/INBETRIEBNAHME.md#pi-firmware-für-licht-und-achsen-aus-dem-backend) laufen, und pySerial muss in der Umgebung vorhanden sein.

```sh
$PY -m backend.aura_display --auswahl --licht          # Standardhelligkeit 16
$PY -m backend.aura_display traurig --licht 8          # dunkler, erlaubt sind 1 bis 24
$PY -m unittest backend.aura_display.test_licht        # gegen die Firmware-Simulation
```

Die Helligkeit ist ein Kanalwert von 255. Die Grenze 24 ist vorläufig, weil die Streifen am 5-V-Pin des ESP hängen und der Strom nicht gemessen ist. Farben und Verläufe stehen in `LICHTER` in `aura_display/licht.py`. Dieses Programm sendet nur LED-Befehle und belegt den USB-Port allein. Licht und Motorfahrten zusammen steuert [`aura_ausdruck`](#augen-licht-und-motoren-zusammen). Beim Beenden sendet die Sitzung `STOP`, die LEDs gehen aus. Bricht die Verbindung ab, laufen die Augen weiter.

## Person mit der Kamera finden

`backend/aura_vision` sucht mit YOLOv8s auf dem Hailo-8 nach Personen und zeigt an, um wie viel Grad AURA sich drehen würde. **Es bewegt nichts.** Bilder bleiben im Arbeitsspeicher, es wird niemand identifiziert. Die Kamera startet erst nach Eingabe von `KAMERA`.

```sh
PY=~/.venvs/aura-display/bin/python
$PY -m backend.aura_vision --chiptest                  # nur Rechenzeit, Kamera bleibt aus
$PY -m backend.aura_vision --sekunden 20               # Person suchen
$PY -m backend.aura_vision --vorschau                  # Live-Bild mit Rahmen auf dem Pi-Bildschirm
$PY -m unittest backend.aura_vision.test_vision        # ohne Kamera und Chip, braucht ffmpeg
```

- In der Vorschau ist das gewählte Ziel grün, weitere Personen sind gelb, unsichere und nicht beachtete Treffer grau. `q` beendet.
- Die Kamera ist kopfüber montiert, das Bild wird deshalb um 180° gedreht. Nach dem Umbau `MONTAGE_GRAD` in `kamera.py` auf 0 setzen oder `--montage 0` angeben.
- Das Modell `yolov8s_h8.hef` liegt in `~/.local/share/aura/models/`, nicht im Repo. Anderer Ort über `AURA_MODELL` oder `--modell`.
- Der Chip ist nur während des Laufs belegt. Ein anderes Programm kann ihn nicht gleichzeitig nutzen.
- Der Bildwinkel (82°) stammt aus einer Messung mit ±5° Drehung nahe der Bildmitte. Am Bildrand ist er ungeprüft. Die Herstellerangabe für die vermutete Kamera (148°) passt nicht dazu. Anderer Wert mit `--bildwinkel`.
- Fehlt `/dev/hailo0` nach einem Kernel-Update, muss der Treiber neu gebaut werden.
- Erster Lauf am 25.12.2026, 20 s: 30 Bilder/s, 10 ms je Bild auf dem Chip, 59 % eines Prozessorkerns samt ffmpeg. Es wurden zwei verschiedene Ziele gemeldet (etwa 40° rechts und 58° links, noch ohne Bilddrehung, also seitenverkehrt, und mit 148° gerechnet, also zu groß), die Zuordnung ist nicht geprüft.
- Alle Messwerte: [Protokoll](../docs/tests/person_drehung_2026-12-25.md).
- HailoRT 4.23 stürzt beim Freigeben des Chips zeitweise ab. Deshalb wartet `hailo.py` vorher 0,3 s.
- **Noch offen:** Winkel am Bildrand und Fehlerkennungen prüfen. Diese Vorschau zeigt die laufende Kamera nicht am Gerät an, der Ablauf „aufmerksam“ und das Webinterface tun es mit einem roten Punkt.

### Erste Drehung nach Kamerabild

`drehtest.py` fährt nur den unteren Motor und nur nach Eingabe von `FREI`. **Nur beaufsichtigt:** Sockel auf der Markierung, Kabelweg frei, 12 V jederzeit trennbar, Person sitzt still.

```sh
$PY -m backend.aura_vision.drehtest messen             # ±5°, bestimmt Drehrichtung und Bildwinkel
$PY -m backend.aura_vision.drehtest person             # einmal zur Person, höchstens ±10°
$PY -m unittest backend.aura_vision.test_drehtest      # Firmware-Simulation, etwa 45 s
```

- `messen` legt das Ergebnis in `~/.local/share/aura/kamera_messung.json` ab, `person` braucht es. Nach einem Umbau der Kamera neu messen.
- Bilder zählen nur im Stillstand. Ohne klare Person wird der Motor nicht freigegeben. Geht sie später verloren oder springt das Ziel, fährt der Rumpf zur Mitte zurück.
- Bei Strg+C, Motor- oder Kamerafehler bleibt er sofort stehen und wird gesperrt. Dann vor dem nächsten Lauf von Hand auf die Markierung stellen.
- Stand 25.12.2026: `messen` einmal am Aufbau gelaufen. Person bei 0,520 (Mitte), 0,457 (+5°), 0,578 (−5°) und 0,529 (wieder Mitte) der Bildbreite. Plus dreht nach rechts im Bild. `person` lief danach ebenfalls einmal: Person bei −5,9°, Drehung auf −5,9°, Rest −0,5°, zurück zur Mitte. Nachstellen, Zielverlust und Drehung nach rechts sind nur in der Simulation geprüft.

### AURA macht auf sich aufmerksam

`aufmerksam.py` zeigt „hinweis“ mit Augen und Licht, sucht mit der Kamera eine Person, dreht den Rumpf bis ±20° zu ihr, nickt und fährt zur Mitte zurück. Es startet nur nach Eingabe von `FREI` und braucht die Messung aus `drehtest messen`. **Nur beaufsichtigt**, es gelten die Bedingungen des nächsten Abschnitts.

```sh
$PY -m backend.aura_vision.aufmerksam
$PY -m backend.aura_vision.aufmerksam --radar          # erst starten, wenn das Radar jemanden meldet
$PY -m unittest backend.aura_vision.test_aufmerksam    # Firmware-Simulation, etwa 45 s
```

- Solange die Kamera läuft, steht unten auf dem Display ein roter Punkt. Kann er nicht angezeigt werden, bleibt die Kamera aus.
- Zuerst hebt die Startfahrt den Kopf, am Ende wird er abgesenkt. Wird niemand gefunden, bleibt es dazwischen bei Augen und Licht. Geht die Person während der Drehung verloren, fährt AURA ohne Nicken zur Mitte.
- Bei Strg+C oder einem Fehler stoppen die Motoren ohne Rückfahrt.
- Aus Python: `mache_aufmerksam(aura, kamera, messung)`.
- Mit `--radar` wartet das Programm nach `FREI` bis zu 60 s auf Anwesenheit (andere Zeit als Zahl dahinter, höchstens 300). So lange sind Motoren und Kamera aus. Danach läuft der Ablauf genau einmal. Gedreht wird nur, wenn auch die Kamera eine Person findet, die Startfahrt des Kopfs kommt aber schon vorher. Ist beim Start schon jemand da, beginnt es sofort. Am 29.12.2026 einmal am Aufbau mit Person am Platz gelaufen, das Warten im leeren Raum ist noch nicht geprüft.
- Am 25.12.2026 zweimal am Aufbau gelaufen, einmal mit 20° Drehung ([Protokoll](../docs/tests/person_drehung_2026-12-25.md#ablauf-aura-macht-auf-sich-aufmerksam)). Am 26.12.2026 einmal mit Startfahrt ([Protokoll](../docs/tests/startfahrt_kopf_2026-12-26.md#geste-und-emotion-mit-startfahrt)).

## Augen, Licht und Motoren zusammen

`backend/aura_ausdruck` zeigt jede der 17 Emotionen mit Augen, LED-Streifen und passender Bewegung. Das Programm fährt erst nach Eingabe von `FREI`. **Nur beaufsichtigt:** Sockel auf der Markierung, Kopf von Hand vorn am Anschlag (es beginnt mit der [Startfahrt](#startfahrt-des-kopfs)), Kabelweg frei, 12 V jederzeit trennbar. Nach einem Umbau am Kopf zuerst eine kleine Fahrt, etwa ±0,5° mit dem [Tastaturtest](#stepper-mit-der-tastatur-testen).

```sh
PY=~/.venvs/aura-display/bin/python
$PY -m backend.aura_ausdruck                           # alle nacheinander
$PY -m backend.aura_ausdruck freude traurig            # nur diese
$PY -m backend.aura_ausdruck --auswahl                 # Emotion oder Geste per Eingabe
$PY -m backend.aura_ausdruck nein nachdenklich nachdenken   # Gesten, auch mit Emotionen gemischt
$PY -m backend.aura_ausdruck --motoren keine           # auch unten oder oben, Standard beide
$PY -m unittest backend.aura_ausdruck.test_ausdruck    # Simulation, mit AURA_ALLE=1 alles
```

Für spätere Interaktion gibt es die Klasse `Ausdruck` in `ausdruck.py`: `zeige("freude")` und `geste("ja")` kehren sofort zurück, `warte()` wartet auf das Ende der Bewegung. Sie nimmt nur bekannte Namen an, keine freien Motorwerte. Eine neue Emotion löst die laufende nach dem aktuellen Schwung ab.

**Gesten:** Augen und Licht bleiben dabei bei der aktuellen Emotion, am Ende stehen die bewegten Achsen in der Mitte.

| Geste | Bewegung |
|---|---|
| `ja` | Nicken |
| `nein` | schnelles Kopfschütteln mit dem unteren Motor, bis ±10° |
| `umschauen` | langsam nach beiden Seiten, bis ±15° |
| `verbeugen` | Kopf 9° nach vorn, kurz halten, wieder hoch |
| `nachdenken` | Kopf hoch und zur Seite, verweilen, zurück |

Die vier neuen Gesten und das stärkere Schütteln bei `veraergert` liefen am 28.12.2026 einmal am Aufbau ([Protokoll](../docs/tests/startfahrt_kopf_2026-12-26.md#neue-gesten-28122026)). Seitdem schütteln `nein` (bis ±10°) und `veraergert` (bis ±8°) mit dem schnellen Fahrbefehl `FAST PAN` (bis 600 Hz). Auch das lief am 28.12.2026 einmal am Aufbau. Eine ältere Firmware antwortet darauf mit `bad_command`, dann werden beide Motoren gesperrt.

Die Bewegungen stehen in `BEWEGUNGEN` und `GESTENFOLGEN` in `bewegung.py`, begrenzt auf ±20° unten und ±10° oben. Die Achsen fahren nacheinander. Am Ende geht es zur Mitte, der Kopf wird um 10° abgesenkt, danach sind beide Treiber gesperrt. Bei einem Fehler oder Strg+C stoppen die Motoren sofort ohne Rückfahrt.

- Damit das Licht während der Schwünge weiterläuft, braucht der ESP eine Firmware, deren `STATUS` den Eintrag `led_while_moving` enthält (`./kombitest.py --flash-pi`). Mit einer älteren Firmware pausiert das Licht während der Fahrt.
- Am 25.12.2026 liefen alle 17 Emotionen mit beiden Motoren durch, siehe [Protokoll](../docs/tests/ausdruck_2026-12-25.md), bis 28.12.2026 auch alle mit Startfahrt ([Protokoll](../docs/tests/startfahrt_kopf_2026-12-26.md#übrige-16-emotionen-28122026)).
- Plus hebt den Kopf, am Aufbau gesehen am 26.12.2026.
- Bei `--auswahl` bleibt der Haltestrom bis zum Beenden an. Die Erwärmung ist nicht gemessen.

## Anwesenheit per Radar

`backend/aura_radar` liest den LD2412S am UART des Pi 5. Messwerte, Einstellungen und Einschränkungen stehen im [Radarprotokoll](../docs/tests/radar_ld2412_pi5.md). Es darf jeweils nur ein Prozess den Port öffnen.

```sh
python3 -m backend.aura_radar.praesenz                 # Ereignisse als JSON-Zeilen
python3 -m backend.aura_radar.ld2412 --sekunden 30     # Rohwerte anzeigen
python3 -m backend.aura_radar.konfig lesen             # Einstellungen auslesen
python3 -m backend.aura_radar.konfig einmessen         # leeren Raum einmessen, ändert den Sensor
python3 -m unittest backend.aura_radar.test_ld2412 backend.aura_radar.test_praesenz
```

Die Ereignisse heißen `anwesend`, `abwesend` und `unbekannt` (keine gültigen Daten seit 2 s). `abwesend` kommt etwa 13 s nach dem Verlassen: 10 s Nachlauf im Sensor und 3 s Entprellung. Aus Python liefert `praesenz.ereignisse(uart)` dieselben Ereignisse.

## Context Engine

`backend/aura_context` entscheidet aus Radaranwesenheit, Uhrzeit und bisherigen Meldungen zwischen `aufmerksam` und `do_nothing` und speichert jede geänderte Entscheidung mit Begründung. **Sie schlägt nur vor:** Es gibt keine Verbindung zu Motoren, Licht oder Kamera. Das [Webinterface](#webinterface) führt dieselbe Engine aus und kann eine Meldung mit Augen und Licht zeigen. Die Optionen unten gelten nur für `laufen`, das Webinterface speichert eigene Einstellungen.

```sh
python3 -m backend.aura_context laufen                 # bis Strg+C, belegt den Radar-Port
python3 -m backend.aura_context verlauf --anzahl 20    # letzte Entscheidungen
python3 -m backend.aura_context pause                  # wirkt auch auf eine laufende Engine
python3 -m backend.aura_context weiter
python3 -m unittest backend.aura_context.test_context  # ohne Hardware
```

Die erste zutreffende Regel gewinnt:

| Regel | Bedeutung | Einstellung (Startwert) |
|---|---|---|
| `pause` | vom Nutzer pausiert | `pause` / `weiter` |
| `radar_unbekannt` | keine gültigen Radardaten | |
| `niemand_da` | Radar meldet niemanden | |
| `ruhezeit` | keine Meldungen in der Ruhezeit | `--ruhe 22:00-07:00` oder `aus` |
| `schon_gemeldet` | einmal je Anwesenheit reicht | aus mit `--wiederholen`, dann zählt nur der Mindestabstand |
| `zu_kurz_da` | Vorbeigehen zählt nicht | `--verweilen 10` Sekunden |
| `tageslimit` | höchstens so viele Meldungen am Tag | `--max-pro-tag 6` |
| `abstand` | Mindestabstand zwischen Meldungen | `--abstand 30` Minuten |
| `person_da` | keine Regel spricht dagegen: `aufmerksam` | |

- Die Startwerte sind Annahmen und nicht mit Nutzenden erprobt.
- Auch ein nicht ausgeführter Vorschlag zählt für Mindestabstand und Tageslimit.
- Der Verlauf liegt in `~/.local/share/aura/kontext.sqlite`, außerhalb des Repos (andere Datei mit `--db`). Er zeigt, wann jemand am Platz war. Die Datei ist nur für den eigenen Benutzer lesbar, Einträge werden beim Start von `laufen` nach 30 Tagen gelöscht.
- Am 29.12.2026 am echten Radar mit Person am Platz geprüft: Ruhezeit, Meldung nach 10 s, danach Nichtstun, Mindestabstand auch nach einem Neustart. Seitdem läuft sie im Webinterface mit und hat am Radar auch Wechsel zwischen anwesend und abwesend verarbeitet. Ob jeder Wechsel stimmte, ist nicht abgeglichen.

## Webinterface

`backend/aura_web` liest das Radar, führt die Context Engine aus und zeigt beides im Browser. Es braucht nur die Standardbibliothek und die vorhandene Umgebung.

```sh
PY=~/.venvs/aura-display/bin/python
$PY -m backend.aura_web passwort       # einmalig, oder zum Ändern (beendet alle Anmeldungen)
$PY -m backend.aura_web starten        # http://<hostname>.local:8080, Strg+C beendet
$PY -m unittest backend.aura_web.test_web backend.aura_web.test_motoren   # c++ nötig
```

| Bereich | Inhalt |
|---|---|
| Start | Entscheidung mit Begründung, Regelkette, Radar, Meldungen heute, Kamerastatus, Pause |
| Verlauf | Tagesverlauf, Entscheidungen, Bedienung |
| Auswertung | 7, 14 oder 30 Tage: Kennzahlen, Anwesenheit je Tag, Wochenraster, Häufigkeit der Regeln, CSV |
| Statusleiste | Auf jeder Seite oben, je ein Symbol mit Kurztext: AURA, Radar, Augen und Licht, Motoren mit Winkeln, Kamera mit Restzeit, letzte erkannte Geste. Ohne Verbindung wird sie blass und meldet das |
| Steuerung | Motoren, fünf Gesten, 17 Emotionen, Farbe und Helligkeit je Streifen, Kamera |
| Regeln | Ruhezeit, Verweildauer, Abstand, Tageslimit (bis 1440), wiederholt melden (Abstand dann mindestens 1 min), Reaktion bei einer Meldung, Verlauf löschen |

**Motoren (nur beaufsichtigt, docs/FAHRGRENZEN.md)**
- **Einschalten:** Vorher den Kopf von Hand vorn an den Anschlag legen und den Sockel auf die Markierung drehen. Der Knopf „Motoren einschalten“ startet dann sofort die Startfahrt, ohne weitere Rückfrage. Nur die Seite, die gerade steuert, kann fahren: unten bis ±20°, oben bis ±10°.
- **Steuerung übernehmen:** Sind die Motoren an, zeigt jede andere Seite „Steuerung hierher übernehmen“. Das bewegt nichts und verlängert die gewählte Zeit nicht. Die bisherige Seite kann sofort nicht mehr fahren, das Lebenszeichen muss ab dann von der neuen kommen. Am 30.12.2026 am Aufbau geprüft: Übernahme protokolliert, danach lief „Zur Person“ von der neuen Seite aus, in Ordnung.
- **STOPP:** Auf jeder Seite sichtbar, auch mit der Taste Esc. Sperrt beide Treiber sofort, auch in der Startfahrt, danach lässt der Pi keinen Fahrbefehl mehr durch. Der Kopf sinkt ab. War der Rumpf gedreht, den Sockel von Hand auf die Markierung zurückstellen, denn die nächste Freigabe nimmt die Stellung als Mitte.
- **Totmann:** Sendet die Seite 5 s kein Lebenszeichen (geschlossen, Handy gesperrt, WLAN weg), wird sofort gesperrt.
- **Ausschalten:** Die Motoren bleiben an, bis du sie ausschaltest oder die gewählte Zeit ab dem Einschalten abläuft (5, 15, 30, 60 oder 120 min, Vorgabe 15 min, bei ausgeschalteten Motoren änderbar). Dann fährt AURA zur Mitte, senkt den Kopf ab und sperrt. Wie warm Motoren und Treiber bei mehr als 15 min Halten werden, ist nicht geprüft.
- **Context Engine:** Die Reaktion „hinweis“ nickt nur während einer Freigabe, sonst bleibt es bei Augen und Licht.

**Sicherheit und Privatsphäre**
- **Kamera:** Nur auf Knopfdruck („Einschalten“ bei der Kamera oder „Zur Person“), höchstens 10 min (Drehung zur Person 60 s), nur mit rotem Punkt auf dem Display. Übertragen werden Rahmen, Bilder nur nach „Bild zeigen“ und nur bis die Kamera ausgeht. Pause schaltet sie aus.
- **Zugang:** Passwort (gespeichert als scrypt-Hash in `~/.config/aura/web.json`), nach fünf Fehlversuchen eine Minute Sperre je Adresse. Nur Adressen aus privaten Netzen werden bedient.
- **Unverschlüsselt:** Die Verbindung läuft über HTTP. Wer im WLAN mitliest, kann Passwort, Verlauf und ein eingeblendetes Kamerabild sehen und AURA bedienen. Nur im eigenen Heimnetz nutzen, keine Portfreigabe im Router einrichten und kein sonst benutztes Passwort nehmen.
- **Verlauf:** Zusätzlich zu den Entscheidungen werden Anwesenheitszeiten und Bedienung in derselben Datei gespeichert, nach 30 Tagen gelöscht und sind unter „Regeln“ löschbar. Eine heruntergeladene CSV-Datei bleibt davon unberührt.

**Gesten der Person (`aura_vision/gesten.py`, `hand.py`):** YOLOv8m-pose findet auf dem Hailo-8 Schultern, Ellbogen und Handgelenke. Für Fingerzeichen schneidet AURA die Hand aus dem Bild in voller Auflösung, das Modell Hand Landmark Lite liefert 21 Handpunkte. Feste Regeln deuten beides. Ausgewertet wird die nächste Person, niemand wird identifiziert.

| Geste | Regel | Antwort | Bei freigegebenen Motoren |
|---|---|---|---|
| Winken | Hand über der Schulter, drei Schwünge in 2 s | „freude“ | nicken |
| Hand heben | eine Hand 1 s ruhig über der Schulter | „aufmerksam“ | nicken |
| Beide Hände heben | beide 1 s ruhig über den Schultern | „ueberrascht“ | verbeugen |
| Daumen hoch | Faust, Daumen nach oben | „freude“ | nicken |
| Daumen runter | Faust, Daumen nach unten | „traurig“ | verbeugen |
| Victory | Zeige- und Mittelfinger gespreizt nach oben | „zwinkern“ | nicken |
| Zeigefinger hoch | nur der Zeigefinger nach oben | „neugierig“ | keine Bewegung |
| OK | Daumen und Zeigefinger als Ring, andere gestreckt | „verliebt“ | nicken |

- Bei jeder erkannten Geste blinken beide LED-Streifen dreimal und leuchten dann bis 4 s: Winken gelb, Hand heben weiß, beide Hände orange, Daumen hoch grün, Daumen runter rot, Victory violett, Zeigefinger blau, OK türkis. Das Signal nutzt immer die höchste erlaubte Stufe (24 von 255), auch bei fest gewählter Farbe.
- Fingerzeichen etwa auf Brusthöhe 0,8 s halten, Ellbogen und beide Schultern im Bild. Sie gehen „Hand heben“ vor.
- Danach die Hände senken, die nächste Geste zählt frühestens nach 2,5 s. Gesten sind kein Ersatz für STOPP.
- Zwei Modelle einmalig laden (31 und 3 MB, nicht im Repo, anderer Ort über `AURA_POSE_MODELL` und `AURA_HAND_MODELL`):
  `curl -o ~/.local/share/aura/models/yolov8m_pose_h8.hef https://hailo-model-zoo.s3.eu-west-2.amazonaws.com/ModelZoo/Compiled/v2.17.0/hailo8/yolov8m_pose.hef`
  `curl -o ~/.local/share/aura/models/hand_landmark_lite_h8.hef https://hailo-model-zoo.s3.eu-west-2.amazonaws.com/ModelZoo/Compiled/v2.17.0/hailo8/hand_landmark_lite.hef`
- Tests: `$PY -m unittest backend.aura_vision.test_gesten`
- Stand 29.12.2026: Regeln mit künstlichen Bewegungen und Händen geprüft. Mit einem Foto als Testfilm statt Kamera wurden Daumen hoch und Daumen runter nach 0,9 s gemeldet, bei rund 15 Auswertungen/s und etwa 50 % eines Prozessorkerns (ohne ffmpeg). Victory und Zeigefinger sind nur mit je einer Nahaufnahme geprüft, OK nur mit künstlichen Punkten. In 128 Alltagsbildern (COCO128) gab es drei falsche Zeichen, jeweils im Einzelbild ohne Haltezeit. Mit der Kamera im Rumpf wurden am 29.12.2026 Daumen hoch, Hand heben und Zeigefinger gemeldet (Protokoll), die Trefferquote ist nicht gemessen.

**Gleichzeitiger Betrieb:** Solange das Webinterface läuft, ist das Radar belegt, `aufmerksam --radar` und `aura_context laufen` gehen dann nicht. Der ESP ist nur belegt, solange Motoren, Augen, Licht oder Kamera an sind. Für die Kamera muss der Hailo-Chip frei sein.

**Autostart:** Auf dem Raspberry Pi 5 seit 30.12.2026 als Benutzerdienst `aura-web` eingerichtet ([Vorlage und Befehle](aura_web/aura-web.service)). Motoren und Kamera bleiben nach dem Start aus. Nach einem Absturz startet er nach 10 s neu (geprüft), nach einem Neustart des Pi am 30.12.2026 lief er von selbst. Neustart des Dienstes nach Änderungen am Python-Code: `systemctl --user restart aura-web`, vorher die Motoren ausschalten. Nicht zusätzlich von Hand starten.

**Geprüft am 29. und 30.12.2026:** Radar, Entscheidungen, Pause, Regeln, Augen, Licht und Hinweis am Gerät. Am Aufbau liefen drei Startfahrten, Emotionen mit Bewegung, die Gesten „umschauen“ und „nachdenken“ und die Drehung zur Person sauber, das selbsttätige Absenken ist dreimal protokolliert (damals nach 3 min ohne Befehl). Mit dem neuen Motorschalter liefen Drehen über den Regler bis ±16°, STOPP während einer Drehung, Kopfschütteln, Verbeugen und das Ausschalten nach gewählten 5 min (Protokoll, in Ordnung). Am Abend des 30.12.2026 blieben die Motoren rund 17 min am Stück an, die Temperatur wurde nicht gemessen. Eine Freigabe brach um 22:37 Uhr nach 20 s mit `Display oder ESP gestört: Write timeout` ab, AURA sperrte die Motoren selbst. Der nächste Versuch eine halbe Minute später lief, die Ursache ist offen. Um 23:15 Uhr löste der Totmann am Aufbau aus (Protokoll: „Die Seite meldet sich nicht mehr“), die Reaktionszeit wurde nicht gemessen. Neigen über den Regler lief um 23:26 Uhr am Aufbau auf +1° und +2°, in Ordnung. Größere Winkel und die Richtung nach vorn sind über den Regler nur in der Simulation geprüft. Darstellung in Chromium für PC und Handygröße.

**Oberer LED-Streifen:** Am 29.12.2026 direkt mit Rot, Grün, Weiß und Blau geprüft, alle Farben leuchten. Bei der Emotion „schlafend“ bleibt er absichtlich aus, bei „müde“ und „traurig“ leuchtet er schwach.
