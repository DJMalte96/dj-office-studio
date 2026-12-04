"""Seit 1.19.10: versehentlich doppelt vergebene Rechnungsnummer – zweite Rechnung als „028-2“ übernehmen (ausgedachte Daten)."""
from test_import_original_1197 import analyse, word_rechnung


def importieren(client, daten, **extra):
    d = analyse(client, daten)
    return d, client.post("/api/import/uebernehmen", json={"rechnungen": [r | extra for r in d["rechnungen"]],
                                                            "bezahlt": True}).get_json()


def test_zweite_rechnung_gleicher_nummer_als_zusatz(client):
    erste = word_rechnung("028", "12.03.24")
    importieren(client, erste)
    zweite = word_rechnung("028", "05.09.24")          # andere Rechnung, versehentlich gleiche Nummer
    d = analyse(client, zweite)
    r = d["rechnungen"][0]
    assert r["nummer_vorhanden"] and not r["original_nachtragen"]
    assert r["doppelt"]["nummer_neu"] == "028-2" and r["doppelt"]["vorhanden"][0]["datum"] == "2024-03-12"
    e = client.post("/api/import/uebernehmen", json={"rechnungen": [r | {"als_doppelt": True}], "bezahlt": True}).get_json()
    assert e["rechnungen"] == 1
    liste = {x["nummer"]: x for x in client.get("/api/rechnungen").get_json()}
    assert set(liste) == {"028", "028-2"}
    neu = liste["028-2"]
    assert neu["datum"] == "2024-09-05" and neu["original_nummer"] == "028"
    assert neu["original_datum"] is None                     # Datum passt, Nummer gilt mit Zusatz als gleich
    assert client.get(f"/api/rechnungen/{neu['id']}/pdf").data == zweite
    assert liste["028"]["original_nummer"] is None


def test_ohne_haken_wird_nichts_doppelt_angelegt(client):
    importieren(client, word_rechnung("028", "12.03.24"))
    d = analyse(client, word_rechnung("028", "05.09.24"))
    client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True})
    assert [x["nummer"] for x in client.get("/api/rechnungen").get_json()] == ["028"]


def test_dieselbe_rechnung_ist_nicht_doppelt(client):
    original = word_rechnung("028", "12.03.24")
    importieren(client, original)
    d = analyse(client, original)
    assert d["rechnungen"][0]["nummer_vorhanden"] and d["rechnungen"][0]["doppelt"] is None


def test_dritte_rechnung_bekommt_minus_3(client):
    importieren(client, word_rechnung("028", "12.03.24"))
    importieren(client, word_rechnung("028", "05.09.24"), als_doppelt=True)
    d = analyse(client, word_rechnung("028", "20.11.24"))
    assert d["rechnungen"][0]["doppelt"]["nummer_neu"] == "028-3"


def test_original_hochladen_bei_zusatznummer(client):
    """Original mit „028“ passt zur Rechnung „028-2“ (sonst würde die Nummernprüfung es ablehnen)."""
    import io
    importieren(client, word_rechnung("028", "12.03.24"))
    importieren(client, word_rechnung("028", "05.09.24"), als_doppelt=True)
    zweite = next(x for x in client.get("/api/rechnungen").get_json() if x["nummer"] == "028-2")
    client.delete(f"/api/rechnungen/{zweite['id']}/original")
    r = client.post(f"/api/rechnungen/{zweite['id']}/original", data={"datei": (io.BytesIO(word_rechnung("028", "05.09.24")), "o.pdf")},
                    content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
