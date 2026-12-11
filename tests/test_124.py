"""Version 1.24: Preiskalkulator – Preisliste je Jahr (Leistungen, Extras, Zuschläge, Anfahrt)."""
import json

import db
import preisliste

LISTE = {
    "leistungen": [
        {"name": "Hochzeit", "art": "grund", "preis": "900", "stunden": 6, "weitere": "90"},
        {"name": "DJ stundenweise", "art": "stunde", "preis": 85, "stunden": 3},
        {"name": "Kofferjob", "art": "pauschal", "preis": 350, "stunden": 5, "weitere": 60},
    ],
    "extras": [{"name": "Lichtpaket", "preis": "150,00", "je": "pauschal", "wahl": True},
               {"name": "Nebelmaschine", "preis": 15, "je": "stunde", "wahl": False}],
    "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50}],
    "anfahrt": {"satz": "0,55", "frei_km": 20, "hin_rueck": True},
}


def test_ohne_liste_gelten_die_alten_einstellungen(client):
    client.put("/api/einstellungen", json={"anfahrt_satz": "0,65", "anfahrt_frei_km": 10, "anfahrt_hin_rueck": False})
    client.put("/api/zuschlaege", json={"regeln": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 40}]})
    d = client.get("/api/preislisten").get_json()
    assert d["listen"] == {}
    assert d["standard"]["anfahrt"] == {"satz": 0.65, "frei_km": 10, "hin_rueck": False}
    assert d["standard"]["zuschlaege"][0]["prozent"] == 40
    assert client.get("/api/zuschlag?datum=2027-12-31").get_json()["zuschlag"]["prozent"] == 40


def test_liste_speichern_und_jahr_der_feier(client):
    r = client.put("/api/preislisten/2026", json={"liste": LISTE, "bundesland": "NW"})
    assert r.status_code == 200, r.get_json()
    l = r.get_json()["listen"]["2026"]
    assert l["leistungen"][0] == {"name": "Hochzeit", "art": "grund", "preis": 900.0, "stunden": 6.0, "weitere": 90.0, "baustein": None}
    assert l["leistungen"][1]["weitere"] is None                     # stundenweise: keine „weitere Stunde“
    assert l["extras"][0]["preis"] == 150.0 and l["extras"][0]["wahl"] is True
    assert l["anfahrt"] == {"satz": 0.55, "frei_km": 20, "hin_rueck": True}
    assert r.get_json()["bundesland"] == "NW"
    # Zuschläge kommen jetzt aus der Liste des Jahres der Feier – auch für spätere Jahre ohne eigene Liste
    assert client.get("/api/zuschlag?datum=2026-12-31").get_json()["zuschlag"]["prozent"] == 50
    assert client.get("/api/zuschlag?datum=2028-12-31").get_json()["zuschlag"]["prozent"] == 50
    neu = dict(LISTE, zuschlaege=[{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 60}])
    assert client.put("/api/preislisten/2027", json={"liste": neu}).status_code == 200
    assert client.get("/api/zuschlag?datum=2026-12-31").get_json()["zuschlag"]["prozent"] == 50
    assert client.get("/api/zuschlag?datum=2027-12-31").get_json()["zuschlag"]["prozent"] == 60
    assert client.get("/api/zuschlag?datum=2030-12-31").get_json()["zuschlag"]["prozent"] == 60
    assert client.get("/api/zuschlag?datum=2024-12-31").get_json()["zuschlag"]["prozent"] == 50   # davor: nächstes Jahr danach


def test_ungueltige_listen(client):
    def put(**aenderung):
        return client.put("/api/preislisten/2026", json={"liste": dict(LISTE, **aenderung)})
    assert put(leistungen=[{"name": "", "art": "grund", "preis": 1}]).status_code == 400
    assert put(leistungen=[{"name": "X", "art": "quatsch", "preis": 1}]).status_code == 400
    assert put(leistungen=[{"name": "X", "art": "grund", "preis": None}]).status_code == 400
    assert put(leistungen=[{"name": "X", "art": "grund", "preis": -5}]).status_code == 400
    assert put(leistungen=[{"name": "X", "art": "grund", "preis": 5, "stunden": 99}]).status_code == 400
    assert put(extras=[{"name": "Licht", "preis": "abc"}]).status_code == 400
    assert put(zuschlaege=[{"name": "X", "art": "datum", "wert": "31.02.", "prozent": 10}]).status_code == 400
    assert put(anfahrt={"satz": 20}).status_code == 400
    assert put(leistungen=[{"name": f"L{i}", "art": "grund", "preis": 1} for i in range(51)]).status_code == 400
    assert client.put("/api/preislisten/1999", json={"liste": LISTE}).status_code == 400
    assert client.put("/api/preislisten/2026", json={"liste": LISTE, "bundesland": "XX"}).status_code == 400
    assert client.get("/api/preislisten").get_json()["listen"] == {}


def test_neues_jahr_mit_erhoehung(client):
    client.put("/api/preislisten/2026", json={"liste": LISTE})
    r = client.post("/api/preislisten/2027/neu", json={"prozent": 5, "runden": 5})
    assert r.status_code == 200, r.get_json()
    l = r.get_json()["listen"]["2027"]
    assert [x["preis"] for x in l["leistungen"]] == [945.0, 90.0, 370.0]      # 945 · 89,25 → 90 · 367,50 → 370
    assert l["leistungen"][0]["weitere"] == 95.0 and l["leistungen"][2]["weitere"] == 65.0
    assert [x["preis"] for x in l["extras"]] == [160.0, 15.0]
    assert l["zuschlaege"][0]["prozent"] == 50 and l["anfahrt"]["satz"] == 0.55     # bleiben, wie sie sind
    assert client.post("/api/preislisten/2027/neu", json={}).status_code == 400   # gibt es schon
    assert client.post("/api/preislisten/2028/neu", json={"prozent": 5, "runden": 3}).status_code == 400
    r = client.post("/api/preislisten/2028/neu", json={"prozent": 0, "runden": 0}).get_json()
    assert r["listen"]["2028"] == r["listen"]["2027"]
    assert client.delete("/api/preislisten/2028").status_code == 200
    assert sorted(client.get("/api/preislisten").get_json()["listen"]) == ["2026", "2027"]


def test_preis_fuer_dauer():
    l = preisliste.pruefen(LISTE)["leistungen"]
    assert preisliste.preis_fuer(l[0], 6) == 900 and preisliste.preis_fuer(l[0], 8) == 1080
    assert preisliste.preis_fuer(l[0], 7.25) == 1035                 # angefangene halbe Stunde zählt voll
    assert preisliste.preis_fuer(l[1], 2) == 255 and preisliste.preis_fuer(l[1], 4) == 340   # mindestens 3 Std.
    assert preisliste.preis_fuer(l[2], 4) == 350 and preisliste.preis_fuer(l[2], 6) == 410


def test_kaputte_liste_aus_sicherung(client):
    """Eine eingespielte Sicherung kann alles Mögliche enthalten – gelesen wird nur, was passt."""
    with db.connect() as con:
        con.execute("INSERT INTO preislisten (jahr, daten) VALUES (2026, ?)", (json.dumps({
            "leistungen": [{"name": "<b>Hochzeit</b>", "art": "grund", "preis": "1e400"}, "quatsch",
                           {"name": "Ok", "art": "x", "preis": 5}],
            "extras": {"kein": "array"}, "zuschlaege": [{"art": "datum"}], "anfahrt": {"satz": "NaN"}}),))
        con.execute("INSERT INTO preislisten (jahr, daten) VALUES (2027, 'kein json')")
        con.execute("INSERT INTO preislisten (jahr, daten) VALUES (99999, '{}')")
    d = client.get("/api/preislisten").get_json()
    assert sorted(d["listen"]) == ["2026", "2027"]
    l = d["listen"]["2026"]
    assert [x["name"] for x in l["leistungen"]] == ["<b>Hochzeit</b>", "Ok"]
    assert l["leistungen"][0]["preis"] == 0 and l["leistungen"][1]["art"] == "grund"
    assert l["extras"] == [] and l["zuschlaege"] == [] and l["anfahrt"]["satz"] == 0.5
    assert d["listen"]["2027"]["leistungen"] == []
    assert client.get("/api/zuschlag?datum=2026-12-31").get_json()["zuschlag"] is None
