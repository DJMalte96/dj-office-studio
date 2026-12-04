"""Seit 1.19.12: Einrichtungs-Assistent nur bei neuer Installation von selbst anbieten (ausgedachte Daten)."""


def test_neue_installation_bietet_einrichtung_an(client):
    a = client.get("/api/absender").get_json()
    assert a["einrichtung_anbieten"] is True and a["rundgang_anbieten"] is True
    assert client.post("/api/einrichtung").status_code == 204
    a = client.get("/api/absender").get_json()
    assert a["einrichtung_anbieten"] is False and a["rundgang_anbieten"] is True   # Rundgang wird danach noch angeboten


def test_bestehende_installation_nicht(app_modul):
    import db
    with db.connect() as con:   # alte Datenbank: Tabellen gibt es schon, der Merker fehlt → nach dem Update kein Assistent
        con.execute("DELETE FROM einstellungen WHERE schluessel = '_einrichtung_anbieten'")
    db.init()
    c = app_modul.app.test_client()
    assert c.get("/api/absender").get_json()["einrichtung_anbieten"] is False


def test_bleibt_nach_neustart_erledigt(client):
    import db
    client.post("/api/einrichtung")
    db.init()
    assert client.get("/api/absender").get_json()["einrichtung_anbieten"] is False


def test_schritte_speichern_teilweise(client):
    """Der Assistent speichert je Schritt nur dessen Felder – der Rest bleibt unverändert."""
    client.put("/api/einstellungen", json={"name": "Max Beispiel", "strasse": "Musterweg 1", "plz_ort": "12345 Musterstadt"})
    r = client.put("/api/einstellungen", json={"kleinunternehmer": False, "steuernummer": "12/345/67890", "ust_satz": "19"})
    assert r.status_code == 200, r.get_json()
    w = client.get("/api/einstellungen").get_json()
    assert w["name"] == "Max Beispiel" and w["kleinunternehmer"] is False and w["ust_satz"] == 19
