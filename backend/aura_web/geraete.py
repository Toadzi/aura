"""Augen, Licht, Kamera und Motoren für das Webinterface.

Display und ESP werden nur geöffnet, solange sie jemand braucht. Motoren laufen nur nach
einer Freigabe (docs/FAHRGRENZEN.md). Sie gehört zu einer offenen Seite: Meldet die sich
nicht mehr, wird sofort gesperrt. halt() wirkt ohne Warten, auch mitten in der Startfahrt.
"""
from __future__ import annotations

import contextlib
import hmac
import io
import secrets
import threading
import time

from backend.aura_ausdruck.ausdruck import GESTEN
from backend.aura_ausdruck.bewegung import GRENZE_GRAD
from backend.aura_display.augen import EMOTIONEN
from backend.aura_display.licht import STUFE

KAMERA_S = 600         # danach geht die Kamera von selbst aus
SUCHE_S = 60           # Grenze für „Zur Person drehen“
HINWEIS_S = 10
REAKTION_S = 4         # so lange antwortet AURA auf eine erkannte Geste
LEBT_S = 5             # so lange darf das Lebenszeichen der Seite ausbleiben
MOTOR_S = 900          # so lange bleiben die Motoren an, wenn nichts anderes eingestellt ist
ACHSEN = ("PAN", "TILT")
# Augen und Licht zu jeder Geste
GESTENGESICHT = {"ja": "freude", "nein": "skeptisch", "umschauen": "neugierig",
                 "verbeugen": "zwinkern", "nachdenken": "nachdenklich"}
# Antwort auf erkannte Gesten der Person: Augen und Licht, dazu eine Geste bei freien Motoren.
# Keine schwenkt den Rumpf, damit die Kamera ruhig bleibt („verbeugen“ beginnt in der Mitte).
# None: nur Augen und Licht.
REAKTIONEN = {"winken": ("freude", "ja"), "hand_heben": ("aufmerksam", "ja"),
              "beide_haende": ("ueberrascht", "verbeugen"),
              "daumen_hoch": ("freude", "ja"), "daumen_runter": ("traurig", "verbeugen"),
              "victory": ("zwinkern", "ja"), "zeigefinger": ("neugierig", None), "ok": ("verliebt", "ja")}
# Blinksignal beider LED-Streifen, je Geste eine eigene kräftige Farbe
SIGNALE = {"winken": (1.0, 0.6, 0.0), "hand_heben": (1.0, 1.0, 1.0), "beide_haende": (1.0, 0.25, 0.0),
           "daumen_hoch": (0.0, 1.0, 0.0), "daumen_runter": (1.0, 0.0, 0.0), "victory": (0.7, 0.0, 1.0),
           "zeigefinger": (0.0, 0.0, 1.0), "ok": (0.0, 1.0, 0.8)}


class GeraeteFehler(RuntimeError):
    pass


@contextlib.contextmanager
def oeffne_ausdruck():
    """Ausdruck zunächst ohne Achsen, Motoren kommen erst mit motoren_an() dazu."""
    from backend.aura_ausdruck.ausdruck import Ausdruck
    from backend.aura_control.serial_link import AuraLink
    from backend.aura_display.anzeige import Anzeige
    from kombitest import find_esp
    with AuraLink(find_esp()) as link, Anzeige() as anzeige, Ausdruck(link, anzeige, ()) as aura:
        yield aura


def _netz(gesten=False):
    if gesten:
        from backend.aura_vision.pose import Pose
        return Pose()
    from backend.aura_vision.hailo import Hailo
    return Hailo()


def _kamera(aura, netz, zeige_bild):
    from backend.aura_vision.aufmerksam import kamera_an
    return kamera_an(aura, netz, zeige_bild=zeige_bild)


def als_jpeg(bild):
    """Kamerabild ohne den grauen Rand des Modellbilds, nur im Arbeitsspeicher."""
    from PIL import Image

    from backend.aura_vision.kamera import BREITE, HOEHE, SEITE
    h = SEITE * HOEHE // BREITE
    rand = (SEITE - h) // 2
    puffer = io.BytesIO()
    Image.fromarray(bild[rand:rand + h]).save(puffer, "JPEG", quality=75)
    return puffer.getvalue()


def _zur_person(aura, kamera, melde):
    from backend.aura_vision.aufmerksam import mache_aufmerksam
    from backend.aura_vision.drehtest import lade_messung
    messung = lade_messung()
    if messung is None:
        raise GeraeteFehler("Keine passende Kameramessung (drehtest messen).")
    return mache_aufmerksam(aura, kamera, messung, melde)


class Freigabe:
    """Eine Motorfreigabe vom Einschalten bis zur Sperre."""

    def __init__(self, dauer_s):
        self.kennung = secrets.token_urlsafe(16)
        self.lebt = time.monotonic()
        self.bis = self.lebt + dauer_s
        self.ende, self.fertig = threading.Event(), threading.Event()
        self.sofort, self.grund = False, ""
        self._sperre = threading.Lock()

    def beende(self, grund, sofort):
        """Der erste Grund gilt. Ein sofortiges Ende geht einem ruhigen vor."""
        with self._sperre:
            if not self.ende.is_set() or sofort and not self.sofort:
                self.grund, self.sofort = grund, sofort
                self.ende.set()


class Geraete:
    def __init__(self, oeffne=oeffne_ausdruck, netz=_netz, kamera=_kamera, zur_person=_zur_person,
                 notiere=lambda *a: None, kamera_s=KAMERA_S, hinweis_s=HINWEIS_S,
                 lebt_s=LEBT_S):
        self._oeffne, self._netz, self._kamera, self._zur_person = oeffne, netz, kamera, zur_person
        self._notiere, self._kamera_s, self._hinweis_s = notiere, kamera_s, hinweis_s
        self._lebt_s = lebt_s
        self._sperre = threading.RLock()           # Öffnen, Schließen, Umschalten: kann Sekunden dauern
        self._kontext = self._aura = None
        self._gruende = set()
        self._emotion = self._gezeigt = None
        self._farben, self._stufe = {}, STUFE
        self._ende = threading.Event()
        self._kamera_faden = self._hinweis_faden = self._motor_faden = None
        self._kamera_stopp = threading.Event()
        self._freigabe = None
        self._ziele = {}                           # von Hand gewählte Winkel
        self._bild_an, self._bild = False, None    # Bild nur vorhalten, solange es jemand eingeschaltet hat
        self._reaktion, self._reaktion_bis = None, 0.0
        self._person = False                       # die Suche fährt gerade selbst
        self._bild_sperre = threading.Lock()
        self._status_sperre = threading.Lock()     # nur für die Anzeige, nie lange gehalten
        self._status = {"display": False, "emotion": None, "auswahl": None, "fehler": None,
                        "licht": {"unten": None, "oben": None, "stufe": STUFE},
                        "kamera": {"zustand": "aus", "bis": None, "personen": [], "rate": 0.0, "suche": False,
                                   "gesten": False, "geste": None, "bild": False},
                        "motoren": {"zustand": "aus", "pan": None, "tilt": None, "grund": "", "rest_s": None}}

    def _setze(self, bereich=None, **werte):
        with self._status_sperre:
            if bereich:
                werte = {bereich: {**self._status[bereich], **werte}}
            self._status = {**self._status, **werte}

    def status(self):
        """Wartet nie auf Geräte, gilt also auch während der Startfahrt."""
        with self._status_sperre:
            return self._status

    # Display und Licht

    def _aktualisiere(self, achsen=()):
        """achsen: Diese Emotion darf den Körper bewegen, falls die Motoren frei sind."""
        try:
            if not self._gruende:
                self._schliesse()
                return
            if self._aura is None:
                kontext = self._oeffne()
                try:
                    aura = kontext.__enter__()
                except (Exception, SystemExit) as fehler:      # find_esp beendet mit SystemExit
                    text = f"Display oder ESP nicht erreichbar: {fehler}"
                    self._setze(fehler=text)
                    raise GeraeteFehler(text) from None
                self._kontext, self._aura, self._gezeigt = kontext, aura, None
                self._setze(fehler=None)
                aura.licht(self._farben, self._stufe)
            soll = ("hinweis" if "hinweis" in self._gruende
                    else self._reaktion if self._reaktion
                    else self._emotion if "nutzer" in self._gruende
                    else "aufmerksam" if "kamera" in self._gruende else "neutral")
            if achsen:
                self._ziele = {}
            if soll != self._gezeigt or achsen:
                self._aura.zeige(soll, achsen=achsen)
                self._gezeigt = soll
        finally:
            self._setze(display=self._aura is not None, emotion=self._gezeigt,
                        auswahl=self._emotion if "nutzer" in self._gruende else None)

    def _schliesse(self):
        kontext, self._kontext, self._aura, self._gezeigt = self._kontext, None, None, None
        if kontext:
            try:
                kontext.__exit__(None, None, None)
            except Exception as fehler:
                self._setze(fehler=f"Display oder ESP beim Schließen gestört: {fehler}")

    def _halte(self, grund, achsen=()):
        with self._sperre:
            if self._ende.is_set():
                raise GeraeteFehler("Das Webinterface wird beendet.")
            neu = grund not in self._gruende
            self._gruende.add(grund)
            try:
                self._aktualisiere(achsen)
            except BaseException:
                if neu:
                    self._gruende.discard(grund)
                raise
            return self._aura

    def _lasse(self, grund):
        with self._sperre:
            self._gruende.discard(grund)
            self._aktualisiere()

    def _fahrbereit(self):
        f = self._freigabe
        return bool(f and not f.ende.is_set() and not self._person
                    and self._status["motoren"]["zustand"] == "frei")

    def gesicht(self, emotion, kennung=None):
        """Emotion zeigen, None gibt das Display frei. Mit gültiger Freigabe bewegt sich der Körper mit."""
        if kennung is not None:
            self._verlange(kennung)
        with self._sperre:
            if emotion is None:
                self._lasse("nutzer")
                return
            EMOTIONEN[emotion]
            vorher, self._emotion = self._emotion, emotion
            try:
                self._halte("nutzer", ACHSEN if kennung is not None and self._fahrbereit() else ())
            except BaseException:
                self._emotion = vorher
                raise

    def licht(self, unten, oben, stufe):
        """Feste Farben (Kanäle 0 bis 1) oder None für „folgt der Emotion“."""
        with self._sperre:
            self._farben = {ring: f for ring, f in (("LOWER", unten), ("UPPER", oben)) if f is not None}
            self._stufe = stufe
            if self._farben:
                self._halte("licht").licht(self._farben, stufe)
            else:
                if self._aura:
                    self._aura.licht({}, stufe)
                self._lasse("licht")
            self._setze("licht", unten=unten, oben=oben, stufe=stufe)

    def hinweis(self):
        """Reaktion der Context Engine: kurz „hinweis“, mit Nicken nur bei freigegebenen Motoren."""
        def lauf():
            try:
                with self._sperre:
                    achsen = ACHSEN if self._fahrbereit() else ()
                    self._halte("hinweis", achsen)
            except GeraeteFehler as fehler:
                self._notiere("engine", "hinweis_fehler", str(fehler))
                return
            self._notiere("engine", "hinweis", "Augen, Licht und Nicken" if achsen
                          else "Augen und Licht, keine Bewegung")
            self._ende.wait(self._hinweis_s)
            self._lasse("hinweis")

        with self._sperre:
            if not self._hinweis_faden or not self._hinweis_faden.is_alive():
                self._hinweis_faden = threading.Thread(target=lauf, daemon=True)
                self._hinweis_faden.start()

    # Motoren

    def motoren_frei(self, dauer_s=MOTOR_S):
        """Startet die Freigabe und gibt die Kennung für Fahrbefehle und Lebenszeichen zurück.

        Nach dauer_s fährt AURA zur Mitte, senkt den Kopf ab und sperrt. Nichts verlängert das.
        """
        with self._sperre:
            if self._motor_faden and self._motor_faden.is_alive():
                raise GeraeteFehler("Die Motoren sind schon freigegeben oder werden gerade gesperrt.")
            if self._ende.is_set():
                raise GeraeteFehler("Das Webinterface wird beendet.")
            f = self._freigabe = Freigabe(dauer_s)
            self._setze("motoren", zustand="startet", grund="", pan=None, tilt=None, rest_s=None)
            self._motor_faden = threading.Thread(target=self._motor_lauf, args=(f,), daemon=True)
            self._motor_faden.start()
            return f.kennung

    def _motor_lauf(self, f):
        aura = None
        try:
            aura = self._halte("motoren")
            aura.entsperre()
            threading.Thread(target=self._wache, args=(f, aura), daemon=True).start()
            # Ein Stopp vor entsperre() steht in f.ende, ein späterer hält die Verbindung gesperrt.
            if not f.ende.is_set():
                self._notiere("web", "motoren_an", "Startfahrt des Kopfs")
                self._ziele = {}
                aura.motoren_an(ACHSEN)
                self._setze("motoren", zustand="frei")
            f.ende.wait()
        except Exception as fehler:
            f.beende(f"Fehler: {fehler}", True)
        finally:
            self._setze("motoren", zustand="sperrt", rest_s=None)
            try:
                if aura:
                    aura.motoren_aus(f.sofort)
            except Exception as fehler:
                f.beende(f"Fehler beim Absenken: {fehler}", True)
            f.fertig.set()
            self._setze("motoren", zustand="aus", grund=f.grund, pan=None, tilt=None)
            self._notiere("web", "motoren_aus", f.grund)
            self._lasse("motoren")

    def _wache(self, f, aura):
        """Läuft ab der Startfahrt bis nach dem Absenken."""
        while not f.fertig.wait(0.2):
            jetzt = time.monotonic()
            try:
                if jetzt - f.lebt > self._lebt_s:
                    if not f.sofort:
                        f.beende("Die Seite meldet sich nicht mehr", True)
                        aura.halt()
                elif aura.motorfehler and not f.ende.is_set():
                    f.beende(f"Motoren gestört: {aura.motorfehler}", True)
                if jetzt > f.bis:
                    f.beende("Eingestellte Zeit abgelaufen", False)
                self._setze("motoren", pan=round(aura.stellung("PAN"), 1), tilt=round(aura.stellung("TILT"), 1),
                            rest_s=round(max(0, f.bis - jetzt)))
            except Exception as fehler:      # Verbindung weg: Der ESP sperrt ohne PING nach 1,2 s selbst
                f.beende(f"Verbindung zum ESP gestört: {fehler}", True)

    def motoren_stopp(self):
        """Sofort sperren. Wartet auf keine andere Bedienung, der Kopf sinkt danach ab."""
        f, aura = self._freigabe, self._aura
        if f:
            f.beende("STOPP gedrückt", True)
        if aura:
            aura.halt()

    def motoren_sperren(self, grund="von Hand"):
        """Ruhig beenden: zur Mitte fahren, Kopf absenken, sperren."""
        if self._freigabe:
            self._freigabe.beende(grund, False)

    def uebernehmen(self):
        """Laufende Freigabe an eine andere Seite geben. Bewegt nichts und verlängert die Zeit nicht.

        Die alte Kennung gilt sofort nicht mehr, das Lebenszeichen muss ab jetzt von der neuen Seite kommen.
        """
        with self._sperre:
            f = self._freigabe
            if not f or f.ende.is_set():
                raise GeraeteFehler("Die Motoren sind nicht an oder werden gerade gesperrt.")
            f.kennung = secrets.token_urlsafe(16)
            f.lebt = time.monotonic()
            self._notiere("web", "motoren_uebernommen", "")
            return f.kennung

    def lebt(self, kennung):
        """Lebenszeichen der Seite, die gerade steuert. False, wenn die Freigabe vorbei ist."""
        f = self._freigabe
        if not f or f.fertig.is_set() or not hmac.compare_digest(f.kennung, kennung):
            return False
        f.lebt = time.monotonic()
        return True

    def _verlange(self, kennung):
        f = self._freigabe
        if not f or not hmac.compare_digest(f.kennung, kennung):
            raise GeraeteFehler("Die Motoren sind nicht von dieser Seite freigegeben.")
        if self._person:
            raise GeraeteFehler("AURA sucht gerade die Person.")
        aura = self._aura
        if not aura or not self._fahrbereit():
            raise GeraeteFehler("Die Motoren sind noch nicht bereit oder schon gesperrt.")
        return aura

    def bewege(self, kennung, ziele):
        """Ziele in Grad ab Mitte, etwa {"PAN": 10}.

        Eine neue Folge löst die wartende ab. Deshalb werden alle seit der letzten Geste
        oder Emotion gewählten Ziele zusammen geschickt, sonst ginge die andere Achse verloren.
        """
        if not ziele or any(abs(grad) > GRENZE_GRAD[achse] for achse, grad in ziele.items()):
            raise ValueError("Ziel fehlt oder liegt außerhalb des erlaubten Bereichs.")
        with self._sperre:
            aura = self._verlange(kennung)
            self._ziele = {**self._ziele, **ziele}
            aura.stelle(self._ziele)

    def geste(self, kennung, name):
        """Geste mit passenden Augen und Licht."""
        with self._sperre:
            aura = self._verlange(kennung)
            self._emotion = GESTENGESICHT[name]
            self._halte("nutzer")
            self._ziele = {}
            aura.geste(name)

    # Kamera

    def kamera_start(self, kennung=None, gesten=False):
        """Mit Kennung dreht sich AURA zur gefundenen Person und nickt. gesten: Arm- und Fingerzeichen erkennen."""
        if kennung is not None:
            self._verlange(kennung)
        with self._sperre:
            if self._kamera_faden and self._kamera_faden.is_alive():
                raise GeraeteFehler("Die Kamera läuft schon oder wird gerade beendet.")
            self._kamera_stopp.clear()
            self._person = kennung is not None
            self._ziele = {}
            self._setze("kamera", zustand="startet", bis=None, personen=[], rate=0.0, suche=self._person,
                        gesten=gesten and not self._person, geste=None)
            self._kamera_faden = threading.Thread(target=self._kamera_lauf, args=(self._person, gesten), daemon=True)
            self._kamera_faden.start()

    def kamera_stopp(self):
        self._kamera_stopp.set()

    def kamera_bild_an(self, an):
        """Live-Bild für das Webinterface. Gilt nur, bis die Kamera ausgeht."""
        with self._bild_sperre:
            if an and self._status["kamera"]["zustand"] != "an":
                raise GeraeteFehler("Die Kamera ist aus.")
            self._bild_an, self._bild = an, None
            self._setze("kamera", bild=an)

    def kamera_bild(self):
        """Neuestes Bild als JPEG oder None, wenn das Live-Bild aus ist oder noch keins da ist."""
        with self._bild_sperre:
            bild = self._bild
        return None if bild is None else als_jpeg(bild)

    def _nimm_bild(self, bild):
        with self._bild_sperre:
            if self._bild_an:
                self._bild = bild

    def _reagiere(self, geste):
        """Auf eine erkannte Geste antworten. Bewegung nur während einer Motorfreigabe."""
        emotion, bewegung = REAKTIONEN[geste]
        with self._sperre:
            self._reaktion, self._reaktion_bis = emotion, time.monotonic() + REAKTION_S
            self._aktualisiere()
            self._aura.signal(SIGNALE[geste], REAKTION_S)
            # Eine laufende Fahrt des Nutzers nicht unterbrechen.
            if bewegung and self._fahrbereit() and not self._aura.bewegt:
                self._ziele = {}
                self._aura.geste(bewegung)
        self._setze("kamera", geste={"name": geste, "zeit": time.time()})
        self._notiere("kamera", "geste_erkannt", geste)

    def _reaktion_ende(self):
        if self._reaktion and time.monotonic() >= self._reaktion_bis:
            with self._sperre:
                self._reaktion = None
                self._aktualisiere()

    @contextlib.contextmanager
    def _mit_rahmen(self, aura, netz):
        """Kamera mit Zeitgrenze. Bilder gehen nur bei eingeschaltetem Live-Bild nach außen."""
        with self._kamera(aura, netz, self._nimm_bild) as sehen:
            grenze = min(self._kamera_s, SUCHE_S) if self._person else self._kamera_s
            self._notiere("web", "kamera_an", f"höchstens {grenze:.0f} s")
            start, bilder = time.monotonic(), 0
            self._setze("kamera", zustand="an", bis=time.time() + grenze)

            def schaue():
                nonlocal bilder
                if self._kamera_stopp.is_set():
                    raise GeraeteFehler("vom Nutzer beendet")
                if time.monotonic() - start >= grenze:
                    raise GeraeteFehler("Zeit abgelaufen")
                gefunden, t = sehen()
                bilder += 1
                self._setze("kamera", rate=bilder / max(0.1, time.monotonic() - start), personen=[
                    {k: round(getattr(p, k), 3) for k in ("sicherheit", "x1", "y1", "x2", "y2")}
                    for p in gefunden])
                return gefunden, t
            try:
                yield schaue
            finally:
                self._bild_aus()
                self._setze("kamera", bis=None, personen=[], rate=0.0)
        self._setze("kamera", zustand="aus")

    def _bild_aus(self):
        with self._bild_sperre:
            self._bild_an, self._bild = False, None
            self._setze("kamera", zustand="endet", bild=False)

    def _kamera_lauf(self, person, gesten):
        aura, grund = None, ""
        try:
            aura = self._halte("kamera")
            with self._netz(gesten and not person) as netz:
                if person:
                    zeilen = []
                    da = self._zur_person(aura, lambda: self._mit_rahmen(aura, netz), zeilen.append)
                    grund = "Person gefunden" if da else "niemand gefunden"
                else:
                    with self._mit_rahmen(aura, netz) as schaue:
                        erkenner = None
                        if gesten:
                            from backend.aura_vision.gesten import Gestenerkenner
                            erkenner = Gestenerkenner()
                        while True:
                            _, t = schaue()
                            geste = erkenner and erkenner.bild(netz.koerper, t, netz.zeichen)
                            if geste:
                                self._reagiere(geste)
                            self._reaktion_ende()
        except GeraeteFehler as ende:
            grund = str(ende)
        except Exception as fehler:
            grund = f"Fehler: {fehler}"
            if not (person and self._freigabe and self._freigabe.sofort):   # STOPP ist keine Störung
                self._setze(fehler=f"Kamera: {fehler}")
        finally:
            self._person = False
            with self._sperre:
                self._reaktion = None
                if person:
                    self._gezeigt = None                      # der Ablauf hat selbst Emotionen gezeigt
                    if aura is self._aura and self._fahrbereit():
                        aura.zeige("neutral")                 # auch nach einem Abbruch zur Mitte
                self._lasse("kamera")
            self._setze("kamera", zustand="aus", bis=None, personen=[], rate=0.0, suche=False, gesten=False)
            self._notiere("web", "person" if person else "kamera_aus", grund)

    # Aufsicht

    def pruefe(self):
        """Regelmäßig aufrufen: Bei einem Fehler von Display oder ESP alles freigeben.

        Wird gerade geöffnet oder geschlossen, prüft erst der nächste Aufruf.
        """
        if not self._sperre.acquire(blocking=False):
            return
        try:
            aura = self._aura
            if aura is None or not aura.fehler or aura.motorfehler:   # Motorfehler behandelt _wache
                return
            fehler = f"Display oder ESP gestört: {aura.fehler}"
            self._kamera_stopp.set()
            if self._freigabe:
                self._freigabe.beende(fehler, True)
            try:
                aura.halt()                                # verhindert die Rückfahrt beim Schließen
            except Exception:
                pass                                       # Der ESP sperrt nach 1,2 s selbst.
            self._gruende.clear()
            self._aktualisiere()
            self._setze(fehler=fehler)
        finally:
            self._sperre.release()

    def schliesse(self):
        self._ende.set()
        self._kamera_stopp.set()
        if self._status["motoren"]["zustand"] != "aus":
            try:
                self.motoren_stopp()
            except Exception:
                pass
        for faden in (self._motor_faden, self._kamera_faden, self._hinweis_faden):
            if faden:
                faden.join(10)
        with self._sperre:
            self._gruende.clear()
            self._aktualisiere()


assert set(GESTENGESICHT) == set(GESTEN)
