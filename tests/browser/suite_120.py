"""Seit 1.20: Unterlagen ablegen (mit Frist, Papierkorb, Suche) und eine Rechnung per WhatsApp verschicken. Erfundene Daten."""
SZENARIO = "basis"

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    from datetime import date, timedelta
    frist = (date.today() + timedelta(days=12)).isoformat()
    # WhatsApp nie wirklich aufrufen – nur prüfen, dass der Link entsteht
    links = []
    pg.context.route("https://wa.me/**", lambda r: (links.append(r.request.url), r.abort()))

    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # ---------- Unterlagen ----------
    pg.click('#menu-dokumente .menu-kopf'); pg.click('nav [data-tab="unterlagen"]'); pg.wait_for_timeout(900)
    ok("Seite Unterlagen leer mit Vorschlägen", pg.locator("#ul-ablage [data-ul-idee]").count() >= 3)
    pg.click('#ul-ablage [data-ul-idee="gewerbe"]'); pg.wait_for_timeout(400)
    ok("Vorschlag füllt Name und Bereich", pg.input_value("#ul-name") == "Gewerbeanmeldung" and pg.input_value("#ul-bereich") == "gewerbe")
    pg.click("#ul-speichern"); pg.wait_for_timeout(500)
    ok("ohne Datei nicht gespeichert", pg.locator("#ul-dialog").is_visible())
    pg.set_input_files("#ul-datei", files=[{"name": "Gewerbeanmeldung.pdf", "mimeType": "application/pdf", "buffer": PDF}])
    pg.fill('#ul-form [name="gueltig_bis"]', frist)
    pg.click("#ul-speichern"); pg.wait_for_timeout(1200)
    ok("abgelegt", not pg.locator("#ul-dialog").is_visible() and pg.locator("#ul-ablage .ul-zeile").count() == 1)
    ok("Frist-Karte zeigt die Unterlage", "noch 12 Tage" in pg.inner_text("#ul-fristen"))
    ok("Filter mit Bereich Gewerbe", "Gewerbe" in pg.inner_text("#ul-filter"))

    pg.click('#ul-ablage [data-ul-act="bearbeiten"]'); pg.wait_for_timeout(400)
    ok("Bearbeiten ohne Datei-Feld", not pg.locator("#ul-datei-label").is_visible())
    pg.fill("#ul-name", "Gewerbeanmeldung 2021"); pg.click("#ul-speichern"); pg.wait_for_timeout(900)
    ok("Name geändert", "Gewerbeanmeldung 2021" in pg.inner_text("#ul-ablage"))

    pg.fill("#ul-suche", "versicherung"); pg.wait_for_timeout(300)
    ok("Suche ohne Treffer", "Nichts gefunden" in pg.inner_text("#ul-ablage"))
    pg.fill("#ul-suche", "gewerbe 2021"); pg.wait_for_timeout(300)
    ok("Suche findet", pg.locator("#ul-ablage .ul-zeile").count() == 1)
    pg.fill("#ul-suche", "")

    pg.click('#ul-fristen [data-ul-act="erledigt"]'); pg.wait_for_timeout(900)
    ok("Frist erledigt → Karte weg", pg.inner_text("#ul-fristen").strip() == "")

    pg.click('#ul-ablage [data-ul-act="loeschen"]'); pg.wait_for_timeout(900)
    ok("im Papierkorb", pg.locator("#ul-papierkorb").is_visible() and pg.locator("#ul-ablage .ul-zeile").count() == 0)
    pg.click("#ul-papierkorb summary"); pg.click('#ul-papierkorb [data-ul-act="zurueck"]'); pg.wait_for_timeout(900)
    ok("wiederhergestellt", pg.locator("#ul-ablage .ul-zeile").count() == 1 and not pg.locator("#ul-papierkorb").is_visible())

    # Schnellsuche findet die Unterlage
    pg.click("#suche-knopf"); pg.wait_for_timeout(800)
    pg.fill("#suche-eingabe", "gewerbeanmeldung"); pg.wait_for_timeout(500)
    ok("Schnellsuche: Gruppe Unterlagen", "Unterlagen" in pg.inner_text("#suche-liste"))
    pg.keyboard.press("Escape")

    # ---------- WhatsApp ----------
    inv = pg.evaluate("api('rechnungen').then(l => l.find(r => !r.bezahlt && !r.storno_von && !r.festgeschrieben) || l.find(r => !r.festgeschrieben))")
    pg.evaluate(f"api('rechnungen/{inv['id']}').then(r => oeffneVersand('rechnung', r))"); pg.wait_for_timeout(1500)
    pg.click('#versand [data-weg="wa"]'); pg.wait_for_timeout(300)
    ok("WhatsApp-Ansicht", pg.locator("#versand-wa").is_visible() and not pg.locator("#versand-mail").is_visible()
       and pg.locator("#wa-oeffnen").is_visible() and "per WhatsApp" in pg.inner_text("#versand-titel"))
    ok("Text mit Vornamen", pg.input_value("#wa-text").startswith("Hallo ") and inv["nummer"] in pg.input_value("#wa-text"))
    pg.fill("#wa-nummer", "abc"); pg.click("#wa-oeffnen"); pg.wait_for_timeout(400)
    ok("falsche Nummer: kein Link", not links and not pg.locator("#wa-bestaetigen").is_visible())
    pg.fill("#wa-nummer", "0170 1234567"); pg.dispatch_event("#wa-nummer", "input")
    ok("Nummer speichern angeboten", pg.locator("#wa-speichern-label").is_visible())
    pg.click("#wa-oeffnen"); pg.wait_for_timeout(1500)
    for p in pg.context.pages[1:]:
        p.close()
    ok("wa.me-Link mit Nummer und Text", any(l.startswith("https://wa.me/491701234567?text=Hallo") for l in links))
    ok("Rückfrage „Abgeschickt?“", pg.locator("#wa-bestaetigen").is_visible())
    pg.click("#wa-ja"); pg.wait_for_timeout(1500)
    r = pg.request.get(URL + f"api/rechnungen/{inv['id']}").json()
    ok("als verschickt vermerkt und festgeschrieben", r["festgeschrieben"] and r["versand"][-1]["an"] == "WhatsApp +491701234567")
    ok("Dialog zu", not pg.locator("#versand").is_visible())

    # nächstes Mal wieder WhatsApp, Umschalten zurück auf Mail geht
    pg.evaluate(f"api('rechnungen/{inv['id']}').then(r => oeffneVersand('rechnung', r))"); pg.wait_for_timeout(1500)
    ok("merkt sich WhatsApp", pg.locator("#versand-wa").is_visible())
    pg.click('#versand [data-weg="mail"]'); pg.wait_for_timeout(300)
    ok("zurück auf E-Mail", not pg.locator("#versand-wa").is_visible() and not pg.locator("#wa-oeffnen").is_visible()
       and "senden" in pg.inner_text("#versand-titel"))
    pg.click("#versand-abbrechen")
