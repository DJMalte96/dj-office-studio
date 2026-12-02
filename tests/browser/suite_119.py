"""Seit 1.19: Stundenlohn, Beleg nachreichen und „Belege fehlen“, DATEV-Vorschau, Abo-Kündigungsfrist, Garantie,
Suche im Belegtext, An den Steuerberater senden (nur der Dialog – gesendet wird nichts)."""
SZENARIO = "119"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    api = lambda pfad: pg.evaluate(f"async () => (await fetch('api/{pfad}')).json()")   # noqa: E731
    zu = "document.querySelectorAll('dialog[open]').forEach(d => d.close())"
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate(zu)

    # ---------- Startseite ----------
    pg.evaluate("showTab('start')"); pg.wait_for_timeout(1800)
    chips = pg.inner_text(".wichtig")
    ok(f"Startseite: Belege fehlen, Kündigung, Garantie ({' | '.join(chips.splitlines())[:160]})",
       "2 Belege fehlen noch" in chips and "DJ Software Beispiel kündigen bis" in chips and "Garantie Kabelshop Beispiel" in chips)

    # ---------- Stundenlohn ----------
    pg.evaluate("showTab('finanzen')"); pg.wait_for_timeout(2000)
    ok("Stundenlohn-Karte mit 3 Auftritten", pg.locator("#stunden-karte").is_visible() and pg.locator("#stunden-body tr").count() == 3)
    ok(f"Schnitt: {pg.inner_text('#stunden-schnitt')}", "pro Stunde" in pg.inner_text("#stunden-schnitt"))
    pg.locator("#stunden-body tr").first.locator("[data-std-act=zeit]").click(); pg.wait_for_timeout(500)
    ok(f"Fahrzeit laut Route: {pg.inner_text('#aw-info')}", "Fahrzeit laut Route" in pg.inner_text("#aw-info"))
    pg.fill("[data-aw=vorbereitung]", "3"); pg.wait_for_timeout(200)
    ok("Vorschau rechnet mit", "pro Stunde" in pg.inner_text("#aw-vorschau"))
    pg.click("[data-aw-knopf=ok]"); pg.wait_for_timeout(1200)
    x = api("stundenlohn?jahr=" + str(api("finanzen/jahre")[0]))["auftritte"][0]
    ok("eigene Vorbereitung gespeichert", x["stunden"]["vorbereitung"] == 3 and "vorbereitung" in x["eigen"])

    # ---------- Beleg nachreichen / Belege fehlen ----------
    pg.evaluate("showTab('start')"); pg.wait_for_timeout(1500)
    pg.click("[data-start=ohne-beleg]"); pg.wait_for_timeout(1500)
    ok("Filter „Ohne Beleg“ aktiv", "an" in (pg.get_attribute("#ohne-beleg-filter", "class") or ""))
    ok("„fehlt noch“ bei den erwarteten", pg.locator("#ausgaben-body a.nachreichen.fehlt").count() == 2)
    pg.click("#ohne-beleg-filter"); pg.wait_for_timeout(300)
    neu = next(a for a in api("ausgaben") if a["status"] == "neu" and a["lieferant"].startswith("Parkhaus"))
    pg.locator(f"#ausgaben-neu [data-id='{neu['id']}'] [data-act=pruefen]").click(); pg.wait_for_timeout(1500)
    ok(f"Vorschlag „Dort anhängen“: {pg.inner_text('#beleg-passt')[:80]}", pg.locator("#beleg-passt").is_visible() and "Parkhaus" in pg.inner_text("#beleg-passt"))
    pg.click("[data-passt]"); pg.wait_for_timeout(1500)
    park = [a for a in api("ausgaben") if a["lieferant"] == "Parkhaus am Markt"]
    ok("angehängt statt doppelt", len(park) == 1 and park[0]["status"] == "ok" and park[0]["beleg_datei"])
    # Häkchen „Beleg kommt noch“ bei einer neuen Ausgabe ohne Beleg
    pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1000)
    pg.click("#ausgabe-ohne-beleg"); pg.wait_for_timeout(1000)
    f = pg.locator("#beleg-form")
    ok("Häkchen sichtbar, Notiz Pflicht", pg.locator("#beleg-erwartet-label").is_visible() and f.locator("[name=notiz]").evaluate("e => e.required"))
    f.locator("[name=beleg_erwartet]").check()
    ok("mit Häkchen ist die Notiz frei", not f.locator("[name=notiz]").evaluate("e => e.required"))
    f.locator("[name=lieferant]").fill("Lampenladen Probe"); f.locator("[name=betrag]").fill("23,50")
    pg.click("#beleg-speichern"); pg.wait_for_timeout(1500)
    ok("jetzt 3 Belege fehlen", api("ausgaben/fehlende-belege")["anzahl"] == 3)

    # ---------- Garantie ----------
    kabel = next(a for a in api("ausgaben") if a["lieferant"] == "Kabelshop Beispiel")
    pg.evaluate(f"oeffneBeleg({kabel['id']})"); pg.wait_for_timeout(1500)
    ok("Garantie-Feld bei Technik", pg.locator("#garantie-zeile").is_visible())
    pg.click("[data-garantie='2']"); pg.wait_for_timeout(1200)
    soll = str(int(kabel["belegdatum"][:4]) + 2) + kabel["belegdatum"][4:]
    ok(f"2 Jahre ab Kauf gespeichert ({soll})", next(a for a in api("ausgaben") if a["id"] == kabel["id"])["garantie_bis"] == soll)
    pg.click("#beleg-schliessen"); pg.wait_for_timeout(800)
    pg.evaluate("showTab('anschaffungen')"); pg.wait_for_timeout(1800)
    ok("Garantien-Liste unter Anschaffungen", pg.locator("#garantien-karte").is_visible() and pg.locator("#garantien-body tr").count() == 2)

    # ---------- Abo-Kündigungsfrist ----------
    pg.evaluate("showTab('start')"); pg.wait_for_timeout(1500)
    pg.click("[data-start=abos]"); pg.wait_for_timeout(1500)
    ok("Abo-Liste: kündbar bis …", pg.locator("#abos-dialog small.frist-bald").count() == 1)
    pg.locator("#abos-dialog tr", has_text="DJ Software").locator("[data-abos=bearbeiten]").click(); pg.wait_for_timeout(600)
    ok("Hinweis mit Frist und Knöpfen", pg.locator(".abo-kuendigung.bald").is_visible())
    ok("Laufzeit 1 Jahr, Frist 2 Wochen", pg.input_value("[name=laufzeit_monate]") == "12" and pg.input_value("[name=frist_anzahl]") == "2"
       and pg.input_value("[name=frist_einheit]") == "wochen")
    pg.click("[data-abos=behalten]"); pg.wait_for_timeout(1200)
    ok("Behalten: keine Erinnerung mehr", api("abos/kuendigungen") == [])
    pg.evaluate(zu)

    # ---------- Suche im Belegtext ----------
    pg.click("#suche-knopf"); pg.wait_for_timeout(1000)
    pg.fill("#suche-eingabe", "4711"); pg.wait_for_timeout(1500)
    t = pg.inner_text("#suche-liste")
    ok(f"Suche findet Text auf dem Beleg ({' '.join(t.split())[:90]})", "Kabelshop Beispiel" in t and "4711" in t)
    pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    ok("Treffer öffnet die Ausgabe", pg.locator("#tab-beleg").is_visible() and pg.input_value("#beleg-form [name=lieferant]") == "Kabelshop Beispiel")
    pg.click("#beleg-schliessen"); pg.wait_for_timeout(800)

    # ---------- DATEV-Vorschau ----------
    pg.evaluate("showTab('euer')"); pg.wait_for_timeout(1800)
    pg.click("#euer-datev"); pg.wait_for_timeout(1500)
    ok(f"DATEV-Vorschau: {pg.inner_text('#datev-info')[:80]}", pg.locator("#datev-dialog").is_visible()
       and "Buchungen" in pg.inner_text("#datev-info") and pg.locator("#datev-body tr").count() > 5)
    ok("Sonstiges gelb markiert", pg.locator("#datev-body tr.dv-sonst").count() >= 1)
    pg.click("[data-dv-knopf=zu]")

    # ---------- An den Steuerberater (nur Dialog) ----------
    pg.click("#euer-stb"); pg.wait_for_timeout(1200)
    ok("Dialog mit Empfänger", pg.locator("#stb-dialog").is_visible() and pg.inner_text("#stb-an") == "kanzlei@example.com")
    arten = pg.locator("#stb-arten [name=stb-art]")
    ok("drei Arten, Export zuerst", arten.count() == 3 and arten.first.get_attribute("value") == "export" and arten.first.is_checked())
    pg.check("[name=stb-art][value=datev]"); pg.wait_for_timeout(600)
    ok("Text passt sich an", "DATEV-Buchungsstapel" in pg.input_value("#stb-text"))
    pg.fill("#stb-text", "Eigener Text"); pg.check("[name=stb-art][value=export]"); pg.wait_for_timeout(600)
    ok("eigener Text bleibt", pg.input_value("#stb-text") == "Eigener Text")
    pg.click("[data-stb=zu]")

    # ---------- Handy ----------
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(400)
    pg.click("#euer-datev"); pg.wait_for_timeout(1500)
    box = pg.locator("#datev-dialog").bounding_box()
    ok(f"Handy: DATEV-Vorschau passt in die Breite {box}", box and box["x"] >= 0 and box["x"] + box["width"] <= 391)
    pg.evaluate(zu)
    pg.set_viewport_size({"width": 1280, "height": 900})
