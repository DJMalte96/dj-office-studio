"use strict";
/* Seit 1.24: Preiskalkulator – eine Preisliste je Jahr (Angebote → Preiskalkulator, nur für dich).
   - Leistungen (Grundpreis + Überstunden, stundenweise, pauschal ohne Stunden), Extras, Zuschläge und Anfahrt je Jahr.
   - Es gilt das Jahr der Feier. Fehlt es, gilt das letzte Jahr davor (sonst das nächste danach).
   - Seit 1.29: „Neue Preise ab Monat“ verschiebt das Preisjahr (ab März: Feier im Februar 2028 → Preise 2027). 
   - Im Angebot und in der Rechnung: Preis-Vorschlag beim Rechnungsposten, „＋ Extra“, Anfahrt nach der Liste und
     „＋ Überstunden“ bei Rechnungen aus einem Angebot oder Vertrag. Geschriebene Belege ändern sich nie. */

const kalk = { daten: null, jahr: null, timer: 0, nr: 0, neu: false };
const KALK_ARTEN = { grund: "Grundpreis + Überstunden", stunde: "Stundenweise", fest: "Pauschal (egal wie lange)" };   // seit 1.27.1: Pauschal ohne Stunden

/* Eingabe „1.080,50“ oder „12,5“ oder „0.50“ → Zahl; leer → null */
function kalkZahl(v) {
  const t = String(v ?? "").trim().replace(/\s|€|%/g, "");
  if (!t) return null;
  const n = Number(t.includes(",") ? t.replace(/\./g, "").replace(",", ".") : t);
  return isFinite(n) ? n : NaN;
}
const kalkText = v => v === null || v === undefined || v === "" ? "" : String(Math.round(Number(v) * 100) / 100).replace(".", ",");
const kalkStd = h => String(h).replace(".", ",");
const kalkJahre = () => Object.keys(kalk.daten?.listen || {}).map(Number).sort((a, b) => a - b);
const KALK_MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
const kalkAbMonat = () => kalk.daten?.ab_monat || 1;
/* Seit 1.29: Preisjahr eines Tages („JJJJ-MM-TT“, leer = heute) – wie preisliste.preisjahr auf dem Server. */
function kalkPreisjahr(tag) {
  const n = new Date(), t = tag || `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, "0")}`, j = Number(t.slice(0, 4)), m = Number(t.slice(5, 7)) || 1;
  return m >= kalkAbMonat() ? j : j - 1;
}
const kalkDiesesJahr = () => kalkPreisjahr();
/* „1. März 2027 bis 29. Februar 2028“ */
function kalkZeitraum(jahr) {
  const m = kalkAbMonat(), ende = new Date(jahr + 1, m - 1, 0);
  return `1. ${KALK_MONATE[m - 1]} ${jahr} bis ${ende.getDate()}. ${KALK_MONATE[ende.getMonth()]} ${ende.getFullYear()}`;
}

/* Welches gespeicherte Jahr gilt? Wie preisliste.jahr_fuer auf dem Server. */
function kalkJahrFuer(jahr, jahre = kalkJahre()) {
  if (jahre.includes(jahr)) return jahr;
  const davor = jahre.filter(j => j < jahr), danach = jahre.filter(j => j > jahr);
  return davor.length ? Math.max(...davor) : danach.length ? Math.min(...danach) : null;
}
function kalkFuer(jahr) {
  if (!kalk.daten) return null;
  const j = kalkJahrFuer(Number(jahr));
  return j ? kalk.daten.listen[j] : kalk.daten.standard;
}

/* Preis einer Leistung für eine Dauer – angefangene halbe Stunden zählen voll (wie preisliste.preis_fuer). */
function kalkPreis(l, stunden) {
  if (l.art === "fest") return Math.round(l.preis * 100) / 100;   // seit 1.25: egal wie lange
  const h = Math.ceil(Math.max(Number(stunden) || 0, 0) * 2) / 2;
  if (l.art === "stunde") return Math.round(Math.max(h, l.stunden || 0) * l.preis * 100) / 100;
  const mehr = l.stunden ? Math.max(h - l.stunden, 0) : 0;
  return Math.round((l.preis + mehr * (l.weitere || 0)) * 100) / 100;
}
const kalkSatzUeber = l => l.art === "stunde" ? l.preis : l.weitere || 0;   // je weitere Stunde

/* Leistung ↔ Rechnungsposten: gewählt oder gleicher Name. */
function kalkTb(l) {
  const tbs = state.textbausteine || [];
  return (l.baustein && tbs.find(t => t.id === l.baustein)) || tbs.find(t => t.titel.trim().toLowerCase() === l.name.trim().toLowerCase()) || null;
}
function kalkPasst(l, text) {
  const tb = kalkTb(l);
  return tb ? tbPasst(tb, text) : !!l.name && text.toLowerCase().includes(l.name.toLowerCase());
}
function kalkLeistungZu(pos, liste) {
  if (!liste?.leistungen.length) return null;
  const tb = anlassDerPosition(pos), text = $(".beschreibung", pos).value;
  return (tb && liste.leistungen.find(l => kalkTb(l) === tb)) || liste.leistungen.find(l => l.name && kalkPasst(l, text)) || null;
}

async function kalkLaden() {
  try { kalk.daten = await api("preislisten"); } catch (e) { return; }
  extraKnopf();
}

// ======================= Seite =======================

function kalkVorjahr() {
  const j = kalkJahrFuer(kalk.jahr - 1, kalkJahre().filter(x => x < kalk.jahr));
  return j ? { jahr: j, liste: kalk.daten.listen[j] } : null;
}
const kalkGleich = (a, b) => a.name.trim().toLowerCase() === b.name.trim().toLowerCase();

function kalkSchnitt(l) {
  if (!l.name) return "–";
  const preise = gueltigeRechnungen().filter(r => r.rechnungsart !== "anzahlung")
    .flatMap(r => r.positionen.filter(p => !p.anzahlung_id && Number(p.preis) > 0 && kalkPasst(l, p.beschreibung)).map(p => Number(p.preis)));
  return preise.length ? `${euroGanz(auf10(preise.reduce((s, p) => s + p, 0) / preise.length))} (${preise.length}×)` : "–";
}

function kalkBeispiel(l) {
  if (l.preis === null || l.preis === undefined) return "";
  if (l.art === "fest") return `immer ${euroGanz(l.preis)}`;
  const h = l.art === "grund" ? (l.stunden || 4) + 2 : (l.stunden || 3) + 1;   // stundenweise: eine Stunde über dem Minimum
  return `${kalkStd(h)} Std. = ${euroGanz(kalkPreis(l, h))}`;
}

function kalkVjText(l, art) {
  const vj = kalkVorjahr();
  const alt = vj && vj.liste[art].find(x => kalkGleich(x, l));
  if (!alt) return { text: "–", hoch: false };
  if (art === "extras") return { text: euroCent(alt.preis).replace(",00 €", " €"), hoch: l.preis > alt.preis };
  const text = alt.art === "fest" ? euroGanz(alt.preis) : alt.art === "stunde" ? `${euroGanz(alt.preis)} je Std.` : alt.weitere ? `${euroGanz(alt.preis)} / ${euroGanz(alt.weitere)}` : euroGanz(alt.preis);
  return { text, hoch: l.preis > alt.preis || (l.weitere || 0) > (alt.weitere || 0) };
}

function kalkLeistungZeile(l) {
  const tbs = state.textbausteine || [];
  const zahl = (k, v, cls, label) => `<input class="${cls} kl-${k}" inputmode="decimal" value="${esc(kalkText(v))}" aria-label="${label}">`;
  const felder = l.art === "fest"
    ? `${zahl("preis", l.preis, "b", "Pauschalpreis")} <span>€ – egal wie lange</span>`
    : l.art === "stunde"
    ? `${zahl("preis", l.preis, "b", "Preis je Stunde")} <span>€ je Std., mind.</span> ${zahl("stunden", l.stunden, "h", "Mindeststunden")} <span>Std.</span>`
    : `${zahl("preis", l.preis, "b", "Grundpreis")} <span>€ inkl.</span>
       ${zahl("stunden", l.stunden, "h", "Stunden")} <span>Std., weitere</span> ${zahl("weitere", l.weitere, "b", "Preis je weitere Stunde")} <span>€</span>`;
  return `<tr class="kalk-l">
    <td><input class="kl-name" maxlength="60" value="${esc(l.name)}" placeholder="z. B. Hochzeit" aria-label="Name der Leistung">
      <select class="kl-tb" aria-label="Gehört zum Rechnungsposten"><option value="">Rechnungsposten: nach Name</option>${tbs.map(t =>
        `<option value="${t.id}"${l.baustein === t.id ? " selected" : ""}>Rechnungsposten: ${esc(t.titel)}</option>`).join("")}</select></td>
    <td><select class="kl-art" aria-label="Preisart">${Object.entries(KALK_ARTEN).map(([k, n]) => `<option value="${k}"${l.art === k ? " selected" : ""}>${n}</option>`).join("")}</select></td>
    <td><div class="kalk-felder">${felder}</div></td>
    <td class="kalk-bsp"></td><td class="num kalk-vj"></td><td class="num kalk-bisher"></td>
    <td><button type="button" class="icon kalk-weg" title="Leistung entfernen" aria-label="Leistung entfernen">✕</button></td></tr>`;
}

function kalkExtraZeile(e) {
  return `<tr class="kalk-e">
    <td><input class="ke-name" maxlength="60" value="${esc(e.name)}" placeholder="z. B. Lichtpaket" aria-label="Name des Extras"></td>
    <td><div class="kalk-felder"><input class="b ke-preis" inputmode="decimal" value="${esc(kalkText(e.preis))}" aria-label="Preis"> <span>€</span></div></td>
    <td><select class="ke-je" aria-label="Berechnet"><option value="pauschal">pauschal</option><option value="stunde"${e.je === "stunde" ? " selected" : ""}>je Stunde</option></select></td>
    <td><select class="ke-wahl" aria-label="Im Angebot"><option value="">normal</option><option value="1"${e.wahl ? " selected" : ""}>als Wahl-Position</option></select></td>
    <td class="num kalk-vj"></td>
    <td><button type="button" class="icon kalk-weg" title="Extra entfernen" aria-label="Extra entfernen">✕</button></td></tr>`;
}

function kalkZuschlagZeile(r) {
  const wt = kalk.daten.wochentage || [];
  const tag = r.art === "datum" && r.wert ? `${r.wert.slice(3, 5)}.${r.wert.slice(0, 2)}.` : "";
  return `<tr class="kalk-z">
    <td><input class="zs-name" maxlength="40" value="${esc(r.name)}" placeholder="z. B. Silvester" aria-label="Name des Zuschlags"></td>
    <td><div class="kalk-felder"><select class="zs-art" aria-label="Wann">
      <option value="datum"${r.art === "datum" ? " selected" : ""}>am Tag</option>
      <option value="feiertag"${r.art === "feiertag" ? " selected" : ""}>an gesetzlichen Feiertagen</option>
      <option value="wochentag"${r.art === "wochentag" ? " selected" : ""}>jeden</option></select>
      <input class="h zs-tag"${r.art === "datum" ? "" : " hidden"} value="${esc(tag)}" placeholder="TT.MM." maxlength="6" inputmode="numeric" aria-label="Tag (TT.MM.)">
      <select class="zs-wt"${r.art === "wochentag" ? "" : " hidden"} aria-label="Wochentag">${wt.map((w, i) =>
        `<option value="${i}"${r.art === "wochentag" && String(r.wert) === String(i) ? " selected" : ""}>${w}</option>`).join("")}</select></div></td>
    <td><div class="kalk-felder"><input class="h zs-prozent" inputmode="decimal" value="${esc(kalkText(r.prozent))}" aria-label="Zuschlag in Prozent"> <span>%</span></div></td>
    <td class="num kalk-vj"></td>
    <td><button type="button" class="icon kalk-weg" title="Zuschlag entfernen" aria-label="Zuschlag entfernen">✕</button></td></tr>`;
}

function kalkJahreZeigen() {
  const jahre = kalkJahre(), naechstes = jahre.length ? Math.max(...jahre) + 1 : kalkDiesesJahr();
  const chips = (jahre.length ? jahre : [kalk.jahr]).map(j =>
    `<button type="button" class="kalk-j${j === kalk.jahr ? " an" : ""}" data-kalk-jahr="${j}">${j}</button>`).join("");
  $("#kalk-jahre").innerHTML = `${chips}${jahre.length ? `<button type="button" class="small secondary" data-kalk-neu="${naechstes}">＋ ${naechstes}</button>` : ""}
    <label class="kalk-ab">Neue Preise gelten ab <select id="kalk-ab-monat" aria-label="Monat, ab dem die neuen Preise gelten">${KALK_MONATE.map((n, i) =>
      `<option value="${i + 1}"${i + 1 === kalkAbMonat() ? " selected" : ""}>${n}</option>`).join("")}</select></label>
    <small>${kalkAbMonat() === 1 ? `Es gilt das Jahr der Feier – eine Hochzeit im Juni ${kalk.jahr} bekommt die Preise ${kalk.jahr}.`
      : `Preise ${kalk.jahr} gelten für Feiern vom ${kalkZeitraum(kalk.jahr)} – eine Feier im ${KALK_MONATE[(kalkAbMonat() + 10) % 12]} ${kalk.jahr + 1} bekommt noch die Preise ${kalk.jahr}.`}</small>`;
}

function kalkZeigen() {
  const d = kalk.daten;
  if (!d) { $("#kalk-inhalt").innerHTML = `<p class="hint">Preisliste konnte nicht geladen werden.</p>`; return; }
  queueMicrotask(extraKnopf);   // seit 1.26: Preisblatt-Knopf passt zum gewählten Jahr
  const jahre = kalkJahre();
  if (kalk.jahr === null || (jahre.length && !jahre.includes(kalk.jahr)))
    kalk.jahr = jahre.includes(kalkDiesesJahr()) || !jahre.length ? kalkDiesesJahr() : kalkJahrFuer(kalkDiesesJahr());
  kalkJahreZeigen();
  const l = d.listen[kalk.jahr] || d.standard, vj = kalkVorjahr();
  const vjKopf = vj ? String(vj.jahr) : "Vorjahr";
  $("#kalk-inhalt").innerHTML = `
    ${jahre.length ? "" : `<p class="kalk-hinweis">Noch keine Preisliste gespeichert – trag deine Preise ein, dann wird daraus die Liste für ${kalk.jahr}.
      Anfahrt und Zuschläge sind aus deinen bisherigen Einstellungen übernommen.</p>`}
    <div class="kalk-abschnitt"><h3>Leistungen</h3><button type="button" class="small secondary" data-kalk-add="leistung">＋ Leistung</button></div>
    <div class="tabelle-scroll"><table class="kalk-tab" id="kalk-leistungen">
      <thead><tr><th>Leistung</th><th>Preisart</th><th>Preis</th><th>Beispiel</th><th class="num">${vjKopf}</th><th class="num" title="Was du laut deinen Rechnungen bisher im Schnitt genommen hast">Schnitt bisher</th><th></th></tr></thead>
      <tbody>${l.leistungen.map(kalkLeistungZeile).join("")}</tbody></table></div>
    ${l.leistungen.length ? "" : `<p class="mini-hinweis kalk-leer">Noch keine Leistungen – z. B. Hochzeit mit Grundpreis + Überstunden, DJ stundenweise oder ein Kofferjob pauschal.</p>`}

    <div class="kalk-abschnitt"><div><h3>Extras</h3><p class="hint">Mit „＋ Extra“ im Angebot und in der Rechnung – als Wahl-Position steht es im Angebot zum Ankreuzen.</p></div>
      <button type="button" class="small secondary" data-kalk-add="extra">＋ Extra</button></div>
    <div class="tabelle-scroll"><table class="kalk-tab" id="kalk-extras">
      <thead><tr><th>Extra</th><th>Preis</th><th>berechnet</th><th>im Angebot</th><th class="num">${vjKopf}</th><th></th></tr></thead>
      <tbody>${l.extras.map(kalkExtraZeile).join("")}</tbody></table></div>

    <div class="kalk-abschnitt"><div><h3>Zuschläge für besondere Termine</h3>
      <p class="hint">Kommt im Angebot und in der Rechnung automatisch als eigene Zeile dazu, sobald der Tag der Feier passt – mit ✕ entfernst du sie wieder. Passen mehrere, gilt der höchste.</p></div>
      <span class="kalk-knoepfe"><button type="button" class="small secondary" data-kalk-add="beispiele">Beispiele einfügen</button>
      <button type="button" class="small secondary" data-kalk-add="zuschlag">＋ Zuschlag</button></span></div>
    <div class="tabelle-scroll"><table class="kalk-tab" id="kalk-zuschlaege">
      <thead><tr><th>Name</th><th>Wann</th><th>Zuschlag</th><th class="num">${vjKopf}</th><th></th></tr></thead>
      <tbody>${l.zuschlaege.map(kalkZuschlagZeile).join("")}</tbody></table></div>
    <label class="kalk-land">Gesetzliche Feiertage für <select id="kalk-land">${(d.laender || []).map(([k, n]) =>
      `<option value="${k}"${k === d.bundesland ? " selected" : ""}>${esc(n)}</option>`).join("")}</select></label>

    <div class="kalk-abschnitt"><div><h3>Anfahrt</h3>
      <p class="hint">Mit „＋ Anfahrt“: Entfernung zum Veranstaltungsort (Karte oder von Hand) × Preis je km. Das ist der Preis für den Kunden – unabhängig von der Kilometerpauschale in deiner EÜR.</p></div></div>
    <table class="kalk-tab kalk-anfahrt" id="kalk-anfahrt"><tbody>
      <tr><td>Preis je km</td><td><div class="kalk-felder"><input class="b ka-satz" inputmode="decimal" value="${esc(kalkText(l.anfahrt.satz))}" aria-label="Preis je Kilometer"> <span>€</span></div></td><td class="num kalk-vj" data-vj="satz"></td></tr>
      <tr><td>Freikilometer</td><td><div class="kalk-felder"><input class="h ka-frei" inputmode="numeric" value="${esc(String(l.anfahrt.frei_km || 0))}" aria-label="Freikilometer"> <span>km</span></div></td><td class="num kalk-vj" data-vj="frei"></td></tr>
      <tr><td>Gerechnet wird</td><td><select class="ka-hin" aria-label="Strecke"><option value="1">hin und zurück</option><option value=""${l.anfahrt.hin_rueck ? "" : " selected"}>nur die einfache Strecke</option></select></td>
        <td class="kalk-bsp" id="kalk-anf-bsp"></td></tr></tbody></table>
    <p class="kalk-fuss">${d.listen[kalk.jahr] ? `<button type="button" class="link-btn" data-kalk-loeschen="${kalk.jahr}">Preisliste ${kalk.jahr} löschen</button>` : ""}</p>`;
  kalkRechnen();
}

/* Beispiel-, Vorjahr- und Schnitt-Spalten neu rechnen – ohne die Eingabefelder anzufassen. */
function kalkRechnen() {
  const l = kalkSammeln(), vj = kalkVorjahr();
  $$("#kalk-leistungen tbody tr").forEach((tr, i) => {
    const x = l.leistungen[i];
    $(".kalk-bsp", tr).textContent = kalkBeispiel(x);
    const v = kalkVjText(x, "leistungen");
    $(".kalk-vj", tr).textContent = v.text;
    $(".kalk-vj", tr).classList.toggle("hoch", v.hoch);
    $(".kalk-bisher", tr).textContent = kalkSchnitt(x);
  });
  $$("#kalk-extras tbody tr").forEach((tr, i) => {
    const v = kalkVjText(l.extras[i], "extras");
    $(".kalk-vj", tr).textContent = v.text;
    $(".kalk-vj", tr).classList.toggle("hoch", v.hoch);
  });
  $$("#kalk-zuschlaege tbody tr").forEach((tr, i) => {
    const alt = vj && vj.liste.zuschlaege.find(x => kalkGleich(x, l.zuschlaege[i]));
    $(".kalk-vj", tr).textContent = alt ? `${kalkText(alt.prozent)} %` : "–";
  });
  const a = l.anfahrt, alt = vj?.liste.anfahrt;
  const vjSatz = $('#kalk-anfahrt [data-vj="satz"]'), vjFrei = $('#kalk-anfahrt [data-vj="frei"]');
  if (vjSatz) vjSatz.textContent = alt ? `${vj.jahr}: ${euroCent(alt.satz)}` : "";
  if (vjFrei) vjFrei.textContent = alt ? `${vj.jahr}: ${alt.frei_km} km` : "";
  const bsp = $("#kalk-anf-bsp");
  if (bsp) {
    const km = a.hin_rueck ? 90 : 45, mehr = Math.max(km - (a.frei_km || 0), 0);
    bsp.textContent = `Beispiel: 45 km einfach → ${a.hin_rueck ? "90 km" : "45 km"}${a.frei_km ? ` − ${a.frei_km} frei = ${mehr} km` : ""} × ${euroCent(a.satz || 0)} = ${euroCent(mehr * (a.satz || 0))}`;
  }
}

function kalkSammeln() {
  const zahl = (tr, sel) => { const f = $(sel, tr), v = f ? kalkZahl(f.value) : null; return Number.isNaN(v) ? null : v; };
  return {
    leistungen: $$("#kalk-leistungen tbody tr").map(tr => ({ name: $(".kl-name", tr).value.trim(), art: $(".kl-art", tr).value,
      preis: zahl(tr, ".kl-preis"), stunden: zahl(tr, ".kl-stunden") ?? 0, weitere: zahl(tr, ".kl-weitere"),
      baustein: Number($(".kl-tb", tr).value) || null })),
    extras: $$("#kalk-extras tbody tr").map(tr => ({ name: $(".ke-name", tr).value.trim(), preis: zahl(tr, ".ke-preis"),
      je: $(".ke-je", tr).value, wahl: !!$(".ke-wahl", tr).value })),
    zuschlaege: $$("#kalk-zuschlaege tbody tr").map(tr => {
      const art = $(".zs-art", tr).value, t = $(".zs-tag", tr).value.trim().match(/^(\d{1,2})\.(\d{1,2})\.?$/);
      return { name: $(".zs-name", tr).value.trim(), art, prozent: zahl(tr, ".zs-prozent"),
        wert: art === "datum" ? (t ? `${t[2].padStart(2, "0")}-${t[1].padStart(2, "0")}` : $(".zs-tag", tr).value) : art === "wochentag" ? $(".zs-wt", tr).value : "" };
    }),
    anfahrt: { satz: zahl(document, ".ka-satz") ?? 0, frei_km: zahl(document, ".ka-frei") ?? 0, hin_rueck: !!$(".ka-hin")?.value },
  };
}

function kalkStatus(text, fehler = false) {
  const s = $("#kalk-status");
  s.textContent = text;
  s.classList.toggle("fehler", fehler);
}

/* Automatisch speichern – kurz nach der letzten Eingabe. */
function kalkMerken(sofort = false) {
  clearTimeout(kalk.timer);
  kalkStatus("wird gespeichert …");
  kalk.timer = setTimeout(kalkSpeichern, sofort ? 0 : 700);
}
async function kalkSpeichern() {
  const nr = ++kalk.nr, jahr = kalk.jahr;
  try {
    const d = await api(`preislisten/${jahr}`, { method: "PUT", body: { liste: kalkSammeln(), bundesland: $("#kalk-land")?.value || "" } });
    if (nr !== kalk.nr) return;   // inzwischen weitergetippt
    const neuAngelegt = !kalk.daten.listen[jahr];
    kalk.daten = d;
    extraKnopf();
    kalkStatus(`✓ Preise ${jahr} gespeichert`);
    if (neuAngelegt) {   // erste Liste: nur Jahre und Fuß auffrischen – die Eingabefelder (und der Fokus) bleiben
      kalkJahreZeigen();
      $(".kalk-hinweis")?.remove();
      $(".kalk-fuss").innerHTML = `<button type="button" class="link-btn" data-kalk-loeschen="${jahr}">Preisliste ${jahr} löschen</button>`;
    }
  } catch (e) {
    if (nr === kalk.nr) kalkStatus(`Noch nicht gespeichert: ${e.message}`, true);
  }
}

async function kalkTab() {
  if (!state.rechnungen) { try { state.rechnungen = await api("rechnungen"); } catch (e) { /* Schnitt bleibt leer */ } }
  await kalkLaden();
  kalkZeigen();
  kalkStatus("");
}

const kalkKarte = $("#kalk-karte");
kalkKarte.addEventListener("input", e => {
  if (!e.target.closest("#kalk-inhalt")) return;
  kalkRechnen();
  kalkMerken();
});
kalkKarte.addEventListener("change", async e => {
  if (e.target.id === "kalk-ab-monat") {   // seit 1.29: Preisjahr verschieben
    try {
      kalk.daten = await api("preislisten/ab-monat", { method: "PUT", body: { ab_monat: Number(e.target.value) } });
      kalkJahreZeigen(); extraKnopf();
      kalkStatus(`✓ Neue Preise gelten ab ${KALK_MONATE[kalkAbMonat() - 1]}`);
    } catch (err) { toast(err.message, true); }
    return;
  }
  if (!e.target.closest("#kalk-inhalt")) return;
  if (e.target.matches(".kl-art")) {   // andere Preisart: Felder der Zeile neu aufbauen
    const tr = e.target.closest("tr"), l = kalkSammeln().leistungen[$$("#kalk-leistungen tbody tr").indexOf(tr)];
    tr.outerHTML = kalkLeistungZeile({ ...l, art: e.target.value });
  }
  if (e.target.matches(".zs-art")) {
    const tr = e.target.closest("tr");
    $(".zs-tag", tr).hidden = e.target.value !== "datum";
    $(".zs-wt", tr).hidden = e.target.value !== "wochentag";
  }
  kalkRechnen();
  kalkMerken();
});
kalkKarte.addEventListener("click", async e => {
  const j = e.target.closest("[data-kalk-jahr]");
  if (j) { clearTimeout(kalk.timer); if ($("#kalk-status").textContent.startsWith("wird")) await kalkSpeichern();
    kalk.jahr = Number(j.dataset.kalkJahr); $("#kalk-neu").hidden = true; kalkZeigen(); kalkStatus(""); return; }
  const neu = e.target.closest("[data-kalk-neu]");
  if (neu) return kalkNeuFragen(Number(neu.dataset.kalkNeu));
  if (e.target.closest("[data-kalk-neu-ab]")) { $("#kalk-neu").hidden = true; return; }
  if (e.target.closest("[data-kalk-neu-ok]")) return kalkNeuAnlegen();
  const add = e.target.closest("[data-kalk-add]");
  if (add) {
    const was = add.dataset.kalkAdd;
    $(".kalk-leer")?.remove();
    if (was === "leistung") $("#kalk-leistungen tbody").insertAdjacentHTML("beforeend", kalkLeistungZeile({ name: "", art: "grund", preis: null, stunden: 5, weitere: null }));
    if (was === "extra") $("#kalk-extras tbody").insertAdjacentHTML("beforeend", kalkExtraZeile({ name: "", preis: null, je: "pauschal", wahl: true }));
    if (was === "zuschlag") $("#kalk-zuschlaege tbody").insertAdjacentHTML("beforeend", kalkZuschlagZeile({ name: "", art: "datum", wert: "", prozent: "" }));
    if (was === "beispiele") {
      const da = new Set(kalkSammeln().zuschlaege.map(r => r.name.toLowerCase()));
      $("#kalk-zuschlaege tbody").insertAdjacentHTML("beforeend", kalk.daten.vorschlaege.filter(v => !da.has(v.name.toLowerCase())).map(kalkZuschlagZeile).join(""));
      kalkMerken(true);
    }
    const tr = $(`#kalk-${{ leistung: "leistungen", extra: "extras", zuschlag: "zuschlaege" }[was]} tbody tr:last-child`);
    $("input", tr || document.createElement("tr"))?.focus();
    kalkRechnen();
    return;
  }
  const weg = e.target.closest(".kalk-weg");
  if (weg) { weg.closest("tr").remove(); kalkRechnen(); kalkMerken(true); return; }
  const lo = e.target.closest("[data-kalk-loeschen]");
  if (lo && confirm(`Preisliste ${lo.dataset.kalkLoeschen} löschen?\n\nGeschriebene Angebote und Rechnungen bleiben, wie sie sind. Für Feiern in ${lo.dataset.kalkLoeschen} gilt dann die Liste des Jahres davor.`)) {
    try {
      kalk.daten = await api(`preislisten/${lo.dataset.kalkLoeschen}`, { method: "DELETE" });
      kalk.jahr = null;
      extraKnopf();
      kalkZeigen();
      toast(`Preisliste ${lo.dataset.kalkLoeschen} gelöscht`);
    } catch (err) { toast(err.message, true); }
  }
});

function kalkNeuFragen(jahr) {
  const von = kalkJahrFuer(jahr);
  const box = $("#kalk-neu");
  box.innerHTML = `<b>Preise ${jahr}</b> – aus ${von} übernehmen, alle Preise um
    <input id="kalk-prozent" inputmode="decimal" value="5" aria-label="Erhöhung in Prozent"> % erhöhen und auf
    <select id="kalk-runden" aria-label="Rundung"><option value="0">den Cent genau</option><option value="1">volle Euro</option>
      <option value="5" selected>volle 5 €</option><option value="10">volle 10 €</option></select> runden.
    <button type="button" class="small" data-kalk-neu-ok="${jahr}">Preise ${jahr} anlegen</button>
    <button type="button" class="small secondary" data-kalk-neu-ab>Abbrechen</button>
    <span class="mini-hinweis">Zuschläge und Anfahrt werden übernommen, wie sie sind. Danach kannst du jeden Preis einzeln ändern.</span>`;
  box.hidden = false;
  $("#kalk-prozent").select();
}
async function kalkNeuAnlegen() {
  const jahr = Number($("[data-kalk-neu-ok]").dataset.kalkNeuOk);
  try {
    kalk.daten = await api(`preislisten/${jahr}/neu`, { method: "POST",
      body: { prozent: kalkZahl($("#kalk-prozent").value) ?? 0, runden: Number($("#kalk-runden").value) } });
    kalk.jahr = jahr;
    $("#kalk-neu").hidden = true;
    kalkZeigen();
    kalkStatus(`✓ Preise ${jahr} angelegt`);
  } catch (err) { toast(err.message, true); }
}

// ======================= Angebot & Rechnung =======================

const kalkJahrDerFeier = () => kalkPreisjahr(veranstaltungAm({ positionen: posDaten() }));
function kalkAnfahrt() {
  const l = kalkFuer(kalkJahrDerFeier());
  return l ? l.anfahrt : { satz: state.absender?.anfahrt_satz, frei_km: state.absender?.anfahrt_frei_km, hin_rueck: state.absender?.anfahrt_hin_rueck };
}

const kalkPosJahr = pos => kalkPreisjahr($(".lieferdatum", pos).value || veranstaltungAm({ positionen: posDaten() }));
const kalkSonder = pos => pos.dataset.anzahlung || pos.classList.contains("zuschlag") || pos.classList.contains("nachlass") || pos.dataset.extra || pos.dataset.ueber;

/* Für den Preis-Spickzettel (app.js): Preis laut Preisliste für diese Position. */
function kalkVorschlag(pos) {
  if (!kalk.daten || kalkSonder(pos) || !(ra.modus === "normal" || ra.modus === "schluss")) return null;
  const jahr = kalkPosJahr(pos), liste = kalkFuer(jahr), l = kalkLeistungZu(pos, liste);
  if (!l) return null;
  const h = hoursBetween($(".von", pos).value, $(".bis", pos).value) || stundenIm($(".beschreibung", pos).value);
  const gilt = kalkJahrFuer(jahr) || jahr;
  const fest = l.art === "fest";
  const satz = fest ? `${euroGanz(l.preis)} pauschal` : l.art === "stunde" ? `${euroGanz(l.preis)} je Std.${l.stunden ? `, mind. ${kalkStd(l.stunden)} Std.` : ""}`
    : `${euroGanz(l.preis)}${l.stunden ? ` inkl. ${kalkStd(l.stunden)} Std.` : ""}${l.weitere ? `, weitere ${euroGanz(l.weitere)}` : ""}`;
  return { preis: kalkPreis(l, h || 0), h: fest ? null : h, text: `Preisliste ${gilt}: ${l.name} ${satz}` };
}
function kalkZeile(pos) {
  const v = kalkVorschlag(pos);
  if (!v) return "";
  return `<b>${esc(v.text.split(":")[0])}:</b>${esc(v.text.slice(v.text.indexOf(":") + 1))} → ${v.h ? `für ${kalkStd(Math.ceil(v.h * 2) / 2)} Std. ` : ""}`
    + `<button type="button" class="spick-preis" data-preis="${v.preis}" title="Als Preis übernehmen">${euroGanz(v.preis)}</button>`;
}

/* Preis vorschlagen, sobald Rechnungsposten oder Uhrzeiten gewählt sind – ein selbst eingetragener Preis bleibt. */
function kalkPreisSetzen(pos) {
  const v = kalkVorschlag(pos), feld = $(".preis", pos);
  if (!v || !v.preis) return;
  if (feld.value !== "" && Number(feld.value) !== Number(pos.dataset.kalkPreis)) return;
  feld.value = v.preis.toFixed(2);
  pos.dataset.kalkPreis = v.preis;
  updateTotal();
  spickzettel(pos);
}
$("#positionen").addEventListener("input", e => { if (e.target.matches(".von, .bis")) kalkPreisSetzen(e.target.closest(".pos")); });
$("#positionen").addEventListener("change", e => { if (e.target.matches(".tb, .lieferdatum")) kalkPreisSetzen(e.target.closest(".pos")); });

// ---------- ＋ Extra ----------

function extraKnopf() {
  const knopf = $("#extra-add");
  if (knopf) knopf.hidden = !kalkJahre().some(j => kalk.daten.listen[j].extras.length);
  const mitLeistung = kalkJahre().some(j => kalk.daten.listen[j].leistungen.some(l => l.name));   // seit 1.25: Schnell-Angebot
  $$("[data-schnell]").forEach(b => { b.hidden = !mitLeistung; });
  const pb = $("#pb-oeffnen");   // seit 1.26: Preisblatt – sobald das gewählte Jahr etwas zum Zeigen hat
  if (pb) pb.hidden = !pbListe();
}

// ---------- Preisblatt für Kunden (seit 1.26) ----------

function pbListe() {
  const l = kalk.jahr && kalk.daten?.listen?.[kalk.jahr];
  return l && (l.leistungen.some(x => x.name) || l.extras.some(x => x.name)) ? l : null;
}
function pbOeffnen() {
  const l = pbListe();
  if (!l) return;
  $("#pb-jahr").textContent = String(kalk.jahr);
  $("#pb-titel").value = `Preise ${kalk.jahr}`;
  const zeile = (feld, i, x, text) => `<label class="check"><input type="checkbox" data-pb="${feld}" data-i="${i}" checked> ${esc(x.name)} <small class="hint">${esc(text)}</small></label>`;
  const preis = v => `${kalkText(v)} €`;
  const lText = x => x.art === "fest" ? `${preis(x.preis)} pauschal` : x.art === "stunde" ? `${preis(x.preis)} je Std.` : preis(x.preis);
  const an = l.anfahrt || {};
  $("#pb-wahl").innerHTML = (l.leistungen.some(x => x.name) ? `<fieldset><legend>Leistungen</legend>${l.leistungen.map((x, i) => x.name ? zeile("leistungen", i, x, lText(x)) : "").join("")}</fieldset>` : "")
    + (l.extras.some(x => x.name) ? `<fieldset><legend>Extras</legend>${l.extras.map((x, i) => x.name ? zeile("extras", i, x, preis(x.preis) + (x.je === "stunde" ? " je Std." : "")) : "").join("")}</fieldset>` : "")
    + `<fieldset><legend>Außerdem</legend>`
    + (l.zuschlaege.length ? `<label class="check"><input type="checkbox" id="pb-zuschlaege" checked> Zuschläge <small class="hint">${esc(l.zuschlaege.map(z => z.name).join(", "))}</small></label>` : "")
    + (an.satz ? `<label class="check"><input type="checkbox" id="pb-anfahrt" checked> Anfahrt <small class="hint">${Number(an.satz).toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} € je km${an.frei_km ? `, ${an.frei_km} km frei` : ""}</small></label>` : "")
    + `</fieldset>`;
  $("#pb-dialog").showModal();
}
$("#pb-oeffnen").addEventListener("click", async () => {
  if ($("#kalk-status").textContent.startsWith("wird")) { clearTimeout(kalk.timer); await kalkSpeichern(); }   // erst speichern
  pbOeffnen();
});
$("#pb-zu").addEventListener("click", () => $("#pb-dialog").close());
$("#pb-pdf").addEventListener("click", () => {
  const wahl = feld => $$(`#pb-wahl [data-pb="${feld}"]`).filter(c => c.checked).map(c => Number(c.dataset.i));
  const body = { titel: $("#pb-titel").value, hinweis: $("#pb-hinweis").value, leistungen: wahl("leistungen"), extras: wahl("extras"),
    zuschlaege: !!$("#pb-zuschlaege")?.checked, anfahrt: !!$("#pb-anfahrt")?.checked };
  const jahr = kalk.jahr;
  openPdf(async () => {
    const res = await fetch(`api/preislisten/${jahr}/blatt`, { method: "POST", headers: { ...SCHUTZ, "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!res.ok) { let d = null; try { d = await res.json(); } catch { /* kein JSON */ } throw new Error(d?.error || `Fehler ${res.status}`); }
    return res.blob();
  }, `Preisblatt_${jahr}.pdf`);
  $("#pb-dialog").close();
});
const kalkStundenDerFeier = () => Math.max(0, ...$$("#positionen .pos").filter(p => !kalkSonder(p))
  .map(p => hoursBetween($(".von", p).value, $(".bis", p).value) || stundenIm($(".beschreibung", p).value) || 0));

$("#extra-add").addEventListener("click", () => {
  const jahr = kalkJahrDerFeier(), liste = kalkFuer(jahr), h = kalkStundenDerFeier();
  $("#extra-jahr").textContent = `Preise ${kalkJahrFuer(jahr) || jahr}${h ? ` · Feier ${kalkStd(h)} Std.` : ""}${istAngebot() ? " · Wahl-Positionen stehen im Angebot zum Ankreuzen" : ""}`;
  $("#extra-liste").innerHTML = (liste?.extras || []).map((x, i) => `<button type="button" class="extra-wahl" data-extra="${i}">
    <b>${esc(x.name)}</b><span>${euroCent(x.preis)}${x.je === "stunde" ? " je Std." : ""}${istAngebot() && x.wahl ? " · Wahl-Position" : ""}</span></button>`).join("")
    || `<p class="hint">Für ${jahr} gibt es keine Extras – du legst sie im Preiskalkulator an.</p>`;
  $("#extra-dialog").showModal();
});
$("#extra-dialog").addEventListener("click", e => {
  if (e.target.closest("[data-extra-zu]")) return $("#extra-dialog").close();
  const b = e.target.closest("[data-extra]");
  if (!b) return;
  const x = kalkFuer(kalkJahrDerFeier()).extras[Number(b.dataset.extra)], h = kalkStundenDerFeier();
  kalkExtraPosition(x, h);
  $("#extra-dialog").close();
  toast(x.je === "stunde" && !h ? `${x.name}: keine Uhrzeiten gefunden – bitte Stunden und Preis anpassen` : `${x.name} hinzugefügt`);
});
const kalkExtraPreis = (x, h) => x.je === "stunde" && h ? Math.round(x.preis * h * 100) / 100 : x.preis;
function kalkExtraPosition(x, h, lieferdatum) {
  const jeStd = x.je === "stunde";
  const pos = addPosition({ beschreibung: jeStd && h ? `${x.name} – ${kalkStd(h)} Std. à ${euroCent(x.preis)}` : x.name,
    preis: kalkExtraPreis(x, h).toFixed(2), optional: istAngebot() && x.wahl, lieferdatum });
  pos.dataset.extra = "1";
  const leer = $$("#positionen .pos").filter(p => p !== pos && !$(".beschreibung", p).value.trim() && !$(".preis", p).value);
  leer.forEach(p => p.remove());
  $("#positionen .pos.zuschlag, #positionen .pos.nachlass, #positionen .pos.abzug")?.before(pos);
  updateTotal();
  return pos;
}

// ---------- ＋ Überstunden (Rechnung aus Angebot oder Vertrag) ----------

const ueZeit = t => (t || "").match(/(\d{1,2}:\d{2}) Uhr bis (\d{1,2}:\d{2}) Uhr/);
function ueLeiste() {
  return `<span class="ue-bis-feld">Länger gespielt? bis <input type="time" id="ue-bis" aria-label="Tatsächliches Ende"></span>
    <button type="button" class="small secondary" data-rv-pos="ueberstunden">＋ Überstunden</button>`;
}
function ueberstundenHinzu() {
  const pos = $$("#positionen .pos").find(p => !kalkSonder(p) && ueZeit($(".beschreibung", p).value))
    || $$("#positionen .pos").find(p => !kalkSonder(p) && $(".beschreibung", p).value.trim());
  const bis = $("#ue-bis")?.value, plan = pos && ueZeit($(".beschreibung", pos).value);
  let n = 1;
  if (plan) {
    if (!bis) { $("#ue-bis").focus(); return toast(`Bitte eintragen, bis wann du gespielt hast (geplant bis ${plan[2]} Uhr)`, true); }
    const mehr = hoursBetween(plan[2].padStart(5, "0"), bis);
    if (!mehr || mehr > 12) return toast(`Das Ende liegt nicht nach dem geplanten Ende (${plan[2]} Uhr)`, true);
    n = Math.ceil(mehr * 2) / 2;
  }
  const l = pos && kalkLeistungZu(pos, kalkFuer(kalkPosJahr(pos))), satz = l ? kalkSatzUeber(l) : 0;
  const std = `${kalkStd(n)} weitere ${n === 1 ? "Stunde" : "Stunden"}`;
  const neu = rvPosition({ beschreibung: `Überstunden – ${std}${plan && bis ? ` (bis ${shortTime(bis)} Uhr)` : ""}${satz ? ` à ${euroCent(satz)}` : ""}`,
    preis: satz ? (n * satz).toFixed(2) : "" });
  neu.dataset.ueber = "1";
  updateTotal();
  if (!satz) { $(".preis", neu).focus(); toast("Kein Preis für weitere Stunden in der Preisliste – bitte Preis eintragen"); }
  else toast(`Überstunden hinzugefügt: ${std} à ${euroCent(satz)} – mit ✕ wieder entfernen`);
}

// ---------- Seit 1.25: Schnell-Angebot aus der Preisliste ----------

const sa = { nr: 0, zuschlag: null };
const saListe = () => kalkFuer(kalkPreisjahr($("#sa-datum").value));
const saLeistung = () => saListe()?.leistungen.filter(l => l.name)[Number($("#sa-leistung").value)] || null;
function saPlusStunden(von, h) {
  const [s, m] = von.split(":").map(Number), min = (s * 60 + m + Math.round(h * 60)) % (24 * 60);
  return `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(min % 60).padStart(2, "0")}`;
}

function saOeffnen() {
  if (!kalk.daten) return toast("Preisliste wird noch geladen – bitte gleich noch einmal", true);
  $("#sa-datum").value = "";
  $("#sa-von").value = "18:00";
  $("#sa-bis").value = "";
  sa.zuschlag = null;
  saLeistungen();
  $("#schnell-dialog").showModal();
  $("#sa-datum").focus();
}

/* Leistungen und Extras der Liste, die für den Tag der Feier gilt. Gewählte Leistung bleibt (nach Name). */
function saLeistungen() {
  const liste = saListe(), vorher = saLeistung()?.name;
  const ls = (liste?.leistungen || []).filter(l => l.name);
  $("#sa-leistung").innerHTML = ls.map((l, i) => `<option value="${i}"${l.name === vorher ? " selected" : ""}>${esc(l.name)}</option>`).join("");
  const da = new Set($$("#sa-extras input:checked").map(x => x.dataset.name));
  $("#sa-extras").innerHTML = (liste?.extras || []).filter(x => x.name).map((x, i) => `<label class="sp-check"><input type="checkbox" data-sa-extra="${i}" data-name="${esc(x.name)}"${da.has(x.name) ? " checked" : ""}>
    <span>${esc(x.name)} <b>${euroCent(x.preis)}${x.je === "stunde" ? " je Std." : ""}</b>${x.wahl ? " <small>· im Angebot zum Ankreuzen</small>" : ""}</span></label>`).join("");
  $("#sa-extras-feld").hidden = !$("#sa-extras").children.length;
  saZeitFelder(true);
}

function saZeitFelder(bisSetzen) {
  const l = saLeistung(), fest = !l || l.art === "fest";
  $("#sa-zeit").hidden = fest;
  if (!fest && bisSetzen && $("#sa-von").value && !$("#sa-bis").value && l.stunden) $("#sa-bis").value = saPlusStunden($("#sa-von").value, l.stunden);
  saRechnen();
}

const saStunden = () => { const l = saLeistung(); return l && l.art !== "fest" ? hoursBetween($("#sa-von").value, $("#sa-bis").value) || 0 : 0; };
const saExtras = () => { const liste = saListe(); return $$("#sa-extras input:checked").map(x => liste.extras.filter(e => e.name)[Number(x.dataset.saExtra)]).filter(Boolean); };

async function saRechnen() {
  const l = saLeistung(), liste = saListe(), datum = $("#sa-datum").value;
  if (!l) { $("#sa-summe").innerHTML = `<p class="hint">Für dieses Jahr gibt es noch keine Leistungen in der Preisliste.</p>`; $("#sa-ok").disabled = true; return; }
  $("#sa-ok").disabled = false;
  const h = saStunden(), preis = kalkPreis(l, h), extras = saExtras();
  const fest = extras.filter(x => !x.wahl), wahl = extras.filter(x => x.wahl);
  const nr = ++sa.nr;
  if (/^\d{4}-\d{2}-\d{2}$/.test(datum)) {
    try { sa.zuschlag = (await api(`zuschlag?datum=${encodeURIComponent(datum)}`)).zuschlag; } catch (e) { sa.zuschlag = null; }
    if (nr !== sa.nr) return;
  } else sa.zuschlag = null;
  const basis = preis + fest.reduce((s, x) => s + kalkExtraPreis(x, h), 0);
  const zuschlag = sa.zuschlag ? Math.round(basis * sa.zuschlag.prozent) / 100 : 0;
  const zeile = (t, b, cls = "") => `<tr${cls ? ` class="${cls}"` : ""}><td>${t}</td><td class="num">${b}</td></tr>`;
  $("#sa-summe").innerHTML = `<table class="sa-tab"><tbody>
    ${zeile(`${esc(l.name)}${l.art === "fest" ? " (pauschal)" : h ? ` – ${kalkStd(Math.ceil(h * 2) / 2)} Std.` : ""}`, euroCent(preis))}
    ${fest.map(x => zeile(esc(x.name), euroCent(kalkExtraPreis(x, h)))).join("")}
    ${sa.zuschlag ? zeile(esc(zsText(sa.zuschlag)), euroCent(zuschlag)) : ""}
    ${zeile("Summe", euroCent(basis + zuschlag), "summe")}
    ${wahl.map(x => zeile(`${esc(x.name)} <small>zur Wahl</small>`, `+ ${euroCent(kalkExtraPreis(x, h))}`, "wahl")).join("")}
    </tbody></table><p class="mini-hinweis">Nach deiner Preisliste ${kalkJahrFuer(kalkPreisjahr(datum)) || kalkPreisjahr(datum)}.${l.art !== "fest" && !h
      ? ` Ohne Uhrzeiten rechnet die App mit ${l.stunden ? `den ${kalkStd(l.stunden)} Std. aus der Preisliste` : "dem Grundpreis"}.` : ""}</p>`;
}

async function saErstellen() {
  const datum = $("#sa-datum").value, l = saLeistung();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(datum)) { $("#sa-datum").focus(); return toast("Bitte den Tag der Feier eintragen", true); }
  if (!l) return;
  const von = $("#sa-von").value, bis = $("#sa-bis").value, h = saStunden(), extras = saExtras(), zeiten = l.art !== "fest" && von && bis;
  $("#schnell-dialog").close();
  await neuesAngebot();
  const pos = $("#positionen .pos");
  $(".lieferdatum", pos).value = datum;
  const tb = kalkTb(l);
  if (tb) {
    $(".tb", pos).value = String(tb.id);
    pos._tb = tb;
    updatePosMode(pos);
    if (zeiten && hasTimes(tb.text)) { $(".von", pos).value = von; $(".bis", pos).value = bis; }
    applyTb(pos);
    if (zeiten && !hasTimes(tb.text)) $(".beschreibung", pos).value += ` – ${shortTime(von)} Uhr bis ${shortTime(bis)} Uhr`;
  } else $(".beschreibung", pos).value = `${l.name}${zeiten ? ` – ${shortTime(von)} Uhr bis ${shortTime(bis)} Uhr` : ""}`;
  const preis = kalkPreis(l, h);
  $(".preis", pos).value = preis.toFixed(2);
  pos.dataset.kalkPreis = preis;
  extras.forEach(x => kalkExtraPosition(x, h, datum));
  updateTotal();
  spickzettel(pos);
  $(".lieferdatum", pos).dispatchEvent(new Event("change", { bubbles: true }));   // Zuschlag für besondere Termine
  if (typeof terminPruefen === "function") terminPruefen();
  $("#k-name").focus();
  toast("Angebot aus der Preisliste vorbereitet – noch Kunde und Ort eintragen, dann speichern");
}

$("#schnell-dialog").addEventListener("input", e => {
  if (e.target.matches("#sa-von")) $("#sa-bis").value = "";
  if (e.target.matches("#sa-von, #sa-bis")) return saZeitFelder(e.target.matches("#sa-von"));
  if (e.target.matches("[data-sa-extra]")) saRechnen();
});
$("#schnell-dialog").addEventListener("change", e => {
  if (e.target.matches("#sa-datum")) return saLeistungen();
  if (e.target.matches("#sa-leistung")) { $("#sa-bis").value = ""; return saZeitFelder(true); }
  if (e.target.matches("[data-sa-extra]")) saRechnen();
});
$("#sa-ok").addEventListener("click", saErstellen);
$("[data-sa-zu]").addEventListener("click", () => $("#schnell-dialog").close());
document.addEventListener("click", e => { if (e.target.closest("[data-schnell]")) saOeffnen(); });

// ---------- Seit 1.25: veraltete Preise in offenen Angeboten ----------

/* Leistung zu einer gespeicherten Position – wie kalkLeistungZu, nur aus dem Text. */
function kalkLeistungZuText(text, liste) {
  if (!liste?.leistungen.length || !text) return null;
  const tbs = state.textbausteine || [];
  const tb = tbs.find(t => tbMuster(t).test(text)) || tbs.find(t => tbPasst(t, text));
  return (tb && liste.leistungen.find(l => kalkTb(l) === tb)) || liste.leistungen.find(l => l.name && kalkPasst(l, text)) || null;
}

/* Offenes Angebot, für dessen Feier inzwischen eine neuere Preisliste gilt (als das Jahr des Angebots), und der Preis
   weicht deutlich ab (ab 5 % und 20 €) → [{name, ist, soll, jahr}]. Die Angebotspreise ändern sich dadurch nie. */
function kalkVeraltet(a) {
  if (!kalk.daten || !a || a.status !== "offen" || !a.datum) return [];
  const feier = veranstaltungAm(a) || a.datum, gilt = kalkJahrFuer(kalkPreisjahr(feier));
  if (!gilt || gilt <= kalkPreisjahr(a.datum)) return [];
  const liste = kalk.daten.listen[gilt];
  return (a.positionen || []).filter(p => !p.optional && !p.nachlass && !p.zuschlag && !p.anzahlung_id && Number(p.preis) > 0).flatMap(p => {
    const l = kalkLeistungZuText(p.beschreibung, liste);
    if (!l) return [];
    const ist = Number(p.preis), soll = kalkPreis(l, stundenIm(p.beschreibung) || 0);
    return soll > 0 && Math.abs(soll - ist) >= Math.max(20, ist * 0.05) ? [{ name: l.name, ist, soll, jahr: gilt }] : [];
  });
}

/* Vor dem Übernehmen in Rechnung oder Vertrag (wahl.js): kurzer Hinweis – true = weiter. */
function kalkVeraltetFragen(a) {
  const v = kalkVeraltet(a);
  if (!v.length) return true;
  const feier = veranstaltungAm(a);
  return confirm(`Angebot ${a.nummer} ist vom ${fmtDate(a.datum)}. ${feier ? `Für die Feier am ${fmtDate(feier)}` : "Inzwischen"} gilt deine Preisliste ${v[0].jahr}:\n\n`
    + v.map(x => `• ${x.name}: im Angebot ${euroCent(x.ist)}, laut Preisliste ${x.jahr} ${euroCent(x.soll)}`).join("\n")
    + "\n\nÜbernommen werden die Preise aus dem Angebot – so hat der Kunde es bekommen. Ändern kannst du sie danach noch.\n\nWeiter?");
}

document.addEventListener("click", e => { if (e.target.closest("[data-tab-sprung]")) showTab(e.target.closest("[data-tab-sprung]").dataset.tabSprung); });
kalkLaden();
