/* DJ Office Studio – seit 1.21: Aufbewahrungsfristen (Finanzen → EÜR & Export) und alte Kundendaten löschen (DSGVO).
   Gelöscht wird nur nach einer heruntergeladenen Sicherung; der Server prüft Fristen und Auswahl selbst noch einmal. */
"use strict";

(() => {
  const ab = { daten: null, auftrag: null };
  const tagLang = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ""); return m ? `${m[3]}.${m[2]}.${m[1]}` : ""; };

  async function laden() {
    try { ab.daten = await api("aufbewahrung"); } catch (e) { $("#aufb-jahre").innerHTML = `<p class="hint">${esc(e.message)}</p>`; return; }
    const { jahre, kunden } = ab.daten;
    $("#aufb-jahre").innerHTML = jahre.length ? jahre.map(j => `<div class="aufb-jahr" data-jahr="${j.jahr}">
        <b>${j.jahr}</b>
        <div>${esc(j.teile.join(" · "))}
          <small>Rechnungen &amp; Belege bis ${tagLang(j.belege_bis)} · EÜR &amp; Abschluss bis ${tagLang(j.buecher_bis)}</small>
          ${j.anlagen_belege ? `<small>${j.anlagen_belege} Beleg${j.anlagen_belege === 1 ? "" : "e"} zu Anlagegütern ${j.anlagen_belege === 1 ? "bleibt" : "bleiben"} (Abschreibung)</small>` : ""}
          <small class="${j.darf_weg ? "aufb-frei" : ""}">${j.darf_weg ? `Darf seit ${tagLang(j.frei_ab)} weg` : `Darf ab ${tagLang(j.frei_ab)} weg`}</small></div>
        ${j.darf_weg ? `<button type="button" class="small secondary" data-aufb-jahr="${j.jahr}">Jahr ${j.jahr} aufräumen …</button>` : `<span></span>`}
      </div>`).join("")
      : `<p class="hint">Noch keine abgeschlossenen Jahre mit Rechnungen oder Belegen.</p>`;
    $("#aufb-kunden").innerHTML = kunden.length ? `${kunden.map(k => `<label class="aufb-kunde">
        <input type="checkbox" data-aufb-kunde="${k.id}">
        <span>${esc(k.name)}${k.ort ? ` <small>· ${esc(k.ort)}</small>` : ""}<br><small>zuletzt ${tagLang(k.zuletzt)}</small></span>
      </label>`).join("")}
      <button type="button" class="small secondary" id="aufb-kunden-los" disabled>Ausgewählte Kunden löschen …</button>`
      : `<p class="hint">Keine alten Kundendaten – nichts zu löschen.</p>`;
  }

  function oeffnen(auftrag, titel, html) {
    ab.auftrag = auftrag;
    $("#aufb-titel").textContent = titel;
    $("#aufb-was").innerHTML = html;
    $("#aufb-ok").checked = false;
    $("#aufb-los").disabled = true;
    $("#aufb-dialog").showModal();
  }

  $("#aufb-karte").addEventListener("click", e => {
    const j = e.target.closest("[data-aufb-jahr]");
    if (j) {
      const d = ab.daten.jahre.find(x => x.jahr === Number(j.dataset.aufbJahr));
      return oeffnen({ art: "jahr", jahr: d.jahr }, `Jahr ${d.jahr} aufräumen`,
        `<p>Alle Fristen für ${d.jahr} sind abgelaufen. Entfernt wird:</p><ul>${d.teile.map(t => `<li>${esc(t)}</li>`).join("")}</ul>
         <p class="mini-hinweis">Belege kommen in den Papierkorb (dort endgültig leeren). Rechnungen, Angebote, Verträge, Fahrten und der
           Jahresabschluss werden gelöscht. Kunden bleiben – sie erscheinen danach ggf. unter „Alte Kundendaten“.</p>`);
    }
    if (e.target.id === "aufb-kunden-los") {
      const ids = [...document.querySelectorAll("[data-aufb-kunde]:checked")].map(x => Number(x.dataset.aufbKunde));
      const namen = ab.daten.kunden.filter(k => ids.includes(k.id)).map(k => k.name);
      oeffnen({ art: "kunden", ids }, `${ids.length} Kunde${ids.length === 1 ? "" : "n"} löschen`,
        `<ul>${namen.map(n => `<li>${esc(n)}</li>`).join("")}</ul>
         <p class="mini-hinweis">Gelöscht werden Stammdaten, Notizen und Erinnerungen – und die alten Angebote, Verträge und
           Barzahlungs-Vermerke dieser Kunden (alle älter als 10 Jahre).</p>`);
    }
  });
  $("#aufb-karte").addEventListener("change", e => {
    if (e.target.matches("[data-aufb-kunde]")) $("#aufb-kunden-los").disabled = !document.querySelector("[data-aufb-kunde]:checked");
  });

  $("#aufb-sichern").addEventListener("click", () => sicherungLaden());
  $("#aufb-ok").addEventListener("change", e => { $("#aufb-los").disabled = !e.target.checked; });
  $("#aufb-zu").addEventListener("click", () => $("#aufb-dialog").close());
  $("#aufb-los").addEventListener("click", async e => {
    const a = ab.auftrag;
    e.target.disabled = true;
    try {
      if (a.art === "jahr") {
        const r = await api("aufbewahrung/jahr", { method: "POST", body: { jahr: a.jahr, gesichert: true } });
        const n = Object.values(r.entfernt).reduce((s, x) => s + x, 0);
        toast(`${a.jahr} aufgeräumt – ${n} Einträge entfernt${r.entfernt.belege ? `, ${r.entfernt.belege} Belege im Papierkorb` : ""}`);
      } else {
        const r = await api("aufbewahrung/kunden", { method: "POST", body: { ids: a.ids, gesichert: true } });
        toast(`${r.geloescht} Kunde${r.geloescht === 1 ? "" : "n"} gelöscht`);
      }
      $("#aufb-dialog").close();
      await laden();
      if (typeof ladeEuer === "function") ladeEuer();
    } catch (err) { toast(err.message, true); e.target.disabled = false; }
  });

  window.aufbewahrungLaden = laden;
})();
