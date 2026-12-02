"""Seit 1.19 (dritte Runde): Suche im Belegtext, Garantie, Kündigungsfrist von Abos, Export per Mail an den Steuerberater."""
import io
import zipfile
from datetime import date, timedelta

from erechnung_muster import mail
from test_datev import einrichten as datev_einrichten, rechnung
from test_mail import EINRICHTUNG, smtp  # noqa: F401  (Fixture)


def hoch(client, text, name="kauf.eml"):
    r = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(mail(text=text, nummer=abs(hash(text)))), name)]},
                    content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    return r.get_json()["neu"][0]


def suche(client, q):
    r = client.get("/api/ausgaben/textsuche", query_string={"q": q})
    assert r.status_code == 200
    return r.get_json()["treffer"]


# ---------- Suche im Belegtext ----------

def test_belegtext_suche(client):
    a = hoch(client, "Musikhaus Beispiel\nKopfhörerkabel 3 m, Seriennummer XZ-4711\nBetrag 24,90 €\n")
    hoch(client, "Kabelshop\nXLR 10 m\nBetrag 9,90 €\n", name="andere.eml")
    assert "beleg_text" not in a and all("beleg_text" not in x for x in client.get("/api/ausgaben").get_json())
    t = suche(client, "xz-4711")
    assert [x["id"] for x in t] == [a["id"]] and "XZ-4711" in t[0]["ausschnitt"]
    assert [x["id"] for x in suche(client, "KOPFHÖRERKABEL seriennummer")] == [a["id"]]     # Groß/klein, Umlaute, mehrere Wörter
    assert suche(client, "kopfhörerkabel xlr") == []                                          # alle Wörter müssen passen
    assert suche(client, "%%%") == [] and suche(client, "x_z") == [] and suche(client, "ab") == []
    # Papierkorb: nicht mehr gefunden
    assert client.delete(f"/api/ausgaben/{a['id']}").status_code in (200, 204)
    assert suche(client, "xz-4711") == []


def test_suchtext_nachholen(client, app_modul, monkeypatch):
    import db
    import finanzen
    monkeypatch.setattr(finanzen, "HINTERGRUND", False)      # gleich hier statt im Hintergrund-Thread
    a = hoch(client, "Lichttechnik Probe\nMovinghead Spot 60 W\nBetrag 199,00 €\n")
    with db.connect() as con:
        con.execute("UPDATE ausgaben SET beleg_text = NULL")
    r = client.get("/api/ausgaben/textsuche?q=movinghead").get_json()
    assert r["wird_gelesen"] == 1
    assert [x["id"] for x in suche(client, "movinghead")] == [a["id"]]                       # im Test sofort nachgeholt
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM ausgaben WHERE beleg_text IS NULL").fetchone()[0] == 0


def test_suchtext_arten(app_modul):
    import belege
    assert "Spot" in belege.suchtext("r.xml", b"<?xml version='1.0'?><Invoice><Note>Movinghead Spot &amp; Co</Note></Invoice>")
    assert belege.suchtext("foto.jpg", b"\xff\xd8\xff\xe0kaputt") == ""
    assert belege.suchtext("kaputt.pdf", b"%PDF-1.4 kaputt") == ""
    assert len(belege.suchtext_kuerzen("x " * 50000)) == belege.MAX_SUCHTEXT


# ---------- Garantie ----------

def ausgabe(client, **mehr):
    r = client.post("/api/ausgaben", json={"belegdatum": "2026-03-03", "lieferant": "Musikhaus", "betrag": "349", "kategorie": "technik",
                                           "beschreibung": "Controller", "notiz": "Bon"} | mehr)
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def test_garantie(client):
    bald = (date.today() + timedelta(days=12)).isoformat()
    a = ausgabe(client, garantie_bis=bald)
    assert a["garantie_bis"] == bald
    b = ausgabe(client, lieferant="Lichtladen", garantie_bis=(date.today() + timedelta(days=400)).isoformat())
    ausgabe(client, lieferant="Alt", garantie_bis=(date.today() - timedelta(days=90)).isoformat())          # zu lange her
    g = client.get("/api/garantien").get_json()
    assert [x["id"] for x in g] == [a["id"], b["id"]] and g[0]["bald"] and not g[1]["bald"] and g[0]["tage"] == 12
    # eigenes Speichern (auch ohne das ganze Formular), prüfen, entfernen
    assert client.put(f"/api/ausgaben/{b['id']}/garantie", json={"garantie_bis": "2026-02-30"}).status_code == 400
    assert client.put(f"/api/ausgaben/{b['id']}/garantie", json={"garantie_bis": "morgen"}).status_code == 400
    assert client.put("/api/ausgaben/99999/garantie", json={"garantie_bis": ""}).status_code == 404
    assert client.put(f"/api/ausgaben/{b['id']}/garantie", json={"garantie_bis": ""}).get_json()["garantie_bis"] is None
    assert [x["id"] for x in client.get("/api/garantien").get_json()] == [a["id"]]
    assert client.post("/api/ausgaben", json={"belegdatum": "2026-03-03", "lieferant": "X", "betrag": "1", "notiz": "n",
                                              "garantie_bis": "bald"}).status_code == 400


def test_garantie_im_abgeschlossenen_jahr(client, app_modul):
    a = ausgabe(client, belegdatum="2025-05-05")
    r = client.post("/api/abschluss/2025", json={"bestaetigt": True})
    assert r.status_code == 201, r.get_json()
    assert client.put(f"/api/ausgaben/{a['id']}", json={"betrag": "1"}).status_code != 200                 # gesperrt …
    r = client.put(f"/api/ausgaben/{a['id']}/garantie", json={"garantie_bis": "2027-05-05"})                # … die Garantie nicht
    assert r.status_code == 200 and r.get_json()["garantie_bis"] == "2027-05-05"


# ---------- Kündigungsfrist ----------

def beginn_vor_einem_jahr(tage):
    """Beginn eines Jahresvertrags, der sich in etwa „tage“ Tagen verlängert."""
    verl = date.today() + timedelta(days=tage)
    return verl.replace(year=verl.year - 1, day=min(verl.day, 28))


def test_kuendigung_rechnen(app_modul):
    import abos
    a = {"beginn": "2025-03-01", "laufzeit_monate": 12, "frist_anzahl": 3, "frist_einheit": "monate", "ende": None, "behalten_bis": None}
    k = abos.kuendigung(a, date(2026, 11, 15))
    assert k == {"verlaengert_am": "2027-03-01", "kuendigen_bis": "2026-11-30", "tage": 15, "erinnern": True}
    assert abos.kuendigung(a, date(2026, 12, 1))["verlaengert_am"] == "2028-03-01"                         # Frist verpasst → nächste Runde
    assert abos.kuendigung(a, date(2026, 9, 1))["erinnern"] is False                                        # noch zu früh
    assert abos.kuendigung(a | {"frist_einheit": "wochen", "frist_anzahl": 2}, date(2027, 1, 1))["kuendigen_bis"] == "2027-02-14"
    assert abos.kuendigung(a | {"frist_einheit": "tage", "frist_anzahl": 0}, date(2027, 2, 28))["kuendigen_bis"] == "2027-02-28"
    assert abos.kuendigung(a | {"behalten_bis": "2027-03-01"}, date(2026, 11, 15))["erinnern"] is False
    assert abos.kuendigung(a | {"ende": "2027-02-28"}, date(2026, 11, 15)) is None
    assert abos.kuendigung(a | {"laufzeit_monate": None}, date(2026, 11, 15)) is None
    assert abos.kuendigung(a | {"beginn": "2026-01-31", "laufzeit_monate": 1, "frist_anzahl": 0}, date(2026, 2, 10))["verlaengert_am"] == "2026-02-28"


def test_kuendigung_api(client):
    beginn = beginn_vor_einem_jahr(20)   # Verlängerung in ~20 Tagen, Frist 1 Woche → bald
    r = client.post("/api/abos", json={"lieferant": "DJ Software Beispiel", "betrag": "99", "rhythmus": "jaehrlich", "kategorie": "musik",
                                       "beginn": beginn.isoformat(), "laufzeit_monate": 12, "frist_anzahl": 1, "frist_einheit": "wochen"})
    assert r.status_code == 201, r.get_json()
    a = r.get_json()
    assert a["kuendigung"] and a["kuendigung"]["erinnern"]
    assert [k["id"] for k in client.get("/api/abos/kuendigungen").get_json()] == [a["id"]]
    assert client.post(f"/api/abos/{a['id']}/kuendigung", json={"wahl": "x"}).status_code == 400
    # behalten: keine Erinnerung mehr; Speichern ohne Änderung der Frist ändert daran nichts
    assert client.post(f"/api/abos/{a['id']}/kuendigung", json={"wahl": "behalten"}).get_json()["kuendigung"]["erinnern"] is False
    client.put(f"/api/abos/{a['id']}", json={"beschreibung": "Pro", "laufzeit_monate": "12", "frist_anzahl": "1", "frist_einheit": "wochen"})
    assert client.get("/api/abos/kuendigungen").get_json() == []
    client.put(f"/api/abos/{a['id']}", json={"frist_anzahl": "2"})                                            # Frist geändert → wieder
    assert len(client.get("/api/abos/kuendigungen").get_json()) == 1
    # gekündigt: Ende am Tag vor der Verlängerung
    verl = a["kuendigung"]["verlaengert_am"]
    x = client.post(f"/api/abos/{a['id']}/kuendigung", json={"wahl": "gekuendigt"}).get_json()
    assert x["ende"] == (date.fromisoformat(verl) - timedelta(days=1)).isoformat() and x["kuendigung"] is None
    assert client.post(f"/api/abos/{a['id']}/kuendigung", json={"wahl": "behalten"}).status_code == 409
    # Eingaben prüfen
    assert client.put(f"/api/abos/{a['id']}", json={"laufzeit_monate": 99}).status_code == 400
    assert client.put(f"/api/abos/{a['id']}", json={"frist_einheit": "jahre"}).status_code == 400


def test_meldungen_kuendigung_und_garantie(client, app_modul):
    import meldungen
    heute = date.today()
    client.post("/api/abos", json={"lieferant": "Musikpool Probe", "betrag": "120", "rhythmus": "jaehrlich", "kategorie": "musik",
                                   "beginn": beginn_vor_einem_jahr(20).isoformat(),
                                   "laufzeit_monate": 12, "frist_anzahl": 1, "frist_einheit": "wochen"})
    ausgabe(client, garantie_bis=(heute + timedelta(days=5)).isoformat())
    arten = {p["art"]: p["text"] for p in meldungen.anstehend()}
    assert arten["kuendigung"].startswith("Abo Musikpool Probe verlängert sich am") and "kündigen bis" in arten["kuendigung"]
    assert arten["garantie"].startswith("Garantie Musikhaus Controller endet am")


# ---------- An den Steuerberater ----------

def test_steuerberater_mail(client, smtp):  # noqa: F811
    assert client.put("/api/einstellungen", json={"steuerberater_email": "kein-mail"}).status_code == 400
    r = client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "export", "betreff": "B", "text": "T"})
    assert r.status_code == 400 and "Mailadresse" in r.get_json()["error"]
    assert client.put("/api/einstellungen", json=EINRICHTUNG | {"steuerberater_email": "kanzlei@example.com", "name": "Max Beispiel"}).status_code == 200
    v = client.get("/api/export/steuerberater?jahr=2026&art=export").get_json()
    assert v["an"] == "kanzlei@example.com" and v["betreff"] == "Unterlagen 2026 – Max Beispiel" and not v["datev_bereit"]
    rechnung(client)
    r = client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "export", "betreff": v["betreff"], "text": v["text"], "kopie": True})
    assert r.status_code == 200, r.get_json()
    msg = smtp.gesendet[-1]["msg"]
    assert msg["To"] == "kanzlei@example.com" and msg["Subject"] == "Unterlagen 2026 – Max Beispiel"
    anh = [t for t in msg.iter_attachments()]
    assert [t.get_filename() for t in anh] == ["Export_2026.zip"] and anh[0].get_content_type() == "application/zip"
    assert "EUeR_2026.csv" in zipfile.ZipFile(io.BytesIO(anh[0].get_payload(decode=True))).namelist()
    # DATEV erst mit Nummern
    r = client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "datev", "betreff": "B", "text": "T"})
    assert r.status_code == 400 and "Beraternummer" in r.get_json()["error"].replace("Berater- und Mandantennummer", "Beraternummer")
    datev_einrichten(client)
    assert client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "datev", "betreff": "B", "text": "T"}).status_code == 200
    assert [t.get_filename() for t in smtp.gesendet[-1]["msg"].iter_attachments()] == ["EXTF_Buchungsstapel_2026.csv"]
    # Verlauf, Eingaben
    verlauf = client.get("/api/export/steuerberater?jahr=2026").get_json()["verlauf"]
    assert [x["art"] for x in verlauf] == ["datev", "export"]
    assert client.post("/api/export/steuerberater", json={"jahr": "26", "art": "export", "betreff": "B", "text": "T"}).status_code == 400
    assert client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "alles", "betreff": "B", "text": "T"}).status_code == 400
    assert client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "export", "betreff": " ", "text": "T"}).status_code == 400


def test_steuerberater_zu_gross(client, smtp, app_modul, monkeypatch):  # noqa: F811
    import main
    client.put("/api/einstellungen", json=EINRICHTUNG | {"steuerberater_email": "kanzlei@example.com"})
    monkeypatch.setattr(main, "MAIL_GRENZE_MB", 0)
    gesendet = len(smtp.gesendet)
    r = client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "export", "betreff": "B", "text": "T"})
    assert r.status_code == 413 and r.get_json()["zu_gross"] and len(smtp.gesendet) == gesendet
    r = client.post("/api/export/steuerberater", json={"jahr": "2026", "art": "export", "betreff": "B", "text": "T", "ohne_belege": True})
    assert r.status_code == 413 and "zu groß" in r.get_json()["error"]          # selbst ohne Belege noch zu groß → klare Meldung


def test_export_ohne_belege(client, app_modul):
    import main
    hoch(client, "Kabelshop\nXLR 10 m\nBetrag 9,90 €\n")
    x = client.get("/api/ausgaben").get_json()[0]
    client.put(f"/api/ausgaben/{x['id']}", json={"uebernehmen": True, "lieferant": "Kabelshop", "betrag": "9,90", "belegdatum": "2026-03-03"})
    jahr = "2026"
    mit = zipfile.ZipFile(io.BytesIO(main.export_zip(jahr))).namelist()
    ohne = zipfile.ZipFile(io.BytesIO(main.export_zip(jahr, mit_belegen=False))).namelist()
    assert any(n.startswith("Belege/") for n in mit) and not any(n.startswith("Belege/") for n in ohne)
    assert f"Ausgaben_{jahr}.csv" in ohne
