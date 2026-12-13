"use strict";
/* Seit 1.27: Eigenbeleg – Ersatzbeleg mit Unterschrift für eine Ausgabe ohne Originalbeleg (Server: nachweise.py). */

const eb = { ausgabe: null, gemalt: false };
const ebCanvas = $("#eb-dialog canvas");

function ebLeeren() {
  const r = ebCanvas.getBoundingClientRect(), f = window.devicePixelRatio || 1;
  ebCanvas.width = Math.max(1, Math.round(r.width * f));
  ebCanvas.height = Math.max(1, Math.round(r.height * f));
  const g = ebCanvas.getContext("2d");
  g.scale(f, f);
  g.lineWidth = 2.4; g.lineCap = "round"; g.lineJoin = "round"; g.strokeStyle = "#14213d";
  eb.gemalt = false;
  ebPruefen();
}
function ebPruefen() {
  const f = $("#eb-form");
  $("#eb-ok").disabled = !eb.gemalt || !f.elements.empfaenger.value.trim() || !f.elements.zweck.value.trim() || !f.elements.datum.value
    || (!f.elements.grund_wahl.value && f.elements.grund_frei.value.trim().length < 3);
}
(() => {
  let zieht = false;
  const punkt = e => { const r = ebCanvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  ebCanvas.addEventListener("pointerdown", e => {
    zieht = true;
    ebCanvas.setPointerCapture(e.pointerId);
    const g = ebCanvas.getContext("2d");
    g.beginPath(); g.moveTo(...punkt(e));
  });
  ebCanvas.addEventListener("pointermove", e => {
    if (!zieht) return;
    const g = ebCanvas.getContext("2d");
    g.lineTo(...punkt(e)); g.stroke();
    if (!eb.gemalt) { eb.gemalt = true; ebPruefen(); }
  });
  ["pointerup", "pointercancel"].forEach(t => ebCanvas.addEventListener(t, () => { zieht = false; }));
})();

function eigenbelegOeffnen(a) {
  eb.ausgabe = a;
  const f = $("#eb-form");
  f.reset();
  f.elements.empfaenger.value = a.lieferant || "";
  f.elements.zweck.value = a.beschreibung || "";
  f.elements.datum.value = a.bezahlt_am || a.belegdatum || "";
  f.elements.datum.max = today();
  f.elements.ort.value = state.absender?.ort_fuer_datum || "";
  if (a.notiz && !/^aus Abo/.test(a.notiz)) { f.elements.grund_wahl.value = ""; f.elements.grund_frei.value = a.notiz; }
  $(".eb-grund-frei").hidden = !!f.elements.grund_wahl.value;
  $("#eb-betrag").textContent = a.betrag !== null && a.betrag !== undefined ? `Betrag: ${euroCent(a.betrag)}` : "Bitte zuerst den Betrag der Ausgabe eintragen und speichern.";
  $("#eb-dialog").showModal();
  ebLeeren();
}

$("#eb-form").addEventListener("input", () => {
  const f = $("#eb-form");
  $(".eb-grund-frei").hidden = !!f.elements.grund_wahl.value;
  ebPruefen();
});
$("#eb-dialog").addEventListener("click", e => {
  const b = e.target.closest("[data-eb]");
  if (!b) return;
  if (b.dataset.eb === "zu") $("#eb-dialog").close();
  if (b.dataset.eb === "leer") ebLeeren();
});
$("#eb-form").addEventListener("submit", async e => {
  e.preventDefault();
  const f = e.target, a = eb.ausgabe;
  if (!a) return;
  const body = {
    empfaenger: f.elements.empfaenger.value, datum: f.elements.datum.value, zweck: f.elements.zweck.value,
    grund: f.elements.grund_wahl.value || f.elements.grund_frei.value, weg: f.elements.weg.value, ort: f.elements.ort.value,
    unterschrift: ebCanvas.toDataURL("image/png"),
  };
  $("#eb-ok").disabled = true;
  try {
    const d = await api(`ausgaben/${a.id}/eigenbeleg`, { method: "POST", body });
    $("#eb-dialog").close();
    toast(d.hinweis ? `Eigenbeleg angehängt – ${d.hinweis}` : "Eigenbeleg erstellt und als Beleg angehängt", !!d.hinweis);
    if ($("#tab-beleg").classList.contains("active") && fin.aktuell?.id === d.ausgabe.id) oeffneBeleg(d.ausgabe.id);
    else ladeAusgaben();
  } catch (err) { toast(err.message, true); ebPruefen(); }
});
