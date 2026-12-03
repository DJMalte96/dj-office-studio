"""Seit 1.19.5: Menüleiste per Knopf ein- und ausklappen (bleibt gespeichert), Gelerntes in den Einstellungen."""
SZENARIO = "basis"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.set_viewport_size({"width": 1300, "height": 900})
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.removeItem('leiste'); document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.reload(); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    schmal = lambda: pg.evaluate("document.documentElement.classList.contains('leiste-schmal')")   # noqa: E731
    ok("1300 px: von selbst schmal", schmal())
    ok("Name beim Darüberfahren", pg.get_attribute("nav [data-tab=ausgaben]", "title") == "Ausgaben")
    pg.click("#leiste-knopf"); pg.wait_for_timeout(400)
    ok("ausgeklappt", not schmal() and pg.locator("header .brand").is_visible())
    pg.reload(); pg.wait_for_timeout(2500)
    ok("bleibt nach dem Neuladen ausgeklappt", not schmal())
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.click("#leiste-knopf"); pg.wait_for_timeout(400)
    ok("wieder eingeklappt", schmal() and pg.get_attribute("#leiste-knopf", "title") == "Menüleiste ausklappen")
    pg.click("nav [data-tab=ausgaben]"); pg.wait_for_timeout(1200)
    ok("Navigation geht auch schmal", pg.locator("#tab-ausgaben").is_visible())
    breite = pg.evaluate("(() => { const t = document.querySelector('#tab-ausgaben table.list'), k = t.closest('.card');"
                         " return t.getBoundingClientRect().right <= k.getBoundingClientRect().right + 1; })()")
    ok("Ausgaben-Tabelle passt in die Karte", breite)
    pg.evaluate("localStorage.removeItem('leiste')")
    pg.click("#einstellungen-btn"); pg.wait_for_timeout(1000)
    pg.click(".eins-nav [data-thema=belege]"); pg.wait_for_timeout(600)
    ok("„Gelerntes vergessen“ in den Einstellungen", pg.locator("#gelernt-vergessen").is_visible())
