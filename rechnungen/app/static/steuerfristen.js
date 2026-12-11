/* Seit 1.23: Steuer-Fristen (Einstellungen → Finanzen & Fahrten, Startseite) und Verfahrensdokumentation (EÜR & Export). */

// ======================= Steuer-Fristen =======================

const sfState = { fristen: [], aktuell: null, laden: null };
const SF_TIPP = {
  est: "Die Vorauszahlung überweist du ans Finanzamt (oder es bucht per Lastschrift ab) – Kirchensteuer und Soli in derselben Zahlung. Als Betriebsausgabe zählt sie nicht – sie ist eine Vorauszahlung auf deine Steuer.",
  gewst: "Die Gewerbesteuer geht an die Gemeinde (Steueramt), nicht ans Finanzamt.",
  ust: "Die Voranmeldung schickst du über ELSTER; die gezahlte Umsatzsteuer trägst du als Ausgabe „Umsatzsteuer an das Finanzamt“ ein.",
  erklaerung: "Für die Steuererklärung brauchst du die EÜR und den Export unter Finanzen → EÜR & Export – mit Steuerberatung schickst du ihm den Export.",
};

/* „Einkommensteuer 400,00 € + Kirchensteuer 36,00 €“ (seit 1.23.1) */
const sfTeile = f => (f.teile || []).map(([n, b]) => `${esc(n)} ${euroCent(b)}`).join(" + ");

function sfListe(liste) {
  $("#sf-liste").innerHTML = liste.slice(0, 6).map(f => `<li class="${f.erledigt ? "erledigt" : f.tage < 0 ? "rot" : f.bald ? "gelb" : ""}">
      <span>${fmtDate(f.datum)}</span> <b>${esc(f.titel)}</b>${f.betrag ? ` · ${euroCent(f.betrag)}` : ""}${f.teile?.length ? ` <small class="sf-teile">${sfTeile(f)}</small>` : ""}
      ${f.erledigt ? `<small>erledigt</small> <button type="button" class="link" data-sf-zurueck="${esc(f.schluessel)}">rückgängig</button>`
        : f.bald ? `<button type="button" class="small secondary" data-sf-erledigt="${esc(f.schluessel)}">✓ erledigt</button>` : ""}</li>`).join("")
    || `<li class="hint">Keine Fristen – oben ist nichts angehakt.</li>`;
}

async function sfLaden() {
  let d;
  try { d = await api("steuerfristen?alle=1"); } catch (_) { return; }
  const e = d.einstellungen;
  $("#sf-erklaerung").checked = e.erklaerung;
  $("#sf-beratung").value = e.beratung_wahl;
  $("#sf-beratung").disabled = !e.erklaerung;
  $("#sf-est").checked = e.est;
  const betrag = (id, v) => {   // ein Feld, in dem gerade getippt wird, nicht überschreiben
    if (document.activeElement !== $(id)) $(id).value = v != null ? String(v).replace(".", ",") : "";
  };
  for (const k of ["est", "kist", "soli", "gewst"]) betrag(`#sf-${k}-betrag`, e[`${k}_betrag`]);
  $("#sf-est-betraege").hidden = !e.est;
  $("#sf-gewst-betraege").hidden = !e.gewst;
  $("#sf-gewst").checked = e.gewst;
  $("#sf-ust").value = e.ust;
  $("#sf-ust-label").hidden = e.kleinunternehmer;
  sfState.fristen = d.fristen.filter(f => f.datum >= today() || !f.erledigt);
  sfListe(sfState.fristen);
}

async function sfSpeichern() {
  const body = {
    steuer_fristen: true, steuer_erklaerung: $("#sf-erklaerung").checked, steuer_est_vz: $("#sf-est").checked, steuer_gewst_vz: $("#sf-gewst").checked,
    steuer_est_betrag: $("#sf-est-betrag").value, steuer_kist_betrag: $("#sf-kist-betrag").value,
    steuer_soli_betrag: $("#sf-soli-betrag").value, steuer_gewst_betrag: $("#sf-gewst-betrag").value, steuer_ust_va: $("#sf-ust").value,
    steuer_beratung: { auto: "auto", ja: true, nein: false }[$("#sf-beratung").value],
  };
  try {
    await api("steuerfristen/einstellungen", { method: "PUT", body });
    $("#sf-status").textContent = "Gespeichert.";
    setTimeout(() => { $("#sf-status").textContent = ""; }, 2500);
    sfLaden();
  } catch (err) { toast(err.message, true); }
}
for (const id of ["sf-erklaerung", "sf-est", "sf-gewst", "sf-ust", "sf-beratung", "sf-est-betrag", "sf-kist-betrag", "sf-soli-betrag", "sf-gewst-betrag"])
  $(`#${id}`).addEventListener("change", sfSpeichern);

async function sfErledigt(schluessel, rueckgaengig = false) {
  try {
    await api("steuerfristen/erledigt", { method: "POST", body: { schluessel, rueckgaengig } });
    toast(rueckgaengig ? "Wieder offen" : "Als erledigt vermerkt");
  } catch (err) { return toast(err.message, true); }
  sfLaden();
  if ($("#tab-start")?.classList.contains("active") && typeof renderStart === "function") renderStart();
}
$("#sf-liste").addEventListener("click", e => {
  const b = e.target.closest("[data-sf-erledigt], [data-sf-zurueck]");
  if (b) sfErledigt(b.dataset.sfErledigt || b.dataset.sfZurueck, !!b.dataset.sfZurueck);
});

/* Startseite: Klick auf eine Frist */
async function steuerfristZeigen(schluessel) {
  let f = sfState.fristen.find(x => x.schluessel === schluessel);
  if (!f) {
    try { f = (await api("steuerfristen?alle=1")).fristen.find(x => x.schluessel === schluessel); } catch (_) { /* egal */ }
  }
  if (!f) return;
  sfState.aktuell = f;
  $("#sf-titel").textContent = f.titel;
  $("#sf-text").textContent = `${f.tage < 0 ? `Seit ${fmtDate(f.datum)} fällig` : f.tage === 0 ? "Heute fällig" : `Fällig am ${fmtDate(f.datum)} – noch ${f.tage} ${f.tage === 1 ? "Tag" : "Tage"}`}`
    + (f.teile?.length ? ` · ${f.teile.map(([n, b]) => `${n} ${euroCent(b)}`).join(" + ")} = ${euroCent(f.betrag)} laut Bescheid`
      : f.betrag ? ` · ${euroCent(f.betrag)} laut Bescheid` : "") + ".";
  $("#sf-tipp").textContent = SF_TIPP[f.art] || "";
  $("#sf-export").hidden = f.art !== "erklaerung";
  $("#sf-dialog").showModal();
}
$("#sf-spaeter").addEventListener("click", () => $("#sf-dialog").close());
$("#sf-erledigt").addEventListener("click", () => {
  $("#sf-dialog").close();
  if (sfState.aktuell) sfErledigt(sfState.aktuell.schluessel);
});
$("#sf-export").addEventListener("click", () => {
  $("#sf-dialog").close();
  const jahr = sfState.aktuell?.titel.match(/\d{4}/)?.[0];
  if (jahr && typeof ue !== "undefined") ue.jahr = jahr;
  showTab("euer");
});

$("#einstellungen-btn").addEventListener("click", () => setTimeout(sfLaden, 50));
document.addEventListener("click", e => { if (e.target.closest('.eins-nav [data-thema="fahrten"]')) setTimeout(sfLaden, 50); });
sfLaden();

// ======================= Verfahrensdokumentation =======================

async function vdLaden() {
  let d;
  try { d = await api("verfahrensdoku"); } catch (_) { return; }
  $("#vd-text").innerHTML = d.abschnitte.map(a => `<h3>${esc(a.titel)}</h3>${a.absaetze.map(x => `<p>${esc(x)}</p>`).join("")}`).join("");
  if (document.activeElement !== $("#vd-notiz")) $("#vd-notiz").value = d.notiz;
  $("#vd-fassungen").textContent = d.fassungen.length
    ? `Abgelegt unter Unterlagen → Finanzamt & Steuer: ${d.fassungen.slice(0, 3).map(f => f.titel.replace("Verfahrensdokumentation ", "")).join(", ")}`
      + (d.fassungen.length > 3 ? ` und ${d.fassungen.length - 3} ältere` : "") + ". Ändert sich an deinem Ablauf etwas, lege eine neue Fassung ab."
    : "Noch keine Fassung abgelegt.";
}
$("#vd-notiz").addEventListener("change", async () => {
  try {
    await api("verfahrensdoku/notiz", { method: "PUT", body: { notiz: $("#vd-notiz").value } });
    toast("Ergänzungen gespeichert");
    vdLaden();
  } catch (err) { toast(err.message, true); }
});
$("#vd-pdf").addEventListener("click", () => zeigePdf("api/verfahrensdoku.pdf"));
$("#vd-ablegen").addEventListener("click", async () => {
  try {
    const r = await api("verfahrensdoku/ablegen", { method: "POST" });
    toast(`${r.titel} unter Unterlagen abgelegt`);
    vdLaden();
  } catch (err) { toast(err.message, true); }
});
