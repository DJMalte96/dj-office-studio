"""Seit 1.19.12: Einrichtungs-Assistent bei neuer Installation – durchklicken, speichern, danach Rundgang; wiederholbar."""
SZENARIO = "leer"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.set_viewport_size({"width": 1267, "height": 900})
    pg.goto(URL); pg.wait_for_timeout(2500)
    ok("Assistent öffnet sich", pg.locator("#einrichtung").is_visible())
    ok("kein zweites Fenster (Hinweis/Rundgang)", not pg.locator("#hinweis-dialog").is_visible() and not pg.locator("#tour-frage").is_visible())

    def weiter():
        pg.click("#einrichtung [data-ein=weiter]"); pg.wait_for_timeout(700)

    def schritt():
        return pg.evaluate("[...document.querySelectorAll('#ein-form section')].find(s => !s.hidden).dataset.schritt")

    weiter()
    ok("Hinweis bestätigt", pg.request.get(URL + "api/absender").json()["hinweis_bestaetigt"])
    pg.fill("#ein-form [name=name]", "Max Beispiel"); pg.fill("#ein-form [name=strasse]", "Musterweg 1")
    pg.type("#ein-form [name=plz_ort]", "12345 Musterstadt")
    ok("Ort fürs Datum vorgeschlagen", pg.input_value("#ein-form [name=ort_fuer_datum]") == "Musterstadt")
    weiter()
    pg.click("#ein-form .ein-wahl label:has(input[value=nein])")
    ok("USt-Felder bei „Mit Umsatzsteuer“", pg.locator("#ein-ust").is_visible())
    pg.fill("#ein-form [name=steuernummer]", "12/345/67890")
    weiter()
    pg.fill("#ein-form [name=iban]", "DE02 1203 0000 0000 2020 99")
    pg.dispatch_event("#ein-form [name=iban]", "input")
    weiter()
    ok("falsche IBAN hält an", schritt() == "bank" and "stimmt nicht" in pg.inner_text("#ein-iban-pruef"))
    pg.fill("#ein-form [name=iban]", "DE02 1203 0000 0000 2020 51"); pg.dispatch_event("#ein-form [name=iban]", "input")
    weiter()
    pg.fill("#ein-form [name=startnummer]", "38"); pg.fill("#ein-form [name=nummer_praefix]", "RE-")
    ok("Nummer-Vorschau", pg.inner_text("#ein-nr-bsp") == "RE-038")
    weiter()
    pg.click("#einrichtung [data-stil=klassisch]")
    weiter()
    pg.click("#einrichtung [data-ein=ueberspringen]"); pg.wait_for_timeout(400)   # Fahrten überspringen
    ok("Überspringen → Ablage", schritt() == "ablage")
    weiter()
    ok("Zusammenfassung", "RE-038" in pg.inner_text("#ein-brief") and "Max Beispiel" in pg.inner_text("#ein-brief"))
    box = pg.evaluate("(() => { const r = document.querySelector('#einrichtung').getBoundingClientRect(); return r.bottom <= innerHeight && r.right <= innerWidth; })()")
    ok("Fenster passt ins Bild", box)
    weiter()   # Rundgang starten
    ok("Rundgang startet", pg.locator(".tour-karte").is_visible())
    w = pg.request.get(URL + "api/einstellungen").json()
    ok("gespeichert", w["name"] == "Max Beispiel" and w["ort_fuer_datum"] == "Musterstadt" and w["kleinunternehmer"] is False
       and w["iban"] == "DE02120300000000202051" and w["startnummer"] == 38 and w["pdf_stil"] == "klassisch")
    a = pg.request.get(URL + "api/absender").json()
    ok("Assistent und Rundgang erledigt", not a["einrichtung_anbieten"] and not a["rundgang_anbieten"] and a["vollstaendig"])
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    pg.reload(); pg.wait_for_timeout(2000)
    ok("nach Reload kein Assistent", not pg.locator("#einrichtung").is_visible())
    # Wiederholen aus den Einstellungen: Werte vorausgefüllt, Esc schließt
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(700)
    pg.click(".eins-nav [data-thema=app]"); pg.wait_for_timeout(300)
    pg.click("#einrichtung-starten"); pg.wait_for_timeout(800)
    ok("wiederholen: ohne Hinweis-Kasten", pg.locator("#einrichtung").is_visible() and not pg.locator("#ein-gewaehr").is_visible())
    weiter()
    ok("wiederholen: Name vorausgefüllt", pg.input_value("#ein-form [name=name]") == "Max Beispiel")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    ok("Esc schließt", not pg.locator("#einrichtung").is_visible())
    # Handy
    pg.set_viewport_size({"width": 390, "height": 760})
    pg.click("#einrichtung-starten") if pg.locator("#einrichtung-starten").is_visible() else pg.evaluate("einrichtungStarten()")
    pg.wait_for_timeout(800)
    breit = pg.evaluate("(() => { const d = document.querySelector('#einrichtung'); return d.scrollWidth <= d.clientWidth + 1 && d.getBoundingClientRect().right <= innerWidth; })()")
    ok("Handy: nichts ragt heraus", breit)
