"""Seit 1.19.8: Original-PDF direkt an der Rechnung hinterlegen; erneuter Import erkennt auch Importe von vor 1.7.2."""
import io

from test_import_original_1197 import analyse, word_rechnung


def alter_import(client, nummer="101"):
    """Rechnung wie vor 1.7.2 importiert: festgeschrieben, Absender „nachgetragen“, kein Original."""
    import db
    d = analyse(client, word_rechnung(nummer))
    client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True})
    inv = client.get("/api/rechnungen").get_json()[0]
    with db.connect() as con:
        con.execute("UPDATE rechnungen SET original_sha = NULL, absender_json = ? WHERE id = ?",
                    ('{"name": "Max Beispiel", "quelle": "nachgetragen"}', inv["id"]))
    return inv["id"]


def hochladen(client, inv_id, daten):
    return client.post(f"/api/rechnungen/{inv_id}/original", data={"datei": (io.BytesIO(daten), "original.pdf")},
                       content_type="multipart/form-data")


def test_original_an_der_rechnung_hinterlegen(client):
    inv_id = alter_import(client)
    original = word_rechnung("101")
    assert client.get(f"/api/rechnungen/{inv_id}/pdf").data != original      # vorher: Nachbau
    r = hochladen(client, inv_id, original)
    assert r.status_code == 200, r.get_json()
    assert client.get(f"/api/rechnungen/{inv_id}/pdf").data == original
    assert client.get("/api/rechnungen").get_json()[0]["original_sha"]


def test_falsche_datei_wird_abgelehnt(client):
    inv_id = alter_import(client)
    r = hochladen(client, inv_id, word_rechnung("102"))
    assert r.status_code == 409 and "102" in r.get_json()["error"]
    assert hochladen(client, inv_id, b"kein pdf").status_code == 400
    assert client.get(f"/api/rechnungen/{inv_id}").get_json()["original_sha"] is None


def test_nur_bei_festgeschriebenen_rechnungen(client):
    from conftest import neue_rechnung
    inv_id = neue_rechnung(client, nummer="300")
    assert hochladen(client, inv_id, word_rechnung("300")).status_code == 400


def test_erneuter_import_erkennt_alten_import_ohne_kennzeichnung(client):
    inv_id = alter_import(client, "105")
    original = word_rechnung("105")
    d = analyse(client, original)
    assert d["rechnungen"][0]["original_nachtragen"]
    e = client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True}).get_json()
    assert e["originale"] == 1 and e["rechnungen"] == 0
    assert client.get(f"/api/rechnungen/{inv_id}/pdf").data == original


def test_erneuter_import_haengt_nichts_an_fremde_rechnung_gleicher_nummer(client):
    """Gleiche Nummer, aber anderer Betrag/Empfänger (z. B. eigene Rechnung von vor 1.7.2) → kein Original ergänzen."""
    from conftest import neue_rechnung
    inv_id = neue_rechnung(client, nummer="101", preis=500, bezahlt=True)
    client.post(f"/api/rechnungen/{inv_id}/festschreiben")
    d = analyse(client, word_rechnung("101"))
    assert d["rechnungen"][0]["nummer_vorhanden"] and not d["rechnungen"][0]["original_nachtragen"]
    e = client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"]}).get_json()
    assert e["originale"] == 0


def test_eigene_rechnung_der_app_bekommt_beim_import_kein_original(client):
    """Seit 1.19.9: Nummer, Betrag und Empfänger gleich, aber von der App selbst ausgestellt → nichts anhängen."""
    from conftest import neue_rechnung
    inv_id = neue_rechnung(client, nummer="400", bezahlt=True)
    d = analyse(client, client.get(f"/api/rechnungen/{inv_id}/pdf").data)
    assert not d["rechnungen"][0]["original_nachtragen"]


def test_original_entfernen(client):
    inv_id = alter_import(client)
    hochladen(client, inv_id, word_rechnung("101"))
    assert client.delete(f"/api/rechnungen/{inv_id}/original").status_code == 204
    assert client.get(f"/api/rechnungen/{inv_id}").get_json()["original_sha"] is None
    assert client.get(f"/api/rechnungen/{inv_id}/pdf").data != word_rechnung("101")


def _datum_setzen(inv_id, datum, bezahlt_am):
    import db
    with db.connect() as con:
        con.execute("UPDATE rechnungen SET datum = ?, bezahlt_am = ? WHERE id = ?", (datum, bezahlt_am, inv_id))


def test_datum_aus_dem_original_uebernehmen(client):
    """Seit 1.19.9: alter Import mit falschem Jahr – das Original (25.07.22) zeigt das richtige Datum."""
    inv_id = alter_import(client)
    _datum_setzen(inv_id, "2021-07-25", "2021-07-25")
    r = hochladen(client, inv_id, word_rechnung("101")).get_json()
    assert r["original_datum"] == "2022-07-25"
    zeile = next(x for x in client.get("/api/rechnungen").get_json() if x["id"] == inv_id)
    assert zeile["original_datum"] == "2022-07-25"
    u = client.post(f"/api/rechnungen/{inv_id}/original/datum")
    assert u.status_code == 200, u.get_json()
    inv = client.get(f"/api/rechnungen/{inv_id}").get_json()
    assert inv["datum"] == "2022-07-25" and inv["bezahlt_am"] == "2022-07-25"   # Bezahlt-Datum war das alte Rechnungsdatum
    assert inv["positionen"][0]["lieferdatum"] == "2022-07-23"
    assert next(x for x in client.get("/api/rechnungen").get_json() if x["id"] == inv_id)["original_datum"] is None
    assert client.post(f"/api/rechnungen/{inv_id}/original/datum").status_code == 400   # nichts mehr abweichend


def test_echtes_zahldatum_bleibt_beim_uebernehmen(client):
    inv_id = alter_import(client)
    _datum_setzen(inv_id, "2021-07-25", "2022-08-01")
    hochladen(client, inv_id, word_rechnung("101"))
    client.post(f"/api/rechnungen/{inv_id}/original/datum")
    inv = client.get(f"/api/rechnungen/{inv_id}").get_json()
    assert inv["datum"] == "2022-07-25" and inv["bezahlt_am"] == "2022-08-01"


def test_gleiches_datum_kein_hinweis(client):
    inv_id = alter_import(client)
    r = hochladen(client, inv_id, word_rechnung("101")).get_json()
    assert r["original_datum"] is None
