"""Seit 1.19.3: Artikel und Kategorie aus neuen Belegen, ältere Belege neu ausgelesen – ansehen, rückgängig, so lassen,
„Alle Belege neu auslesen“ in den Einstellungen."""
SZENARIO = "1193"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    api = lambda pfad: pg.evaluate(f"async () => (await fetch('api/{pfad}')).json()")   # noqa: E731
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close()); showTab('ausgaben')"); pg.wait_for_timeout(2000)

    neu = pg.inner_text("#ausgaben-neu")
    ok(f"neuer Beleg mit Artikeln: {neu[:120]!r}", "Kabelhaus Beispiel" in neu and "2 × Speakon-Kabel" in neu)
    ok(f"Hinweis: {pg.inner_text('#nachgelesen-text')[:80]}", pg.locator("#nachgelesen").is_visible() and "2 ältere Belege" in pg.inner_text("#nachgelesen-text"))
    tabelle = pg.inner_text("#ausgaben-body")
    ok("Liste zeigt die neuen Werte", "Funknetz Beispiel GmbH" in tabelle and "Mobilfunk Tarif L" in tabelle and "Telefon" in tabelle)

    pg.click("#nachgelesen-ansehen"); pg.wait_for_timeout(800)
    zeilen = pg.locator("#nachgelesen-body tr")
    ok("Dialog mit 2 Änderungen", pg.locator("#nachgelesen-dialog").is_visible() and zeilen.count() == 2)
    ok("vorher durchgestrichen", pg.locator("#nachgelesen-body s").count() >= 4)
    licht = zeilen.filter(has_text="Lichttechnik")
    licht.locator("[data-nl=zurueck]").click(); pg.wait_for_timeout(1500)
    ok("eine Zeile weniger", pg.locator("#nachgelesen-body tr").count() == 1)
    a = next(x for x in api("ausgaben") if x["lieferant"].startswith("Lichttechnik"))
    ok(f"zurückgenommen: {a['lieferant']} / {a['kategorie']}", a["lieferant"].startswith("Lichttechnik Probe · Inh.") and a["kategorie"] == "sonstiges")
    pg.click("[data-nl=ok]"); pg.wait_for_timeout(1200)
    ok("„Alle so lassen“ schließt und blendet den Hinweis aus",
       not pg.locator("#nachgelesen-dialog").is_visible() and not pg.locator("#nachgelesen").is_visible())

    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1000)
    pg.click(".eins-nav [data-thema=belege]"); pg.wait_for_timeout(500)
    pg.click("#nachlesen-starten"); pg.wait_for_timeout(1500)
    ok(f"neu auslesen angestoßen: {pg.inner_text('#nachlesen-status')[:60]}", "Hintergrund" in pg.inner_text("#nachlesen-status"))
    d = api("belege/nachgelesen")
    ok("Zurückgenommenes bleibt beim erneuten Auslesen", not d["laeuft"] and d["aenderungen"] == [])
