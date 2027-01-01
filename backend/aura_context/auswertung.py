"""Auswertung des Verlaufs: Kennzahlen, Wochenraster, Gründe, Tageswerte und CSV.

Beschreibt nur, wann das Radar jemanden gemeldet hat. Es unterscheidet keine Personen und
schließt nicht auf Befinden oder Leistung.
"""
from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta

from backend.aura_radar.praesenz import ANWESEND, UNBEKANNT

from .speicher import tagesgrenzen

LUECKE_S = 5 * 60      # kürzere Abwesenheit unterbricht einen Aufenthalt nicht


def aufenthalte(abschnitte, luecke_s=LUECKE_S):
    """Anwesenheit zu Aufenthalten (von, bis, anwesend_s) zusammenfassen."""
    ergebnis = []
    for a in abschnitte:
        if a["zustand"] != ANWESEND:
            continue
        dauer = a["bis"] - a["von"]
        if ergebnis and a["von"] - ergebnis[-1][1] < luecke_s:
            von, _, summe = ergebnis[-1]
            ergebnis[-1] = von, a["bis"], summe + dauer
        else:
            ergebnis.append((a["von"], a["bis"], dauer))
    return ergebnis


def _mittlere_uhrzeit(zeiten):
    """Minuten seit Mitternacht oder None."""
    if not zeiten:
        return None
    t = [datetime.fromtimestamp(z) for z in zeiten]
    return round(sum(x.hour * 60 + x.minute + x.second / 60 for x in t) / len(t))


def raster(abschnitte):
    """7 × 24 Felder: Anteil der gemessenen Zeit mit Anwesenheit, None ohne Messung."""
    da = [[0.0] * 24 for _ in range(7)]
    alle = [[0.0] * 24 for _ in range(7)]
    for a in abschnitte:
        if a["zustand"] == UNBEKANNT:
            continue
        t = a["von"]
        while t < a["bis"]:
            uhr = datetime.fromtimestamp(t)
            rest = 3600 - uhr.minute * 60 - uhr.second - uhr.microsecond / 1e6
            ende = min(a["bis"], t + max(rest, 0.001))
            alle[uhr.weekday()][uhr.hour] += ende - t
            if a["zustand"] == ANWESEND:
                da[uhr.weekday()][uhr.hour] += ende - t
            t = ende
    # Unter einer Minute Messung ist ein Anteil nicht aussagekräftig.
    return [[round(d / g, 3) if g >= 60 else None for d, g in zip(dz, gz)] for dz, gz in zip(da, alle)]


def _summe(speicher, tage):
    werte = [speicher.tagesuebersicht(t) for t in tage]
    gemessen = [w for w in werte if w["gemessen"]]
    return werte, gemessen, sum(w["anwesend_s"] for w in gemessen)


def auswerten(speicher, heute, anzahl):
    """Auswertung der letzten `anzahl` Kalendertage bis einschließlich heute."""
    tage = [heute - timedelta(days=i) for i in reversed(range(anzahl))]
    von, bis = tagesgrenzen(tage[0])[0], tagesgrenzen(tage[-1])[1]
    abschnitte = speicher.anwesenheit(von, bis)
    werte, gemessen, summe = _summe(speicher, tage)
    _, vorher, summe_vorher = _summe(speicher, [t - timedelta(days=anzahl) for t in tage])
    # Zeiten je Tag getrennt, damit ein Aufenthalt über Mitternacht nicht als Beginn um 0 Uhr zählt.
    besuche = aufenthalte(abschnitte)
    beginn, ende = {}, {}
    for v, b, _ in besuche:
        beginn.setdefault(datetime.fromtimestamp(v).date(), v)
        ende[datetime.fromtimestamp(b).date()] = b
    # Pausen: Lücken zwischen Aufenthalten am selben Tag, in denen durchgehend gemessen wurde.
    pausen = []
    for (_, b, _), (v, _, _) in zip(besuche, besuche[1:]):
        weg = sum(min(v, a["bis"]) - max(b, a["von"]) for a in abschnitte
                  if a["zustand"] != UNBEKANNT and a["bis"] > b and a["von"] < v)
        if datetime.fromtimestamp(b).date() == datetime.fromtimestamp(v).date() and weg >= 0.95 * (v - b):
            pausen.append(v - b)
    laengster = max(besuche, key=lambda x: x[1] - x[0], default=None)
    regeln = [{"regel": z[0], "anzahl": z[1]} for z in speicher.db.execute(
        "SELECT regel, count(*) FROM entscheidungen WHERE zeit >= ? AND zeit < ? "
        "GROUP BY regel ORDER BY 2 DESC, 1", (von, bis))]
    return {
        "tage": werte, "gemessene_tage": len(gemessen), "raster": raster(abschnitte), "regeln": regeln,
        "kennzahlen": {
            "anwesend_s": summe,
            "je_tag_s": round(summe / len(gemessen)) if gemessen else None,
            "je_tag_vorher_s": round(summe_vorher / len(vorher)) if vorher else None,
            "aufenthalte": len(besuche),
            "aufenthalt_s": round(sum(b - v for v, b, _ in besuche) / len(besuche)) if besuche else None,
            "laengster_s": round(laengster[1] - laengster[0]) if laengster else None,
            "laengster_von": laengster[0] if laengster else None,
            "pause_s": round(sum(pausen) / len(pausen)) if pausen else None,
            "beginn_min": _mittlere_uhrzeit(beginn.values()), "ende_min": _mittlere_uhrzeit(ende.values()),
            "meldungen": sum(w["meldungen"] for w in werte)}}


def als_csv(speicher, was, von, bis):
    """Rohdaten als CSV mit Semikolon, wie es Tabellenprogramme mit deutscher Einstellung erwarten."""
    def zeit(t):
        return datetime.fromtimestamp(t).isoformat(" ", "seconds")
    aus = io.StringIO()
    w = csv.writer(aus, delimiter=";")
    if was == "anwesenheit":
        w.writerow(("von", "bis", "zustand", "dauer_s"))
        w.writerows((zeit(a["von"]), zeit(a["bis"]), a["zustand"], round(a["bis"] - a["von"]))
                    for a in speicher.anwesenheit(von, bis))
    else:
        w.writerow(("zeit", "aktion", "regel", "grund"))
        w.writerows((zeit(z["zeit"]), z["aktion"], z["regel"], z["grund"]) for z in speicher.db.execute(
            "SELECT * FROM entscheidungen WHERE zeit >= ? AND zeit < ? ORDER BY zeit", (von, bis)))
    return "\ufeff" + aus.getvalue()
