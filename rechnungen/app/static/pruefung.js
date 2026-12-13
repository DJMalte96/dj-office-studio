"use strict";
/* Seit 1.22: Prüfung im Hintergrund (Sicherung, Daten, Speicher) – Karte unter ⚙ Einstellungen → Sicherung,
   Hinweis auf der Startseite nur bei Problemen; Export für die Betriebsprüfung unter Finanzen → EÜR & Export. */

const groesseText = b => {
  if (b == null) return "?";
  for (const [e, f] of [["GB", 1024 ** 3], ["MB", 1024 ** 2], ["KB", 1024]])
    if (b >= f) return `${(b / f).toLocaleString("de-DE", { maximumFractionDigits: 1 })} ${e}`;
  return `${b} Byte`;
};
const prZeit = iso => iso ? `${fmtDate(iso.slice(0, 10))}, ${iso.slice(11, 16)} Uhr` : "noch nie";
const PR_QUELLE = { probe: "Probe-Sicherung", automatisch: "Tagessicherung", verschluesselt: "verschlüsselte Sicherung",
  download: "heruntergeladene Sicherung", passwort: "Prüfung mit Passwort" };

function prZiel(z) {
  if (!z || !z.tab) return "";
  return ` <a href="#" class="mehr" data-pr-tab="${esc(z.tab)}"${z.id ? ` data-pr-id="${z.id}"` : ""}>ansehen →</a>`;
}

function pruefungZeichnen(d) {
  const s = d.stand || {}, si = s.sicherung, da = s.daten, sp = d.speicher;
  const zeile = (ok, titel, text) => `<div class="pr-zeile ${ok === null ? "" : ok ? "ok" : "fehler"}"><span class="pr-sym">${ok === null ? "…" : ok ? "✓" : "⚠"}</span>
    <div><b>${titel}</b><br><span class="hint">${text}</span></div></div>`;
  $("#pruef-stand").innerHTML =
    zeile(si ? si.ok : null, "Sicherung", si ? `${esc(PR_QUELLE[si.quelle] || "Sicherung")} am ${prZeit(si.am)}: ${esc(si.text)}` : "Noch nicht geprüft – passiert von selbst nach der nächsten Sicherung bzw. spätestens in einer Woche.")
    + zeile(da ? da.ok : null, "Daten", da ? (da.ok ? `Zuletzt geprüft am ${prZeit(da.am)} – alles in Ordnung.` : `Am ${prZeit(da.am)}: ${da.anzahl} Problem${da.anzahl === 1 ? "" : "e"} gefunden.`) : "Noch nicht geprüft.")
    + (d.kette ? zeile(d.kette.anzahl ? d.kette.ok && !d.kette.extern : null, "Buchungsprotokoll", d.kette.anzahl
      ? `${d.kette.ok ? "Prüfsummenkette vollständig" : "Kette beschädigt – siehe unten"} · ${ZAHL_GANZ.format(d.kette.anzahl)} Einträge`
        + `${d.kette.extern ? ` · ${d.kette.extern} Änderung${d.kette.extern === 1 ? "" : "en"} von außerhalb der App` : ""}`
        + `<br>Stand: Eintrag ${d.kette.kopf.nr} vom ${prZeit(d.kette.kopf.zeit)} · Prüfsumme <code class="pr-hash">${esc(d.kette.kopf.hash.slice(0, 16))}…</code>`
        + ` · <a href="api/buchungsprotokoll.csv" class="mehr" download>Protokoll herunterladen (CSV)</a>`
      : "Noch keine Einträge – entsteht mit der ersten Rechnung oder Ausgabe.") : "")
    + zeile(sp ? !sp.knapp : null, "Speicher", sp ? `${groesseText(sp.frei)} frei${sp.gesamt ? ` von ${groesseText(sp.gesamt)}` : ""}${sp.knapp ? " – bitte Platz schaffen" : ""}` : "");
  const funde = da && !da.ok ? da.funde || [] : [];
  $("#pruef-funde").innerHTML = funde.length ? `<ul class="pr-funde">${funde.map(f => `<li${f.schwer ? ' class="schwer"' : ""}><b>${esc(f.bereich)}:</b> ${esc(f.text)}${prZiel(f.ziel)}</li>`).join("")}
    ${da.anzahl > funde.length ? `<li>… und ${da.anzahl - funde.length} weitere</li>` : ""}</ul>` : "";
  const max = Math.max(1, ...sp.teile.map(t => t.bytes));
  const auf = s.speicher?.aufgeraeumt;
  $("#pruef-speicher").innerHTML = `<div class="pr-speicher">${sp.teile.filter(t => t.bytes > 0).map(t => `<div class="pr-balken"><span>${esc(t.name)}</span>
      <span class="pr-bar"><i style="width:${Math.max(2, Math.round(t.bytes / max * 100))}%"></i></span><span class="num">${groesseText(t.bytes)}</span></div>`).join("")}</div>
    <p class="mini-hinweis">Zusammen ${groesseText(sp.summe)}.${auf ? ` Zuletzt aufgeräumt am ${prZeit(auf.am)}: ${auf.dateien} alte automatische Sicherung${auf.dateien === 1 ? "" : "en"} (${groesseText(auf.bytes)}).` : ""}</p>`;
  $("#pruef-pw").classList.toggle("hidden", !d.passwort);
}

async function pruefungLaden() {
  if (!$("#pruef-karte")) return;
  try { pruefungZeichnen(await api("pruefung")); } catch (e) { /* Karte bleibt leer */ }
}

function pruefungZeigen() {
  $("#einstellungen-btn").click();
  einstellungenThema("sicherung");
  pruefungLaden();
  setTimeout(() => $("#pruef-karte")?.scrollIntoView({ behavior: "smooth", block: "start" }), 300);
}

$("#pruef-karte")?.addEventListener("click", async e => {
  const z = e.target.closest("[data-pr-tab]");
  if (z) {
    e.preventDefault();
    const id = Number(z.dataset.prId);
    switch (z.dataset.prTab) {
      case "ausgaben": showTab("ausgaben"); if (id) setTimeout(() => oeffneBeleg(id), 300); return;
      case "unterlagen": return id ? oeffneUnterlage(id) : showTab("unterlagen");
      case "jahresabschluss": return showTab("euer");
      case "kunden": return showTab("kunden");
      default: return showTab(z.dataset.prTab);
    }
  }
  if (e.target.closest("#pruef-jetzt")) {
    const b = e.target.closest("#pruef-jetzt");
    b.disabled = true; b.textContent = "Prüft …";
    try { pruefungZeichnen(await api("pruefung/jetzt", { method: "POST" })); toast("Prüfung fertig"); }
    catch (err) { toast(err.message, true); }
    b.disabled = false; b.textContent = "Jetzt prüfen";
  }
  if (e.target.closest("#pruef-pw")) {
    $("#pruef-pw-zeile").classList.toggle("hidden");
    $("#pruef-pw-feld").focus();
  }
  if (e.target.closest("#pruef-pw-los")) {
    const b = e.target.closest("#pruef-pw-los");
    b.disabled = true;
    try {
      const d = await api("pruefung/passwort", { method: "POST", body: { passwort: $("#pruef-pw-feld").value } });
      pruefungZeichnen(d);
      toast(d.ok ? "Sicherung lässt sich mit dem Passwort öffnen ✓" : `Sicherung fehlerhaft: ${d.ergebnis}`, !d.ok);
      $("#pruef-pw-feld").value = "";
      $("#pruef-pw-zeile").classList.add("hidden");
    } catch (err) { toast(err.message, true); }
    b.disabled = false;
  }
});
$("#pruef-pw-feld")?.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); $("#pruef-pw-los").click(); } });
$("#einstellungen-btn").addEventListener("click", () => setTimeout(pruefungLaden, 50));
document.addEventListener("click", e => { if (e.target.closest('.eins-nav [data-thema="sicherung"]')) setTimeout(pruefungLaden, 50); });

// ---------- Export für die Betriebsprüfung (Finanzen → EÜR & Export) ----------
$("#euer-bp")?.addEventListener("click", () => {
  ladeHerunter(`api/export/betriebspruefung?jahr=${ue.jahr}`);
  toast(`Export für die Betriebsprüfung ${ue.jahr} wird erstellt …`);
});

window.pruefungZeigen = pruefungZeigen;
window.pruefungLaden = pruefungLaden;
