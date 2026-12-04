"""Seit 1.19.11: altes Angebot mit Empfänger nur als Name (ohne Anschrift) und Aufzählung in der Beschreibung (ausgedachte Daten)."""
import io
import os

from fpdf import FPDF

FONTS = os.path.join(os.path.dirname(__file__), "..", "rechnungen", "app", "static", "fonts")


def word_angebot():
    p = FPDF()
    p.add_font("I", "", os.path.join(FONTS, "Inter-Regular.ttf"))
    p.add_page()
    p.set_font("I", size=8)
    p.set_xy(20, 50); p.cell(0, 5, "Max Beispiel | Plattenweg 7 | 12345 Musterstadt")
    p.set_font("I", size=11)
    p.set_xy(20, 58); p.cell(0, 6, "Lena Probe")
    p.set_xy(20, 100); p.cell(100, 8, "Angebot Nr: 077")
    p.set_xy(140, 100); p.cell(50, 8, "Musterstadt, den 30.01.26")
    p.set_xy(20, 115); p.cell(0, 6, "Vielen Dank für die Anfrage. Gerne unterbreite ich folgendes Angebot:")
    p.set_xy(20, 128); p.cell(130, 7, "Beschreibung"); p.cell(40, 7, "Preis")
    zeilen = [("DJ – Tätigkeit Hochzeit – Im Preis inbegriffen:", "720,- Euro"), ("- Abspieltechnik", ""), ("- DJ Tisch", ""),
              ("Zeit (beispielhaft) 18 Uhr bis 2 Uhr", ""), ("An- und Abfahrt", "75,- Euro"), ("Gesamt", "795,- Euro")]
    for i, (a, b) in enumerate(zeilen):
        p.set_xy(20, 135 + i * 7); p.cell(130, 7, a); p.cell(40, 7, b)
    p.set_xy(20, 185); p.cell(0, 6, "Ich würde mich freuen, wenn das Angebot Ihre Zustimmung findet.")
    p.set_xy(20, 200); p.cell(0, 6, "Mit freundlichen Grüßen")
    return bytes(p.output())


def test_angebot_ohne_anschrift_wird_erkannt_und_uebernommen(client):
    original = word_angebot()
    d = client.post("/api/import/analyse", data={"dateien": [(io.BytesIO(original), "angebot.pdf")]},
                    content_type="multipart/form-data").get_json()
    assert not d["fehler"], d["fehler"]
    a = d["angebote"][0]
    assert a["nummer"] == "077" and a["datum"] == "2026-01-30" and a["gesamt"] == 795
    assert a["kunde"]["name"] == "Lena Probe" and a["kunde"]["ort"] == ""
    assert a["positionen"][0]["beschreibung"] == ("DJ – Tätigkeit Hochzeit – Im Preis inbegriffen:\n- Abspieltechnik\n- DJ Tisch\n"
                                                   "Zeit (beispielhaft) 18 Uhr bis 2 Uhr")
    assert "Zustimmung" in a["hinweise"]
    e = client.post("/api/import/uebernehmen", json={"angebote": d["angebote"], "kunden": d["kunden"]}).get_json()
    assert e["angebote"] == 1 and e["kunden"] == 1
    neu = client.get("/api/angebote").get_json()[0]
    assert client.get(f"/api/angebote/{neu['id']}/pdf").data == original


def test_rechnung_mit_anschrift_unveraendert():
    """Gegenprobe: Mit PLZ-Zeile bleibt alles wie bisher; Fließtext ohne Aufzählung bleibt eine Zeile."""
    import importer
    from test_import_original_1197 import word_rechnung
    r = importer.parse_document(importer.pdf_text(word_rechnung("101")))
    assert r["kunde"] == {"name": "Laura Muster", "zusatz": "", "strasse": "Lindenallee 12", "plz": "54321", "ort": "Beispielstadt"}
    assert "\n" not in r["positionen"][0]["beschreibung"]
