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

    # Seit 1.19.9: Schildchen unter der Nummer statt eigenem Knopf (Zeile bleibt schmal)
    pg.evaluate("showTab('liste')"); pg.wait_for_timeout(1200)
    zeile = pg.locator(f'#liste-body tr[data-id="{inv["id"]}"]')
    ok("Schildchen „Original ✓“", zeile.locator('button[data-act="orig-weg"]').count() == 1)
    ok("kein zusätzlicher Knopf in der Knopfleiste", zeile.locator('td.btns button[data-act="original"]').count() == 0)
    breit = pg.evaluate("(() => { const t = document.querySelector('#liste-body').closest('table'); return t.scrollWidth <= t.parentElement.clientWidth + 1; })()")
    ok("Tabelle passt in die Karte", breit)
    zeile.locator('button[data-act="orig-weg"]').click(); pg.wait_for_timeout(1200)   # Rückfrage wird bestätigt
    ok("Original entfernt → „Original hochladen“", zeile.locator('button[data-act="original"]').count() == 1)
    with pg.expect_file_chooser() as fc:
        zeile.locator('button[data-act="original"]').click()
    fc.value.set_files(pfad); pg.wait_for_timeout(1500)
    ok("Hinweis nach dem Hochladen", "Original bei" in (pg.text_content("#toast") or ""))
    ok("PDF ist wieder das Original", pg.request.get(URL + f"api/rechnungen/{inv['id']}/pdf").body() == original)

    # Seit 1.19.9: Original mit anderem Datum → Rückfrage (wird bestätigt) → Datum im Archiv übernommen
    pfad2 = os.path.join(tempfile.mkdtemp(), "original-2023.pdf")
    with open(pfad2, "wb") as f:
        f.write(word_rechnung("701", "28.08.23"))
    zeile.locator('button[data-act="orig-weg"]').click(); pg.wait_for_timeout(1200)
    with pg.expect_file_chooser() as fc:
        zeile.locator('button[data-act="original"]').click()
    fc.value.set_files(pfad2); pg.wait_for_timeout(2500)
    neu = next(r for r in pg.request.get(URL + "api/rechnungen").json() if r["nummer"] == "701")
    ok("Datum aus dem Original übernommen", neu["datum"] == "2023-08-28" and neu["bezahlt_am"] == "2023-08-28")
    ok("Archiv zeigt das neue Datum", "28.08.23" in (zeile.text_content() or ""))
    ok("kein gelbes Schildchen mehr", zeile.locator('button[data-act="orig-datum"]').count() == 0)
