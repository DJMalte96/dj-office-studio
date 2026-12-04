"""Seit 1.20: Unterlagen (Ablage mit Fristen) und Versand per WhatsApp. Nur ausgedachte Daten."""
import io
import os
from datetime import date, timedelta

from conftest import neue_rechnung

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
heute = date.today()
tag = lambda n: (heute + timedelta(days=n)).isoformat()  # noqa: E731


def hoch(client, name="Gewerbeanmeldung.pdf", inhalt=PDF, **felder):
    return client.post("/api/unterlagen", data={"datei": (io.BytesIO(inhalt), name), **felder},
                       content_type="multipart/form-data")


# ---------- Unterlagen ----------

def test_ablegen_ansehen_aendern(client):
    r = hoch(client, titel="Gewerbeanmeldung", bereich="gewerbe", datum="2021-03-01", notiz="Az. 123/21")
    assert r.status_code == 201, r.get_json()
    u = r.get_json()
    assert u["titel"] == "Gewerbeanmeldung" and u["bereich_name"] == "Gewerbe" and u["ansehen"] and "datei" not in u
    d = client.get(f"/api/unterlagen/{u['id']}/datei")
    assert d.status_code == 200 and d.data == PDF and d.headers["Content-Disposition"].startswith("inline")
    assert d.headers["X-Content-Type-Options"] == "nosniff"
    assert client.get(f"/api/unterlagen/{u['id']}/datei?download=1").headers["Content-Disposition"].startswith("attachment")
    r = client.put(f"/api/unterlagen/{u['id']}", json={"titel": "Gewerbeummeldung", "bereich": "quatsch", "gueltig_bis": tag(10)})
    assert r.status_code == 200
    u = r.get_json()
    assert u["titel"] == "Gewerbeummeldung" and u["bereich"] == "sonstiges" and u["notiz"] == "Az. 123/21"   # Rest bleibt
    assert u["frist_stand"] == "bald" and u["frist_tage"] == 10


def test_name_aus_dateiname_und_pruefungen(client):
    u = hoch(client, name="KSK_Bescheid.pdf").get_json()
    assert u["titel"] == "KSK Bescheid" and u["bereich"] == "sonstiges"
    assert hoch(client, name="boese.html", inhalt=b"<html>").status_code == 400
    assert hoch(client, name="falsch.pdf", inhalt=b"<html><script>").status_code == 400     # Inhalt passt nicht zur Endung
    assert hoch(client, name="leer.pdf", inhalt=b"").status_code == 400
    assert hoch(client, gueltig_bis="31.12.2026").status_code == 400
    r = client.post("/api/unterlagen", data={"titel": "ohne Datei"}, content_type="multipart/form-data")
    assert r.status_code == 400


def test_heic_nur_herunterladen(client):
    heic = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 32
    u = hoch(client, name="Ausweis.heic", inhalt=heic).get_json()
    assert not u["ansehen"]
    assert client.get(f"/api/unterlagen/{u['id']}/datei").headers["Content-Disposition"].startswith("attachment")


def test_papierkorb_und_endgueltig(client, app_modul):
    import db
    u = hoch(client, name="Haftpflicht.pdf").get_json()
    datei = os.listdir(os.path.join(db.DATA_DIR, "unterlagen"))
    assert len(datei) == 1
    assert client.delete(f"/api/unterlagen/{u['id']}?endgueltig=1").status_code == 404   # erst in den Papierkorb
    assert client.delete(f"/api/unterlagen/{u['id']}").status_code == 204
    assert client.get("/api/unterlagen").get_json()["unterlagen"] == []
    assert [x["id"] for x in client.get("/api/unterlagen?papierkorb=1").get_json()["unterlagen"]] == [u["id"]]
    assert client.post(f"/api/unterlagen/{u['id']}/wiederherstellen").status_code == 200
    assert len(client.get("/api/unterlagen").get_json()["unterlagen"]) == 1
    client.delete(f"/api/unterlagen/{u['id']}")
    assert client.delete(f"/api/unterlagen/{u['id']}?endgueltig=1").status_code == 204
    assert os.listdir(os.path.join(db.DATA_DIR, "unterlagen")) == []


def test_fristen_startseite_und_meldung(client, app_modul):
    import meldungen
    bald = hoch(client, titel="Betriebshaftpflicht", gueltig_bis=tag(20)).get_json()
    hoch(client, titel="Personalausweis", gueltig_bis=tag(-3))
    hoch(client, titel="Noch lange gültig", gueltig_bis=tag(200))
    f = client.get("/api/unterlagen/fristen").get_json()
    assert [x["titel"] for x in f] == ["Personalausweis", "Betriebshaftpflicht"]
    assert f[0]["frist_stand"] == "abgelaufen"
    texte = [p["text"] for p in meldungen.anstehend() if p["art"] == "unterlagen"]
    assert any("Betriebshaftpflicht" in t and "noch 20 Tage" in t for t in texte) and any("abgelaufen" in t for t in texte)
    # erledigt → keine Erinnerung mehr; neue Frist → wieder
    assert client.post(f"/api/unterlagen/{bald['id']}/frist-erledigt").status_code == 204
    assert [x["titel"] for x in client.get("/api/unterlagen/fristen").get_json()] == ["Personalausweis"]
    client.put(f"/api/unterlagen/{bald['id']}", json={"gueltig_bis": tag(25)})
    assert len(client.get("/api/unterlagen/fristen").get_json()) == 2


def test_in_der_sicherung(client, app_modul):
    import db
    hoch(client, titel="GEMA-Vertrag", bereich="gema_ksk")
    sicherung = client.get("/api/backup").data
    import zipfile
    namen = zipfile.ZipFile(io.BytesIO(sicherung)).namelist()
    assert any(n.startswith("unterlagen/") for n in namen)
    # alles weg, dann wieder einspielen
    u = client.get("/api/unterlagen").get_json()["unterlagen"][0]
    client.delete(f"/api/unterlagen/{u['id']}"); client.delete(f"/api/unterlagen/{u['id']}?endgueltig=1")
    r = client.post("/api/backup", data={"datei": (io.BytesIO(sicherung), "sicherung.zip")}, content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    u = client.get("/api/unterlagen").get_json()["unterlagen"]
    assert [x["titel"] for x in u] == ["GEMA-Vertrag"]
    assert client.get(f"/api/unterlagen/{u[0]['id']}/datei").data == PDF


def test_pfad_aus_manipulierter_sicherung_wird_nicht_gelesen(client, app_modul):
    import db
    u = hoch(client).get_json()
    with db.connect() as con:
        con.execute("UPDATE unterlagen SET datei = '../rechnungen.db' WHERE id = ?", (u["id"],))
    assert client.get(f"/api/unterlagen/{u['id']}/datei").status_code == 404


# ---------- WhatsApp ----------

def test_nummer_und_vorname():
    import mail
    assert mail.wa_nummer("0170 1234567") == "491701234567"
    assert mail.wa_nummer("+49 (0) 170/123 45 67") == "491701234567"
    assert mail.wa_nummer("0041 79 123 45 67") == "41791234567"
    assert mail.wa_nummer("123") == "" and mail.wa_nummer("") == ""
    assert mail.vorname("Anna Muster") == "Anna"
    assert mail.vorname("Anna & Ben Muster") == "Anna & Ben"
    assert mail.vorname("Musik GmbH") == "Musik GmbH" and mail.vorname("Hotel Seeblick") == "Hotel Seeblick"


def test_entwurf_mit_whatsapp_text(client):
    rid = neue_rechnung(client)
    e = client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()
    assert e["wa_text"].startswith("Hallo Anna, hier kommt die Rechnung 037") and "Betreff" not in e["wa_text"]
    assert e["telefon"] == "" and e["wa_nummer"] == ""


def test_whatsapp_vorlage_einstellbar(client):
    rid = neue_rechnung(client)
    assert client.put("/api/einstellungen", json={"wa_text_rechnung": "Moin {vorname}! {nummer} · {betrag}"}).status_code == 200
    assert client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()["wa_text"].startswith("Moin Anna! 037")
    client.put("/api/einstellungen", json={"wa_text_rechnung": "  "})   # leer → Standardtext
    assert client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()["wa_text"].startswith("Hallo Anna")


def test_whatsapp_vermerken_schreibt_fest_und_speichert_nummer(client):
    rid = neue_rechnung(client)
    r = client.post("/api/versand/whatsapp", json={"art": "rechnung", "id": rid, "telefon": "0170 1234567", "telefon_speichern": True})
    assert r.status_code == 200 and r.get_json()["an"] == "WhatsApp +491701234567"
    inv = client.get(f"/api/rechnungen/{rid}").get_json()
    assert inv["festgeschrieben"] and inv["versand"][0]["an"] == "WhatsApp +491701234567"
    e = client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()
    assert e["telefon"] == "0170 1234567" and e["wa_nummer"] == "491701234567"


def test_whatsapp_falsche_nummer(client):
    rid = neue_rechnung(client)
    assert client.post("/api/versand/whatsapp", json={"art": "rechnung", "id": rid, "telefon": "abc"}).status_code == 400
    assert not client.get(f"/api/rechnungen/{rid}").get_json()["festgeschrieben"]
    # ohne Nummer (Kontakt in WhatsApp gewählt) geht es
    assert client.post("/api/versand/whatsapp", json={"art": "rechnung", "id": rid}).get_json()["an"] == "WhatsApp"


def test_nachfrage_per_whatsapp(client):
    aid = client.post("/api/angebote", json={"nummer": "011", "datum": "2026-11-01", "gueltig_bis": "2026-12-01",
                                             "kunde": {"name": "Anna Muster"},
                                             "positionen": [{"beschreibung": "DJ", "lieferdatum": "2027-05-08", "preis": 1200}]}).get_json()["id"]
    e = client.get(f"/api/versand/entwurf?art=nachfrage&id={aid}").get_json()
    assert "Nachfrage zu meinem Angebot 011" in e["wa_text"]
    assert client.post("/api/versand/whatsapp", json={"art": "nachfrage", "id": aid}).status_code == 200
    a = client.get(f"/api/angebote/{aid}").get_json()
    assert a["nachgefragt_am"] and a["nachgefragt_wie"] == "per WhatsApp" and a["versand"] == []
