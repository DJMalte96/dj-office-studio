"""Seit 1.18: Ausgaben in Fremdwährung – erkennen, zum EZB-Kurs in Euro umrechnen, Betrag ins Feld."""
import csv
import io
import zipfile
from datetime import date

import pytest

from erechnung_muster import mail, ubl

KURSE = {"USD": {"2026-03-13": 1.09, "2026-03-16": 1.10, "2026-03-17": 1.0875, "2026-03-18": 1.0850},
         "GBP": {"2026-03-18": 0.84}}


@pytest.fixture
def ezb(monkeypatch, app_modul):
    """Nachgestellte EZB: zählt Abrufe, liefert die Kurse oben."""
    import waehrung
    abrufe = []

    def abrufen(kuerzel, von, bis):
        abrufe.append((kuerzel, von.isoformat(), bis.isoformat()))
        return {d: k for d, k in KURSE.get(kuerzel, {}).items() if von.isoformat() <= d <= bis.isoformat()}
    monkeypatch.setattr(waehrung, "_abrufen", abrufen)
    return abrufe


def hoch(client, name, daten):
    e = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(daten), name)]}, content_type="multipart/form-data").get_json()
    assert len(e["neu"]) == 1, e
    return e["neu"][0]


def dollar_mail(text):
    return mail(von="Plugin Shop <billing@example.com>", text=text)   # Datum der Mail: 18.03.2026


def test_erkennen():
    import waehrung
    assert waehrung.erkennen("Total: $49.99") == "USD"
    assert waehrung.erkennen("Amount due USD 12.00") == "USD"
    assert waehrung.erkennen("Total £10.00") == "GBP"
    assert waehrung.erkennen("Betrag CHF 20.00") == "CHF"
    assert waehrung.erkennen("Gesamt 12,00 € (entspricht $13)") is None        # nennt Euro → Euro-Beleg
    assert waehrung.erkennen("Summe 12,00 EUR") is None and waehrung.erkennen("Kein Betrag") is None


def test_dollar_mail_wird_umgerechnet(client, ezb):
    a = hoch(client, "r.eml", dollar_mail("Thanks for your order!\nSubtotal $40.00\nTax $0.00\nOrder total: $43.40\n"))
    assert a["waehrung"] == "USD" and a["betrag_original"] == 43.40
    assert a["betrag"] == round(43.40 / 1.0850, 2) and a["kurs"] == 1.0850 and a["kurs_datum"] == "2026-03-18"
    assert a["ust_satz"] is None
    h = " ".join(a["erkannt"]["hinweise"])
    assert "US-Dollar" in h and "Kontoauszug" in h and "§ 13b" in h
    assert "43.40 USD" in a["erkannt"]["fundstellen"]["betrag"] or "Order total" in a["erkannt"]["fundstellen"]["betrag"]


def test_wochenende_nimmt_den_kurs_davor_und_merkt_ihn(client, ezb):
    import waehrung
    assert waehrung.umrechnen(100, "USD", "2026-03-15") == {"euro": round(100 / 1.09, 2), "kurs": 1.09, "kurs_datum": "2026-03-13"}
    n = len(ezb)
    assert waehrung.umrechnen(50, "USD", "2026-03-14")["kurs_datum"] == "2026-03-13" and len(ezb) == n   # aus dem Speicher
    with pytest.raises(waehrung.KursFehler):
        waehrung.umrechnen(10, "USD", "2025-01-10")                    # nichts in der Nähe
    with pytest.raises(waehrung.KursFehler):
        waehrung.umrechnen(10, "JPY", "2026-03-18")


def test_ohne_kurs_bleibt_das_feld_leer(client):
    a = hoch(client, "r.eml", dollar_mail("Order total: $43.40\n"))            # Tests: kein Internet
    assert a["waehrung"] == "USD" and a["betrag_original"] == 43.40 and a["betrag"] is None
    assert any("Bitte den abgebuchten Euro-Betrag eintragen" in h for h in a["erkannt"]["hinweise"])


def test_e_rechnung_in_dollar(client, ezb):
    a = hoch(client, "r.xml", ubl(waehrung="USD", brutto="119.00", datum="2026-03-17"))
    assert a["waehrung"] == "USD" and a["betrag_original"] == 119 and a["betrag"] == round(119 / 1.0875, 2)


def test_umrechnen_api_und_speichern(client, ezb):
    r = client.get("/api/waehrung/umrechnen?betrag=10,50&waehrung=GBP&datum=2026-03-18").get_json()
    assert r == {"euro": round(10.5 / 0.84, 2), "kurs": 0.84, "kurs_datum": "2026-03-18", "waehrung": "GBP"}
    assert client.get("/api/waehrung/umrechnen?betrag=x&waehrung=USD").status_code == 400
    a = hoch(client, "r.eml", dollar_mail("Order total: $43.40\n"))
    # Kontoauszug zeigt 40,55 € (mit Auslandsgebühr) – der zählt
    r = client.put(f"/api/ausgaben/{a['id']}", json={"betrag": "40,55", "waehrung": "USD", "betrag_original": "43,40",
                                                    "kurs": "1.085", "kurs_datum": "2026-03-18", "uebernehmen": True})
    assert r.status_code == 200, r.get_json()
    x = client.get(f"/api/ausgaben/{a['id']}").get_json()
    assert x["betrag"] == 40.55 and x["waehrung"] == "USD" and x["betrag_original"] == 43.4
    assert client.put(f"/api/ausgaben/{a['id']}", json={"waehrung": "XYZ"}).status_code == 400
    # Export für den Steuerberater: Originalbetrag, Währung, Kurs
    z = zipfile.ZipFile(io.BytesIO(client.get("/api/export?jahr=2026").data))
    name = next(n for n in z.namelist() if "Ausgaben_" in n and n.endswith(".csv"))
    zeilen = list(csv.reader(io.StringIO(z.read(name).decode("utf-8-sig")), delimiter=";"))
    kopf, zeile = zeilen[0], next(z for z in zeilen[1:] if "Plugin Shop" in " ".join(z))
    assert zeile[kopf.index("Betrag brutto (EUR)")] == "40,55" and zeile[kopf.index("Währung")] == "USD"
    assert zeile[kopf.index("Betrag in Fremdwährung")] == "43,40" and zeile[kopf.index("EZB-Kurs (1 EUR =)")] == "1,085"
    # zurück auf Euro: Fremdwährungsangaben weg
    client.put(f"/api/ausgaben/{a['id']}", json={"waehrung": ""})
    x = client.get(f"/api/ausgaben/{a['id']}").get_json()
    assert x["waehrung"] is None and x["betrag_original"] is None and x["betrag"] == 40.55


def test_euro_belege_unveraendert(client, ezb):
    a = hoch(client, "r.eml", mail(text="Gesamtbetrag 49,99 €\n"))
    assert a["waehrung"] is None and a["betrag"] == 49.99 and not ezb


def test_speicher_nimmt_keinen_alten_kurs(client, ezb):
    """Ein früherer Abruf endete am 13.03. – für den 18.03. muss der Kurs vom 18. kommen, nicht der gespeicherte vom 13."""
    import waehrung
    assert waehrung.kurs("USD", "2026-03-13") == (1.09, "2026-03-13")
    assert waehrung.kurs("USD", "2026-03-18") == (1.0850, "2026-03-18")


def test_keine_unendlichen_zahlen(client, ezb):
    a = hoch(client, "r.eml", dollar_mail("Order total: $43.40\n"))
    for wert in ("nan", "inf", "-inf"):
        assert client.put(f"/api/ausgaben/{a['id']}", json={"betrag": wert}).status_code == 400
        assert client.put(f"/api/ausgaben/{a['id']}", json={"betrag_original": wert}).status_code == 400
        assert client.get(f"/api/waehrung/umrechnen?betrag={wert}&waehrung=USD&datum=2026-03-18").status_code == 400


def test_aufteilen_in_dollar_anteilig(client, ezb):
    a = hoch(client, "r.eml", dollar_mail("Order total: $100.00\n"))
    euro = a["betrag"]                                                    # 100 / 1.085 = 92,17
    teile = [{"beschreibung": "Plugin", "kategorie": "musik", "betrag": round(euro - 20, 2)},
             {"beschreibung": "Kurs", "kategorie": "fortbildung", "betrag": 20}]
    werte = {"lieferant": "Plugin Shop", "belegdatum": "2026-03-18", "betrag": euro, "waehrung": "USD", "betrag_original": 100,
             "kurs": 1.085, "kurs_datum": "2026-03-18"}
    r = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": werte, "teile": teile})
    assert r.status_code == 200, r.get_json()
    t = r.get_json()["teile"]
    assert all(x["waehrung"] == "USD" and x["kurs"] == 1.085 for x in t)
    assert t[1]["betrag_original"] == round(100 * 20 / euro, 2) and abs(sum(x["betrag_original"] for x in t) - 100) < 0.02
