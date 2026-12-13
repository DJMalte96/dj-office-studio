"""Seit 1.18: Ausgaben in Fremdwährung (nachgestellte EZB), Beleg aufteilen, Rücklage fürs Finanzamt."""
SZENARIO = "118"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    api = lambda pfad: pg.evaluate(f"async () => (await fetch('api/{pfad}')).json()")   # noqa: E731
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    neu = {a["lieferant"]: a for a in api("ausgaben") if a["status"] == "neu"}
    ok(f"Belege zum Prüfen {sorted(neu)}", {"Plugin Shop", "DJ Pool", "Cable Shop UK", "Musikhaus Probe"} <= set(neu))

    def oeffnen(lieferant):
        pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1200)
        pg.locator(f"#ausgaben-neu [data-id='{neu[lieferant]['id']}'] button[data-act=pruefen]").click()
        pg.wait_for_timeout(1500)
        return pg.locator("#beleg-form")

    # ---------- Dollar ----------
    f = oeffnen("Plugin Shop")
    ok("Währung US-Dollar erkannt", f.locator("[name=waehrung]").input_value() == "USD")
    ok("Originalbetrag 49,00 sichtbar", pg.locator(".fx-original").is_visible()
       and f.locator("[name=betrag_original]").input_value().replace(".", ",") in ("49", "49,00", "49,0"))
    ok(f"Euro-Betrag ins Feld: {f.locator('[name=betrag]').input_value()}", f.locator("[name=betrag]").input_value() in ("44,72", "44.72"))
    ok("Kurs-Hinweis", "1 € = 1,0957 USD" in pg.inner_text("#fx-info"))
    # Originalbetrag ändern → Euro-Betrag rechnet mit
    f.locator("[name=betrag_original]").fill("100"); pg.wait_for_timeout(1500)
    ok(f"neu umgerechnet: {f.locator('[name=betrag]').input_value()}", f.locator("[name=betrag]").input_value() == "91,27")
    # Betrag vom Kontoauszug wird nie überschrieben
    f.locator("[name=betrag]").fill("92,10")
    f.locator("[name=betrag_original]").fill("49"); pg.wait_for_timeout(1500)
    ok("eigener Euro-Betrag bleibt", f.locator("[name=betrag]").input_value() == "92,10")
    f.locator("[name=kategorie]").select_option("musik")
    pg.click("#beleg-speichern"); pg.wait_for_timeout(1500)
    a = next(x for x in api("ausgaben") if x["id"] == neu["Plugin Shop"]["id"])
    ok(f"gespeichert: {a['betrag']} € / {a['betrag_original']} {a['waehrung']}", a["status"] == "ok" and a["betrag"] == 92.10
       and a["waehrung"] == "USD" and a["betrag_original"] == 49 and a["kurs"] == 1.0957)

    # ---------- seit 1.19.6: Dollar und Kurs da, Euro fehlt → wird beim Öffnen ausgerechnet ----------
    s = next(x for x in api("ausgaben") if x["lieferant"] == "Software Probe")
    pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1200)
    pg.locator(f"#ausgaben-neu [data-id='{s['id']}'] button[data-act=pruefen]").click(); pg.wait_for_timeout(1800)
    ok(f"Euro-Betrag nachgerechnet: {f.locator('[name=betrag]').input_value()}", f.locator("[name=betrag]").input_value() == "140,10")
    ok("Hinweis „Gesamtbetrag nicht gefunden“ weg", "Gesamtbetrag nicht gefunden" not in pg.inner_text("#beleg-hinweise"))
    pg.click("#beleg-schliessen"); pg.wait_for_timeout(800)

    # ---------- Pfund, dann zurück auf Euro ----------
    f = oeffnen("Cable Shop UK")
    ok("Pfund erkannt und umgerechnet", f.locator("[name=waehrung]").input_value() == "GBP"
       and f.locator("[name=betrag]").input_value() == "29,34")
    f.locator("[name=waehrung]").select_option(""); pg.wait_for_timeout(500)
    ok("Euro: Originalbetrag ausgeblendet", not pg.locator(".fx-original").is_visible() and pg.inner_text("#fx-info").strip() == "")
    pg.click("#beleg-schliessen"); pg.wait_for_timeout(800)

    # ---------- Beleg aufteilen ----------
    f = oeffnen("Musikhaus Probe")
    ok("Euro-Beleg: keine Fremdwährung", f.locator("[name=waehrung]").input_value() == ""
       and f.locator("[name=betrag]").input_value() in ("1.100,00", "1100,00"))
    pg.click("#teile-an"); pg.wait_for_timeout(400)
    zeilen = pg.locator("#teile-zeilen .teil-zeile")
    ok("zwei Teile vorbelegt, Kategorie-Feld ausgeblendet", zeilen.count() == 2 and pg.locator("#teile").is_visible()
       and not f.locator("[name=kategorie]").first.is_visible())
    z1, z2 = zeilen.nth(0), zeilen.nth(1)
    z1.locator("[data-t=beschreibung]").fill("Mischpult"); z1.locator("[data-t=kategorie]").select_option("anschaffung")
    z2.locator("[data-t=beschreibung]").fill("XLR-Kabel"); z2.locator("[data-t=kategorie]").select_option("technik")
    z2.locator("[data-t=betrag]").fill("99,96"); pg.wait_for_timeout(200)
    ok(f"erster Teil passt sich an: {z1.locator('[data-t=betrag]').input_value()}", z1.locator("[data-t=betrag]").input_value() == "1000,04")
    ok("✓ ergibt 1.100,00 €", "ergibt" in pg.inner_text("#teile-stand"))
    ok("mit zwei Teilen kein Entfernen", zeilen.nth(0).locator("[data-teil-weg]").is_disabled())
    z1.locator("[data-t=betrag]").fill("949"); pg.wait_for_timeout(200)
    ok(f"Rest angezeigt: {pg.inner_text('#teile-stand')}", "noch" in pg.inner_text("#teile-stand") and "51,04" in pg.inner_text("#teile-stand"))
    pg.click("#teil-neu"); pg.wait_for_timeout(300)
    z3 = zeilen.nth(2)
    ok("neuer Teil mit dem Rest vorbelegt", z3.locator("[data-t=betrag]").input_value() == "51,04" and "ergibt" in pg.inner_text("#teile-stand"))
    z3.locator("[data-t=beschreibung]").fill("Kopfhörer für zu Hause"); z3.locator("[data-t=privatanteil]").fill("100")
    pg.click("#beleg-speichern"); pg.wait_for_timeout(2000)
    teile = [x for x in api("ausgaben") if x["lieferant"] == "Musikhaus Probe" and x["status"] == "ok"]
    ok(f"drei Ausgaben {[(x['kategorie'], x['betrag']) for x in teile]}",
       sorted((x["kategorie"], x["betrag"], x["privatanteil"]) for x in teile)
       == [("anschaffung", 949, 0), ("sonstiges", 51.04, 100), ("technik", 99.96, 0)])
    ok("gemeinsame Belegdatei", len({x["beleg_datei"] for x in teile}) == 1)
    pg.evaluate("showTab('ausgaben')"); pg.wait_for_timeout(1200)
    ok("TEIL-Markierung in der Liste", pg.locator("#tab-ausgaben .chip-abo", has_text="TEIL").count() == 3)
    anlagen = api("anlagen")
    liste = anlagen["anlagen"] if isinstance(anlagen, dict) else anlagen
    ok("Mischpult im Anlagenverzeichnis", any(x["bezeichnung"] == "Mischpult" and x["kosten"] == 949 for x in liste))
    zweiter = next(x for x in teile if x["teil_von"])
    pg.evaluate(f"oeffneBeleg({zweiter['id']})"); pg.wait_for_timeout(1200)
    ok("ein Teil lässt sich nicht noch einmal aufteilen", not pg.locator("#teile-an").is_visible() and pg.locator("#teil-info").is_visible())
    pg.click("#beleg-schliessen"); pg.wait_for_timeout(800)

    # ---------- Rücklage ----------
    pg.evaluate("showTab('finanzen')"); pg.wait_for_timeout(1800)
    t = pg.inner_text("#finanzen-kacheln")
    ok(f"Rücklage beim Gewinn: {' '.join(t.split())[-70:]}", "Fürs Finanzamt zurücklegen" in t and "vom Gewinn" not in t)   # seit 1.27: nach der Steuer-Schätzung
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1200)
    pg.click(".eins-nav [data-thema=fahrten]"); pg.wait_for_timeout(400)
    ok("Thema heißt Finanzen & Fahrten", "Finanzen" in pg.inner_text(".eins-nav [data-thema=fahrten]"))
    ok("Einstellung sichtbar, nach der Schätzung, Prozent verborgen", pg.locator("#ruecklage-karte").is_visible()
       and pg.input_value("[name=ruecklage_art]") == "schaetzung" and not pg.locator("[name=ruecklage_prozent]").is_visible())
    pg.select_option("[name=ruecklage_art]", "prozent")
    ok("fester Anteil: 25 %", pg.locator("[name=ruecklage_prozent]").is_visible() and pg.input_value("[name=ruecklage_prozent]") == "25")
    pg.fill("[name=ruecklage_prozent]", "0")
    pg.locator("#einstellungen button[type=submit]").first.click(); pg.wait_for_timeout(1500)
    ok("gespeichert: fester Anteil 0 %", api("absender")["ruecklage_prozent"] == 0 and api("absender")["ruecklage_art"] == "prozent")
    pg.reload(); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close()); showTab('finanzen')"); pg.wait_for_timeout(1800)
    ok("0 %: keine Rücklage mehr", "zurücklegen" not in pg.inner_text("#finanzen-kacheln"))

    # ---------- Handy ----------
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(400)
    f = oeffnen("DJ Pool")
    pg.click("#teile-an"); pg.wait_for_timeout(400)
    box = pg.locator("#teile").bounding_box()
    ok(f"Handy: Teile passen in die Breite {box}", box and box["x"] >= 0 and box["x"] + box["width"] <= 391)
    pg.set_viewport_size({"width": 1280, "height": 900})
