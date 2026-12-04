"""Seit 1.19.10: doppelt vergebene Rechnungsnummer im Import – Hinweis, nicht vorab angehakt, Übernahme als „-2“."""
import os
import sys
import tempfile

SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from test_import_original_1197 import word_rechnung
    ordner = tempfile.mkdtemp()
    pfade = []
    for name, datum in (("erste.pdf", "12.03.24"), ("zweite.pdf", "05.09.24")):
        pfade.append(os.path.join(ordner, name))
        with open(pfade[-1], "wb") as f:
            f.write(word_rechnung("728", datum))
    pg.set_viewport_size({"width": 1267, "height": 900})
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    def importieren(pfad):
        pg.evaluate("oeffneImport()"); pg.wait_for_timeout(500)
        pg.locator("#import-dateien").set_input_files(pfad); pg.wait_for_timeout(2000)

    importieren(pfade[0])
    pg.click("#import-ok"); pg.wait_for_timeout(2000)
    importieren(pfade[1])
    haken = pg.locator('#import-ergebnis input[data-grp="rechnungen"]').first
    ok("Hinweis „Nr. doppelt → 728-2“", pg.locator("#import-ergebnis .tag.warn", has_text="728-2").count() == 1)
    ok("Vergleich mit der vorhandenen Rechnung", "12.03.24" in (pg.text_content("#import-ergebnis .import-doppelt") or ""))
    ok("nicht vorab angehakt", not haken.is_checked())
    haken.check()
    pg.click("#import-ok"); pg.wait_for_timeout(2000)
    nummern = {r["nummer"]: r for r in pg.request.get(URL + "api/rechnungen").json()}
    ok("als 728-2 übernommen", "728-2" in nummern and nummern["728-2"]["datum"] == "2024-09-05")
    pg.evaluate("showTab('liste')"); pg.wait_for_timeout(1200)
    zeile = pg.locator(f'#liste-body tr[data-id="{nummern["728-2"]["id"]}"]')
    ok("Archiv zeigt „Original-Nr. 728“", zeile.locator(".tag.orig-nr", has_text="728").count() == 1)
    breit = pg.evaluate("(() => { const t = document.querySelector('#liste-body').closest('table'); return t.scrollWidth <= t.parentElement.clientWidth + 1; })()")
    ok("Tabelle passt in die Karte", breit)
