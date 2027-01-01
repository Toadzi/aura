"""Person suchen und anzeigen, um wie viel Grad AURA sich drehen würde. Bewegt nichts."""
import argparse
import contextlib
import os
import signal
import sys
import time

import numpy as np

from .hailo import MODELL, Hailo, HailoFehler
from .kamera import BREITE, HOEHE, MONTAGE_GRAD, SEITE, Kamera, KameraFehler
from .ziel import Zielfolger, personen


def satz(w, folger):
    if w is None:
        return "keine Person"
    if not folger.drehung(w):
        return f"Person vor der Kamera ({w:+.0f}°), keine Drehung"
    return f"Person {abs(w):.0f}° {'rechts' if w > 0 else 'links'} im Bild, würde drehen"


def chiptest(modell, anzahl=100):
    """Rechenzeit mit Rauschbildern, ohne Kamera."""
    bild = np.random.default_rng(1).integers(0, 255, (SEITE, SEITE, 3), np.uint8)
    with Hailo(modell) as netz:
        netz(bild)
        t = time.perf_counter()
        for _ in range(anzahl):
            ausgabe = netz(bild)
        dauer = time.perf_counter() - t
    print(f"{anzahl} Auswertungen, {1000 * dauer / anzahl:.1f} ms je Bild, "
          f"{len(personen(ausgabe, BREITE, HOEHE))} Personen im Rauschen")


def suche(netz, kamera, folger, sekunden, schwelle, melde=print, vorschau=None):
    """Bis zum Ablauf auswerten. Gibt Messwerte zurück."""
    zeiten, alter, mit_person, letzte = [], [], 0, 0.0
    kamera.neuestes()
    start = time.monotonic()
    empfangen = kamera.empfangen
    while (jetzt := time.monotonic()) - start < sekunden:
        bild, t_bild = kamera.neuestes()
        t = time.monotonic()
        alle = personen(netz(bild), BREITE, HOEHE, min(schwelle, 0.3))
        gefunden = [x for x in alle if x.sicherheit >= schwelle]
        fertig = time.monotonic()
        zeiten.append(fertig - t)
        alter.append(fertig - t_bild)
        mit_person += bool(gefunden)
        w = folger.bild(gefunden, t_bild)
        if jetzt - letzte >= 0.5:
            letzte = jetzt
            melde(f"{jetzt - start:5.1f} s  {len(gefunden)} erkannt  {satz(w, folger)}")
        if vorschau and not vorschau.zeige(bild, alle, folger.person, schwelle, satz(w, folger)):
            break
    dauer = time.monotonic() - start
    return {"bilder": len(zeiten), "bilder_s": len(zeiten) / dauer,
            "kamera_s": (kamera.empfangen - empfangen) / dauer,
            "chip_ms": 1000 * float(np.median(zeiten)),
            "alter_ms": 1000 * float(np.median(alter)), "mit_person": mit_person}


def main():
    p = argparse.ArgumentParser(prog="python -m backend.aura_vision", description=__doc__)
    p.add_argument("--sekunden", type=float, help="Standard 20, mit Vorschau 120")
    p.add_argument("--vorschau", action="store_true", help="Live-Bild mit Rahmen auf dem Bildschirm des Pi")
    p.add_argument("--geraet", default="/dev/video0")
    p.add_argument("--montage", type=int, choices=(0, 180), default=MONTAGE_GRAD,
                   help="180 = Kamera kopfüber, das Bild wird gedreht (Standard %(default)s)")
    p.add_argument("--modell", default=MODELL)
    p.add_argument("--schwelle", type=float, default=0.5, help="Mindestsicherheit 0 bis 1")
    p.add_argument("--bildwinkel", type=float, default=82,
                   help="horizontal in Grad, Standard ist die Messung vom 25.12.2026 nahe der Bildmitte")
    p.add_argument("--chiptest", action="store_true", help="nur Rechenzeit messen, Kamera bleibt aus")
    a = p.parse_args()
    sekunden = a.sekunden or (120 if a.vorschau else 20)
    fehlerarten = (HailoFehler, KameraFehler)
    fenster = contextlib.nullcontext()
    if a.vorschau:
        from .vorschau import Vorschau, VorschauFehler
        fenster = Vorschau(Zielfolger(a.bildwinkel).totzone / a.bildwinkel)
        fehlerarten += (VorschauFehler,)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    try:
        if a.chiptest:
            return chiptest(a.modell)
        print("Die Kamera wird eingeschaltet. Auswertung nur auf diesem Pi, keine Speicherung.")
        if input("Mit KAMERA freigeben: ").strip() != "KAMERA":
            sys.exit("Nicht freigegeben, Kamera bleibt aus.")
        cpu = os.times()
        beginn = time.monotonic()
        with Hailo(a.modell) as netz, fenster as bildschirm:
            try:
                with Kamera(a.geraet, montage=a.montage) as kamera:
                    print("KAMERA AN, Strg+C beendet", flush=True)
                    m = suche(netz, kamera, Zielfolger(a.bildwinkel), sekunden, a.schwelle,
                              lambda s: print(s, flush=True), bildschirm)
            finally:
                print("KAMERA AUS", flush=True)
        last = sum(os.times()[:4]) - sum(cpu[:4])
        print(f"{m['bilder']} Bilder, {m['bilder_s']:.1f}/s ausgewertet, {m['kamera_s']:.1f}/s empfangen, "
              f"Chip {m['chip_ms']:.1f} ms, Bild bis Ergebnis {m['alter_ms']:.1f} ms (ohne Kamera und Dekodierung)")
        print(f"Person in {m['mit_person']} Bildern, Prozessor "
              f"{100 * last / (time.monotonic() - beginn):.0f} % eines Kerns (samt ffmpeg)")
    except fehlerarten as fehler:
        sys.exit(str(fehler))
    except (KeyboardInterrupt, EOFError):
        print("beendet")


if __name__ == "__main__":
    main()
