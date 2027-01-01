"""Regeln der Context Engine: aus der Lage folgt genau eine begründete Entscheidung.

Reine Funktionen ohne Uhr, Datenbank und Hardware. Nichtstun ist eine vollwertige Entscheidung.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time

from backend.aura_radar.praesenz import ANWESEND, UNBEKANNT

AUFMERKSAM, NICHTS = "aufmerksam", "do_nothing"


@dataclass(frozen=True)
class Grenzen:
    ruhe: tuple[time, time] | None = (time(22), time(7))
    verweilen_s: float = 10         # so lange muss jemand da sein, Vorbeigehen zählt nicht
    abstand_s: float = 30 * 60      # Mindestabstand zwischen zwei Meldungen
    max_pro_tag: int = 6
    wiederholen: bool = False       # auch mehrmals melden, solange dieselbe Anwesenheit dauert


@dataclass(frozen=True)
class Lage:
    jetzt: datetime
    praesenz: str
    seit_s: float = 0               # Dauer des aktuellen Radarzustands
    letzte: datetime | None = None  # letzte Entscheidung für „aufmerksam“
    heute: int = 0                  # Anzahl davon seit Mitternacht
    gemeldet: bool = False          # schon gemeldet, seit die Person da ist
    pause: bool = False


@dataclass(frozen=True)
class Entscheidung:
    aktion: str
    regel: str
    grund: str


def in_ruhezeit(uhr, ruhe):
    if ruhe is None:
        return False
    von, bis = ruhe
    return von <= uhr < bis if von <= bis else uhr >= von or uhr < bis


def entscheide(lage, grenzen=Grenzen()):
    """Die erste zutreffende Regel gewinnt, die Reihenfolge ist Teil der Festlegung."""
    def nichts(regel, grund):
        return Entscheidung(NICHTS, regel, grund)

    g = grenzen
    if lage.pause:
        return nichts("pause", "AURA ist vom Nutzer pausiert.")
    if lage.praesenz == UNBEKANNT:
        return nichts("radar_unbekannt", "Das Radar liefert keine gültigen Daten.")
    if lage.praesenz != ANWESEND:
        return nichts("niemand_da", "Das Radar meldet niemanden.")
    if in_ruhezeit(lage.jetzt.time(), g.ruhe):
        return nichts("ruhezeit", f"Ruhezeit von {g.ruhe[0]:%H:%M} bis {g.ruhe[1]:%H:%M} Uhr.")
    if lage.gemeldet and not g.wiederholen:
        return nichts("schon_gemeldet", "AURA hat sich bei dieser Anwesenheit schon gemeldet.")
    if lage.seit_s < g.verweilen_s:
        return nichts("zu_kurz_da", f"Jemand ist da, aber noch keine {g.verweilen_s:.0f} s.")
    if lage.heute >= g.max_pro_tag:
        return nichts("tageslimit", f"Tageslimit von {g.max_pro_tag} Meldungen erreicht.")
    # Liegt die letzte Meldung nach einer Uhrumstellung in der Zukunft, wird ebenfalls gewartet.
    if lage.letzte and (lage.jetzt - lage.letzte).total_seconds() < g.abstand_s:
        return nichts("abstand", f"Letzte Meldung um {lage.letzte:%H:%M} Uhr, "
                                 f"Mindestabstand {g.abstand_s / 60:.0f} min.")
    return Entscheidung(AUFMERKSAM, "person_da",
                        f"Jemand ist seit {lage.seit_s:.0f} s da, keine Regel spricht dagegen.")
