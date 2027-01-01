"use strict";
const $ = (id) => document.getElementById(id);
const setze = (id, text) => { if ($(id).textContent !== text) $(id).textContent = text; };
function neu(art, text, klasse) {
  const e = document.createElement(art);
  if (text !== undefined) e.textContent = text;
  if (klasse) e.className = klasse;
  return e;
}

function symbol(name) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), u = document.createElementNS("http://www.w3.org/2000/svg", "use");
  s.setAttribute("class", "i"); s.setAttribute("aria-hidden", "true");
  u.setAttribute("href", "#i-" + name);
  s.append(u);
  return s;
}
function setzeSymbol(e, name) {
  const u = e.querySelector("use");
  if (u.getAttribute("href") !== "#i-" + name) u.setAttribute("href", "#i-" + name);
}

const REGELN = [
  ["pause", "AURA ist pausiert"], ["radar_unbekannt", "Radar liefert keine Daten"], ["niemand_da", "Niemand ist da"],
  ["ruhezeit", "Es ist Ruhezeit"], ["schon_gemeldet", "AURA hat sich schon gemeldet"], ["zu_kurz_da", "Person ist erst kurz da"],
  ["tageslimit", "Tageslimit ist erreicht"], ["abstand", "Letzte Meldung ist zu kurz her"], ["person_da", "Nichts spricht dagegen: melden"],
];
const SAETZE = {
  pause: "AURA macht Pause", radar_unbekannt: "AURA sieht gerade nichts", niemand_da: "Niemand ist da",
  ruhezeit: "AURA hält Ruhezeit", person_da: "AURA meldet sich",
};
const RADAR = {anwesend: "Jemand ist da", abwesend: "Niemand da", unbekannt: "Keine Daten"};
const AKTIONEN = {
  pause: "Pausiert", weiter: "Fortgesetzt", einstellungen: "Einstellungen geändert", gesicht: "Augen und Licht",
  geste_erkannt: "Geste erkannt", bild_an: "Kamerabild eingeblendet", bild_aus: "Kamerabild ausgeblendet",
  kamera_an: "Kamera an", kamera_aus: "Kamera aus", licht: "Licht", geste: "Geste", bewegt: "Bewegt",
  motoren_an: "Motoren an", motoren_aus: "Motoren aus", motoren_uebernommen: "Steuerung übernommen", motor_dauer: "Motoren automatisch aus nach", person: "Zur Person drehen", hinweis: "Hinweis gezeigt", hinweis_fehler: "Hinweis nicht möglich",
};
const UMLAUTE = {muede: "müde", ueberrascht: "überrascht", veraergert: "verärgert"};
const GESTENNAMEN = {ja: "Nicken (ja)", nein: "Kopfschütteln (nein)", umschauen: "Umschauen", verbeugen: "Verbeugen", nachdenken: "Nachdenken"};
const ERKANNT = {winken: "Winken", hand_heben: "Hand heben", beide_haende: "Beide Hände heben",
  daumen_hoch: "Daumen hoch", daumen_runter: "Daumen runter", victory: "Victory-Zeichen", zeigefinger: "Zeigefinger hoch", ok: "OK-Zeichen"};
const emotionsname = (n) => { const t = UMLAUTE[n] || n; return t[0].toUpperCase() + t.slice(1); };

const datum = (t) => new Date(t * 1000);
const uhr = (t, sek) => datum(t).toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit", ...(sek && {second: "2-digit"})});
const tagUhr = (t) => datum(t).toLocaleDateString("de-DE", {day: "2-digit", month: "2-digit"}) + " " + uhr(t, true);
const tagname = (iso) => new Date(iso + "T12:00").toLocaleDateString("de-DE", {weekday: "short", day: "numeric", month: "numeric"});
const isoTag = (d) => [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
function dauer(s) {
  s = Math.max(0, Math.round(s));
  if (s < 60) return `${s} s`;
  if (s < 3600) return `${Math.floor(s / 60)} min`;
  return `${Math.floor(s / 3600)} h ${Math.floor(s % 3600 / 60)} min`;
}

async function api(pfad, daten) {
  const r = await fetch("/api/" + pfad, daten === undefined ? {signal: AbortSignal.timeout(8000)} : {
    method: "POST", headers: {"Content-Type": "application/json", "X-AURA": "1"}, body: JSON.stringify(daten),
  });
  if (r.status === 401) { location.reload(); return new Promise(() => {}); }
  const antwort = await r.json();
  if (!r.ok) throw new Error(antwort.fehler);
  return antwort;
}

let bedienfehler = "", bedienfehlerBis = 0;
async function tue(pfad, daten, knopf) {
  if (knopf) knopf.disabled = true;
  try {
    await api(pfad, daten);
    bedienfehler = "";
    return true;
  } catch (f) {
    bedienfehler = f.message;
    bedienfehlerBis = Date.now() + 8000;
    return false;
  } finally {
    if (knopf) knopf.disabled = false;
    hole();
  }
}

// Statusleiste, auf jeder Seite sichtbar

const MOTOR = {aus: "Aus", startet: "Startet …", frei: "An", sperrt: "Geht aus …"};
const KURZ = {pause: "Pausiert", radar_unbekannt: "Ohne Radar", niemand_da: "Wartet", ruhezeit: "Ruhezeit", person_da: "Meldet sich"};
const NAMEN = {"s-aura": "AURA", "s-radar": "Radar", "s-augen": "Augen, Licht", "s-motoren": "Motoren", "s-kamera": "Kamera", "s-geste": "Letzte Geste"};
// Im Feld steht die Kurzform neben dem Symbol, der Hinweis beim Darüberfahren sagt es ausführlich.
function statusfeld(id, text, art = "", lang = text) {
  const feld = $(id).parentElement, titel = `${NAMEN[id]}: ${lang}`;
  setze(id, text);
  if (feld.dataset.art !== art) feld.dataset.art = art;
  if (feld.title !== titel) feld.title = titel;
}
function zeichneStatus(z, regel) {
  const g = z.geraete, k = g.kamera, m = g.motoren;
  statusfeld("s-aura", !z.laeuft ? "Dienst steht" : !regel ? "Startet" : KURZ[regel] || "Still", z.laeuft ? "" : "achtung", regel && z.laeuft ? SAETZE[regel] || "Hält sich zurück" : undefined);
  statusfeld("s-radar", {anwesend: "Jemand da", abwesend: "Niemand da"}[z.radar.zustand] || "Keine Daten", z.radar.zustand === "unbekannt" ? "achtung" : "");
  statusfeld("s-augen", !g.display ? "Aus" : emotionsname(g.emotion), "", g.display ? emotionsname(g.emotion) + (g.licht.unten || g.licht.oben ? ", eigene Lichtfarbe" : "") : undefined);
  statusfeld("s-motoren", m.zustand === "frei" && m.pan !== null ? `↔ ${grad(m.pan)} ↕ ${grad(m.tilt)}` : MOTOR[m.zustand],
    m.zustand === "aus" ? "" : "aktiv", m.zustand === "frei" && m.rest_s !== null ? `An, noch ${dauer(m.rest_s)}` : undefined);
  statusfeld("s-kamera", k.zustand === "an" ? dauer(k.bis - z.zeit) :
    {aus: "Aus", startet: "Startet …", endet: "Geht aus …"}[k.zustand], k.zustand === "aus" ? "" : "aktiv", k.zustand === "an" ? `An, noch ${dauer(k.bis - z.zeit)}` : undefined);
  setzeSymbol($("s-geste").parentElement, k.geste ? k.geste.name : "hand_heben");
  statusfeld("s-geste", k.geste ? uhr(k.geste.zeit) : "–", "", k.geste ? `${ERKANNT[k.geste.name]}, ${uhr(k.geste.zeit)}` : "keine");
}

// Übersicht

let zustand = null, letzteEntscheidung = null;

function zeichne(z) {
  const e = z.entscheidung, regel = z.pause ? "pause" : e && e.regel, r = z.radar, g = z.geraete, k = g.kamera;
  setze("satz", !regel ? "AURA startet" : SAETZE[regel] || "AURA hält sich zurück");
  setze("grund", z.pause ? "Sie meldet sich erst wieder, wenn du sie fortsetzt." : e ? e.grund : "Warte auf die ersten Radardaten.");
  setze("seit", e ? `Entschieden um ${uhr(e.zeit, true)} Uhr` : "");
  setze("pause-text", z.pause ? "Fortsetzen" : "Pausieren");
  setzeSymbol($("pause"), z.pause ? "weiter" : "pause");

  $("gesicht").hidden = !g.display;
  $("rund-aus").hidden = g.display;
  if (g.display && $("gesicht").dataset.name !== g.emotion) {
    $("gesicht").dataset.name = g.emotion;
    $("gesicht").src = `/gesicht/${g.emotion}.png`;
    $("gesicht").alt = `Display zeigt: ${emotionsname(g.emotion)}`;
  }

  setze("radar-wert", RADAR[r.zustand]);
  setze("radar-seit", r.fehler || (r.seit ? `seit ${dauer(z.zeit - r.seit)}` : ""));
  $("m-bewegt").value = r.ziel ? r.ziel.bewegt : 0;
  $("m-ruhig").value = r.ziel ? r.ziel.ruhig : 0;

  const s = z.einstellungen;
  setze("heute", String(z.heute));
  setze("limit", `von höchstens ${s.max_pro_tag}`);
  setze("letzte", z.letzte ? `Zuletzt ${tagUhr(z.letzte)}` : "Noch keine Meldung");
  const frei = z.letzte ? z.letzte + s.abstand_min * 60 : 0;
  setze("naechste", frei > z.zeit ? `Frühestens wieder um ${uhr(frei)} Uhr` : "");

  const an = k.zustand === "an";
  setze("kamera-wert", {an: "An", aus: "Aus", startet: "Startet …", endet: "Geht aus …"}[k.zustand]);
  setze("kamera-knopf", k.zustand === "aus" ? "Einschalten" : "Ausschalten");
  $("kamera").setAttribute("aria-pressed", String(k.zustand !== "aus"));
  setze("kamera-text", an ? `Noch ${dauer(k.bis - z.zeit)} an, ${Math.round(k.rate)} Auswertungen pro Sekunde` : k.zustand === "startet" ? "Die Kamera startet, das dauert ein paar Sekunden." : "Die Kamera ist aus.");
  zeichneBuehne(an, k.personen);
  $("kamera-bild").disabled = !an;
  $("kamera-bild").setAttribute("aria-pressed", String(k.bild));
  setze("kamera-bild-text", k.bild ? "Bild ausblenden" : "Bild zeigen");
  $("gesten-an").disabled = k.zustand !== "aus";
  setze("erkannt", k.geste && z.zeit - k.geste.zeit < 6 ? `Erkannt: ${ERKANNT[k.geste.name]}` : k.gesten && an ? "Achte auf Gesten …" : "");
  liveBild(k.bild);

  if (regel !== $("regeln").dataset.regel) {
    $("regeln").dataset.regel = regel;
    const pos = REGELN.findIndex(([n]) => n === regel);
    $("regeln").replaceChildren(...REGELN.map(([, text], i) => {
      const li = neu("li", undefined, i === pos ? "gilt" : pos < 0 || i > pos ? "offen" : "");
      li.append(neu("span", String(i + 1)), neu("span", text), neu("span", i === pos ? "entscheidet" : pos >= 0 && i < pos ? "nein" : ""));
      return li;
    }));
  }
  for (const b of $("emotionen").children) b.setAttribute("aria-pressed", String(b.dataset.name === g.auswahl));
  $("gesicht-aus").disabled = !g.auswahl;

  zeichneStatus(z, regel);
  zeichneMotoren(g, z.motor_min);
  zeichneLicht(g.licht);

  const meldung = Date.now() < bedienfehlerBis && bedienfehler || !z.laeuft && "Der Hintergrunddienst läuft nicht. Bitte AURA neu starten." || r.fehler || g.fehler;
  $("stoerung").hidden = !meldung;
  setze("stoerung", meldung || "");

  if (e && e.zeit !== letzteEntscheidung) {
    letzteEntscheidung = e.zeit;
    ladeKurz().catch(() => {});
  }
}

// Das nächste Bild erst holen, wenn das letzte da ist. So staut sich nichts.
let liveAn = false;
function liveBild(an) {
  if (an === liveAn) return;
  liveAn = an;
  $("live").hidden = !an;
  if (an) naechstesBild(); else $("live").removeAttribute("src");
}
function naechstesBild() {
  if (!liveAn) return;
  if (document.hidden || $("seite-steuerung").hidden) { setTimeout(naechstesBild, 500); return; }
  $("live").src = "/api/kamera/bild?n=" + Date.now();
}
$("live").onload = () => setTimeout(naechstesBild, 60);
$("live").onerror = () => setTimeout(naechstesBild, 400);
$("kamera-bild").onclick = (e) => tue("kamera/bild", {an: !zustand.geraete.kamera.bild}, e.currentTarget);

function zeichneBuehne(an, personen) {
  const b = $("buehne");
  b.classList.toggle("an", an);
  b.querySelectorAll("div").forEach((d) => d.remove());
  setze("buehne-text", !an ? "Kamera aus" : personen.length ? "" : "Niemand erkannt");
  for (const p of personen) {
    const d = neu("div", `Person ${Math.round(p.sicherheit * 100)} %`);
    d.style.left = p.x1 * 100 + "%"; d.style.top = p.y1 * 100 + "%";
    d.style.width = (p.x2 - p.x1) * 100 + "%"; d.style.height = (p.y2 - p.y1) * 100 + "%";
    b.append(d);
  }
}

async function ladeKurz() {
  $("kurz").replaceChildren(...(await api("verlauf")).slice(0, 6).map((v) => {
    const li = neu("li");
    li.append(neu("span", uhr(v.zeit, true)), neu("span", v.grund));
    return li;
  }));
}

// Motoren. Die Kennung gehört nur dieser Seite, ohne Lebenszeichen sperrt AURA nach 5 Sekunden.

let schaltet = false;
let kennung = sessionStorage.getItem("motorkennung");
const grad = (w) => (w > 0 ? "+" : "") + w.toLocaleString("de-DE", {maximumFractionDigits: 0}) + "°";
const mitKennung = (d) => kennung ? {...d, kennung} : d;

function merkeKennung(k) { kennung = k; sessionStorage.setItem("motorkennung", k); }
function vergissKennung() { kennung = null; sessionStorage.removeItem("motorkennung"); }

function zeichneMotoren(g, minuten) {
  const m = g.motoren, meine = !!kennung, frei = m.zustand === "frei" && meine, suche = g.kamera.suche;
  const aus = m.zustand === "aus";
  setze("motor-zustand", m.zustand === "frei" && m.rest_s !== null ? `An, noch ${dauer(m.rest_s)}` : MOTOR[m.zustand]);
  setze("motor-text", aus ? "Motoren einschalten" : "Motoren ausschalten");
  $("motor").setAttribute("aria-pressed", String(!aus));
  $("motor").disabled = schaltet || m.zustand === "sperrt";
  $("motor-hinweis").hidden = !aus;
  $("motor-dauer").disabled = !aus;
  if (document.activeElement !== $("motor-dauer")) $("motor-dauer").value = minuten;
  setze("motor-grund", aus && m.grund ? `Zuletzt ausgeschaltet: ${m.grund}.` : "");
  $("fahren").hidden = !frei;
  $("fremd").hidden = m.zustand === "aus" || meine;
  $("uebernehmen").disabled = schaltet || m.zustand === "sperrt";
  $("stopp").hidden = m.zustand === "aus";
  document.body.classList.toggle("mit-stopp", m.zustand !== "aus");
  for (const [id, wert] of [["pan", m.pan], ["tilt", m.tilt]]) {
    if (document.activeElement !== $(id) && wert !== null) $(id).value = wert;
    setze(id + "-wert", `${grad(Number($(id).value))}${wert !== null && Math.abs(wert - $(id).value) >= 1 ? `, jetzt ${grad(wert)}` : ""}`);
  }
  for (const b of [$("pan"), $("tilt"), $("mitte"), $("person"), ...$("gesten").children]) b.disabled = !frei || suche;
  $("person").disabled ||= g.kamera.zustand !== "aus";
  setze("gesten-hinweis", frei ? "Mit passenden Augen und Licht." : "Dafür zuerst die Motoren einschalten.");
}

async function lebenszeichen() {
  const k = kennung;
  if (k) {
    try { if (!(await api("motoren/lebt", {kennung: k})).frei && k === kennung) vergissKennung(); } catch { /* AURA sperrt von selbst */ }
  }
  setTimeout(lebenszeichen, 1000);
}

$("motor").onclick = async () => {
  schaltet = $("motor").disabled = true;
  try {
    if (zustand.geraete.motoren.zustand === "aus") {
      merkeKennung((await api("motoren", {an: true})).kennung);
    } else await api("motoren", {an: false});
  } catch (f) { melde(f); }
  schaltet = false;
  hole();
};
$("uebernehmen").onclick = async () => {
  schaltet = $("uebernehmen").disabled = true;
  try { merkeKennung((await api("motoren/uebernehmen", {})).kennung); } catch (f) { melde(f); }
  schaltet = false;
  hole();
};
$("motor-dauer").onchange = async () => { await tue("motoren/dauer", {minuten: Number($("motor-dauer").value)}); $("motor-dauer").blur(); };
async function stopp() {
  for (let i = 0; i < 3; i++) {
    try { await api("motoren/stopp", {}); return hole(); } catch (f) { melde(f); }
  }
}
$("stopp").onclick = stopp;
addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("stopp").hidden) { e.preventDefault(); stopp(); } });
$("person").onclick = () => tue("person", mitKennung({}));
$("mitte").onclick = () => tue("bewege", mitKennung({pan: 0, tilt: 0}));
for (const id of ["pan", "tilt"]) {
  $(id).oninput = () => setze(id + "-wert", grad(Number($(id).value)));
  $(id).onchange = async () => { await tue("bewege", mitKennung({[id]: Number($(id).value)})); $(id).blur(); };
}

// Licht

let lichtStand = "";
function zeichneLicht(l) {
  const stand = JSON.stringify(l);
  if (stand === lichtStand || $("lichtformular").contains(document.activeElement)) return;
  lichtStand = stand;
  for (const ring of ["oben", "unten"]) {
    $(ring + "-art").value = l[ring] ? "farbe" : "";
    if (l[ring]) $(ring).value = l[ring];
    $(ring).disabled = !l[ring];
  }
  $("stufe").value = l.stufe;
  setze("stufe-wert", `${l.stufe} von ${$("stufe").max}`);
}
$("stufe").oninput = () => setze("stufe-wert", `${$("stufe").value} von ${$("stufe").max}`);
$("lichtformular").onsubmit = (e) => e.preventDefault();
$("lichtformular").onchange = () => {
  const farbe = (ring) => { const an = $(ring + "-art").value; $(ring).disabled = !an; return an ? $(ring).value : null; };
  tue("licht", {oben: farbe("oben"), unten: farbe("unten"), stufe: Number($("stufe").value)});
};

let wecker = 0, laeuft = false;
async function hole() {
  if (laeuft) return;
  laeuft = true;
  clearTimeout(wecker);
  try {
    zustand = await api("zustand");
    zeichne(zustand);
    $("status").classList.remove("alt");
  } catch {
    $("stoerung").hidden = false;
    setze("stoerung", "AURA ist nicht erreichbar. Die Anzeige ist nicht mehr aktuell.");
    $("status").classList.add("alt");
    statusfeld("s-aura", "Keine Verbindung", "achtung");
  }
  laeuft = false;
  if (!document.hidden) wecker = setTimeout(hole, zustand && (zustand.geraete.kamera.zustand !== "aus" || zustand.geraete.motoren.zustand !== "aus") ? 300 : 1000);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) hole(); });

// Hinweise an den Diagrammen, mit Maus, Finger und Tastatur

function mitTipp(e, text) {
  const zeige = () => {
    const t = $("tipp"), r = e.getBoundingClientRect();
    t.textContent = text;
    t.hidden = false;
    t.style.left = Math.min(innerWidth - t.offsetWidth - 8, Math.max(8, r.left + r.width / 2 - t.offsetWidth / 2)) + "px";
    t.style.top = Math.max(8, r.top - t.offsetHeight - 8) + "px";
  };
  const weg = () => { $("tipp").hidden = true; };
  e.type = "button";
  e.setAttribute("aria-label", text);
  e.addEventListener("pointerenter", zeige); e.addEventListener("focus", zeige); e.addEventListener("click", zeige);
  e.addEventListener("pointerleave", weg); e.addEventListener("blur", weg);
  return e;
}
addEventListener("scroll", () => { $("tipp").hidden = true; }, {passive: true});

// Verlauf

async function ladeTag() {
  const wahl = $("datum").value;
  if (!wahl) return;
  const t = await api("tag?datum=" + wahl);
  if (wahl !== $("datum").value) return;            // inzwischen wurde ein anderer Tag gewählt
  $("tag-vor").disabled = wahl >= isoTag(new Date());
  const anteil = (x) => (x - t.von) / (t.bis - t.von) * 100 + "%";
  const teile = t.abschnitte.map((a) => {
    const b = mitTipp(neu("button", undefined, {anwesend: "da", abwesend: "weg"}[a.zustand] || "unbekannt"),
      `${RADAR[a.zustand]}\n${uhr(a.von)} bis ${uhr(a.bis)} (${dauer(a.bis - a.von)})`);
    b.style.left = anteil(a.von);
    b.style.width = `max(1px, ${(a.bis - a.von) / (t.bis - t.von) * 100}%)`;
    return b;
  });
  teile.push(...t.meldungen.map((m) => {
    const b = mitTipp(neu("button", undefined, "meldung"), `Meldung um ${uhr(m)}`);
    b.style.left = anteil(m);
    return b;
  }));
  $("zeitband").replaceChildren(...teile);
  $("stunden").replaceChildren(...[0, 1, 2, 3, 4].map((i) => neu("span", i === 4 ? "24:00" : uhr(t.von + i * (t.bis - t.von) / 4))));
  const da = t.abschnitte.filter((a) => a.zustand === "anwesend").reduce((s, a) => s + a.bis - a.von, 0);
  setze("tag-summe", t.abschnitte.length ? `${dauer(da)} jemand da, ${t.meldungen.length} ${t.meldungen.length === 1 ? "Meldung" : "Meldungen"}` : "Für diesen Tag gibt es keine Daten.");
  $("tag-tabelle").replaceChildren(...t.abschnitte.map((a) => zeile(uhr(a.von, true), uhr(a.bis, true), RADAR[a.zustand])));
}

function zeile(...werte) {
  const tr = neu("tr");
  tr.append(...werte.map((w) => neu("td", w)));
  return tr;
}

// Auswertung

const TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
const uhrMin = (m) => m === null ? "–" : `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;

function kachel(titel, wert, neben) {
  const k = neu("div", undefined, "karte");
  k.append(neu("h2", titel), neu("p", wert, "wert"));
  if (neben) k.append(neu("p", neben, "neben"));
  return k;
}

async function ladeAuswertung() {
  const n = $("zeitraum").value, a = await api("auswertung?tage=" + n), k = a.kennzahlen;
  if (n !== $("zeitraum").value) return;
  for (const was of ["anwesenheit", "entscheidungen"]) $("csv-" + was).href = `/api/export?was=${was}&tage=${n}`;
  $("keine-daten").hidden = a.gemessene_tage > 0;
  $("auswertung-inhalt").hidden = a.gemessene_tage === 0;
  const zeit = (s) => s === null ? "–" : dauer(s);
  const unterschied = k.je_tag_vorher_s === null || k.je_tag_s === null ? "" : k.je_tag_s === k.je_tag_vorher_s ? "wie im Zeitraum davor"
    : `${dauer(Math.abs(k.je_tag_s - k.je_tag_vorher_s))} ${k.je_tag_s > k.je_tag_vorher_s ? "mehr" : "weniger"} als im Zeitraum davor`;
  $("kennzahlen").replaceChildren(
    kachel("Anwesend je Tag", zeit(k.je_tag_s), unterschied || `Schnitt aus ${a.gemessene_tage} ${a.gemessene_tage === 1 ? "Tag" : "Tagen"} mit Messung`),
    kachel("Anwesend gesamt", zeit(k.anwesend_s), `${k.aufenthalte} ${k.aufenthalte === 1 ? "Aufenthalt" : "Aufenthalte"}`),
    kachel("Mittlerer Aufenthalt", zeit(k.aufenthalt_s)),
    kachel("Längster Aufenthalt", zeit(k.laengster_s), k.laengster_von === null ? "" : `ab ${tagUhr(k.laengster_von)}`),
    kachel("Mittlere Pause", zeit(k.pause_s), "zwischen zwei Aufenthalten"),
    kachel("Üblicher Tag", `${uhrMin(k.beginn_min)} bis ${uhrMin(k.ende_min)}`, "erste Ankunft, letztes Gehen"),
    kachel("Meldungen", String(k.meldungen)),
  );
  zeichneTage(a.tage);
  $("raster").replaceChildren(neu("span"), ...Array.from({length: 24}, (_, h) => neu("span", h % 3 ? "" : String(h))),
    ...a.raster.flatMap((zeilen, t) => [neu("span", TAGE[t]), ...zeilen.map((w, h) => {
      const b = mitTipp(neu("button", undefined, w === null ? "leer" : ""),
        `${TAGE[t]}, ${h} bis ${h + 1} Uhr\n${w === null ? "nicht gemessen" : Math.round(w * 100) + " % der Zeit jemand da"}`);
      if (w !== null) b.style.background = `color-mix(in oklab, var(--glut) ${w * 100}%, var(--leer))`;
      return b;
    })]));
  const hoechst = Math.max(1, ...a.regeln.map((x) => x.anzahl)), namen = Object.fromEntries(REGELN);
  $("regelbalken").replaceChildren(...a.regeln.map((x) => {
    const li = neu("li", undefined, x.regel === "person_da" ? "melden" : ""), i = neu("i");
    i.style.width = x.anzahl / hoechst * 100 + "%";
    li.append(neu("span", x.regel === "person_da" ? "AURA meldet sich" : namen[x.regel] || x.regel), i, neu("b", String(x.anzahl)));
    return li;
  }));
}
$("zeitraum").onchange = () => ladeAuswertung().catch(melde);

function zeichneTage(tage) {
  const hoechst = Math.max(3600, ...tage.map((t) => t.anwesend_s)), schritt = Math.ceil(tage.length / 15);
  $("tage").replaceChildren(...tage.map((t, i) => {
    const b = mitTipp(neu("button"), `${tagname(t.datum)}\n` + (t.gemessen ? `${dauer(t.anwesend_s)} anwesend, ${t.meldungen} Meldungen` : "keine Daten"));
    const saeule = neu("i");
    saeule.style.height = t.anwesend_s / hoechst * 140 + "px";
    if (t.anwesend_s && t.anwesend_s === hoechst) b.append(neu("b", (t.anwesend_s / 3600).toLocaleString("de-DE", {maximumFractionDigits: 1})));
    if (!t.gemessen) b.append(neu("span", "–", "ohne"));
    b.append(saeule, neu("span", i % schritt ? "\u00a0" : t.datum.slice(8) + ".", "tag"));
    b.addEventListener("click", () => { $("datum").value = t.datum; location.hash = "verlauf"; });
    return b;
  }));
  $("tage-tabelle").replaceChildren(...[...tage].reverse().map((t) => zeile(tagname(t.datum), t.gemessen ? dauer(t.anwesend_s) : "keine Daten", String(t.meldungen))));
}

let aeltester = null;
async function ladeEntscheidungen(weiter) {
  const f = $("filter").value, p = new URLSearchParams();
  if (f) p.set("aktion", f);
  if (weiter && aeltester) p.set("vor", aeltester);
  const liste = await api("verlauf?" + p);
  if (f !== $("filter").value) return;
  const zeilen = liste.map((v) => zeile(tagUhr(v.zeit), v.aktion === "aufmerksam" ? "Melden" : "Zurückhalten", v.grund));
  if (weiter) $("entscheidungen").append(...zeilen); else $("entscheidungen").replaceChildren(...zeilen);
  if (liste.length) aeltester = liste.at(-1).id;
  $("mehr").hidden = liste.length < 30;
}

async function ladeAktionen() {
  $("aktionen").replaceChildren(...(await api("aktionen")).map((a) => {
    let text = AKTIONEN[a.aktion] || a.aktion;
    if (a.aktion === "gesicht") text += a.details === "aus" ? " aus" : ": " + emotionsname(a.details);
    else if (a.aktion === "geste_erkannt") text += ": " + (ERKANNT[a.details] || a.details);
    else if (a.aktion === "geste") text += ": " + (GESTENNAMEN[a.details] || a.details);
    else if (a.details && a.aktion !== "einstellungen") text += ` (${a.details})`;
    return zeile(tagUhr(a.zeit), ({web: "Webinterface", kamera: "Kamera"})[a.quelle] || "AURA", text);
  }));
}

function melde(f) { bedienfehler = f.message; bedienfehlerBis = Date.now() + 8000; hole(); }
const ladeVerlauf = () => Promise.all([ladeTag(), ladeEntscheidungen(), ladeAktionen()]).catch(melde);

function verschiebe(tage) {
  const d = new Date($("datum").value + "T12:00");
  d.setDate(d.getDate() + tage);
  $("datum").value = isoTag(d);
  ladeTag().catch(melde);
}
$("tag-zurueck").onclick = () => verschiebe(-1);
$("tag-vor").onclick = () => verschiebe(1);
$("datum").onchange = () => ladeTag().catch(melde);
$("filter").onchange = () => ladeEntscheidungen().catch(melde);
$("mehr").onclick = () => ladeEntscheidungen(true).catch(melde);

// Bedienung

$("pause").onclick = (e) => tue("pause", {an: !zustand.pause}, e.currentTarget);
$("kamera").onclick = (e) => tue("kamera", zustand.geraete.kamera.zustand === "aus" ? {an: true, gesten: $("gesten-an").checked} : {an: false}, e.currentTarget);
$("gesicht-aus").onclick = (e) => tue("gesicht", {emotion: null}, e.target);
$("abmelden").onclick = async () => { try { await api("abmelden", {}); } finally { location.reload(); } };

function ruheFelder() { $("ruhe-von").disabled = $("ruhe-bis").disabled = !$("ruhe-an").checked; }
$("ruhe-an").onchange = ruheFelder;
function fuelleFormular() {
  const s = zustand.einstellungen;
  $("ruhe-an").checked = !!s.ruhe;
  [$("ruhe-von").value, $("ruhe-bis").value] = s.ruhe || ["22:00", "07:00"];
  $("verweilen").value = s.verweilen_s; $("abstand").value = s.abstand_min; $("max").value = s.max_pro_tag;
  $("reagieren").checked = s.reagieren; $("wiederholen").checked = s.wiederholen;
  setze("gespeichert", "");
  ruheFelder();
}
$("formular").onsubmit = async (e) => {
  e.preventDefault();
  const ok = await tue("einstellungen", {
    ruhe: $("ruhe-an").checked ? [$("ruhe-von").value, $("ruhe-bis").value] : null,
    verweilen_s: Number($("verweilen").value), abstand_min: Number($("abstand").value),
    max_pro_tag: Number($("max").value), wiederholen: $("wiederholen").checked, reagieren: $("reagieren").checked,
  }, e.submitter);
  setze("gespeichert", ok ? "Gespeichert, gilt ab sofort." : bedienfehler);
};
$("loeschen").onclick = () => { $("frage").returnValue = ""; $("frage").showModal(); };
$("frage").onclose = async () => {
  if ($("frage").returnValue === "ja" && await tue("verlauf_loeschen", {}, $("loeschen"))) letzteEntscheidung = null;
};

function seite() {
  const name = ["verlauf", "auswertung", "steuerung", "einstellungen"].find((n) => "#" + n === location.hash) || "uebersicht";
  for (const s of document.querySelectorAll(".seite")) s.hidden = s.id !== "seite-" + name;
  for (const a of document.querySelectorAll("nav a")) a.hash === "#" + name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  scrollTo(0, 0);
  if (name === "verlauf") ladeVerlauf();
  if (name === "auswertung") ladeAuswertung().catch(melde);
  if (name === "einstellungen" && zustand) fuelleFormular();
}
addEventListener("hashchange", seite);

(async () => {
  $("datum").value = $("datum").max = isoTag(new Date());
  try {
    const a = await api("angaben");
    setze("tage-aufbewahrung", String(a.aufbewahrung_tage));
    $("emotionen").replaceChildren(...a.emotionen.map((n) => {
      const b = neu("button"), bild = neu("img");
      b.dataset.name = n;
      bild.src = `/gesicht/${n}.png`; bild.alt = ""; bild.loading = "lazy";
      b.append(bild, neu("span", emotionsname(n)));
      b.onclick = () => tue("gesicht", zustand.geraete.motoren.zustand === "frei" ? mitKennung({emotion: n}) : {emotion: n}, b);
      return b;
    }));
    $("gesten").replaceChildren(...a.gesten.map((n) => {
      const b = neu("button");
      b.append(symbol(n), GESTENNAMEN[n] || emotionsname(n));
      b.onclick = () => tue("geste", mitKennung({name: n}));
      return b;
    }));
    [$("pan").min, $("pan").max, $("tilt").min, $("tilt").max] = [-a.grenzen.PAN, a.grenzen.PAN, -a.grenzen.TILT, a.grenzen.TILT];
    $("stufe").max = a.stufe_max;
    $("motor-dauer").replaceChildren(...a.motor_minuten.map((n) => { const o = neu("option", n < 60 ? `${n} min` : `${n / 60} h`); o.value = n; return o; }));
  } catch { /* hole() meldet die Störung */ }
  await hole();
  seite();
  lebenszeichen();
})();
