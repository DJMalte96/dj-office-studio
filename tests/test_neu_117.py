"""Seit 1.17: Belege auf Englisch, Verzugszinsen in der Mahnung, Papierkorb für Angebote und Verträge, Anfahrt-Einstellungen."""
from datetime import date, timedelta

import pytest

from conftest import KUNDE, pdf_text

EMMA = {"name": "Emma Smith", "strasse": "12 High Street", "plz": "SW1A 1AA", "ort": "London"}
POS = [{"beschreibung": "DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr", "lieferdatum": "2026-11-21", "preis": 1200}]


def rechnung(client, nummer="037", datum="2026-11-22", kunde=EMMA, sprache="en", **mehr):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": datum, "kunde": kunde, "positionen": POS, "sprache": sprache,
                                            "zahlungsbedingung": "Bitte innerhalb der nächsten 8 Tage überweisen.", **mehr})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def angebot(client, nummer="012", sprache="de", kunde=KUNDE):
    r = client.post("/api/angebote", json={"nummer": nummer, "datum": "2026-11-22", "gueltig_bis": "2026-12-22", "kunde": kunde,
                                          "positionen": POS, "sprache": sprache, "hinweise": "Verlängerung nach Absprache."})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


# ---------- Englisch ----------

def test_rechnung_auf_englisch(client):
    rid = rechnung(client)
    inv = client.get(f"/api/rechnungen/{rid}").get_json()
    assert inv["sprache"] == "en" and inv["zahlungsbedingung"].startswith("Bitte")     # gespeichert bleibt Deutsch (Frist!)
    r = client.get(f"/api/rechnungen/{rid}/pdf")
    t = pdf_text(r.data)
    for text in ("Invoice No. 037", "Musterstadt, 22 November 2026", "Description", "Date of service", "DJ – Wedding – 17:00 to 2:00",
                 "21 Nov 2026", "EUR 1,200.00", "within 8 days", "Thank you for your business!", "Kind regards",
                 "Bank details:", "VAT exempt under § 19 UStG"):
        assert text in t, text
    assert "Rechnung" not in t and "Gesamt" not in t
    assert "Invoice_037_" in r.headers["Content-Disposition"]
    # Storno bleibt englisch
    s = client.post(f"/api/rechnungen/{rid}/stornieren").get_json()
    assert "Cancellation invoice No." in pdf_text(client.get(f"/api/rechnungen/{s['id']}/pdf").data)


def test_angebot_auf_englisch_und_deutsch_bleibt(client):
    en = angebot(client, sprache="en", kunde=EMMA)
    t = pdf_text(client.get(f"/api/angebote/{en}/pdf").data)
    assert "Quotation No. 012" in t and "This quotation is valid until 22 December 2026." in t and "Verlängerung nach Absprache." in t
    de = angebot(client, nummer="013")
    t = pdf_text(client.get(f"/api/angebote/{de}/pdf").data)
    assert "Angebot Nr.: 013" in t and "1.200,- Euro" in t and "Quotation" not in t
    assert client.get(f"/api/angebote/{de}").get_json()["sprache"] == "de"


def test_mails_auf_englisch(client):
    rid = rechnung(client)
    e = client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()
    assert e["betreff"] == "Invoice 037 dated 22 November 2026"
    assert "invoice 037 for EUR 1,200.00" in e["text"] and "by 30 November 2026" in e["text"] and "Kind regards" in e["text"]
    aid = angebot(client, sprache="en", kunde=EMMA)
    e = client.get(f"/api/versand/entwurf?art=angebot&id={aid}").get_json()
    assert e["betreff"] == "Your quotation 012" and "valid until 22 December 2026" in e["text"]
    m = client.post(f"/api/rechnungen/{rid}/mahnung").get_json()
    e = client.get(f"/api/versand/entwurf?art=mahnung&id={rid}&mahnung_id={m['id']}").get_json()
    assert e["betreff"] == "Payment reminder for invoice 037" and "attached the payment reminder" in e["text"]
    t = pdf_text(client.get(f"/api/mahnungen/{m['id']}/pdf").data)
    assert "Payment reminder" in t and "Amount due" in t and "Please transfer the outstanding amount of EUR 1,200.00" in t


def test_zahlungsbedingung_englisch():
    from pdf import zahlung_en, position_en
    assert zahlung_en("Bar erhalten") == "Paid in cash."
    assert zahlung_en("Bereits bezahlt") == "Already paid – thank you."
    assert zahlung_en("Zahlbar sofort ohne Abzug") == "Zahlbar sofort ohne Abzug"     # unbekannt: bleibt stehen
    assert position_en("DJ – Tätigkeit Firmenfeier – 19:00 Uhr bis 1:00 Uhr") == "DJ – Corporate event – 19:00 to 1:00"
    assert position_en("Anfahrt Eichdorf – 2 × 38 km à 0,50 €") == "Anfahrt Eichdorf – 2 × 38 km à 0,50 €"


# ---------- Verzugszinsen ----------

def _mit_erinnerung(client, frist_vor_tagen, kunde=KUNDE, sprache="de"):
    import db
    heute = date.today()
    rid = rechnung(client, datum=(heute - timedelta(days=60)).isoformat(), kunde=kunde, sprache=sprache)
    m = client.post(f"/api/rechnungen/{rid}/mahnung").get_json()
    with db.connect() as con:
        con.execute("UPDATE mahnungen SET datum = ?, frist = ? WHERE id = ?",
                    ((heute - timedelta(days=frist_vor_tagen + 7)).isoformat(), (heute - timedelta(days=frist_vor_tagen)).isoformat(), m["id"]))
    return rid


def test_zinsen_erst_ab_der_ersten_mahnung(client):
    rid = rechnung(client, sprache="de", kunde=KUNDE)
    r = client.post(f"/api/rechnungen/{rid}/mahnung", json={"zinsen": {"basiszins": "1,27"}})
    assert r.status_code == 400 and "erst ab der 1. Mahnung" in r.get_json()["error"]


def test_zinsen_nicht_waehrend_der_frist(client):
    import db
    rid = rechnung(client, sprache="de", kunde=KUNDE)
    client.post(f"/api/rechnungen/{rid}/mahnung")                          # Frist läuft noch 7 Tage
    r = client.get(f"/api/rechnungen/{rid}/verzugszinsen?basiszins=1,27")
    assert r.status_code == 400 and "läuft noch" in r.get_json()["error"]
    assert len(db.get_invoice(rid)["mahnungen"]) == 1


@pytest.mark.parametrize("unternehmen, satz, pauschale", [(False, 6.27, 0), (True, 10.27, 40)])
def test_zinsen_berechnet_und_im_pdf(client, unternehmen, satz, pauschale):
    rid = _mit_erinnerung(client, frist_vor_tagen=30)                     # Verzug seit 30 Tagen → 30 Zinstage
    v = client.get(f"/api/rechnungen/{rid}/verzugszinsen?basiszins=1,27&unternehmen={int(unternehmen)}").get_json()
    zinsen = round(1200 * satz / 100 * 30 / 365, 2)
    assert v["tage"] == 30 and v["satz"] == satz and v["zinsen"] == zinsen and v["pauschale"] == pauschale
    m = client.post(f"/api/rechnungen/{rid}/mahnung", json={"zinsen": {"basiszins": "1,27", "unternehmen": unternehmen}})
    assert m.status_code == 201, m.get_json()
    t = " ".join(pdf_text(client.get(f"/api/mahnungen/{m.get_json()['id']}/pdf").data).split())   # Umbrüche je nach Schrift
    assert "1. Mahnung" in t and "Verzugszinsen" in t and "für 30 Tage" in t and "Gesamt offen" in t
    gesamt = 1200 + zinsen + pauschale
    assert f"{gesamt:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") in t
    assert ("Verzugspauschale" in t) == unternehmen
    import db
    assert db.get_settings()["basiszins"] == 1.27


def test_negativer_basiszins_und_englisch(client):
    rid = _mit_erinnerung(client, frist_vor_tagen=10, kunde=EMMA, sprache="en")
    m = client.post(f"/api/rechnungen/{rid}/mahnung", json={"zinsen": {"basiszins": "-0,88", "unternehmen": True}}).get_json()
    t = pdf_text(client.get(f"/api/mahnungen/{m['id']}/pdf").data)
    assert "Default interest 8.12 % p.a." in t and "Late payment fee" in t and "Total due" in t
    assert client.put("/api/einstellungen", json={"basiszins": "-0,88"}).status_code == 200
    assert client.post(f"/api/rechnungen/{rid}/mahnung", json={"zinsen": {"basiszins": "99"}}).status_code == 400


# ---------- Papierkorb ----------

def test_angebot_in_den_papierkorb_und_zurueck(client):
    aid = angebot(client)
    assert client.delete(f"/api/angebote/{aid}").status_code == 204
    assert client.get("/api/angebote").get_json() == [] and client.get(f"/api/angebote/{aid}").status_code == 404
    pk = client.get("/api/papierkorb/dokumente").get_json()
    assert [a["nummer"] for a in pk["angebote"]] == ["012"] and pk["angebote"][0]["geloescht_am"]
    neu = client.post("/api/angebote", json={"nummer": "012", "datum": "2026-11-22", "gueltig_bis": "2026-12-22", "kunde": KUNDE, "positionen": POS})
    assert neu.status_code == 400 and "Papierkorb" in neu.get_json()["error"]
    assert client.get("/api/angebote/naechste-nummer").get_json()["nummer"] == "013"
    assert client.delete(f"/api/angebote/{aid}/endgueltig").status_code == 204
    assert client.get("/api/papierkorb/dokumente").get_json()["angebote"] == []
    assert angebot(client, nummer="012")                                               # Nummer wieder frei
    aid = angebot(client, nummer="014")
    client.delete(f"/api/angebote/{aid}")
    assert client.delete(f"/api/angebote/{aid}").status_code == 404                    # schon im Papierkorb
    assert client.post(f"/api/angebote/{aid}/wiederherstellen").status_code == 200
    assert sorted(a["nummer"] for a in client.get("/api/angebote").get_json()) == ["012", "014"]
    assert client.delete(f"/api/angebote/{aid}/endgueltig").status_code == 409         # nicht im Papierkorb


def test_vertrag_in_den_papierkorb(client):
    import db
    v = client.post("/api/vertraege", json={}).get_json()["vertrag"]
    client.put(f"/api/vertraege/{v['id']}", json={"kunde": {"name": "Carla Test"}, "datum": "2027-03-20", "gage": 650})
    assert client.delete(f"/api/vertraege/{v['id']}/endgueltig").status_code == 409     # nicht leer, nicht im Papierkorb
    assert client.delete(f"/api/vertraege/{v['id']}").status_code == 204
    assert client.get("/api/vertraege").get_json() == [] and client.get(f"/api/vertraege/{v['id']}").status_code == 404
    assert [x["nummer"] for x in client.get("/api/papierkorb/dokumente").get_json()["vertraege"]] == ["V001"]
    assert client.post(f"/api/vertraege/{v['id']}/wiederherstellen").status_code == 200
    assert len(client.get("/api/vertraege").get_json()) == 1
    leer = client.post("/api/vertraege", json={}).get_json()["vertrag"]
    assert leer["nummer"] == "V002"
    assert client.delete(f"/api/vertraege/{leer['id']}/endgueltig").status_code == 204   # leer angelegt: gleich weg
    with db.connect() as con:
        con.execute("UPDATE vertraege SET status = 'unterschrieben' WHERE id = ?", (v["id"],))
    assert client.delete(f"/api/vertraege/{v['id']}").status_code == 409
    assert client.post("/api/vertraege", json={}).get_json()["vertrag"]["nummer"] == "V002"


def test_geloeschter_vertrag_bucht_keinen_termin(client):
    import db
    v = client.post("/api/vertraege", json={}).get_json()["vertrag"]
    client.put(f"/api/vertraege/{v['id']}", json={"kunde": {"name": "Carla Test"}, "datum": "2027-03-20", "gage": 650})
    with db.connect() as con:
        con.execute("UPDATE vertraege SET status = 'verschickt' WHERE id = ?", (v["id"],))
    assert client.get("/api/termine/belegt?datum=2027-03-20").get_json()["belegt"]
    client.delete(f"/api/vertraege/{v['id']}")
    assert client.get("/api/termine/belegt?datum=2027-03-20").get_json()["belegt"] == []


# ---------- Anfahrt ----------

def test_anfahrt_einstellungen(client):
    assert client.put("/api/einstellungen", json={"anfahrt_satz": "0,65", "anfahrt_frei_km": 20, "anfahrt_hin_rueck": False}).status_code == 200
    a = client.get("/api/absender").get_json()
    assert a["anfahrt_satz"] == 0.65 and a["anfahrt_frei_km"] == 20 and a["anfahrt_hin_rueck"] is False
    assert client.put("/api/einstellungen", json={"anfahrt_satz": "9"}).status_code == 400
    assert client.put("/api/einstellungen", json={"anfahrt_frei_km": -1}).status_code == 400


# ---------- Teilzahlungen ----------

def _euer_rechnungen(client, jahr):
    e = client.get(f"/api/finanzen/euer?jahr={jahr}").get_json()
    return next(z["betrag"] for z in e["einnahmen_zeilen"] if z["id"] == "rechnungen") if "einnahmen_zeilen" in e else e["einnahmen"]


def test_teilzahlungen_rest_und_abhaken(client):
    rid = rechnung(client, datum="2026-11-14", kunde=KUNDE, sprache="de")
    r = client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "500", "datum": "2026-11-20", "notiz": "Überweisung"})
    assert r.status_code == 201 and r.get_json()["bezahlt"] is False
    inv = r.get_json()["rechnung"]
    assert inv["offen_betrag"] == 700 and inv["festgeschrieben"] and not inv["bezahlt"]
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "800", "datum": "2026-11-21"}).status_code == 400   # mehr als offen
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "0"}).status_code == 400
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "1", "datum": "2099-01-01"}).status_code == 400
    # QR-Code und Mahnung nur über den Rest
    assert client.get(f"/api/rechnungen/{rid}/girocode?info=1").get_json()["betrag"] == 700
    m = client.post(f"/api/rechnungen/{rid}/mahnung").get_json()
    t = pdf_text(client.get(f"/api/mahnungen/{m['id']}/pdf").data)
    assert "abzüglich Teilzahlung vom 20.11.26" in t and "Noch offen" in t and "Betrag von 700,- Euro" in t
    # Rest: abgehakt, Bezahlt-Datum = letzte Zahlung
    r = client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "700", "datum": "2026-11-28"}).get_json()
    assert r["bezahlt"] and r["rechnung"]["bezahlt_am"] == "2026-11-28" and r["rechnung"]["offen_betrag"] == 0
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "1"}).status_code == 400   # schon bezahlt
    # wieder öffnen nur über das Entfernen einer Zahlung
    assert client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": False}).status_code == 400
    zid = r["rechnung"]["teilzahlungen"][-1]["id"]
    inv = client.delete(f"/api/rechnungen/{rid}/zahlungen/{zid}").get_json()
    assert not inv["bezahlt"] and inv["offen_betrag"] == 700 and inv["bezahlt_am"] is None


def test_teilzahlungen_in_der_euer_je_jahr(client):
    rid = rechnung(client, datum="2026-11-14", kunde=KUNDE, sprache="de")
    client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "500", "datum": "2026-11-20"})
    e26 = client.get("/api/finanzen/euer?jahr=2026").get_json()
    assert e26["einnahmen"] == 500 and e26["monate"][10]["einnahmen"] == 500
    # Rest per Häkchen (ohne Teilzahlung): zählt zum Bezahlt-Datum
    client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": True})
    client.put(f"/api/rechnungen/{rid}/bezahlt_am", json={"bezahlt_am": "2027-01-10"})
    assert client.get("/api/finanzen/euer?jahr=2026").get_json()["einnahmen"] == 500
    assert client.get("/api/finanzen/euer?jahr=2027").get_json()["einnahmen"] == 700
    import zipfile, io as _io
    z = zipfile.ZipFile(_io.BytesIO(client.get("/api/finanzen/export?jahr=2026").data)) if client.get("/api/finanzen/export?jahr=2026").status_code == 200 else None
    if z:
        name = next(n for n in z.namelist() if "Einnahmen" in n)
        assert "Teilzahlung" in z.read(name).decode("utf-8-sig")


def test_storno_erstattet_nur_das_gezahlte(client):
    rid = rechnung(client, datum="2026-11-14", kunde=KUNDE, sprache="de")
    client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "300", "datum": "2026-11-20"})
    s = client.post(f"/api/rechnungen/{rid}/stornieren")
    assert s.status_code in (200, 201), s.get_json()
    assert client.get("/api/finanzen/euer?jahr=2026").get_json()["einnahmen"] == 0      # 300 rein, 300 erstattet


def test_teilzahlung_im_abgeschlossenen_jahr(client):
    rid = rechnung(client, datum="2025-11-14", kunde=KUNDE, sprache="de")
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "200", "datum": "2025-12-01"}).status_code == 201
    r = client.post("/api/abschluss/2025", json={"bestaetigt": True})
    assert r.status_code == 201, r.get_json()
    r = client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "100", "datum": "2025-12-20"})
    assert r.status_code == 409 and "abgeschlossen" in r.get_json()["error"]
    zid = client.get(f"/api/rechnungen/{rid}").get_json()["teilzahlungen"][0]["id"]
    assert client.delete(f"/api/rechnungen/{rid}/zahlungen/{zid}").status_code == 409
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"betrag": "1000", "datum": "2026-01-05"}).get_json()["bezahlt"]


# ---------- Nummernformat ----------

def test_nummernformat(client):
    jahr = str(date.today().year)
    rechnung(client, nummer="037", kunde=KUNDE, sprache="de")
    assert client.put("/api/einstellungen", json={"nummer_praefix": "RE-"}).status_code == 200
    assert client.get("/api/rechnungen/naechste-nummer").get_json()["nummer"] == "RE-038"         # zählt weiter
    client.put("/api/einstellungen", json={"nummer_jahr": True})
    assert client.get("/api/rechnungen/naechste-nummer").get_json()["nummer"] == f"RE-{jahr}-038"
    client.put("/api/einstellungen", json={"nummer_jaehrlich": True})
    assert client.get("/api/rechnungen/naechste-nummer").get_json()["nummer"] == f"RE-{jahr}-001"  # neues Jahr: ab 1
    rechnung(client, nummer=f"RE-{jahr}-001", kunde=KUNDE, sprache="de")
    rechnung(client, nummer=f"RE-{int(jahr) - 1}-007", kunde=KUNDE, sprache="de")               # Vorjahr zählt nicht
    assert client.get("/api/rechnungen/naechste-nummer").get_json()["nummer"] == f"RE-{jahr}-002"
    # Stornorechnung bekommt die nächste Nummer im Format
    rid = rechnung(client, nummer=f"RE-{jahr}-002", kunde=KUNDE, sprache="de")
    assert client.post(f"/api/rechnungen/{rid}/stornieren").get_json()["nummer"] == f"RE-{jahr}-003"
    # Angebote getrennt, Präfix wird geprüft (kommt in Dateinamen)
    client.put("/api/einstellungen", json={"angebot_praefix": "AN-"})
    assert client.get("/api/angebote/naechste-nummer").get_json()["nummer"] == "AN-001"
    assert client.put("/api/einstellungen", json={"angebot_praefix": "../x"}).status_code == 400
    assert client.put("/api/einstellungen", json={"angebot_praefix": "VIEL-ZU-LANG-"}).status_code == 400


def test_nummer_mit_jahr_im_dateinamen(client):
    rid = rechnung(client, nummer="RE-2026-001", kunde=KUNDE, sprache="de")
    assert 'filename="Rechnung_RE-2026-001_' in client.get(f"/api/rechnungen/{rid}/pdf").headers["Content-Disposition"]


# ---------- Telefon beim Kunden ----------

def test_telefon_und_email_bleiben_beim_rechnung_schreiben(client):
    kid = client.post("/api/kunden", json=dict(KUNDE, email="anna@example.com", telefon="0151 2345678")).get_json()["id"]
    rechnung(client, kunde=dict(KUNDE, id=kid), sprache="de")                                   # Editor schickt beides nicht mit
    k = next(x for x in client.get("/api/kunden").get_json() if x["id"] == kid)
    assert k["email"] == "anna@example.com" and k["telefon"] == "0151 2345678"
    csv_text = client.get("/api/kunden/export.csv").data.decode("utf-8")
    assert "Telefon" in csv_text.splitlines()[0] and "0151 2345678" in csv_text
    assert "TEL;TYPE=VOICE:0151 2345678" in client.get("/api/kunden/export.vcf").data.decode()
