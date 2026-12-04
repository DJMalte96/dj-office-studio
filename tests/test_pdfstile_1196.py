"""Seit 1.19.6: wählbare PDF-Stile (bisher, klassisch, kräftig, farbig), Akzentfarbe, Logo, Vorschau.
Ausgestellte Belege behalten ihr Aussehen. Alle Daten sind ausgedacht."""
import io

import pytest
from PIL import Image

from conftest import KUNDE, neue_rechnung, pdf_text
import erechnung
import pdf
import pdf_stile

NEU = ("klassisch", "kraeftig", "farbig")


def png(groesse=(300, 120), farbe=(20, 30, 40, 255), fmt="PNG"):
    b = io.BytesIO()
    Image.new("RGBA" if fmt == "PNG" else "RGB", groesse, farbe if fmt == "PNG" else farbe[:3]).save(b, fmt)
    return b.getvalue()


def stil(client, name, akzent=""):
    r = client.put("/api/einstellungen", json={"pdf_stil": name, "pdf_akzent": akzent})
    assert r.status_code == 200, r.get_json()


@pytest.mark.parametrize("name", NEU)
def test_rechnung_angebot_mahnung_in_jedem_stil(client, name):
    stil(client, name)
    inv = neue_rechnung(client, datum="2026-10-01")
    t = pdf_text(client.get(f"/api/rechnungen/{inv}/pdf").data)
    assert "037" in t and "960,00 €" in t and "Anna Muster" in t and "Max Beispiel" in t
    a = client.post("/api/angebote", json={"nummer": "012", "datum": "2026-11-20", "gueltig_bis": "2026-12-20", "kunde": KUNDE,
                                           "positionen": [{"beschreibung": "DJ – Hochzeit", "preis": 500}]}).get_json()
    t = pdf_text(client.get(f"/api/angebote/{a['id']}/pdf").data)
    assert "gültig bis zum 20.12.2026" in t and "500,00 €" in t
    m = client.post(f"/api/rechnungen/{inv}/mahnung").get_json()
    t = pdf_text(client.get(f"/api/mahnungen/{m['id']}/pdf").data)
    assert "Zahlungserinnerung" in t.replace("ZAHLUNGSERINNERUNG", "Zahlungserinnerung") and "960,00 €" in t


@pytest.mark.parametrize("name", NEU)
def test_storno_englisch_umsatzsteuer_und_viele_seiten(name):
    a = {"name": "Max Beispiel", "strasse": "Musterweg 1", "plz_ort": "12345 Musterstadt", "iban": "DE02120300000000202051",
         "kontoinhaber": "Max Beispiel", "girocode": True, "kleinunternehmer": False, "pdf_stil": name}
    storno = pdf_text(pdf.build_invoice_pdf({"nummer": "038", "datum": "2026-11-02", "kunde": KUNDE, "storno_zu": {"nummer": "037", "datum": "2026-11-01"},
                                             "positionen": [{"beschreibung": "DJ", "preis": -960}]}, a))
    assert "storniere" in storno and "−960,00 €" in storno
    en = pdf_text(pdf.build_invoice_pdf({"nummer": "039", "datum": "2026-11-02", "kunde": KUNDE, "sprache": "en", "ust_satz": 19,
                                         "zahlungsbedingung": "Bitte innerhalb von 14 Tagen überweisen.",
                                         "positionen": [{"beschreibung": "DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr", "preis": 1000}]}, a))
    assert "Invoice" in en and "EUR 1,190.00" in en and "VAT" in en and "Wedding" in en
    lang = pdf.build_invoice_pdf({"nummer": "040", "datum": "2026-11-02", "kunde": KUNDE, "zahlungsbedingung": "Bar erhalten.",
                                  "positionen": [{"beschreibung": f"Posten {i} – Beschreibung", "preis": 10} for i in range(40)]}, a)
    t = pdf_text(lang)
    assert "Posten 39" in t and "Seite 1 von" in t and "400,00 €" in t
    assert "Bar erhalten" in t and "VERWENDUNGSZWECK" not in t   # bar bezahlt: keine Kontozeilen in der Zahlungskarte


def test_bisher_bleibt_wie_vorher(client):
    inv = neue_rechnung(client)
    vorher = pdf_text(client.get(f"/api/rechnungen/{inv}/pdf").data)
    stil(client, "bisher")
    assert "Rechnung Nr.: 037" in vorher and vorher == pdf_text(client.get(f"/api/rechnungen/{inv}/pdf").data)


def test_ausgestellte_rechnung_behaelt_ihr_aussehen(client, app_modul):
    inv = neue_rechnung(client)
    assert client.post(f"/api/rechnungen/{inv}/festschreiben").status_code == 204
    stil(client, "farbig", "#123456")
    t = pdf_text(client.get(f"/api/rechnungen/{inv}/pdf").data)
    assert "Rechnung Nr.: 037" in t                  # alter Stil, weil vor dem Wechsel ausgestellt
    neu = neue_rechnung(client, nummer="038")
    assert client.post(f"/api/rechnungen/{neu}/festschreiben").status_code == 204
    stil(client, "bisher")
    b = client.get(f"/api/rechnungen/{neu}").get_json()
    assert b["absender"]["pdf_stil"] == "farbig" and b["absender"]["pdf_akzent"] == "#123456"
    assert "Rechnung Nr.: 038" not in pdf_text(client.get(f"/api/rechnungen/{neu}/pdf").data)
    # Schnappschuss von vor 1.19.6 (ohne pdf_stil) → bisher
    assert app_modul.absender_fuer({"absender": {"name": "X"}})["pdf_stil"] == "bisher"


def test_einstellungen_pruefen(client):
    assert client.put("/api/einstellungen", json={"pdf_stil": "bunt"}).status_code == 400
    assert client.put("/api/einstellungen", json={"pdf_akzent": "rot"}).status_code == 400
    assert client.put("/api/einstellungen", json={"pdf_akzent": "#AbC123", "pdf_logo": "erfunden"}).status_code == 200
    e = client.get("/api/einstellungen").get_json()
    assert e["pdf_akzent"] == "#AbC123" and e["pdf_logo"] == ""


def test_logo_hochladen_pruefen_entfernen(client):
    hoch = lambda d, n="logo.png": client.post("/api/einstellungen/logo", data={"datei": (io.BytesIO(d), n)},  # noqa: E731
                                                content_type="multipart/form-data")
    assert hoch(b"kein Bild").status_code == 400
    gif = io.BytesIO()
    Image.new("RGB", (10, 10)).save(gif, "GIF")
    assert hoch(gif.getvalue(), "a.gif").status_code == 400
    r = hoch(png((3000, 1000)))
    assert r.status_code == 200, r.get_json()
    sha = r.get_json()["pdf_logo"]
    bild = client.get("/api/einstellungen/logo")
    assert bild.status_code == 200 and Image.open(io.BytesIO(bild.data)).size[0] <= 1200
    stil(client, "kraeftig")
    inv = neue_rechnung(client)
    assert client.post(f"/api/rechnungen/{inv}/festschreiben").status_code == 204
    mit = client.get(f"/api/rechnungen/{inv}/pdf").data
    assert b"/Subtype /Image" in mit
    assert client.delete("/api/einstellungen/logo").status_code == 204
    assert client.get("/api/einstellungen/logo").status_code == 404
    assert client.get(f"/api/rechnungen/{inv}/pdf").data.count(b"/Subtype /Image") >= 1   # ausgestellt: Logo bleibt
    assert hoch(png(fmt="JPEG"), "logo.jpg").status_code == 200 and sha


def test_vorschau(client):
    for name in ("bisher", *NEU):
        r = client.get(f"/api/einstellungen/pdf-vorschau?stil={name}&akzent=%23ff0000")
        assert r.status_code == 200 and r.data[:5] == b"%PDF-" and "Laura & Tim Muster" in pdf_text(r.data)
    assert client.get("/api/einstellungen/pdf-vorschau?stil=quatsch").status_code == 400
    assert client.get("/api/einstellungen/pdf-vorschau?stil=farbig&akzent=javascript").status_code == 400


def test_e_rechnung_auch_im_neuen_stil(client):
    client.put("/api/einstellungen", json={"steuernummer": "12/345/67890", "pdf_stil": "klassisch"})
    r = client.post("/api/rechnungen", json={"nummer": "037", "datum": "2026-11-01", "kunde": KUNDE, "erechnung": True,
                                            "zahlungsbedingung": "Bitte innerhalb der nächsten 8 Tage überweisen.",
                                            "positionen": [{"beschreibung": "DJ", "lieferdatum": "2026-10-31", "preis": 700}]})
    daten = client.get(f"/api/rechnungen/{r.get_json()['id']}/pdf").data
    assert dict(erechnung.pdf_anhaenge(daten)).get("factur-x.xml")


def test_helle_farbe_wird_lesbar():
    gelb = pdf_stile.rgb("#ffe94d")
    assert pdf_stile.kontrast(pdf_stile.lesbar(gelb, pdf_stile.WEISS), pdf_stile.WEISS) >= 3
    assert pdf_stile.akzent_von({"pdf_akzent": "kaputt"}, "farbig") == pdf_stile.rgb(pdf_stile.STANDARD_AKZENT["farbig"])


def test_kein_qr_code_auf_alten_und_importierten_rechnungen(client, app_modul):
    """Seit 1.19.6: Importierte Rechnungen und solche von vor dem GiroCode (Absender erst später nachgetragen) bekommen beim
    erneuten Herunterladen keinen QR-Code – sie hatten nie einen."""
    f = app_modul.absender_fuer
    assert f({"erstellt": "2026-12-01 10:00:00", "absender": {"girocode": True, "quelle": "import"}})["girocode"] is False
    assert f({"erstellt": "2026-11-10 10:00:00", "absender": {"girocode": True, "quelle": "nachgetragen"}})["girocode"] is False
    assert f({"erstellt": "2026-11-20 10:00:00", "absender": {"girocode": True, "quelle": "nachgetragen"}})["girocode"] is True
    assert f({"erstellt": "2026-11-10 10:00:00", "absender": {"girocode": True, "quelle": "festgeschrieben"}})["girocode"] is True
    inv = neue_rechnung(client, datum="2026-11-10")
    with app_modul.db.connect() as con:
        con.execute("UPDATE rechnungen SET festgeschrieben = 1, absender_json = NULL, erstellt = '2026-11-10 09:00:00' WHERE id = ?", (inv,))
    app_modul.absender_festhalten()             # wie beim Update auf 1.7.2
    assert "Bequem bezahlen" not in pdf_text(client.get(f"/api/rechnungen/{inv}/pdf").data)
    neu = neue_rechnung(client, nummer="038", datum="2026-11-20")
    assert "Bequem bezahlen" in pdf_text(client.get(f"/api/rechnungen/{neu}/pdf").data)
