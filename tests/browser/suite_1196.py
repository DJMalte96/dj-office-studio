"""Seit 1.19.6: Aussehen der PDFs – Stil wählen, Akzentfarbe, Logo hochladen, Vorschau; gespeichert nach dem Neuladen."""
import io
import os
import tempfile

SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    from PIL import Image
    pg.set_viewport_size({"width": 1280, "height": 900})
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1000)
    pg.click(".eins-nav [data-thema=belege-re]"); pg.wait_for_timeout(600)
    ok("Karte „Aussehen der PDFs“ sichtbar", pg.locator("#pdf-stil-karte").is_visible())
    ok("Standard: bisher", pg.get_attribute(".pdf-stile [data-stil=bisher]", "aria-checked") == "true")
    ok("bei „Bisher“ keine Farbe/Logo", "ohne-akzent" in (pg.get_attribute("#pdf-stil-karte", "class") or ""))
    pg.click(".pdf-stile [data-stil=farbig]"); pg.wait_for_timeout(200)
    ok("Farbig gewählt, Standardfarbe im Farbwähler", pg.get_attribute(".pdf-stile [data-stil=farbig]", "aria-checked") == "true"
       and pg.input_value("#pdf-akzent-wahl") == "#2f7d6d")
    pg.locator("#pdf-akzent-wahl").evaluate("(e) => { e.value = '#aa3355'; e.dispatchEvent(new Event('input', {bubbles: true})); }")
    ok("eigene Farbe übernommen", pg.evaluate("document.querySelector('#einstellungen').elements.pdf_akzent.value") == "#aa3355")
    # Logo hochladen (ausgedachtes Bild)
    b = io.BytesIO()
    Image.new("RGBA", (240, 80), (30, 60, 90, 255)).save(b, "PNG")
    pfad = os.path.join(tempfile.mkdtemp(), "logo.png")
    with open(pfad, "wb") as f:
        f.write(b.getvalue())
    pg.locator("#pdf-logo-datei").set_input_files(pfad); pg.wait_for_timeout(1200)
    ok("Logo wird angezeigt", pg.locator("#pdf-logo-bild").is_visible() and pg.locator("#pdf-logo-weg").is_visible())
    # Vorschau-Adresse liefert ein PDF
    r = pg.request.get(URL + "api/einstellungen/pdf-vorschau?stil=farbig&akzent=%23aa3355")
    ok("Vorschau ist ein PDF", r.ok and r.body()[:5] == b"%PDF-")
    pg.click("#einstellungen button[type=submit]"); pg.wait_for_timeout(1200)
    pg.reload(); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1000)
    pg.click(".eins-nav [data-thema=belege-re]"); pg.wait_for_timeout(600)
    ok("nach dem Neuladen: farbig mit eigener Farbe", pg.get_attribute(".pdf-stile [data-stil=farbig]", "aria-checked") == "true"
       and pg.input_value("#pdf-akzent-wahl") == "#aa3355")
    pg.click("#pdf-akzent-standard"); pg.wait_for_timeout(200)
    ok("„Farbe des Stils“ setzt zurück", pg.input_value("#pdf-akzent-wahl") == "#2f7d6d")
    pg.click("#pdf-logo-weg"); pg.wait_for_timeout(800)
    ok("Logo entfernt", not pg.locator("#pdf-logo-bild").is_visible())
    pg.click(".pdf-stile [data-stil=bisher]")
    pg.click("#einstellungen button[type=submit]"); pg.wait_for_timeout(1000)
