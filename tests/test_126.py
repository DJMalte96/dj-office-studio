"""Version 1.26: Anzahlung vor der Feier, Steuer-Schätzung, Investitionsabzug, Belegfoto-Prüfung, Preisblatt."""
import io
import json
from datetime import date, timedelta

import pytest

import db
from conftest import KUNDE, neue_rechnung, pdf_text

HEUTE = date.today()
Y = HEUTE.year


def bezahlt(client, datum, preis, nummer="090"):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": datum, "kunde": KUNDE, "zahlungsbedingung": "8 Tage",
                                             "fahrt_erfassen": False, "positionen": [{"beschreibung": "DJ", "lieferdatum": datum, "preis": preis}]})
    inv = r.get_json()["id"]
    client.patch(f"/api/rechnungen/{inv}/bezahlt", json={"bezahlt": True})
    assert client.put(f"/api/rechnungen/{inv}/bezahlt_am", json={"bezahlt_am": datum}).status_code == 204


# ---------- Anzahlung vor der Feier ----------

def anzahlung(client, feier, nummer="037", bezahlt=False):
    r = client.post("/api/rechnungen", json={
        "nummer": nummer, "datum": HEUTE.isoformat(), "kunde": KUNDE, "rechnungsart": "anzahlung",
        "zahlungsbedingung": "Bitte innerhalb der nächsten 30 Tage überweisen.", "bezahlt": bezahlt,
        "positionen": [{"beschreibung": "Anzahlung Hochzeit", "lieferdatum": feier.isoformat(), "preis": 300}]})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def test_anzahlung_vor_der_feier(client):
    import meldungen
    bald = anzahlung(client, HEUTE + timedelta(days=10))
    anzahlung(client, HEUTE + timedelta(days=40), "038")              # Feier noch weit weg
    anzahlung(client, HEUTE + timedelta(days=5), "039", bezahlt=True)  # schon bezahlt
    neue_rechnung(client, "040", datum=(HEUTE + timedelta(days=3)).isoformat())   # normale Rechnung zählt nicht
    liste = meldungen.anzahlungen_vor_feier(HEUTE)
    assert [(x["id"], x["tage"]) for x in liste] == [(bald, 10)]
    punkte = [p for p in meldungen.anstehend(HEUTE) if p["art"] == "anzahlung"]
    assert len(punkte) == 1 and "Anzahlung 037 (Anna Muster) noch nicht bezahlt – die Feier ist in 10 Tagen" in punkte[0]["text"]
    # am Tag der Feier noch, danach nicht mehr
    assert meldungen.anzahlungen_vor_feier(HEUTE + timedelta(days=10))[0]["tage"] == 0
    assert meldungen.anzahlungen_vor_feier(HEUTE + timedelta(days=11)) == []


def test_neue_meldungsarten_werden_einmal_dazugeschaltet(client):
    import meldungen
    db.save_settings({"meldung_arten": json.dumps(["ueberfaellig", "sicherung"])})
    meldungen.neue_arten_einschalten()
    a = db.get_settings()
    assert json.loads(a["meldung_arten"]) == ["ueberfaellig", "sicherung", "anzahlung", "iab", "ruecklage", "bescheid", "jahresende", "feier"]
    # wer sie danach abschaltet, bekommt sie nicht wieder
    db.save_settings({"meldung_arten": json.dumps(["ueberfaellig"])})
    meldungen.neue_arten_einschalten()
    assert json.loads(db.get_settings()["meldung_arten"]) == ["ueberfaellig"]


# ---------- Steuer-Schätzung ----------

@pytest.mark.parametrize("jahr, zve, est", [
    (2024, 11784, 0), (2024, 20000, 1725), (2024, 50000, 10872), (2024, 100000, 31363),
    (2025, 12096, 0), (2025, 50000, 10691), (2025, 300000, 115753),
    (2026, 12348, 0), (2026, 12349, 0), (2026, 50000, 10548), (2026, 69878, 18213), (2026, 69879, 18213),
])
def test_tarif(jahr, zve, est):
    import steuerschaetzung as s
    assert s.est(zve, jahr) == est


def test_splitting_soli_und_spaetere_jahre():
    import steuerschaetzung as s
    assert s.est(100000, 2026, zusammen=True) == 2 * s.est(50000, 2026)
    assert s.soli(20350, 2026) == 0                     # Freigrenze
    assert s.soli(21000, 2026) == round(650 * 0.119, 2)   # Milderungszone
    assert s.soli(100000, 2026) == 5500                 # voll 5,5 %
    assert s.soli(40000, 2026, zusammen=True) == 0
    assert s.tarif_jahr(2031) == 2026 and s.tarif_jahr(2019) == 2024


def test_hochrechnung():
    import steuerschaetzung as s
    monate = [{"einnahmen": 0, "ausgaben": 0}] * 6 + [{"einnahmen": 1000, "ausgaben": 0}] * 6   # nur im 2. Halbjahr verdient
    h = s.hochrechnung(2026, 3000, date(2026, 10, 1), monate)
    assert h["wie"] == "vorjahr" and h["anteil"] == 0.5 and h["gewinn"] == 6000
    assert s.hochrechnung(2026, 3000, date(2026, 10, 1))["wie"] == "gleichmaessig"
    assert s.hochrechnung(2026, 100, date(2026, 1, 10))["wie"] == "zu_frueh"
    assert s.hochrechnung(2025, 3000, date(2026, 10, 1))["wie"] == "fertig"


def test_schaetzung_api(client):
    bezahlt(client, f"{Y - 1}-06-01", 30000)
    r = client.get(f"/api/steuer-schaetzung?jahr={Y - 1}").get_json()
    assert r["gewinn_jahr"] == 30000 and r["hochrechnung"]["wie"] == "fertig"
    import steuerschaetzung as s
    assert r["teile"]["est"] == s.est(30000, Y - 1) and r["teile"]["kist"] == 0
    # mit Gehalt wird der DJ-Anteil höher (Progression)
    assert client.put("/api/steuer-schaetzung", json={"andere": "40.000", "kist": 9}).status_code == 200
    r2 = client.get(f"/api/steuer-schaetzung?jahr={Y - 1}").get_json()
    assert r2["einstellungen"]["andere"] == 40000
    assert r2["teile"]["est"] == s.est(70000, Y - 1) - s.est(40000, Y - 1) > r["teile"]["est"]
    assert r2["teile"]["kist"] == round(r2["teile"]["est"] * 0.09, 2)
    # selbst geschätzter Gewinn
    client.put("/api/steuer-schaetzung", json={"eigen": {str(Y - 1): "12.000"}})
    assert client.get(f"/api/steuer-schaetzung?jahr={Y - 1}").get_json()["gewinn_jahr"] == 12000
    client.put("/api/steuer-schaetzung", json={"eigen": {str(Y - 1): ""}})
    assert client.get(f"/api/steuer-schaetzung?jahr={Y - 1}").get_json()["gewinn_eigen"] is None
    # Vorauszahlungen aus den Steuer-Fristen
    client.put("/api/steuerfristen/einstellungen", json={"steuer_est_vz": True, "steuer_est_betrag": "1000", "steuer_soli_betrag": "50"})
    r3 = client.get(f"/api/steuer-schaetzung?jahr={Y - 1}").get_json()
    assert r3["vorauszahlung"]["jahr"] == 4200 and r3["vorauszahlung"]["bisher"] == 4200
    assert r3["nachzahlung"] == round(r3["summe"] - 4200, 2)
    for falsch in ({"andere": "abc"}, {"kist": 7}, {"abzuege": "-5"}, {"eigen": {"x": 1}}):
        assert client.put("/api/steuer-schaetzung", json=falsch).status_code == 400
    assert client.get("/api/steuer-schaetzung?jahr=abc").status_code == 400


# ---------- Investitionsabzug ----------

def test_investitionsabzug(client):
    j = Y - 1
    bezahlt(client, f"{j}-06-01", 30000)
    r = client.post("/api/iab", json={"beschreibung": "Neue Anlage", "jahr": j, "kosten": "4.000", "prozent": 50})
    assert r.status_code == 200, r.get_json()
    x = r.get_json()["liste"][0]
    assert x["abzug"] == 2000 and x["frist"] == f"{j + 3}-12-31" and x["stand"] == "geplant" and x["ersparnis"] > 0
    import iab
    assert iab.im_jahr(j)["abzug"] == 2000
    eu = client.get(f"/api/finanzen/euer?jahr={j}").get_json()
    assert eu["iab"]["abzug"] == 2000
    # Steuer-Schätzung rechnet den Abzug mit
    s = client.get(f"/api/steuer-schaetzung?jahr={j}").get_json()
    assert s["gewinn_steuer"] == 28000
    # gekauft (billiger als geplant): Hinzurechnung höchstens 50 % der echten Kosten, der Rest fällt im Abzugsjahr weg
    an = client.post("/api/anlagen", json={"bezeichnung": "Anlage", "anschaffung_am": f"{Y}-03-01", "kosten": "3000", "nutzungsdauer": 5})
    anlage_id = an.get_json()["id"]
    r = client.put(f"/api/iab/{x['id']}", json={"anlage_id": anlage_id})
    assert r.status_code == 200, r.get_json()
    x = r.get_json()["liste"][0]
    assert x["stand"] == "angeschafft" and x["hinzurechnung"] == 1500 and x["zu_viel"] == 500
    assert iab.im_jahr(j)["abzug"] == 1500 and iab.im_jahr(Y)["hinzurechnung"] == 1500
    # rückgängig gemacht: zählt nicht mehr
    r = client.put(f"/api/iab/{x['id']}", json={"anlage_id": None, "rueckgaengig_am": HEUTE.isoformat()})
    assert r.get_json()["liste"][0]["stand"] == "rueckgaengig" and iab.im_jahr(j)["abzug"] == 0
    assert client.delete(f"/api/iab/{x['id']}").get_json()["liste"] == []


def test_investitionsabzug_pruefungen(client):
    def neu(**w):
        return client.post("/api/iab", json={"beschreibung": "Licht", "jahr": Y, "kosten": 1000} | w)
    assert neu(prozent=60).status_code == 400
    assert neu(beschreibung="").status_code == 400
    assert neu(kosten=0).status_code == 400
    assert neu(jahr=Y + 5).status_code == 400
    assert neu(angeschafft_am=f"{Y}-02-01", ak_tatsaechlich=900).status_code == 400    # Abzug muss vor dem Kauf liegen
    assert neu(angeschafft_am=f"{Y + 1}-02-01").status_code == 400                    # echte Kosten fehlen
    assert neu(kosten=500000).status_code == 400                                       # über 200.000 € Abzug
    assert neu().status_code == 200


def test_investitionsabzug_frist_meldung(client):
    import iab
    import meldungen
    client.post("/api/iab", json={"beschreibung": "Boxen", "jahr": Y - 3, "kosten": 2000})
    frist = date(Y, 12, 31)
    kurz_vor = frist - timedelta(days=30)
    assert [x["beschreibung"] for x in iab.fristen(kurz_vor)] == ["Boxen"]
    assert iab.fristen(frist - timedelta(days=200)) == []
    assert iab.fristen(frist + timedelta(days=1))[0]["stand"] == "abgelaufen"
    p = [x for x in meldungen.anstehend(kurz_vor) if x["art"] == "iab"]
    assert p and "Frist zum Anschaffen endet am 31.12." in p[0]["text"]


def test_investitionsabzug_im_abgeschlossenen_jahr(client):
    assert client.post(f"/api/abschluss/{Y - 2}", json={"bestaetigt": True}).status_code == 201
    assert client.post("/api/iab", json={"beschreibung": "Licht", "jahr": Y - 2, "kosten": 1000}).status_code == 409


def test_investitionsabzug_im_buchungsprotokoll(client):
    import kette
    client.post("/api/iab", json={"beschreibung": "Licht", "jahr": Y, "kosten": 1000})
    kette.fortschreiben()
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM buchungsprotokoll WHERE tabelle = 'investitionsabzug'").fetchone()[0] == 1


# ---------- Belegfoto-Prüfung ----------

def _foto(blur=0, hell=1.0, groesse=(1500, 2400)):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    im = Image.new("RGB", (1500, 2400), (245, 245, 240))
    d = ImageDraw.Draw(im)
    for i in range(30):
        d.text((120, 100 + i * 60), f"Pos {i}  Kabel XLR 3m   {i + 10},{i + 20} EUR", fill=(30, 30, 30), font_size=34)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    if hell != 1:
        im = ImageEnhance.Brightness(im).enhance(hell)
    im = im.resize(groesse)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()


def test_fotopruefung_erkennt(tmp_path):
    import fotopruefung
    def arten(daten):
        p = tmp_path / "f.jpg"
        p.write_bytes(daten)
        return [x["art"] for x in fotopruefung.pruefen(str(p))]
    assert arten(_foto()) == []
    assert arten(_foto(blur=1.5)) == []           # leicht weich, aber lesbar
    assert "unscharf" in arten(_foto(blur=6))
    assert "dunkel" in arten(_foto(hell=0.2))
    assert arten(_foto(groesse=(500, 800))) == ["klein"]
    p = tmp_path / "kaputt.jpg"
    p.write_bytes(b"\xff\xd8\xffkaputt")
    assert fotopruefung.pruefen(str(p)) == []


def test_foto_hinweis_beim_hochladen(client):
    r = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(_foto(blur=6)), "unscharf.jpg"),
                                                              (io.BytesIO(_foto()), "gut.jpg")]},
                    content_type="multipart/form-data")
    d = r.get_json()
    assert len(d["neu"]) == 2
    assert [(x["datei"], "wirkt unscharf" in " ".join(x["probleme"])) for x in d["foto"]] == [("unscharf.jpg", True)]


# ---------- Preisblatt ----------

LISTE = {"leistungen": [{"name": "Hochzeit", "art": "grund", "preis": 890, "stunden": 6, "weitere": 90},
                        {"name": "Sektempfang", "art": "fest", "preis": 250},
                        {"name": "Geburtstag", "art": "stunde", "preis": 95, "stunden": 4}],
         "extras": [{"name": "Nebelmaschine", "preis": 60, "je": "pauschal"}],
         "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50}],
         "anfahrt": {"satz": 0.5, "frei_km": 30, "hin_rueck": True}}


def test_preisblatt(client):
    assert client.put(f"/api/preislisten/{Y}", json={"liste": LISTE}).status_code == 200
    r = client.post(f"/api/preislisten/{Y}/blatt", json={"leistungen": [0, 1], "extras": [], "anfahrt": False,
                                                        "hinweis": "Frühbucher bis 31.03.: 5 % Rabatt"})
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    text = pdf_text(r.data)
    assert f"Preise {Y}" in text and "Hochzeit" in text and "ab 890 €" in text and "inklusive 6 Stunden, jede weitere Stunde 90 €" in text
    assert "pauschal – unabhängig von der Dauer" in text and "Silvester" in text and "Frühbucher" in text
    assert "Geburtstag" not in text and "Nebelmaschine" not in text and "Anfahrt" not in text
    assert "Endpreise" in text      # Kleinunternehmer
    # nichts gewählt → Fehler; ungültige Auswahl → Fehler
    assert client.post(f"/api/preislisten/{Y}/blatt", json={"leistungen": [], "extras": [], "zuschlaege": False, "anfahrt": False}).status_code == 400
    assert client.post(f"/api/preislisten/{Y}/blatt", json={"leistungen": ["x"]}).status_code == 400


def test_preisblatt_texte():
    import preisliste
    assert preisliste.leistung_text({"art": "fest", "preis": 300, "stunden": 0, "weitere": None}) == \
        ("300 €", "pauschal – unabhängig von der Dauer")
    assert preisliste.leistung_text({"art": "stunde", "preis": 95.5, "stunden": 1}) == ("95,50 € / Std.", "mindestens 1 Stunde")
    assert preisliste.leistung_text({"art": "grund", "preis": 500, "stunden": 0, "weitere": None}) == ("500 €", "")
    assert preisliste.zuschlag_text({"art": "wochentag", "wert": "6", "prozent": 10}) == ("10 %", "am Sonntag")
