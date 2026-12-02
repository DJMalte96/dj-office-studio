"""Seit 1.19: Beleg nachreichen – Ausgabe ohne Beleg bekommt ihren Beleg (Upload oder Vorschlag beim Prüfen)."""
import io

from erechnung_muster import mail


def ohne_beleg(client, betrag="12,50", datum="2026-03-03", **mehr):
    r = client.post("/api/ausgaben", json={"belegdatum": datum, "lieferant": "Parkhaus am Markt", "betrag": betrag,
                                           "kategorie": "reise", "notiz": "Automat, Bon verlegt"} | mehr)
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def hoch(client, text="Parkhaus am Markt\nBetrag 12,50 €\n", name="bon.eml"):
    e = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(mail(text=text)), name)]},
                    content_type="multipart/form-data").get_json()
    return e


def test_hochladen_und_anhaengen(client, app_modul):
    import db
    import os
    a = ohne_beleg(client)
    daten = mail(text="Parkhaus am Markt\nBetrag 12,50 €\n")
    r = client.post(f"/api/ausgaben/{a['id']}/beleg", data={"datei": (io.BytesIO(daten), "bon.eml")}, content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    x = r.get_json()["ausgabe"]
    assert x["id"] == a["id"] and x["beleg_datei"] and x["betrag"] == 12.5 and x["kategorie"] == "reise" and x["status"] == "ok"
    assert os.path.isfile(os.path.join(db.DATA_DIR, x["beleg_datei"]))
    assert r.get_json()["hinweis"] is None
    assert not [y for y in client.get("/api/ausgaben?jahr=2026").get_json() if y["status"] == "neu"]   # kein Rest unter „Neu“
    assert client.get(f"/api/ausgaben/{a['id']}/beleg").status_code == 200
    # noch einmal → hat schon einen Beleg; dieselbe Datei an eine andere Ausgabe → gibt es schon
    assert client.post(f"/api/ausgaben/{a['id']}/beleg", data={"datei": (io.BytesIO(daten), "bon.eml")},
                       content_type="multipart/form-data").status_code == 409
    b = ohne_beleg(client, betrag="5")
    r = client.post(f"/api/ausgaben/{b['id']}/beleg", data={"datei": (io.BytesIO(daten), "bon.eml")}, content_type="multipart/form-data")
    assert r.status_code == 409 and "gibt es schon" in r.get_json()["error"]
    assert hoch(client)["doppelt"]            # Duplikaterkennung kennt den Beleg jetzt bei der Ausgabe


def test_abweichender_betrag_gibt_hinweis(client):
    a = ohne_beleg(client, betrag="12,00")
    r = client.post(f"/api/ausgaben/{a['id']}/beleg", data={"datei": (io.BytesIO(mail(text="Betrag 12,50 €\n")), "b.eml")},
                    content_type="multipart/form-data")
    assert r.status_code == 200 and "12,50" in r.get_json()["hinweis"] and r.get_json()["ausgabe"]["betrag"] == 12


def test_vorschlag_beim_pruefen(client):
    a = ohne_beleg(client, datum="2026-03-15")
    ohne_beleg(client, betrag="99", datum="2026-03-15")                         # anderer Betrag – passt nicht
    neu = hoch(client)["neu"][0]                                                 # Mail vom 18.03.2026, 12,50 €
    v = client.get(f"/api/ausgaben/{neu['id']}").get_json()["ohne_beleg"]
    assert v and v["id"] == a["id"]
    r = client.post(f"/api/ausgaben/{neu['id']}/anhaengen", json={"an": a["id"]})
    assert r.status_code == 200 and r.get_json()["ausgabe"]["beleg_datei"]
    assert client.get(f"/api/ausgaben/{neu['id']}").status_code == 404
    assert client.post(f"/api/ausgaben/{neu['id']}/anhaengen", json={"an": a["id"]}).status_code == 404
    assert client.post(f"/api/ausgaben/{a['id']}/anhaengen", json={"an": "x"}).status_code == 400


def test_kein_vorschlag_zu_weit_weg(client):
    ohne_beleg(client, datum="2026-01-10")
    neu = hoch(client)["neu"][0]
    assert client.get(f"/api/ausgaben/{neu['id']}").get_json()["ohne_beleg"] is None


def test_abo_notiz_verschwindet_und_abgeschlossenes_jahr(client, app_modul):
    import abos
    import finanzen
    assert finanzen.ABO_OHNE_BELEG == abos.NOTIZ
    a = ohne_beleg(client, datum="2025-03-03", notiz=abos.NOTIZ)
    assert client.post("/api/abschluss/2025", json={"bestaetigt": True}).status_code == 201
    r = client.post(f"/api/ausgaben/{a['id']}/beleg", data={"datei": (io.BytesIO(mail(text="Betrag 12,50 €\n")), "b.eml")},
                    content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()                    # Beleg nachreichen geht auch im abgeschlossenen Jahr
    x = r.get_json()["ausgabe"]
    assert x["beleg_datei"] and x["notiz"] == "" and x["betrag"] == 12.5


def test_unpassende_eingaben(client):
    a = ohne_beleg(client)
    assert client.post(f"/api/ausgaben/{a['id']}/beleg", data={}, content_type="multipart/form-data").status_code == 400
    assert client.post("/api/ausgaben/9999/beleg", data={}, content_type="multipart/form-data").status_code == 404
