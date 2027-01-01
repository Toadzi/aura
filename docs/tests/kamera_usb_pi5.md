# USB-Kamera am Pi 5 · 23.12.2026

Aufbau: USB-Kamera am Raspberry Pi 5, `/dev/video0`, USB-Kennung 0c45:636d (Sonix, „USB 2.0 Camera“). Vermutlich die [vorhandene Innomaker mit OV9281](../../elektronik/KAMERA_USB_OPTION.md), das genaue Modell ist nicht bestätigt. Eine CSI-Kamera wurde nicht erkannt (`rpicam-hello --list-cameras`: „No cameras available!“). Die Camera Module 3 Wide bleibt die geplante Kamera.

Messung per Skript mit `v4l2-ctl`, Sichtprüfung am Bildschirm. Die Bilder wurden nur im Arbeitsspeicher ausgewertet, nicht gespeichert und nicht übertragen.

## Messwerte

| Modus (MJPG) | Bilder | Gemessene Rate | Erstes Bild nach | Größter Bildabstand | Mittlere Helligkeit (0–255) |
|---|---:|---:|---:|---:|---|
| 640 × 480, 30/s | 150 | 30,0/s | 0,50 s | 72 ms | schwankt zwischen 18 und 168 |
| 1280 × 800, 30/s | 150 | 30,0/s | 0,40 s | 72 ms | 66 bis 73 |
| 1280 × 800, 120/s | 480 | 119,7/s | 0,23 s | 37 ms | 12, sehr dunkel |

- Je Modus wurden 30 Bilder dekodiert, keines war defekt.
- Die Bilder enthalten keine Farbe. Das passt zu einem monochromen Sensor.
- Die Helligkeit schwankte im zuerst gemessenen Modus stark, vermutlich durch die automatische Belichtung. Erste Sekunden nach dem Start verwerfen.
- Die Schärfekennzahl (Laplace-Varianz) lag bei 1280 × 800 mit 30/s bei 35. Sie hängt vom Motiv ab und ist ohne Vergleichsbild nicht aussagekräftig.
- `vcgencmd get_throttled` meldete danach `0x0`.

**Empfehlung für den nächsten Test:** 1280 × 800 mit 30 Bildern/s.

## Sichtprüfung

Live-Vorschau ohne Aufnahme, auf dem Desktop des Pi, `q` beendet:

```sh
ffplay -f v4l2 -input_format mjpeg -framerate 30 /dev/video0
```

**Ergebnis der Sichtprüfung:** Bild scharf und in Ordnung, beurteilt nach Schärfe im Sitzabstand, Ausschnitt, Ausrichtung und Helligkeit.

## Offen

- Personenlokalisierung ist seit 25.12.2026 getestet ([Protokoll](person_drehung_2026-12-25.md)).
- Latenz und Bildwinkel, Verhalten bei wenig Licht, Dauerbetrieb.
- Genaues Modell und Objektiv, Maße, Halter und Kabelweg im Rumpf.
- Sichtbarer Kamerastatus und Freigabe im Betrieb.
