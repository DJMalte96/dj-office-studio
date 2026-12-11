"""Seit 1.23: Angebot mit Auswahl (Wahl-Positionen), Bewirtung & Geschenke im Ausgaben-Formular, Verlauf je Ausgabe,
Steuer-Fristen in den Einstellungen, Verfahrensdokumentation. Erfundene Daten."""
SZENARIO = "basis"
H = {"X-DJOS": "1"}


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # ---------- Wahl-Position im Editor ----------
    pg.evaluate("neuesAngebot()"); pg.wait_for_timeout(900)
    pos = pg.locator("#positionen .pos").first
    pos.locator(".tb").select_option("frei")
    pos.locator(".beschreibung").fill("DJ – Hochzeit")
    pos.locator(".preis").fill("900")
    pg.evaluate("addPosition({ beschreibung: 'Lichtpaket', preis: 150 })"); pg.wait_for_timeout(200)
    zweite = pg.locator("#positionen .pos").nth(1)
    ok("Haken Wahl-Position im Angebot", zweite.locator(".wahl").is_visible())
    zweite.locator(".wahl").check(); pg.wait_for_timeout(200)
    ok("Summe ohne Wahl-Position", "900" in pg.inner_text("#gesamt") and "1.050" not in pg.inner_text("#gesamt"))
    ok("Hinweis zur Wahl-Position", pg.locator("#wahl-summe").is_visible() and "150" in pg.inner_text("#wahl-summe"))
    daten = pg.evaluate("readForm().positionen.map(p => !!p.optional)")
    ok("wird mitgeschickt", daten == [False, True])

    # ---------- Angebot → Rechnung: Auswahl ----------
    r = pg.request.post(URL + "api/angebote", headers=H, data={
        "nummer": "A-777", "datum": "2026-11-01", "kunde": {"name": "Anna Muster", "strasse": "Lindenweg 12", "plz": "12345", "ort": "Musterstadt"},
        "positionen": [{"beschreibung": "DJ – Hochzeit", "lieferdatum": "2026-12-12", "preis": 900},
                       {"beschreibung": "Lichtpaket", "lieferdatum": "2026-12-12", "preis": 150, "optional": True},
                       {"beschreibung": "Verlängerungsstunde", "lieferdatum": "2026-12-12", "preis": 90, "optional": True}]})
    aid = r.json()["id"]
    gespeichert = pg.request.get(URL + f"api/angebote/{aid}").json()
    ok("Angebot mit Wahl-Positionen gespeichert", r.status == 201 and abs(gespeichert["gesamt"] - 900) < 0.01)
    pg.evaluate(f"(async () => {{ state.angebote = await api('angebote'); angebotZuRechnung(state.angebote.find(a => a.id === {aid})); }})()")
    pg.wait_for_timeout(800)
    ok("Frage: was wurde gebucht?", pg.locator("#wahl-dialog").is_visible() and pg.locator("#wahl-liste input").count() == 2)
    pg.locator("#wahl-liste input").first.check()
    pg.click("#wahl-ok"); pg.wait_for_timeout(900)
    texte = [pg.locator("#positionen .pos .beschreibung").nth(i).input_value() for i in range(pg.locator("#positionen .pos").count())]
    ok("Rechnung mit gewählter Position", texte == ["DJ – Hochzeit", "Lichtpaket"])
    ok("Summe der Rechnung", "1.050" in pg.inner_text("#gesamt"))
    ok("in der Rechnung kein Haken", not pg.locator("#positionen .pos .wahl").first.is_visible())
    # Abbrechen lässt alles, wie es war
    pg.evaluate(f"void angebotZuRechnung(state.angebote.find(a => a.id === {aid}))"); pg.wait_for_timeout(500)
    pg.click("#wahl-abbrechen"); pg.wait_for_timeout(300)
    ok("Abbrechen: Dialog zu", not pg.locator("#wahl-dialog").is_visible())

    # ---------- Bewirtung ----------
    pg.evaluate("oeffneBeleg(null)"); pg.wait_for_timeout(1000)
    f = pg.locator("#beleg-form")
    f.locator("[name=lieferant]").fill("Ristorante Roma")
    f.locator("[name=betrag]").fill("84,50")
    f.locator("[name=notiz]").fill("Beleg im Ordner")
    ok("ohne Kategorie keine Bewirtungsfelder", not pg.locator("#bewirtung-felder").is_visible())
    f.locator("[name=kategorie]").select_option("bewirtung"); pg.wait_for_timeout(200)
    ok("Bewirtungsfelder sichtbar", pg.locator("#bewirtung-felder").is_visible())
    pg.click("#beleg-speichern"); pg.wait_for_timeout(800)
    ok("ohne Anlass: Hinweis", "Anlass der Bewirtung" in pg.inner_text("body"))
    f.locator("[name=bewirtung_anlass]").fill("Vorgespräch Hochzeit Muster")
    f.locator("[name=bewirtung_personen]").fill("Anna und Ben Muster, ich")
    pg.click("#beleg-speichern"); pg.wait_for_timeout(1200)
    aus = pg.request.get(URL + "api/ausgaben").json()
    roma = [x for x in (aus if isinstance(aus, list) else aus.get("ausgaben", [])) if x["lieferant"] == "Ristorante Roma"]
    ok("Bewirtung gespeichert", len(roma) == 1 and roma[0]["bewirtung_anlass"] == "Vorgespräch Hochzeit Muster")

    # ---------- Verlauf je Ausgabe ----------
    if roma:
        pg.evaluate(f"oeffneBeleg({roma[0]['id']})"); pg.wait_for_timeout(1000)
        ok("Knopf Verlauf", pg.locator("#beleg-verlauf").is_visible())
        ok("Bewirtungsblatt-Link", pg.locator("#bewirtung-blatt").is_visible())
        f.locator("[name=betrag]").fill("90")
        pg.click("#beleg-speichern"); pg.wait_for_timeout(1000)
        pg.evaluate(f"oeffneBeleg({roma[0]['id']})"); pg.wait_for_timeout(1000)
        pg.click("#beleg-verlauf"); pg.wait_for_timeout(700)
        v = pg.inner_text("#verlauf-liste")
        ok("Verlauf zeigt Anlegen und Änderung", "Ohne Beleg angelegt" in v and "84,50 € → 90,00 €" in v)
        pg.click("#verlauf-zu")

    # ---------- Geschenk: 50-€-Grenze ----------
    pg.evaluate("oeffneBeleg(null)"); pg.wait_for_timeout(1000)
    f.locator("[name=lieferant]").fill("Weinhandel")
    f.locator("[name=betrag]").fill("60")
    f.locator("[name=notiz]").fill("Kassenbon")
    f.locator("[name=kategorie]").select_option("geschenke"); pg.wait_for_timeout(300)
    f.locator("[name=geschenk_empfaenger]").fill("Club Nord"); pg.wait_for_timeout(900)
    ok("Warnung über 50 €", pg.locator("#geschenk-felder").is_visible() and "über 50,00 €" in pg.inner_text("#geschenk-stand"))
    f.locator("[name=betrag]").fill("40"); pg.wait_for_timeout(900)
    ok("unter 50 € zählt", "zählt als Ausgabe" in pg.inner_text("#geschenk-stand"))
    pg.click("#beleg-schliessen")

    # ---------- Steuer-Fristen ----------
    pg.evaluate("showTab('einstellungen'); einstellungenThema('fahrten')"); pg.wait_for_timeout(800)
    ok("Karte Steuer-Fristen", pg.locator("#steuerfristen-karte").is_visible())
    ok("Steuererklärung von Anfang an angehakt, Vorauszahlungen nicht",
       pg.is_checked("#sf-erklaerung") and not pg.is_checked("#sf-est") and "Steuererklärung" in pg.inner_text("#sf-liste"))
    ok("Kleinunternehmer: keine Umsatzsteuer-Voranmeldung", not pg.locator("#sf-ust").is_visible())
    pg.check("#sf-est"); pg.wait_for_timeout(900)
    ok("Vorauszahlungen gespeichert", pg.request.get(URL + "api/steuerfristen").json()["einstellungen"]["est"] is True)
    ok("Liste zeigt Vorauszahlung", "Vorauszahlung" in pg.inner_text("#sf-liste"))
    pg.fill("#sf-est-betrag", "400"); pg.dispatch_event("#sf-est-betrag", "change"); pg.wait_for_timeout(700)
    pg.fill("#sf-kist-betrag", "36"); pg.dispatch_event("#sf-kist-betrag", "change"); pg.wait_for_timeout(900)
    ok("Kirchensteuer einzeln", "Einkommensteuer 400,00 € + Kirchensteuer 36,00 €" in pg.inner_text("#sf-liste")
       and "436,00 €" in pg.inner_text("#sf-liste"))
    alle = pg.request.get(URL + "api/steuerfristen?alle=1").json()["fristen"]
    if alle:
        pg.evaluate(f"steuerfristZeigen({alle[0]['schluessel']!r})"); pg.wait_for_timeout(500)
        ok("Frist-Dialog", pg.locator("#sf-dialog").is_visible() and alle[0]["titel"] in pg.inner_text("#sf-titel"))
        pg.click("#sf-erledigt"); pg.wait_for_timeout(800)
        neu = pg.request.get(URL + "api/steuerfristen?alle=1").json()["fristen"]
        ok("als erledigt vermerkt", any(x["schluessel"] == alle[0]["schluessel"] and x["erledigt"] for x in neu))

    # ---------- Verfahrensdokumentation ----------
    pg.evaluate("showTab('euer')"); pg.wait_for_timeout(1500)
    ok("Karte Verfahrensdokumentation", pg.locator("#vd-karte").is_visible())
    pg.locator("#vd-karte summary").click(); pg.wait_for_timeout(200)
    ok("Text aus den Einstellungen", "1. Allgemeines" in pg.inner_text("#vd-text") and "Ersetzendes Scannen" in pg.inner_text("#vd-text"))
    pg.click("#vd-ablegen"); pg.wait_for_timeout(1200)
    ok("in Unterlagen abgelegt", "Stand" in pg.inner_text("#vd-fassungen"))
