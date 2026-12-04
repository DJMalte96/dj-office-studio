"""Seit 1.19.9: Dollar-Betrag eintippen → Euro-Feld füllt sich sofort mit dem bekannten Kurs – auch wenn der Kursabruf
beim Server hängt oder scheitert; Speichern mit leerem Euro-Feld rechnet selbst statt „Feld ausfüllen“."""

SZENARIO = "118"


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    aus = pg.request.get(URL + "api/ausgaben?status=neu").json()
    liste = aus if isinstance(aus, list) else aus.get("ausgaben", [])
    probe = next(a for a in liste if a.get("lieferant") == "Software Probe")
    # Kursabruf scheitert (wie wenn der Server die EZB nicht erreicht) – der bekannte Kurs 1,0957 muss reichen
    pg.route("**/api/waehrung/umrechnen*", lambda r: r.fulfill(status=400, content_type="application/json", body='{"error": "Wechselkurs nicht abrufbar (Test)"}'))
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.evaluate(f"oeffneBeleg({probe['id']})"); pg.wait_for_timeout(800)
    euro = lambda: pg.input_value("#beleg-form input[name=betrag]")   # noqa: E731
    ok("beim Öffnen sofort ausgerechnet (153,51 $ ÷ 1,0957)", euro() == "140,10")
    ok("„Gesamtbetrag nicht gefunden“ ausgeblendet",
       pg.evaluate("[...document.querySelectorAll('#beleg-hinweise li')].every(l => l.hidden || !/Gesamtbetrag/.test(l.textContent))"))
    feld = pg.locator("#beleg-form input[name=betrag_original]")
    feld.fill("")
    feld.type("200", delay=60)
    ok("beim Eintippen sofort neu gerechnet (200 $ → 182,53 €)", euro() == "182,53")
    # selbst eingetragener Betrag vom Kontoauszug bleibt
    pg.fill("#beleg-form input[name=betrag]", "185,00")
    feld.fill(""); feld.type("210", delay=60)
    ok("eigener Euro-Betrag wird nicht überschrieben", euro() == "185,00")
    # Euro-Feld leeren und speichern → kein „Feld ausfüllen“, die App rechnet selbst
    pg.fill("#beleg-form input[name=betrag]", "")
    ok("Euro-Feld kein Pflichtfeld bei Fremdwährung", not pg.evaluate("document.querySelector('#beleg-form').elements.betrag.required"))
    pg.click("#beleg-speichern"); pg.wait_for_timeout(1500)
    gespeichert = pg.request.get(URL + f"api/ausgaben/{probe['id']}").json()
    ok("gespeichert mit ausgerechnetem Euro-Betrag (210 $ → 191,66 €)", gespeichert.get("betrag") == 191.66)
