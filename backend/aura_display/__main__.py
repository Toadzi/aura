"""Emotionen auf dem Runddisplay zeigen. Hilfe: python -m backend.aura_display -h"""
import argparse
import contextlib
import select
import signal
import sys
import time

from PIL import Image, ImageDraw, ImageFont

from .augen import EMOTIONEN, Gesicht
from .anzeige import SPI_HZ, Anzeige
from .licht import STUFE, STUFE_MAX, Lichtsteuerung


def vorschau(pfad):
    """Alle Emotionen als Übersichtsbild, ohne Display."""
    namen, spalten = list(EMOTIONEN), 6
    zeilen = -(-len(namen) // spalten)
    blatt = Image.new("RGB", (spalten * 220, zeilen * 250), (38, 40, 44))
    d, schrift = ImageDraw.Draw(blatt), ImageFont.load_default(20)
    rund = Image.new("L", (360, 360), 0)
    ImageDraw.Draw(rund).ellipse((0, 0, 359, 359), fill=255)
    for i, name in enumerate(namen):
        x, y = i % spalten * 220 + 10, i // spalten * 250 + 10
        bild = Image.fromarray(Gesicht(name, seed=1).bild(0.6))
        blatt.paste(bild.resize((200, 200)), (x, y), rund.resize((200, 200)))
        d.text((x + 100, y + 218), name, font=schrift, fill="white", anchor="mm")
    blatt.save(pfad)


@contextlib.contextmanager
def licht_verbinden(stufe):
    """Lichtsteuerung am AURA-ESP öffnen, ohne Stufe ein Ersatz ohne Wirkung."""
    if stufe is None:
        yield None
        return
    from backend.aura_control.serial_link import AuraLink, ControllerError
    from kombitest import find_esp
    link = AuraLink(find_esp())
    try:
        link.__enter__()
    except ControllerError as fehler:
        raise SystemExit(f"{fehler} Läuft auf dem ESP die Protokoll-Firmware? "
                         "Siehe docs/INBETRIEBNAHME.md, Abschnitt Pi-Firmware.") from None
    try:
        with Lichtsteuerung(link, stufe) as licht:
            yield licht
    finally:
        link.__exit__(None, None, None)


def spiele(anzeige, gesicht, start, dauer, fps, eingabe=False):
    """Bilder ausgeben bis zum Ablauf der Dauer oder bis zu einer Eingabezeile."""
    beginn, bilder = time.monotonic(), 0
    while True:
        jetzt = time.monotonic()
        if dauer is not None and jetzt - beginn >= dauer:
            return bilder / (jetzt - beginn), None
        if eingabe and select.select([sys.stdin], [], [], 0)[0]:
            return bilder / max(jetzt - beginn, 1e-6), sys.stdin.readline()
        anzeige.zeige(gesicht.bild(jetzt - start))
        bilder += 1
        time.sleep(max(0.0, 1 / fps - (time.monotonic() - jetzt)))


def main():
    p = argparse.ArgumentParser(prog="python -m backend.aura_display", description=__doc__)
    p.add_argument("emotionen", nargs="*", metavar="EMOTION",
                   help="nacheinander zeigen, ohne Angabe alle: " + ", ".join(EMOTIONEN))
    p.add_argument("--sekunden", type=float, default=3.5, help="Dauer je Emotion")
    p.add_argument("--auswahl", action="store_true", help="Emotion per Nummer oder Name wählen")
    p.add_argument("--vorschau", metavar="PNG", help="Übersichtsbild speichern, kein Display nötig")
    p.add_argument("--fps", type=float, default=30, help="höchstens so viele Bilder/s")
    p.add_argument("--mhz", type=float, default=SPI_HZ / 1e6, help="SPI-Takt")
    p.add_argument("--licht", type=int, nargs="?", const=STUFE, metavar="STUFE",
                   help=f"LED-Streifen mitsteuern, Helligkeit 1 bis {STUFE_MAX} (Standard {STUFE})")
    a = p.parse_args()
    if a.licht is not None and not 1 <= a.licht <= STUFE_MAX:
        p.error(f"--licht muss zwischen 1 und {STUFE_MAX} liegen")
    unbekannt = [n for n in a.emotionen if n not in EMOTIONEN]
    if unbekannt:
        p.error("unbekannt: " + ", ".join(unbekannt))
    if a.sekunden <= 0 or a.fps <= 0 or a.mhz <= 0:
        p.error("--sekunden, --fps und --mhz müssen grösser als 0 sein")
    if a.vorschau:
        vorschau(a.vorschau)
        return
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    namen = a.emotionen or list(EMOTIONEN)
    try:
        with licht_verbinden(a.licht) as licht, Anzeige(int(a.mhz * 1e6)) as anzeige:
            start, gesicht = time.monotonic(), Gesicht(namen[0])

            def setze(name):
                gesicht.setze(name, time.monotonic() - start)
                if licht:
                    licht.setze(name)

            setze(namen[0])
            if not a.auswahl:
                for name in namen:
                    setze(name)
                    fps, _ = spiele(anzeige, gesicht, start, a.sekunden, a.fps)
                    print(f"{name:13} {fps:4.1f} Bilder/s", flush=True)
                return
            alle = list(EMOTIONEN)
            print("  ".join(f"{i} {n}" for i, n in enumerate(alle, 1)))
            print("Nummer oder Name und Enter, q beendet.")
            while True:
                _, zeile = spiele(anzeige, gesicht, start, None, a.fps, eingabe=True)
                wahl = zeile.strip().lower()
                if not zeile or wahl == "q":
                    return
                if wahl.isdecimal() and 1 <= int(wahl) <= len(alle):
                    wahl = alle[int(wahl) - 1]
                if wahl in EMOTIONEN:
                    setze(wahl)
                    print(wahl)
                elif wahl:
                    print("unbekannt:", wahl)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
