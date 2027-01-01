"""Ausgabe auf das GC9B72. Überträgt je Auge nur den geänderten Bildausschnitt."""
import numpy as np

SPI_HZ = 10_000_000


def geaenderte_bereiche(alt, neu):
    """Rechtecke (x, y, b, h) der Änderungen, je Bildhälfte höchstens eines."""
    anders = np.any(alt != neu, axis=2)
    mitte = anders.shape[1] // 2
    bereiche = []
    for x0, teil in ((0, anders[:, :mitte]), (mitte, anders[:, mitte:])):
        ys, xs = np.flatnonzero(teil.any(axis=1)), np.flatnonzero(teil.any(axis=0))
        if ys.size:
            # Auf gerade Koordinaten erweitern
            x1, x2 = x0 + (xs[0] & ~1), x0 + (xs[-1] | 1) + 1
            y1, y2 = ys[0] & ~1, (ys[-1] | 1) + 1
            bereiche.append((int(x1), int(y1), int(x2 - x1), int(y2 - y1)))
    return bereiche


class Anzeige:
    def __init__(self, spi_hz=SPI_HZ):
        from gc9b72 import GC9B72      # nur auf dem Pi nötig
        self._d = GC9B72(dc=25, rst=24, bl=None, speed_hz=spi_hz, rotation=90)
        self._alt = np.zeros((360, 360, 3), dtype=np.uint8)
        self._d.blit(self._alt)

    def zeige(self, bild):
        for x, y, b, h in geaenderte_bereiche(self._alt, bild):
            self._d.blit(bild[y:y + h, x:x + b], x, y)
        self._alt = bild

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._d.close()
