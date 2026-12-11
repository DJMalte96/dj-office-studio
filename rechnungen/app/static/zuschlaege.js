"use strict";
/* Seit 1.22: Zuschläge für besondere Termine (Silvester, Feiertage, Sonntag …).
   - Regeln festlegen: seit 1.24 im Preiskalkulator je Jahr (preisliste.js) – es gilt das Jahr der Feier.
   - Formular: Trägst du den Tag der Feier ein, kommt ein passender Zuschlag als eigene Zeile dazu (löschbar mit ✕).
     Nur bei einer Eingabe am Datum – beim Öffnen alter Belege ändert sich nichts. Den Betrag rechnet der Server nach. */

const zs = { abgelehnt: new Set(), frage: 0 };
const zsPos = () => $("#positionen .pos.zuschlag");
const zsProzent = p => String(p).replace(".", ",");

/* Betrag der Zuschlag-Zeile: Prozent auf alle übrigen Positionen (ohne Nachlass und Anzahlungs-Abzüge). */
function zsRechnen() {
  const p = zsPos();
  if (!p) return;
  const basis = $$("#positionen .pos").filter(x => x !== p && !x.dataset.anzahlung && !x.dataset.nlArt && !wahlPos(x))
    .reduce((s, x) => s + (Number($(".preis", x).value) || 0), 0);
  const betrag = Math.round(Math.max(basis, 0) * (Number(p.dataset.zsProzent) || 0)) / 100;
  $(".preis", p).value = betrag.toFixed(2);
}

function zsText(t) {
  const grund = t.grund && t.grund !== t.name ? ` (${t.grund})` : "";
  return `Zuschlag ${t.name}${grund} ${zsProzent(t.prozent)} %`;
}

/* Nach einer Eingabe am Datum: passt ein Zuschlag zum Tag der Feier? */
async function zuschlagPruefen() {
  const nr = ++zs.frage;
  const vorhanden = zsPos();
  const am = veranstaltungAm({ positionen: posDaten().filter((_, i) => $$("#positionen .pos")[i] !== vorhanden) });
  if (!am) return;
  if (vorhanden && vorhanden.dataset.zsDatum === am) return;
  if (vorhanden && !vorhanden.dataset.zsDatum) return;   // von Hand übernommen (z. B. aus dem Angebot) – nicht anfassen
  if (!vorhanden && zs.abgelehnt.has(am)) return;
  let t;
  try { t = (await api(`zuschlag?datum=${encodeURIComponent(am)}`)).zuschlag; } catch (e) { return; }
  if (nr !== zs.frage) return;   // inzwischen weitergetippt
  if (vorhanden) {
    if (t) {
      vorhanden.dataset.zsProzent = t.prozent;
      vorhanden.dataset.zsDatum = am;
      $(".beschreibung", vorhanden).value = zsText(t);
      $(".lieferdatum", vorhanden).value = am;
      toast(`Zuschlag angepasst: ${t.name} ${zsProzent(t.prozent)} %`);
    } else {
      vorhanden.remove();
      toast("Zuschlag entfernt – der neue Tag ist kein besonderer Termin");
    }
    return updateTotal();
  }
  if (!t) return;
  const leer = $$("#positionen .pos").filter(p => !$(".beschreibung", p).value.trim() && !$(".preis", p).value);
  if ($$("#positionen .pos").length === leer.length) return;   // noch keine Leistung eingetragen
  addPosition({ beschreibung: zsText(t), lieferdatum: am, preis: 0, zuschlag: { prozent: t.prozent }, zsDatum: am });
  updateTotal();
  toast(`${t.grund || t.name}: Zuschlag ${zsProzent(t.prozent)} % hinzugefügt – mit ✕ wieder entfernen`);
}

$("#positionen").addEventListener("change", e => { if (e.target.closest(".lieferdatum")) zuschlagPruefen(); });
$("#positionen").addEventListener("input", e => { if (e.target.closest(".preis")) zsRechnen(); });
$("#positionen").addEventListener("click", e => {   // gelöscht: für diesen Tag nicht wieder vorschlagen
  const p = e.target.closest(".del") && e.target.closest(".pos.zuschlag");
  if (p) zs.abgelehnt.add(p.dataset.zsDatum || $(".lieferdatum", p).value);
}, true);
