/* Seit 1.23: Nachweise bei den Ausgaben – Bewirtung (Anlass, Personen, Blatt zum Unterschreiben), Geschenke (Empfänger,
   50-€-Grenze je Jahr) und der Änderungsverlauf je Ausgabe (gleicher Dialog wie bei den Rechnungen). */

const nw = { timer: null, frage: 0 };

function nachweiseFeld() {
  const f = $("#beleg-form"), k = f.elements.kategorie.value;
  $("#bewirtung-felder").hidden = k !== "bewirtung";
  $("#geschenk-felder").hidden = k !== "geschenke";
  $("#bewirtung-blatt").hidden = !(fin.aktuell && fin.aktuell.kategorie === "bewirtung");
  if (k === "geschenke") geschenkStand();
}
$("#beleg-form").elements.kategorie.addEventListener("change", nachweiseFeld);

/* Wie viel ging dieses Jahr schon an den Empfänger? – Hinweis, bevor gespeichert ist */
async function geschenkStand() {
  const f = $("#beleg-form"), el = $("#geschenk-stand"), name = f.elements.geschenk_empfaenger.value.trim();
  const jahr = (f.elements.bezahlt_am.value || f.elements.belegdatum.value || today()).slice(0, 4);
  const nr = ++nw.frage;
  let d;
  try {
    d = await api(`geschenke?jahr=${encodeURIComponent(jahr)}&empfaenger=${encodeURIComponent(name)}${fin.aktuell ? `&ohne=${fin.aktuell.id}` : ""}`);
  } catch (_) { return; }
  if (nr !== nw.frage) return;
  $("#geschenk-namen").innerHTML = d.namen.map(n => `<option value="${esc(n)}">`).join("");
  const brutto = Number(String(f.elements.betrag.value).replace(/\./g, "").replace(",", ".")) || 0;
  const satz = Number(f.elements.ust_satz.value) || 0;
  const dieses = d.netto ? brutto / (1 + satz / 100) : brutto;
  const zusammen = (d.bisher?.summe || 0) + dieses;
  const art = d.netto ? " netto" : "";
  if (!name) {
    el.textContent = `Bis ${euroCent(d.grenze)}${art} je Empfänger und Jahr zählen Geschenke als Ausgabe – darüber gar nicht. Bitte den Empfänger eintragen.`;
    el.classList.remove("warn-text");
    return;
  }
  const vorher = d.bisher?.anzahl ? `An ${name} gingen ${jahr} schon ${euroCent(d.bisher.summe)}${art} (${d.bisher.anzahl === 1 ? "1 Geschenk" : `${d.bisher.anzahl} Geschenke`}). ` : "";
  el.textContent = zusammen > d.grenze + 0.004
    ? `${vorher}Mit diesem sind es ${euroCent(zusammen)} – über ${euroCent(d.grenze)}, dann zählt nichts davon als Ausgabe.`
    : `${vorher}Zusammen ${euroCent(zusammen)}${art} von ${euroCent(d.grenze)} im Jahr – zählt als Ausgabe.`;
  el.classList.toggle("warn-text", zusammen > d.grenze + 0.004);
}
for (const k of ["geschenk_empfaenger", "betrag", "ust_satz", "belegdatum", "bezahlt_am"]) {
  $("#beleg-form").elements[k].addEventListener("input", () => {
    if ($("#geschenk-felder").hidden) return;
    clearTimeout(nw.timer);
    nw.timer = setTimeout(geschenkStand, 250);
  });
}

$("#bewirtung-blatt").addEventListener("click", e => {
  e.preventDefault();
  if (fin.aktuell) zeigePdf(`api/ausgaben/${fin.aktuell.id}/bewirtung.pdf`);
});

// ---------- Änderungsverlauf je Ausgabe ----------

Object.assign(VERLAUF_ZEICHEN, { uebernommen: "✓", papierkorb: ICON_MUELL, wieder: "↺", geloescht: "✕", beleg: ICON_KLAMMER });

async function zeigeAusgabeVerlauf(a) {
  let liste;
  try { liste = await api(`ausgaben/${a.id}/verlauf`); } catch (err) { return toast(err.message, true); }
  $("#verlauf-titel").textContent = `Verlauf – ${a.lieferant || a.beleg_name || "Ausgabe"}`;
  $("#verlauf-info").textContent = [a.belegdatum ? fmtDate(a.belegdatum) : "", a.betrag != null ? euroCent(a.betrag) : ""].filter(Boolean).join(" · ");
  $("#verlauf-liste").innerHTML = liste.map(e => `<li class="vl-${esc(e.art)}${e.nachtraeglich ? " vl-nach" : ""}">
      <span class="vl-punkt" aria-hidden="true">${VERLAUF_ZEICHEN[e.art] || "•"}</span>
      <div><small>${esc(verlaufZeit(e.zeitpunkt))}${e.nachtraeglich ? ` <span class="vl-marke">nachträglich ermittelt</span>` : ""}</small>
        <b>${esc(e.text)}</b>
        ${e.details.length > 1 || (e.details.length === 1 && e.details[0] !== e.text) ? `<ul>${e.details.map(d => `<li>${esc(d)}</li>`).join("")}</ul>` : ""}</div>
    </li>`).join("") || `<li class="hint">Noch keine Einträge.</li>`;
  $("#verlauf-nach").textContent = "Seit Version 1.23 schreibt die App jede Änderung an Ausgaben mit. Für ältere Ausgaben steht hier nur, "
    + "wann sie angelegt wurden.";
  $("#verlauf-nach").hidden = !liste.some(e => e.nachtraeglich);
  $("#verlauf-dialog").showModal();
}
$("#beleg-verlauf").addEventListener("click", () => { if (fin.aktuell) zeigeAusgabeVerlauf(fin.aktuell); });
