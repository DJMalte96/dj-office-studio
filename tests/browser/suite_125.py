"""Seit 1.25: Festpreis im Preiskalkulator, Schnell-Angebot aus der Preisliste, Hinweis auf veraltete Preise beim
Übernehmen eines Angebots, „Doppelt bezahlt?“ bei den Ausgaben und die Jahres-Checkliste. Erfundene Daten."""
SZENARIO = "basis"
H = {"X-DJOS": "1"}


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    J = pg.evaluate("new Date().getFullYear()")
    for j in pg.request.get(URL + "api/preislisten").json()["listen"]:
        pg.request.delete(URL + f"api/preislisten/{j}", headers=H)
    liste = {"leistungen": [{"name": "Hochzeit", "art": "grund", "preis": 900, "stunden": 6, "weitere": 90},
                            {"name": "Kofferjob", "art": "fest", "preis": 400}],
             "extras": [{"name": "Lichtpaket", "preis": 150, "je": "pauschal", "wahl": True},
                        {"name": "Nebel", "preis": 20, "je": "pauschal", "wahl": False}],
             "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50}],
             "anfahrt": {"satz": 0.5, "frei_km": 0, "hin_rueck": True}}
    ok("Liste gespeichert", pg.request.put(URL + f"api/preislisten/{J}", headers=H, data={"liste": liste}).status == 200)

    # ---------- Festpreis ----------
    pg.evaluate("showTab('preise')"); pg.wait_for_timeout(1200)
    z = pg.locator("#kalk-leistungen tbody tr").nth(1)
    ok("Preisart Festpreis", z.locator(".kl-art").input_value() == "fest" and z.locator(".kl-stunden").count() == 0)
    ok(f"Beispiel Festpreis: {z.locator('.kalk-bsp').inner_text()}", z.locator(".kalk-bsp").inner_text() == "immer 400 €")
    ok("Schnell-Angebot auch im Preiskalkulator", pg.locator("#kalk-karte [data-schnell]").is_visible())

    # ---------- Schnell-Angebot ----------
    pg.evaluate("showTab('angebote')"); pg.wait_for_timeout(1000)
    ok("Knopf Schnell-Angebot", pg.locator("#angebote-alle [data-schnell]").is_visible())
    pg.click("#angebote-alle [data-schnell]"); pg.wait_for_timeout(300)
    ok("Dialog offen", pg.locator("#schnell-dialog").is_visible())
    pg.fill("#sa-datum", f"31.12.{J}"); pg.locator("#sa-datum").dispatch_event("change"); pg.wait_for_timeout(300)
    pg.select_option("#sa-leistung", label="Hochzeit"); pg.wait_for_timeout(200)
    pg.fill("#sa-von", "20:00"); pg.wait_for_timeout(300)
    ok(f"Ende aus den Stunden der Liste: {pg.input_value('#sa-bis')}", pg.input_value("#sa-bis") == "02:00")
    pg.check("#sa-extras input[data-name='Nebel']"); pg.check("#sa-extras input[data-name='Lichtpaket']"); pg.wait_for_timeout(600)
    s = pg.inner_text("#sa-summe")
    ok(f"Summe mit Silvester-Zuschlag: {s!r}", "1.380,00" in s and "Silvester" in s and "zur Wahl" in s)
    pg.select_option("#sa-leistung", label="Kofferjob"); pg.wait_for_timeout(500)
    ok("Festpreis: keine Uhrzeiten", pg.locator("#sa-zeit").is_hidden() and "(pauschal)" in pg.inner_text("#sa-summe"))
    pg.select_option("#sa-leistung", label="Hochzeit"); pg.fill("#sa-von", "20:00"); pg.wait_for_timeout(500)
    pg.click("#sa-ok"); pg.wait_for_timeout(2000)
    pos = pg.locator("#positionen .pos")
    texte = [pos.nth(i).locator(".beschreibung").input_value() for i in range(pos.count())]
    ok(f"Positionen: {texte}", len(texte) == 4 and "20:00 Uhr bis 2:00 Uhr" in texte[0])
    ok(f"Leistung mit Preis aus der Liste: {pos.first.locator('.preis').input_value()} / {pos.first.locator('.lieferdatum').input_value()}", pos.first.locator(".preis").input_value() == "900.00"
       and pos.first.locator(".lieferdatum").evaluate("e => e.value") == f"{J}-12-31")
    ok("Extras dabei, Lichtpaket zur Wahl", any(t == "Nebel" for t in texte)
       and "Lichtpaket" in texte and "optional" in (pos.nth(texte.index("Lichtpaket")).get_attribute("class") or ""))
    ok("Zuschlag automatisch", pg.locator("#positionen .pos.zuschlag").count() == 1)
    ok(f"Gesamt: {pg.inner_text('#gesamt')}", "1.380" in pg.inner_text("#gesamt"))
    ok("Angebotsmodus, Kunde als Nächstes", pg.evaluate("istAngebot()") and pg.evaluate("document.activeElement.id") == "k-name")

    # ---------- Veraltete Preise beim Übernehmen ----------
    neu = dict(liste, leistungen=[dict(liste["leistungen"][0], preis=1000)])
    pg.request.put(URL + f"api/preislisten/{J + 1}", headers=H, data={"liste": neu})
    r = pg.request.post(URL + "api/angebote", headers=H, data={
        "nummer": "A-125", "datum": f"{J}-01-10", "kunde": {"name": "Lena Demo", "strasse": "Parkweg 7", "plz": "12345", "ort": "Musterstadt"},
        "positionen": [{"beschreibung": "DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 23:00 Uhr", "lieferdatum": f"{J + 1}-06-13", "preis": 900}]})
    aid = r.json()["id"]
    pg.evaluate("kalkLaden()"); pg.wait_for_timeout(500)
    pg.evaluate("window.__echt = window.confirm; window.confirm = m => { window.__meldung = m; return false; }")
    pg.evaluate(f"(async () => {{ state.angebote = await api('angebote'); void angebotZuRechnung(state.angebote.find(a => a.id === {aid})); }})()")
    pg.wait_for_timeout(1200)
    m = pg.evaluate("window.__meldung") or ""
    ok(f"Hinweis: {m[:160]!r}", f"Preisliste {J + 1}" in m and "900,00" in m and "1.000,00" in m)
    ok("Abbrechen: keine Rechnung aus dem Angebot", pg.evaluate("state.ausAngebot") is None and pg.evaluate("istAngebot()"))
    pg.evaluate("window.confirm = window.__echt")
    pg.evaluate(f"void angebotZuRechnung(state.angebote.find(a => a.id === {aid}))"); pg.wait_for_timeout(1200)
    ok("Weiter: Angebotspreis übernommen", pg.evaluate("state.ausAngebot") == aid
       and pg.locator("#positionen .pos").first.locator(".preis").input_value() in ("900", "900.00"))
    ok("kein Hinweis bei aktuellem Preis", pg.evaluate(f"kalkVeraltet({{...state.angebote.find(a => a.id === {aid}), datum: '{J + 1}-01-02'}}).length") == 0)

    # ---------- Doppelt bezahlt? ----------
    for tag in ("03", "05"):
        pg.request.post(URL + "api/ausgaben", headers=H, data={"belegdatum": f"{J}-05-{tag}", "lieferant": "Kabelwelt Demo",
                                                                "betrag": "49.90", "kategorie": "technik", "notiz": "Test"})
    pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1500)
    ok("Karte Doppelt bezahlt?", pg.locator("#doppelt-karte").is_visible() and "Kabelwelt Demo" in pg.inner_text("#doppelt-karte"))

    # ---------- Jahres-Checkliste ----------
    pg.evaluate("showTab('euer')"); pg.wait_for_timeout(1800)
    ok(f"Checkliste: {pg.inner_text('#checkliste-stand')}", "erledigt" in pg.inner_text("#checkliste-stand")
       and f"Checkliste {J}" in pg.inner_text("#checkliste-titel"))
    ok("Doppelt in der Checkliste", "vielleicht doppelt bezahlt" in pg.inner_text("#euer-pruefliste"))
    vorher = pg.inner_text("#checkliste-stand")
    pg.check("[data-cl-haken=konto]"); pg.wait_for_timeout(800)
    ok(f"abgehakt: {pg.inner_text('#checkliste-stand')}", pg.inner_text("#checkliste-stand") != vorher
       and pg.locator("[data-cl-haken=konto]").is_checked())
    ok("Knopf Steuerberater", pg.locator("[data-cl=stb]").is_visible())

    # zurück zu den Ausgaben: „Beides richtig“
    pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1500)
    pg.click("#doppelt-karte [data-dp-ok]"); pg.wait_for_timeout(800)
    ok("Beides richtig: Karte weg", pg.locator("#doppelt-karte").is_hidden())
