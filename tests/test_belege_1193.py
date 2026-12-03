"""Seit 1.19.3: Lieferant, gekaufte Artikel und Kategorie aus dem Beleg – und vorhandene Belege neu auslesen."""
import io
import json

import pytest

import belege
import beleginhalt
import belege_muster as bm


def hoch(client, name, daten):
    e = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(daten), name)]}, content_type="multipart/form-data").get_json()
    assert len(e["neu"]) == 1, e
    return e["neu"][0]


def pruefen(client, aid, **werte):
    r = client.put(f"/api/ausgaben/{aid}", json=werte | {"uebernehmen": True})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


@pytest.mark.parametrize("muster, lieferant, beschreibung, kategorie", [
    ("technik_rechnung", "Klangwerk Beispiel GmbH", "2 × XLR-Kabel 10 m, Mikrofonstativ mit Galgen", "technik"),
    ("ohne_rechtsform", "Lichttechnik Probe", "4 × LED-Par 18x10W RGBW, 4 × DMX-Kabel 3-polig 5 m", "technik"),
    ("teuer", "Beschallung Muster KG", "Aktiver Lautsprecher 15 Zoll 1300 W", "anschaffung"),
    ("telefon", "Funknetz Beispiel GmbH", "Mobilfunk Tarif L, Datenvolumen Zusatzpaket", "telefon"),
])
def test_pdf_rechnungen(muster, lieferant, beschreibung, kategorie):
    v = belege.auswerten("r.pdf", getattr(bm, muster)(), bm.ICH)
    assert (v["lieferant"], v["beschreibung"], v["kategorie"]) == (lieferant, beschreibung, kategorie)


def test_summe_als_spaltenkopf_ist_kein_gesamtbetrag():
    v = belege.auswerten("r.pdf", bm.ohne_rechtsform(), bm.ICH)
    assert v["betrag"] == 386.0


def test_shop_mail_mit_allgemeinem_absender():
    v = belege.auswerten("m.eml", bm.shop_mail(), bm.ICH)
    assert v["lieferant"] == "Kabelhaus Beispiel GmbH & Co. KG"   # passend zur Domain, nicht „Kundenservice“
    assert v["beschreibung"] == "2 × Speakon-Kabel 2x2,5 mm² 10 m, Kabeltrommel 25 m, 3 × Gaffa Tape schwarz 50 m"
    assert v["kategorie"] == "technik" and v["betrag"] == 104.72


def test_mail_im_klartext():
    v = belege.auswerten("m.eml", bm.druck_mail(), bm.ICH)
    assert (v["lieferant"], v["kategorie"]) == ("Druckerei Beispiel", "werbung")
    assert v["beschreibung"].startswith("Flyer DIN A6")


@pytest.mark.parametrize("anzeige, adresse, name", [
    ("Kundenservice", "noreply@mail.kabelhaus-beispiel.example", "Kabelhaus Beispiel"),
    ("Klangwerk Service", "info@klangwerk.example", "Klangwerk"),
    ("Plugin Shop", "billing@example.com", "Plugin Shop"),
    ("Max Muster", "max@gmail.com", "Max Muster"),
    ("Rechnung", "rechnung@web.de", None),
    ("", "rechnung@funknetz-beispiel.co.uk", "Funknetz Beispiel"),
])
def test_mail_absender(anzeige, adresse, name):
    assert beleginhalt.mail_name(anzeige, adresse) == name


def test_weitergeleitete_mail_nimmt_den_haendler():
    from email.message import EmailMessage
    m = EmailMessage()
    m["From"], m["Subject"], m["Date"] = "Max Beispiel <max@beispiel-dj.example>", "WG: Ihre Rechnung", "Fri, 13 Nov 2026 10:00:00 +0100"
    m["Message-ID"] = "<w1@beispiel-dj.example>"
    m.set_content("---------- Weitergeleitete Nachricht ----------")
    m.add_attachment(bm.technik_rechnung(), maintype="application", subtype="pdf", filename="Rechnung.pdf")
    v = belege.auswerten("w.eml", m.as_bytes(), bm.ICH)
    assert v["lieferant"] == "Klangwerk Beispiel GmbH" and v["kategorie"] == "technik"


def test_kassenbons_aus_der_texterkennung():
    t = belege.ocr_vorschlaege(bm.PARKHAUS_OCR, bm.ICH)
    assert (t["lieferant"], t["beschreibung"], t["kategorie"], t["betrag"]) == ("Parkhaus Am Markt", "Parkgebühr", "reise", 6.0)
    t = belege.ocr_vorschlaege(bm.TANK_OCR, bm.ICH)
    assert t["kategorie"] is None and "Kilometerpauschale" in t["hinweis"]
    t = belege.ocr_vorschlaege(bm.TANK_OCR, bm.ICH | {"fahrzeug": "betrieb"})
    assert t["kategorie"] == "fahrzeug" and t["hinweis"] is None


def test_lieferant_nie_bank_oder_kunde():
    zeilen = ["Rechnungsadresse:", "Muster Event GmbH", "Lindenweg 1", "12345 Ort", "Bankverbindung Sparkasse Beispiel AG",
              "Zahlung über PayPal (Europe) S.à r.l. et Cie, S.C.A.", "www.klangwerk.example"]
    assert beleginhalt.lieferanten(zeilen) == ["Klangwerk"]


@pytest.mark.parametrize("a, b, gleich", [
    ("Klangwerk Beispiel GmbH", "KLANGWERK BEISPIEL", True), ("Thomann", "Musikhaus Thomann e.K.", True),
    ("Music", "Music Store", False), ("Deutsche Post AG", "Deutsche Bahn AG", False), ("Apple", "Apple Distribution International Ltd.", True),
])
def test_gleicher_name(a, b, gleich):
    assert beleginhalt.gleicher_name(a, b) is gleich


def test_aufnehmen_kategorie_und_bekannter_name(client):
    a = hoch(client, "r.pdf", bm.technik_rechnung())
    assert (a["lieferant"], a["kategorie"]) == ("Klangwerk Beispiel GmbH", "technik")
    pruefen(client, a["id"], lieferant="Klangwerk", kategorie="sonstiges")      # selbst anders eingeordnet
    import finanzen
    assert finanzen._bekannter_lieferant("KLANGWERK GmbH") == "Klangwerk"
    # gelernt schlägt den Vorschlag aus dem Beleg …
    assert finanzen._kategorie_waehlen("Klangwerk", "technik") == "sonstiges"
    # … außer Technik ↔ Anschaffung und bei Marktplätzen
    pruefen(client, a["id"], kategorie="technik")
    assert finanzen._kategorie_waehlen("Klangwerk", "anschaffung") == "anschaffung"
    assert finanzen._kategorie_waehlen("Amazon", "werbung") == "werbung"


def _alt_machen(aid, **werte):
    """Wie ein Beleg, den eine ältere Version eingelesen hat: alte Vorschläge im Feld und in erkannt_json."""
    import db
    with db.connect() as con:
        e = json.loads(con.execute("SELECT erkannt_json FROM ausgaben WHERE id = ?", (aid,)).fetchone()[0])
        e.update({k: v for k, v in werte.items() if k != "kategorie"})
        e.pop("artikel", None)
        con.execute(f"UPDATE ausgaben SET {', '.join(k + ' = ?' for k in werte)}, erkannt_json = ? WHERE id = ?",
                    [*werte.values(), json.dumps(e), aid])


def test_vorhandene_belege_neu_auslesen(client):
    import finanzen
    a = hoch(client, "a.pdf", bm.technik_rechnung())
    b = hoch(client, "b.pdf", bm.telefon())
    c = hoch(client, "c.eml", bm.druck_mail())
    _alt_machen(a["id"], lieferant="Klangwerk Beispiel GmbH · Tonstraße 5 · 54321 Hallstadt", beschreibung="", kategorie="sonstiges")
    _alt_machen(b["id"], lieferant="Funknetz Beispiel GmbH, Postfach 1000", beschreibung="", kategorie="sonstiges")
    _alt_machen(c["id"], lieferant="Druckerei Beispiel", beschreibung="Auftragsbestätigung 88812", kategorie="sonstiges")
    pruefen(client, b["id"], beschreibung="Handy", kategorie="sonstiges")      # Beschreibung selbst geschrieben
    pruefen(client, c["id"], kategorie="buero")                                # Kategorie selbst gewählt

    assert finanzen.nachlesen() == 3
    x = {i: client.get(f"/api/ausgaben/{i}").get_json() for i in (a["id"], b["id"], c["id"])}
    assert (x[a["id"]]["lieferant"], x[a["id"]]["kategorie"]) == ("Klangwerk Beispiel GmbH", "technik")
    assert x[a["id"]]["beschreibung"].startswith("2 × XLR-Kabel")
    assert (x[b["id"]]["lieferant"], x[b["id"]]["beschreibung"], x[b["id"]]["kategorie"]) == ("Funknetz Beispiel GmbH", "Handy", "telefon")
    assert x[c["id"]]["kategorie"] == "buero" and x[c["id"]]["beschreibung"].startswith("Flyer")

    liste = client.get("/api/belege/nachgelesen").get_json()
    assert len(liste["aenderungen"]) == 3 and not liste["laeuft"]
    z = next(n for n in liste["aenderungen"] if n["ausgabe_id"] == a["id"])
    assert z["alt"]["kategorie_name"] == "Sonstiges" and z["neu"]["kategorie"] == "technik"
    # Rückgängig
    assert client.post(f"/api/belege/nachgelesen/{z['id']}/zurueck").status_code == 200
    y = client.get(f"/api/ausgaben/{a['id']}").get_json()
    assert (y["lieferant"], y["beschreibung"], y["kategorie"]) == ("Klangwerk Beispiel GmbH · Tonstraße 5 · 54321 Hallstadt", "", "sonstiges")
    assert finanzen.nachlesen() == 0            # Zurückgenommenes bleibt so, der Rest ist schon aktuell
    assert client.post("/api/belege/nachgelesen/ok").status_code == 200
    assert client.get("/api/belege/nachgelesen").get_json()["aenderungen"] == []


def test_nachlesen_laesst_abgeschlossene_jahre_und_beträge(client):
    import finanzen
    a = hoch(client, "a.pdf", bm.technik_rechnung("14.11.2025"))
    pruefen(client, a["id"], betrag="80,84")
    _alt_machen(a["id"], lieferant="Alte Zeile", kategorie="sonstiges")
    r = client.post("/api/abschluss/2025", json={"bestaetigt": True})
    assert r.status_code == 201, r.get_json()
    assert finanzen.nachlesen() == 1
    y = client.get(f"/api/ausgaben/{a['id']}").get_json()
    assert (y["lieferant"], y["kategorie"], y["betrag"]) == ("Klangwerk Beispiel GmbH", "sonstiges", 80.84)
