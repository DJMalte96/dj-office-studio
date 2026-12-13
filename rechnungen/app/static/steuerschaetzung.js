"use strict";
/* Seit 1.26: Steuer-Schätzung (Finanzen → Übersicht) und Investitionsabzug nach § 7g (Finanzen → Anschaffungen).
   Gerechnet wird im Server (steuerschaetzung.py, iab.py) – hier nur Anzeige und Eingaben. */

const sz = { jahr: null, daten: null, timer: 0 };
const szZahl = v => String(v ?? "").trim() === "" ? "" : String(v).replace(".", ",");

async function schaetzungLaden(jahr = sz.jahr || String(new Date().getFullYear())) {
  sz.jahr = jahr;
  let d;
  try { d = await api(`steuer-schaetzung?jahr=${jahr}`); } catch (e) { $("#sz-ergebnis").innerHTML = `<p class="hint">${esc(e.message)}</p>`; return; }
  if (jahr !== sz.jahr) return;
  sz.daten = d;
  szAngabenZeigen(d);
  szZeigen(d);
}

function szAngabenZeigen(d) {
  const e = d.einstellungen;
  if (document.activeElement?.closest("#sz-angaben")) return;   // nicht unter den Fingern überschreiben
  $("#sz-zusammen").value = e.zusammen ? "1" : "0";
  $("#sz-andere").value = e.andere ? szZahl(e.andere) : "";
  $("#sz-abzuege").value = e.abzuege ? szZahl(e.abzuege) : "";
  $("#sz-kist").value = String(e.kist);
  $("#sz-eigen").value = d.gewinn_eigen !== null && d.gewinn_eigen !== undefined ? szZahl(d.gewinn_eigen) : "";
  $("#sz-eigen-jahr").textContent = d.jahr;
  $(".sz-paar").hidden = !e.zusammen;
}

function szZeigen(d) {
  const h = d.hochrechnung, laufend = h.wie !== "fertig" && h.wie !== "zukunft";
  const basis = d.gewinn_eigen !== null && d.gewinn_eigen !== undefined ? "von dir geschätzt"
    : h.wie === "vorjahr" ? `hochgerechnet nach dem Verlauf von ${d.jahr - 1}`
    : h.wie === "gleichmaessig" ? "gleichmäßig aufs Jahr hochgerechnet"
    : h.wie === "zu_frueh" ? "noch zu früh zum Hochrechnen – bisheriger Gewinn"
    : h.wie === "bisher" ? "bisheriger Gewinn" : h.wie === "zukunft" ? "Jahr hat noch nicht begonnen" : "ganzes Jahr";
  $("#sz-unter").textContent = `${d.jahr}${d.tarif_jahr !== d.jahr ? ` · Tarif ${d.tarif_jahr} (für ${d.jahr} noch nicht bekannt)` : ""}`;
  const t = d.teile;
  const zeilen = [
    ["Gewinn " + (laufend ? "bisher" : d.jahr), euro2(d.gewinn_bisher)],
    ...(laufend || d.gewinn_eigen !== null ? [["Gewinn fürs ganze Jahr", `${euro2(d.gewinn_jahr)} <small>${esc(basis)}</small>`]] : []),
    ...(d.iab.abzug ? [["− Investitionsabzug", euro2(d.iab.abzug)]] : []),
    ...(d.iab.hinzurechnung ? [["+ Hinzurechnung (§ 7g)", euro2(d.iab.hinzurechnung)]] : []),
    ["Einkommensteuer auf den DJ-Gewinn", euro2(t.est)],
    ...(t.soli ? [["Solidaritätszuschlag", euro2(t.soli)]] : []),
    ...(t.kist ? [[`Kirchensteuer (${d.einstellungen.kist} %)`, euro2(t.kist)]] : []),
  ];
  const vz = d.vorauszahlung, rl = d.ruecklage;
  const vergleich = [];
  if (vz.jahr) vergleich.push(`Vorauszahlungen ${euro2(vz.jahr)} im Jahr${laufend ? ` (bisher fällig: ${euro2(vz.bisher)})` : ""}`
    + ` → ${d.nachzahlung > 0 ? `voraussichtlich <b>${euro2(d.nachzahlung)} Nachzahlung</b>` : d.nachzahlung < 0 ? `voraussichtlich <b>${euro2(-d.nachzahlung)} zurück</b>` : "passt genau"}`);
  if (rl.prozent && d.gewinn_bisher > 0) {
    const fehlt = Math.round((d.summe - vz.bisher - rl.betrag) * 100) / 100;
    vergleich.push(`Deine Rücklage (${rl.prozent} % vom bisherigen Gewinn): ${euro2(rl.betrag)}`
      + (laufend ? "" : fehlt > 0 ? ` – reicht ${euro2(fehlt)} nicht` : " – reicht"));
  }
  $("#sz-ergebnis").innerHTML = `<div class="sz-gross"><span>Auf deinen DJ-Gewinn entfallen ungefähr</span><b>${euroGanz(d.summe)}</b>`
    + `<small>${d.satz !== null ? `etwa ${String(d.satz).replace(".", ",")} % vom Gewinn` : d.gewinn_steuer < 0 ? "Verlust – mindert die Steuer auf deine übrigen Einkünfte" : "kein Gewinn"}</small></div>`
    + `<table class="list sz-tabelle"><tbody>${zeilen.map(([a, b]) => `<tr><td>${a}</td><td class="num">${b}</td></tr>`).join("")}`
    + `<tr class="gewinn"><td>Zusammen</td><td class="num">${euro2(d.summe)}</td></tr></tbody></table>`
    + (vergleich.length ? `<ul class="sz-vergleich">${vergleich.map(v => `<li>${v}</li>`).join("")}</ul>` : "")
    + (!d.einstellungen.andere && !d.einstellungen.abzuege ? `<p class="mini-hinweis">Gerechnet, als hättest du keine weiteren Einkünfte. Hast du z. B. ein Gehalt, trag es unter „Deine Angaben“ ein – dann wird es meist mehr.</p>` : "");
}

$("#sz-angaben-knopf").addEventListener("click", e => {
  const zu = $("#sz-angaben").hidden;
  $("#sz-angaben").hidden = !zu;
  e.currentTarget.setAttribute("aria-expanded", String(zu));
});
async function szSpeichern() {
  const body = { zusammen: $("#sz-zusammen").value === "1", andere: $("#sz-andere").value, abzuege: $("#sz-abzuege").value,
    kist: Number($("#sz-kist").value), eigen: { [sz.jahr]: $("#sz-eigen").value } };
  try {
    await api("steuer-schaetzung", { method: "PUT", body });
    const d = await api(`steuer-schaetzung?jahr=${sz.jahr}`);
    sz.daten = d;
    $(".sz-paar").hidden = !d.einstellungen.zusammen;
    szZeigen(d);
  } catch (e) { toast(e.message, true); }
}
$("#sz-angaben").addEventListener("input", () => { clearTimeout(sz.timer); sz.timer = setTimeout(szSpeichern, 600); });
$("#sz-angaben").addEventListener("change", () => { clearTimeout(sz.timer); szSpeichern(); });

// ======================= Investitionsabzug (§ 7g) =======================

const iab = { liste: [], offen: 0, bearbeiten: null };
const IAB_STAND = {
  geplant: ["gruen", "geplant"], angeschafft: ["", "gekauft"], abgelaufen: ["rot", "Frist abgelaufen"], rueckgaengig: ["", "rückgängig"],
};

async function iabLaden() {
  let d;
  try { d = await api("iab"); } catch (e) { return; }
  iab.liste = d.liste; iab.offen = d.offen;
  $("#iab-body").innerHTML = d.liste.map(x => {
    const [farbe, text] = IAB_STAND[x.stand];
    const bald = x.stand === "geplant" && x.frist_tage <= 120;
    return `<tr data-id="${x.id}"><td>${esc(x.beschreibung)}${x.anlage ? `<br><small>gekauft: ${esc(x.anlage)}</small>` : ""}${x.notiz ? `<br><small>${esc(x.notiz)}</small>` : ""}</td>
      <td>${x.jahr}</td><td class="num">${euro2(x.kosten)}</td><td class="num">${euro2(x.abzug)}${x.ersparnis ? `<br><small>spart ~${euroGanz(x.ersparnis)}</small>` : ""}</td>
      <td>${fmtDate(x.frist)}</td><td><span class="chip ${bald ? "gelb" : farbe}">${bald ? `noch ${x.frist_tage} Tage` : text}</span>`
      + `${x.stand === "angeschafft" && x.zu_viel > 0 ? `<br><small>${euro2(x.zu_viel)} zu viel abgezogen – wird im Abzugsjahr rückgängig gemacht</small>` : ""}`
      + `${x.stand === "angeschafft" ? `<br><small>Hinzurechnung ${x.anschaffung_am.slice(0, 4)}: ${euro2(x.hinzurechnung)}</small>` : ""}</td>
      <td class="btns"><button type="button" class="small secondary" data-iab-bearbeiten>Bearbeiten</button></td></tr>`;
  }).join("") || `<tr><td class="hint" colspan="7">Noch nichts geplant.</td></tr>`;
  $("#iab-summe").textContent = d.offen ? `Offene Abzüge zusammen: ${euro2(d.offen)} von höchstens ${euro2(d.grenze)}.` : "";
}

function iabDialog(x) {
  iab.bearbeiten = x ? x.id : null;
  const f = $("#iab-form");
  f.reset();
  $("#iab-dialog-titel").textContent = x ? "Geplante Anschaffung" : "Anschaffung planen";
  const jetzt = new Date().getFullYear();
  const jahre = [...new Set([jetzt + 1, jetzt, jetzt - 1, jetzt - 2, jetzt - 3, ...(x ? [x.jahr] : [])])].sort((a, b) => b - a);
  f.elements.jahr.innerHTML = jahre.map(j => `<option value="${j}">${j}</option>`).join("");
  f.elements.jahr.value = String(x ? x.jahr : jetzt);
  f.elements.anlage_id.innerHTML = `<option value="">– noch nicht / von Hand –</option>`
    + (anl.alle || []).map(a => `<option value="${a.id}">${esc(a.bezeichnung)}${a.anschaffung_am ? ` (${fmtDate(a.anschaffung_am)})` : ""}</option>`).join("");
  if (x) {
    f.elements.beschreibung.value = x.beschreibung;
    f.elements.kosten.value = szZahl(x.kosten);
    f.elements.prozent.value = szZahl(x.prozent);
    f.elements.anlage_id.value = x.anlage_id ? String(x.anlage_id) : "";
    f.elements.angeschafft_am.value = x.anlage_id ? "" : x.angeschafft_am || "";
    f.elements.ak_tatsaechlich.value = x.anlage_id || x.ak_tatsaechlich == null ? "" : szZahl(x.ak_tatsaechlich);
    f.elements.rueckgaengig.checked = !!x.rueckgaengig_am;
    f.elements.notiz.value = x.notiz || "";
  }
  $("#iab-loeschen").hidden = !x;
  iabVorschau();
  $("#iab-dialog").showModal();
}
function iabVorschau() {
  const f = $("#iab-form");
  const k = zahlAus(f.elements.kosten.value), p = zahlAus(f.elements.prozent.value);
  const j = Number(f.elements.jahr.value);
  $("#iab-vorschau").textContent = k > 0 && p > 0
    ? `Abzug ${euro2(Math.round(k * Math.min(p, 50)) / 100)} im Jahr ${j} – kaufen bis spätestens 31.12.${j + 3}.` : "";
  const hand = !f.elements.anlage_id.value;
  f.elements.angeschafft_am.disabled = f.elements.ak_tatsaechlich.disabled = !hand;
}
$("#iab-form").addEventListener("input", iabVorschau);
$("#iab-form").addEventListener("change", iabVorschau);
$("#iab-neu").addEventListener("click", async () => { await iabAnlagen(); iabDialog(null); });
$("#iab-body").addEventListener("click", async e => {
  if (!e.target.closest("[data-iab-bearbeiten]")) return;
  const x = iab.liste.find(y => y.id === Number(e.target.closest("tr").dataset.id));
  if (x) { await iabAnlagen(); iabDialog(x); }
});
async function iabAnlagen() {   // alle Anschaffungen (nicht nur die des gewählten Jahres) für die Verknüpfung
  try { anl.alle = await api("anlagen"); } catch (e) { anl.alle = anl.alle || []; }
}
$("#iab-abbrechen").addEventListener("click", () => $("#iab-dialog").close());
$("#iab-form").addEventListener("submit", async e => {
  e.preventDefault();
  const f = e.target;
  const body = { beschreibung: f.elements.beschreibung.value, jahr: Number(f.elements.jahr.value), kosten: f.elements.kosten.value,
    prozent: f.elements.prozent.value, anlage_id: f.elements.anlage_id.value ? Number(f.elements.anlage_id.value) : null,
    angeschafft_am: f.elements.anlage_id.value ? null : f.elements.angeschafft_am.value || null,
    ak_tatsaechlich: f.elements.anlage_id.value ? null : f.elements.ak_tatsaechlich.value || null,
    rueckgaengig_am: f.elements.rueckgaengig.checked ? (iab.liste.find(x => x.id === iab.bearbeiten)?.rueckgaengig_am || today()) : null,
    notiz: f.elements.notiz.value };
  try {
    await api(iab.bearbeiten ? `iab/${iab.bearbeiten}` : "iab", { method: iab.bearbeiten ? "PUT" : "POST", body });
  } catch (err) { return toast(err.message, true); }
  $("#iab-dialog").close();
  toast("Gespeichert");
  iabLaden();
});
$("#iab-loeschen").addEventListener("click", async () => {
  if (!iab.bearbeiten || !confirm("Diese geplante Anschaffung löschen?")) return;
  try { await api(`iab/${iab.bearbeiten}`, { method: "DELETE" }); } catch (err) { return toast(err.message, true); }
  $("#iab-dialog").close();
  iabLaden();
});
