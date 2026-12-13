/* Seit 1.23: Wahl-Positionen im Angebot („optional“, z. B. Lichtpaket). Sie stehen mit Preis im Angebot, zählen aber
   nicht zur Summe. Beim Übernehmen in eine Rechnung oder einen Vertrag fragt die App, was der Kunde gebucht hat. */

const wahlOffen = { fertig: null, pos: [] };

/* → Liste der zu übernehmenden Positionen (feste + angehakte Wahl-Positionen, als normale Positionen) oder null bei
   „Abbrechen“. Die Einträge sind dieselben Objekte wie in a.positionen (für den Vertrag wird der Index gebraucht). */
function wahlFragen(a) {
  if (typeof kalkVeraltetFragen === "function" && !kalkVeraltetFragen(a)) return Promise.resolve(null);   // seit 1.25 (preisliste.js)
  const pos = a.positionen || [];
  const wahl = pos.filter(p => p.optional);
  if (!wahl.length) return Promise.resolve(pos.slice());
  $("#wahl-info").textContent = `Angebot ${a.nummer} enthält ${wahl.length === 1 ? "eine Wahl-Position" : `${wahl.length} Wahl-Positionen`}.`
    + " Hake an, was der Kunde dazugebucht hat – der Rest bleibt weg.";
  $("#wahl-liste").innerHTML = pos.map((p, i) => p.optional ? `<label class="sp-check wahl-zeile"><input type="checkbox" data-wahl-i="${i}">
      <span>${esc(p.beschreibung)} <b>+ ${euroCent(p.preis)}</b></span></label>` : "").join("");
  return new Promise(fertig => {
    wahlOffen.fertig = fertig;
    wahlOffen.pos = pos;
    $("#wahl-dialog").showModal();
  });
}

function wahlSchliessen(ergebnis) {
  const f = wahlOffen.fertig;
  wahlOffen.fertig = null;
  if ($("#wahl-dialog").open) $("#wahl-dialog").close();
  if (f) f(ergebnis);
}

$("#wahl-ok").addEventListener("click", () => {
  const an = new Set($$("#wahl-liste input:checked").map(x => Number(x.dataset.wahlI)));
  wahlSchliessen(wahlOffen.pos.filter((p, i) => !p.optional || an.has(i)));
});
$("#wahl-abbrechen").addEventListener("click", () => wahlSchliessen(null));
$("#wahl-dialog").addEventListener("close", () => wahlSchliessen(null));   // Esc
