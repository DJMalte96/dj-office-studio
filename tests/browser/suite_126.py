"""Seit 1.26: offene Anzahlung vor der Feier auf der Startseite, Steuer-Schätzung, Investitionsabzug, Belegfoto-Prüfung
beim Hochladen und Preisblatt für Kunden. Erfundene Daten."""
import io
import os
import tempfile
from datetime import date, timedelta

SZENARIO = "basis"
H = {"X-DJOS": "1"}


def _unscharf():
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (1500, 2400), (245, 245, 240))
    d = ImageDraw.Draw(im)
    for i in range(30):
        d.text((120, 100 + i * 60), f"Pos {i}  Kabel XLR   {i + 10},50 EUR", fill=(30, 30, 30), font_size=34)
    pfad = os.path.join(tempfile.mkdtemp(), "verwackelt.jpg")
    im.filter(ImageFilter.GaussianBlur(7)).save(pfad, "JPEG")
    return pfad


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    J = pg.evaluate("new Date().getFullYear()")
    heute = date.today()

    # ---------- Anzahlung vor der Feier ----------
    feier = (heute + timedelta(days=5)).isoformat()
    r = pg.request.post(URL + "api/rechnungen", headers=H, data={
        "nummer": "A-126", "datum": heute.isoformat(), "rechnungsart": "anzahlung",
        "kunde": {"name": "Lena Demo", "strasse": "Parkweg 7", "plz": "12345", "ort": "Musterstadt"},
        "zahlungsbedingung": "Bitte innerhalb der nächsten 30 Tage überweisen.",
        "positionen": [{"beschreibung": "Anzahlung Hochzeit", "lieferdatum": feier, "preis": 300}]})
    ok("Anzahlungsrechnung angelegt", r.status == 201)
    rid = r.json()["id"]
    pg.evaluate("showTab('start')"); pg.wait_for_timeout(2000)
    chip = pg.locator("#start button", has_text="Anzahlung Lena offen")
    ok("Hinweis oben: Anzahlung offen", chip.count() == 1 and "in 5 Tagen" in chip.inner_text())
    karte = pg.locator(f'#start .start-karte[data-rechnung="{rid}"]')
    ok("Karte bei „Geld kommt rein“", karte.count() == 1 and "Feier in 5 Tagen" in karte.inner_text())
    ok("Erinnerung und WhatsApp auf der Karte", karte.locator("[data-start=mahnen]").count() == 1
       and karte.locator("[data-start=wa-erinnern]").count() == 1)

    # ---------- Steuer-Schätzung ----------
    pg.evaluate("showTab('finanzen')"); pg.wait_for_timeout(1800)
    ok("Karte Steuer-Schätzung", pg.locator("#schaetzung-karte").is_visible() and "Auf deinen DJ-Gewinn" in pg.inner_text("#sz-ergebnis"))
    pg.click("#sz-angaben-knopf"); pg.wait_for_timeout(200)
    ok("Angaben aufgeklappt", pg.locator("#sz-angaben").is_visible())
    pg.fill("#sz-eigen", "30000"); pg.wait_for_timeout(1600)
    text = pg.inner_text("#sz-ergebnis")
    ok(f"mit erwartetem Gewinn gerechnet: {text[:80]!r}", "30.000,00" in text and "von dir geschätzt" in text)
    pg.select_option("#sz-zusammen", "1"); pg.wait_for_timeout(1200)
    ok("bei „zusammen“ Hinweis auf beide Einkommen", pg.locator(".sz-paar").is_visible())
    pg.select_option("#sz-zusammen", "0"); pg.fill("#sz-eigen", ""); pg.wait_for_timeout(1500)

    # ---------- Investitionsabzug ----------
    pg.evaluate("showTab('anschaffungen')"); pg.wait_for_timeout(1500)
    ok("Karte Investitionsabzug", pg.locator("#iab-karte").is_visible())
    pg.click("#iab-neu"); pg.wait_for_timeout(500)
    ok("Dialog offen", pg.locator("#iab-dialog").is_visible())
    pg.fill("#iab-form [name=beschreibung]", "Neue Boxen")
    pg.fill("#iab-form [name=kosten]", "3.000"); pg.wait_for_timeout(200)
    ok(f"Vorschau: {pg.inner_text('#iab-vorschau')!r}", "1.500,00" in pg.inner_text("#iab-vorschau") and f"31.12.{J + 3}" in pg.inner_text("#iab-vorschau"))
    pg.click("#iab-form button[type=submit]"); pg.wait_for_timeout(1200)
    zeile = pg.locator("#iab-body tr").first
    ok(f"in der Liste: {zeile.inner_text()[:80]!r}", "Neue Boxen" in zeile.inner_text() and "1.500,00" in zeile.inner_text())
    zeile.locator("[data-iab-bearbeiten]").click(); pg.wait_for_timeout(500)
    ok("Bearbeiten zeigt die Werte", pg.input_value("#iab-form [name=beschreibung]") == "Neue Boxen" and pg.locator("#iab-loeschen").is_visible())
    pg.evaluate("window.confirm = () => true")
    pg.click("#iab-loeschen"); pg.wait_for_timeout(800)
    ok("gelöscht", "Noch nichts geplant" in pg.inner_text("#iab-body"))

    # ---------- Belegfoto-Prüfung ----------
    pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1500)
    pg.locator("#beleg-dateien").set_input_files(_unscharf()); pg.wait_for_timeout(4000)
    ok("Hinweis auf schlecht lesbares Foto", pg.locator("#foto-dialog").is_visible() and "verwackelt.jpg" in pg.inner_text("#foto-liste")
       and "unscharf" in pg.inner_text("#foto-liste"))
    pg.click("#foto-ok"); pg.wait_for_timeout(200)
    ok("geschlossen", not pg.locator("#foto-dialog").is_visible())

    # ---------- Preisblatt ----------
    for j in pg.request.get(URL + "api/preislisten").json()["listen"]:
        pg.request.delete(URL + f"api/preislisten/{j}", headers=H)
    liste = {"leistungen": [{"name": "Hochzeit", "art": "grund", "preis": 900, "stunden": 6, "weitere": 90},
                            {"name": "Kofferjob", "art": "fest", "preis": 400}],
             "extras": [{"name": "Lichtpaket", "preis": 150, "je": "pauschal"}],
             "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50}],
             "anfahrt": {"satz": 0.5, "frei_km": 20, "hin_rueck": True}}
    pg.request.put(URL + f"api/preislisten/{J}", headers=H, data={"liste": liste})
    pg.evaluate("showTab('preise')"); pg.wait_for_timeout(1500)
    ok("Knopf Preisblatt", pg.locator("#pb-oeffnen").is_visible())
    pg.click("#pb-oeffnen"); pg.wait_for_timeout(400)
    ok("Dialog mit Auswahl", pg.locator("#pb-dialog").is_visible() and pg.locator("#pb-wahl [data-pb=leistungen]").count() == 2
       and pg.locator("#pb-wahl [data-pb=extras]").count() == 1 and pg.locator("#pb-zuschlaege").count() == 1)
    ok("Überschrift vorbelegt", pg.input_value("#pb-titel") == f"Preise {J}")
    r = pg.request.post(URL + f"api/preislisten/{J}/blatt", headers=H, data={"leistungen": [0], "extras": [], "anfahrt": False})
    ok("PDF kommt", r.status == 200 and r.body()[:5] == b"%PDF-")
    pg.click("#pb-zu")
