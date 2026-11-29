"""Seit 1.17: Benachrichtigungen (nachgestelltes Home Assistant) und „i“-Infos mit Sprung ins Handbuch."""
import json

SZENARIO = "117"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    api = lambda pfad: pg.evaluate(f"async () => (await fetch('api/{pfad}')).json()")   # noqa: E731
    pg.goto(URL); pg.wait_for_timeout(2500)

    # ---------- Benachrichtigungen ----------
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1200)
    ok("8 Themen links", pg.locator(".eins-nav button").count() == 8)
    pg.click(".eins-nav [data-thema=meldungen]"); pg.wait_for_timeout(500)
    ok("aus: Einstellungen verborgen", not pg.locator("#mel-teil").is_visible())
    pg.check("#mel-an"); pg.wait_for_timeout(200)
    ok("Home Assistant: nur Glocke, keine Geräteauswahl", pg.locator("#mel-ziel").count() == 0
       and "Glocke" in pg.inner_text("#mel-teil") and pg.locator(".nur-desktop-mel").is_hidden())
    arten = pg.locator("#mel-arten label").all_inner_texts()
    ok(f"Arten in fester Reihenfolge {arten}", [a.strip() for a in arten][:2] == ["Rechnung überfällig", "Vertrag nicht unterschrieben zurück"])
    ok("„Steht gerade an“ zeigt überfällige Rechnung", "überfällig" in pg.inner_text("#mel-jetzt"))
    pg.select_option("#mel-zeit", "07:00")
    pg.locator("#mel-arten [data-art=sicherung]").uncheck()
    pg.locator("#einstellungen button[type=submit]").first.click(); pg.wait_for_timeout(1200)
    e = api("einstellungen")
    ok("gespeichert: an, Uhrzeit, Arten", e["meldung_an"] and e["meldung_zeit"] == "07:00"
       and "sicherung" not in json.loads(e["meldung_arten"]) and "postfach" in json.loads(e["meldung_arten"]))
    pg.reload(); pg.wait_for_timeout(2000)
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1500)
    pg.click(".eins-nav [data-thema=meldungen]"); pg.wait_for_timeout(300)
    ok("nach dem Neuladen: Uhrzeit und Arten wieder da", pg.input_value("#mel-zeit") == "07:00"
       and not pg.locator("#mel-arten [data-art=sicherung]").is_checked())
    pg.click("#mel-probe"); pg.wait_for_timeout(1000)
    ha = api("_test/ha")
    ok(f"Probemeldung an die Glocke {ha}", ha and ha[-1]["pfad"] == "/services/persistent_notification/create")

    # ---------- „i“-Infos ----------
    pg.click("#mel-karte .info-i"); pg.wait_for_timeout(300)
    ok("i: Erklärung öffnet sich", pg.locator("#info-pop").is_visible() and "einmal am tag" in pg.inner_text("#info-pop").lower())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    ok("Escape schließt", pg.locator("#info-pop").count() == 0)
    pg.click(".eins-nav [data-thema=absender]"); pg.wait_for_timeout(300)
    vorher = pg.is_checked("[name=kleinunternehmer]")
    pg.locator("[name=kleinunternehmer]").locator("xpath=..").locator(".info-i").click(); pg.wait_for_timeout(300)
    ok("i im Häkchen schaltet das Häkchen nicht um", pg.is_checked("[name=kleinunternehmer]") == vorher and pg.locator("#info-pop").is_visible())
    pg.mouse.click(5, 300); pg.wait_for_timeout(200)
    ok("Klick daneben schließt", pg.locator("#info-pop").count() == 0)
    pg.click(".eins-nav [data-thema=mail]"); pg.wait_for_timeout(300)
    pg.click("#pf-karte .info-i"); pg.wait_for_timeout(300)
    pg.click("#info-pop [data-info-hb]"); pg.wait_for_timeout(1500)
    ok("Mehr im Handbuch: richtige Stelle", pg.locator("#handbuch").is_visible()
       and pg.evaluate("(() => { const t = document.querySelector('#hb-text'), h = t.querySelector('#belege-aus-dem-postfach');"
                       " return Math.abs(h.getBoundingClientRect().top - t.getBoundingClientRect().top) < 40; })()"))
    pg.click("#handbuch [data-hb=zu]")
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close()); showTab('neu')"); pg.wait_for_timeout(1000)
    ok("i beim Nachlass", pg.locator("#nachlass-box .info-i").count() == 1)
    pg.click("#nl-add"); pg.wait_for_timeout(300)
    ok("Nachlass-Zeile: i bleibt", pg.locator("#nachlass-box .nachlass-zeile .info-i").count() == 1)
    pg.click("#nl-weg"); pg.wait_for_timeout(300)
    ok("ohne Nachlass: i wieder da", pg.locator("#nachlass-box .info-i").count() == 1)
    n = pg.locator(".info-i").count()
    ok(f"{n} i-Knöpfe auf der Seite", n >= 15)

    # ---------- Handy ----------
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(500)
    pg.locator("#nachlass-box .info-i").click(); pg.wait_for_timeout(300)
    box = pg.locator("#info-pop").bounding_box()
    ok(f"Handy: Erklärung passt auf den Schirm {box}", box and box["x"] >= 0 and box["x"] + box["width"] <= 390)
    pg.set_viewport_size({"width": 1280, "height": 900}); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)

    # ---------- Termin schon belegt? ----------
    v = next(x for x in api("vertraege") if x["status"] in ("verschickt", "unterschrieben") and x["datum"])
    pg.evaluate("neuesAngebot()"); pg.wait_for_timeout(1000)
    pg.evaluate("fillKunde({name: 'Tim Erfunden', strasse: 'Hauptstr. 21', plz: '12370', ort: 'Eichdorf'})")
    pos = pg.locator("#positionen .pos").first
    pos.locator(".lieferdatum").evaluate(f"e => {{ e.value = '{v['datum']}'; e.dispatchEvent(new Event('change', {{bubbles: true}})); }}")
    pg.wait_for_timeout(1200)
    ok(f"Warnung: {v['datum']} schon gebucht bei {v['kunde']['name']}", pg.locator("#termin-warnung").is_visible()
       and v["kunde"]["name"] in pg.inner_text("#termin-warnung") and pg.locator("#termin-warnung .info-i").count() == 1)
    pg.evaluate(f"fillKunde({json.dumps(v['kunde'])})"); pg.wait_for_timeout(1000)
    ok("gleicher Kunde: keine Warnung", pg.locator("#termin-warnung").is_hidden())
    pg.evaluate("fillKunde({name: 'Tim Erfunden', strasse: 'Hauptstr. 21', plz: '12370', ort: 'Eichdorf'})"); pg.wait_for_timeout(1000)
    pos.locator(".lieferdatum").evaluate("e => { e.value = '2031-01-02'; e.dispatchEvent(new Event('change', {bubbles: true})); }")
    pg.wait_for_timeout(1000)
    ok("freier Tag: keine Warnung", pg.locator("#termin-warnung").is_hidden())
    pg.click("#btn-neu"); pg.wait_for_timeout(600)

    # ---------- Kunden herunterladen ----------
    pg.evaluate("showTab('kunden')"); pg.wait_for_timeout(2000)
    for art, anfang in (("csv", "﻿Name;"), ("vcf", "BEGIN:VCARD")):
        with pg.expect_download() as dl:
            pg.click(f"[data-kunden-export={art}]")
        pfad = dl.value.path()
        inhalt = open(pfad, encoding="utf-8").read()
        ok(f"Kunden als .{art}: {dl.value.suggested_filename}", dl.value.suggested_filename.endswith("." + art)
           and inhalt.startswith(anfang) and "Anna Muster" in inhalt)

    # ---------- Anfahrt ----------
    pg.evaluate("neuesAngebot()"); pg.wait_for_timeout(1000)
    pg.evaluate("fillKunde({name: 'Tim Erfunden', strasse: 'Hauptstr. 21', plz: '12370', ort: 'Eichdorf'})")
    pg.click("#anfahrt-add"); pg.wait_for_timeout(500)
    ok("Anfahrt-Fenster mit Ziel", pg.locator("#anfahrt-dialog").is_visible() and "Eichdorf" in pg.inner_text("#anf-ziel"))
    pg.fill("#anf-km", "38"); pg.wait_for_timeout(200)
    ok(f"Vorschau: {pg.inner_text('#anf-vorschau')}", "2 × 38 km à 0,50 €" in pg.inner_text("#anf-vorschau") and "38,00 €" in pg.inner_text("#anf-vorschau"))
    pg.click("[data-anf=ok]"); pg.wait_for_timeout(500)
    texte = pg.locator("#positionen .beschreibung").evaluate_all("l => l.map(e => e.value)")
    ok(f"Anfahrt in die leere Position übernommen {texte}", texte == ["Anfahrt Eichdorf – 2 × 38 km à 0,50 €"]
       and pg.locator("#positionen .preis").first.input_value() == "38")
    pg.click("#anfahrt-add"); pg.wait_for_timeout(300); pg.fill("#anf-km", "12.5"); pg.click("[data-anf=ok]"); pg.wait_for_timeout(300)
    ok("zweite Anfahrt als neue Position", pg.locator("#positionen .pos").count() == 2)

    # ---------- Englisch ----------
    ok("i bei der Sprache", pg.locator("#r-sprache").evaluate("s => !!s.closest('label').querySelector('.info-i')"))
    pg.select_option("#r-sprache", "en")
    pos = pg.locator("#positionen .pos").first
    pos.locator(".lieferdatum").evaluate("e => { e.value = '2031-05-10'; e.dispatchEvent(new Event('change', {bubbles: true})); }")
    pg.locator("#rechnung button[type=submit]").first.click(); pg.wait_for_timeout(2500); pg.keyboard.press("Escape")
    a = max((x for x in api("angebote") if x["kunde"]["name"] == "Tim Erfunden"), key=lambda x: x["id"])
    ok("Angebot auf Englisch gespeichert", a["sprache"] == "en" and a["gesamt"] == 50.5)
    pg.evaluate(f"api('angebote/{a['id']}').then(loadAngebotIntoForm)"); pg.wait_for_timeout(900)
    ok("wieder geöffnet: English", pg.input_value("#r-sprache") == "en")
    pg.click("#btn-neu"); pg.wait_for_timeout(500)
    ok("Formular leeren: Deutsch", pg.input_value("#r-sprache") == "de")

    # ---------- Papierkorb ----------
    pg.evaluate("showTab('angebote')"); pg.wait_for_timeout(1500)
    pg.locator(f"#angebote-body tr[data-id='{a['id']}'] [data-act=del]").click(); pg.wait_for_timeout(1200)
    ok("Angebot im Papierkorb", pg.locator("#ang-papierkorb").is_visible() and a["id"] not in [x["id"] for x in api("angebote")])
    pg.click("#ang-papierkorb summary"); pg.wait_for_timeout(300)
    pg.locator(f"#ang-papierkorb [data-pk-id='{a['id']}'] [data-pk-act=zurueck]").click(); pg.wait_for_timeout(1200)
    ok("wiederhergestellt, Papierkorb leer", a["id"] in [x["id"] for x in api("angebote")] and pg.locator("#ang-papierkorb").is_hidden())

    # ---------- Verzugszinsen ----------
    pg.evaluate("showTab('liste')"); pg.wait_for_timeout(1500)
    r041 = next(x for x in api("rechnungen") if x["nummer"] == "041")
    pg.locator(f"tr[data-id='{r041['id']}'] [data-act=mahnung]").first.click(); pg.wait_for_timeout(500)
    ok("Mahnungs-Fenster: 1. Mahnung", pg.locator("#mahn-dialog").is_visible() and "1. Mahnung" in pg.inner_text("#mahn-titel"))
    pg.check("#mahn-zinsen"); pg.wait_for_timeout(900)
    ok(f"Firma erkannt, Vorschau {pg.inner_text('#mahn-vorschau')}", pg.is_checked("#mahn-firma")
       and "für 20 Tage" in pg.inner_text("#mahn-vorschau") and "40,00 €" in pg.inner_text("#mahn-vorschau"))
    pg.fill("#mahn-basis", "abc"); pg.wait_for_timeout(700)
    ok("falscher Basiszins: Knopf gesperrt", pg.is_disabled("#mahn-ok"))
    pg.fill("#mahn-basis", "1,27"); pg.wait_for_timeout(700)
    pg.click("#mahn-ok"); pg.wait_for_timeout(2500)
    m = next(x for x in api("rechnungen") if x["nummer"] == "041")["mahnungen"]
    ok(f"1. Mahnung mit Zinsen gespeichert {m[-1].get('zinsen')}", len(m) == 2 and m[-1]["zinsen"] > 0 and m[-1]["pauschale"] == 40)

    # ---------- Teilzahlungen ----------
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close()); showTab('liste')"); pg.wait_for_timeout(1500)
    r018 = next(x for x in api("rechnungen") if x["nummer"] == "018")
    zeile = pg.locator(f"#offen tr[data-id='{r018['id']}']")
    zeile.locator("[data-act=zahlung]").click(); pg.wait_for_timeout(400)
    ok("Zahlungsfenster: offener Betrag vorgeschlagen", pg.input_value("#tz-betrag").replace(",", ".") == str(r018["gesamt"]).rstrip("0").rstrip(".")
       or float(pg.input_value("#tz-betrag").replace(",", ".")) == r018["gesamt"])
    pg.fill("#tz-betrag", "500"); pg.fill("#tz-notiz", "Überweisung"); pg.wait_for_timeout(200)
    ok(f"Vorschau Rest: {pg.inner_text('#tz-vorschau')[:60]}", "Danach noch offen" in pg.inner_text("#tz-vorschau"))
    pg.click("#tz-ok"); pg.wait_for_timeout(1500)
    inv = next(x for x in api("rechnungen") if x["nummer"] == "018")
    ok("Teilzahlung gespeichert, Rest offen", inv["offen_betrag"] == r018["gesamt"] - 500 and not inv["bezahlt"])
    ok("Liste zeigt „noch … offen“", "noch" in zeile.locator("td.num").inner_text() and zeile.locator(".tz-balken").count() == 1)
    ok("Liste bleibt in der Karte", pg.evaluate("document.querySelector('#offen table').getBoundingClientRect().right <= document.querySelector('#offen').getBoundingClientRect().right + 1"))
    zeile.locator("[data-act=zahlung]").click(); pg.wait_for_timeout(400)
    ok("bisherige Zahlung im Fenster", "Überweisung" in pg.inner_text("#tz-bisher"))
    pg.click("#tz-ok"); pg.wait_for_timeout(1500)
    inv = next(x for x in api("rechnungen") if x["nummer"] == "018")
    ok("Rest bezahlt: abgehakt", inv["bezahlt"] and inv["offen_betrag"] == 0 and len(inv["teilzahlungen"]) == 2)

    # ---------- Nummernformat, Telefon ----------
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1200)
    pg.click(".eins-nav [data-thema=belege-re]"); pg.wait_for_timeout(300)
    pg.fill("[name=nummer_praefix]", "RE-"); pg.check("[name=nummer_jaehrlich]"); pg.wait_for_timeout(200)
    ok(f"Beispiel {pg.inner_text('#nr-bsp-rechnung')}", "RE-20" in pg.inner_text("#nr-bsp-rechnung") and pg.is_checked("[name=nummer_jahr]"))
    pg.locator("#einstellungen button[type=submit]").first.click(); pg.wait_for_timeout(1200)
    nr = pg.evaluate("async () => (await fetch('api/rechnungen/naechste-nummer')).json()")["nummer"]
    ok(f"nächste Nummer {nr}", nr.startswith("RE-20") and nr.endswith("-001"))
    pg.evaluate("showTab('kunden')"); pg.wait_for_timeout(1500)
    ok("Telefon-Feld bei Kunden", pg.locator("#tab-kunden [name=telefon]").count() == 1)
