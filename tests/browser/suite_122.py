"""Seit 1.22: Zuschläge (seit 1.24 im Preiskalkulator + automatisch im Angebot), Prüfung & Speicher, „Was ist neu?“,
Export für die Betriebsprüfung. Erfundene Daten."""
SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")

    # ---------- Zuschläge einstellen ----------
    pg.evaluate("showTab('preise')"); pg.wait_for_timeout(1200)
    ok("Preiskalkulator: Zuschläge sichtbar", pg.locator("#kalk-zuschlaege").is_visible())
    pg.click("[data-kalk-add=beispiele]")
    ok("Beispiele eingefügt", pg.locator("#kalk-zuschlaege tbody tr").count() == 3)
    pg.select_option("#kalk-land", "BY"); pg.wait_for_timeout(1500)
    ok(f"gespeichert: {pg.inner_text('#kalk-status')}", "gespeichert" in pg.inner_text("#kalk-status"))
    d = pg.request.get(URL + "api/preislisten").json()
    listen = list(d["listen"].values())
    ok("Regeln beim Server", len(listen) == 1 and [r["name"] for r in listen[0]["zuschlaege"]] == ["Silvester", "Heiligabend", "Feiertag"]
       and d["bundesland"] == "BY")
    # Wochentag-Regel: Auswahl wechselt die Felder
    pg.click("[data-kalk-add=zuschlag]")
    z = pg.locator("#kalk-zuschlaege tbody tr").last
    z.locator(".zs-art").select_option("wochentag")
    ok("Wochentag statt Tag", z.locator(".zs-wt").is_visible() and not z.locator(".zs-tag").is_visible())
    z.locator(".kalk-weg").click(); pg.wait_for_timeout(1200)

    # ---------- Angebot: Tag der Feier → Zuschlag als eigene Zeile ----------
    pg.evaluate("neuesAngebot()"); pg.wait_for_timeout(900)
    pos = pg.locator("#positionen .pos").first
    pos.locator(".tb").select_option("frei")
    pos.locator(".beschreibung").fill("DJ – Silvesterparty")
    pos.locator(".preis").fill("800")
    pos.locator(".lieferdatum").fill("2026-12-31"); pos.locator(".lieferdatum").dispatch_event("change"); pg.wait_for_timeout(900)
    zs = pg.locator("#positionen .pos.zuschlag")
    ok("Zuschlag Silvester hinzugefügt", zs.count() == 1 and "Silvester" in zs.locator(".beschreibung").input_value())
    ok("50 % von 800 €", zs.locator(".preis").input_value() == "400.00")
    pos.locator(".preis").fill("1000"); pg.wait_for_timeout(200)
    ok("rechnet mit", zs.locator(".preis").input_value() == "500.00")
    pos.locator(".lieferdatum").fill("2026-12-24"); pos.locator(".lieferdatum").dispatch_event("change"); pg.wait_for_timeout(900)
    ok("anderer Tag: Zuschlag angepasst", "Heiligabend" in zs.locator(".beschreibung").input_value() and zs.locator(".preis").input_value() == "300.00")
    zs.locator(".del").click(); pg.wait_for_timeout(200)
    pos.locator(".lieferdatum").dispatch_event("change"); pg.wait_for_timeout(900)
    ok("gelöscht bleibt gelöscht", pg.locator("#positionen .pos.zuschlag").count() == 0)
    pos.locator(".lieferdatum").fill("2026-06-04"); pos.locator(".lieferdatum").dispatch_event("change"); pg.wait_for_timeout(900)
    ok("Feiertag in Bayern", "Fronleichnam" in pg.locator("#positionen .pos.zuschlag .beschreibung").input_value())
    pos.locator(".lieferdatum").fill("2026-06-05"); pos.locator(".lieferdatum").dispatch_event("change"); pg.wait_for_timeout(900)
    ok("normaler Tag: Zuschlag wieder weg", pg.locator("#positionen .pos.zuschlag").count() == 0)

    # ---------- Prüfung & Speicher ----------
    pg.evaluate("pruefungZeigen()"); pg.wait_for_timeout(1200)
    ok("Karte Prüfung sichtbar", pg.locator("#pruef-karte").is_visible() and "Sicherung" in pg.inner_text("#pruef-stand"))
    ok("Speicher mit Balken", pg.locator("#pruef-speicher .pr-balken").count() >= 1)
    pg.click("#pruef-jetzt"); pg.wait_for_timeout(2500)
    stand = pg.inner_text("#pruef-stand")
    ok("Jetzt prüfen: alles in Ordnung", "alles in Ordnung" in stand and "Probe-Sicherung" in stand)
    ok("kein Hinweis auf der Startseite", pg.request.get(URL + "api/pruefung/kurz").json()["probleme"] == [])

    # ---------- Was ist neu? ----------
    pg.evaluate("einstellungenThema('app')"); pg.wait_for_timeout(300)
    pg.click("#neu-zeigen"); pg.wait_for_timeout(700)
    ok("Was ist neu? zeigt die Version", pg.locator("#neu-dialog").is_visible() and "Version 1.2" in pg.inner_text("#neu-inhalt"))
    ok("fett ohne HTML aus dem Text", pg.locator("#neu-inhalt b").count() >= 1)
    pg.click("#neu-ok")

    # ---------- Export für die Betriebsprüfung ----------
    pg.evaluate("showTab('euer')"); pg.wait_for_timeout(1200)
    ok("Knopf für die Betriebsprüfung", pg.locator("#euer-bp").is_visible())
    with pg.expect_download() as dl:
        pg.click("#euer-bp")
    ok("ZIP heruntergeladen", dl.value.suggested_filename.startswith("Betriebspruefung_"))
