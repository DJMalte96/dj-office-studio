/* Einrichtungs-Assistent (seit 1.19.12): beim ersten Öffnen nach der Installation die wichtigsten Einstellungen
   Schritt für Schritt abfragen und gleich speichern. Wiederholbar unter ⚙ Einstellungen. Läuft vor rundgang.js. */
(() => {
  const dlg = $("#einrichtung"), form = $("#ein-form"), f = form.elements;
  const schritte = [...form.querySelectorAll("section[data-schritt]")];
  const knopf = name => dlg.querySelector(`[data-ein="${name}"]`);
  let nr = 0, erstesMal = false, fertigGemeldet = false;

  $("#ein-punkte").innerHTML = schritte.map(() => "<i></i>").join("");

  // ---------- Felder füllen und lesen ----------
  const euro = v => Number(v || 0).toFixed(2).replace(".", ",");
  async function fuellen() {
    const w = await api("einstellungen");
    for (const feld of form.querySelectorAll("[name]")) {
      const v = w[feld.name];
      if (feld.type === "checkbox") feld.checked = !!v;
      else if (feld.type === "radio") feld.checked = (feld.value === "ja") === !!v;
      else feld.value = v ?? "";
    }
    f.km_satz.value = euro(w.km_satz || 0.3);
    f.ort_fuer_datum.dataset.auto = f.ort_fuer_datum.value ? "" : "1";
    stilZeigen(); ustZeigen(); nrZeigen(); ibanPruefen(); paperlessZeigen();
  }
  function werte(section) {
    const d = {};
    for (const feld of section.querySelectorAll("[name]")) {
      if (feld.type === "radio") { if (feld.checked) d[feld.name] = feld.value === "ja"; continue; }
      d[feld.name] = feld.type === "checkbox" ? feld.checked : feld.value.trim();
    }
    if ("iban" in d) d.iban = d.iban.replace(/\s+/g, "").toUpperCase();
    if ("bic" in d) d.bic = d.bic.replace(/\s+/g, "").toUpperCase();
    for (const k of ["startnummer", "angebot_startnummer", "angebot_gueltigkeit_tage"]) if (k in d && d[k] === "") delete d[k];
    if ("km_satz" in d && d.km_satz === "") delete d.km_satz;
    if (section.dataset.schritt === "steuer" && d.kleinunternehmer !== false) { delete d.ust_satz; delete d.ust_idnr; }
    return d;
  }

  // ---------- Kleine Helfer in den Schritten ----------
  f.plz_ort.addEventListener("input", () => {   // „12345 Musterstadt“ → Ort fürs Datum vorschlagen
    if (f.ort_fuer_datum.dataset.auto) f.ort_fuer_datum.value = f.plz_ort.value.replace(/^\s*\d{4,5}\s*/, "").trim();
  });
  f.ort_fuer_datum.addEventListener("input", () => { f.ort_fuer_datum.dataset.auto = f.ort_fuer_datum.value ? "" : "1"; });

  function ustZeigen() {
    const mitUst = form.querySelector('[name="kleinunternehmer"][value="nein"]').checked;
    $("#ein-ust").classList.toggle("hidden", !mitUst);
    $("#ein-ust-hint").classList.toggle("hidden", !mitUst);
    $("#ein-stnr-opt").classList.toggle("hidden", mitUst);
  }
  form.querySelectorAll('[name="kleinunternehmer"]').forEach(r => r.addEventListener("change", ustZeigen));

  function ibanGueltig(iban) {
    if (!/^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(iban)) return false;
    if (iban.startsWith("DE") && iban.length !== 22) return false;
    const zahl = (iban.slice(4) + iban.slice(0, 4)).replace(/[A-Z]/g, c => String(c.charCodeAt(0) - 55));
    let rest = 0;
    for (const z of zahl) rest = (rest * 10 + Number(z)) % 97;
    return rest === 1;
  }
  function ibanPruefen() {
    const iban = f.iban.value.replace(/\s+/g, "").toUpperCase(), p = $("#ein-iban-pruef");
    const ok = !iban || ibanGueltig(iban);
    p.textContent = !iban ? "" : ok ? "✓ IBAN ist gültig" : "Die IBAN stimmt nicht – bitte noch einmal prüfen.";
    p.classList.toggle("fehler", !ok);
    f.iban.setAttribute("aria-invalid", String(!ok));
    return ok;
  }
  f.iban.addEventListener("input", ibanPruefen);

  function nrZeigen() {
    if (f.nummer_jaehrlich.checked) f.nummer_jahr.checked = true;   // Neubeginn nur mit Jahr in der Nummer
    f.nummer_jahr.disabled = f.nummer_jaehrlich.checked;
    const start = Math.max(1, parseInt(f.startnummer.value, 10) || 1);
    $("#ein-nr-bsp").textContent = `${f.nummer_praefix.value.trim()}${f.nummer_jahr.checked ? new Date().getFullYear() + "-" : ""}${String(start).padStart(3, "0")}`;
  }
  form.querySelector('[data-schritt="nummern"]').addEventListener("input", nrZeigen);
  form.querySelector('[data-schritt="nummern"]').addEventListener("change", nrZeigen);

  function stilZeigen() {
    const stil = f.pdf_stil.value || "bisher";
    dlg.querySelectorAll(".ein-stile button").forEach(b => b.setAttribute("aria-checked", String(b.dataset.stil === stil)));
  }
  dlg.querySelector(".ein-stile").addEventListener("click", e => {
    const b = e.target.closest("[data-stil]"); if (!b) return;
    f.pdf_stil.value = b.dataset.stil; stilZeigen();
  });

  function paperlessZeigen() { $("#ein-paperless").classList.toggle("hidden", !f.paperless_installiert.checked); }
  f.paperless_installiert.addEventListener("change", paperlessZeigen);

  // ---------- Schritte ----------
  function zeige(i) {
    nr = i;
    schritte.forEach((s, j) => { s.hidden = j !== i; });
    $("#ein-zaehler").textContent = `Schritt ${i + 1} von ${schritte.length}`;
    $$("#ein-punkte i").forEach((p, j) => { p.className = j < i ? "erledigt" : j === i ? "jetzt" : ""; });
    const name = schritte[i].dataset.schritt, letzter = name === "fertig";
    knopf("zurueck").classList.toggle("unsichtbar", i === 0 || letzter);
    knopf("ueberspringen").classList.toggle("hidden", i === 0 || letzter);
    knopf("ohne").classList.toggle("hidden", !letzter);
    const gewaehr = !state.absender?.hinweis_bestaetigt;
    $("#ein-gewaehr").classList.toggle("hidden", !gewaehr);
    knopf("weiter").textContent = letzter ? "Rundgang starten" : i === 0 ? (gewaehr ? "Verstanden – los geht's" : "Los geht's") : "Weiter";
    if (letzter) briefZeigen();
    form.scrollTop = 0;
    setTimeout(() => (schritte[i].querySelector("input:not([type=hidden]):not([type=radio]), select") || knopf("weiter")).focus(), 30);
  }

  async function speichern(section) {
    const daten = werte(section);
    if (!Object.keys(daten).length) return true;
    try {
      let res;
      try {
        res = await api("einstellungen", { method: "PUT", body: daten });
      } catch (err) {
        if (!err.daten?.offene_rechnungen) throw err;   // Absender geändert und es gibt offene Entwürfe (nur beim Wiederholen)
        const verschickt = await frageVerschickt(err.daten.offene_rechnungen);
        if (!verschickt) { toast("Nicht gespeichert – der Absender bleibt, wie er war.", true); return false; }
        res = await api("einstellungen", { method: "PUT", body: { ...daten, schon_verschickt: verschickt } });
      }
      if (res?.hinweise?.length) toast(`Gespeichert. Hinweis: ${res.hinweise.join(" ")}`, true);   // seit 1.19.13
      return true;
    } catch (err) { toast(err.message, true); return false; }
  }

  dlg.addEventListener("click", async e => {
    const b = e.target.closest("[data-ein]"); if (!b) return;
    const was = b.dataset.ein, section = schritte[nr];
    if (was === "zu") return dlg.close();
    if (was === "zurueck") return nr > 0 && zeige(nr - 1);
    if (was === "ueberspringen") return zeige(nr + 1);
    if (was === "vorschau") {
      if (!(await speichern(schritte.find(s => s.dataset.schritt === "aussehen")))) return;
      return zeigePdf(`api/einstellungen/pdf-vorschau?${new URLSearchParams({ stil: f.pdf_stil.value || "bisher" })}`);
    }
    if (was === "ordner") {
      const pfad = await window.pywebview.api.ordner_waehlen(f.pdf_ordner.value);
      if (pfad) f.pdf_ordner.value = pfad;
      return;
    }
    if (was === "ohne") return beenden(false);
    if (was !== "weiter") return;
    if (section.dataset.schritt === "fertig") return beenden(true);
    if (section.dataset.schritt === "willkommen" && !state.absender?.hinweis_bestaetigt) {
      try { await api("hinweis", { method: "POST" }); state.absender.hinweis_bestaetigt = true; }
      catch (err) { return toast(err.message, true); }
    }
    if (section.dataset.schritt === "bank" && !ibanPruefen()) return f.iban.focus();
    b.disabled = true;
    try {
      if (!(await speichern(section))) return;
      zeige(nr + 1);
    } finally { b.disabled = false; }
  });

  // ---------- Zusammenfassung ----------
  async function briefZeigen() {
    const [abs, w, naechste] = await Promise.all([ladeAbsender(), api("einstellungen"),
      api("rechnungen/naechste-nummer").catch(() => ({}))]);
    const zeile = (titel, wert) => wert ? `<div><span>${titel}</span><b>${esc(wert)}</b></div>` : "";
    const iban = (w.iban || "").replace(/(.{4})/g, "$1 ").trim();
    const stil = { bisher: "Schlicht", klassisch: "Klassisch", kraeftig: "Kräftig", farbig: "Farbig" }[w.pdf_stil] || "Schlicht";
    $("#ein-brief").innerHTML = `
      <div class="ein-absender">${esc(w.name || "–")}<small>${esc([w.strasse, w.plz_ort, w.telefon].filter(Boolean).join(" · "))}</small></div>
      ${zeile("Steuer", w.kleinunternehmer ? "Kleinunternehmer (§ 19 UStG)" : `Umsatzsteuer ${w.ust_satz} %`)}
      ${zeile("Steuernummer", w.steuernummer || w.ust_idnr)}
      ${zeile("Bank", [w.bank_name, iban].filter(Boolean).join(" · "))}
      ${zeile("Nächste Rechnung", naechste.nummer)}
      ${zeile("Aussehen", stil)}`;
    const offen = abs.fehlt || [];
    $("#ein-offen").classList.toggle("hidden", !offen.length);
    $("#ein-offen").textContent = offen.length ? `Noch offen für vollständige Rechnungen: ${offen.join(", ")}. Das kannst du jederzeit unter ⚙ Einstellungen nachtragen.` : "";
  }

  // ---------- Öffnen und Schließen ----------
  function oeffnen(neu) {
    erstesMal = neu; fertigGemeldet = false;
    fuellen().catch(err => toast(err.message, true));
    zeige(0);
    if (!dlg.open) dlg.showModal();
  }
  let gemeldet = null;
  function melden() {   // Server merkt sich „erledigt“ – erst danach den Stand neu laden (sonst käme der alte Merker zurück)
    if (!gemeldet && !fertigGemeldet && state.absender?.einrichtung_anbieten) {
      fertigGemeldet = true;
      state.absender.einrichtung_anbieten = false;
      gemeldet = api("einrichtung", { method: "POST" }).catch(() => {});
    }
    return gemeldet || Promise.resolve();
  }
  function beenden(mitRundgang) {
    melden();
    dlg.dataset.weiter = mitRundgang ? "rundgang" : "fertig";
    dlg.close();
  }
  dlg.addEventListener("close", async () => {
    const weiter = dlg.dataset.weiter || ""; dlg.dataset.weiter = "";
    const abgebrochen = !weiter;
    await melden();
    gemeldet = null;
    try { await ladeAbsender(); } catch (e) { /* nur Anzeige */ }
    if (typeof ladeEinstellungen === "function") ladeEinstellungen().catch(() => {});
    if (!state.editId && $("#r-nummer")) api(istAngebot() ? "angebote/naechste-nummer" : "rechnungen/naechste-nummer")
      .then(n => { $("#r-nummer").value = n.nummer; }).catch(() => {});
    if (typeof renderStart === "function") renderStart();
    if (weiter === "rundgang") return window.rundgangStarten?.();
    if (weiter === "fertig") {
      if (state.absender?.rundgang_anbieten) window.rundgangAblehnen?.();
      return toast("Fertig eingerichtet – viel Spaß!");
    }
    if (abgebrochen && erstesMal) toast("Du findest die Einrichtung jederzeit unter ⚙ Einstellungen → „Einrichtung wiederholen“.");
    if (!state.absender?.hinweis_bestaetigt) zeigeHinweis(true);   // danach wird der Rundgang angeboten
    else if (typeof rundgangAnbieten === "function") rundgangAnbieten();
  });

  // Beim ersten Öffnen nach der Installation (app.js ruft das nach dem Laden auf); true = Assistent geöffnet
  window.einrichtungAnbieten = () => {
    if (!state.absender?.einrichtung_anbieten || dlg.open) return false;
    oeffnen(true);
    return true;
  };
  $("#einrichtung-starten").addEventListener("click", () => oeffnen(false));
  window.einrichtungStarten = () => oeffnen(false);
})();
