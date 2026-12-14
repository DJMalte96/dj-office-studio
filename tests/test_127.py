"""Version 1.27: Eigenbeleg, Steuerbescheid, Jahresend-Check, XRechnung mit Leitweg-ID, Rücklage nach der Schätzung."""
import base64
import io
import json
from datetime import date, timedelta

import pytest

import db
from conftest import KUNDE, pdf_text

HEUTE = date.today()
Y = HEUTE.year
LEITWEG = "04011000-1234512345-06"     # Test-Leitweg-ID der KoSIT (gültige Prüfziffer)


def unterschrift():
    from PIL import Image, ImageDraw
    bild = Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    ImageDraw.Draw(bild).line((20, 70, 120, 30, 200, 60, 280, 40), fill=(20, 33, 61, 255), width=4)
    out = io.BytesIO()
    bild.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def ohne_beleg(client, **mehr):
    r = client.post("/api/ausgaben", json={"belegdatum": f"{Y}-03-03", "bezahlt_am": f"{Y}-03-03", "lieferant": "Parkhaus am Markt",
                                           "beschreibung": "Parken beim Auftritt", "betrag": "12,50", "kategorie": "reise",
                                           "notiz": "Automat"} | mehr)
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def bezahlt(client, datum, preis, nummer="090"):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": datum, "kunde": KUNDE, "zahlungsbedingung": "8 Tage",
                                             "fahrt_erfassen": False, "positionen": [{"beschreibung": "DJ", "lieferdatum": datum, "preis": preis}]})
    inv = r.get_json()["id"]
    client.patch(f"/api/rechnungen/{inv}/bezahlt", json={"bezahlt": True})
    assert client.put(f"/api/rechnungen/{inv}/bezahlt_am", json={"bezahlt_am": datum}).status_code == 204
    return inv


# ---------- Eigenbeleg ----------

EB = {"empfaenger": "Parkhaus am Markt", "datum": f"{Y}-03-03", "zweck": "Parken beim Auftritt Hochzeit Beispiel",
      "grund": "Automat gibt keine Quittung aus", "weg": "bar", "ort": "Musterstadt"}


def test_eigenbeleg_wird_als_beleg_angehaengt(client):
    a = ohne_beleg(client)
    r = client.post(f"/api/ausgaben/{a['id']}/eigenbeleg", json=EB | {"unterschrift": unterschrift()})
    assert r.status_code == 200, r.get_json()
    aus = r.get_json()["ausgabe"]
    assert aus["id"] == a["id"] and aus["beleg_datei"] and aus["beleg_name"].startswith(f"Eigenbeleg_{Y}-03-03")
    assert (aus["betrag"], aus["kategorie"], aus["lieferant"]) == (12.5, "reise", "Parkhaus am Markt")   # bleibt, wie es war
    with db.connect() as con:   # keine übrig gebliebene „neue“ Ausgabe
        assert con.execute("SELECT COUNT(*) FROM ausgaben").fetchone()[0] == 1
    text = pdf_text(client.get(f"/api/ausgaben/{a['id']}/beleg").data)
    for teil in ("Eigenbeleg", "Parkhaus am Markt", "12,50 €", "bar bezahlt", "Automat gibt keine Quittung aus",
                 "Parken beim Auftritt Hochzeit Beispiel", "Max Beispiel", "keine Vorsteuer" if False else "Vorsteuer"):
        assert teil in text, teil
    # zweimal geht nicht
    assert client.post(f"/api/ausgaben/{a['id']}/eigenbeleg", json=EB | {"unterschrift": unterschrift()}).status_code == 409


@pytest.mark.parametrize("mehr, fehler", [
    ({"unterschrift": ""}, "unterschreiben"),
    ({"unterschrift": "data:image/png;base64,AAAA"}, "Unterschrift"),
    ({"grund": ""}, "warum"),
    ({"empfaenger": " "}, "an wen"),
    ({"zweck": ""}, "wofür"),
    ({"datum": (HEUTE + timedelta(days=2)).isoformat()}, "Zukunft"),
    ({"datum": "03.03.2026"}, "Datum"),
])
def test_eigenbeleg_pruefungen(client, mehr, fehler):
    a = ohne_beleg(client)
    r = client.post(f"/api/ausgaben/{a['id']}/eigenbeleg", json=EB | {"unterschrift": unterschrift()} | mehr)
    assert r.status_code == 400 and fehler.lower() in r.get_json()["error"].lower(), r.get_json()


def test_eigenbeleg_mit_umsatzsteuer_gibt_hinweis(client):
    client.put("/api/einstellungen", json={"kleinunternehmer": False, "ust_satz": 19})
    a = ohne_beleg(client, ust_satz=19)
    d = client.post(f"/api/ausgaben/{a['id']}/eigenbeleg", json=EB | {"unterschrift": unterschrift()}).get_json()
    assert "keine Vorsteuer" in d["hinweis"]


# ---------- XRechnung mit Leitweg-ID ----------

STADT = {"name": "Stadt Musterstadt – Kulturamt", "strasse": "Rathausplatz 1", "plz": "12345", "ort": "Musterstadt", "leitweg_id": LEITWEG}


@pytest.fixture
def xr_absender(client):
    client.put("/api/einstellungen", json={"steuernummer": "12/345/67890", "telefon": "0170 1234567", "absender_email": "max@example.org"})


def xr_rechnung(client, kunde=STADT, nummer="037"):
    return client.post("/api/rechnungen", json={
        "nummer": nummer, "datum": f"{Y}-11-01", "kunde": kunde, "erechnung": True, "zahlungsbedingung": "Bitte innerhalb von 14 Tagen überweisen.",
        "positionen": [{"beschreibung": "DJ beim Stadtfest", "lieferdatum": f"{Y}-10-31", "preis": 700}]})


def test_leitweg_pruefziffer():
    import zugferd
    assert zugferd.leitweg_id(" 04011000-1234512345-06 ") == LEITWEG
    assert zugferd.leitweg_id("991-33333test-33") == "991-33333TEST-33"
    assert zugferd.leitweg_id("") == ""
    for falsch in ("04011000-1234512345-07", "abc", "0401-"):
        with pytest.raises(ValueError):
            zugferd.leitweg_id(falsch)


def test_xrechnung_fuer_behoerde(client, xr_absender):
    from lxml import etree
    import erechnung
    r = xr_rechnung(client)
    assert r.status_code == 201, r.get_json()
    rid = r.get_json()["id"]
    x = client.get(f"/api/rechnungen/{rid}/xrechnung")
    assert x.status_code == 200 and "XRechnung.xml" in x.headers["Content-Disposition"]
    baum = etree.fromstring(x.data)
    ns = {"ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"}
    assert baum.findtext(".//ram:GuidelineSpecifiedDocumentContextParameter/ram:ID", namespaces=ns).endswith("xrechnung_3.0")
    assert baum.findtext(".//ram:BuyerReference", namespaces=ns) == LEITWEG
    assert baum.findtext(".//ram:DefinedTradeContact/ram:TelephoneUniversalCommunication/ram:CompleteNumber", namespaces=ns) == "0170 1234567"
    assert baum.find(".//ram:BuyerTradeParty/ram:URIUniversalCommunication/ram:URIID", namespaces=ns).get("schemeID") == "0204"
    assert erechnung.lesen(x.data)["brutto"] == 700
    # Leitweg-ID auch im ZUGFeRD-PDF, und beim Kunden gespeichert
    anh = dict(erechnung.pdf_anhaenge(client.get(f"/api/rechnungen/{rid}/pdf").data))
    assert LEITWEG.encode() in anh["factur-x.xml"] and b"xrechnung" not in anh["factur-x.xml"]
    k = [k for k in client.get("/api/kunden").get_json() if k["name"] == STADT["name"]][0]
    assert k["leitweg_id"] == LEITWEG
    # beim Versand hängt die XRechnung zusätzlich an
    v = client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()
    assert any(n.endswith("_XRechnung.xml") for n in v["anhaenge"]), v["anhaenge"]


def test_xrechnung_pflichtangaben(client):
    client.put("/api/einstellungen", json={"steuernummer": "12/345/67890"})
    r = xr_rechnung(client)
    assert r.status_code == 400 and "Telefonnummer" in r.get_json()["error"] and "E-Mail" in r.get_json()["error"]
    r = xr_rechnung(client, kunde=STADT | {"leitweg_id": "04011000-1234512345-07"})
    assert r.status_code == 400 and "Prüfziffer" in r.get_json()["error"]


def test_ohne_leitweg_keine_xrechnung(client, xr_absender):
    rid = xr_rechnung(client, kunde=STADT | {"leitweg_id": ""}).get_json()["id"]
    assert client.get(f"/api/rechnungen/{rid}/xrechnung").status_code == 400


def test_angebot_loescht_leitweg_nicht(client, xr_absender):
    xr_rechnung(client)
    k = [k for k in client.get("/api/kunden").get_json() if k["name"] == STADT["name"]][0]
    client.post("/api/angebote", json={"nummer": "A-1", "datum": f"{Y}-11-02", "kunde": {x: STADT[x] for x in ("name", "strasse", "plz", "ort")} | {"id": k["id"]},
                                       "positionen": [{"beschreibung": "DJ", "lieferdatum": f"{Y}-12-01", "preis": 500}]})
    k = [k for k in client.get("/api/kunden").get_json() if k["name"] == STADT["name"]][0]
    assert k["leitweg_id"] == LEITWEG


def test_stammdaten_pruefen_leitweg(client):
    r = client.post("/api/kunden", json={"name": "Gemeinde X", "leitweg_id": "falsch"})
    assert r.status_code == 400 and "Leitweg-ID" in r.get_json()["error"]
    assert client.post("/api/kunden", json={"name": "Gemeinde X", "leitweg_id": "991-33333test-33"}).status_code == 201


# ---------- Rücklage nach der Schätzung ----------

def test_ruecklage_nach_schaetzung(client):
    import steuerschaetzung as s
    bezahlt(client, f"{Y}-01-15", 30000)
    db.save_settings({"steuer_schaetzung": {"andere": 0, "abzuege": 0, "kist": 0}})
    d = s.schaetzen(Y, date(Y, 12, 31))
    r = s.ruecklage(Y, date(Y, 12, 31))
    # Steuer auf den bisherigen Gewinn: Jahressteuer × Anteil des bisherigen am hochgerechneten Gewinn
    assert r["art"] == "schaetzung" and r["soll"] == round(d["summe"] * min(1, d["gewinn_bisher"] / d["gewinn_jahr"]), 2)
    assert 0 < r["soll"] <= d["summe"] and r["vorauszahlungen"] == 0
    assert r["offen"] >= r["soll"] and r["offen"] - r["soll"] < 10   # auf 10 € aufgerundet
    # Vorauszahlungen und schon Zurückgelegtes zählen ab
    db.save_settings({"steuer_est_vz": True, "steuer_est_betrag": 500})
    r2 = s.ruecklage(Y, date(Y, 12, 31))
    assert r2["vorauszahlungen"] == 2000 and r2["offen"] == s._aufrunden(r2["soll"] - 2000)
    # fester Anteil wie bisher
    db.save_settings({"ruecklage_art": "prozent", "ruecklage_prozent": 25})
    assert s.ruecklage(Y, date(Y, 12, 31))["soll"] == 7500


def test_ruecklage_buchen_und_erinnern(client):
    import meldungen
    import steuerschaetzung as s
    bezahlt(client, f"{Y}-01-15", 30000)
    r = client.get("/api/ruecklage").get_json()
    assert r["offen"] > 0 and not r["monat_erledigt"]
    punkte = [p for p in meldungen.anstehend() if p["art"] == "ruecklage"]
    assert len(punkte) == 1 and "diesen Monat" in punkte[0]["text"]
    neu = client.post("/api/ruecklage", json={"betrag": "1.000"}).get_json()
    assert neu["zurueckgelegt"] == 1000 and neu["monat_erledigt"] and neu["offen"] == s._aufrunden(r["soll"] - 1000)
    assert not [p for p in meldungen.anstehend() if p["art"] == "ruecklage"]
    assert client.post("/api/ruecklage", json={"gesamt": "250"}).get_json()["zurueckgelegt"] == 250
    assert client.post("/api/ruecklage", json={"betrag": "0"}).status_code == 400
    assert client.post("/api/ruecklage", json={"betrag": "abc"}).status_code == 400


def test_ruecklage_art_einstellen(client):
    assert client.put("/api/einstellungen", json={"ruecklage_art": "quatsch"}).status_code == 400
    assert client.put("/api/einstellungen", json={"ruecklage_art": "prozent"}).status_code in (200, 204)
    assert client.get("/api/einstellungen").get_json()["ruecklage_art"] == "prozent"


# ---------- Jahresend-Check ----------

def test_jahresende(client):
    import meldungen
    import steuerschaetzung as s
    assert not s.jahresende_hinweisen(date(Y, 11, 15))                     # ohne Gewinn kein Hinweis
    assert not [p for p in meldungen.anstehend(date(Y, 11, 1)) if p["art"] == "jahresende"]
    bezahlt(client, f"{Y}-01-15", 30000)
    assert s.jahresende_hinweisen(date(Y, 11, 15)) and not s.jahresende_hinweisen(date(Y, 10, 31))
    client.post("/api/rechnungen", json={"nummer": "091", "datum": f"{Y}-11-20", "kunde": KUNDE, "zahlungsbedingung": "8 Tage",
                                         "positionen": [{"beschreibung": "DJ", "lieferdatum": f"{Y}-11-20", "preis": 800}]})
    j = s.jahresende(Y, date(Y, 11, 15))
    assert j["zeigen"] and j["je_100"] > 0 and j["offen"] == {"anzahl": 1, "summe": 800, "steuer": round(j["je_100"] * 8)}
    assert j["gwg"]["grenze"] == 800 and j["gwg"]["mit_ust"] is True and j["gwg"]["ersparnis"] == round(j["je_100"] * 8)
    assert not s.jahresende(Y, date(Y, 10, 31))["zeigen"]
    assert [p["schluessel"] for p in meldungen.anstehend(date(Y, 11, 1)) if p["art"] == "jahresende"] == [f"jahresende|{Y}"]
    assert not [p for p in meldungen.anstehend(date(Y, 10, 31)) if p["art"] == "jahresende"]
    assert client.get(f"/api/jahresende?jahr={Y}").status_code == 200


def test_grenzsteuer_passt_zum_tarif():
    import steuerschaetzung as s
    d = {"einstellungen": {"zusammen": False, "kist": 0}, "zve": 50000}
    assert s.grenzsteuer(d, 2026) == s.est(50100, 2026) - s.est(50000, 2026)


# ---------- Steuerbescheid ----------

BESCHEID_TEXT = f"""Finanzamt Musterstadt                                   Datum 12.05.{Y}
Bescheid für {Y - 1} über Einkommensteuer, Solidaritätszuschlag und Kirchensteuer
Einkünfte aus Gewerbebetrieb  12.345
Festsetzung                    Einkommensteuer  Solidaritätszuschlag  Kirchensteuer
Festgesetzt werden             4.123            0,00                  329,84
Abrechnung
Nachzahlung  1.045,44 €   Bitte zahlen Sie spätestens bis 15.06.{Y}
Vorauszahlungen ab {Y}
Vierteljahresbeträge  1.031  0,00  82,48
"""


def test_bescheid_lesen():
    import steuerbescheid as b
    w = b.lesen(BESCHEID_TEXT)
    assert w == {"jahr": Y - 1, "datum": f"{Y}-05-12", "gewinn": 12345, "est": 4123, "soli": 0, "kist": 329.84,
                 "nachzahlung": 1045.44, "zahlen_bis": f"{Y}-06-15", "vz_est": 1031, "vz_soli": 0, "vz_kist": 82.48}
    assert b.lesen("Erstattung 220,00 €")["nachzahlung"] == -220
    assert b.lesen("") == {}


@pytest.mark.parametrize("datum, bis", [
    ("2026-05-12", "2026-06-16"),   # Bekanntgabe 16.05., Frist 16.06. (Dienstag)
    ("2026-01-27", "2026-03-02"),   # Bekanntgabe 31.01. → 28.02. ist Samstag → Montag 02.03.
    ("2024-05-13", "2024-06-17"),   # vor 2025: dritter Tag (16.05.) → 16.06. ist Sonntag → 17.06.
])
def test_einspruchsfrist(datum, bis):
    import steuerbescheid as b
    assert b.einspruch_bis(date.fromisoformat(datum)).isoformat() == bis


def test_bescheid_erfassen_und_vorauszahlungen(client):
    import steuerfristen
    bezahlt(client, f"{Y - 1}-06-01", 12000)
    pdf_datei = (io.BytesIO(b"%PDF-1.4\n%%EOF"), "Bescheid.pdf")
    r = client.post("/api/steuerbescheide", data={"jahr": str(Y - 1), "datum": f"{Y}-05-12", "est": "4.123", "kist": "329,84",
                                                  "gewinn": "12.345", "nachzahlung": "1.045,44", "zahlen_bis": f"{Y}-06-15",
                                                  "vz_est": "1031", "vz_kist": "82,48", "vz_uebernehmen": "1", "datei": pdf_datei},
                    content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()
    x = r.get_json()
    assert x["vz_uebernommen"] and x["unterlage_id"] and x["einspruch_bis"]
    assert x["vergleich"]["gewinn_app"] == 12000 and x["vergleich"]["gewinn_diff"] == 345
    e = steuerfristen.einstellungen()
    assert e["est"] and (e["est_betrag"], e["kist_betrag"], e["soli_betrag"]) == (1031, 82.48, None)
    u = client.get("/api/unterlagen").get_json()["unterlagen"]
    assert [(z["titel"], z["bereich"]) for z in u] == [(f"Einkommensteuerbescheid {Y - 1}", "finanzamt")]
    # Stand ändern: passt / bezahlt
    assert client.put(f"/api/steuerbescheide/{x['id']}", json={"einspruch": "passt", "nachzahlung_bezahlt": True}).get_json()["einspruch"] == "passt"
    assert client.put(f"/api/steuerbescheide/{x['id']}", json={"einspruch": "egal"}).status_code == 400
    assert client.delete(f"/api/steuerbescheide/{x['id']}").status_code == 204
    assert client.get("/api/unterlagen").get_json()["unterlagen"]   # die Datei bleibt


@pytest.mark.parametrize("mehr, fehler", [
    ({"jahr": str(Y + 1)}, "Zukunft"),
    ({"datum": ""}, "Datum des Bescheids"),
    ({"datum": f"{Y - 1}-03-01"}, "passt nicht"),
    ({"est": "viel"}, "Zahl"),
    ({"est": "-5"}, "ab 0"),
])
def test_bescheid_pruefungen(client, mehr, fehler):
    r = client.post("/api/steuerbescheide", json={"jahr": str(Y - 1), "datum": f"{Y}-05-12"} | mehr)
    assert r.status_code == 400 and fehler in r.get_json()["error"], r.get_json()


def test_bescheid_erinnerungen(client):
    import meldungen
    import steuerbescheid as b
    datum = HEUTE - timedelta(days=25)
    r = client.post("/api/steuerbescheide", json={"jahr": str(datum.year - 1), "datum": datum.isoformat(), "est": "4000",
                                                  "nachzahlung": "500", "zahlen_bis": (HEUTE + timedelta(days=3)).isoformat()})
    bid = r.get_json()["id"]
    arten = {x["art"] for x in b.erinnerungen(HEUTE)}
    assert arten == {"einspruch", "zahlen"}
    assert {p["schluessel"] for p in meldungen.anstehend() if p["art"] == "bescheid"} == {f"bescheid|{bid}|einspruch", f"bescheid|{bid}|zahlen"}
    client.put(f"/api/steuerbescheide/{bid}", json={"einspruch": "passt", "nachzahlung_bezahlt": True})
    assert b.erinnerungen(HEUTE) == []


def test_bescheid_lesen_api(client):
    r = client.post("/api/steuerbescheide/lesen", data={"datei": (io.BytesIO(b"kein pdf"), "x.pdf")}, content_type="multipart/form-data")
    assert r.status_code == 400


# ---------- 1.27.1: jede Datei mit Versionskennung ----------

def test_alle_skripte_mit_versionskennung(client):
    """Neue Skripte (z. B. preisliste.js seit 1.24) bekamen kein ?v= – der Browser nutzte nach dem Update die alte Fassung."""
    import re
    html = client.get("/").get_data(as_text=True)
    dateien = re.findall(r'(?:src|href)="static/([\w.-]+\.(?:js|css))([^"]*)"', html)
    assert len(dateien) >= 30
    assert [n for n, q in dateien if not re.fullmatch(r"\?v=[0-9a-f]{10}", q)] == []
    assert "preisliste.js" in {n for n, _ in dateien}


# ---------- 1.27.1: Pauschal ohne Stunden ----------

@pytest.mark.parametrize("alt, art, stunden, weitere", [
    ({"art": "pauschal", "preis": 350, "stunden": None, "weitere": None}, "fest", 0, None),       # Kofferjob ohne Stunden
    ({"art": "pauschal", "preis": 350, "stunden": 7, "weitere": None}, "fest", 0, None),          # Stunden ohne Preis: egal wie lange
    ({"art": "pauschal", "preis": 350, "stunden": 5, "weitere": 60}, "grund", 5, 60),            # rechnet wie bisher
])
def test_alte_pauschale_wird_umgestellt(client, alt, art, stunden, weitere):
    import preisliste
    vorher = {h: 350 + max(h - (alt["stunden"] or 0), 0) * (alt["weitere"] or 0) if alt["stunden"] else 350 for h in (3, 5, 8)}
    db_daten = json.dumps({"leistungen": [alt | {"name": "Kofferjob"}]})
    with db.connect() as con:
        con.execute("INSERT INTO preislisten (jahr, daten) VALUES (?, ?)", (Y, db_daten))
    l = preisliste.alle()[Y]["leistungen"][0]
    assert (l["art"], l["stunden"], l["weitere"]) == (art, stunden, weitere)
    assert {h: preisliste.preis_fuer(l, h) for h in (3, 5, 8)} == vorher                         # Preise bleiben gleich
    assert preisliste._leistung(alt | {"name": "K"}, True)["art"] == art


# ---------- 1.27.3: Steuerbescheid aus den Unterlagen ----------

def _text_pdf(text):
    from fpdf import FPDF
    p = FPDF()
    p.add_page()
    p.set_font("Helvetica", size=10)
    for zeile in text.replace("€", "EUR").splitlines():
        p.cell(0, 6, zeile, new_x="LMARGIN", new_y="NEXT")
    return bytes(p.output())


def _ablegen(client, inhalt, name, titel=""):
    return client.post("/api/unterlagen", data={"datei": (io.BytesIO(inhalt), name), "titel": titel, "bereich": "sonstiges"},
                       content_type="multipart/form-data")


def test_unterlage_als_bescheid_erkannt(client):
    import steuerbescheid as b
    assert b.ist_bescheid(BESCHEID_TEXT) and not b.ist_bescheid("Finanzamt Musterstadt – Ihre Steuernummer lautet 12/345/67890")
    r = _ablegen(client, _text_pdf(BESCHEID_TEXT), "scan_0815.pdf")          # am Inhalt erkannt
    assert r.status_code == 201 and r.get_json()["steuerbescheid"] is True
    r = _ablegen(client, _text_pdf("Rechnung Musikhaus\nKabel 12,90 EUR"), "rechnung.pdf")
    assert r.get_json()["steuerbescheid"] is False
    jpg = b"\xff\xd8\xff\xe0" + b"0" * 64                                        # Foto: nur am Namen
    assert _ablegen(client, jpg, "Steuerbescheid 2025.jpg").get_json()["steuerbescheid"] is True
    assert _ablegen(client, jpg, "foto.jpg", "ESt-Bescheid 2025").get_json()["steuerbescheid"] is True
    assert _ablegen(client, jpg, "urlaub.jpg").get_json()["steuerbescheid"] is False


def test_bescheid_aus_unterlage_verknuepft_ohne_kopie(client):
    u = _ablegen(client, _text_pdf(BESCHEID_TEXT), "scan_0815.pdf").get_json()
    w = client.post("/api/steuerbescheide/lesen", data={"unterlage_id": str(u["id"])}, content_type="multipart/form-data").get_json()["werte"]
    assert w["jahr"] == Y - 1 and w["est"] == 4123 and w["vz_kist"] == 82.48
    assert client.post("/api/steuerbescheide/lesen", json={"unterlage_id": 9999}).status_code == 404
    r = client.post("/api/steuerbescheide", data={"jahr": str(Y - 1), "datum": f"{Y}-05-12", "est": "4.123", "unterlage_id": str(u["id"])},
                    content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()
    x = r.get_json()
    assert x["unterlage_id"] == u["id"] and x["unterlage"]["datei_name"] == "scan_0815.pdf"
    liste = client.get("/api/unterlagen").get_json()["unterlagen"]
    assert len(liste) == 1 and liste[0]["bescheid_id"] == x["id"]                # keine zweite Datei
    # dieselbe Unterlage nicht für einen zweiten Bescheid, beim Ändern desselben schon
    r = client.post("/api/steuerbescheide", json={"jahr": str(Y - 2), "datum": f"{Y - 1}-05-12", "unterlage_id": u["id"]})
    assert r.status_code == 400 and str(Y - 1) in r.get_json()["error"]
    assert client.put(f"/api/steuerbescheide/{x['id']}", json={"unterlage_id": u["id"], "notiz": "ok"}).status_code == 200
    assert client.post("/api/steuerbescheide", json={"jahr": str(Y - 2), "datum": f"{Y - 1}-05-12", "unterlage_id": 9999}).status_code == 400
    # Unterlage endgültig gelöscht → der Bescheid bleibt, ohne Datei
    assert client.delete(f"/api/unterlagen/{u['id']}").status_code == 204
    assert client.delete(f"/api/unterlagen/{u['id']}?endgueltig=1").status_code == 204
    b = next(z for z in client.get("/api/steuerbescheide").get_json()["liste"] if z["id"] == x["id"])
    assert b["unterlage_id"] is None and b["unterlage"] is None


def test_unterlage_heic_vorschau(client, monkeypatch):
    import dateilesen
    monkeypatch.setattr(dateilesen, "als_jpeg", lambda daten: b"\xff\xd8JPEG")
    heic = b"\x00\x00\x00\x18ftypheic" + b"0" * 64
    u = _ablegen(client, heic, "bescheid.heic")
    assert u.status_code == 201, u.get_json()
    r = client.get(f"/api/unterlagen/{u.get_json()['id']}/datei?vorschau=1")
    assert r.status_code == 200 and r.mimetype == "image/jpeg" and r.data == b"\xff\xd8JPEG"


def test_bescheid_datum_deutsch(client):
    """Die Datumsfelder der App zeigen TT.MM.JJJJ – auch so geschickt wird es verstanden (1.27.0: Speichern schlug fehl)."""
    r = client.post("/api/steuerbescheide", data={"jahr": str(Y - 1), "datum": f"12.05.{Y}", "zahlen_bis": f"15.06.{Y}"},
                    content_type="multipart/form-data")
    assert r.status_code == 201, r.get_json()
    assert (r.get_json()["datum"], r.get_json()["zahlen_bis"]) == (f"{Y}-05-12", f"{Y}-06-15")
    assert client.post("/api/steuerbescheide", json={"jahr": str(Y - 1), "datum": "31.02.2026"}).status_code == 400


# So sieht ein gescannter Bescheid nach der Texterkennung aus (erfundene Zahlen): Punkte-Zeilen mit
# Lesefehlern, „Werden“ groß, verlesene Jahreszahl in der ersten Überschrift, Verlust in der Folgezeile,
# Erstattung nur als „Guthaben von … wird erstattet“.
BESCHEID_GESCANNT = f"""Finanzamt Musterstadt
Bescheid für {Y - 1}{str(Y - 1)[-2:]}
Einkommensteuer, Solidaritätszuschlag und
Kirchensteuer vom 03.11.{Y}
Einkommen- Solidaritäts-| Kirchenst.
€ € €
Festgesetzt Werden. 0.0... 0 20er 7.210,00 0,00 648,90
ab Steuerabzug vom-Lohn.. : was. u. ee de esse 8.100,00 0,00 729,00
verbleibende Steuer: ......... u. cn... een -890,00 0,00 -80,10
Abrechnung (Stichtag 20.10.{Y})
mithin sind zu viel entrichtet.................ccuceeeen 890,00 0,00 80,10
Das Guthaben von 970,10 € wird erstattet auf das Konto mit der
Berechnung des zu versteuernden Einkommens
Einkünfte aus Gewerbebetrieb
als Einzelunternehmer - -1.234
Einkünfte -1.234 -1.234
Bescheid für {Y - 1} über Einkommensteuer,
Kirchensteuer vom 03.11.{Y}
Bescheid für {Y - 1} über Einkommensteuer, Solidaritätszuschlag und
"""


def test_bescheid_gescannt_lesen():
    import steuerbescheid as b
    assert b.lesen(BESCHEID_GESCANNT) == {"jahr": Y - 1, "datum": f"{Y}-11-03", "est": 7210, "soli": 0,
                                         "kist": 648.9, "gewinn": -1234, "nachzahlung": -970.1}
    # ohne Satz mit dem Guthaben: Summe der Zeile „zu viel entrichtet“ bzw. „noch zu entrichten“
    ohne = BESCHEID_GESCANNT.replace("Das Guthaben von 970,10 € wird erstattet auf das Konto mit der\n", "")
    assert b.lesen(ohne)["nachzahlung"] == -970.1
    nach = ohne.replace("zu viel entrichtet", "noch zu entrichten")
    assert b.lesen(nach)["nachzahlung"] == 970.1


# Bescheid mit Nachzahlung, Verrechnung und Vorauszahlungs-Tabelle, so wie ihn der Layout-Modus aus
# einem Scan mit Textebene liefert (erfundene Zahlen, Lesefehler wie im Original).
BESCHEID_VZ = f"""Nachtigallenweg 1                      Bescheid für 20£{str(Y - 2)[-1]}%{str(Y - 2)[-1]}
Festgesstzt. werden.     2...      0.0  00  0000.00          9.100,00          0,00        819,00
ab: Steuerabzug vomsLohn.... 0...                            8.800,00          0,00        792,00
verbleibende Steuer. ne                                        300,00          -1,10        27,00
Abrechnung IStichtag 02.12.{Y - 1})
mithin sind zu wenig entrichtet.........................       300,00                       27,00
mithin sind zu viel entrichtet..........................                         1,10
Anrechnung von Guthaben.................................         1,10
nooh: zu: zahlen... 2...  ur...   ne             re            298,90          0,00         27,00
Bitte zahlen Sie
spätestens am 15.01.{Y}..................................      298,90                       27,00
Den Gesamtbetrag von 325,90 € zahlen Sie bitte bis zum
Bescheid für {Y - 2} über Einkommensteuer, Solidaritätszuschlag und
Kirchensteuer vom 11.12.{Y - 1}
Vorauszahlunge
 Als  Vorauszahlungen      werden    festgesetzt     und  sind zu entrichten:
         10. März        10. Juni      10. September | 10. Dezember
 Einkommensteuer:
 2026    .  .                 100,00            100,00             100,00            100,00
 2027 und weitere Jahre       120,00            120,00             120,00            120,00
 re
 2026    .                      0,00              0,00               0,00              0,00
 2027 und weitere Jahre         0,00               ‚00                ‚00              0,00
 Kirchensteuer evangelisch:
 2026.      0.0000. 0.0000      9,00              9,00               9,00              9,00
 2027 und weitere Jahre        10,80             10,80              10,80             10,80
Besteuerungsgrundlagen
Einkünfte aus Gewerbebetrieb
 als  Einzelunternehnmer            .  .  . .  ..   2  2  20.2          3.210
Bescheid für {Y - 2} über Einkommensteuer, Solidaritätszuschlag und
"""


def test_bescheid_mit_vorauszahlungen_lesen():
    import steuerbescheid as b
    assert b.lesen(BESCHEID_VZ) == {"jahr": Y - 2, "datum": f"{Y - 1}-12-11", "est": 9100, "soli": 0, "kist": 819,
                                   "gewinn": 3210, "nachzahlung": 325.9, "zahlen_bis": f"{Y}-01-15",
                                   "vz_est": 100, "vz_soli": 0, "vz_kist": 9}
    # ohne den Satz mit dem Gesamtbetrag: „noch zu zahlen“ zählt, nicht „zu viel entrichtet“ davor
    ohne = BESCHEID_VZ.replace("Den Gesamtbetrag von 325,90 € zahlen Sie bitte bis zum\n", "")
    assert b.lesen(ohne)["nachzahlung"] == 325.9
    # Kirchensteuer-Überschrift unleserlich: die Reihenfolge entscheidet
    assert b.lesen(BESCHEID_VZ.replace("Kirchensteuer evangelisch:", "Kirc#ens"))["vz_kist"] == 9


def test_bescheid_pdf_mit_spalten_im_layout_lesen():
    """Textebene in getrennten Blöcken (Beschriftung links, Beträge rechts) – erst der Layout-Modus
    bringt beides in eine Zeile."""
    from fpdf import FPDF
    import steuerbescheid as b
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)
    zeilen = [("Festgesetzt werden ........", "5.000,00   0,00   450,00"),
              ("noch zu zahlen ........", "200,00   0,00   18,00")]
    for i, (links, _) in enumerate(zeilen):
        pdf.text(10, 40 + i * 8, links)
    pdf.text(10, 20, f"Bescheid fuer {Y - 1} ueber Einkommensteuer vom 03.04.{Y}")
    for i, (_, rechts) in enumerate(zeilen):
        pdf.text(120, 40 + i * 8, rechts)
    w = b.lesen(b.text_aus_datei("b.pdf", bytes(pdf.output())))
    assert (w["est"], w["kist"], w["nachzahlung"]) == (5000, 450, 218)


def test_windows_installer_passt_zum_selbstupdate():
    """Seit 1.27.6: Installer für den Benutzer, Daten fasst er nicht an; seit 1.27.7 auch der Weg des Selbst-Updates."""
    import re
    from pathlib import Path
    import selbstupdate
    iss = (Path(__file__).resolve().parents[1] / "desktop" / "installer.iss").read_text(encoding="utf-8")
    assert re.search(r"^AppId=\{\{9765B7FA-271A-423C-9489-CAFCB230B51B\}", iss, re.M)   # darf sich nie ändern
    assert "PrivilegesRequired=lowest" in iss and r"{localappdata}\Programs\DJ Office Studio" in iss
    assert "{autodesktop}" in iss and "{autoprograms}" in iss
    assert "Dokumente" not in iss.split("[Setup]")[1] and "{userdocs}" not in iss    # Daten fasst der Installer nicht an
    # seit 1.27.7: das Selbst-Update installiert die Setup.exe still in den Ordner der laufenden App
    assert "/VERYSILENT" in selbstupdate.SKRIPT_WIN and '/DIR=`"$App`"' in selbstupdate.SKRIPT_WIN
    url = selbstupdate.RELEASE_PREFIX + "desktop-v9.9.9/"
    rel = {"assets": [{"name": "DJ-Office-Studio-9.9.9-Windows-Setup.exe", "browser_download_url": url + "DJ-Office-Studio-9.9.9-Windows-Setup.exe"},
                      {"name": "DJ-Office-Studio-9.9.9-Windows.zip", "browser_download_url": url + "DJ-Office-Studio-9.9.9-Windows.zip"}]}
    assert selbstupdate._asset(rel, selbstupdate.paket_endung("win32"))["name"].endswith("-Windows-Setup.exe")


# ---------- Protokoll herunterladen (seit 1.27.6) ----------

def test_protokoll_mitschrift_mit_uhrzeit_und_drehen(tmp_path):
    import io
    import re
    import threading
    import applog
    pfad = tmp_path / "protokoll.txt"
    konsole = io.StringIO()
    with open(pfad, "a", encoding="utf-8") as f:
        m = applog._Mitschrift(f, konsole, threading.Lock())
        m.write("erste Zeile\nzweite ")
        m.write("Hälfte\n")
        m.flush()
    zeilen = pfad.read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 2 and all(re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ", z) for z in zeilen)
    assert zeilen[1].endswith("zweite Hälfte")
    assert konsole.getvalue() == "erste Zeile\nzweite Hälfte\n"     # Home Assistant: weiter im Add-on-Protokoll
    pfad.write_bytes(b"x" * (applog.MAX_GROESSE + 1))
    applog.drehen(pfad)
    assert not pfad.exists() and (tmp_path / "protokoll.1.txt").stat().st_size == applog.MAX_GROESSE + 1


def test_protokoll_herunterladen(client):
    import os
    from pathlib import Path
    import applog
    o = Path(os.environ["DATA_DIR"])
    (o / "protokoll.1.txt").write_text("2026-01-01 10:00:00 alte Meldung\n", encoding="utf-8")
    (o / "protokoll.txt").write_text("2026-01-02 10:00:00 Mail an max.muster@example.org fehlgeschlagen\n"
                                     "2026-01-02 10:00:01 Konto DE89 3704 0044 0532 0130 00\n"
                                     "Traceback (most recent call last):\n  ValueError: kaputt\n", encoding="utf-8")
    r = client.get("/api/protokoll")
    assert r.status_code == 200 and "attachment" in r.headers["Content-Disposition"]
    assert ".txt" in r.headers["Content-Disposition"]
    t = r.get_data(as_text=True)
    assert t.startswith("DJ Office Studio") and "System:" in t
    assert "alte Meldung" in t and t.index("alte Meldung") < t.index("fehlgeschlagen")
    assert "ValueError: kaputt" in t
    assert "max.muster@example.org" not in t and "‹E-Mail›" in t
    assert "0532 0130" not in t and "DE…3000" in t
    # fremde Webseite darf das Protokoll nicht abrufen
    assert client.get("/api/protokoll", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    (o / "protokoll.txt").unlink()
    (o / "protokoll.1.txt").unlink()
    assert "(Noch keine Einträge.)" in client.get("/api/protokoll").get_data(as_text=True)
    assert applog.unkenntlich("Rechnung 2026-001 vom 01.02.2026") == "Rechnung 2026-001 vom 01.02.2026"


def test_update_paket_pfade_pruefen():
    """Seit 1.27.6 rein am Namen geprüft (Pfade über 260 Zeichen unter Windows) – Ausbrüche bleiben verboten."""
    import selbstupdate
    ok = selbstupdate._sicherer_eintrag
    assert ok("DJ Office Studio/_internal/facturx/" + "x" * 200 + ".xsd")
    for boese in ("../aussen.exe", "DJ Office Studio/../../x", "/etc/passwd", "\\\\server\\x", "C:/Windows/x", "C:x", "a\\..\\..\\b", ""):
        assert not ok(boese), boese


def test_protokoll_laedt_beim_einrichten_nichts_von_der_app(tmp_path):
    """Am Desktop wird das Protokoll eingerichtet, bevor DATA_DIR gesetzt ist – applog darf dabei weder main noch db
    laden (1.27.6 im CI-Kurztest: „Read-only file system: '/data'“)."""
    import subprocess
    import sys
    from pathlib import Path
    app = Path(__file__).resolve().parents[1] / "rechnungen" / "app"
    code = ("import sys, applog; p = applog.einrichten(sys.argv[1], konsole=False); "
            "sys.__stdout__.write(str(sorted(m for m in ('main', 'db') if m in sys.modules)) + '|' + applog._version())")
    r = subprocess.run([sys.executable, "-c", code, str(tmp_path / "protokoll.txt")], cwd=app, capture_output=True, text=True,
                       env={k: v for k, v in __import__("os").environ.items() if k != "DATA_DIR"}, timeout=60)
    assert r.returncode == 0, r.stderr
    geladen, version = r.stdout.split("|")
    assert geladen == "[]" and version and version[0].isdigit()
    assert f"Start: DJ Office Studio {version}" in (tmp_path / "protokoll.txt").read_text(encoding="utf-8")
