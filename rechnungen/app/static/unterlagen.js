/* Unterlagen (seit 1.20): Gewerbeanmeldung, Bescheide, Versicherungen … ablegen, ansehen, an Fristen erinnern.
   Läuft nach app.js (api, esc, fmtDate, toast, zeigePdf, ladeHerunter, leerZustand). */
"use strict";

(() => {
  const ul = { liste: [], papierkorb: [], bereiche: [], filter: "", datei: null, editId: null };
  const VORSCHLAEGE = [   // Ideen für den leeren Zustand: Name + Bereich
    ["Gewerbeanmeldung", "gewerbe"], ["Steuernummer vom Finanzamt", "finanzamt"], ["Betriebshaftpflicht", "versicherung"],
    ["GEMA-Vertrag", "gema_ksk"], ["KSK-Bescheid", "gema_ksk"], ["Personalausweis", "nachweise"],
  ];
  const SYMBOL = { gewerbe: "⌂", finanzamt: "§", versicherung: "◈", gema_ksk: "♫", vertraege: "✍", nachweise: "▭", sonstiges: "▤" };
  const groesse = b => !b ? "" : b < 1024 * 1024 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;
  const istBild = u => /\.(jpe?g|png|heic|heif)$/i.test(u.datei_name || "");
  const norm = t => String(t ?? "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  // seit 1.27.3: Kandidaten für „Als Steuerbescheid erfassen“ – Finanzamt-Unterlagen und alles, was „Bescheid“ heißt
  const bescheidMoeglich = u => u.bereich === "finanzamt" || /bescheid|einkommensteuer/i.test(`${u.titel} ${u.datei_name || ""}`);

  function fristText(u) {
    if (!u.gueltig_bis) return "";
    if (u.frist_stand === "abgelaufen") return `abgelaufen seit ${fmtDate(u.gueltig_bis)}`;
    if (u.frist_stand === "bald") return u.frist_tage === 0 ? "läuft heute ab" : `noch ${u.frist_tage} ${u.frist_tage === 1 ? "Tag" : "Tage"} (bis ${fmtDate(u.gueltig_bis)})`;
    return `gültig bis ${fmtDate(u.gueltig_bis)}`;
  }

  async function laden() {
    const [a, pk] = await Promise.all([api("unterlagen"), api("unterlagen?papierkorb=1")]);
    ul.liste = a.unterlagen; ul.bereiche = a.bereiche; ul.papierkorb = pk.unterlagen;
    if (!$("#ul-bereich").options.length) $("#ul-bereich").innerHTML = ul.bereiche.map(b => `<option value="${b.id}">${esc(b.name)}</option>`).join("");
  }

  function zeile(u) {
    const frist = fristText(u);
    return `<div class="ul-zeile" data-ul="${u.id}">
      <button type="button" class="ul-sym${istBild(u) ? " bild" : ""}" data-ul-act="ansehen" title="Ansehen" aria-label="${esc(u.titel)} ansehen">${istBild(u) ? "▣" : "PDF"}</button>
      <div class="ul-text"><b>${esc(u.titel)}</b>
        <small>${[u.datum ? fmtDate(u.datum) : "", esc(u.datei_name || ""), groesse(u.groesse)].filter(Boolean).join(" · ")}</small>
        ${u.notiz ? `<small class="ul-notiz">${esc(u.notiz)}</small>` : ""}</div>
      ${frist ? `<span class="ul-frist ${u.frist_stand || "ok"}">${esc(frist)}</span>` : ""}
      <div class="ul-knoepfe">
        ${u.bescheid_id ? `<button type="button" class="small secondary" data-ul-act="bescheid-zeigen" title="Unter Finanzen → Übersicht → Steuerbescheide">✓ Steuerbescheid erfasst</button>`
          : bescheidMoeglich(u) ? `<button type="button" class="small" data-ul-act="bescheid" title="Zahlen auslesen, mit deiner EÜR vergleichen, Einspruchsfrist und Vorauszahlungen">§ Als Steuerbescheid erfassen</button>` : ""}
        <button type="button" class="small secondary" data-ul-act="ansehen">Ansehen</button>
        <button type="button" class="icon" data-ul-act="laden" title="Herunterladen" aria-label="Herunterladen">⇩</button>
        <button type="button" class="icon" data-ul-act="bearbeiten" title="Bearbeiten" aria-label="Bearbeiten">✎</button>
        <button type="button" class="icon" data-ul-act="loeschen" title="In den Papierkorb" aria-label="In den Papierkorb">${ICON_MUELL}</button>
      </div></div>`;
  }

  function render() {
    const q = norm($("#ul-suche").value.trim());
    const w = q.split(/\s+/).filter(Boolean);
    const passt = u => w.every(x => norm([u.titel, u.notiz, u.datei_name, u.bereich_name, fmtDate(u.datum), fmtDate(u.gueltig_bis)].join(" ")).includes(x));
    const sichtbar = ul.liste.filter(u => (!ul.filter || u.bereich === ul.filter) && passt(u));
    const anzahl = id => ul.liste.filter(u => u.bereich === id).length;
    $("#ul-filter").innerHTML = ul.liste.length ? [`<button type="button" role="tab" data-ul-filter=""${!ul.filter ? ' class="aktiv"' : ""}>Alle <span>${ul.liste.length}</span></button>`,
      ...ul.bereiche.filter(b => anzahl(b.id)).map(b => `<button type="button" role="tab" data-ul-filter="${b.id}"${ul.filter === b.id ? ' class="aktiv"' : ""}>${SYMBOL[b.id] || ""} ${esc(b.name)} <span>${anzahl(b.id)}</span></button>`)].join("") : "";

    const fristen = ul.liste.filter(u => u.frist_stand && !u.frist_erledigt).sort((a, b) => a.gueltig_bis < b.gueltig_bis ? -1 : 1);
    $("#ul-fristen").innerHTML = fristen.length ? `<div class="card ul-fristen"><h2>Fristen <span class="h2-sub">abgelaufen oder in den nächsten 30 Tagen</span></h2>
      ${fristen.map(u => `<div class="ul-fz" data-ul="${u.id}"><span class="ul-frist ${u.frist_stand}">${esc(fristText(u))}</span><b>${esc(u.titel)}</b>
        <span class="ul-fz-k"><button type="button" class="small secondary" data-ul-act="ansehen">Ansehen</button>
        <button type="button" class="small secondary" data-ul-act="bearbeiten" title="Neue Frist eintragen, z. B. nach der Verlängerung">Neue Frist</button>
        <button type="button" class="small" data-ul-act="erledigt" title="Nicht mehr erinnern">✓ Erledigt</button></span></div>`).join("")}</div>` : "";

    if (!ul.liste.length) {
      $("#ul-ablage").innerHTML = `<div class="card ul-leer">${leerZustand("ordner", "Noch keine Unterlagen", "Lege z. B. deine Gewerbeanmeldung ab – als PDF oder Foto.")}
        <div class="ul-ideen">${VORSCHLAEGE.map(([n, b]) => `<button type="button" class="small secondary" data-ul-idee="${b}">＋ ${esc(n)}</button>`).join("")}</div></div>`;
    } else if (!sichtbar.length) {
      $("#ul-ablage").innerHTML = `<div class="card">${leerZustand("ordner", "Nichts gefunden", "Anderer Suchbegriff oder „Alle“ wählen.")}</div>`;
    } else {
      $("#ul-ablage").innerHTML = ul.bereiche.filter(b => sichtbar.some(u => u.bereich === b.id)).map(b =>
        `<div class="card ul-bereich"><h2><span class="ul-bsym">${SYMBOL[b.id] || ""}</span>${esc(b.name)}</h2>
          ${sichtbar.filter(u => u.bereich === b.id).map(zeile).join("")}</div>`).join("");
    }

    const box = $("#ul-papierkorb"), offen = box.querySelector("details")?.open;
    box.classList.toggle("hidden", !ul.papierkorb.length);
    box.innerHTML = ul.papierkorb.length ? `<details${offen ? " open" : ""}><summary><h2>Papierkorb <span class="h2-sub">${ul.papierkorb.length} ${ul.papierkorb.length === 1 ? "Unterlage" : "Unterlagen"} – wiederherstellen oder endgültig löschen</span></h2></summary>
      <table class="list"><tbody>${ul.papierkorb.map(u => `<tr data-ul="${u.id}">
        <td><b>${esc(u.titel)}</b><br><small>${esc(u.bereich_name)} · ${esc(u.datei_name || "")}</small></td>
        <td><small>gelöscht am ${fmtDate((u.geloescht_am || "").slice(0, 10))}</small></td>
        <td class="btns"><button type="button" class="small" data-ul-act="zurueck">Wiederherstellen</button>
          <button type="button" class="small danger" data-ul-act="weg">Endgültig löschen</button></td></tr>`).join("")}</tbody></table></details>` : "";
  }

  async function neuLaden() {
    try { await laden(); } catch (e) { return toast(e.message, true); }
    render();
  }

  // ---------- Hinzufügen / Bearbeiten ----------

  function dateiGewaehlt(datei) {
    ul.datei = datei || null;
    $("#ul-datei-name").textContent = datei ? `${datei.name} (${groesse(datei.size)})` : "PDF oder Foto auswählen";
    $("#ul-datei-label").classList.toggle("gewaehlt", !!datei);
    if (datei && !$("#ul-name").value.trim()) $("#ul-name").value = datei.name.replace(/\.[^.]+$/, "").replace(/[_]+/g, " ").trim();
  }

  async function oeffneDialog(u, vorschlag) {
    if (!ul.bereiche.length) await laden().catch(() => {});
    const f = $("#ul-form");
    f.reset();
    ul.editId = u ? u.id : null;
    dateiGewaehlt(null);
    $("#ul-titel").textContent = u ? "Unterlage bearbeiten" : "Unterlage hinzufügen";
    $("#ul-datei-label").hidden = !!u;
    f.elements.titel.value = u ? u.titel : vorschlag?.titel || "";
    f.elements.bereich.value = u ? u.bereich : vorschlag?.bereich || ul.filter || "sonstiges";
    f.elements.datum.value = u?.datum || "";
    f.elements.gueltig_bis.value = u?.gueltig_bis || "";
    f.elements.notiz.value = u?.notiz || "";
    if (vorschlag?.datei) dateiGewaehlt(vorschlag.datei);
    $("#ul-dialog").showModal();
    (u || vorschlag?.titel || vorschlag?.datei ? f.elements.titel : $("#ul-datei")).focus();
  }

  $("#ul-datei").addEventListener("change", e => dateiGewaehlt(e.target.files[0]));
  $("#ul-abbrechen").addEventListener("click", () => $("#ul-dialog").close());
  $("#ul-neu").addEventListener("click", () => oeffneDialog());

  $("#ul-form").addEventListener("submit", async e => {
    e.preventDefault();
    const f = $("#ul-form"), btn = $("#ul-speichern");
    const werte = { titel: f.elements.titel.value, bereich: f.elements.bereich.value, datum: f.elements.datum.value,
                    gueltig_bis: f.elements.gueltig_bis.value, notiz: f.elements.notiz.value };
    if (!ul.editId && !ul.datei) return toast("Bitte eine Datei auswählen (PDF oder Foto)", true);
    btn.disabled = true;
    try {
      if (ul.editId) {
        await api(`unterlagen/${ul.editId}`, { method: "PUT", body: werte });
        toast("Gespeichert");
      } else {
        const fd = new FormData();
        fd.append("datei", ul.datei);
        for (const [k, v] of Object.entries(werte)) fd.append(k, v);
        const res = await fetch("api/unterlagen", { method: "POST", body: fd, headers: SCHUTZ });
        const d = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(d.error || `Fehler ${res.status}`);
        if (ul.filter && ul.filter !== d.bereich) ul.filter = "";
        if (d.steuerbescheid) {   // seit 1.27.3: gleich als Steuerbescheid erfassen – Datei bleibt hier, wird nur verknüpft
          $("#ul-dialog").close();
          await neuLaden();
          toast(`„${d.titel}“ abgelegt – sieht nach einem Steuerbescheid aus, die App liest die Zahlen`);
          return bescheidAusUnterlage(d);
        }
        toast(`„${d.titel}“ abgelegt${d.gueltig_bis ? " – die App erinnert 30 Tage vor der Frist" : ""}`);
      }
      $("#ul-dialog").close();
      await neuLaden();
    } catch (err) { toast(err.message, true); }
    finally { btn.disabled = false; }
  });

  // ---------- Ansehen ----------

  function ansehen(u) {
    const url = `api/unterlagen/${u.id}/datei`;
    if (/\.pdf$/i.test(u.datei_name || "")) return zeigePdf(url);
    if (!u.ansehen) return ladeHerunter(`${url}?download=1`);   // HEIC: Browser zeigen es nicht an
    $("#ul-bild-titel").textContent = u.titel;
    $("#ul-bild-img").src = url;
    $("#ul-bild-img").alt = u.titel;
    $("#ul-bild").showModal();
  }
  $("#ul-bild-zu").addEventListener("click", () => $("#ul-bild").close());
  $("#ul-bild").addEventListener("click", e => { if (e.target.id === "ul-bild") $("#ul-bild").close(); });

  // ---------- Klicks in der Ablage ----------

  $("#tab-unterlagen").addEventListener("click", async e => {
    const filter = e.target.closest("[data-ul-filter]");
    if (filter) { ul.filter = filter.dataset.ulFilter; return render(); }
    const idee = e.target.closest("[data-ul-idee]");
    if (idee) return oeffneDialog(null, { titel: idee.textContent.replace("＋", "").trim(), bereich: idee.dataset.ulIdee });
    const b = e.target.closest("[data-ul-act]");
    if (!b) return;
    const id = Number(b.closest("[data-ul]").dataset.ul);
    const u = ul.liste.find(x => x.id === id) || ul.papierkorb.find(x => x.id === id);
    if (!u) return;
    try {
      switch (b.dataset.ulAct) {
        case "ansehen": return ansehen(u);
        case "laden": return ladeHerunter(`api/unterlagen/${u.id}/datei?download=1`);
        case "bescheid": return bescheidAusUnterlage(u);
        case "bescheid-zeigen": return steuerKarteZeigen("bescheid", u.bescheid_id);
        case "bearbeiten": return oeffneDialog(u);
        case "erledigt":
          await api(`unterlagen/${u.id}/frist-erledigt`, { method: "POST" });
          toast(`„${u.titel}“: keine Erinnerung mehr – bis zur nächsten Frist`);
          break;
        case "loeschen":
          await api(`unterlagen/${u.id}`, { method: "DELETE" });
          toast(`„${u.titel}“ liegt im Papierkorb`);
          break;
        case "zurueck":
          await api(`unterlagen/${u.id}/wiederherstellen`, { method: "POST" });
          toast(`„${u.titel}“ wiederhergestellt`);
          break;
        case "weg":
          if (!confirm(`„${u.titel}“ endgültig löschen? Die Datei ist danach weg.`)) return;
          await api(`unterlagen/${u.id}?endgueltig=1`, { method: "DELETE" });
          toast("Endgültig gelöscht");
          break;
      }
      await neuLaden();
    } catch (err) { toast(err.message, true); }
  });

  $("#ul-suche").addEventListener("input", render);
  window.unterlagenNeuLaden = () => { if (ul.bereiche.length) neuLaden(); };   // seit 1.27.3: nach „Steuerbescheid erfassen“

  // ---------- Hierher ziehen ----------

  const tab = $("#tab-unterlagen");
  let zieh = 0;
  const mitDateien = e => [...(e.dataTransfer?.types || [])].includes("Files");
  tab.addEventListener("dragenter", e => { if (!mitDateien(e)) return; e.preventDefault(); zieh++; $("#ul-drop").hidden = false; });
  tab.addEventListener("dragover", e => { if (mitDateien(e)) e.preventDefault(); });
  tab.addEventListener("dragleave", () => { zieh = Math.max(0, zieh - 1); if (!zieh) $("#ul-drop").hidden = true; });
  tab.addEventListener("drop", e => {
    if (!mitDateien(e)) return;
    e.preventDefault(); zieh = 0; $("#ul-drop").hidden = true;
    const datei = e.dataTransfer.files[0];
    if (datei) oeffneDialog(null, { datei });
  });
  $("#ul-dialog").addEventListener("dragover", e => { if (mitDateien(e)) e.preventDefault(); });
  $("#ul-dialog").addEventListener("drop", e => {
    if (!mitDateien(e) || ul.editId) return;
    e.preventDefault();
    if (e.dataTransfer.files[0]) dateiGewaehlt(e.dataTransfer.files[0]);
  });

  // ---------- Von außen ----------

  window.unterlagenTab = name => { if (name === "unterlagen") neuLaden(); };
  window.unterlagenLaden = async () => { await laden(); return ul.liste; };   // Schnellsuche
  window.oeffneUnterlage = async id => {   // Schnellsuche, Startseite
    showTab("unterlagen");
    await neuLaden();
    const z = $(`#ul-ablage [data-ul="${id}"]`);
    if (z) { z.scrollIntoView({ behavior: "smooth", block: "center" }); z.classList.add("blink"); setTimeout(() => z.classList.remove("blink"), 1600); }
  };
})();
