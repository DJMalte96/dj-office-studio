"""Seit 1.17: Warnung, wenn der Tag schon gebucht ist, und Kunden als Excel-Tabelle bzw. vCard herunterladen."""
import csv
import io

from conftest import KUNDE

LEA = {"name": "Lea Probe", "strasse": "Gartenstr. 8", "plz": "12360", "ort": "Birkenfeld"}
TAG = "2027-06-12"


def _pos(tag=TAG, text="DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr"):
    return [{"beschreibung": text, "lieferdatum": tag, "preis": 1200}]


def angebot(client, nummer, kunde=KUNDE, tag=TAG, angenommen=False):
    r = client.post("/api/angebote", json={"nummer": nummer, "datum": "2026-11-20", "gueltig_bis": "2026-12-31", "kunde": kunde,
                                          "positionen": _pos(tag)})
    assert r.status_code == 201, r.get_json()
    aid = r.get_json()["id"]
    if angenommen:
        import db
        with db.connect() as con:
            con.execute("UPDATE angebote SET status = 'angenommen' WHERE id = ?", (aid,))
    return aid


def rechnung(client, nummer, kunde=KUNDE, tag=TAG, **mehr):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": "2026-11-20", "kunde": kunde, "positionen": _pos(tag),
                                            "zahlungsbedingung": "Bitte innerhalb von 8 Tagen überweisen.", **mehr})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def vertrag(client, kunde, tag=TAG, status="verschickt", angebot_id=None):
    import db
    v = client.post("/api/vertraege", json={"angebot_id": angebot_id} if angebot_id else {}).get_json()["vertrag"]
    client.put(f"/api/vertraege/{v['id']}", json={"kunde": kunde, "anlass": "Geburtstagsfeier", "datum": tag, "gage": 650})
    with db.connect() as con:
        con.execute("UPDATE vertraege SET status = ? WHERE id = ?", (status, v["id"]))
    return v["id"]


def belegt(client, **frage):
    r = client.get("/api/termine/belegt", query_string={"datum": TAG, **frage})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["belegt"]


def test_frei_und_ungueltig(client):
    assert belegt(client) == []
    assert client.get("/api/termine/belegt?datum=morgen").status_code == 400
    angebot(client, "012")                                              # offenes Angebot bucht den Tag nicht
    vertrag(client, LEA, status="entwurf")                              # Entwurf auch nicht
    assert belegt(client, kunde="Tim Erfunden") == []


def test_gebucht_durch_vertrag_angebot_rechnung(client):
    vertrag(client, LEA, status="unterschrieben")
    a = angebot(client, "012", angenommen=True)                          # Anna: angenommenes Angebot
    rechnung(client, "037", kunde=dict(KUNDE, name="Jonas Beispiel"))     # Jonas: Rechnung
    rechnung(client, "038", kunde=dict(KUNDE, name="Ben Anders"), tag="2027-06-13")   # anderer Tag
    b = belegt(client, kunde="Tim Erfunden")
    assert [(x["kunde"], x["quelle"]) for x in b] == [("Lea Probe", "Vertrag V001, unterschrieben"),
                                                     ("Jonas Beispiel", "Rechnung 037"), ("Anna Muster", "Angebot 012, angenommen")]
    assert b[0]["anlass"] == "Geburtstagsfeier" and b[1]["anlass"] == "Hochzeit"
    # derselbe Kunde zählt nicht (Angebot → Vertrag → Rechnung ist dieselbe Feier), Groß-/Kleinschreibung egal
    assert {x["kunde"] for x in belegt(client, kunde="anna muster ")} == {"Lea Probe", "Jonas Beispiel"}
    # beim Bearbeiten des Angebots selbst: es zählt nicht gegen sich
    assert "Anna Muster" not in {x["kunde"] for x in belegt(client, angebot=a)}


def test_eine_buchung_je_kunde_und_storno(client):
    a = angebot(client, "012", kunde=LEA, angenommen=True)
    vertrag(client, LEA, status="verschickt", angebot_id=a)
    r = rechnung(client, "037", kunde=LEA)
    b = belegt(client, kunde="Anna Muster")
    assert len(b) == 1 and b[0]["quelle"] == "Vertrag V001, verschickt"
    # Rechnung aus dem Vertrag schreiben: Vertrag, Angebot und Rechnung derselben Feier zählen nicht
    assert belegt(client, kunde="Lea Probe", vertrag=1, angebot=a, rechnung=r) == []
    s = client.post(f"/api/rechnungen/{rechnung(client, '038', kunde=dict(KUNDE, name='Jonas Beispiel'))}/stornieren")
    assert s.status_code in (200, 201), s.get_json()
    assert "Jonas Beispiel" not in {x["kunde"] for x in belegt(client, kunde="Anna Muster")}   # storniert = frei


def test_kunden_als_csv(client):
    rechnung(client, "037")
    rechnung(client, "038", tag="2026-08-01")
    rechnung(client, "039", kunde={"name": "=HYPERLINK(\"http://x\")", "strasse": "A 1", "plz": "1", "ort": "B"})
    kid = next(k["id"] for k in client.get("/api/kunden").get_json() if k["name"] == "Anna Muster")
    client.put(f"/api/kunden/{kid}/notiz", json={"notiz": "Parken hinterm Haus"})
    r = client.get("/api/kunden/export.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv" and "Kunden_" in r.headers["Content-Disposition"]
    text = r.data.decode("utf-8")
    assert text.startswith("﻿Name;")                               # BOM: Excel erkennt die Umlaute
    zeilen = {z["Name"]: z for z in csv.DictReader(io.StringIO(text.lstrip("﻿")), delimiter=";")}
    anna = zeilen["Anna Muster"]
    assert anna["Rechnungen"] == "2" and anna["Umsatz (Euro)"] == "2400,00" and anna["Letzte Feier"] == "12.06.2027"
    assert anna["Straße"] == "Lindenweg 12" and anna["Notiz"] == "Parken hinterm Haus"
    assert "'=HYPERLINK(\"http://x\")" in zeilen                        # keine Formel in Excel


def test_kunden_als_vcard(client):
    rechnung(client, "037")
    rechnung(client, "038", kunde={"name": "Sportverein Musterstadt e. V.", "strasse": "Sportplatz 1", "plz": "12345", "ort": "Musterstadt",
                                   "email": "info@example.com"})
    rechnung(client, "039", kunde={"name": "Kim; Test,\nZeile", "strasse": "Weg 1", "plz": "12345", "ort": "Ort"})
    r = client.get("/api/kunden/export.vcf")
    assert r.status_code == 200 and r.mimetype == "text/vcard"
    karten = r.data.decode("utf-8").split("END:VCARD\r\n")[:-1]
    assert len(karten) == 3 and all(k.startswith("BEGIN:VCARD\r\nVERSION:3.0\r\n") for k in karten)
    anna = next(k for k in karten if "FN:Anna Muster" in k)
    assert "N:Muster;Anna;;;" in anna and "ADR;TYPE=HOME:;;Lindenweg 12;Musterstadt;;12345;Deutschland" in anna
    verein = next(k for k in karten if "Sportverein" in k)
    assert "ORG:Sportverein Musterstadt e. V." in verein and "EMAIL;TYPE=INTERNET:info@example.com" in verein
    kim = next(k for k in karten if "Kim" in k)
    assert "FN:Kim\\; Test\\,\\nZeile" in kim                           # Sonderzeichen maskiert
    assert "Parken" not in r.data.decode()                               # Notizen bleiben in der App
