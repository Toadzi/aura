"""AURA macht auf sich aufmerksam: „hinweis“ zeigen, zur Person drehen, nicken, zurück zur Mitte.

Nur beaufsichtigt (docs/FAHRGRENZEN.md). Die Kamera läuft nur während der Suche,
solange zeigt das Display einen roten Punkt. Ohne Person bleibt es nach der
Startfahrt des Kopfs bei Augen und Licht. Mit --radar beginnt der Ablauf erst, wenn das
Radar Anwesenheit meldet, bis dahin bleiben Motoren und Kamera aus.
"""
from __future__ import annotations

import argparse
import contextlib
import signal
import sys
import time

import serial

from backend.aura_ausdruck.ausdruck import Ausdruck
from backend.aura_ausdruck.bewegung import GRENZE_GRAD
from backend.aura_control.serial_link import AuraLink, ControllerError
from backend.aura_radar.praesenz import ANWESEND, UNBEKANNT, Praesenz, ereignisse

from .drehtest import Abbruch, Blick, lade_messung, zur_person
from .hailo import MODELL, Hailo, HailoFehler
from .kamera import BREITE, HOEHE, Kamera, KameraFehler
from .ziel import personen

GRENZE = GRENZE_GRAD["PAN"]
RADAR_MAX_S = 300           # so lange darf ein beaufsichtigter Lauf höchstens warten
VERSUCHE = 3                # Messungen, bis die Suche aufgibt
SPRUNG = 0.2                # großzügiger als beim Messen, am Bildrand ist der Winkel ungenau


class RadarFehler(Exception):
    pass


def warte_auf_radar(uart, frist_s):
    """True, sobald jemand anwesend ist, False nach Ablauf der Frist. Nur lesend."""
    p = Praesenz()
    for e in ereignisse(uart, frist_s, p):
        if e["ereignis"] == ANWESEND:
            return True
        if e["ereignis"] == UNBEKANNT:
            break
    if p.zustand == UNBEKANNT:
        raise RadarFehler("Radar liefert keine Daten, Versorgung und TX-Leitung prüfen")
    return False


def pruefe(aura):
    if aura.fehler:
        raise ControllerError(f"Ausdruck gestört: {aura.fehler}")


@contextlib.contextmanager
def kamera_an(aura, netz, geraet="/dev/video0", schwelle=0.5, kamera=Kamera, einschwingen_s=1.0,
              zeige_bild=None):
    """Kamera nur mit sichtbarem Punkt auf dem Display. Liefert sehen() für Blick.

    zeige_bild bekommt jedes ausgewertete Bild, zum Beispiel für das Webinterface.
    Hat das Netz ein Feld vollbild, bekommt es dort jedes Bild auch in voller Auflösung.
    """
    voll = hasattr(netz, "vollbild")
    try:
        if not aura.kamerapunkt(True):
            raise ControllerError("Kamerastatus nicht anzeigbar, Kamera bleibt aus")
        with (kamera(geraet, voll=True) if voll else kamera(geraet)) as k:
            def sehen():
                pruefe(aura)
                bild, t = k.neuestes()
                if voll:
                    netz.vollbild = k.vollbild
                if zeige_bild:
                    zeige_bild(bild)
                return personen(netz(bild), BREITE, HOEHE, schwelle), t

            ende = time.monotonic() + einschwingen_s
            while time.monotonic() < ende:
                sehen()
            yield sehen
    finally:
        if voll:
            netz.vollbild = None
        aura.kamerapunkt(False)


class Rumpf:
    """Drehung über den Ausdruck, damit Augen und Licht weiterlaufen."""

    def __init__(self, aura):
        self.aura, self.grad = aura, 0.0

    def fahre(self, grad):
        self.aura.drehe(grad)
        self.aura.warte()
        pruefe(self.aura)
        if abs(self.aura.stellung("PAN") - grad) > 0.1:
            raise ControllerError("PAN steht nicht am Ziel.")
        self.grad = grad


def suche(blick, versuche=VERSUCHE, melde=print):
    for _ in range(versuche):
        try:
            blick.miss()
            return True
        except Abbruch as grund:
            melde(f"Suche: {grund}")
    return False


def mache_aufmerksam(aura, kamera, messung, melde=print, zeigen_s=4.0, blick=Blick):
    """Ganzer Ablauf. kamera() ist ein Kontextmanager wie kamera_an. True, wenn eine Person da war."""
    aura.zeige("hinweis", achsen=())            # erst Augen und Licht, noch keine Bewegung
    gefunden = False
    with kamera() as sehen:
        b = blick(sehen, sprung=SPRUNG, rand=True)
        if suche(b, melde=melde):
            try:
                zur_person(b, Rumpf(aura), messung["richtung"], messung["bildwinkel"], melde, GRENZE)
                gefunden = True
            except Abbruch as grund:
                melde(f"Person verloren: {grund}")
    if gefunden:
        aura.zeige("hinweis", achsen=("TILT",))
    aura.warte(zeigen_s)
    pruefe(aura)
    aura.zeige("neutral")                       # beide Achsen zur Mitte
    aura.warte(1.0)
    pruefe(aura)
    return gefunden


def main():
    p = argparse.ArgumentParser(prog="python -m backend.aura_vision.aufmerksam", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", help="ohne Angabe wird der AURA-ESP gesucht")
    p.add_argument("--geraet", default="/dev/video0")
    p.add_argument("--modell", default=MODELL)
    p.add_argument("--radar", type=float, nargs="?", const=60, metavar="SEKUNDEN",
                   help=f"erst bei Anwesenheit starten, so lange warten (Standard 60, höchstens {RADAR_MAX_S})")
    p.add_argument("--radar-port", default="/dev/ttyAMA0")
    a = p.parse_args()
    if a.radar is not None and not 0 < a.radar <= RADAR_MAX_S:
        p.error(f"--radar muss zwischen 0 und {RADAR_MAX_S} liegen")
    messung = lade_messung()
    if messung is None:
        sys.exit("Keine passende Kameramessung, zuerst: python -m backend.aura_vision.drehtest messen")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        print("Aufbau beobachten, 12 V jederzeit trennbar, Kabelweg frei.")
        print(f"Unten: Sockel auf der Markierung, Drehung bis ±{GRENZE}°.")
        print("Oben: Kopf von Hand VORN AM ANSCHLAG (nicht in der Mitte), seit dem letzten Umbau klein getestet. "
              "Er fährt zuerst 25° nach oben, Nicken bis ±4°.")
        print("Die Kamera läuft während der Suche (roter Punkt), ohne Speicherung.")
        if a.radar:
            print(f"Startet von selbst, sobald das Radar jemanden meldet, höchstens {a.radar:.0f} s lang.")
        if input("Kamera und Fahrt mit FREI bestätigen: ").strip() != "FREI":
            print("Abgebrochen, nichts bewegt, Kamera bleibt aus.")
            return 1
        if a.radar:
            print("Radar wartet, Motoren und Kamera sind aus.", flush=True)
            with serial.Serial(a.radar_port, 115200, timeout=0.2, exclusive=True) as uart:
                if not warte_auf_radar(uart, a.radar):
                    print("Niemand gemeldet, nichts bewegt.")
                    return 0
            print("Radar: jemand ist da.", flush=True)
        from backend.aura_display.anzeige import Anzeige
        if a.port is None:
            from kombitest import find_esp
            a.port = find_esp()
        with Hailo(a.modell) as netz, AuraLink(a.port) as link, Anzeige() as anzeige, \
                Ausdruck(link, anzeige, ("PAN", "TILT")) as aura:
            beginn, bilder = time.monotonic(), aura.bilder
            gefunden = mache_aufmerksam(aura, lambda: kamera_an(aura, netz, a.geraet), messung)
            rate = (aura.bilder - bilder) / (time.monotonic() - beginn)
        if aura.fehler:
            raise ControllerError(str(aura.fehler))
        print(f"{'Person gefunden' if gefunden else 'Niemand gefunden, nur Augen und Licht'}, "
              f"Display {rate:.0f} Bilder/s. Rumpf in der Mitte, Kopf abgesenkt, Treiber gesperrt, Kamera aus.")
    except (KeyboardInterrupt, EOFError):
        print("Abgebrochen, Treiber gesperrt, Kamera aus.")
        return 130
    except (OSError, ControllerError, serial.SerialException, HailoFehler, KameraFehler,
            RadarFehler) as fehler:
        print(f"Gestoppt: {fehler}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
