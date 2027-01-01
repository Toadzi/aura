# AURA – Physical AI Agent

**Projektdokumentation**  
**Kontext:** Semesterprojekt „Interaktive Medien 5“ (HS 2026)  
**Stand:** 30.12.2026. Design **V12.4 W**, drehbarer Rumpf mit neigbarem Kopf. Frühere Entwürfe stehen in der [Entwicklungsgeschichte](ENTWICKLUNG.md).

## 0. Aktueller Stand

**Design V12.4 W:** AURA hat einen drehbaren Rumpf und einen Kopf mit Runddisplay, der in einer Gabel nickt. Der Raspberry Pi 5 mit AI HAT+ steht hochkant über der vorhandenen Drehscheibe. Die Variante W ist für Winkelstecker ausgelegt, mit geschlossenen Seiten und einem mittigen Kabelauslass über den hinteren Lüftungsschlitzen. Die Drehscheibe liegt 85 mm über dem Tisch, im CAD ist AURA in Neutralstellung 292 mm hoch. Unterlagen: [Projekt-README](../README.md), [3D-Dateien](../3d-dateien/README.md), [Einbau und Passproben](../3d-dateien/anleitungen/rumpf_und_pi.md), [Gabel und Wellenklemmung](../3d-dateien/anleitungen/gabel_und_welle.md), [Display und Kabelweg](../3d-dateien/anleitungen/display_und_kabel.md). Für V12.4 gibt es keine allgemeine Druck- oder Fahrfreigabe, beaufsichtigte Testfahrten regeln die [Fahrgrenzen](FAHRGRENZEN.md).

**Aufbau:** Die Platine ist fertig gelötet. Die untere Mechanik ist montiert und nutzt ein 20-Zähne-Motorritzel und ein 60-Zähne-Abtriebsrad (3:1). Der untere LED-Streifen ist montiert und an GPIO21 angeschlossen. Oberer Motor und oberer LED-Streifen (GPIO22) sind angeschlossen. Am C6 liegen GPIO21 und GPIO22 an innenliegenden Lötaugen. Die J6-Positionen des früheren MuseLab-Plans gelten nur für das dort beschriebene Boardlayout. Kopf und Rumpf sind montiert, das Runddisplay sitzt im Kopf (Stand 30.12.2026). Im Rumpf ist weiterhin die Schwarz-Weiß-USB-Kamera eingebaut, die Camera Module 3 Wide fehlt noch. Die Passproben aus Abschnitt 4 sind nicht protokolliert.

**Controller und Firmware:** Am Aufbau arbeitet ein ESP32-C6, per USB am Raspberry Pi 5 angeschlossen, [Bedienung und Flash-Anleitung](INBETRIEBNAHME.md). Seit dem 22.12.2026 läuft darauf die [Protokoll-Firmware](INBETRIEBNAHME.md#pi-firmware-für-licht-und-achsen-aus-dem-backend) für das Pi-Backend, zuletzt am 28.12.2026 mit dem Fahrbefehl `FAST PAN` aufgespielt. Der [Kombitest](../firmware/aura_motion/README.md#kombitest-am-montierten-aufbau) lässt sich mit `./kombitest.py --flash` zurückspielen und dient als Diagnosewerkzeug mit kleinen Teilfahrten. Am Sockel fährt der Kombitest je 26, 80 oder 133 Impulse pro Teilfahrt, oben 4, 8 oder 16. Die großen Profile des früheren Freiwellentests dürfen am montierten Aufbau nicht gestartet werden.

**LED unten** ([Protokoll](tests/kombitest_led_2026-12-19.md)): 5-V-Band an GPIO21 mit **23 Pixeln** und Farbreihenfolge **GRB**. Diese Werte sind im Kombitest als Startwert hinterlegt. Am 20.12.2026 lief der Nachtest mit [`led_unten.py`](../firmware/aura_motion/tests/led_unten.py). Rot, Grün, Blau und Weiß stimmen, die Helligkeitsstufen 1–32/32 und das Atmen sind gleichmäßig. Die Datenleitung geht direkt ohne Pegelwandler, die Versorgung vorläufig aus dem 5-V-Pin des ESP.

**LED oben** (gleiches Protokoll, Test am 22.12.2026): Band an GPIO22 mit **16 Pixeln** (gezählt) und Farbreihenfolge **GRB**. Beide Streifen leuchten und die Farben stimmen. Die 16 Pixel sind seit dem Upload am 22.12.2026 im Kombitest als Startwert hinterlegt.

**Personenerkennung (25.12.2026, [Protokoll](tests/person_drehung_2026-12-25.md)):** YOLOv8s findet Personen auf dem Hailo-8 mit 30 Bildern/s im Bild der USB-Kamera, die im Rumpf sitzt. Im Ablauf „AURA macht auf sich aufmerksam“ zeigt AURA „hinweis“, dreht sich beaufsichtigt bis ±20° zur Person und nickt. Ein roter Punkt auf dem Display zeigt dabei die laufende Kamera. Mit `--radar` startet der Ablauf erst, wenn das Radar jemanden meldet, am 29.12.2026 einmal mit Person am Platz gelaufen ([Radarprotokoll](tests/radar_ld2412_pi5.md)). Im Webinterface startet „Zur Person“ die Drehung auf Knopfdruck. Automatisches Verfolgen fehlt.

**Augen und Licht (22.12.2026):** Das Runddisplay zeigt [17 animierte Emotionen](../backend/README.md#augen-auf-dem-runddisplay), beide LED-Streifen leuchten auf Wunsch [passend mit](../backend/README.md#licht-passend-zu-den-emotionen). Am Aufbau in Ordnung. Seit dem 25.12.2026 laufen Augen, Licht und beide Motoren zusammen ([Emotionstest](tests/ausdruck_2026-12-25.md)). Im Webinterface reagieren sie auf Meldungen der Context Engine und auf erkannte Gesten.

**Radar (22./23.12.2026, [Protokoll](tests/radar_ld2412_pi5.md)):** Der LD2412S hängt direkt am UART des Pi 5 (GPIO14/15, `/dev/ttyAMA0`). Nach einer Hintergrundkorrektur meldete er den leeren Raum 45 s lang als leer und die sitzende Person 30 s lang als anwesend. Danach wurden die Schwellen im Nahbereich geändert, mit ihnen ist der leere Raum noch nicht geprüft. Der gemeldete Abstand ist ungenau. Empfohlener Einbauort: vorn im Rumpf neben der Kamera. Als Auslöser für „aufmerksam“ ist es angebunden, und die Context Engine nutzt es.

**Context Engine (29.12.2026, [Beschreibung](../backend/README.md#context-engine)):** Eine erste Fassung entscheidet mit festen Regeln zwischen `aufmerksam` und `do_nothing` und speichert jede Entscheidung mit Begründung in SQLite. Sie schlägt nur vor und bewegt nichts. Eine Meldung mit Augen und Licht führt erst das Webinterface aus, dort läuft die Engine seit dem 29.12.2026 im Alltag mit. Auf Wunsch meldet sie sich wiederholt, solange jemand da ist. Die Startwerte der Regeln sind nicht mit Nutzenden erprobt, der Kamerazustand als Eingang fehlt.

**Webinterface (29.12.2026, [Beschreibung](../backend/README.md#webinterface)):** Im Heimnetz mit Passwort erreichbar. Es zeigt Radar, Entscheidungen mit Begründung, Tagesverlauf und Kamerastatus, wertet die Anwesenheit aus, schaltet Pause, Augen, Licht und Kamera und ändert die Regeln der Context Engine. Nach einer Freigabe am Gerät fährt es auch beide Motoren: Winkel, Gesten, Emotionen mit Bewegung und Drehung zur Person. Das Kamerabild lässt sich im Heimnetz einblenden, gespeichert wird es nicht. AURA erkennt lokal Winken, Hand heben, beide Hände heben, Daumen hoch und runter, Victory, Zeigefinger hoch und OK und antwortet mit Augen, Licht und bei Freigabe mit einer Bewegung (am 29.12.2026 mit der Kamera im Rumpf erste Gesten erkannt, Trefferquote nicht gemessen). Auf Wunsch zeigt AURA bei einer Meldung 10 s „hinweis“, während einer Freigabe mit Nicken. Startfahrt, zwei Gesten und Drehung zur Person liefen am 29.12.2026 am Aufbau sauber, am 30.12.2026 auch Drehen über den Regler, STOPP und das automatische Ausschalten. Der Totmann hat am 30.12.2026 am Aufbau ausgelöst. Das Webinterface startet seit 30.12.2026 beim Hochfahren des Pi, nach einem Neustart am selben Tag geprüft. Sind die Motoren an, kann eine andere Seite die Steuerung übernehmen (am 30.12.2026 am Aufbau geprüft).

**Unterer Motor (24.12.2026, [Protokoll](tests/pan_montiert_2026-12-24.md)):** Am montierten Sockel je einmal +20° und −20° mit Rückfahrt gefahren. Beide Fahrten haben geklappt, der Sockel stand danach wieder auf der Markierung. Auch nach zehn Runden zwischen −20° und +20° stand er wieder auf der Markierung. Nichts wurde heiß, Drehwinkel und Temperatur wurden nicht gemessen. Beaufsichtigte Tests sind bis ±20° erlaubt, eine allgemeine Fahrfreigabe gibt es nicht.

**Oberer Motor (24.12.2026, [Protokoll](tests/tilt_freie_welle_2026-12-24.md)):** Der 17HE08-1004S lief mit freier Welle bis ±10° und zuletzt sauber. Am Treiber gemessen: EN 3,2 V im Stoppzustand, VREF von 1,2 V auf 0,32 V gesenkt. Die erste Fahrt sprang, Ursache ungeklärt. Die Firmware erlaubt am Tilt jetzt ±10° statt ±3°. Am 25.12.2026 lief auch der teilmontierte Kopf bis ±10°, flüssig, ohne Geräusche, ohne anzuschlagen und ohne heiß zu werden ([Emotionstest](tests/ausdruck_2026-12-25.md)). Beaufsichtigt sind ±10° ab Mitte jetzt auch am montierten Kopf erlaubt ([Fahrgrenzen](FAHRGRENZEN.md)). Am 26.12.2026 hielt der eingeschaltete Motor den Kopf 60 s in der Mitte, ohne Strom sinkt er nach vorn. Eine Startfahrt hebt ihn vom vorderen Anschlag um 25° in die Mitte, zweimal am Aufbau gefahren und passend. Geste, Emotionen und „aufmerksam“ beginnen jetzt damit, „ja“, „freude“ und „aufmerksam“ sind so am Aufbau gelaufen ([Protokoll](tests/startfahrt_kopf_2026-12-26.md)). Endanschläge, Referenzierung mit Sensor und längeres Halten sind offen.

**Runddisplay ([Protokoll](tests/display_gc9b72_pi5.md)):** Der Pi 5 steuert das GC9B72 mit montiertem Hailo AI HAT+ direkt über SPI0 an, der ESP32-C6 bleibt für Schrittmotoren und LED-Streifen zuständig. Farben und Ausrichtung (`rotation=90`) sind am 22.12.2026 bestätigt. Am 25.12.2026 lief es mit 30 Bildern/s, während Kamera und Hailo-Chip arbeiteten. Die acht Displayleitungen beginnen im mitdrehenden Rumpf und brauchen nur am Neigegelenk einen beweglichen Bogen. [Halterung und Kabelweg](../3d-dateien/anleitungen/display_und_kabel.md) sind noch zu prüfen, ebenso eine schaltbare Hintergrundbeleuchtung für den Ruhezustand.

**Offen am Aufbau:**
- Runddisplay: Stromaufnahme, Kabelzug am Neigegelenk, Abschalten der Beleuchtung
- Unterer Motor: Dauerlauf, gemessene Wiederholgenauigkeit und endgültige Körperlast
- Oberer Motor: langes Halten mit gemessener Temperatur, passende Stromgrenze für den montierten Kopf, Kabelzug
- Pegelwandler, eigene 5-V-LED-Versorgung, Stromaufnahme und genauer Typ der LED-Streifen
- Endanschläge, Referenzierung mit Sensor und Softlimits. Bis dahin muss der Kopf vor jeder Freigabe von Hand vorn angelegt werden
- Radar: leerer Raum mit den neuen Schwellen, endgültiger Einbauort
- Webinterface: Neigen über den Regler ist am Aufbau erst bis +2° gefahren. Am 30.12.2026 brach eine Freigabe einmal mit `Write timeout` ab, Ursache offen
- Passproben für V12.4 W (Abschnitt 4)


## 1. Projektidee und Forschungsfrage

AURA ist ein **physisch verkörperter, kontextsensitiver KI-Agent** für den Schreibtisch. AURA nimmt seine Umgebung über **Radar, Kamera und optional Mikrofon** wahr und bildet daraus einen Kontext. Daraus trifft AURA begrenzte, nachvollziehbare Entscheidungen. Es reagiert mit **begrenzter Rumpfdrehung, Kopfneigung, Licht, Display und später optional Sprache**.

AURA ist **kein autonom überwachender Roboter**. Die Kamera dient zunächst ausschließlich der lokalen Person-/Gesichtslokalisierung und optional einfacher Gestenerkennung, **nicht** der biometrischen Identifizierung einzelner Personen. **Bewusstes Nichtstun** ist eine zentrale Agentenentscheidung.

**Leitfrage:**

> Wie kann ein physisch verkörperter KI-Agent durch multimodale Wahrnehmung und nonverbale Kommunikation proaktiv unterstützen, ohne als störend oder überwachend wahrgenommen zu werden?

Teilfragen: Wie ergänzen sich Radar und Kamera? Wann ist eine Kopfbewegung angemessen? Wie lässt sich das Wahrnehmen und Entscheiden für Nutzende transparent und kontrollierbar machen?

## 2. Gestaltungsrichtung und Maße

**Form V12.4 W:** AURA ist ein freundliches, abstraktes Desktopobjekt. Es besteht aus dem festen Fuß mit unterem Lichtring, dem darüber drehenden Rumpf und dem Kopf in einer Gabel auf dem Rumpfdeckel. Der Kopf hat eine sandfarbene Schale mit abgerundeter dunkler Front und einem runden 2,1-Zoll-Display. Die Augen sind eine Displayillustration. Der obere Lichtstreifen sitzt hinter einem Diffusor am Kopf. Seitliche Rundkappen verdecken die Neigeachse.

- **Pan:** Der Rumpf dreht samt Pi, Kamera, Gabel und Kopf über dem stehenden Fuß nach links und rechts.
- **Tilt:** Der Kopf nickt um die Querachse der Gabel. Die Kamera sitzt im Rumpf und nickt nicht mit.
- Sichtbare freie Kameraöffnung nach vorn und eindeutiger Kamerastatus. Unter der Linse ist ein kleiner Lichtpunkt für den Kamerastatus reserviert (V12).
- Getrennte, geeignete nichtmetallische Radarzone. Optische und Radar-Anforderungen separat prüfen. LD2412S und C6 samt Treiberplatine sind im V12-CAD noch nicht eingezeichnet.
- Pi-Träger herausnehmbar, Rumpf und Kopf für Wartung verschraubt.
- Ansichten und Explosionszeichnung im Repo sind CAD-Darstellungen. Schraubenköpfe, Displayblick und Lichtfarbe sind dort nur Beispiele.

**CAD-Maße V12.4 W (Entwurf, am Original zu prüfen):**

| Höhe oder Abstand | Wert |
|---|---:|
| Tisch bis Oberseite Drehscheibe | 85 mm (am Aufbau gemessen) |
| Scheibe bis Unterkante / Oberkante Pi-Platine | 10 / 66 mm |
| Scheibe bis Deckelunterseite | 90 mm |
| Tisch bis Deckeloberseite | 179 mm |
| Tisch bis Kopfachse / Oberkante in Neutralstellung | 246 / 292 mm |
| Fuß | Ø 158 mm (V11/V12) |

Die Werte stammen aus der [V12.4-Unterlage](../3d-dateien/anleitungen/rumpf_und_pi.md). Sie sind CAD-Nennmaße ohne Druckpassung.

**Bewegungsbereich (ungeprüftes Ziel):** Pan ca. **−35° bis +35°**, keine 360°-Drehung. **Tilt-Bereich noch nicht festgelegt.** Mechanische Endanschläge, Nullstellung, Softlimits und Drehmomentnachweis für den Kopf fehlen. Für beide Achsen erfolgt die Freigabe erst nach Lager-, Last-, Kabel- und Kollisionsprüfung. Bewegungen mit weichem Anfahren und Abbremsen, Geschwindigkeitsschranken und Softwarelimits.

| Zustand | Vorgesehenes Verhalten |
|---|---|
| Ruhe | Körper unbewegt, Kopf in Neutralstellung, Display und Licht weitgehend oder vollständig dunkel |
| Präsenz erkannt | AURA wird aufmerksam, beginnt aber nicht automatisch mit einer dauerhaften Videoanalyse |
| Person interagiert | Freigegebene Kamera lokalisiert Person/Gesicht, Rumpf dreht sich begrenzt in horizontaler Richtung |
| Hinweis | Zurückhaltendes Symbol oder Lichtsignal, nach Freigabe der Neigeachse optional eine kleine Kopfneigung |
| Dialog | Kopf zur Person ausgerichtet, Display aktiv, optional Sprachausgabe |

**Achtung:** Konzeptbilder, Renderings und Explosionsgrafiken sind **keine** fertigungstechnisch geprüften Zeichnungen.

## 3. Hardwarebestand und Entscheidungen

| Bauteil | Status | Rolle |
|---|---|---|
| **Raspberry Pi 5, 4 GB RAM** | Vorhanden, in Betrieb | **Hauptrechner**: Bildverarbeitung, Context Engine, Agent, Web-UI, Datenbank. Hochkant auf Träger 30 im Rumpf (V12.4) |
| **Raspberry Pi AI HAT+** | Im V12.4-Aufbau mit dem Pi gestapelt | Rechnet Personen-, Körper- und Handerkennung (Hailo-8). Kühlung bei geschlossenem Rumpf und Leistungsaufnahme messen |
| Raspberry Pi Zero 2 W | Vorhanden | **Nicht Hauptrechner**, im MVP nicht benötigt |
| **Raspberry Pi Camera Module 3 Wide**, Standard/Farbversion **mit IR-Sperrfilter**, *nicht NoIR* | **Fehlt noch**, Kauf vorgesehen | CSI-Kamera im Rumpf für lokale Person-/Gesichtslokalisierung, später Gesten |
| **Innomaker USB-2.0-UVC-Kamera mit OV9281**, monochrom, Global Shutter | Im Rumpf, kopfüber montiert und in Betrieb. Vermutlich U20CAM-9281M, Variante noch bestätigen | **Derzeit genutzte Kamera** für Personen- und Gestenerkennung, Bewertung in `elektronik/KAMERA_USB_OPTION.md`. Keine Entscheidung zum Ersatz der CSI-Kamera |
| **Runddisplay 2,1 Zoll**, GC9B72, 360 × 360, SPI, Panel T210B10-C12-04 | Vorhanden, Beschriftung fotografiert | Kopfdisplay an [SPI0 am Pi 5](tests/display_gc9b72_pi5.md), Farben und Ausrichtung am 22.12.2026 bestätigt. Im Kopf montiert (Stand 30.12.2026). Stromaufnahme nicht gemessen |
| **ESP32-C6** (MuseLab nanoESP32-C6, ESP32-C6FH4, 4 MB) | Vorhanden, am Aufbau in Betrieb | **Aktueller Controller** für beide Stepper und beide LED-Streifen (`firmware/aura_motion`), USB zum Pi 5 |
| Seeed **XIAO ESP32-S3 Sense** | Vorhanden | Vorgesehen für PDM-Mikrofon und Licht. Das Radar hängt inzwischen direkt am Pi. Portierung vom C6 offen, kein beschlossener Controllerwechsel |
| Kamera der XIAO-Sense-Erweiterung | Je nach vorhandener Ausstattung | **Nicht für AURA vorgesehen** |
| **3 × NEMA-17** `42BYGH37-A-24D` (42 × 38 mm) | Vorhanden. Händlerangaben 1,5 A, 1,8°, kein verifiziertes Herstellerdatenblatt | **Pan-Antrieb im Fuß** über Riemen 20/60 (3:1). Wicklungspaare Rot/Blau und Grün/Schwarz, mechanische Maße bestätigt. Nennstrom, Drehmoment und Lastreserve offen |
| **Flacher NEMA-17 oben**, im CAD STEPPERONLINE 17HE08-1004S (23 mm) | Angeschlossen, Typ und Höhe bestätigt (24.12.2026) | **Kopfneigung** direkt, Motor im Kopf, D-Welle an der Gabel geklemmt |
| **2 × S2209 V4.0** (TMC2209-LA) | Vorhanden, beide am Aufbau | Je ein Treiber pro Achse, VREF unten zuletzt 0,753 V. VREF oben zuletzt 0,32 V, mit freier Welle und teilmontiertem Kopf gefahren. Dauerlast ungeprüft |
| **6704-2RS** (20 × 27 × 4), 608 ZZ, 6002-2RS | Vorhanden (Packungen), Nennmaße abgeglichen | 6704: Pan-Hohlwelle (V11) und zwei Lager der Kopfgabel (V12) |
| **HLK-LD2412S** (24 GHz) | In Betrieb am UART des Pi 5 | Primärer Präsenz-/Bewegungssensor ([Protokoll](tests/radar_ld2412_pi5.md)). Gemeldeter Abstand ungenau |
| Seeed Human Static Presence mmWave for XIAO (24 GHz), HMMD-mmWave | Vorhanden | Vergleichsmodule. Zuordnung HMMD/Seeed ungeklärt |
| HLK-LD6002C, HLK-LD6002 (60 GHz) | Vorhanden | Optionale Tests, **kein zugesicherter Herz-/Atemsensor**. Siehe `elektronik/radar/BESTAND_2026-11-25.md` |
| **Tempo di Saldi 12 V / 10 A / 120 W** | Vorhanden, Typenschild nicht geprüft | Motorversorgung über TMC2209. Berührungssicherer Einbau erforderlich |
| ALITOVE 5 V / 70 A / 350 W | Vorhanden | Testoption, stark überdimensioniert. Abgesicherte DC-Abgänge erforderlich |
| 2 × EMAX ES08MAII, 2 × DS3225, 28BYJ-48, A4988, HW-548 | Vorhanden | **Reserve**. Frühere Servo-Prüfstände sind in den [Testprotokollen](tests/) festgehalten |
| Bambu X1 Carbon | Vorhanden | Druck von Mechanik und Gehäuse, zunächst PLA |

**Festgelegte Richtung:** Der Raspberry Pi **5** ist der zentrale Rechner. Die **Camera Module 3 Wide** hängt direkt per CSI am Pi 5. Mikrocontroller steuern Sensoren und Aktoren, **nicht** die Pi-Kamera.

### Kamera: technische Eckdaten und Zubehör

- Raspberry Pi Camera Module 3 **Wide** (Standard, nicht NoIR): **Sony IMX708, 12 MP, Autofokus, ca. 120° diagonales Sichtfeld**.
- Kameraplatine ungefähr **25 × 24 mm**, Wide-Variante ca. **12,4 mm** Bauhöhe. Zusätzlich Stecker, Halterung, Objektivfreiraum und Kabel beachten.
- Auf Kameraseite **15-poliger Standardanschluss**, Pi 5 verwendet einen **22-poligen Mini-CSI/DSI-Anschluss**. Erforderlich: **passendes 15-auf-22-Pin-Standard-Mini-Kamerakabel**.
- **Kabellänge nicht pauschal festlegen:** Den internen Weg im Rumpf zwischen hochkant stehendem Pi und Kamera einschließlich Montage-/Servicebedarf messen.
- Pi 5 und Kamera sitzen im gleichen starren Rumpf. Das CSI-Kabel bleibt im Rumpf und überquert weder die Pan- noch die Tilt-Drehstelle. Zugentlastet und ohne scharfe Knicke verlegen.
- Die Kamera muss mit **freier optischer Öffnung** nach außen schauen. Radar darf hinter geeignetem radartransparentem Kunststoff liegen, die Kameralinse nicht hinter beliebiger schwarzer Kunststoffwand.
- Die **Pi-Kamera zuerst direkt am Pi 5 testen**, bevor sie eingebaut wird.

**Offizielle Quellen:**

- Kamera-Daten und Varianten: https://www.raspberrypi.com/documentation/accessories/camera-module-3.html
- Produktspezifikationen: https://www.raspberrypi.com/products/camera-module-3/?variant=camera-module-3-wide
- Anschluss und Kamera-Software: https://www.raspberrypi.com/documentation/accessories/camera-software.html
- AI HAT+: https://www.raspberrypi.com/products/ai-hat/

### Weitere offene Komponenten

- Kühlung von Pi 5 mit AI HAT+ bei geschlossenen Rumpfseiten (Kühltest steht aus).
- **Pi-5-Stromversorgung** (offizielles 27-W-USB-C-Netzteil, 5,1 V / 5 A als Referenz) und Führung des Kabels durch den hinteren Auslass bei Drehung. **NEMA17 nur über TMC2209 an separater 12-V-Versorgung**, nie aus GPIO/3,3 V. Gemeinsame Signalmasse.
- Pegelwandler (z. B. 74AHCT125, 300–500 Ω in Reihe zu DIN) und eigene 5-V-LED-Versorgung.
- Displayhalterung nach Messung am Modul, Steckhöhe am AI HAT+ und Bewegungsreserve der acht Leitungen am realen Aufbau prüfen.
- Referenzsensoren oder Anschläge für Pan und Tilt.
- Lautsprecher/Verstärker optional, nicht für das erste MVP.
- Kamera-Privacy-Schalter oder mechanischer Verschluss, Status-LED für den Kamerabetrieb.

## 4. Mechanik V12.4 W

**Fuß und Pan (aus V11 übernommen):** Fuß bis einschließlich Drehscheibe 23 nach der [Anleitung zum Pan-Antrieb](../3d-dateien/anleitungen/pan_antrieb.md). Dazu gehören Fußschale, unterer Diffusor und Licht, unterer NEMA, Riemen 20/60 (3:1), Hohlwelle mit zwei 6704 und Anschläge. Die Lagerung trägt Gewicht und Kippkräfte, die Motorwelle ist keine tragende Achse. Die untere Hohlwelle bleibt für den Leitungsweg frei.

**Rumpf 24 (Variante W):** Der Rumpf wird mit vier M3 auf Ø 130 mm von unten an der Drehscheibe befestigt. Die Seiten sind geschlossen, hinten liegt ein mittiger Kabelauslass 44 × 12 mm über sieben Lüftungsschlitzen. Die Schürze reicht 62 mm unter die Scheibe. Grundschiene 34 auf der Scheibe trägt den herausnehmbaren Pi-Träger 30 mit 4-mm-Distanzen 31. USB und LAN zeigen von vorn nach links, GPIO nach unten.

**Kopf und Neigung (V12.1–V12.3, unverändert ab Deckel 40):** Die Gabelarme 41 stehen mit Deckel 40 auf dem Rumpf. In jedem Arm sitzt ein 6704-Lager, das die Hohlzapfen der Kopfschale 50 trägt. Der obere NEMA ist innen rechts an die Schale geschraubt. Seine D-Welle führt durch den Hohlzapfen und ist außen an der rechten Gabelwange mit Sattel 43 und Druckbacke 44 festgeklemmt. Dreht der Motor, bewegt sich sein Gehäuse mit dem Kopf. Die Leitungen für oberen Motor, Display und Licht laufen als flexible Schlaufe vom Kragen 45 in den Kopf.

**Grundsätze:**
- Lager- und Motorachsen fluchtend, keine axiale oder seitliche Verspannung durch Klemmungen. Die Welle axial spannungsfrei klemmen.
- Die rechts sitzende Motormasse belastet die Kopflager ungleich. Balance um die Querachse am bestückten Kopf messen.
- Kabelschlaufen über Pan- und Tilt-Bereich prüfen: Zug, Biegeradius und Reibung. Keine Endlosrotation.
- Klemm- und Montageschrauben zugänglich halten. Die 2,7-mm-Piloten sind keine fertigen Gewinde.
- Die gedruckte Wellenklemmung ist ein Passprototyp und kein Belastungsnachweis.

**Zuerst zu prüfen** (Details in der [V12.4-Unterlage](../3d-dateien/anleitungen/rumpf_und_pi.md)):
1. Prüfring und Grundschiene 34 am Original. Dabei Lochbild Ø 130 und die Pi-Bohrungen bei X ±26 / Y +54 kontrollieren.
2. Unterer Drehraum: 62 mm Schürze gegen Motorrahmen, Schrauben und Kabel beim Schwenken.
3. Pi mit HAT auf Träger 30 trocken zusammensetzen, Steckerüberstand und Einsetzweg mit PCIe-Kabel prüfen.
4. Winkelstecker, Stromleitung und Auslass am realen Kabel prüfen.
5. Kühlung mit geschlossenen Seiten im Betrieb.
6. Kopf: Passproben Welle/Lager/Sattel/Backe, dann Handprüfung der Neigung bei abgestecktem Motor.

## 5. Software- und Kommunikationsarchitektur

```text
   USB-KAMERA (aktuell)                         ESP32-C6
   CAMERA MODULE 3 WIDE (geplant, CSI)          ├─ Pan: NEMA17 + TMC2209, 3:1
           │                                    ├─ Tilt: NEMA17 im Kopf + TMC2209
           ▼                                    ├─ LED unten GPIO21 / oben GPIO22
     RASPBERRY PI 5 + AI HAT+                   ├─ Taster GPIO23 (nur Anzeige)
     ├─ UART ← LD2412S (aura_radar)             └─ Watchdog, Limits, STOP
     ├─ SPI0 → GC9B72 (aura_display)                    ▲
     ├─ Hailo-8: Person, Körper, Hand (aura_vision)     │ USB-Seriell, Protokoll 1
     ├─ Context Engine mit festen Regeln (aura_context) │ (aura_control)
     ├─ SQLite: Entscheidungen, Anwesenheit, Bedienung  │
     ├─ Webinterface, HTTP im Heimnetz (aura_web)       │
     ├─ Augen, Licht und Bewegung (aura_ausdruck) ──────┘
     └─ KI-Agent mit LLM-API: optional, nicht umgesetzt
```

**Aufgabenverteilung:**

- **Pi 5:** Kamera betreiben, Bilder **lokal** auf dem AI HAT+ analysieren. Radar-/Audio-Ereignisse mit visuellen Daten fusionieren, Regeln und Agentenlogik ausführen, Anzeige für das Runddisplay zeichnen, Web-UI und Speicherung betreiben.
- **Mikrocontroller:** Aktuell der ESP32-C6 mit [`aura_motion`](../firmware/aura_motion/README.md): zwei Achsen mit Rampen, Endlagen und Watchdog sowie zwei LED-Streifen. Am Aufbau läuft seit dem 22.12.2026 die Protokoll-Firmware für den Pi-Betrieb, der Kombitest ist die Variante für Motortests. Das Radar hängt direkt am Pi. Das Mikrofon ist noch nicht angebunden, vorgesehen ist dafür der XIAO. Eine spätere Portierung der Antriebssteuerung bleibt offen.
- **Kommunikation:** Aktuell USB-Seriell mit nummerierten ASCII-Anfragen und JSON-Antworten ([Pi-Backend](../backend/README.md)). Das Webinterface nutzt HTTP mit JSON. Für Sensorereignisse eines späteren XIAO ist MQTT über WLAN vorgesehen. Verbindungsabbrüche und Offline-Verhalten behandeln.
- **LLM:** Eine externe API ist optional, für höherwertige Entscheidungen und Antworten. Alle Sicherheitsgrenzen und Aktorlimits liegen deterministisch im lokalen Code. Ein großes lokales LLM ist **kein** MVP-Ziel.

**Computer Vision (MVP):** Keine persönliche Gesichtswiedererkennung. Erst eine **Person oder ein Gesicht im Bild lokalisieren**, Bildkoordinaten bestimmen und den Positionsfehler zum optischen Zentrum berechnen. Daraus werden mit **Totzone, Glättung, Geschwindigkeitslimits und Pan-Grenzen** vorsichtige horizontale Pan-Sollwerte. Die vertikale Position dient nur Anzeige und Auswertung, bis die Neigeachse mechanisch freigegeben ist. Weil die Kamera nicht mitnickt, ist eine spätere Kopfneigung ein Ausdrucksmittel und kein Kamera-Tracking. Erfassung nur bei freigegebener Kamerafunktion, optional mit Radar als Trigger. Geht die Person verloren, Tracking abbrechen und nicht unkontrolliert schwenken.

**Mögliche Entwicklungsschritte:** Personendetektion → Gesichts-/Kopfposition → sanftes horizontales Ausrichten → einfache Wink-/Handgeste. Modellwahl sowie FPS und CPU-Last auf dem Pi 5, mit und ohne AI HAT+, **messen**, nicht voraussetzen.

**Agenten-Loop:** `Wahrnehmen → Kontext bilden → Optionen prüfen → handeln oder do_nothing → Ergebnis prüfen`.

## 6. Privatsphäre, Sicherheit und UX

Mit der Kamera ändert sich AURAs Datenschutzkonzept: **AURA ist nicht mehr kamerafrei**. Stattdessen gilt **Privacy by Design**:

- Kamerabetrieb **sichtbar signalisieren** und im Dashboard kontrollierbar machen.
- Kamera standardmäßig deaktivieren oder nur nach bewusstem Opt-in bzw. klar definiertem Anlass aktivieren. Ruhezustand bevorzugt mit **Radar-erfasster Präsenz ohne Video**.
- **Keine dauerhafte Videoaufnahme oder Cloud-Bildübertragung im MVP.** Bilddaten im RAM analysieren und unmittelbar verwerfen. Debug-Screenshots nur nach bewusster Aktivierung und ohne Veröffentlichung persönlicher Bilder.
- Keine Gesichtserkennung zur Identifizierung, keine heimliche Aufnahme weiterer Personen.
- Mikrofon/Audioaufnahme nur mit klarer Benutzeraktion und sichtbarem Status.
- Keine medizinischen Aussagen oder Stressdiagnosen aus Radar oder Kamera ableiten. Herz- und Atemmessung bleibt eine separate optionale Ausbaustufe mit geeignetem Vitalradar.
- Tracking, Kameranutzung und autonome Eingriffe lassen sich jederzeit deaktivieren.
- Zeitliche Limits, Ruhezeiten, Interventionshäufigkeit und die Aktion `do_nothing` einplanen.
- Pan- und Tilt-Sollwerte immer validieren, glätten und auf mechanisch sichere Bereiche begrenzen. Keine Motoraktionen direkt aus LLM-Text.

## 7. MVP und optionale Erweiterungen

**Verbindlicher Kernumfang für das Semesterprojekt:**

1. **LD2412S erkennt Anwesenheit** und sendet robuste Ereignisse an den Pi.
2. **Pi Camera Module 3 Wide** liefert lokal Bilder, die **Person-/Gesichtslokalisierung** funktioniert in einem einfachen Demonstrationsszenario.
3. **Ein separat gelagerter Pan-Antrieb** dreht den Rumpf kontrolliert nach links und rechts. **Bei aktivierter Kamerafunktion** kann sich AURA horizontal auf eine erkannte Person ausrichten. Der NEMA17 mit TMC2209 und 3:1-Riemen ist montiert. Referenzierung und ein längerer Test mit finaler Last stehen aus.
4. **Kopfneigung:** Im Design V12.4 W vorgesehen. **Ob sie zum Pflicht-MVP gehört, ist noch festzulegen.** Bis zur Freigabe gelten die Bedingungen aus Abschnitt 2.
5. **LED und Display** drücken mindestens Ruhe, Aufmerksamkeit und Hinweis aus.
6. Eine **Context Engine** entscheidet nachvollziehbar zwischen Reaktion und `do_nothing`.
7. Das **Webinterface** zeigt Radarzustand, Kamerastatus, erkannte Position (ohne Speicherung von Videobildern), Agentenentscheidungen und manuelle Steuerung.
8. **Funktionsfähige Demo, öffentliches Git-Repository und Dokumentation.**

**Nicht Bestandteil des Pflicht-MVP:** dauerhaftes automatisches Tracking, Identifikation bestimmter Personen, Gestenklassifizierung mit vielen Gesten, vollständiger Sprachdialog, lokale große LLMs, Herzfrequenzmessung. Die Nutzung des AI HAT+ ist optional.

**Stand am 30.12.2026:**

| Nr. | Stand |
|---|---|
| 1 Radar | läuft am Pi, leerer Raum mit den neuen Schwellen ungeprüft |
| 2 Kamera | Personenerkennung läuft mit der USB-Kamera statt der Camera Module 3 Wide |
| 3 Pan-Antrieb | dreht beaufsichtigt bis ±20° zur Person, Referenzierung und Lasttest fehlen |
| 4 Kopfneigung | läuft beaufsichtigt bis ±10°, Endanschläge fehlen |
| 5 LED und Display | 17 Emotionen, zusammen mit Bewegung |
| 6 Context Engine | läuft mit festen Regeln und gespeicherter Begründung |
| 7 Webinterface | läuft, startet mit dem Pi |
| 8 Demo und Dokumentation | in Arbeit |

## 8. Entwicklungsphasen

Die Listen zeigen die ursprüngliche Planung. Was davon erledigt ist, steht in den Abschnitten 0 und 7, offene Punkte am Ende von Abschnitt 0.

### Phase 1 – Hardware- und Mechanik-Prüfstand

- Kombitest am montierten Aufbau: kleine Teilfahrten beider Motoren, EN-Pegel oben, oberer LED-Streifen, Pegelwandler und 5-V-LED-Versorgung.
- Referenzierung und Softlimits für Pan. Längerer Test mit finaler Last (Temperatur, Wiederholgenauigkeit).
- Passproben V12.4 W (Abschnitt 4), danach Druck von Rumpf und Pi-Träger. Kühltest mit geschlossenen Seiten.
- Kopf und Gabel: Passproben, Handprüfung der Neigung, Balance, Kabelschlaufe, Endanschläge und Nullstellung. Erst danach motorisierte Kopfneigung.

### Phase 2 – Kamera, Sensoren und Firmware getrennt testen

- **Pi 5 + Camera Module 3 Wide** mit richtigem 15-auf-22-Pin-Kabel verbinden, `rpicam-hello` und Picamera2 testen, Autofokus prüfen.
- Erste lokale Person-/Gesichtslokalisierung, FPS, CPU-Last und Latenz messen, mit und ohne AI HAT+.
- LD2412S anbinden und Präsenzereignisse an den Pi senden.
- [GC9B72 am Pi 5 testen](tests/display_gc9b72_pi5.md). Farbfolge, Bildausrichtung, Stromaufnahme und Betrieb mit dem AI HAT+ protokollieren.

### Phase 3 – Multimodale Steuerung und Backend

- Gemeinsame Ereignisformate definieren (Radarpräsenz, Kameraerkennung, Positionsziel, Achsstatus).
- Horizontale Kamerakoordinaten in Pan-Steuerung überführen: Filter, Totzone, Winkelgrenzen, Startlage, Verlust der Erkennung.
- SQLite-Ereignislog und erklärbare lokale Context Engine integrieren.
- Optionale LLM-API mit streng begrenztem Toolzugriff ergänzen.

### Phase 4 – Webinterface und Datenschutz

- Live-Dashboard: Sensorstatus, Kamerafreigabe, Tracking an/aus, Achs-Testmodus, Agentenaktionen und Begründungen.
- Klare Statusanzeigen für Kamera und Mikrofon, Opt-in und Stop-Funktion.
- Standardmäßig keine Bildspeicherung, Privacy-Testfälle dokumentieren.

### Phase 5 – Produktdesign, UX und Abgabe

- Gehäuse finalisieren, Radar- und Kameraöffnungen, Kühlung und Kabelwege verifizieren.
- Ruhe, Aufmerksamkeit und Hinweis auf dem Runddisplay mit den LED-Signalen abstimmen und auf Verständlichkeit prüfen.
- Körpersprache (Drehung, Neigung, Licht, Display) und Interventionsregeln anhand von Tests verbessern.
- Robustheit, Kabelbewegung, Ausfallzustände und Nutzertests dokumentieren.
- Repository mit Code, Setup, Screenshots, CAD und Reflexion vervollständigen.

## 9. Organisation und Abgabe

Die Semesterinformation nennt auf Seite 1 **Freitag, 08.01.2027, 23:59 Uhr** als Abgabe (GitHub-Repo + Projektdokumentation), enthält später aber ein widersprüchliches Datum. **Verbindlichen Termin mit dem Kurs überprüfen** und vorläufig den 08.01.2027 planen.

Öffentliches Repository, funktionierendes Projekt, `README.md` mit Installation/Setup, Screenshots, Learnings und Problemen. **Keine API-Keys, WLAN-Passwörter, `.env`, private Bilddaten oder personenbezogene Messwerte committen.**
