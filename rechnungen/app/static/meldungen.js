/* DJ Office Studio – seit 1.17: Benachrichtigungen (Glocke in Home Assistant bzw. Mitteilung am Computer). */
"use strict";

const mel = { arten: [], an: [] };

async function meldungenLaden() {
  let d;
  try { d = await api("meldungen"); } catch (e) { return; }
  const form = $("#einstellungen");
  $("#mel-nicht").classList.toggle("hidden", !!d.weg);
  $("#mel-alles").classList.toggle("hidden", !d.weg);
  $$(".nur-ha-mel").forEach(x => x.classList.toggle("hidden", d.weg !== "ha"));
  $$(".nur-desktop-mel").forEach(x => x.classList.toggle("hidden", d.weg !== "desktop"));
  const zeit = $("#mel-zeit"), z = d.zeit;   // volle Stunden, eigene Zeit bleibt erhalten
  zeit.innerHTML = [...new Set([...Array(18)].map((_, i) => `${String(i + 5).padStart(2, "0")}:00`).concat(z))].sort()
    .map(t => `<option value="${t}">${t} Uhr</option>`).join("");
  zeit.value = z;
  mel.arten = d.arten;
  try { mel.an = JSON.parse(form.elements.meldung_arten.value || "null"); } catch (e) { mel.an = null; }
  if (!Array.isArray(mel.an)) mel.an = d.arten.map(a => a[0]);
  meldungenZeigen(d.anstehend);
}

function meldungenZeigen(anstehend) {
  $("#mel-teil").classList.toggle("hidden", !$("#mel-an").checked);
  $("#mel-arten-feld").value = JSON.stringify(mel.an);
  $("#mel-arten").innerHTML = `<strong>Melden, wenn …</strong>` + mel.arten.map(([k, name]) =>
    `<label class="inline"><input type="checkbox" data-art="${k}"${mel.an.includes(k) ? " checked" : ""}> ${esc(name)}</label>`).join("");
  if (anstehend) {
    $("#mel-jetzt").innerHTML = anstehend.length
      ? `<strong>Steht gerade an</strong><ul>${anstehend.slice(0, 6).map(p => `<li>${esc(p.text)}</li>`).join("")}${anstehend.length > 6 ? `<li>… und ${anstehend.length - 6} weitere</li>` : ""}</ul>`
      : `<p class="mini-hinweis">Gerade steht nichts an.</p>`;
  }
}

$("#mel-karte").addEventListener("change", e => {
  if (e.target.id === "mel-an") return meldungenZeigen();
  const k = e.target.dataset.art;
  if (!k) return;
  mel.an = mel.arten.map(a => a[0]).filter(x => x === k ? e.target.checked : mel.an.includes(x));
  $("#mel-arten-feld").value = JSON.stringify(mel.an);
});

$("#mel-probe").addEventListener("click", async e => {
  const b = e.currentTarget;
  b.disabled = true;
  try {
    await api("meldungen/probe", { method: "POST" });
    toast("Probemeldung verschickt – sie sollte gleich erscheinen");
  } catch (err) { toast(err.message, true); }
  b.disabled = false;
});
