"""Version 1.23: Angebot mit Auswahl (Wahl-Positionen), Änderungsverlauf für Ausgaben, Bewirtung, Geschenke,
Steuer-Fristen, Verfahrensdokumentation."""
import io
import zipfile
from datetime import date

from conftest import KUNDE, pdf_text


def angebot(client, positionen, nummer="A-100"):
    r = client.post("/api/angebote", json={"nummer": nummer, "datum": "2026-11-01", "kunde": KUNDE, "positionen": positionen})
    return r


GRUND = {"beschreibung": "DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr", "lieferdatum": "2026-12-31", "preis": 900}
LICHT = {"beschreibung": "Lichtpaket", "lieferdatum": "2026-12-31", "preis": 150, "optional": True}
STUNDE = {"beschreibung": "Verlängerungsstunde", "lieferdatum": "2026-12-31", "preis": 90, "optional": True}


# ---------- Angebot mit Auswahl ----------

def test_wahl_positionen_zaehlen_nicht_zur_summe(client):
    r = angebot(client, [GRUND, LICHT, STUNDE])
    assert r.status_code == 201, r.get_json()
    a = client.get(f"/api/angebote/{r.get_json()['id']}").get_json()
    assert a["gesamt"] == 900
    assert [p.get("optional", False) for p in a["positionen"]] == [False, True, True]
    text = pdf_text(client.get(f"/api/angebote/{a['id']}/pdf").data)
    assert "Auf Wunsch zusätzlich buchbar" in text and "Lichtpaket: + 150,- Euro" in text and "Verlängerungsstunde" in text
    assert "Gesamt 900,- Euro" in text
    # neue PDF-Stile zeigen sie genauso
    client.put("/api/einstellungen", json={"pdf_stil": "farbig"})
    assert "Lichtpaket: + 150,00 €" in pdf_text(client.get(f"/api/angebote/{a['id']}/pdf").data)


def test_wahl_positionen_regeln(client):
    assert angebot(client, [LICHT]).status_code == 400                          # nur Wahl-Positionen
    nl = {"beschreibung": "Nachlass", "preis": 0, "nachlass": {"art": "prozent", "wert": 10}, "optional": True}
    assert angebot(client, [GRUND, nl], "A-101").status_code == 400
    r = client.post("/api/rechnungen", json={"nummer": "200", "datum": "2026-11-01", "kunde": KUNDE, "zahlungsbedingung": "8 Tage",
                                             "positionen": [GRUND, LICHT]})
    assert r.status_code == 400 and "nur im Angebot" in r.get_json()["error"]
    # Nachlass und Zuschlag rechnen ohne die Wahl-Positionen
    zs = {"beschreibung": "Zuschlag Silvester 50 %", "preis": 0, "zuschlag": {"prozent": 50}}
    nl = {"beschreibung": "Nachlass", "preis": 0, "nachlass": {"art": "prozent", "wert": 10}}
    r = angebot(client, [GRUND, LICHT, zs, nl], "A-102")
    a = client.get(f"/api/angebote/{r.get_json()['id']}").get_json()
    assert [p["preis"] for p in a["positionen"]] == [900, 150, 450, -135]
    assert a["gesamt"] == 1215


def test_vertrag_aus_angebot_mit_gewaehlter_position(client):
    aid = angebot(client, [GRUND, LICHT, STUNDE]).get_json()["id"]
    v = client.post("/api/vertraege", json={"angebot_id": aid, "wahl": [1]}).get_json()["vertrag"]
    assert v["gage"] == 1050
    assert "Lichtpaket" in v["felder"]["umfasst"] and not any("Verlängerung" in x for x in v["felder"]["umfasst"])
    v2 = client.post("/api/vertraege", json={"angebot_id": aid}).get_json()["vertrag"]
    assert v2["gage"] == 900


# ---------- Änderungsverlauf für Ausgaben ----------

def ausgabe(client, **w):
    werte = {"belegdatum": "2026-03-03", "lieferant": "Parkhaus", "betrag": "12", "kategorie": "reise", "notiz": "Automat"} | w
    r = client.post("/api/ausgaben", json=werte)
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def test_verlauf_einer_ausgabe(client):
    aid = ausgabe(client)
    assert client.put(f"/api/ausgaben/{aid}", json={"betrag": "15", "kategorie": "buero"}).status_code == 200
    client.delete(f"/api/ausgaben/{aid}")
    client.post(f"/api/papierkorb/{aid}/wiederherstellen")
    v = client.get(f"/api/ausgaben/{aid}/verlauf").get_json()
    assert [e["art"] for e in v] == ["angelegt", "geaendert", "papierkorb", "wieder"]
    assert v[0]["text"] == "Ohne Beleg angelegt"
    assert "Betrag: 12,00 € → 15,00 €" in v[1]["details"]
    assert any(d.startswith("Kategorie: Reisekosten → Bürobedarf") for d in v[1]["details"])
    # Speichern ohne Änderung schreibt nichts
    client.put(f"/api/ausgaben/{aid}", json={"betrag": "15"})
    assert len(client.get(f"/api/ausgaben/{aid}/verlauf").get_json()) == 4
    # endgültig gelöscht bleibt nachvollziehbar
    client.delete(f"/api/ausgaben/{aid}")
    client.delete(f"/api/papierkorb/{aid}")
    v = client.get(f"/api/ausgaben/{aid}/verlauf").get_json()
    assert v[-1]["text"] == "Endgültig gelöscht"
    assert client.get("/api/ausgaben/99999/verlauf").status_code == 404


def test_verlauf_ausgabe_von_vor_123(client, app_modul):
    import db
    aid = ausgabe(client)
    with db.connect() as con:
        con.execute("DELETE FROM ausgabe_verlauf")
    v = client.get(f"/api/ausgaben/{aid}/verlauf").get_json()
    assert v[0]["nachtraeglich"] and v[0]["art"] == "angelegt"


# ---------- Bewirtung ----------

def test_bewirtung_braucht_angaben_und_zaehlt_70_prozent(client):
    r = client.post("/api/ausgaben", json={"belegdatum": "2026-05-05", "lieferant": "Ristorante Roma", "betrag": "100",
                                           "kategorie": "bewirtung", "notiz": "Beleg folgt"})
    assert r.status_code == 400 and "Anlass der Bewirtung" in r.get_json()["error"] and "bewirtete Personen" in r.get_json()["error"]
    aid = ausgabe(client, belegdatum="2026-05-05", lieferant="Ristorante Roma", betrag="100", kategorie="bewirtung",
                  bewirtung_anlass="Vorgespräch Hochzeit Muster", bewirtung_personen="Anna Muster, Ben Muster, ich")
    e = client.get("/api/finanzen/euer?jahr=2026").get_json()
    z = next(z for z in e["ausgaben_zeilen"] if z["id"] == "bewirtung")
    assert z["betrag"] == 70 and "30 %" in z["hinweis"] and e["nicht_abziehbar"]["bewirtung"] == 30
    text = pdf_text(client.get(f"/api/ausgaben/{aid}/bewirtung.pdf").data)
    assert "Vorgespräch Hochzeit Muster" in text and "Ristorante Roma" in text and "05.05.2026" in text and "100,00 €" in text
    assert client.get(f"/api/ausgaben/{ausgabe(client)}/bewirtung.pdf").status_code == 400


def test_bewirtung_im_datev_export(client, app_modul):
    import datev
    ausgabe(client, belegdatum="2026-05-05", lieferant="Roma", betrag="100", kategorie="bewirtung",
            bewirtung_anlass="Vorgespräch", bewirtung_personen="A, B")
    b = [x for x in datev.buchungen(2026) if "Roma" in x["text"]]
    assert sorted((x["gegenkonto"], x["betrag"]) for x in b) == [("4650", -70.0), ("4654", -30.0)]


# ---------- Geschenke ----------

def test_geschenke_ueber_50_euro_nicht_abziehbar(client, app_modul):
    import datev
    r = client.post("/api/ausgaben", json={"belegdatum": "2026-06-01", "lieferant": "Weinhandel", "betrag": "30",
                                           "kategorie": "geschenke", "notiz": "x"})
    assert r.status_code == 400 and "Empfänger" in r.get_json()["error"]
    ausgabe(client, belegdatum="2026-06-01", lieferant="Weinhandel", betrag="30", kategorie="geschenke", geschenk_empfaenger="Club Nord")
    ausgabe(client, belegdatum="2026-09-01", lieferant="Blumen", betrag="25", kategorie="geschenke", geschenk_empfaenger="  club   NORD ")
    ausgabe(client, belegdatum="2026-09-02", lieferant="Blumen", betrag="40", kategorie="geschenke", geschenk_empfaenger="Hotel Süd")
    e = client.get("/api/finanzen/euer?jahr=2026").get_json()
    z = next(z for z in e["ausgaben_zeilen"] if z["id"] == "geschenke")
    assert z["betrag"] == 40 and e["nicht_abziehbar"]["geschenke"] == 55 and "Club Nord" in z["hinweis"]
    g = client.get("/api/geschenke?jahr=2026&empfaenger=Club%20Nord").get_json()
    assert g["bisher"]["summe"] == 55 and g["bisher"]["anzahl"] == 2
    assert [x["ueber"] for x in g["empfaenger"]] == [True, False]
    assert "Hotel Süd" in g["namen"]
    assert any("Club Nord" in p["text"] and "über 50 €" in p["text"] for p in e["pruefliste"])
    konten = {x["text"].split()[0]: x["gegenkonto"] for x in datev.buchungen(2026) if x["text"].startswith(("Weinhandel", "Blumen"))}
    assert konten["Weinhandel"] == "4635"


# ---------- Steuer-Fristen ----------

def test_steuer_fristen(client, app_modul):
    import meldungen
    import steuerfristen as sf
    assert sf.erklaerung_frist(2025, False) == date(2026, 7, 31)
    assert sf.erklaerung_frist(2025, True) == date(2027, 2, 28)
    assert sf.erklaerung_frist(2024, True) == date(2026, 4, 30)
    assert sf._werktag(date(2027, 2, 28)) == date(2027, 3, 1)           # Sonntag → Montag
    assert sf._werktag(date(2026, 10, 3)) == date(2026, 10, 5)          # Feiertag am Samstag
    heute = date(2026, 7, 10)
    f = sf.fristen(heute)
    assert [x["titel"] for x in f] == ["Steuererklärung 2025"] and f[0]["datum"] == "2026-07-31" and f[0]["tage"] == 21
    assert client.put("/api/steuerfristen/einstellungen", json={"steuer_est_vz": True, "steuer_est_betrag": "450,50"}).status_code == 200
    f = sf.fristen(date(2026, 6, 5))
    assert f[0]["titel"] == "Einkommensteuer-Vorauszahlung II/2026" and f[0]["datum"] == "2026-06-10" and f[0]["betrag"] == 450.5
    assert "450,50 €" in sf.text(f[0])
    punkte = [p for p in meldungen.anstehend(date(2026, 6, 5)) if p["art"] == "steuer"]
    assert len(punkte) == 1 and "Vorauszahlung" in punkte[0]["text"]
    assert client.post("/api/steuerfristen/erledigt", json={"schluessel": f[0]["schluessel"]}).status_code == 200
    assert sf.fristen(date(2026, 6, 5)) == []
    assert client.get("/api/steuerfristen?alle=1").status_code == 200
    assert any(x["erledigt"] for x in sf.fristen(date(2026, 6, 5), alle=True))
    client.put("/api/steuerfristen/einstellungen", json={"steuer_fristen": False})
    assert sf.fristen(date(2026, 7, 20)) == []
    assert client.post("/api/steuerfristen/erledigt", json={"schluessel": 5}).status_code == 400


def test_steuer_fristen_mit_beratung_und_umsatzsteuer(app_modul):
    import db
    import steuerfristen as sf
    db.save_settings({"steuerberater_email": "stb@example.org", "kleinunternehmer": False})
    f = sf.fristen(date(2027, 2, 20), alle=True)
    titel = [x["titel"] for x in f if x["art"] == "erklaerung"]
    assert "Steuererklärung 2025 (mit Steuerberatung)" in titel
    ust = [x for x in f if x["art"] == "ust"]
    assert ust and ust[0]["titel"].startswith("Umsatzsteuer-Voranmeldung Q")


# ---------- Verfahrensdokumentation ----------

def test_verfahrensdokumentation(client):
    d = client.get("/api/verfahrensdoku").get_json()
    titel = [a["titel"] for a in d["abschnitte"]]
    assert titel[0] == "1. Allgemeines" and "5. Ersetzendes Scannen von Papierbelegen" in titel
    assert "Max Beispiel" in d["abschnitte"][0]["absaetze"][0]
    assert client.put("/api/verfahrensdoku/notiz", json={"notiz": "Kassenbuch führe ich nicht."}).status_code == 200
    text = pdf_text(client.get("/api/verfahrensdoku.pdf").data)
    assert "Verfahrensdokumentation" in text and "Kassenbuch führe ich nicht." in text and "Max Beispiel" in text
    r = client.post("/api/verfahrensdoku/ablegen")
    assert r.status_code == 201
    u = client.get("/api/unterlagen").get_json()["unterlagen"]
    assert any(x["titel"].startswith("Verfahrensdokumentation (Stand") and x["bereich"] == "finanzamt" for x in u)
    assert len(client.get("/api/verfahrensdoku").get_json()["fassungen"]) == 1
    assert client.put("/api/verfahrensdoku/notiz", json={"notiz": "x" * 5000}).status_code == 400


def test_betriebspruefung_mit_verfahren_und_verlauf(client):
    aid = ausgabe(client, belegdatum="2026-05-05", lieferant="Roma", betrag="100", kategorie="bewirtung",
                  bewirtung_anlass="Vorgespräch", bewirtung_personen="A, B")
    client.put(f"/api/ausgaben/{aid}", json={"betrag": "110"})
    zf = zipfile.ZipFile(io.BytesIO(client.get("/api/export/betriebspruefung?jahr=2026").data))
    assert "Verfahrensdokumentation.pdf" in zf.namelist()
    v = zf.read("verlauf_ausgaben.csv").decode("utf-8")
    assert "Betrag: 100,00 € → 110,00 €" in v
    aus = zf.read("ausgaben.csv").decode("utf-8")
    assert "77,00" in aus and '"Vorgespräch"' in aus


def test_steuer_fristen_einzeln_waehlbar(client, app_modul):
    """Seit 1.23.1: ohne Vorauszahlungen trotzdem an die Steuererklärung erinnern – jede Art einzeln abschaltbar."""
    import db
    import meldungen
    import steuerfristen as sf
    e = client.get("/api/steuerfristen").get_json()["einstellungen"]
    assert e["erklaerung"] and not e["est"] and not e["gewst"]                       # Standard: nur die Steuererklärung
    f = sf.fristen(date(2027, 7, 5))
    assert [x["art"] for x in f] == ["erklaerung"] and f[0]["titel"] == "Steuererklärung 2026"
    assert [p for p in meldungen.anstehend(date(2027, 7, 5)) if p["art"] == "steuer"]
    assert not sf.fristen(date(2027, 6, 5))                                         # keine Vorauszahlung im Juni

    client.put("/api/steuerfristen/einstellungen", json={"steuer_fristen": True, "steuer_erklaerung": False, "steuer_est_vz": True})
    assert [x["art"] for x in sf.fristen(date(2027, 7, 5), alle=True)] and \
        {x["art"] for x in sf.fristen(date(2027, 7, 5), alle=True)} == {"est"}      # nur noch Vorauszahlungen

    db.save_settings({"kleinunternehmer": False})
    client.put("/api/steuerfristen/einstellungen", json={"steuer_est_vz": False, "steuer_ust_va": "keine"})
    assert sf.fristen(date(2027, 7, 5), alle=True) == []                          # alles abgehakt: keine Erinnerung
    assert client.put("/api/steuerfristen/einstellungen", json={"steuer_ust_va": "jährlich"}).status_code == 400

    db.save_settings({"steuer_fristen": False, "steuer_erklaerung": True})          # alter Hauptschalter aus 1.23.0
    assert sf.einstellungen()["erklaerung"] is False and sf.fristen(date(2027, 7, 5), alle=True) == []


def test_vorauszahlung_mit_kirchensteuer(client, app_modul):
    """Seit 1.23.1: Kirchensteuer und Soli stehen bei der Einkommensteuer-Vorauszahlung einzeln dabei."""
    import steuerfristen as sf
    assert client.put("/api/steuerfristen/einstellungen", json={"steuer_est_vz": True, "steuer_est_betrag": "400",
                                                              "steuer_kist_betrag": "36,00", "steuer_soli_betrag": ""}).status_code == 200
    f = sf.fristen(date(2027, 6, 5))[0]
    assert f["betrag"] == 436 and f["teile"] == [["Einkommensteuer", 400.0], ["Kirchensteuer", 36.0]]
    assert "Einkommensteuer 400,00 € + Kirchensteuer 36,00 € = 436,00 €" in sf.text(f)
    client.put("/api/steuerfristen/einstellungen", json={"steuer_kist_betrag": ""})
    f = sf.fristen(date(2027, 6, 5))[0]
    assert f["betrag"] == 400 and f["teile"] == [] and sf.text(f).startswith("Einkommensteuer-Vorauszahlung II/2027 – 400,00 €")
    assert client.put("/api/steuerfristen/einstellungen", json={"steuer_soli_betrag": "viel"}).status_code == 400
