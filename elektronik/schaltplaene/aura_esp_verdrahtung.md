# AURA · Verdrahtung des MuseLab nanoESP32-C6

[Schaltplan als SVG](aura_esp_schaltplan.svg) · [PNG](aura_esp_schaltplan.png) · [Draufsicht mit markierten Pins](aura_esp_pin_draufsicht.png) · [Draufsicht als SVG](aura_esp_pin_draufsicht.svg) · [ESP-Firmware](../../firmware/aura_motion/README.md) · [Pi-5-USB-Anbindung](../../backend/README.md)

Der Plan gilt für den **MuseLab nanoESP32-C6** aus deinem Motorprüfstand und zwei **S2209 V4.0**. Der gezeichnete LED-Zweig gilt für **adressierbare 5-V-Streifen mit DIN und einem unterstützten 800-kHz-Protokoll**. Beide Streifen am Aufbau arbeiten mit GRB, unten 23 und oben 16 Pixel ([Protokoll](../../docs/tests/kombitest_led_2026-12-19.md)).

**Abweichung am Aufbau:** Der untere Streifen hängt laut Protokoll noch ohne Pegelwandler direkt an GPIO21 und am 5-V-Pin des ESP. Pegelwandler und eigene 5-V-Versorgung nach diesem Plan sind nicht nachgerüstet.

## Anschlüsse am MuseLab

| Ziel | Pin am nanoESP32-C6 v1.0 |
|---|---|
| U1 Pan STEP / DIR / EN | GPIO18 / 19 / 20 · J6/12, J6/11, J6/10 |
| U2 Tilt STEP / DIR / EN | GPIO0 / 1 / 2 · J1/8, J1/9, J6/2 |
| LED unten über U3 Pin 2 | GPIO21 · J6/9 |
| LED oben über U3 Pin 5 | GPIO22 · J6/8 |
| 3V3 für beide Treiber | 3V3 · J1/2 |
| Masse | GND · z. B. J1/1 |
| Raspberry Pi 5 | USB-Datenkabel vom Pi-Hostport zum nativen USB-C-Port des C6 (J5) |

Die J-Nummern stammen aus dem Herstellerplan der MuseLab-v1.0-Platine. Beim Aufbau anhand des sichtbaren GPIO-Aufdrucks prüfen. In der Draufsicht liegen die USB-Buchsen links. Die untere Buchse mit Aufdruck ESP32C6 ist J5, die obere führt zum CH343. Bei beiden S2209 liegen EN links oben und VM rechts oben. Die Konturen sind schematisch, die Pinreihen entsprechen den Herstellerunterlagen. [MuseLab-Draufsicht](https://github.com/wuxx/nanoESP32-C6/blob/master/doc/nanoESP32-C6.jpg) · [MuseLab-Schaltplan](https://raw.githubusercontent.com/wuxx/nanoESP32-C6/master/hardware/nanoESP32C6.pdf) · [FYSETC, Pinbild V4.0](https://docs.fysetc.com/en/article/silent2209-1bms9h5/)

## Stromversorgung und Motoren

| Netz oder Bauteil | Verbindung |
|---|---|
| +12 V DC | Vom DC-Ausgang auf F1 zum Motorzweig und auf F2 zum Eingang des LED-Abwärtswandlers. |
| +12 V Motorzweig hinter F1 | VM beider S2209 plus C1+ und C2+. |
| Gemeinsames GND | DC-Minus, ESP-GND, beide GND-Pins an jedem S2209, C1−, C2−, Wandler-GND, U3-GND und beide LED-Massen. Motor- und LED-Rückleitungen separat zum gemeinsamen Massepunkt führen. |
| 3V3 ESP | VIO beider S2209. Bei den dokumentierten V4.0-Modulen MS1 und MS2 jeweils an VIO für 1/16-Mikroschritte. Vorhandene Brücken am unteren Treiber entsprechend prüfen. |
| R1 und R2 | Je **10 kΩ** von EN des jeweiligen Treibers nach 3V3. EN ist aktiv LOW. Der Pull-up hält den Eingang bei hochohmigem ESP-Pin auf HIGH, solange VIO anliegt. |
| C1 und C2 | Je **470 µF / 50 V Low-ESR** als Auslegungswert für die vorhandene 12-V-Topologie, direkt an VM und GND des jeweiligen Treibers. Polarität beachten. |
| A1/A2 und B1/B2 | A1/A2 an ein Wicklungspaar, B1/B2 an das zweite. Wicklungen des oberen Motors mit dem Ohmmeter am abgesteckten Motor bestimmen. |

VREF bleibt ein Messpunkt. Die bestätigte Einstellung des unteren Motors bleibt bestehen. Die Stromgrenze am oberen Treiber separat anhand des tatsächlichen Motors und des Treibermoduls einstellen. TX, RX, TYPE, DIAG und INDEX bleiben am S2209 frei. F1 und F2 sind DC-Abgangssicherungen. Ihre Werte ergeben sich aus dem tatsächlichen Verbrauch, dem Einschaltstrom und der Belastbarkeit von Kabeln und Steckern. Der Pi behält seine eigene Stromversorgung und versorgt den ESP über USB. Die +5-V-LED-Schiene bleibt vom USB-VBUS und dem 5-V-Pin des ESP getrennt. Der Plan beginnt am DC-Ausgang der Versorgung. [FYSETC S2209 V4.0](https://docs.fysetc.com/en/article/silent2209-1bms9h5/) · [Analog Devices TMC2209, Abschnitt 3.1 und Abschnitt 9](https://www.analog.com/media/en/technical-documentation/data-sheets/TMC2209_Datasheet_rev1.09.pdf#page=11)

## LED-Zweig für bestätigte 5-V-DIN-Streifen

| Anschluss am SN74AHCT125 | Verdrahtung |
|---|---|
| Pin 14 VCC | Geregelte +5 V vom LED-Abwärtswandler. C3 = **100 nF** von Pin 14 nach Pin 7 unmittelbar am IC. |
| Pins 1 und 4, /OE1 und /OE2 | GND. Die beiden verwendeten Kanäle sind damit aktiv. |
| Pin 7 GND | Gemeinsames GND. |
| Pin 2 / Pin 5 | ESP-Datenausgang unten / oben. Je **100 kΩ** (R5/R6) vom Eingang nach GND. |
| Pin 3 / Pin 6 | Je über **330 Ω** (R3/R4) zum jeweiligen **DIN**. Den Widerstand nahe am ersten Pixel anbringen. |
| Pins 10 und 13, /OE3 und /OE4 | +5 V. Die beiden unbenutzten Kanäle bleiben deaktiviert. |
| Pins 9 und 12 | GND. |
| Pins 8 und 11 | Frei lassen. |
| LED-Versorgung | Jeder Streifen erhält direkt +5 V und GND. Je **680 µF / 10 V** (C4/C5) über die Eingangsklemmen am Streifen, Plus an +5 V. |

Den Wandler und die Leitungen nach Pixelzahl und maximaler Stromaufnahme der tatsächlichen Streifen bemessen. Einen 12-V- oder analogen RGB-Streifen erst nach Anpassung des LED-Zweigs anschliessen. [TI SN74AHCT125, Pinbelegung und Abblockung](https://www.ti.com/lit/ds/symlink/sn74ahct125.pdf#page=4) · [Adafruit, Stromversorgung und DIN-Widerstand](https://learn.adafruit.com/adafruit-neopixel-uberguide/powering-neopixels)

## Erste Inbetriebnahme

1. Stromlos Durchgang, GND und die getrennten Plus-Schienen prüfen. Stecker und Elko-Polaritäten kontrollieren. Motorstecker ausschliesslich stromlos umstecken.
2. Pi und ESP per USB verbinden. Mit der AURA-Firmware zunächst STATUS abfragen. Die beiden Achsen müssen deaktiviert sein. Vor dem Anstecken der LED-Streifen die Ausgangsspannung des Wandlers mit dem Multimeter prüfen.
3. Beide Motoren zunächst einzeln prüfen. Für einen 1,8°-Motor und die gezeichnete 1/16-Einstellung sind **3’200 Impulse pro Motorumdrehung** einzutragen. Am aktuellen Aufbau ist die Pan-Übersetzung 3 (Riemen 20/60) und die Tilt-Übersetzung 1 (Kopf direkt angetrieben). Mit ZERO, ARM und einem kleinen Winkel beginnen, dann STOP.
4. Nach Prüfung des LED-Typs jeden Ring separat mit LED_CFG und kleinem Farbwert testen. Beim Abschalten die 12-V-Versorgung vor dem Abziehen des ESP-USB-Kabels ausschalten.

GPIO-Zuordnung, Modulanschlüsse und Pegelwandler-Pins wurden gegen Firmware und Herstellerunterlagen geprüft. Am montierten Aufbau laufen beide Motoren und beide Streifen ([Testprotokolle](../../docs/tests/)). Der Strombedarf der LED-Streifen ist nicht gemessen.
