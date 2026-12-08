"use strict";
/* Seit 1.22: „Was ist neu?“ – nach einem Update einmal zeigen (nicht bei neuer Installation, nicht über dem
   Einrichtungs-Assistenten oder Rundgang). In den Einstellungen jederzeit wieder aufrufbar. */

function neuZeigen(d, merken) {
  if (!d.neu.length) return;
  $("#neu-titel").textContent = merken ? `Neu in Version ${d.version}` : "Was ist neu?";
  // Text kommt aus der App (neuigkeiten.md) – trotzdem escapen, nur **fett** wird zu <b>
  const fett = t => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  $("#neu-inhalt").innerHTML = d.neu.map(v => `${d.neu.length > 1 || !merken ? `<h3>Version ${esc(v.version)}</h3>` : ""}
    <ul class="neu-liste">${v.punkte.map(p => `<li>${fett(p)}</li>`).join("")}</ul>`).join("");
  $("#neu-dialog").dataset.merken = merken ? "1" : "";
  $("#neu-dialog").showModal();
}

async function neuigkeitenAnbieten() {
  if ($("dialog[open]")) return;   // Einrichtung, Rundgang o. Ä. ist gerade offen – beim nächsten Start
  try {
    const d = await api("neuigkeiten");
    if (!$("dialog[open]")) neuZeigen(d, true);
  } catch (e) { /* nicht wichtig genug für eine Fehlermeldung */ }
}

$("#neu-dialog")?.addEventListener("close", () => {
  if ($("#neu-dialog").dataset.merken) api("neuigkeiten/gesehen", { method: "POST" }).catch(() => {});
});
$("#neu-ok")?.addEventListener("click", () => $("#neu-dialog").close());
$("#neu-zeigen")?.addEventListener("click", async () => {
  try { neuZeigen(await api("neuigkeiten/alle"), false); } catch (e) { toast(e.message, true); }
});
window.neuigkeitenAnbieten = neuigkeitenAnbieten;
