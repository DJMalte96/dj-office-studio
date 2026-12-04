"""Seit 1.19.6: Fremdwährung – leeres Euro-Feld wird zum Kurs ausgerechnet, „Gesamtbetrag nicht gefunden“ verschwindet."""
import finanzen


def test_leeres_euro_feld_wird_umgerechnet(client):
    aid = client.post("/api/ausgaben", json={"belegdatum": "2026-11-03", "lieferant": "Software Probe", "betrag": 1,
                                             "kategorie": "musik", "notiz": "Probe"}).get_json()["id"]
    r = client.put(f"/api/ausgaben/{aid}", json={"betrag": "", "waehrung": "USD", "betrag_original": "153,51",
                                                 "kurs": "1.1813", "kurs_datum": "2026-11-03"})
    assert r.status_code == 200, r.get_json()
    a = [x for x in client.get("/api/ausgaben").get_json() if x["id"] == aid][0]
    assert a["betrag"] == 129.95 and a["waehrung"] == "USD"


def test_eigener_euro_betrag_bleibt(client):
    aid = client.post("/api/ausgaben", json={"belegdatum": "2026-11-03", "lieferant": "Software Probe", "betrag": 1,
                                             "kategorie": "musik", "notiz": "Probe"}).get_json()["id"]
    client.put(f"/api/ausgaben/{aid}", json={"betrag": "131,20", "waehrung": "USD", "betrag_original": "153,51", "kurs": "1.1813"})
    a = [x for x in client.get("/api/ausgaben").get_json() if x["id"] == aid][0]
    assert a["betrag"] == 131.20


def test_hinweis_betrag_fehlt_verschwindet(monkeypatch):
    monkeypatch.setattr(finanzen.waehrung, "umrechnen", lambda b, w, t: {"euro": 129.95, "kurs": 1.1813, "kurs_datum": "2026-11-03"})
    v = {"waehrung": "USD", "betrag_original": 153.51, "belegdatum": "2026-11-03", "betrag": None, "ust_satz": None,
         "ust_betrag": None, "fundstellen": {}, "hinweise": ["Gesamtbetrag nicht gefunden – bitte eintragen", "Anderes"]}
    fx = finanzen._fremdwaehrung(v)
    assert fx["kurs"] == 1.1813 and v["betrag"] == 129.95
    assert "Gesamtbetrag nicht gefunden – bitte eintragen" not in v["hinweise"] and "Anderes" in v["hinweise"]
