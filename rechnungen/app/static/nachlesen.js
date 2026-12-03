/* Seit 1.19.3: Vorhandene Belege wurden mit der neuen Erkennung (Lieferant, Artikel, Kategorie) noch einmal gelesen –
   Hinweis unter Ausgaben, Liste der Änderungen mit „Rückgängig“, und „Alle Belege neu auslesen“ in den Einstellungen. */

const nl = { liste: [], timer: null };

const NL_FELDER = [["lieferant", "Lieferant"], ["beschreibung", "Beschreibung"], ["kategorie", "Kategorie"]];

async function nachgelesenLaden() {
  let d;
  try { d = await api("belege/nachgelesen"); } catch (_) { return; }
  nl.liste = d.aenderungen;
  const n = d.aenderungen.length;
  const box = $("#nachgelesen");
  clearTimeout(nl.timer);
  if (d.laeuft) {
    box.classList.remove("hidden");
    $("#nachgelesen-text").textContent = `Vorhandene Belege werden neu ausgelesen … ${d.gesamt ? `${d.fertig} von ${d.gesamt}` : ""}`;
    $("#nachgelesen-knoepfe").hidden = true;
    nl.timer = setTimeout(nachgelesenLaden, 2000);
    return;
  }
  $("#nachgelesen-knoepfe").hidden = !n;
  box.classList.toggle("hidden", !n);
  if (n) $("#nachgelesen-text").textContent = `${n} ${n === 1 ? "älterer Beleg wurde" : "ältere Belege wurden"} neu ausgelesen – ` +
    "Lieferant, Beschreibung oder Kategorie sind jetzt genauer. Beträge und Daten sind unverändert.";
  if ($("#nachgelesen-dialog").open) nachgelesenZeigen();
}

function nlWert(x, k) {
  const v = k === "kategorie" ? x.kategorie_name : x[k];
  return v ? esc(v) : `<span class="muted">leer</span>`;
}

function nachgelesenZeigen() {
  $("#nachgelesen-body").innerHTML = nl.liste.map(z => `<tr data-id="${z.id}">
      <td>${fmtDate(z.belegdatum)}</td>
      <td class="num">${z.betrag != null ? euro2(z.betrag) : "–"}</td>
      <td><ul class="nl-felder">${NL_FELDER.filter(([k]) => k in z.neu).map(([k, name]) =>
        `<li><b>${name}:</b> <s>${nlWert(z.alt, k)}</s> → ${nlWert(z.neu, k)}</li>`).join("")}</ul></td>
      <td class="btns"><button type="button" class="small secondary" data-nl="zurueck">Rückgängig</button></td>
    </tr>`).join("") || `<tr><td colspan="4" class="muted">Keine offenen Änderungen.</td></tr>`;
  if (!$("#nachgelesen-dialog").open) $("#nachgelesen-dialog").showModal();
}

$("#nachgelesen-ansehen").addEventListener("click", nachgelesenZeigen);

async function nachgelesenOk() {
  try { await api("belege/nachgelesen/ok", { method: "POST" }); } catch (e) { return toast(e.message, true); }
  $("#nachgelesen-dialog").close();
  nachgelesenLaden();
}
$("#nachgelesen-ok").addEventListener("click", nachgelesenOk);

$("#nachgelesen-dialog").addEventListener("click", async e => {
  const k = e.target.closest("[data-nl]");
  if (!k) return;
  if (k.dataset.nl === "zu") return $("#nachgelesen-dialog").close();
  if (k.dataset.nl === "ok") return nachgelesenOk();
  if (k.dataset.nl === "zurueck") {
    k.disabled = true;
    try {
      await api(`belege/nachgelesen/${k.closest("tr").dataset.id}/zurueck`, { method: "POST" });
      toast("Zurückgenommen");
    } catch (err) { k.disabled = false; return toast(err.message, true); }
    await nachgelesenLaden();
    if (typeof ladeAusgaben === "function") ladeAusgaben();
  }
});

$("#nachlesen-starten").addEventListener("click", async () => {
  try { await api("belege/nachlesen", { method: "POST" }); } catch (e) { return toast(e.message, true); }
  $("#nachlesen-status").textContent = "Läuft im Hintergrund – das Ergebnis steht unter Finanzen → Ausgaben.";
  nachgelesenLaden();
});

// Seit 1.19.5: was die Erkennung aus Korrekturen gelernt hat – anzeigen und vergessen
async function gelerntZeigen() {
  try {
    const g = await api("gelernt");
    if (g.lieferanten || g.woerter) $("#gelernt-status").textContent = `Gelernt: ${g.lieferanten} ${g.lieferanten === 1 ? "Schreibweise" : "Schreibweisen"} von Lieferanten, ${g.woerter} ${g.woerter === 1 ? "Wort" : "Wörter"} für Kategorien. Vergessen setzt nur das zurück – deine Ausgaben bleiben, wie sie sind.`;
  } catch (_) { /* älterer Server */ }
}
$("#gelernt-vergessen").addEventListener("click", async () => {
  if (!confirm("Alles Gelernte vergessen?\n\nDie Erkennung schlägt dann wieder nur nach dem Beleg vor. Deine Ausgaben bleiben unverändert.")) return;
  try { await api("gelernt", { method: "DELETE" }); } catch (e) { return toast(e.message, true); }
  toast("Gelerntes vergessen");
  $("#gelernt-status").textContent = "Noch nichts gelernt – die Erkennung lernt aus deinen nächsten Korrekturen.";
});
$("#einstellungen-btn").addEventListener("click", gelerntZeigen);
