/* Seit 1.19: Unterlagen per Mail an den Steuerberater (EÜR & Export) und die Garantie-Liste (Anschaffungen). */

const stb = { daten: null, jahr: null, textGeaendert: false };

$("#euer-stb").addEventListener("click", async () => {
  let d;
  try { d = await api(`export/steuerberater?jahr=${ue.jahr}&art=export`); } catch (err) { return toast(err.message, true); }
  if (!d.an) {
    toast("Bitte zuerst die Mailadresse deines Steuerberaters eintragen.", true);
    einstellungenThema("fahrten");
    showTab("einstellungen");
    return setTimeout(() => { $("#datev-karte").scrollIntoView({ block: "start" }); $("#einstellungen").elements.steuerberater_email.focus(); }, 300);
  }
  if (!d.konfiguriert) return toast("Der E-Mail-Versand ist noch nicht eingerichtet (⚙ Einstellungen → E-Mail).", true);
  Object.assign(stb, { daten: d, jahr: ue.jahr, textGeaendert: false });
  $("#stb-titel").textContent = `Unterlagen ${ue.jahr} an den Steuerberater`;
  $("#stb-an").textContent = d.an;
  $("#stb-arten").innerHTML = `<legend>Was soll mit?</legend>` + d.arten.map(([k, name], i) => {
    const aus = k !== "export" && !d.datev_bereit;
    return `<label class="stb-art${aus ? " aus" : ""}"${aus ? ' title="Dafür bitte Berater- und Mandantennummer eintragen"' : ""}><input type="radio" name="stb-art" value="${k}"${i === 0 ? " checked" : ""}${aus ? " disabled" : ""}> ${esc(name)}</label>`;
  }).join("") + (d.datev_bereit ? "" : `<small class="muted">DATEV: erst mit Berater- und Mandantennummer (<button type="button" class="gehe" data-gehe="einstellungen" data-thema="fahrten" data-ziel="#datev-karte">⚙ Einstellungen → Finanzen &amp; Fahrten</button>)</small>`);
  $("#stb-betreff").value = d.betreff;
  $("#stb-text").value = d.text;
  $("#stb-verlauf").innerHTML = d.verlauf.map(v => `<li>${esc(fmtDate(v.am.slice(0, 10)))} ${esc(v.am.slice(11, 16))} · ${esc(v.jahr)} · ${esc(Object.fromEntries(d.arten)[v.art] || v.art)}${v.ohne_belege ? " (ohne Belege)" : ""} → ${esc(v.an)}</li>`).join("");
  $("#stb-verlauf").hidden = !d.verlauf.length;
  $("#stb-dialog").showModal();
});

["#stb-betreff", "#stb-text"].forEach(s => $(s).addEventListener("input", () => { stb.textGeaendert = true; }));
$("#stb-arten").addEventListener("change", async e => {
  if (stb.textGeaendert || e.target.name !== "stb-art") return;   // Selbst Geschriebenes nicht überschreiben
  try {
    const d = await api(`export/steuerberater?jahr=${stb.jahr}&art=${e.target.value}`);
    $("#stb-betreff").value = d.betreff;
    $("#stb-text").value = d.text;
  } catch (_) { /* Vorlage bleibt */ }
});

async function stbSenden(ohneBelege = false) {
  const knopf = $("#stb-senden");
  const body = { jahr: stb.jahr, art: $("#stb-arten [name=stb-art]:checked")?.value || "export", betreff: $("#stb-betreff").value,
                 text: $("#stb-text").value, kopie: $("#stb-kopie").checked, ohne_belege: ohneBelege };
  knopf.disabled = true; knopf.textContent = "Wird erstellt und gesendet …";
  try {
    const r = await api("export/steuerberater", { method: "POST", body });
    $("#stb-dialog").close();
    toast(`Unterlagen ${stb.jahr} an ${r.an.join(", ")} gesendet (${String(r.mb).replace(".", ",")} MB${r.ohne_belege ? ", ohne Belege" : ""})`);
  } catch (err) {
    if (err.daten?.zu_gross) {
      knopf.disabled = false; knopf.textContent = "✉ Senden";
      if (confirm(`Mit allen Belegen wäre der Anhang ${String(err.daten.mb).replace(".", ",")} MB groß – zu viel für eine Mail (Grenze ${err.daten.grenze} MB).\n\n`
        + "Ohne die Belege senden? Den Export mit Belegen kannst du dann herunterladen und z. B. per Cloud-Link weitergeben.")) return stbSenden(true);
      return;
    }
    toast(err.message, true);
  } finally {
    knopf.disabled = false; knopf.textContent = "✉ Senden";
  }
}
$("#stb-dialog").addEventListener("click", e => {
  const b = e.target.closest("[data-stb]");
  if (!b) return;
  if (b.dataset.stb === "zu") return $("#stb-dialog").close();
  stbSenden();
});

/* Anschaffungen: Garantien (aus den Ausgaben) */
async function garantienLaden() {
  let liste;
  try { liste = await api("garantien"); } catch (_) { return; }
  $("#garantien-karte").hidden = !liste.length;
  $("#garantien-body").innerHTML = liste.map(g => `<tr data-id="${g.id}"${g.tage < 0 ? ' class="beendet"' : ""}>
      <td>${esc(g.lieferant)}${g.beschreibung ? `<br><small class="muted">${esc(g.beschreibung)}</small>` : ""}</td>
      <td>${fmtDate(g.belegdatum)}</td><td class="num">${euro2(g.betrag)}</td>
      <td class="${g.bald ? "frist-bald" : ""}">${fmtDate(g.garantie_bis)}<br><small class="muted">${g.tage < 0 ? "abgelaufen" : g.tage === 0 ? "endet heute" : `noch ${g.tage} Tag${g.tage === 1 ? "" : "e"}`}</small></td>
      <td class="btns">${g.hat_beleg ? `<button type="button" class="small secondary" data-gar="beleg" title="Kaufbeleg öffnen">${ICON_KLAMMER} Beleg</button>` : ""}
        <button type="button" class="small secondary" data-gar="ausgabe" title="Ausgabe öffnen">✎</button></td></tr>`).join("");
}
$("#garantien-body").addEventListener("click", e => {
  const b = e.target.closest("[data-gar]");
  if (!b) return;
  const id = Number(b.closest("tr").dataset.id);
  if (b.dataset.gar === "beleg") return window.open(`api/ausgaben/${id}/beleg`, "_blank", "noopener");
  showTab("ausgaben");
  setTimeout(() => oeffneBeleg(id), 300);
});
