"""Seit 1.19.13: Sicherheits- und Logikprüfung – Belege-Ordner, Originale, Sicherungen, Logo, Rückgängig (ausgedachte Daten)."""
import io
import json
import os

import pytest

from test_import_original_1197 import analyse, word_rechnung
from test_sicherheit_1191 import rechnung

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"


# ---------- 1. Belege-Ordner ----------

def _ablage(tmp_path):
    share = tmp_path / "share"
    dateien = ["rechnungen/Rechnung_001.pdf", "paperless/consume/Rechnung_002.pdf",
               "paperless/media/documents/originals/Ausgaben/0000001.pdf", "belege/kassenbon.pdf"]
    for d in dateien:
        (share / d).parent.mkdir(parents=True, exist_ok=True)
        (share / d).write_bytes(PDF + d.encode())
        os.utime(share / d, (1, 1))
    return share, dateien


def test_zu_weiter_ordner_verschiebt_nichts_fremdes(app_modul, tmp_path):
    import db
    import finanzen
    share, dateien = _ablage(tmp_path)
    db.save_settings({"belege_ordner": str(share), "belege_ordner_verschieben": True, "pdf_ordner": str(share / "rechnungen"),
                      "paperless_eingangsordner": str(share / "paperless" / "consume")})
    finanzen.ordner_einlesen(ruhe=0)
    for d in dateien[:3]:
        assert (share / d).exists(), d                       # PDF-Kopien, Paperless-Eingang und -Ablage bleiben liegen
    assert not (share / dateien[3]).exists()                 # der echte Beleg wird eingelesen


@pytest.mark.parametrize("ordner", ["/", "/share", "/media", "~"])
def test_allgemeine_ordner_abgelehnt(ordner):
    import finanzen
    assert "zu allgemein" in finanzen._ordner_zu_weit(os.path.expanduser(ordner), True)


def test_paperless_ablage_nur_lesen(tmp_path):
    import finanzen
    ablage = tmp_path / "media" / "documents" / "originals" / "Ausgaben"
    ablage.mkdir(parents=True)
    assert "Paperless" in finanzen._ordner_zu_weit(str(ablage), True)
    assert finanzen._ordner_zu_weit(str(ablage), False) is None
    assert finanzen._ordner_zu_weit(str(tmp_path / "belege"), True) is None


def test_einstellungen_lehnen_zu_weiten_ordner_ab(client):
    r = client.put("/api/einstellungen", json={"belege_ordner": "/share"})
    assert r.status_code == 400 and "zu allgemein" in r.get_json()["error"]


def test_einlesen_meldet_pdf_ordner(app_modul, tmp_path):
    import db
    import finanzen
    (tmp_path / "pdf").mkdir()
    db.save_settings({"belege_ordner": str(tmp_path / "pdf"), "pdf_ordner": str(tmp_path / "pdf")})
    assert "PDF-Ordner" in finanzen.ordner_einlesen(ruhe=0)["problem"]


def test_sicherung_bringt_keine_ordner_mit(client, tmp_path):
    import db
    db.save_settings({"belege_ordner": "/fremd/belege", "pdf_ordner": "/fremd/pdf", "belege_ordner_verschieben": True,
                      "name": "Aus der Sicherung"})
    sicherung = client.get("/api/backup").data
    with db.connect() as con:   # dieses Gerät: eigene Ordner, PDF-Ordner auf Standard
        con.execute("DELETE FROM einstellungen WHERE schluessel = 'pdf_ordner'")
    db.save_settings({"belege_ordner": str(tmp_path / "belege"), "belege_ordner_verschieben": False})
    r = client.post("/api/backup", data={"datei": (io.BytesIO(sicherung), "s.zip")}, content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    s = db.get_settings()
    assert s["name"] == "Aus der Sicherung"                   # Inhalt kommt aus der Sicherung …
    assert s["belege_ordner"] == str(tmp_path / "belege") and s["belege_ordner_verschieben"] is False   # … Ordner nicht
    assert "pdf_ordner" not in s


# ---------- 2./3. Originale ----------

def test_kein_original_an_rechnungen_der_app(client):
    inv = rechnung(client, "050")
    client.post(f"/api/rechnungen/{inv['id']}/festschreiben")
    import db
    if not db.get_invoice(inv["id"])["festgeschrieben"]:
        db.festschreiben(inv["id"], {"name": "Max Beispiel", "quelle": "festgeschrieben"})
    r = client.post(f"/api/rechnungen/{inv['id']}/original", data={"datei": (io.BytesIO(word_rechnung("050")), "o.pdf")},
                    content_type="multipart/form-data")
    assert r.status_code == 409 and "importierten" in r.get_json()["error"]
    assert client.get(f"/api/rechnungen/{inv['id']}/pdf").data[:5] == b"%PDF-"
    assert db.get_invoice(inv["id"]).get("original_sha") is None


def _importiert(client, datum="12.03.24"):
    d = analyse(client, word_rechnung("061", datum))
    client.post("/api/import/uebernehmen", json={"rechnungen": d["rechnungen"], "bezahlt": True})
    return next(x for x in client.get("/api/rechnungen").get_json() if x["nummer"] == "061")


def test_datum_aus_dem_original_wird_geprueft(client):
    import db
    inv = _importiert(client)
    with db.connect() as con:   # wie aus einer präparierten Sicherung
        con.execute("UPDATE originale SET gelesen_json = ?", (json.dumps({"datum": "<b>x</b>", "nummer": "061", "lieferdaten": []}),))
    r = client.post(f"/api/rechnungen/{inv['id']}/original/datum")
    assert r.status_code == 400
    assert db.get_invoice(inv["id"])["datum"] == "2024-03-12"


def test_einspielen_leert_zwischenspeicher(client):
    import db
    _importiert(client)
    with db.connect() as con:
        con.execute("UPDATE originale SET gelesen_json = '{\"datum\": \"2099-01-01\"}'")
    sicherung = client.get("/api/backup").data
    assert client.post("/api/backup", data={"datei": (io.BytesIO(sicherung), "s.zip")}, content_type="multipart/form-data").status_code == 200
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM originale WHERE gelesen_json IS NOT NULL").fetchone()[0] == 0


def test_vorschau_raeumt_alte_originale_auf(client):
    import db
    db.original_speichern(b"%PDF-1.4 liegen geblieben")
    with db.connect() as con:
        con.execute("UPDATE originale SET erstellt = datetime('now', '-3 days')")
    analyse(client, word_rechnung("070"))
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM originale").fetchone()[0] == 1   # nur die neue Vorschau


# ---------- 4. Logo ----------

def test_kaputtes_logo_pdf_ohne_logo(client):
    import db
    db.save_settings({"pdf_stil": "kraeftig", "pdf_logo": db.logo_speichern(b"<html>kein Bild</html>")})
    r = client.get("/api/einstellungen/pdf-vorschau")
    assert r.status_code == 200 and r.data[:5] == b"%PDF-"


# ---------- 5. Rückgängig ----------

def test_rueckgaengig_nur_bekannte_kategorie(client):
    import db
    a = client.post("/api/ausgaben", json={"belegdatum": "2026-03-03", "lieferant": "Laden", "betrag": "5", "kategorie": "technik", "notiz": "Test"}).get_json()
    aid = a["id"]
    with db.connect() as con:
        con.execute("INSERT INTO belege_nachgelesen (ausgabe_id, alt_json, neu_json, erkannt_vorher) VALUES (?, ?, ?, '{}')",
                    (aid, json.dumps({"kategorie": "<img src=x>", "lieferant": "Alter Laden"}),
                     json.dumps({"kategorie": "technik", "lieferant": "Laden"})))
        nid = con.execute("SELECT MAX(id) FROM belege_nachgelesen").fetchone()[0]
    assert client.post(f"/api/belege/nachgelesen/{nid}/zurueck").status_code == 200
    with db.connect() as con:
        row = con.execute("SELECT kategorie, lieferant FROM ausgaben WHERE id = ?", (aid,)).fetchone()
    assert row["kategorie"] == "technik" and row["lieferant"] == "Alter Laden"


def test_paperless_ablage_mit_stern_nur_lesen_geht_weiter(app_modul, client, tmp_path):
    """Aufbau wie in der Praxis: …/documents/originals/DJ/*/Ausgaben, verschieben aus – wird gelesen, nichts bewegt."""
    import db
    import finanzen
    ablage = tmp_path / "share" / "paperless" / "media" / "documents" / "originals" / "DJ"
    for jahr in ("2025", "2026"):
        (ablage / jahr / "Ausgaben").mkdir(parents=True)
        datei = ablage / jahr / "Ausgaben" / f"beleg_{jahr}.pdf"
        datei.write_bytes(PDF + jahr.encode())
        os.utime(datei, (1, 1))
    muster = str(ablage / "*" / "Ausgaben")
    assert client.put("/api/einstellungen", json={"belege_ordner": muster, "belege_ordner_verschieben": False}).status_code == 200
    db.save_settings({"pdf_ordner": str(tmp_path / "share" / "rechnungen"),
                      "paperless_eingangsordner": str(tmp_path / "share" / "paperless" / "consume")})
    st = finanzen.ordner_einlesen(ruhe=0)
    assert not st.get("problem"), st.get("problem")
    assert (ablage / "2025" / "Ausgaben" / "beleg_2025.pdf").exists() and (ablage / "2026" / "Ausgaben" / "beleg_2026.pdf").exists()
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM ausgaben").fetchone()[0] == 2
