"""Seit 1.21: „Per WhatsApp erinnern“ auf der Startseite, Änderungsverlauf, Aufbewahrungsfristen („Jahr aufräumen“),
Selbst-Update im Update-Hinweis (Server-Antworten nachgestellt). Erfundene Daten."""
SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.context.route("https://wa.me/**", lambda r: r.abort())
    pg.add_init_script("localStorage.setItem('versandWeg', 'mail')")
    # alte Rechnung von 2012 – alle Fristen abgelaufen (erfundene Kundin)
    r = pg.request.post(URL + "api/rechnungen", headers={"X-DJOS": "1"}, data={
        "nummer": "900", "datum": "2012-06-02", "fahrt_erfassen": False,
        "kunde": {"name": "Erika Uralt", "strasse": "Alte Gasse 1", "plz": "12399", "ort": "Altdorf"},
        "zahlungsbedingung": "Bitte innerhalb von 8 Tagen überweisen.",
        "positionen": [{"beschreibung": "DJ – Hochzeit", "lieferdatum": "2012-06-02", "preis": 500}]})
    ok("alte Rechnung angelegt", r.status == 201)
    alt_id = r.json()["id"]
    pg.request.patch(URL + f"api/rechnungen/{alt_id}/bezahlt", headers={"X-DJOS": "1"}, data={"bezahlt": True})
    pg.request.put(URL + f"api/rechnungen/{alt_id}/bezahlt_am", headers={"X-DJOS": "1"}, data={"bezahlt_am": "2012-06-10"})

    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # ---------- WhatsApp-Erinnerung von der Startseite ----------
    karte = pg.locator('#start .start-karte.rot:has([data-start="wa-erinnern"])').first
    ok("überfällige Karte mit WhatsApp-Knopf", karte.count() == 1)
    nummer = karte.inner_text()
    # Rückfrage „noch keine Zahlungserinnerung – jetzt erstellen?“ nimmt das Test-Gerüst an
    karte.locator('[data-start="wa-erinnern"]').click(); pg.wait_for_timeout(1800)
    ok("Versand öffnet auf WhatsApp", pg.locator("#versand").is_visible() and pg.locator("#versand-wa").is_visible())
    ok("mit der neuen Zahlungserinnerung", "Zahlungserinnerung" in pg.locator("#versand-dokument option:checked").inner_text())
    ok("Text erinnert ans Bezahlen", "Hallo " in pg.input_value("#wa-text"))
    ok("gewohnte Wahl bleibt E-Mail", pg.evaluate("localStorage.getItem('versandWeg')") == "mail")
    pg.click("#versand-abbrechen")
    ok("Karte zeigt die Erinnerung", "Erinnerung" in pg.locator('#start .start-karte.rot').first.inner_text() or "Erinnerung" in nummer)

    # ---------- Verlauf ----------
    pg.evaluate("showTab('liste')"); pg.wait_for_timeout(1200)
    pg.locator('#offen tr[data-id] [data-act="verlauf"]').first.click(); pg.wait_for_timeout(900)
    text = pg.inner_text("#verlauf-liste")
    ok("Verlauf zeigt Anlegen und Erinnerung", "Rechnung angelegt" in text and "Zahlungserinnerung erstellt" in text)
    ok("Verlauf zeigt Festschreiben", "Festgeschrieben" in text)
    pg.click("#verlauf-zu")
    pg.locator('#liste-body tr[data-id] [data-act="verlauf"]').first.click(); pg.wait_for_timeout(900)
    ok("Verlauf auch im Archiv", pg.locator("#verlauf-dialog").is_visible() and pg.locator("#verlauf-liste li").count() >= 2)
    pg.click("#verlauf-zu")

    # ---------- Aufbewahrungsfristen ----------
    pg.evaluate("showTab('euer')"); pg.wait_for_timeout(1500)
    jahre = pg.inner_text("#aufb-jahre")
    ok("Jahre mit Fristen", "2012" in jahre and "2024" in jahre and "Darf ab 01.01.2036 weg" in jahre)
    ok("nur 2012 aufräumbar", pg.locator("[data-aufb-jahr]").count() == 1)
    ok("keine alten Kunden", "Keine alten Kundendaten" in pg.inner_text("#aufb-kunden"))
    pg.click('[data-aufb-jahr="2012"]'); pg.wait_for_timeout(400)
    ok("Dialog: erst Sicherung", pg.locator("#aufb-dialog").is_visible() and pg.locator("#aufb-los").is_disabled())
    pg.click("#aufb-sichern"); pg.wait_for_timeout(800)
    ok("Sicherung-Dialog geht auf", pg.locator("#sp-laden").is_visible())
    pg.evaluate("$('#sp-laden').close()")
    pg.check("#aufb-ok")
    ok("nach Haken: löschen möglich", not pg.locator("#aufb-los").is_disabled())
    pg.click("#aufb-los"); pg.wait_for_timeout(1500)
    ok("Jahr 2012 aufgeräumt", not pg.locator("#aufb-dialog").is_visible() and "2012" not in pg.inner_text("#aufb-jahre"))
    ok("Rechnung weg", pg.request.get(URL + f"api/rechnungen/{alt_id}").status == 404)
    pg.evaluate("aufbewahrungLaden()"); pg.wait_for_timeout(800)
    ok("Kundin erscheint erst nach 10 Jahren", "Erika Uralt" not in pg.inner_text("#aufb-kunden"))

    # ---------- Selbst-Update (Antworten des Servers nachgestellt) ----------
    schritte = iter(["laden", "pruefen", "sichern", "neustart"])
    pg.route("**/api/update", lambda r: r.fulfill(json={"aktiv": True, "verfuegbar": True, "installiert": "1.21.0", "neueste": "1.22.0",
                                                          "url": "https://example.invalid/release", "installierbar": True}))
    pg.route("**/api/update/installieren", lambda r: r.fulfill(status=202, json={"schritt": "laden"}))
    pg.route("**/api/update/stand", lambda r: r.fulfill(json={"schritt": next(schritte, "neustart"), "prozent": 40}))
    pg.evaluate("localStorage.removeItem('update-ausgeblendet'); state.absender.desktop = true; pruefeUpdate()"); pg.wait_for_timeout(800)
    ok("Update-Hinweis mit „Jetzt aktualisieren“", pg.locator("#update-banner").is_visible() and pg.locator("#update-jetzt").is_visible())
    pg.click("#update-jetzt"); pg.wait_for_timeout(3500)
    ok("Fortschritt bis zum Neustart", "Startet neu" in pg.inner_text("#update-fortschritt"))
    pg.unroute("**/api/update/stand")
    pg.route("**/api/update/stand", lambda r: r.fulfill(json={"schritt": "fehler", "fehler": "Die Prüfsumme des Pakets stimmt nicht."}))
    pg.evaluate("$('#update-jetzt').disabled = false")
    pg.click("#update-jetzt"); pg.wait_for_timeout(1500)
    ok("Fehler: alte Version bleibt", "bisherige Version bleibt" in pg.inner_text("#update-fortschritt") and not pg.locator("#update-jetzt").is_disabled())
