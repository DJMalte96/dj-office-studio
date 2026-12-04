"""Seit 1.19.7: Import bewahrt das Original-PDF; ein zweiter Import ergänzt das Original bei vorhandener Nummer."""
import os
import sys
import tempfile

SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    from test_import_original_1197 import word_rechnung
    original = word_rechnung("701")
    pfad = os.path.join(tempfile.mkdtemp(), "alte-rechnung.pdf")
    with open(pfad, "wb") as f:
        f.write(original)

    def importieren():
        pg.evaluate("oeffneImport()"); pg.wait_for_timeout(500)
        pg.locator("#import-dateien").set_input_files(pfad); pg.wait_for_timeout(2000)

    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    importieren()
    ok("Rechnung 701 erkannt und angehakt", pg.locator('#import-ergebnis input[data-grp="rechnungen"]').first.is_checked())
    pg.click("#import-ok"); pg.wait_for_timeout(2000)
    inv = next(r for r in pg.request.get(URL + "api/rechnungen").json() if r["nummer"] == "701")
    ok("Beschreibung ohne Fußzeile", "IBAN" not in inv["positionen"][0]["beschreibung"])
    ok("PDF ist das Original", pg.request.get(URL + f"api/rechnungen/{inv['id']}/pdf").body() == original)
    # noch einmal importieren: Nummer vorhanden, Original schon da → nicht angehakt, kein „Original ergänzen“
    importieren()
    ok("zweiter Import: nicht angehakt", not pg.locator('#import-ergebnis input[data-grp="rechnungen"]').first.is_checked())
    ok("kein „Original ergänzen“", pg.locator("#import-ergebnis .tag", has_text="Original ergänzen").count() == 0)
    pg.click("#import-abbrechen"); pg.wait_for_timeout(300)
