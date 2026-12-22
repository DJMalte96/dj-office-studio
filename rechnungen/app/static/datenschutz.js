/* DJ Office Studio – seit 1.30: Datenschutz-Vorlagen unter Einstellungen → Datenschutz
   (Datenschutzhinweis für Kunden nach Art. 13, Verzeichnis der Verarbeitungstätigkeiten nach Art. 30). */
"use strict";

const dsAbschnitte = liste => liste.map(a => `<h3>${esc(a.titel)}</h3>${a.absaetze.map(x => `<p>${esc(x)}</p>`).join("")}`).join("");

async function dsLaden() {
  let d;
  try { d = await api("datenschutz"); } catch (_) { return; }
  $("#ds-hinweis-text").innerHTML = dsAbschnitte(d.hinweis);
  $("#ds-vvt-text").innerHTML = dsAbschnitte(d.verzeichnis);
  if (document.activeElement !== $("#ds-notiz")) $("#ds-notiz").value = d.notiz;
  $("#ds-fassungen").textContent = d.fassungen.length
    ? `Abgelegt unter Unterlagen → Gewerbe: ${d.fassungen.slice(0, 3).map(f => f.titel.replace("Verzeichnis der Verarbeitungstätigkeiten ", "")).join(", ")}`
      + (d.fassungen.length > 3 ? ` und ${d.fassungen.length - 3} ältere` : "") + "."
    : "Noch keine Fassung abgelegt.";
}

// Laden, sobald das Thema in den Einstellungen geöffnet wird (und nach dem Speichern der Einstellungen)
document.addEventListener("click", e => {
  if (e.target.closest('.eins-nav [data-thema="datenschutz"], #einstellungen-btn')) setTimeout(dsLaden, 150);
});
$("#einstellungen").addEventListener("submit", () => setTimeout(dsLaden, 800));

$("#ds-notiz").addEventListener("change", async () => {
  try {
    await api("datenschutz/notiz", { method: "PUT", body: { notiz: $("#ds-notiz").value } });
    toast("Ergänzungen gespeichert");
    dsLaden();
  } catch (err) { toast(err.message, true); }
});
$("#ds-hinweis-pdf").addEventListener("click", () => zeigePdf("api/datenschutz/hinweis.pdf"));
$("#ds-vvt-pdf").addEventListener("click", () => zeigePdf("api/datenschutz/verzeichnis.pdf"));
$("#ds-vvt-ablegen").addEventListener("click", async () => {
  try {
    const r = await api("datenschutz/verzeichnis/ablegen", { method: "POST" });
    toast(`${r.titel} unter Unterlagen abgelegt`);
    dsLaden();
  } catch (err) { toast(err.message, true); }
});
