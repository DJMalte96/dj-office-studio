"use strict";
/* Seit 1.22: Zuschläge für besondere Termine (Silvester, Feiertage, Sonntag …).
   - Einstellungen → Angebote & Rechnungen: Regeln festlegen (Karte #zuschlag-karte).
   - Formular: Trägst du den Tag der Feier ein, kommt ein passender Zuschlag als eigene Zeile dazu (löschbar mit ✕).
     Nur bei einer Eingabe am Datum – beim Öffnen alter Belege ändert sich nichts. Den Betrag rechnet der Server nach. */

const zs = { regeln: [], laender: [], wochentage: [], vorschlaege: [], abgelehnt: new Set(), frage: 0 };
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

// ---------- Einstellungen ----------

function zsZeile(r = { name: "", art: "datum", wert: "", prozent: "" }) {
  const tag = r.art === "datum" && r.wert ? `${r.wert.slice(3, 5)}.${r.wert.slice(0, 2)}.` : "";
  return `<div class="zs-zeile">
    <input class="zs-name" maxlength="40" value="${esc(r.name)}" placeholder="Name, z. B. Silvester" aria-label="Name des Zuschlags">
    <select class="zs-art" aria-label="Wann">
      <option value="datum"${r.art === "datum" ? " selected" : ""}>an einem Tag</option>
      <option value="feiertag"${r.art === "feiertag" ? " selected" : ""}>an gesetzlichen Feiertagen</option>
      <option value="wochentag"${r.art === "wochentag" ? " selected" : ""}>jeden …</option></select>
    <input class="zs-tag${r.art === "datum" ? "" : " hidden"}" value="${esc(tag)}" placeholder="TT.MM." maxlength="6" inputmode="numeric" aria-label="Tag (TT.MM.)">
    <select class="zs-wt${r.art === "wochentag" ? "" : " hidden"}" aria-label="Wochentag">${zs.wochentage.map((w, i) =>
      `<option value="${i}"${r.art === "wochentag" && String(r.wert) === String(i) ? " selected" : ""}>${w}</option>`).join("")}</select>
    <label class="zs-proz">+ <input class="zs-prozent" type="number" min="1" max="200" step="1" value="${esc(String(r.prozent))}" aria-label="Zuschlag in Prozent"> %</label>
    <button type="button" class="icon zs-weg" title="Zuschlag entfernen" aria-label="Zuschlag entfernen">✕</button></div>`;
}

function zsLeer() {
  if (!$$("#zs-liste .zs-zeile").length) $("#zs-liste").innerHTML = `<p class="mini-hinweis zs-leer">Noch keine Zuschläge – z. B. „Beispiele einfügen“.</p>`;
}

async function zuschlaegeLaden() {
  const karte = $("#zuschlag-karte");
  if (!karte) return;
  try {
    Object.assign(zs, await api("zuschlaege"));
  } catch (e) { return; }
  $("#zs-land").innerHTML = zs.laender.map(([k, n]) => `<option value="${k}"${k === zs.bundesland ? " selected" : ""}>${esc(n)}</option>`).join("");
  $("#zs-liste").innerHTML = zs.regeln.map(zsZeile).join("");
  zsLeer();
  $("#zs-status").textContent = "";
}

function zsSammeln() {
  return $$("#zs-liste .zs-zeile").map(z => {
    const art = $(".zs-art", z).value;
    const t = $(".zs-tag", z).value.trim().match(/^(\d{1,2})\.(\d{1,2})\.?$/);
    return { name: $(".zs-name", z).value.trim(), art, prozent: $(".zs-prozent", z).value,
      wert: art === "datum" ? (t ? `${t[2].padStart(2, "0")}-${t[1].padStart(2, "0")}` : $(".zs-tag", z).value) : art === "wochentag" ? $(".zs-wt", z).value : "" };
  });
}

$("#zuschlag-karte")?.addEventListener("click", async e => {
  if (e.target.closest("#zs-neu")) {
    $(".zs-leer")?.remove();
    $("#zs-liste").insertAdjacentHTML("beforeend", zsZeile());
    $("#zs-liste .zs-zeile:last-child .zs-name").focus();
  }
  if (e.target.closest("#zs-beispiele")) {
    $(".zs-leer")?.remove();
    const da = new Set(zsSammeln().map(r => r.name.toLowerCase()));
    $("#zs-liste").insertAdjacentHTML("beforeend", zs.vorschlaege.filter(v => !da.has(v.name.toLowerCase())).map(zsZeile).join(""));
  }
  const weg = e.target.closest(".zs-weg");
  if (weg) { weg.closest(".zs-zeile").remove(); zsLeer(); }
  if (e.target.closest("#zs-speichern")) {
    try {
      Object.assign(zs, await api("zuschlaege", { method: "PUT", body: { regeln: zsSammeln(), bundesland: $("#zs-land").value } }));
      $("#zs-liste").innerHTML = zs.regeln.map(zsZeile).join("");
      zsLeer();
      $("#zs-status").textContent = "✓ gespeichert";
      toast("Zuschläge gespeichert");
    } catch (err) { toast(err.message, true); }
  }
});
$("#zuschlag-karte")?.addEventListener("change", e => {
  const z = e.target.closest(".zs-zeile");
  if (z && e.target.classList.contains("zs-art")) {
    $(".zs-tag", z).classList.toggle("hidden", e.target.value !== "datum");
    $(".zs-wt", z).classList.toggle("hidden", e.target.value !== "wochentag");
  }
  $("#zs-status").textContent = "noch nicht gespeichert";
});
$("#zuschlag-karte")?.addEventListener("input", () => { $("#zs-status").textContent = "noch nicht gespeichert"; });
zuschlaegeLaden();
window.zuschlaegeLaden = zuschlaegeLaden;
