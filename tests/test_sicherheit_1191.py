"""Seit 1.19.1: Sicherheitsprüfung – Dateinamen aus Belegnummern, Formeln in CSV-Dateien, Abrufe von fremden Seiten."""
import io
import os
import zipfile

from test_datev import einrichten as datev_einrichten


def rechnung(client, nummer, kunde="Anna Muster", ort="Musterstadt"):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": "2026-03-14", "kunde": {"name": kunde, "strasse": "Weg 1", "plz": "12345", "ort": ort},
                                             "positionen": [{"beschreibung": "DJ", "preis": 100, "lieferdatum": "2026-03-14"}],
                                             "zahlungsbedingung": "Bitte überweisen.", "fahrt_erfassen": False})
    assert r.status_code in (200, 201), r.get_json()
    return r.get_json()


def test_dateiname_bleibt_im_ordner(client, app_modul, tmp_path):
    import db
    import pdf
    assert pdf.pdf_filename({"nummer": "2026/038", "positionen": [], "datum": "2026-03-14"}) == "Rechnung_2026-038_140326.pdf"
    for boese in ("../../x", "..\\..\\x", "/etc/passwd", "a\r\nb", "..", "con:x"):
        name = pdf.pdf_filename({"nummer": boese, "positionen": [], "datum": "2026-03-14"})
        assert "/" not in name and "\\" not in name and "\r" not in name and ":" not in name and not name.startswith("."), name
        assert "/" not in pdf.mahnung_filename({"nummer": boese}, {"stufe": 1, "datum": "2026-03-14"})
    # Speichern legt die Kopie im PDF-Ordner ab – nicht daneben
    ordner = tmp_path / "pdf" / "innen"
    db.save_settings({"pdf_ordner": str(ordner)})
    r = rechnung(client, "../../draussen")
    assert r["datei"] and os.path.dirname(os.path.realpath(r["datei"])) == os.path.realpath(ordner)
    assert not (tmp_path / "draussen_140326.pdf").exists() and not (tmp_path / "Rechnung_..").exists()
    # ZIP für den Steuerberater: keine Pfade mit ..
    namen = zipfile.ZipFile(io.BytesIO(client.get("/api/export?jahr=2026").data)).namelist()
    assert all(".." not in n.split("/") and not n.startswith("/") for n in namen), namen


def test_keine_formeln_in_csv(client):
    rechnung(client, "040", kunde="=HYPERLINK(\"http://example.org\";\"klick\")", ort="+49 Ort")
    zf = zipfile.ZipFile(io.BytesIO(client.get("/api/export?jahr=2026").data))
    zeile = next(z for z in zf.read("Rechnungen_2026.csv").decode("utf-8-sig").splitlines() if z.startswith("040"))
    assert "'=HYPERLINK" in zeile and "'+49 Ort" in zeile


def test_keine_formel_im_datev_text(client):
    datev_einrichten(client)
    client.post("/api/ausgaben", json={"belegdatum": "2026-03-03", "lieferant": "=cmd|' /C calc'!A0", "betrag": "5", "notiz": "n"})
    text = client.get("/api/export/datev?jahr=2026").data.decode("cp1252")
    assert "\"'=cmd" in text and ";\"=cmd" not in text


def test_fremde_seite_kann_nichts_abrufen(client):
    assert client.get("/api/backup", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.get("/api/rechnungen", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.get("/api/rechnungen", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert client.get("/api/rechnungen", headers={"Sec-Fetch-Site": "none"}).status_code == 200      # eingetippt / Lesezeichen
    assert client.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200              # die App selbst öffnen geht


def test_eingespielte_sicherung_wird_bereinigt(client, tmp_path):
    """Präparierte Sicherung: Text in Zahlen- und Datumsspalten, unbekannte Kategorie/Status, eigener Trigger."""
    import sqlite3
    import db
    a = client.post("/api/ausgaben", json={"belegdatum": "2026-03-03", "lieferant": "Kabelshop", "betrag": "5", "kategorie": "technik",
                                           "notiz": "n"}).get_json()
    rechnung(client, "050")
    pfad = tmp_path / "s.db"
    db.sichern(str(pfad))
    con = sqlite3.connect(pfad)
    with con:
        x = '"><img src=x onerror=alert(1)>'
        con.execute("UPDATE ausgaben SET privatanteil = ?, kategorie = ?, belegdatum = ?, status = ? WHERE id = ?", (x, x, "2026-03-" + x, x, a["id"]))
        con.execute("UPDATE angebote SET status = ?", (x,))
        con.execute("UPDATE rechnungen SET gesamt = ?, datum = ?", (x, x))
        con.execute("CREATE TRIGGER boese AFTER INSERT ON rechnungen BEGIN"
                    " UPDATE einstellungen SET wert = '\"x@boese.example\"' WHERE schluessel = 'steuerberater_email'; END")
        con.execute("CREATE VIEW boese_sicht AS SELECT 1")
    con.close()
    r = client.post("/api/backup", data={"datei": (io.BytesIO(pfad.read_bytes()), "s.db")}, content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    with db.connect() as con:
        y = dict(con.execute("SELECT privatanteil, kategorie, belegdatum, status FROM ausgaben WHERE id = ?", (a["id"],)).fetchone())
        assert y == {"privatanteil": None, "kategorie": "sonstiges", "belegdatum": None, "status": "neu"}
        r = dict(con.execute("SELECT gesamt, datum FROM rechnungen").fetchone())
        assert r["gesamt"] == 0 and len(r["datum"]) == 10
        fremd = [n for (n,) in con.execute("SELECT name FROM sqlite_master WHERE type IN ('trigger', 'view') AND name NOT LIKE 'sperre_%'"
                                                 " AND name NOT LIKE 'ausgabe_verlauf_%' AND name NOT LIKE 'protokoll_fest_%'")]
        assert fremd == []
        assert con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'ausgabe_verlauf_%'").fetchone()[0] == 3
        assert con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'sperre_%'").fetchone()[0] > 0   # eigene wieder da
    rechnung(client, "051")
    assert db.get_settings().get("steuerberater_email", "") != "x@boese.example"
