"""Seit 1.24: Preiskalkulator – Preisliste je Jahr, Preis-Vorschlag im Editor, ＋ Extra, Anfahrt nach der Liste und
＋ Überstunden in der Rechnung aus einem Angebot. Erfundene Daten."""
SZENARIO = "basis"
H = {"X-DJOS": "1"}


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    J = pg.evaluate("new Date().getFullYear()")
    for j in pg.request.get(URL + "api/preislisten").json()["listen"]:   # sauber anfangen
        pg.request.delete(URL + f"api/preislisten/{j}", headers=H)

    # ---------- Seite: Leistung, Extra, Anfahrt ----------
    pg.click("nav .menu-kopf:has-text('Angebote')"); pg.click("nav [data-tab=preise]"); pg.wait_for_timeout(1200)
    ok("Seite Preiskalkulator", pg.locator("#kalk-karte").is_visible() and "Noch keine Preisliste" in pg.inner_text("#kalk-inhalt"))
    pg.click("[data-kalk-add=leistung]")
    z = pg.locator("#kalk-leistungen tbody tr").last
    z.locator(".kl-name").fill("Hochzeit")
    z.locator(".kl-preis").fill("900")
    z.locator(".kl-stunden").fill("6")
    z.locator(".kl-weitere").fill("90")
    ok(f"Beispiel: {z.locator('.kalk-bsp').inner_text()}", z.locator(".kalk-bsp").inner_text() == "8 Std. = 1.080 €")
    pg.click("[data-kalk-add=extra]")
    e = pg.locator("#kalk-extras tbody tr").last
    e.locator(".ke-name").fill("Lichtpaket")
    e.locator(".ke-preis").fill("150")
    pg.fill(".ka-satz", "0,60")
    ok("Fokus bleibt beim Tippen", pg.evaluate("document.activeElement.classList.contains('ka-satz')"))
    pg.wait_for_timeout(1800)
    ok(f"gespeichert: {pg.inner_text('#kalk-status')}", f"Preise {J} gespeichert" in pg.inner_text("#kalk-status"))
    ok("Fokus nach dem ersten Speichern noch da", pg.evaluate("document.activeElement.classList.contains('ka-satz')"))
    l = pg.request.get(URL + "api/preislisten").json()["listen"][str(J)]
    ok("Liste beim Server", l["leistungen"][0]["preis"] == 900 and l["leistungen"][0]["weitere"] == 90
       and l["extras"] == [{"name": "Lichtpaket", "preis": 150, "je": "pauschal", "wahl": True}] and l["anfahrt"]["satz"] == 0.6)
    # Fehler wird angezeigt, nicht gespeichert
    z.locator(".kl-preis").fill(""); pg.wait_for_timeout(1500)
    ok("ohne Preis: Hinweis", "Noch nicht gespeichert" in pg.inner_text("#kalk-status"))
    z.locator(".kl-preis").fill("900"); pg.wait_for_timeout(1500)

    # ---------- Neues Jahr mit Erhöhung ----------
    pg.click("[data-kalk-neu]"); pg.wait_for_timeout(200)
    pg.fill("#kalk-prozent", "10"); pg.select_option("#kalk-runden", "10")
    pg.click("[data-kalk-neu-ok]"); pg.wait_for_timeout(1000)
    n = pg.request.get(URL + "api/preislisten").json()["listen"][str(J + 1)]
    ok("neues Jahr: +10 %, auf 10 € gerundet", n["leistungen"][0]["preis"] == 990 and n["leistungen"][0]["weitere"] == 100 and n["extras"][0]["preis"] == 170)
    ok("neues Jahr ausgewählt", pg.locator(f"[data-kalk-jahr='{J + 1}'].an").count() == 1)
    ok(f"Vorjahr daneben: {pg.locator('#kalk-leistungen .kalk-vj').first.inner_text()}",
       pg.locator("#kalk-leistungen .kalk-vj").first.inner_text() == "900 € / 90 €")
    pg.click(f"[data-kalk-jahr='{J}']"); pg.wait_for_timeout(300)
    ok("zurück im Jahr davor", pg.locator("#kalk-leistungen .kl-preis").first.input_value() == "900")

    # ---------- Editor: Preis-Vorschlag ----------
    pg.evaluate("neuesAngebot()"); pg.wait_for_timeout(900)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pos = pg.locator("#positionen .pos").first
    pos.locator(".lieferdatum").fill(f"{J}-06-13"); pos.locator(".lieferdatum").dispatch_event("change")
    pos.locator(".tb").select_option(label="Hochzeit")
    pos.locator(".von").fill("17:00"); pos.locator(".bis").fill("01:00"); pg.wait_for_timeout(300)
    ok(f"Preis vorgeschlagen: {pos.locator('.preis').input_value()}", pos.locator(".preis").input_value() == "1080.00")
    ok("Spickzettel zeigt die Preisliste", f"Preisliste {J}" in pos.locator(".spick").inner_text())
    pos.locator(".lieferdatum").fill(f"{J + 1}-06-13"); pos.locator(".lieferdatum").dispatch_event("change"); pg.wait_for_timeout(300)
    ok(f"Jahr der Feier zählt: {pos.locator('.preis').input_value()}", pos.locator(".preis").input_value() == "1190.00")
    pos.locator(".preis").fill("1000")
    pos.locator(".bis").fill("02:00"); pg.wait_for_timeout(300)
    ok("eigener Preis bleibt", pos.locator(".preis").input_value() == "1000")
    ok("Anfahrt nach der Liste", pg.evaluate("kalkAnfahrt().satz") == 0.6)

    # ---------- ＋ Extra ----------
    ok("Knopf ＋ Extra", pg.locator("#extra-add").is_visible())
    pg.click("#extra-add"); pg.wait_for_timeout(300)
    ok("Extras des Jahres", "170,00" in pg.inner_text("#extra-liste"))
    pg.click("[data-extra='0']"); pg.wait_for_timeout(300)
    x = pg.locator("#positionen .pos").last
    ok("Extra als Wahl-Position", x.locator(".beschreibung").input_value() == "Lichtpaket" and "optional" in (x.get_attribute("class") or "")
       and x.locator(".preis").input_value() == "170.00")

    # ---------- Rechnung aus Angebot: ＋ Überstunden ----------
    r = pg.request.post(URL + "api/angebote", headers=H, data={
        "nummer": "A-124", "datum": f"{J}-01-10", "kunde": {"name": "Lena Demo", "strasse": "Parkweg 7", "plz": "12345", "ort": "Musterstadt"},
        "positionen": [{"beschreibung": "DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 1:00 Uhr", "lieferdatum": f"{J}-06-13", "preis": 1080}]})
    aid = r.json()["id"]
    pg.evaluate(f"(async () => {{ state.angebote = await api('angebote'); void angebotZuRechnung(state.angebote.find(a => a.id === {aid})); }})()")
    pg.wait_for_timeout(1200)
    ok("Leiste Überstunden", pg.locator("#ue-bis").is_visible())
    pg.click("[data-rv-pos=ueberstunden]"); pg.wait_for_timeout(200)
    ok("ohne Uhrzeit: nichts hinzugefügt", pg.locator("#positionen .pos").count() == 1)
    pg.fill("#ue-bis", "02:15"); pg.click("[data-rv-pos=ueberstunden]"); pg.wait_for_timeout(300)
    u = pg.locator("#positionen .pos").last
    ok(f"Überstunden: {u.locator('.beschreibung').input_value()}", u.locator(".beschreibung").input_value()
       == "Überstunden – 1,5 weitere Stunden (bis 2:15 Uhr) à 90,00 €" and u.locator(".preis").input_value() == "135.00")
    ok(f"Summe: {pg.inner_text('#gesamt')}", "1.215" in pg.inner_text("#gesamt"))
    ok("Angebot bleibt unverändert", pg.request.get(URL + f"api/angebote/{aid}").json()["gesamt"] == 1080)

    # ---------- Namen werden nicht als HTML ausgeführt ----------
    l["leistungen"].append({"name": "<img src=x onerror=\"window.__kalk=1\">", "art": "grund", "preis": 1})
    pg.request.put(URL + f"api/preislisten/{J}", headers=H, data={"liste": l})
    pg.evaluate("showTab('preise')"); pg.wait_for_timeout(1200)
    ok("kein HTML aus Namen", pg.evaluate("window.__kalk") is None and pg.locator("#kalk-leistungen img").count() == 0)

    # ---------- Jahr löschen ----------
    pg.once("dialog", lambda d: d.accept())
    pg.click(f"[data-kalk-jahr='{J + 1}']"); pg.wait_for_timeout(300)
    pg.click(f"[data-kalk-loeschen='{J + 1}']"); pg.wait_for_timeout(800)
    ok("Jahr gelöscht", list(pg.request.get(URL + "api/preislisten").json()["listen"]) == [str(J)])
