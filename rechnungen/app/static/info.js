/* DJ Office Studio – seit 1.17: kleine „i“ neben Funktionen. Ein Klick zeigt kurz, was die Funktion macht,
   mit Sprung an die passende Stelle im Handbuch. Ohne Inline-Skripte (CSP): Knöpfe werden hier eingesetzt. */
"use strict";

// [Ziel (CSS-Selektor), Erklärung, Abschnitt im Handbuch]
const INFOS = [
  ["#nachlass-box", "Ein Rabatt auf die ganze Rechnung bzw. das ganze Angebot – in Prozent oder als fester Betrag. Er steht als eigene Zeile auf dem PDF, die App rechnet ihn selbst aus.", "nachlass"],
  [".rechnungsart-kopf h3", "Anzahlungsrechnung: ein Teil der Gage vorab. Die Schlussrechnung zieht bezahlte Anzahlungen später automatisch ab.", "anzahlung"],
  [".erechnung-wahl b", "Firmen müssen E-Rechnungen annehmen können. Das PDF bleibt gleich, enthält aber zusätzlich die Rechnungsdaten als XML (ZUGFeRD) für deren Buchhaltung.", "e-rechnung-schreiben"],
  ["#tab-angebote h2", "Offene Angebote bleiben hier, bis sie angenommen (→ Rechnung) oder abgelehnt werden. Nach einigen Tagen ohne Antwort erinnert die App ans Nachfragen.", "angebote"],
  ["#tab-vertraege h2", "Booking-Vertrag zu einem Angebot oder ohne – verschicken, unterschreiben lassen (auch direkt auf dem Gerät) und nach der Feier daraus die Rechnung schreiben.", "verträge"],
  ["#termin-warnung > b, #vt-termin-warnung > b", "Gebucht ist ein Tag durch einen verschickten oder unterschriebenen Vertrag, ein angenommenes Angebot oder eine Rechnung eines anderen Kunden. Nur ein Hinweis – speichern geht trotzdem.", "termin-schon-belegt"],
  ["#r-sprache", "English: PDF und E-Mail auf Englisch – für Kunden aus dem Ausland. Gilt auch für die Rechnung aus diesem Angebot und für Mahnungen.", "belege-auf-englisch"],
  ["#anfahrt-add", "Rechnet die Anfahrt zum Veranstaltungsort als Position: Kilometer × Preis je km, abzüglich Freikilometer – einstellbar im Preiskalkulator, es gilt die Preisliste zum Tag der Feier.", "anfahrt"],
  ["#extra-add", "Fügt ein Extra aus deinem Preiskalkulator hinzu, z. B. Lichtpaket oder Nebelmaschine – je Stunde gerechnet nach der Dauer der Feier. Im Angebot auf Wunsch als Wahl-Position.", "preiskalkulator"],
  ["#kalk-karte h2", "Deine Preisliste je Jahr: Leistungen, Extras, Zuschläge und Anfahrt. Angebot und Rechnung schlagen die Preise des Jahres der Feier vor – ab welchem Monat neue Preise gelten, stellst du oben ein. Geschriebene Belege ändern sich nie.", "preiskalkulator"],
  ["#mahn-zinsen", "Ab der 1. Mahnung: Zinsen für die Zeit nach der Frist aus der Zahlungserinnerung (Basiszinssatz + 5 bzw. bei Firmen + 9 Prozentpunkte, dazu 40 €).", "rechnungen"],
  ["#tz-titel", "Für Raten oder Teilbeträge: Jede Zahlung zählt in der EÜR an ihrem Tag. Ist alles bezahlt, wird die Rechnung von selbst abgehakt.", "rechnungen"],
  ["#dup h2", "Zwei Einträge für dieselbe Person werden einer. Alle Rechnungen, Angebote und Verträge bleiben erhalten und gehören danach zum verbleibenden Kunden.", "doppelte-kunden-zusammenführen"],
  ["#nachfrage-titel", "Eine freundliche Mail, ob das Angebot passt. Danach ist das Angebot als „nachgefragt“ markiert und die Erinnerung verschwindet.", "nachfragen"],
  ["[name=girocode]", "Ein QR-Code auf Rechnung und Mahnung: Der Kunde scannt ihn mit der Banking-App, Betrag, IBAN und Verwendungszweck sind dann schon ausgefüllt.", "qr-code-zum-bezahlen"],
  ["[name=kleinunternehmer]", "Bis 25.000 € Umsatz im Vorjahr (und 100.000 € im laufenden Jahr) musst du keine Umsatzsteuer ausweisen. Auf den Rechnungen steht dann der Hinweis auf § 19 UStG.", "kleinunternehmer-und-fahrzeug-je-jahr"],
  ["#pdf-stil-karte h2", "So sehen Rechnungen, Angebote und Mahnungen als PDF aus. Akzentfarbe und Logo gelten für Klassisch, Kräftig und Farbig. Schon ausgestellte Belege behalten ihr Aussehen.", "aussehen-der-pdfs"],
  ["#tab-einstellungen [data-thema=belege-re]:not(#pdf-stil-karte):not(#kalk-verweis) h2", "Mit welcher Nummer die nächste Rechnung bzw. das nächste Angebot beginnt, wie lange Angebote gelten und wann die App ans Nachfragen erinnert.", "einstellungen"],
  ["#pf-karte h2", "Die App schaut alle 30 Minuten in die Ordner deines Postfachs, die du in den Regeln einträgst, und übernimmt Rechnungsmails als Ausgabe zum Prüfen.", "belege-aus-dem-postfach"],
  ["#mel-karte h2", "Einmal am Tag eine kurze Meldung mit dem, was neu ansteht – überfällige Rechnungen, Verträge, Angebote zum Nachfragen, die Sicherung. In Home Assistant an der Glocke in der Seitenleiste, in der Desktop-App als Mitteilung am Computer.", "benachrichtigungen"],
  ["#tab-einstellungen [data-thema=sicherung] h2", "Eine Datei mit allen Daten und Belegen. Mit Sicherungs-Passwort ist sie verschlüsselt – herunterladen geht ohne Passwort, nur zum Einspielen brauchst du es.", "sicherungs-passwort"],
  ["#fahrten-karte h2", "Zu jeder Rechnung wird die Fahrt zum Veranstaltungsort erfasst. Mit Privatauto zählen 0,30 € je Kilometer als Ausgabe in der EÜR.", "fahrten"],
  ["#ust-titel", "Umstieg von der Kleinunternehmerregelung vormerken bzw. die Zahlen für die Umsatzsteuer-Voranmeldung je Zeitraum.", "umsatzsteuer"],
  ["#ku-titel", "Zeigt, wie nah du an den Umsatzgrenzen für Kleinunternehmer bist – Vorjahr und laufendes Jahr.", "kleinunternehmer-und-fahrzeug-je-jahr"],
  ["#tab-anschaffungen h2", "Geräte über 800 € netto kosten nicht auf einmal, sondern verteilt über die Nutzungsdauer (Abschreibung). Darunter zählen sie sofort.", "anschaffungen"],
  ["#euer-titel", "Einnahmen-Überschuss-Rechnung: Einnahmen nach Zahlungseingang minus Ausgaben nach Bezahlt-Datum. Die Zahlen passen zur Anlage EÜR.", "eür--export"],
  ["#abschluss-titel", "Schreibt das Jahr fest: Rechnungen und Ausgaben lassen sich danach nicht mehr ändern, die EÜR bleibt so, wie sie abgegeben wurde.", "jahr-abschließen"],
  ["#abos-titel", "Regelmäßige Ausgaben wie Musik-Abos oder Software. Die App legt die Ausgabe zum Termin von selbst an.", "abos-wiederkehrende-ausgaben"],
];

/* Auch nach dem Neuaufbau eines Bereichs aufrufen (z. B. Nachlass-Zeile) – setzt nur fehlende Knöpfe ein. */
function infoAnbringen() {
  for (const [sel, text, anker] of INFOS) {
    for (const ziel of $$(sel)) {
      if (ziel.closest(".ein-wahl")) continue;   // seit 1.19.12: Auswahlkarten im Einrichtungs-Assistenten erklären sich selbst
      if (ziel.matches("button") ? ziel.nextElementSibling?.matches(".info-i")
        : (ziel.matches("input, select") ? ziel.closest("label") : ziel).querySelector(".info-i")) continue;   // schon da
      const b = document.createElement("button");
      b.type = "button";
      b.className = "info-i";
      b.textContent = "i";
      b.title = "Was ist das?";
      b.setAttribute("aria-label", "Was ist das?");
      b.dataset.infoText = text;
      b.dataset.infoAnker = anker;
      if (ziel.matches("input[type=checkbox]")) ziel.closest("label").append(b);   // Häkchen: ans Ende der Beschriftung
      else if (ziel.matches("input, select")) ziel.before(b);                      // Feld: an die Beschriftung davor
      else if (ziel.matches("button")) ziel.after(b);
      else if (ziel.matches(".nachlass-box")) {
        const titel = ziel.querySelector(".nachlass-zeile > b");
        titel ? titel.after(b) : ziel.append(b);
      }
      else {
        const sub = ziel.querySelector(":scope > .h2-sub");
        sub ? sub.before(b) : ziel.append(b);
      }
    }
  }
}

function infoZu() {
  $("#info-pop")?.remove();
  $$(".info-i.offen").forEach(b => b.classList.remove("offen"));
}

document.addEventListener("click", e => {
  const b = e.target.closest(".info-i");
  if (!b) {
    if (e.target.closest("#info-pop [data-info-hb]")) {
      const anker = e.target.closest("[data-info-hb]").dataset.infoHb;
      infoZu();
      $$("dialog[open]").forEach(d => d.id !== "handbuch" && d.close());
      return handbuch(anker);
    }
    if (!e.target.closest("#info-pop")) infoZu();
    return;
  }
  e.preventDefault();        // im <label>: Häkchen nicht umschalten
  e.stopPropagation();
  const war = b.classList.contains("offen");
  infoZu();
  if (war) return;
  b.classList.add("offen");
  const pop = document.createElement("div");
  pop.id = "info-pop";
  pop.className = "info-pop";
  pop.setAttribute("role", "dialog");
  pop.innerHTML = `<p></p><button type="button" class="link" data-info-hb="${esc(b.dataset.infoAnker)}">Mehr im Handbuch →</button>`;
  pop.querySelector("p").textContent = b.dataset.infoText;
  (b.closest("dialog") || document.body).append(pop);   // im Dialog bleiben (oberste Ebene)
  infoLegen();
}, true);
document.addEventListener("keydown", e => { if (e.key === "Escape" && $("#info-pop")) { e.stopPropagation(); infoZu(); } }, true);
/* Beim Scrollen mitwandern statt zuzuklappen (sonst schließt automatisches Scrollen das Fenster sofort) */
function infoLegen() {
  const b = $(".info-i.offen"), pop = $("#info-pop");
  if (!b || !pop) return;
  const r = b.getBoundingClientRect(), breite = Math.min(320, window.innerWidth - 16);
  if (r.bottom < 0 || r.top > window.innerHeight) return infoZu();
  pop.style.width = breite + "px";
  pop.style.left = Math.max(8, Math.min(r.left - 20, window.innerWidth - breite - 8)) + "px";
  pop.style.top = (r.bottom + 8) + "px";
  if (r.bottom + 8 + pop.offsetHeight > window.innerHeight - 8) pop.style.top = Math.max(8, r.top - 8 - pop.offsetHeight) + "px";
}
window.addEventListener("scroll", infoLegen, true);
window.addEventListener("resize", infoLegen);

infoAnbringen();
