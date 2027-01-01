"""Erste Drehungen nach Kamerabild, nur beaufsichtigt (docs/FAHRGRENZEN.md).

messen: Rumpf auf +5° und -5° drehen, daraus Drehrichtung und Bildwinkel bestimmen.
person: einmal zur Person drehen, höchstens ±10°, höchstens einmal nachstellen.
Beide enden in der Mitte. Bilder zählen nur im Stillstand.
"""
from __future__ import annotations

import argparse
import json
import signal
import statistics
import sys
import time
from pathlib import Path

import serial

from backend.aura_control.serial_link import AuraLink, ControllerError

from .hailo import MODELL, Hailo, HailoFehler
from .kamera import BREITE, HOEHE, MONTAGE_GRAD, Kamera, KameraFehler
from .ziel import personen

UEBERSETZUNG, IMPULSE = 3, 3200
MESSWINKEL, GRENZE = 5, 10          # Grad ab Mitte, unter den ±20° aus docs/FAHRGRENZEN.md
TOTZONE = 5.0                       # Grad, darunter keine Drehung
GRENZE_SPRUNG = 0.12                # Anteil der Bildbreite zwischen zwei Messungen
MESSDATEI = Path("~/.local/share/aura/kamera_messung.json").expanduser()


class Abbruch(RuntimeError):
    """Messung nicht eindeutig. Danach geht es zurück zur Mitte."""


class Blick:
    """Misst im Stillstand, wo die Person im Bild ist. sehen() liefert (Personen, Bildzeit)."""

    def __init__(self, sehen, ruhe_s=0.5, dauer_s=1.0, sprung=GRENZE_SPRUNG, rand=False):
        """rand=True lässt auch am Bildrand abgeschnittene Personen zu, für das Messen ungeeignet."""
        self.sehen, self.ruhe_s, self.dauer_s = sehen, ruhe_s, dauer_s
        self.sprung, self.rand = sprung, rand

    def miss(self, erwartet=None):
        """Median der Personenmitte als Anteil der Bildbreite."""
        beginn = time.monotonic() + self.ruhe_s     # Nachschwingen und alte Bilder verwerfen
        bilder, treffer = 0, []
        while True:
            gefunden, t = self.sehen()
            if t < beginn:
                continue
            if t > beginn + self.dauer_s:
                break
            bilder += 1
            if erwartet is None:
                p = max(gefunden, key=lambda p: p.flaeche, default=None)
            else:
                p = min(gefunden, key=lambda p: abs(p.mitte - erwartet), default=None)
            if p:
                treffer.append(p)
        if bilder < 5 or len(treffer) < 0.7 * bilder:
            raise Abbruch(f"Person nur in {len(treffer)} von {bilder} Bildern erkannt")
        x = statistics.median(p.mitte for p in treffer)
        if sum(abs(p.mitte - x) > 0.03 for p in treffer) > 0.2 * len(treffer):
            raise Abbruch("Person bewegt sich, oder das Ziel wechselt")
        if erwartet is not None and abs(x - erwartet) > self.sprung:
            raise Abbruch("Ziel ist zu weit gesprungen")
        if not self.rand and (statistics.median(p.x1 for p in treffer) < 0.01
                              or statistics.median(p.x2 for p in treffer) > 0.99):
            raise Abbruch("Person ist am Bildrand abgeschnitten, bitte mehr in die Mitte oder weiter weg")
        return x


class Pan:
    """Unterer Motor. Mitte ist die Stellung beim Betreten."""

    def __init__(self, link):
        self.link, self.grad = link, 0.0

    def __enter__(self):
        try:
            self.link.configure_axis("PAN", UEBERSETZUNG, IMPULSE)
            self.link.zero("PAN")
            self.link.arm("PAN")
            time.sleep(0.5)
        except BaseException:
            self._stop()
            raise
        return self

    def fahre(self, grad, frist_s=6):
        if abs(grad) > GRENZE:
            raise ValueError(f"{grad}° liegt außerhalb von ±{GRENZE}°.")
        self.link.move("PAN", round(grad * 1000))
        ende = time.monotonic() + frist_s
        while True:
            pan = self.link.status()["pan"]
            if not pan["armed"]:
                raise ControllerError("PAN ist unerwartet gesperrt.")
            if not pan["moving"]:
                break
            if time.monotonic() > ende:
                raise ControllerError("Fahrt nicht rechtzeitig beendet.")
            time.sleep(0.01)
        if abs(pan["steps"] - grad * UEBERSETZUNG * IMPULSE / 360) > 1.5:
            raise ControllerError("PAN steht nicht am Ziel.")
        self.grad = grad

    def _stop(self):
        try:
            self.link.stop()
        except Exception:
            pass                        # Der ESP sperrt nach 1,2 s selbst.

    def __exit__(self, art, *_):
        try:
            # Rückfahrt nur nach regulärem Ende oder unklarem Bild. Bei Strg+C, Motor-
            # oder Kamerafehler (Kabel?) sofort stehen bleiben.
            if art is None or art is Abbruch:
                self.fahre(0)
        finally:
            self._stop()


def lade_messung():
    """Gespeicherte Drehrichtung und Bildwinkel, sonst None."""
    try:
        m = json.loads(MESSDATEI.read_text())
        if m["montage"] == MONTAGE_GRAD and m["richtung"] in (1, -1) and 50 <= m["bildwinkel"] <= 200:
            return m
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def messen(blick, pan, melde=print):
    """Drehrichtung und horizontaler Bildwinkel aus zwei bekannten Drehungen."""
    mitte = blick.miss()
    melde(f"Mitte: Person bei {mitte:.3f} der Bildbreite")
    x = {}
    for grad in (MESSWINKEL, -MESSWINKEL):
        pan.fahre(grad)
        x[grad] = blick.miss(mitte)
        melde(f"{grad:+d}°: Person bei {x[grad]:.3f}")
    pan.fahre(0)
    ende = blick.miss(mitte)
    melde(f"Mitte: Person bei {ende:.3f}")
    plus, minus = x[MESSWINKEL] - mitte, x[-MESSWINKEL] - mitte
    weg = plus - minus
    if plus * minus >= 0 or min(abs(plus), abs(minus)) < 0.25 * abs(weg):
        raise Abbruch("Beide Drehungen passen nicht zusammen, bitte still sitzen und wiederholen")
    if abs(ende - mitte) > 0.2 * abs(weg):
        raise Abbruch("Person hat sich während der Messung bewegt, bitte wiederholen")
    bildwinkel = 2 * MESSWINKEL / abs(weg)
    if not 50 <= bildwinkel <= 200:
        raise Abbruch(f"Bildwinkel {bildwinkel:.0f}° ist unglaubwürdig")
    # Dreht Plus nach rechts im Bild, wandert die Person nach links.
    return {"richtung": 1 if weg < 0 else -1, "bildwinkel": round(bildwinkel, 1)}


def zur_person(blick, pan, richtung, bildwinkel, melde=print, grenze=GRENZE):
    """Einmal hindrehen, höchstens einmal nachstellen. Gibt den Restwinkel im Bild zurück."""
    x = blick.miss()
    rest = (x - 0.5) * bildwinkel
    melde(f"Person bei {rest:+.1f}° im Bild")
    for _ in range(2):
        if abs(rest) <= TOTZONE:
            melde("Person ist vor AURA")
            break
        ziel = max(-grenze, min(grenze, pan.grad + richtung * rest))
        if abs(ziel - pan.grad) < 1:
            melde(f"Grenze ±{grenze}° erreicht")
            break
        erwartet = x - richtung * (ziel - pan.grad) / bildwinkel
        vorher = abs(rest)
        melde(f"Drehe auf {ziel:+.1f}°")
        pan.fahre(ziel)
        x = blick.miss(erwartet)
        rest = (x - 0.5) * bildwinkel
        melde(f"Person bei {rest:+.1f}° im Bild")
        if abs(rest) > vorher + 1:
            raise Abbruch("Person ist nach der Drehung weiter weg, Richtung prüfen")
    return rest


def main():
    p = argparse.ArgumentParser(prog="python -m backend.aura_vision.drehtest", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("schritt", choices=("messen", "person"))
    p.add_argument("--port", default="/dev/ttyACM0")
    p.add_argument("--geraet", default="/dev/video0")
    p.add_argument("--modell", default=MODELL)
    p.add_argument("--schwelle", type=float, default=0.5)
    a = p.parse_args()
    messung = None
    if a.schritt == "person":
        messung = lade_messung()
        if messung is None:
            sys.exit("Keine passende Messung, zuerst den Schritt „messen“ ausführen.")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    try:
        print("Aufbau beobachten, 12 V jederzeit trennbar, Sockel auf der Markierung, Kabelweg frei.")
        print("Die Kamera wird eingeschaltet, Auswertung nur auf diesem Pi, keine Speicherung.")
        print(f"Unten dreht der Rumpf bis ±{MESSWINKEL if a.schritt == 'messen' else GRENZE}°. Bitte still sitzen.")
        if input("Kamera und Fahrt mit FREI bestätigen: ").strip() != "FREI":
            print("Abgebrochen, nichts bewegt, Kamera bleibt aus.")
            return 1
        with Hailo(a.modell) as netz:
            try:
                with Kamera(a.geraet) as kamera:
                    print("KAMERA AN, Strg+C stoppt", flush=True)

                    def sehen():
                        bild, t = kamera.neuestes()
                        return personen(netz(bild), BREITE, HOEHE, a.schwelle), t

                    blick = Blick(sehen)
                    time.sleep(1)           # Belichtung einschwingen lassen
                    blick.miss()            # Ohne klare Person wird der Motor nicht freigegeben.
                    with AuraLink(a.port) as link, Pan(link) as pan:
                        if a.schritt == "messen":
                            messung = messen(blick, pan)
                        else:
                            zur_person(blick, pan, messung["richtung"], messung["bildwinkel"])
            finally:
                print("KAMERA AUS", flush=True)
        if a.schritt == "messen":
            seite = "rechts" if messung["richtung"] > 0 else "links"
            print(f"Plus dreht nach {seite} im Bild, Bildwinkel etwa {messung['bildwinkel']:.0f}°")
            MESSDATEI.parent.mkdir(parents=True, exist_ok=True)
            MESSDATEI.write_text(json.dumps(messung | {"montage": MONTAGE_GRAD}) + "\n")
        print("Fertig, in der Mitte, Treiber gesperrt.")
    except (KeyboardInterrupt, EOFError):
        print("Abgebrochen, Treiber gesperrt.")
        return 130
    except Abbruch as grund:
        print(f"Nicht ausgeführt oder zur Mitte zurückgekehrt: {grund}", file=sys.stderr)
        return 1
    except (OSError, ControllerError, serial.SerialException, HailoFehler, KameraFehler) as fehler:
        print(f"Gestoppt: {fehler}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
