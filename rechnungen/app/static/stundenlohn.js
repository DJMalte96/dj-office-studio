/* Seit 1.19: Echter Stundenlohn je Auftritt (Finanzen, Kundenakte) und DATEV-Export (Einstellungen, EÜR & Export). */

const std = { daten: null, aktuell: null };
const AW_NAMEN = { spiel: "Spielzeit", vorbereitung: "Vorbereitung", aufbau: "Aufbau", abbau: "Abbau", fahrt: "Fahrt" };
const stdZahl = x => String(Math.round(Number(x) * 100) / 100).replace(".", ",");
const stdLesen = s => { const t = String(s ?? "").trim().replace(",", "."); return t === "" ? null : Number(t); };

async function stundenLaden(jahr) {
  try { std.daten = await api(`stundenlohn?jahr=${jahr}`); } catch (e) { return; }
  const d = std.daten, karte = $("#stunden-karte");
  karte.hidden = !d.auftritte.length;
  if (!d.auftritte.length) return;
  $("#stunden-schnitt").textContent = d.schnitt != null
    ? `Ø ${euro2(d.schnitt)} pro Stunde · ${d.auftritte.length} Auftritt${d.auftritte.length === 1 ? "" : "e"} · ${stdZahl(d.stunden)} Std.` : "";
  $("#stunden-body").innerHTML = d.auftritte.map(x => `<tr data-rid="${x.rechnung_id}">
      <td>${fmtDate(x.datum)}</td>
      <td>${esc(x.kunde)}${x.anlass ? `<br><small class="muted">${esc(x.anlass)}</small>` : ""}</td>
      <td class="num">${euro2(x.gage)}${x.fahrtkosten ? `<br><small class="muted">− ${euro2(x.fahrtkosten)} Fahrt</small>` : ""}</td>
      <td class="num" title="${esc(Object.entries(x.stunden).map(([k, v]) => `${AW_NAMEN[k]} ${stdZahl(v)}`).join(" · ") + (x.km && !x.eigen.includes("fahrt") ? (x.fahrzeit_route ? " · Fahrzeit laut Route" : " · Fahrzeit geschätzt (60 km/h)") : ""))}">${stdZahl(x.summe_stunden)}${x.geschaetzt.length ? `<br><small class="muted">teils geschätzt</small>` : ""}</td>
      <td class="num"><b>${x.pro_stunde != null ? euro2(x.pro_stunde) : "–"}</b></td>
      <td class="btns"><button type="button" class="small secondary" data-std-act="zeit" title="Zeitaufwand eintragen">Zeiten</button></td>
    </tr>`).join("");
}

$("#stunden-body").addEventListener("click", e => {
  const b = e.target.closest("[data-std-act=zeit]");
  if (!b) return;
  const x = std.daten.auftritte.find(a => a.rechnung_id === Number(b.closest("tr").dataset.rid));
  if (x) zeitDialog(x);
});

function zeitDialog(x) {
  std.aktuell = x;
  $("#aw-info").textContent = `${x.nummer} · ${fmtDate(x.datum)} · ${x.kunde}${x.anlass ? ` · ${x.anlass}` : ""}`
    + (x.km ? ` · ${stdZahl(x.km)} km, Fahrzeit ${x.fahrzeit_route ? "laut Route" : "geschätzt (60 km/h)"}` : "")
    + ` · Vorschläge ${x.posten ? `vom Rechnungsposten „${x.posten}“` : "aus den Einstellungen"}`;   // seit 1.29
  $$("#aufwand-dialog [data-aw]").forEach(i => {
    const k = i.dataset.aw;
    i.value = x.eigen.includes(k) ? stdZahl(x.stunden[k]) : "";
    i.placeholder = x.vorschlag[k] != null ? stdZahl(x.vorschlag[k]) : "";
  });
  zeitVorschau();
  $("#aufwand-dialog").showModal();
}

function zeitVorschau() {
  const x = std.aktuell;
  let summe = 0, ok = true;
  $$("#aufwand-dialog [data-aw]").forEach(i => {
    const v = stdLesen(i.value) ?? stdLesen(i.placeholder) ?? 0;
    if (!(v >= 0 && v <= 48)) ok = false;
    summe += v || 0;
  });
  const rest = x.gage - x.fahrtkosten;
  $("#aw-vorschau").innerHTML = ok && summe > 0
    ? `${stdZahl(summe)} Std. · ${euro2(rest)} nach Fahrtkosten → <b>${euro2(rest / summe)} pro Stunde</b>` : "Bitte Stunden als Zahl eintragen, z. B. 1,5";
}
$("#aufwand-dialog").addEventListener("input", zeitVorschau);
$("#aufwand-dialog").addEventListener("click", async e => {
  const b = e.target.closest("[data-aw-knopf]");
  if (!b) return;
  if (b.dataset.awKnopf === "zu") return $("#aufwand-dialog").close();
  const werte = {};
  $$("#aufwand-dialog [data-aw]").forEach(i => { werte[i.dataset.aw] = i.value.trim(); });
  try {
    await api(`stundenlohn/${std.aktuell.rechnung_id}`, { method: "PUT", body: werte });
    $("#aufwand-dialog").close();
    toast("Zeitaufwand gespeichert");
    stundenLaden(ue.jahr);
  } catch (err) { toast(err.message, true); }
});

/* Kundenakte: €/h hinter jeder Rechnung mit Spielzeit */
async function stundenInAkte() {
  const felder = $$("#ka-inhalt [data-std]");
  if (!felder.length) return;
  try {
    const d = await api(`stundenlohn?rechnungen=${felder.map(f => f.dataset.std).join(",")}`);
    const je = new Map(d.auftritte.map(x => [x.rechnung_id, x]));
    felder.forEach(f => {
      const x = je.get(Number(f.dataset.std));
      if (x && x.pro_stunde != null) { f.textContent = ` · ${euroGanz(x.pro_stunde)}/Std.`; f.title = `${stdZahl(x.summe_stunden)} Std. insgesamt`; }
    });
  } catch (_) { /* nur Zusatz */ }
}

/* ---------- Einstellungen: Zeitaufwand und DATEV ---------- */

const dv = { konten: [] };

async function stundenEinstellungen(werte) {
  const f = $("#einstellungen").elements;
  for (const k of ["aufwand_vorbereitung", "aufwand_aufbau", "aufwand_abbau"]) f[k].value = stdZahl(werte[k] ?? 0);
  try { dv.konten = (await api("datev/konten")).konten; } catch (_) { dv.konten = []; }
  datevKontenZeigen();
}

function datevKontenZeigen() {
  const f = $("#einstellungen").elements, skr = f.datev_skr.value === "04" ? "skr04" : "skr03";
  let eigen = {};
  try { eigen = JSON.parse(f.datev_konten.value || "{}"); } catch (_) { eigen = {}; }
  $("#datev-konten").innerHTML = dv.konten.map(k => `<tr><td>${esc(k.name)}</td>
    <td class="num"><input data-konto="${esc(k.schluessel)}" inputmode="numeric" maxlength="4" placeholder="${esc(k[skr])}" value="${esc(eigen[k.schluessel] || "")}" aria-label="Konto ${esc(k.name)}"></td></tr>`).join("");
}
$("#datev-konten").addEventListener("input", () => {
  const eigen = {};
  $$("#datev-konten [data-konto]").forEach(i => { if (i.value.trim()) eigen[i.dataset.konto] = i.value.trim(); });
  $("#einstellungen").elements.datev_konten.value = JSON.stringify(eigen);
});
$("#einstellungen").elements.datev_skr.addEventListener("change", datevKontenZeigen);

/* EÜR & Export: DATEV – erst die Vorschau (jede Buchung mit Konten), dann CSV oder ZIP mit Belegen */
const dvKonto = (nr, name) => `<span class="dv-konto" title="${esc(name)}">${esc(nr)}</span>${name ? `<small class="muted"> ${esc(name)}</small>` : ""}`;

$("#euer-datev").addEventListener("click", async () => {
  let d;
  try { d = await api(`datev/vorschau?jahr=${ue.jahr}`); } catch (err) { return toast(err.message, true); }
  if (!d.bereit) {
    toast("Für den DATEV-Export bitte zuerst Berater- und Mandantennummer eintragen – beides bekommst du vom Steuerberater.", true);
    einstellungenThema("fahrten");
    showTab("einstellungen");
    return setTimeout(() => $("#datev-karte").scrollIntoView({ block: "start" }), 300);
  }
  $("#datev-titel").textContent = `DATEV-Export ${d.jahr}`;
  $("#datev-info").textContent = `${d.buchungen.length} Buchung${d.buchungen.length === 1 ? "" : "en"} · SKR ${d.skr} · aufs Konto ${euro2(d.einnahmen)}, vom Konto ${euro2(d.ausgaben)} · ${d.mit_beleg} Beleg${d.mit_beleg === 1 ? "" : "e"} als Datei`;
  const h = [];
  if (d.sonstiges) h.push(`${d.sonstiges} Ausgabe${d.sonstiges === 1 ? "" : "n"} auf „Sonstige betriebliche Aufwendungen“ (gelb markiert) – passt da eine Kategorie besser?`);
  if (d.ohne_beleg) h.push(`${d.ohne_beleg} Ausgabe${d.ohne_beleg === 1 ? "" : "n"} ohne Beleg – im ZIP fehlt dafür die Datei.`);
  $("#datev-hinweise").innerHTML = h.map(t => `<li>${esc(t)}</li>`).join("");
  $("#datev-body").innerHTML = d.buchungen.map(b => `<tr${b.sonstiges ? ' class="dv-sonst"' : ""}>
      <td>${fmtDate(b.datum)}</td><td>${esc(b.beleg)}${b.beleg_datei ? ` ${ICON_KLAMMER}` : b.ohne_beleg ? ' <small class="muted" title="ohne Beleg">–</small>' : ""}</td>
      <td>${esc(b.text)}</td><td>${dvKonto(b.soll, b.soll_name)}</td><td>${dvKonto(b.haben, b.haben_name)}</td>
      <td class="num">${euro2(b.betrag)}${b.bu ? `<br><small class="muted" title="BU-Schlüssel (Vorsteuer)">BU ${esc(b.bu)}</small>` : ""}</td></tr>`).join("")
    || `<tr><td colspan="6" class="muted">Für ${d.jahr} gibt es noch keine Buchungen.</td></tr>`;
  $("#datev-dialog").showModal();
});

$("#datev-dialog").addEventListener("click", e => {
  const b = e.target.closest("[data-dv-knopf]");
  if (!b) return;
  const was = b.dataset.dvKnopf;
  if (was === "zu") return $("#datev-dialog").close();
  ladeHerunter(`api/export/datev?jahr=${ue.jahr}${was === "zip" ? "&belege=1" : ""}`);
  toast(was === "zip" ? `DATEV-Export ${ue.jahr} mit Belegen wird erstellt …` : `DATEV-Buchungsstapel ${ue.jahr} wird erstellt …`);
});
