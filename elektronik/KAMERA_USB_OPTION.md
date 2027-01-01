# Vorhandene OV9281-USB-Kamera als Testoption

Stand: 25.11.2026. Vorhanden ist eine Innomaker USB2.0-UVC-Kamera mit OV9281, monochrom, Global Shutter und externem Trigger/Strobe. Vermutete Zuordnung: U20CAM-9281M. Bestelllink oder Platinenbeschriftung zum Abgleich fehlt. Am 23.12.2026 wurde eine USB-Kamera am Pi 5 getestet, vermutlich diese ([Protokoll](../docs/tests/kamera_usb_pi5.md)).

## Verifizierte Herstellerangaben zur vermuteten Variante

Die [Innomaker-Produktseite](https://www.inno-maker.com/product/u20cam-9281m/) nennt 32 × 32 mm Platinenfläche, M12-Objektiv ohne IR-Sperrfilter und USB-UVC-Unterstützung für Linux. Das Objektiv ist als „fixed“ beschrieben; Autofokus ist nicht zugesichert. Gesamttiefe, Lochbild, Gewicht, Steckerausladung und die tatsächliche Objektivvariante bleiben für unsere Konstruktion offen. Die Seite nennt 148° horizontal; diesen Wert vor einer Sichtfeldauslegung am vorhandenen Objektiv bestätigen.

Das [Hersteller-Repository](https://github.com/INNO-MAKER/U20CAM-9281M) nennt bis 1280 × 800 bei 120 fps im MJPG-Modus sowie MJPG/YUY2-Ausgabe. Das sind Kameramodi, keine gemessene AURA-Detektionsleistung. 120 fps nicht auf andere Ausgabeformate übertragen. Die [Herstellerdokumentation](https://docs.inno-maker.com/home/uvc-cameras/u20cam-9281m) nennt unter anderem V4L-Werkzeuge und OpenCV für den Zugriff. Redaktionelle Auffälligkeiten in Tabellen wie „1280x80“ nicht als verifizierten Modus übernehmen; reale Modi am Gerät auslesen.

## Einschätzung für AURA

Die bereits vorhandene Kamera ist ein sinnvoller Kandidat für den ersten separaten Vision-Test. Person-/Gesichtslokalisierung auf Graustufenbildern ist als Ansatz plausibel; die Eignung des gewählten Modells muss mit realem Bildwinkel, Abstand und Licht geprüft werden. Ein für Farbeingaben ausgelegtes Modell braucht passende Vorverarbeitung; daraus folgt keine garantierte Erkennungsqualität.

Global Shutter vermeidet zeilenweise Bewegungsverzerrung. Er beseitigt keine Bewegungsunschärfe bei zu langer Belichtung. Für sanftes Head-Tracking zunächst einen angebotenen 30-fps-Modus untersuchen; mehr Kamerabilder pro Sekunde helfen nur, wenn Verarbeitung und Latenz davon profitieren. Trigger und Strobe sind für diesen ersten Test nicht nötig.

## Auswirkung auf den Prüfstand, falls USB gewählt wird

- Pi 5 bleibt Hauptrechner; Kamera verbindet sich direkt per USB mit ihm.
- Kameraadapter auf dem Sensorträger austauschen. Größere Platine, Objektiv, Stecker und Masse neu erfassen; Schwerpunkt erneut bestimmen.
- CSI-Kabel würde für diese Kamera entfallen. An seine Stelle tritt das zum Modul passende USB-Kabel mit Bewegungsreserve für beide Achsen und entlasteten Steckern.
- USB ist nicht automatisch mechanisch einfacher: Kabelsteifigkeit, Rückstellmoment, minimaler dynamischer Biegeradius und Dauerbewegung sind zu prüfen. Nicht einfach das orange Band in der Skizze als Rundkabel interpretieren.
- Softwarezugriff für diesen Test über UVC/V4L2, beispielsweise mit OpenCV. Der geplante rpicam-/Picamera2-Test gehört weiterhin zur CSI-Option.
- Kamera standardmäßig aus, bewusste Freigabe, sichtbarer Status und lokale Verarbeitung ohne automatische Bildspeicherung gelten für beide Varianten.

## Separater Test – teilweise durchgeführt

Stand 23.12.2026: Modi ausgelesen, Empfangsrate gemessen und Vorschau geprüft ([Protokoll](../docs/tests/kamera_usb_pi5.md)). Seit 25.12.2026 läuft damit die Personenerkennung im Rumpf, der Bildwinkel liegt nahe der Bildmitte bei rund 82° ([Protokoll](../docs/tests/person_drehung_2026-12-25.md)). Offen sind Maße, Modell und Objektiv sowie die Latenz.

1. Artikel/Revision und Objektiv identifizieren; Platine, Lochbild, Objektivhöhe, USB-Stecker und Kabel vermessen.
2. Stationär am Pi 5 anschließen, Gerät und angebotene Auflösungs-/Format-/FPS-Kombinationen über V4L2 auflisten.
3. Nach bewusster Freigabe lokale Vorschau ohne Aufnahme öffnen. Schärfe, Bildwinkel, Beleuchtung und Bildränder im tatsächlichen Schreibtischabstand prüfen.
4. Einen angebotenen 30-fps-Modus wählen; tatsächliche Empfangsrate, Latenz und CPU-Last messen. Danach lokale Detektion mit passender Graustufen-Vorverarbeitung getrennt messen.
5. Erst bei brauchbarer Detektion Kamerahalter und USB-Bewegungsführung auslegen; anschließend mechanisch prüfen.

Empfehlung: Vor einem Kamerakauf diesen Test durchführen. Die verbindliche CSI-Architektur und die vorhandene Skizze sind durch diese Bewertung noch nicht ersetzt.
