"""Live-Bild mit Rahmen auf dem Bildschirm des Pi. Speichert nichts."""
from __future__ import annotations

import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

from .kamera import BREITE, HOEHE, SEITE

GRUEN, GELB, GRAU, ROT = (60, 230, 90), (255, 210, 0), (150, 150, 150), (230, 40, 40)


class VorschauFehler(RuntimeError):
    pass


class Vorschau:
    """Grün = gewähltes Ziel, gelb = weitere Person, grau = zu unsicher und nicht beachtet."""

    def __init__(self, totzone_anteil=0.0):
        self.totzone = totzone_anteil

    def __enter__(self):
        try:
            pygame.display.init()
            pygame.font.init()
            self.flaeche = pygame.display.set_mode((BREITE, HOEHE), pygame.RESIZABLE | pygame.SCALED)
        except pygame.error as e:
            pygame.quit()
            raise VorschauFehler(f"Kein Bildschirm erreichbar, bitte im Terminal auf dem Desktop starten: {e}") from e
        pygame.display.set_caption("AURA Vorschau, KAMERA AN")
        self.schrift = pygame.font.Font(None, 34)
        return self

    def __exit__(self, *_):
        pygame.quit()

    def _text(self, text, x, y, farbe):
        bild = self.schrift.render(text, True, farbe, (0, 0, 0))
        self.flaeche.blit(bild, (min(max(0, x), BREITE - bild.get_width()), min(max(0, y), HOEHE - 30)))

    def zeige(self, bild, personen, ziel, schwelle, text):
        """Zeichnet ein Bild. False, wenn das Fenster geschlossen oder q gedrückt wurde."""
        for e in pygame.event.get():
            if e.type == pygame.QUIT or e.type == pygame.KEYDOWN and e.key in (pygame.K_q, pygame.K_ESCAPE):
                return False
        h = SEITE * HOEHE // BREITE
        rand = (SEITE - h) // 2
        roh = pygame.image.frombuffer(bild[rand:rand + h].tobytes(), (SEITE, h), "RGB")
        self.flaeche.blit(pygame.transform.scale(roh, (BREITE, HOEHE)), (0, 0))
        for x in (0.5 - self.totzone, 0.5 + self.totzone):
            pygame.draw.line(self.flaeche, GRAU, (x * BREITE, 0), (x * BREITE, HOEHE))
        # Das Ziel zuletzt, damit sein Rahmen oben liegt.
        for nr, p in sorted(enumerate(personen, 1), key=lambda np: np[1] is ziel):
            farbe = GRUEN if p is ziel else GELB if p.sicherheit >= schwelle else GRAU
            x, y = p.x1 * BREITE, p.y1 * HOEHE
            pygame.draw.rect(self.flaeche, farbe, (x, y, (p.x2 - p.x1) * BREITE, (p.y2 - p.y1) * HOEHE), 4)
            self._text(f" {nr}: {100 * p.sicherheit:.0f} % ", x + 6, y + 6, farbe)
        self._text(" KAMERA AN ", 8, HOEHE - 38, ROT)
        self._text(f" {text}   (q beendet) ", 170, HOEHE - 38, (255, 255, 255))
        pygame.display.flip()
        return True
