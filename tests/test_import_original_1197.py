"""Seit 1.19.7: Importierte Rechnungen und Angebote bleiben das hochgeladene Original-PDF (nur ausgedachte Daten)."""
import io
import os
import zipfile

from fpdf import FPDF

FONTS = os.path.join(os.path.dirname(__file__), "..", "rechnungen", "app", "static", "fonts")


def word_rechnung(nummer="101", datum="25.07.22"):
    """Alte Rechnung wie aus Word: ohne „Gesamt“-Zeile, Bankverbindung in der Fußzeile."""
    p = FPDF()
    p.add_font("I", "", os.path.join(FONTS, "Inter-Regular.ttf"))
    p.add_page()
    p.set_font("I", size=8)
    p.set_xy(20, 50); p.cell(0, 5, "Max Beispiel | Plattenweg 7 | 12345 Musterstadt")
    p.set_font("I", size=12)
    for i, z in enumerate(("Laura Muster", "Lindenallee 12", "54321 Beispielstadt")):
        p.set_xy(20, 58 + i * 6); p.cell(0, 6, z)
    p.set_xy(20, 100); p.cell(100, 8, f"Rechnung Nr.: {nummer}")
    p.set_xy(140, 100); p.cell(50, 8, f"Musterstadt, den {datum}")
    p.set_xy(20, 115); p.cell(0, 6, "Gemäß Ihrem Auftrag stelle ich wie folgt in Rechnung:")
    p.set_xy(20, 128); p.cell(90, 7, "Beschreibung", border=1); p.cell(40, 7, "Lieferdatum", border=1); p.cell(40, 7, "Preis", border=1)
    p.set_xy(20, 135); p.cell(90, 7, "DJ – Tätigkeit und Ausstattung des"); p.cell(40, 7, "23.07.22"); p.cell(40, 7, "1200,- Euro")
    p.set_xy(20, 142); p.cell(90, 7, "Events mit Veranstaltungstechnik")
    p.set_xy(20, 158); p.cell(0, 7, "Bitte den Betrag innerhalb der nächsten 8 Tage auf das unten genannte Konto überweisen.")
    p.set_xy(20, 172); p.cell(0, 7, "Vielen Dank für Ihren Auftrag!")
    p.set_xy(20, 182); p.cell(0, 7, "Mit freundlichen Grüßen")
    p.set_font("I", size=8)
    p.set_xy(20, 270); p.cell(60, 4, "Bankverbindung:"); p.cell(60, 4, "Steuernummer: 12/345/67890")
    p.set_xy(20, 274); p.cell(60, 4, "IBAN: DE02120300000000202051"); p.cell(60, 4, "Gem. §19 UStG nicht umsatzsteuerpflichtig")
    return bytes(p.output())


def analyse(client, daten, name="alt.pdf"):
    return client.post("/api/import/analyse", data={"dateien": [(io.BytesIO(daten), name)]},
                       content_type="multipart/form-data").get_json()


def test_parser_ohne_gesamtzeile_nimmt_keine_fusszeile_in_die_beschreibung(client):
    d = analyse(client, word_rechnung())
    assert not d["fehler"]
    r = d["rechnungen"][0]
    assert r["nummer"] == "101" and r["gesamt"] == 1200
    besch = r["positionen"][0]["beschreibung"]
    assert besch == "DJ – Tätigkeit und Ausstattung des Events mit Veranstaltungstechnik", besch
    assert "Bitte den Betrag" in r["zahlungsbedingung"] and "IBAN" not in r["zahlungsbedingung"]


def test_importierte_rechnung_bleibt_das_original(client, tmp_path):
    original = word_rechnung()
    d = analyse(client, original)
    client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True})
    inv = client.get("/api/rechnungen").get_json()[0]
    assert client.get(f"/api/rechnungen/{inv['id']}/pdf").data == original
    # Paperless bekommt genau das Original
    ordner = tmp_path / "consume"
    ordner.mkdir()
    client.put("/api/einstellungen", json={"paperless_installiert": True, "paperless_eingangsordner": str(ordner)})
    r = client.post("/api/paperless", json={"ids": [inv["id"]]}).get_json()
    assert r["ok"] == [inv["id"]]
    assert [f.read_bytes() for f in ordner.iterdir()] == [original]
    # Download mehrerer Rechnungen (ZIP) ebenfalls
    from conftest import neue_rechnung
    z = client.get(f"/api/rechnungen/download?ids={inv['id']},{neue_rechnung(client, nummer='102')}")
    assert z.mimetype == "application/zip"
    with zipfile.ZipFile(io.BytesIO(z.data)) as zf:
        assert original in [zf.read(n) for n in zf.namelist()]


def test_alter_import_ohne_original_wird_nicht_an_paperless_gesendet_und_laesst_sich_ergaenzen(client, app_modul, tmp_path):
    import db
    original = word_rechnung("103")
    d = analyse(client, original)
    client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True})
    inv = client.get("/api/rechnungen").get_json()[0]
    db.original_setzen("rechnungen", inv["id"], None)       # so wie vor 1.19.7 importiert
    ordner = tmp_path / "consume"
    ordner.mkdir()
    client.put("/api/einstellungen", json={"paperless_installiert": True, "paperless_eingangsordner": str(ordner)})
    r = client.post("/api/paperless", json={"ids": [inv["id"]]}).get_json()
    assert r["ok"] == [] and "Original" in r["fehler"][0]["error"] and not list(ordner.iterdir())
    # dieselbe Datei noch einmal importieren → Original wird ergänzt, nichts doppelt angelegt
    d = analyse(client, original)
    assert d["rechnungen"][0]["nummer_vorhanden"] and d["rechnungen"][0]["original_nachtragen"]
    e = client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True}).get_json()
    assert e["originale"] == 1 and e["rechnungen"] == 0
    assert len(client.get("/api/rechnungen").get_json()) == 1
    assert client.get(f"/api/rechnungen/{inv['id']}/pdf").data == original


def test_neue_rechnungen_nutzen_kein_original(client):
    from conftest import neue_rechnung
    inv_id = neue_rechnung(client, nummer="200")
    d = analyse(client, client.get(f"/api/rechnungen/{inv_id}/pdf").data)
    assert d["rechnungen"][0]["nummer_vorhanden"] and not d["rechnungen"][0]["original_nachtragen"]
    e = client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"]}).get_json()
    assert e["originale"] == 0 and client.get(f"/api/rechnungen/{inv_id}").get_json().get("original_sha") is None


def test_geaendertes_importiertes_angebot_verliert_das_original(client):
    from test_angebote_import import ANGEBOT
    aid = client.post("/api/angebote", json=ANGEBOT).get_json()["id"]
    original = client.get(f"/api/angebote/{aid}/pdf").data
    client.delete(f"/api/angebote/{aid}")
    d = analyse(client, original, "angebot.pdf")
    client.post("/api/import/uebernehmen", json={"angebote": [d["angebote"][0] | {"nummer": "078"}]})   # 001 liegt im Papierkorb
    a = client.get("/api/angebote").get_json()[0]
    assert client.get(f"/api/angebote/{a['id']}/pdf").data == original
    neu = client.get(f"/api/angebote/{a['id']}").get_json()
    neu["positionen"][0]["preis"] = 950
    assert client.put(f"/api/angebote/{a['id']}", json=neu).status_code == 200
    assert client.get(f"/api/angebote/{a['id']}/pdf").data != original
