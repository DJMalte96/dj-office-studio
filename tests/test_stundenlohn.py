"""Seit 1.19: Echter Stundenlohn je Auftritt."""


def rechnung(client, nummer="037", datum="2026-03-14", preis=800.0, text="DJ – Hochzeit – 18:00 Uhr bis 2:00 Uhr", **mehr):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": datum, "kunde": {"name": "Anna Muster", "strasse": "Weg 1",
                                                                                          "plz": "12345", "ort": "Musterstadt"},
                                             "positionen": [{"beschreibung": text, "preis": preis, "lieferdatum": datum}],
                                             "zahlungsbedingung": "Bitte überweisen."} | mehr)
    assert r.status_code in (200, 201), r.get_json()
    return r.get_json()["id"]


def test_spielzeit():
    import stundenlohn
    assert stundenlohn.spielzeit([{"beschreibung": "DJ – Hochzeit – 18:00 Uhr bis 2:00 Uhr"}]) == 8
    assert stundenlohn.spielzeit([{"beschreibung": "DJ – Wedding – 17:30 to 23:00"}]) == 5.5
    assert stundenlohn.spielzeit([{"beschreibung": "Technik"}]) is None
    assert stundenlohn.spielzeit([{"beschreibung": "DJ 19:00 Uhr bis 1:00 Uhr"}, {"beschreibung": "Anzahlung 18:00 bis 20:00", "anzahlung_id": 3}]) == 6


def test_stundenlohn_mit_standard_und_fahrt(client, app_modul):
    import db
    rid = rechnung(client)
    with db.connect() as con:
        con.execute("DELETE FROM fahrten")
        con.execute("INSERT INTO fahrten (rechnung_id, datum, km_einfach, hin_zurueck, km_satz) VALUES (?, '2026-03-14', 45, 1, 0.30)", (rid,))
    d = client.get("/api/stundenlohn?jahr=2026").get_json()
    x = d["auftritte"][0]
    # 8 h Spiel + 2 Vorbereitung + 1,5 Aufbau + 1 Abbau + 90 km / 60 km/h = 1,5 h → 14 h; (800 − 27) / 14
    assert x["stunden"] == {"spiel": 8, "vorbereitung": 2, "aufbau": 1.5, "abbau": 1, "fahrt": 1.5}
    assert x["summe_stunden"] == 14 and x["fahrtkosten"] == 27 and x["pro_stunde"] == round(773 / 14, 2)
    assert x["geschaetzt"] == ["abbau", "aufbau", "vorbereitung"]
    assert d["schnitt"] == x["pro_stunde"]
    # eigene Zeiten
    r = client.put(f"/api/stundenlohn/{rid}", json={"vorbereitung": "4", "aufbau": "", "fahrt": 2})
    assert r.status_code == 200 and r.get_json()["stunden"]["vorbereitung"] == 4 and r.get_json()["stunden"]["fahrt"] == 2
    assert r.get_json()["geschaetzt"] == ["abbau", "aufbau"]
    # Einstellungen ändern den Standard
    assert client.put("/api/einstellungen", json={"aufwand_abbau": "0,5"}).status_code == 200
    x = client.get(f"/api/stundenlohn?rechnungen={rid}").get_json()["auftritte"][0]
    assert x["stunden"]["abbau"] == 0.5
    # zurücksetzen
    client.put(f"/api/stundenlohn/{rid}", json={})
    assert client.get("/api/stundenlohn?jahr=2026").get_json()["auftritte"][0]["stunden"]["vorbereitung"] == 2


def test_ohne_spielzeit_und_stornos_zaehlen_nicht(client):
    rechnung(client, nummer="038", text="Verleih Boxen")
    rid = rechnung(client, nummer="039")
    assert client.post(f"/api/rechnungen/{rid}/stornieren").status_code in (200, 201)
    assert client.get("/api/stundenlohn?jahr=2026").get_json()["auftritte"] == []


def test_eingaben_pruefen(client):
    rid = rechnung(client)
    assert client.put(f"/api/stundenlohn/{rid}", json={"aufbau": "x"}).status_code == 400
    assert client.put(f"/api/stundenlohn/{rid}", json={"aufbau": 99}).status_code == 400
    assert client.put(f"/api/stundenlohn/{rid}", json={"aufbau": "nan"}).status_code == 400
    assert client.put("/api/stundenlohn/9999", json={}).status_code == 404
    assert client.get("/api/stundenlohn?jahr=x").status_code == 400
    assert client.get("/api/stundenlohn?rechnungen=a").status_code == 400
    assert client.put("/api/einstellungen", json={"aufwand_aufbau": 30}).status_code == 400


def test_mehrere_auftritte_schnitt(client):
    a = rechnung(client, nummer="040", datum="2026-05-02", preis=600, text="DJ – Geburtstag – 20:00 Uhr bis 1:00 Uhr")
    rechnung(client, nummer="041", datum="2026-06-06", preis=900, text="DJ – Firmenfeier – 19:00 Uhr bis 1:00 Uhr")
    assert client.put(f"/api/stundenlohn/{a}", json={"vorbereitung": 1}).status_code == 200
    d = client.get("/api/stundenlohn?jahr=2026").get_json()
    assert [x["nummer"] for x in d["auftritte"]] == ["041", "040"]
    # 040: 5 + 1 + 1,5 + 1 = 8,5 h; 041: 6 + 2 + 1,5 + 1 = 10,5 h → (600 + 900) / 19
    assert d["stunden"] == 19 and d["schnitt"] == round(1500 / 19, 2)
