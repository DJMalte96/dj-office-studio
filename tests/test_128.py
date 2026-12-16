"""Version 1.28: Benachrichtigung nach der Feier, Kleinunternehmer-Grenze mit Vorschau, Umstieg auf Umsatzsteuer, Voranmeldung."""
from datetime import date, timedelta

import db
from conftest import KUNDE
from test_euer import ausgabe, rechnung
from test_termine_export import LEA, angebot, vertrag

HEUTE = date.today()
Y = HEUTE.year


def _abrechnen(client, nummer, tag, preis, **mehr):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": tag, "kunde": KUNDE, "fahrt_erfassen": False,
                                             "zahlungsbedingung": "8 Tage",
                                             "positionen": [{"beschreibung": "DJ", "lieferdatum": tag, "preis": preis}], **mehr})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


# ---------- Gebuchte Feiern, Benachrichtigung am Morgen danach ----------

def test_gebuchte_feiern(client):
    import kundenakte
    v = vertrag(client, LEA, tag="2027-06-12", status="unterschrieben")          # Gage 650
    vertrag(client, LEA, tag="2027-07-01", status="entwurf")                     # Entwurf zählt nicht
    a = angebot(client, "012", tag="2027-08-01", angenommen=True)                 # 1200
    angebot(client, "013", tag="2027-09-01")                                     # offen – zählt nicht
    f = kundenakte.gebuchte_feiern()
    assert [(x["art"], x["feier"], x["betrag"]) for x in f] == [("vertrag", "2027-06-12", 650.0), ("angebot", "2027-08-01", 1200.0)]
    # Anzahlung zum Vertrag: bleibt gebucht, aber nur noch der Rest
    _abrechnen(client, "040", "2027-05-01", 200, vertrag_id=v, rechnungsart="anzahlung")
    with db.connect() as con:   # falls die API die Zuordnung nicht übernimmt: direkt setzen
        con.execute("UPDATE rechnungen SET vertrag_id = ?, rechnungsart = 'anzahlung' WHERE nummer = '040'", (v,))
    assert kundenakte.gebuchte_feiern()[0]["betrag"] == 450.0
    # Schlussrechnung zum Angebot → erledigt
    rid = _abrechnen(client, "041", "2027-08-02", 1200)
    with db.connect() as con:
        con.execute("UPDATE rechnungen SET angebot_id = ? WHERE id = ?", (a, rid))
    assert [x["art"] for x in kundenakte.gebuchte_feiern()] == ["vertrag"]


def test_benachrichtigung_am_morgen_nach_der_feier(client):
    import meldungen
    gestern = (HEUTE - timedelta(days=1)).isoformat()
    vertrag(client, LEA, tag=gestern, status="unterschrieben")
    vertrag(client, dict(LEA, name="Tim Erfunden"), tag=HEUTE.isoformat(), status="unterschrieben")          # heute: noch nicht
    vertrag(client, dict(LEA, name="Ole Alt"), tag=(HEUTE - timedelta(days=9)).isoformat(), status="unterschrieben")   # zu alt
    punkte = [p for p in meldungen.anstehend(HEUTE) if p["art"] == "feier"]
    assert len(punkte) == 1 and "Feier Lea war gestern" in punkte[0]["text"] and "Rechnung schreiben" in punkte[0]["text"]
    assert "feier" in meldungen.ARTEN and "feier" in meldungen.arten({})       # Standard: an
    # eigene Auswahl von früher → einmal dazuschalten
    db.save_settings({"meldung_arten": '["ueberfaellig"]', "_meldung_neu_128": False})
    meldungen.neue_arten_einschalten()
    assert "feier" in meldungen.arten(db.get_settings())


# ---------- Kleinunternehmer-Grenze mit Vorschau ----------

def test_grenze_mit_gebuchten_feiern(client):
    import finanzen
    heute = date(Y, 6, 1)
    rechnung(client, "001", f"{Y - 1}-03-01", 9000, bezahlt_am=f"{Y - 1}-03-10")
    rechnung(client, "002", f"{Y}-03-01", 18000, bezahlt_am=f"{Y}-03-10")
    feiern = [{"art": "vertrag", "id": 1, "nummer": "V001", "name": "Lea", "feier": f"{Y}-09-12", "betrag": 4500.0},
              {"art": "angebot", "id": 2, "nummer": "012", "name": "Tim", "feier": f"{Y}-10-03", "betrag": 3000.0},
              {"art": "vertrag", "id": 3, "nummer": "V002", "name": "Ole", "feier": f"{Y + 1}-01-02", "betrag": 9000.0}]   # nächstes Jahr
    g = finanzen.kleinunternehmer_grenzen(Y, heute=heute, feiern=feiern)
    assert (g["gebucht"], g["gebucht_anzahl"], g["erwartet"]) == (7500.0, 2, 25500.0)
    assert g["stufe"] == "gelb" and any("den 2 gebuchten Feiern" in h["text"] and "über 25.000" in h["text"] for h in g["hinweise"])
    g = finanzen.kleinunternehmer_grenzen(Y, heute=heute, feiern=feiern[:1])
    assert g["erwartet"] == 22500.0 and any(h["stufe"] == "info" and "der gebuchten Feier" in h["text"] for h in g["hinweise"])
    assert finanzen.kleinunternehmer_grenzen(Y - 1, heute=heute, feiern=feiern)["gebucht"] == 0   # nur im laufenden Jahr


def test_grenze_liest_feiern_selbst(client):
    vertrag(client, LEA, tag=f"{Y}-12-31", status="unterschrieben")
    g = client.get(f"/api/finanzen/euer?jahr={Y}").get_json()["grenzen"]
    assert g["gebucht"] == 650.0 and g["erwartet"] == 650.0


# ---------- Umstieg auf Umsatzsteuer ----------

def test_umstieg_vormerken_und_am_1_1_umstellen(client):
    import umsatzsteuer
    assert client.put("/api/umsatzsteuer/umstieg", json={"ab_jahr": Y}).status_code == 400        # laufendes Jahr: Einstellungen
    assert client.put("/api/umsatzsteuer/umstieg", json={"ab_jahr": Y + 3}).status_code == 400
    angebot(client, "012", tag=f"{Y + 1}-02-14", angenommen=True)                                 # Feier nach dem Umstieg
    angebot(client, "013", tag=f"{Y}-12-24", angenommen=True)                                     # davor – nicht betroffen
    r = client.put("/api/umsatzsteuer/umstieg", json={"ab_jahr": Y + 1})
    assert r.status_code == 200 and [b["nummer"] for b in r.get_json()["betroffen"]] == ["012"]
    d = client.get(f"/api/umsatzsteuer?jahr={Y}").get_json()
    assert d["kleinunternehmer"] and d["ab_jahr"] == Y + 1 and d["perioden"] == []
    rechnung(client, "001", f"{Y}-03-01", 1000, bezahlt_am=f"{Y}-03-10")                         # Jahr Y: Kleinunternehmer
    assert not umsatzsteuer.umstieg_faellig(date(Y, 12, 31))
    assert umsatzsteuer.umstieg_faellig(date(Y + 1, 1, 1))
    s = db.get_settings()
    assert s["kleinunternehmer"] is False and s.get("ust_ab_jahr") is None and s["steuer_ust_va"] == "quartal"
    import finanzen
    assert finanzen.einstellungen_im_jahr(Y)["kleinunternehmer"] is True                          # Vorjahr bleibt
    assert not umsatzsteuer.umstieg_faellig(date(Y + 1, 1, 2))                                     # nur einmal
    # Vormerken aufheben
    db.save_settings({"kleinunternehmer": True})
    client.put("/api/umsatzsteuer/umstieg", json={"ab_jahr": Y + 2})
    assert client.put("/api/umsatzsteuer/umstieg", json={"ab_jahr": None}).get_json()["ab_jahr"] is None
    assert umsatzsteuer.geplant() is None


# ---------- Voranmeldung ----------

def test_voranmeldung_je_quartal(client):
    client.put("/api/einstellungen", json={"kleinunternehmer": False, "ust_satz": 19, "steuernummer": "12/345/67890"})
    rechnung(client, "001", f"{Y}-02-01", 1000.5, bezahlt_am=f"{Y}-02-10")      # 1.000,50 netto + 190,10 = 1.190,60
    rechnung(client, "002", f"{Y}-03-20", 500, bezahlt_am=f"{Y}-04-02")         # bezahlt im 2. Quartal (Ist-Versteuerung)
    rechnung(client, "003", f"{Y}-05-01", 800)                                  # offen – zählt nicht
    ausgabe(client, f"{Y}-01-15", "119,00", "technik", bezahlt_am=f"{Y}-01-15", ust_satz=19)
    d = client.get(f"/api/umsatzsteuer?jahr={Y}").get_json()
    assert not d["kleinunternehmer"] and d["zeitraum"] == "quartal" and len(d["perioden"]) == 4
    q1, q2 = d["perioden"][:2]
    assert (q1["name"], q1["kz81"], q1["ust19"], q1["kz66"], q1["kz83"]) == (f"1. Quartal {Y}", 1000, 190.0, 19.0, 171.0)
    assert (q2["kz81"], q2["ust19"], q2["kz83"]) == (500, 95.0, 95.0) and d["perioden"][3]["leer"]
    assert q1["frist"] >= f"{Y}-04-10" and q1["bis"] == f"{Y}-03-31"
    # monatlich
    client.put("/api/steuerfristen/einstellungen", json={"steuer_ust_va": "monat"})
    m = client.get(f"/api/umsatzsteuer?jahr={Y}").get_json()["perioden"]
    assert len(m) == 12 and m[0]["kz66"] == 19.0 and m[1]["kz81"] == 1000 and m[1]["bis"].endswith(("-28", "-29"))


def test_euer_vorsteuer_aus_anschaffungen(client):
    client.put("/api/einstellungen", json={"kleinunternehmer": False, "ust_satz": 19, "steuernummer": "12/345/67890"})
    ausgabe(client, f"{Y}-02-01", "1190,00", "anschaffung", bezahlt_am=f"{Y}-02-01", ust_satz=19, beschreibung="Lautsprecher")
    e = client.get(f"/api/finanzen/euer?jahr={Y}").get_json()
    vs = next(z for z in e["ausgaben_zeilen"] if z["id"] == "vorsteuer")
    assert vs["betrag"] == 190.0


def test_update_skript_startet_neben_der_app(tmp_path, monkeypatch):
    """Seit 1.28: Das Hilfsskript erbt nicht den Arbeitsordner der App (= App-Ordner) – sonst lässt Windows ihn nicht tauschen."""
    import subprocess
    import selbstupdate
    aufrufe = []
    monkeypatch.setattr(subprocess, "Popen", lambda args, **k: aufrufe.append(k))
    arbeit = tmp_path / ".djos-update-x"
    arbeit.mkdir()
    for art in ("win", "mac"):
        selbstupdate.hilfsskript_starten(art, tmp_path / "App", arbeit / "neu", arbeit, pid=1)
    assert [k["cwd"] for k in aufrufe] == [str(tmp_path), str(tmp_path)]
