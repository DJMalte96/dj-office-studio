// Seit 1.28: Umsatzsteuer – Umstieg von der Kleinunternehmerregelung vormerken, Zahlen für die Voranmeldung (Finanzen → Übersicht)

const ust = { jahr: null, daten: null };

async function ustLaden(jahr = ust.jahr || String(new Date().getFullYear())) {
  ust.jahr = String(jahr);
  let d;
  try { d = await api(`umsatzsteuer?jahr=${jahr}`); } catch (_) { $("#ust-karte").hidden = true; return; }
  if (String(jahr) !== ust.jahr) return;
  ust.daten = d;
  zeichneUst(d);
}

function zeichneUst(d) {
  const karte = $("#ust-karte"), aktuell = d.jahr === new Date().getFullYear();
  karte.hidden = d.kleinunternehmer && !(aktuell && d.heute_ku);
  if (karte.hidden) return;
  if (d.kleinunternehmer) return zeichneUmstieg(d);
  $("#ust-titel").textContent = `Umsatzsteuer-Voranmeldung ${d.jahr}`;
  $("#ust-unter").textContent = "zum Abtippen in ELSTER";
  const wahl = `<label class="ust-zeitraum">Zeitraum <select id="ust-zeitraum">
      <option value="quartal"${d.zeitraum === "quartal" ? " selected" : ""}>vierteljährlich</option>
      <option value="monat"${d.zeitraum === "monat" ? " selected" : ""}>monatlich</option>
      <option value="keine"${d.zeitraum === "keine" ? " selected" : ""}>keine (nur Jahreserklärung)</option></select></label>`;
  const zeilen = d.perioden.map(p => `<tr${p.leer ? ' class="leer"' : ""}>
      <td>${esc(p.name)}</td>
      <td class="num">${p.kz81.toLocaleString("de-DE")} €${p.kz86 ? `<br><small>7 %: ${p.kz86.toLocaleString("de-DE")} €</small>` : ""}</td>
      <td class="num">${euro2(p.ust19 + p.ust7)}</td>
      <td class="num">${euro2(p.kz66)}</td>
      <td class="num"><strong>${euro2(p.kz83)}</strong></td>
      <td>${p.frist ? fmtDate(p.frist) : "–"}</td></tr>`).join("");
  $("#ust-inhalt").innerHTML = `${wahl}
    <table class="list ust-tabelle"><thead><tr><th>Zeitraum</th><th class="num">Umsätze 19 %<br><small>Kz 81</small></th>
      <th class="num">Umsatzsteuer</th><th class="num">Vorsteuer<br><small>Kz 66</small></th>
      <th class="num">Zahllast<br><small>Kz 83</small></th><th>Abgabe bis</th></tr></thead><tbody>${zeilen}</tbody></table>
    <p class="mini-hinweis">Gerechnet wie die EÜR: Umsätze nach Zahlungseingang (Ist-Versteuerung, § 20 UStG – beim Finanzamt beantragen),
      Vorsteuer nach Bezahlt-Datum der Ausgabe. Umsätze in vollen Euro (abgerundet), Steuer mit Cent. Negative Zahllast = Erstattung.
      Ohne Dauerfristverlängerung und ohne § 13b (Leistungen ausländischer Anbieter) – im Zweifel den Steuerberater fragen.</p>`;
}

function zeichneUmstieg(d) {
  const j = d.jahr;
  $("#ust-titel").textContent = "Umsatzsteuer";
  $("#ust-unter").textContent = d.ab_jahr ? `Umstieg zum 1.1.${d.ab_jahr} vorgemerkt` : "Kleinunternehmerregelung";
  if (!d.ab_jahr) {
    $("#ust-inhalt").innerHTML = `<p class="hint">${["Du bist Kleinunternehmer – auf deinen Rechnungen steht keine Umsatzsteuer.",
      "Liegt dein Umsatz über 25.000 € im Jahr (siehe Grenzen oben), gilt die Regelung ab dem nächsten Jahr nicht mehr.",
      "Dann kannst du den Umstieg hier vormerken: Die App zeigt, was zu tun ist, und stellt am 1.1. selbst um."].join(" ")}</p>
      <div class="ust-vormerken"><span>Umsatzsteuer ab</span>
        <select id="ust-ab" aria-label="Umsatzsteuer ab"><option value="${j + 1}">1.1.${j + 1}</option><option value="${j + 2}">1.1.${j + 2}</option></select>
        <button type="button" class="small secondary" id="ust-vormerken">Umstieg vormerken</button></div>`;
    return;
  }
  const ab = d.ab_jahr, betroffen = d.betroffen || [];
  $("#ust-inhalt").innerHTML = `<p>Am <b>1.1.${ab}</b> schaltet die App die Kleinunternehmerregelung selbst aus. Rechnungen bis dahin bleiben ohne Umsatzsteuer, ${j} und frühere Jahre auch in der EÜR.</p>
    <ul class="ust-liste">
      <li><b>Preise:</b> Ab ${ab} sind die Preise der Positionen <b>Nettopreise</b> – auf die Rechnung kommen 19 % Umsatzsteuer dazu.
        Soll der Endpreis für Privatkunden gleich bleiben, die Preise im Preiskalkulator durch 1,19 teilen.</li>
      <li><b>Ist-Versteuerung beantragen</b> (§ 20 UStG): Umsatzsteuer erst, wenn der Kunde bezahlt hat – so rechnet die App.</li>
      <li><b>Voranmeldung:</b> Das Finanzamt sagt dir, ob monatlich oder vierteljährlich. Die App zeigt hier dann die Zahlen je Zeitraum
        und erinnert an die Abgabe (<button type="button" class="gehe" data-gehe="einstellungen" data-thema="fahrten" data-ziel="#steuerfristen-karte">⚙ Einstellungen → Steuer-Fristen</button>).</li>
      <li><b>Ausgaben:</b> Bei Belegen die Umsatzsteuer mit erfassen – sie kommt als Vorsteuer zurück.</li>
      <li><b>Steuerberater:</b> Den Umstieg am besten vorher mit ihm besprechen.</li>
    </ul>
    ${betroffen.length ? `<h3 class="ust-h3">Für Feiern ab 1.1.${ab} noch ohne Umsatzsteuer geschrieben</h3>
      <p class="hint">Mit dem Kunden klären, ob der vereinbarte Preis die Umsatzsteuer schon enthält – sonst kommen 19 % dazu.</p>
      <ul class="ust-betroffen">${betroffen.map(b => `<li>${b.art === "vertrag" ? "Vertrag" : "Angebot"} ${esc(b.nummer)} · ${esc(b.name || "ohne Namen")} · Feier ${fmtDate(b.feier)}${b.betrag ? ` · ${euro2(b.betrag)}` : ""}</li>`).join("")}</ul>` : ""}
    <div class="row"><button type="button" class="small secondary" id="ust-aufheben">Vormerkung aufheben</button></div>`;
}

$("#ust-karte").addEventListener("click", async e => {
  const knopf = e.target.closest("#ust-vormerken, #ust-aufheben");
  if (!knopf) return;
  const ab = knopf.id === "ust-vormerken" ? Number($("#ust-ab").value) : null;
  try {
    await api("umsatzsteuer/umstieg", { method: "PUT", body: { ab_jahr: ab } });
    toast(ab ? `Umstieg auf Umsatzsteuer zum 1.1.${ab} vorgemerkt` : "Vormerkung aufgehoben");
    ustLaden();
  } catch (err) { toast(err.message, true); }
});

$("#ust-karte").addEventListener("change", async e => {
  if (e.target.id !== "ust-zeitraum") return;
  try {
    await api("steuerfristen/einstellungen", { method: "PUT", body: { steuer_ust_va: e.target.value } });
    ustLaden();
  } catch (err) { toast(err.message, true); }
});
