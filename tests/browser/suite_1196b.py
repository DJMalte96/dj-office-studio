"""Seit 1.19.6: „An Paperless senden“ mit allen markierten Rechnungen überspringt schon übertragene (keine Duplikate)."""
import os
import tempfile

SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    eingang = tempfile.mkdtemp()
    h = {"X-DJOS": "1"}
    pg.request.put(URL + "api/einstellungen", data={"paperless_installiert": True, "paperless_eingangsordner": eingang}, headers=h)
    rechnungen = pg.request.get(URL + "api/rechnungen").json()
    bezahlt = [r for r in rechnungen if r.get("bezahlt")]
    erste = bezahlt[0]["id"]
    pg.request.post(URL + "api/paperless", data={"ids": [erste], "art": "rechnung"}, headers=h)
    ok("eine Rechnung vorab übertragen", len(os.listdir(eingang)) == 1)

    meldungen = []
    pg.on("dialog", lambda d: meldungen.append(d.message))
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close()); showTab('liste')"); pg.wait_for_timeout(1500)
    zeilen = pg.locator("#liste-body tr[data-id]").count()
    pg.check("#auswahl-alle"); pg.wait_for_timeout(300)
    ok("Knopf „An Paperless senden“ sichtbar", pg.locator("#btn-auswahl-paperless").is_visible())
    pg.click("#btn-auswahl-paperless"); pg.wait_for_timeout(2500)
    ok("Rückfrage nennt das Überspringen", any("übersprungen" in m for m in meldungen))
    ok(f"nur die {zeilen - 1} neuen im Eingang (plus die erste)", len(os.listdir(eingang)) == zeilen)
    ok("keine Datei doppelt (kein _2)", not any("_2.pdf" in n for n in os.listdir(eingang)))
