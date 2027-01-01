"""USB-Kamera über ffmpeg lesen. Bilder bleiben im Arbeitsspeicher, es zählt nur das neueste."""
from __future__ import annotations

import subprocess
import threading
import time

import numpy as np
from PIL import Image

BREITE, HOEHE, SEITE = 1280, 800, 640
# Die Kamera ist im Rumpf kopfüber montiert (25.12.2026). Nach dem Umbau auf 0 setzen.
MONTAGE_GRAD = 180


class KameraFehler(RuntimeError):
    pass


def befehl(geraet, montage=MONTAGE_GRAD, voll=False):
    if montage not in (0, 180):
        raise ValueError("Kameramontage nur 0 oder 180 Grad")
    drehen = "hflip,vflip," if montage else ""
    h = SEITE * HOEHE // BREITE
    filter_ = (drehen + "null" if voll else
               f"{drehen}scale={SEITE}:{h},pad={SEITE}:{SEITE}:0:{(SEITE - h) // 2}:color=0x727272")
    return ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-fflags", "nobuffer",
            "-f", "v4l2", "-input_format", "mjpeg", "-video_size", f"{BREITE}x{HOEHE}",
            "-framerate", "30", "-i", geraet,
            "-vf", filter_,
            "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]


def modellbild(vollbild):
    """Quadratisches Modellbild mit grauem Rand aus dem Bild in voller Auflösung."""
    klein = np.asarray(vollbild.reduce(BREITE // SEITE))
    bild = np.full((SEITE, SEITE, 3), 0x72, np.uint8)
    rand = (SEITE - klein.shape[0]) // 2
    bild[rand:rand + klein.shape[0]] = klein
    return bild


class Kamera:
    """Als Kontextmanager benutzen: Beim Verlassen ist die Kamera aus.

    voll: zusätzlich steht das zuletzt gelieferte Bild in voller Auflösung in vollbild.
    """

    def __init__(self, geraet="/dev/video0", kommando=None, montage=MONTAGE_GRAD, voll=False):
        self.kommando = kommando or befehl(geraet, montage, voll)
        self._form = (HOEHE, BREITE, 3) if voll else (SEITE, SEITE, 3)
        self._voll, self.vollbild = voll, None
        self.empfangen = 0
        self._neu = threading.Condition()
        self._bild = self._prozess = None
        self._ende = False

    def __enter__(self):
        self._prozess = subprocess.Popen(self.kommando, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._faden = threading.Thread(target=self._lesen, daemon=True)
        self._faden.start()
        return self

    def __exit__(self, *_):
        self._prozess.terminate()
        try:
            self._prozess.wait(3)
        except subprocess.TimeoutExpired:
            self._prozess.kill()
            self._prozess.wait()
        self._faden.join(2)
        self._prozess.stdout.close()
        self._prozess.stderr.close()
        self._bild = self.vollbild = None

    def _lesen(self):
        groesse = int(np.prod(self._form))
        while len(roh := self._prozess.stdout.read(groesse)) == groesse:
            with self._neu:
                self._bild = (np.frombuffer(roh, np.uint8).reshape(self._form), time.monotonic())
                self.empfangen += 1
                self._neu.notify()
        with self._neu:
            self._ende = True
            self._neu.notify()

    def neuestes(self, timeout=5.0):
        """(Bild, Empfangszeit). Jedes Bild wird höchstens einmal geliefert, ältere entfallen."""
        with self._neu:
            self._neu.wait_for(lambda: self._bild is not None or self._ende, timeout)
            bild, self._bild = self._bild, None
            ende = self._ende
        if bild is None:
            grund = self._prozess.stderr.read().decode(errors="replace").strip() if ende else ""
            raise KameraFehler(grund or "kein Bild von der Kamera")
        if self._voll:
            self.vollbild = Image.fromarray(bild[0])
            return modellbild(self.vollbild), bild[1]
        return bild
