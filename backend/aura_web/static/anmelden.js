"use strict";
document.getElementById("anmelden").addEventListener("submit", async (e) => {
  e.preventDefault();
  const feld = document.getElementById("passwort"), meldung = document.getElementById("meldung");
  meldung.textContent = "";
  try {
    const r = await fetch("/api/anmelden", {
      method: "POST", headers: {"Content-Type": "application/json", "X-AURA": "1"},
      body: JSON.stringify({passwort: feld.value}),
    });
    if (r.ok) return location.reload();
    meldung.textContent = (await r.json()).fehler;
  } catch {
    meldung.textContent = "AURA ist nicht erreichbar.";
  }
  feld.select();
});
