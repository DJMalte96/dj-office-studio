"""Seit 1.18: Beleg aufteilen (mehrere Kategorien) und Rücklage fürs Finanzamt."""
import io
import os

from erechnung_muster import mail


def beleg(client, text="Bestellung\nGesamtbetrag 1.100,00 €\n", tage="2026-03-18"):
    e = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(mail(text=text)), "r.eml")]},
                    content_type="multipart/form-data").get_json()
    assert len(e["neu"]) == 1, e
    return e["neu"][0]


def werte(a, **mehr):
    return {"lieferant": "Musikhaus Probe", "belegdatum": "2026-03-18", "bezahlt_am": "2026-03-18", "betrag": "1100,00",
            "kategorie": "technik", "beschreibung": "Bestellung"} | mehr


TEILE = [{"beschreibung": "Mischpult", "kategorie": "anschaffung", "betrag": "950,00", "privatanteil": 0},
         {"beschreibung": "XLR-Kabel", "kategorie": "technik", "betrag": "100,00", "privatanteil": 0},
         {"beschreibung": "Kopfhörer für zu Hause", "kategorie": "sonstiges", "betrag": "50", "privatanteil": 100}]


def test_aufteilen(client):
    a = beleg(client)
    r = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": werte(a), "teile": TEILE})
    assert r.status_code == 200, r.get_json()
    teile = r.get_json()["teile"]
    assert [(t["kategorie"], t["betrag"], t["privatanteil"]) for t in teile] == [("anschaffung", 950, 0), ("technik", 100, 0), ("sonstiges", 50, 100)]
    assert all(t["status"] == "ok" and t["beleg_datei"] == teile[0]["beleg_datei"] and t["lieferant"] == "Musikhaus Probe" for t in teile)
    assert teile[0]["teil_von"] is None and teile[1]["teil_von"] == teile[2]["teil_von"] == a["id"]
    # Mischpult landet im Anlagenverzeichnis, die Kabel zählen sofort, der private Teil gar nicht
    anlagen = client.get("/api/anlagen").get_json()
    liste = anlagen["anlagen"] if isinstance(anlagen, dict) else anlagen
    assert any(x["kosten"] == 950 and x["bezeichnung"] == "Mischpult" for x in liste)
    e = client.get("/api/finanzen/euer?jahr=2026").get_json()
    zeilen = {z["id"]: z["betrag"] for z in e["ausgaben_zeilen"]}
    assert zeilen.get("technik") == 100 and not zeilen.get("sonstiges")
    # ein Teil darf nicht noch einmal aufgeteilt werden
    r = client.post(f"/api/ausgaben/{teile[1]['id']}/aufteilen", json={"werte": {}, "teile": TEILE})
    assert r.status_code == 400 and "ersten Teil" in r.get_json()["error"]


def test_teile_muessen_aufgehen(client):
    a = beleg(client)
    r = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": werte(a), "teile": TEILE[:2]})
    assert r.status_code == 400 and "ergeben 1.050,00 €" in r.get_json()["error"]
    r = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": werte(a), "teile": TEILE[:1]})
    assert r.status_code == 400 and "mindestens zwei" in r.get_json()["error"]
    kaputt = [dict(TEILE[0], kategorie="gibtsnicht"), TEILE[1], TEILE[2]]
    assert client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": werte(a), "teile": kaputt}).status_code == 400
    assert client.get(f"/api/ausgaben/{a['id']}").get_json()["status"] == "neu"          # nichts verändert


def test_papierkorb_behaelt_die_gemeinsame_datei(client, app_modul):
    import db
    a = beleg(client)
    teile = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": werte(a), "teile": TEILE}).get_json()["teile"]
    pfad = os.path.join(db.DATA_DIR, teile[0]["beleg_datei"])
    weg = teile[2]["id"]
    assert client.delete(f"/api/ausgaben/{weg}").status_code in (200, 204)
    assert client.delete(f"/api/papierkorb/{weg}").status_code in (200, 204)
    assert os.path.isfile(pfad)                                                        # die anderen Teile brauchen sie noch
    assert len([x for x in client.get("/api/ausgaben?jahr=2026").get_json() if x["status"] == "ok"]) == 2


def test_aufteilen_im_abgeschlossenen_jahr(client):
    a = beleg(client)
    alt = werte(a, belegdatum="2025-03-18", bezahlt_am="2025-03-18")
    assert client.put(f"/api/ausgaben/{a['id']}", json=alt | {"uebernehmen": True}).status_code == 200
    r = client.post("/api/abschluss/2025", json={"bestaetigt": True})
    assert r.status_code == 201, r.get_json()
    r = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json={"werte": alt, "teile": TEILE})
    assert r.status_code == 409 and "abgeschlossen" in r.get_json()["error"]
    assert client.get(f"/api/ausgaben/{a['id']}").get_json()["betrag"] == 1100


def test_ruecklage_einstellung(client):
    assert client.get("/api/absender").get_json()["ruecklage_prozent"] == 25
    assert client.put("/api/einstellungen", json={"ruecklage_prozent": 30}).status_code == 200
    assert client.get("/api/absender").get_json()["ruecklage_prozent"] == 30
    assert client.put("/api/einstellungen", json={"ruecklage_prozent": 0}).status_code == 200
    assert client.put("/api/einstellungen", json={"ruecklage_prozent": 80}).status_code == 400
    assert client.put("/api/einstellungen", json={"ruecklage_prozent": -5}).status_code == 400


def test_aufteilen_kaputte_angaben(client):
    a = beleg(client)
    for d in ({"werte": "x", "teile": TEILE}, {"werte": werte(a), "teile": "x"}, {"werte": werte(a), "teile": [1, 2]},
              {"werte": werte(a), "teile": [TEILE[1]] * 31}):
        r = client.post(f"/api/ausgaben/{a['id']}/aufteilen", json=d)
        assert r.status_code == 400, (d, r.status_code)
    assert client.get(f"/api/ausgaben/{a['id']}").get_json()["status"] == "neu"
