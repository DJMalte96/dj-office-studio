"""Seit 1.19.12: Einrichtungs-Assistent beim ersten Start gleich schließen – danach Hinweis „ohne Gewähr“ und Rundgang-Frage wie bisher."""
SZENARIO = "leer"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    ok("Assistent offen", pg.locator("#einrichtung").is_visible())
    pg.click("#einrichtung [data-ein=zu]"); pg.wait_for_timeout(1200)
    ok("Assistent zu", not pg.locator("#einrichtung").is_visible())
    ok("Hinweis kommt (noch nicht bestätigt)", pg.locator("#hinweis-dialog").is_visible())
    pg.click("#hinweis-ok"); pg.wait_for_timeout(800)
    ok("danach Rundgang-Frage", pg.locator("#tour-frage").is_visible())
    pg.click("#tour-frage [data-frage=spaeter]"); pg.wait_for_timeout(500)
    a = pg.request.get(URL + "api/absender").json()
    ok("alles erledigt", not a["einrichtung_anbieten"] and not a["rundgang_anbieten"] and a["hinweis_bestaetigt"])
    pg.reload(); pg.wait_for_timeout(2000)
    ok("nach Reload kein Fenster", pg.evaluate("document.querySelectorAll('dialog[open]').length") == 0)
