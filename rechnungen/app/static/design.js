/* DJ Office Studio – seit 1.19.4: Feinschliff im Aussehen.
   Kopfzeile je Seite (Brotkrumen, Hauptaktion, Suche), Zahlen zählen kurz hoch, Platzhalter beim Laden,
   Akzentfarbe wählbar (Einstellungen → Über die App → Aussehen). Reine Darstellung – keine Daten. */
"use strict";

// Automatisierte Browser (Tests, Screenshots) und „weniger Bewegung“ sehen sofort den Endzustand
const ruhig = () => navigator.webdriver || matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- Kopfzeile je Seite ----------

const SK_AKTION = { liste: ["neu", "Neue Rechnung"] };   // Angebote und Verträge haben ihren Knopf schon auf der Seite
const SK_PFEIL = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>`;
const SK_LUPE = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>`;
const SK_MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);

function seitenName(name) {
  if (name === "einstellungen") return [null, ""];   // die Seite hat ihre große Überschrift
  if (name === "neu") {
    const angebot = state.modus === "angebot";
    return [angebot ? "Angebote" : "Rechnungen", state.editId ? (angebot ? "Angebot bearbeiten" : "Rechnung bearbeiten") : (angebot ? "Neues Angebot" : "Neue Rechnung")];
  }
  const b = $(`nav [data-tab="${name}"]`);
  if (!b) return [null, $(`#tab-${name} h2`)?.textContent.trim() || ""];
  const kopf = b.closest(".menu")?.querySelector(".menu-kopf");
  const gruppe = kopf ? kopf.firstChild.textContent.trim() : null, seite = b.textContent.trim();
  return [gruppe === seite ? null : gruppe, seite];
}

function seitenkopf(name) {
  let k = $("#seitenkopf");
  if (!k) {
    k = document.createElement("div");
    k.id = "seitenkopf";
    $("main").prepend(k);
    k.addEventListener("click", e => {
      const z = e.target.closest("[data-sk-tab]");
      if (z) return $(`nav [data-tab="${z.dataset.skTab}"]`)?.click();
      if (e.target.closest("[data-sk-suche]")) $("#suche-knopf").click();
    });
  }
  k.hidden = name === "start";
  if (k.hidden) return;
  const [gruppe, seite] = seitenName(name), aktion = SK_AKTION[name];
  k.innerHTML = `<div class="sk-pfad">${gruppe ? `<span>${esc(gruppe)}</span>${SK_PFEIL}` : ""}<b>${esc(seite)}</b></div>
    <div class="sk-rechts">
      <button type="button" class="sk-suche" data-sk-suche>${SK_LUPE}<span>Suchen …</span><kbd>${SK_MAC ? "⌘" : "Strg"} K</kbd></button>
      ${aktion ? `<button type="button" class="sk-aktion" data-sk-tab="${aktion[0]}">＋ ${aktion[1]}</button>` : ""}
    </div>`;
}

const _showTabVorher = showTab;
showTab = function (name) {   // eslint-disable-line no-global-assign
  _showTabVorher(name);
  seitenkopf(name);
};
seitenkopf(($(".tab.active")?.id || "tab-start").slice(4));

// ---------- Menüleiste schmal/breit (seit 1.19.5) ----------
// Ohne eigene Wahl: schmal bis 1439 px Breite. Der Knopf oben in der Leiste merkt sich die Wahl auf diesem Gerät.
const MITTEL = matchMedia("(max-width: 1439px)");
function leisteWahl() { try { return localStorage.getItem("leiste"); } catch (_) { return null; } }
function leisteSetzen() {
  const w = leisteWahl(), schmal = w ? w === "schmal" : MITTEL.matches;
  document.documentElement.classList.toggle("leiste-schmal", schmal);
  const k = $("#leiste-knopf");
  k.title = schmal ? "Menüleiste ausklappen" : "Menüleiste einklappen";
  k.setAttribute("aria-expanded", String(!schmal));
  $$("header nav [data-tab]").forEach(b => schmal ? (b.title = b.textContent.trim()) : b.removeAttribute("title"));
}
$("#leiste-knopf").addEventListener("click", () => {
  const schmal = document.documentElement.classList.contains("leiste-schmal");
  try { localStorage.setItem("leiste", schmal ? "breit" : "schmal"); } catch (_) { /* privates Fenster */ }
  leisteSetzen();
});
MITTEL.addEventListener("change", leisteSetzen);
leisteSetzen();

// ---------- Zahlen zählen beim Erscheinen kurz hoch ----------

const ZAEHL_ZIELE = ".start-jahr-zahlen b, .stat-gross";
const gezaehlt = new WeakSet();
function zaehleHoch(el) {
  if (el.children.length) return;
  const text = el.textContent, m = /^(\D*?)(\d{1,3}(?:\.\d{3})*(?:,\d+)?)(\D*)$/.exec(text);
  if (!m) return;
  const stellen = (m[2].split(",")[1] || "").length;
  const ziel = Number(m[2].replace(/\./g, "").replace(",", "."));
  if (!(ziel >= 2)) return;
  const fmt = new Intl.NumberFormat("de-DE", { minimumFractionDigits: stellen, maximumFractionDigits: stellen });
  const start = performance.now(), dauer = 750;
  const schritt = jetzt => {
    if (el.textContent !== text && !el.dataset.zaehlt) return;   // inzwischen neu gezeichnet
    const p = Math.min(1, (jetzt - start) / dauer), e = 1 - Math.pow(1 - p, 3);
    el.dataset.zaehlt = "1";
    el.textContent = p < 1 ? m[1] + fmt.format(ziel * e) + m[3] : text;
    if (p < 1) requestAnimationFrame(schritt); else delete el.dataset.zaehlt;
  };
  requestAnimationFrame(schritt);
}
new MutationObserver(() => {
  if (ruhig()) return;
  $$(ZAEHL_ZIELE).forEach(el => {
    if (gezaehlt.has(el) || !el.offsetParent) return;
    gezaehlt.add(el);
    zaehleHoch(el);
  });
}).observe($("main"), { childList: true, subtree: true });

// ---------- Platzhalter, solange eine Liste lädt ----------

function platzhalter(tbody) {
  if (!tbody || tbody.children.length || ruhig()) return;
  const spalten = tbody.closest("table")?.querySelectorAll("thead th").length || 4;
  tbody.innerHTML = [0, 1, 2].map(i => `<tr class="platzhalter-zeile" aria-hidden="true">${Array.from({ length: spalten },
    (_, j) => `<td><span class="platzhalter" data-breite="${(i + j) % 3}"></span></td>`).join("")}</tr>`).join("");
}
["#liste-body", "#angebote-body", "#vt-body", "#ausgaben-body", "#fahrten-body", "#anlagen-body"].forEach(s => platzhalter($(s)));

// ---------- Akzentfarbe ----------

function akzentMarkieren() {
  const a = document.documentElement.dataset.akzent || "gruen";
  $$(".akzent-wahl [data-akzent]").forEach(b => {
    b.setAttribute("aria-checked", String(b.dataset.akzent === a));
    b.classList.toggle("an", b.dataset.akzent === a);
  });
}
$(".akzent-wahl")?.addEventListener("click", e => {
  const b = e.target.closest("[data-akzent]");
  if (!b) return;
  const a = b.dataset.akzent;
  if (a === "gruen") delete document.documentElement.dataset.akzent;
  else document.documentElement.dataset.akzent = a;
  try { localStorage.setItem("akzent", a); } catch (_) { /* privates Fenster */ }
  akzentMarkieren();
});
akzentMarkieren();
