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
  rlLaden(jahr);   // seit 1.27
  jeLaden();
  bdLaden();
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
  const vz = d.vorauszahlung;
  const vergleich = [];
  if (vz.jahr) vergleich.push(`Vorauszahlungen ${euro2(vz.jahr)} im Jahr${laufend ? ` (bisher fällig: ${euro2(vz.bisher)})` : ""}`
    + ` → ${d.nachzahlung > 0 ? `voraussichtlich <b>${euro2(d.nachzahlung)} Nachzahlung</b>` : d.nachzahlung < 0 ? `voraussichtlich <b>${euro2(-d.nachzahlung)} zurück</b>` : "passt genau"}`);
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
    rlLaden(sz.jahr);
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

// ======================= Rücklage nach der Schätzung (seit 1.27) =======================

const rl = { daten: null };

async function rlLaden(jahr = sz.jahr) {
  let d;
  try { d = await api(`ruecklage?jahr=${jahr}`); } catch (e) { return; }
  rl.daten = d;
  const box = $("#rl-block");
  box.hidden = !d.zeigen;
  const kachel = $("#finanzen-kacheln .ruecklage");
  if (kachel) kachel.innerHTML = `Fürs Finanzamt zurücklegen: <b>~${euroGanz(d.soll)}</b>${d.art === "prozent" ? ` (${d.prozent} % vom Gewinn)` : " (nach der Steuer-Schätzung)"}`;
  if (!d.zeigen) return;
  const laufend = Number(d.jahr) === new Date().getFullYear();
  box.innerHTML = `<h3>Rücklage fürs Finanzamt <span class="h2-sub">${d.art === "prozent" ? `${d.prozent} % vom bisherigen Gewinn` : "nach dieser Schätzung"} · <a href="#" data-rl="einstellungen">ändern</a></span></h3>
    <table class="list sz-tabelle"><tbody>
      <tr><td>${d.art === "prozent" ? "Rücklage vom bisherigen Gewinn" : "Steuer auf den bisherigen Gewinn"}</td><td class="num">${euro2(d.soll)}</td></tr>
      ${d.vorauszahlungen ? `<tr><td>− Vorauszahlungen (schon fällig)</td><td class="num">${euro2(d.vorauszahlungen)}</td></tr>` : ""}
      <tr><td>− Schon zurückgelegt <a href="#" class="rl-aendern" data-rl="korrigieren">ändern</a></td><td class="num">${euro2(d.zurueckgelegt)}</td></tr>
      <tr class="gewinn"><td>${laufend ? "Jetzt noch zurücklegen" : "Fehlt noch"}</td><td class="num">${euro2(d.offen)}</td></tr>
    </tbody></table>
    ${laufend && d.offen > 0 ? `<div class="rl-knoepfe"><button type="button" class="small" data-rl="buchen">✓ ${euroGanz(d.offen)} zurückgelegt</button>
      <button type="button" class="small secondary" data-rl="anders">Anderen Betrag …</button>
      ${d.monat_erledigt ? `<small>Für diesen Monat erledigt – die App erinnert im nächsten Monat wieder.</small>` : `<small>Einmal im Monat erinnert die App daran.</small>`}</div>`
      : laufend ? `<p class="mini-hinweis">✓ Reicht so – die App rechnet jeden Monat neu.</p>` : ""}`;
}

$("#rl-block").addEventListener("click", async e => {
  const b = e.target.closest("[data-rl]");
  if (!b || !rl.daten) return;
  e.preventDefault();
  const was = b.dataset.rl;
  if (was === "einstellungen") { $("#einstellungen-btn").click(); return setTimeout(() => einstellungenThema?.("fahrten"), 200); }
  let body;
  if (was === "buchen") body = { betrag: rl.daten.offen };
  else if (was === "anders") {
    const v = prompt("Wie viel hast du zurückgelegt? (€)", zahlIn(rl.daten.offen));
    if (v === null) return;
    body = { betrag: v };
  } else if (was === "korrigieren") {
    const v = prompt(`Wie viel liegt für ${rl.daten.jahr} insgesamt zurückgelegt? (€)`, zahlIn(rl.daten.zurueckgelegt));
    if (v === null) return;
    body = { gesamt: v };
  }
  body.jahr = rl.daten.jahr;
  try { await api("ruecklage", { method: "POST", body }); } catch (err) { return toast(err.message, true); }
  toast("Rücklage gespeichert");
  rlLaden(rl.daten.jahr);
});

/* Einstellungen: Prozentfeld nur beim festen Anteil */
function rlArtZeigen() {
  const sel = $("#einstellungen [name=ruecklage_art]");
  if (sel) $("#einstellungen .rl-prozent").hidden = sel.value !== "prozent";
}
$("#einstellungen [name=ruecklage_art]")?.addEventListener("change", rlArtZeigen);

// ======================= Jahresend-Check (seit 1.27) =======================

async function jeLaden(erzwingen = false) {
  let d;
  try { d = await api("jahresende"); } catch (e) { return; }
  const karte = $("#je-karte");
  karte.hidden = !(d.zeigen || erzwingen);
  if (karte.hidden) return;
  $("#je-unter").textContent = d.tage_bis_ende >= 0 ? `${d.jahr} · noch ${d.tage_bis_ende} ${d.tage_bis_ende === 1 ? "Tag" : "Tage"}` : String(d.jahr);
  const punkte = [
    `<b>Jeder weitere 100 € Gewinn</b> kostet dich ungefähr <b>${euroGanz(d.je_100)}</b> Steuer – und jede betriebliche Ausgabe von 100 € spart ungefähr so viel.`
      + (d.satz !== null ? ` Auf den ganzen DJ-Gewinn (${euroGanz(d.gewinn_jahr)} hochgerechnet) sind es im Schnitt ${String(d.satz).replace(".", ",")} %.` : ""),
    `<b>Kleingeräte bis ${d.gwg.grenze} €</b>${d.gwg.mit_ust ? " (als Kleinunternehmer mit Umsatzsteuer gerechnet)" : " (netto)"} – etwa Kabel, Mikrofon, Controller – zählen noch ganz in diesem Jahr, wenn sie bis 31.12. bezahlt sind: ein Gerät für ${d.gwg.grenze} € spart dann ungefähr <b>${euroGanz(d.gwg.ersparnis)}</b>.`,
    `<b>Teurere Geräte</b> werden über die Nutzungsdauer abgeschrieben – im Dezember gekauft zählt dieses Jahr nur ein Zwölftel davon (Computer und Software ausgenommen: die ganz). Fürs nächste große Teil passt eher ein <a href="#" data-je="iab">Investitionsabzug</a>: bis 50 % schon vorher – den setzt du erst mit der Steuererklärung an, also kein Zeitdruck bis Silvester.`
      + (d.iab.geplant ? ` Du hast ${d.iab.geplant} geplant.` : ""),
    d.offen.anzahl ? `<b>${d.offen.anzahl} Rechnung${d.offen.anzahl === 1 ? " ist" : "en sind"} noch offen (${euroGanz(d.offen.summe)})</b>: Es zählt, wann das Geld ankommt. Was erst im Januar bezahlt wird, gehört zum Gewinn ${d.jahr + 1} (ungefähr ${euroGanz(d.offen.steuer)} Steuer weniger in ${d.jahr}).` : "",
    `<b>Abos und regelmäßige Zahlungen</b> (Versicherung, Miete, Software): Was zwischen 22.12. und 10.01. fällig ist und bezahlt wird, zählt zu dem Jahr, zu dem es gehört (10-Tage-Regel). Bei Abos rechnet die App das schon so.`,
    d.vorauszahlung_dezember ? `<b>Vorauszahlung am 10.12.</b>: ${euro2(d.vorauszahlung_dezember)} – steht auch in den Steuer-Fristen.` : "",
  ].filter(Boolean);
  $("#je-liste").innerHTML = punkte.map(p => `<li>${p}</li>`).join("");
  if (d.zeigen) api("jahresende/gesehen", { method: "POST" }).catch(() => {});
}
$("#je-karte").addEventListener("click", e => {
  if (!e.target.closest("[data-je=iab]")) return;
  e.preventDefault();
  showTab("anschaffungen");
  setTimeout(() => $("#iab-karte")?.scrollIntoView({ behavior: "smooth", block: "start" }), 300);
});

// ======================= Steuerbescheide (seit 1.27) =======================

const bd = { liste: [], bearbeiten: null, blob: null };
const BD_FELDER = ["est", "soli", "kist", "gewinn", "nachzahlung", "vz_est", "vz_soli", "vz_kist"];
const bdBetrag = v => Number(v).toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

async function bdLaden() {
  let d;
  try { d = await api("steuerbescheide"); } catch (e) { return; }
  bd.liste = d.liste;
  $("#bescheid-liste").innerHTML = d.liste.length ? `<table class="list bescheid-tabelle"><thead><tr><th>Jahr</th><th class="num">Festgesetzt</th>
      <th class="num">Nachzahlung</th><th>Einspruch bis</th><th>Vergleich mit der App</th><th></th></tr></thead><tbody>${d.liste.map(bdZeile).join("")}</tbody></table>`
    : `<p class="hint">Noch kein Bescheid erfasst.</p>`;
}

function bdZeile(x) {
  const fest = (x.est || 0) + (x.soli || 0) + (x.kist || 0);
  const v = x.vergleich || {};
  const vergleich = [];
  if (v.gewinn_diff !== undefined) vergleich.push(Math.abs(v.gewinn_diff) < 1 ? "✓ Gewinn wie in der EÜR"
    : `⚠ Gewinn ${v.gewinn_diff > 0 ? "höher" : "niedriger"} als in deiner EÜR (${euro2(v.gewinn_app)}) – Unterschied ${euro2(Math.abs(v.gewinn_diff))}`);
  if (v.est_diff !== undefined && v.est_diff !== null) vergleich.push(Math.abs(v.est_diff) <= Math.max(200, (v.est_geschaetzt || 0) * 0.1)
    ? "Steuer ungefähr wie geschätzt" : `Steuer ${v.est_diff > 0 ? "höher" : "niedriger"} als geschätzt (~${euroGanz(v.est_geschaetzt)})${v.angaben ? "" : " – ohne deine Angaben zu übrigen Einkünften"}`);
  const einspruch = x.einspruch === "passt" ? `<span class="chip gruen">passt</span>` : x.einspruch === "eingelegt" ? `<span class="chip">Einspruch eingelegt</span>`
    : x.einspruch_tage < 0 ? `<span class="chip">abgelaufen</span>` : `<span class="chip ${x.einspruch_tage <= 3 ? "rot" : x.einspruch_tage <= 14 ? "gelb" : ""}">${fmtDate(x.einspruch_bis)}</span>`;
  const nz = x.nachzahlung === null ? "–" : x.nachzahlung < 0 ? `${euro2(-x.nachzahlung)} zurück` : euro2(x.nachzahlung)
    + (x.nachzahlung > 0 ? `<br><small>${x.nachzahlung_bezahlt ? "✓ bezahlt" : x.zahlen_bis ? `bis ${fmtDate(x.zahlen_bis)}` : ""}</small>` : "");
  const knoepfe = [
    !x.einspruch && x.einspruch_tage >= 0 ? `<button type="button" class="small" data-bd="passt">✓ Passt</button><button type="button" class="small secondary" data-bd="eingelegt">Einspruch eingelegt</button>` : "",
    x.nachzahlung > 0 && !x.nachzahlung_bezahlt ? `<button type="button" class="small secondary" data-bd="bezahlt">Bezahlt</button>` : "",
    x.unterlage_id ? `<a class="button small secondary" href="api/unterlagen/${x.unterlage_id}/datei" target="_blank" rel="noopener">Ansehen</a>` : "",
    `<button type="button" class="small secondary" data-bd="bearbeiten">✎</button>`,
  ].join("");
  return `<tr data-id="${x.id}"><td><b>${x.jahr}</b><br><small>vom ${fmtDate(x.datum)}</small></td><td class="num">${x.est !== null ? euro2(fest) : "–"}</td>
    <td class="num">${nz}</td><td>${einspruch}</td><td><small>${vergleich.join("<br>") || "–"}</small></td><td class="btns">${knoepfe}</td></tr>`;
}

$("#bescheid-liste").addEventListener("click", async e => {
  const b = e.target.closest("[data-bd]");
  if (!b) return;
  const x = bd.liste.find(y => y.id === Number(b.closest("tr").dataset.id));
  if (!x) return;
  if (b.dataset.bd === "bearbeiten") return bdDialog(x);
  const body = b.dataset.bd === "bezahlt" ? { nachzahlung_bezahlt: true } : { einspruch: b.dataset.bd };
  try { await api(`steuerbescheide/${x.id}`, { method: "PUT", body }); } catch (err) { return toast(err.message, true); }
  bdLaden();
});

/* Seit 1.27.3: das Dokument links neben den Feldern – PDF im Rahmen, Foto als Bild (HEIC vom Server umgewandelt). */
function bdDoku(quelle) {
  const box = $("#bescheid-doku");
  if (bd.blob) { URL.revokeObjectURL(bd.blob); bd.blob = null; }
  box.hidden = !quelle;
  $("#bescheid-dialog").classList.toggle("mit-doku", !!quelle);
  if (!quelle) { box.innerHTML = ""; return; }
  const name = (quelle.name || "").toLowerCase();
  let url = quelle.url;
  if (quelle.datei) url = bd.blob = URL.createObjectURL(quelle.datei);
  box.innerHTML = /\.pdf$/.test(name) ? `<iframe src="${esc(url)}#view=FitH" title="Steuerbescheid"></iframe>`
    : /\.(jpe?g|png)$/.test(name) ? `<img src="${esc(url)}" alt="Steuerbescheid">`
    : /\.(heic|heif)$/.test(name) && !quelle.datei ? `<img src="${esc(url)}?vorschau=1" alt="Steuerbescheid">`
    : `<div class="ohne-beleg">Für dieses Foto zeigt der Browser keine Vorschau – nach dem Speichern unter Unterlagen ansehen.</div>`;
}

/* Zahlen aus der gewählten Datei bzw. aus einer Unterlage vorlesen – schon Eingetragenes bleibt. */
async function bdLesen(fd) {
  const stand = $("#bescheid-lese-stand");
  stand.textContent = "Lese den Bescheid … (Fotos und Scans können eine Minute dauern)";
  try {
    const r = await fetch("api/steuerbescheide/lesen", { method: "POST", body: fd, headers: SCHUTZ });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || `Fehler ${r.status}`);
    const f = $("#bescheid-form");
    let n = 0;
    for (const [k, v] of Object.entries(d.werte)) {
      const feld = f.elements[k];
      if (!feld || (feld.value && k !== "jahr")) continue;
      feld.value = typeof v === "number" && k !== "jahr" ? bdBetrag(v) : v;
      n++;
    }
    stand.textContent = n ? `${n} Angabe${n === 1 ? "" : "n"} aus dem Bescheid übernommen – bitte jede mit dem Bescheid links vergleichen.`
      : "Keine Zahlen gefunden – bitte aus dem Bescheid links abschreiben.";
  } catch (err) { stand.textContent = err.message; }
}

/* Seit 1.27.3: aus den Unterlagen – die Datei liegt schon dort und wird nur verknüpft. */
function bescheidAusUnterlage(u) {
  bdDialog(null, u);
  const fd = new FormData();
  fd.append("unterlage_id", u.id);
  bdLesen(fd);
}

function bdDialog(x, ul = null) {
  bd.bearbeiten = x ? x.id : null;
  const f = $("#bescheid-form");
  f.reset();
  $("#bescheid-titel").textContent = x ? `Steuerbescheid ${x.jahr}` : "Steuerbescheid erfassen";
  $("#bescheid-lese-stand").textContent = "";
  const datei = ul || x?.unterlage;
  f.elements.unterlage_id.value = ul ? ul.id : "";
  $(".bescheid-datei").hidden = !!datei;
  $("#bescheid-aus-ul").hidden = !datei;
  $("#bescheid-aus-ul").textContent = datei ? `Datei: „${datei.titel}“ (unter Unterlagen)` : "";
  bdDoku(datei ? { url: `api/unterlagen/${datei.id}/datei`, name: datei.datei_name || "" } : null);
  f.elements.jahr.value = x ? x.jahr : new Date().getFullYear() - 1;
  f.elements.datum.value = x?.datum || "";
  f.elements.zahlen_bis.value = x?.zahlen_bis || "";
  f.elements.notiz.value = x?.notiz || "";
  for (const k of BD_FELDER) f.elements[k].value = x && x[k] !== null && x[k] !== undefined ? bdBetrag(x[k]) : "";
  f.elements.vz_uebernehmen.checked = !x;
  $('[data-bd="loeschen"]').classList.toggle("hidden", !x);
  $("#bescheid-dialog").showModal();
}
$("#bescheid-neu").addEventListener("click", () => bdDialog(null));

$("#bescheid-form").elements.datei.addEventListener("change", e => {
  const datei = e.target.files[0];
  bdDoku(datei ? { datei, name: datei.name } : null);
  if (!datei) return;
  const fd = new FormData();
  fd.append("datei", datei);
  bdLesen(fd);
});
$("#bescheid-dialog").addEventListener("close", () => bdDoku(null));

$("#bescheid-dialog").addEventListener("click", async e => {
  const b = e.target.closest("[data-bd]");
  if (!b) return;
  if (b.dataset.bd === "zu") return $("#bescheid-dialog").close();
  if (b.dataset.bd === "loeschen" && bd.bearbeiten && confirm("Diesen Bescheid aus der Liste löschen? Die Datei bleibt unter Unterlagen.")) {
    try { await api(`steuerbescheide/${bd.bearbeiten}`, { method: "DELETE" }); } catch (err) { return toast(err.message, true); }
    $("#bescheid-dialog").close();
    bdLaden();
  }
});

$("#bescheid-form").addEventListener("submit", async e => {
  e.preventDefault();
  const f = e.target, fd = new FormData(f);
  fd.set("vz_uebernehmen", f.elements.vz_uebernehmen.checked ? "1" : "");
  if (!f.elements.datei.files[0]) fd.delete("datei");
  if (!f.elements.unterlage_id.value) fd.delete("unterlage_id");
  // Datumsfelder zeigen TT.MM.JJJJ – FormData nähme den angezeigten Text, .value liefert JJJJ-MM-TT (datum.js)
  for (const k of ["datum", "zahlen_bis"]) fd.set(k, f.elements[k].value);
  try {
    const r = await fetch(`api/steuerbescheide${bd.bearbeiten ? `/${bd.bearbeiten}` : ""}`, { method: bd.bearbeiten ? "PUT" : "POST", body: fd, headers: SCHUTZ });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || `Fehler ${r.status}`);
    $("#bescheid-dialog").close();
    toast(d.vz_uebernommen === true ? "Gespeichert – die Vorauszahlungen stehen jetzt in den Steuer-Fristen"
      : d.vz_uebernommen === false ? "Gespeichert – Vorauszahlungen in den Steuer-Fristen ausgeschaltet" : "Gespeichert");
    bdLaden();
    schaetzungLaden();
    window.unterlagenNeuLaden?.();
  } catch (err) { toast(err.message, true); }
});

/* Von der Startseite und aus der Schnellsuche (seit 1.27) */
function steuerKarteZeigen(was, id = null) {
  showTab("finanzen");
  setTimeout(async () => {
    if (was === "jahresende") await jeLaden(true);
    const ziel = was === "jahresende" ? $("#je-karte") : was === "ruecklage" ? $("#rl-block") : $("#bescheid-karte");
    ziel?.scrollIntoView({ behavior: "smooth", block: "center" });
    ziel?.animate([{ boxShadow: "0 0 0 3px var(--neon)" }, { boxShadow: "none" }], 1400);
    if (was === "bescheid" && id) $(`#bescheid-liste tr[data-id="${id}"]`)?.animate([{ background: "var(--neon-soft, #e8fbe9)" }, { background: "transparent" }], 2000);
  }, 450);
}
