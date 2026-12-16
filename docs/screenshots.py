"""Erzeugt die Screenshots für die README (docs/bilder/*.png) – nur mit erfundenen Beispieldaten.

    pip install -r rechnungen/requirements.txt playwright
    python -m playwright install chromium
    python docs/screenshots.py

Nach jeder sichtbaren Änderung an der Oberfläche ausführen und die Bilder mit committen.
"""
import json
import os
import sys
import tempfile
import threading
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "docs" / "bilder"
tmp = tempfile.mkdtemp()
os.environ.update(DATA_DIR=tmp, OPTIONS_PATH=os.path.join(tmp, "options.json"))
sys.path.insert(0, str(ROOT / "rechnungen" / "app"))

import abschluss  # noqa: E402
import db  # noqa: E402
import finanzen  # noqa: E402
import main  # noqa: E402
import waehrung  # noqa: E402

abschluss.abschliessbar_ab = lambda j: date(int(j) + 1, 1, 1)   # Vorjahr auch in den ersten Januartagen abschließbar (nur für die Bilder)

finanzen.HINTERGRUND = False   # keine Streckenberechnung im Hintergrund (kein Internet nötig)
# EZB nachstellen (fester Kurs, kein Internet): Montag bis Freitag 1 € = 1,0957 US-Dollar
waehrung._abrufen = lambda w, von, bis: {(von + timedelta(days=i)).isoformat(): 1.0957 for i in range((bis - von).days + 1)
                                         if (von + timedelta(days=i)).weekday() < 5}
# Belege-Ordner /share/belege (Standard in Home Assistant) nachstellen – leer, damit die Bilder den Normalfall zeigen
_ordner_liste = finanzen._ordner_liste
finanzen._ordner_liste = lambda muster: ["/share/belege"] if muster == "/share/belege" else _ordner_liste(muster)
_ordner_dateien = finanzen._ordner_dateien
finanzen._ordner_dateien = lambda o, *a, **k: iter(()) if o == "/share/belege" else _ordner_dateien(o, *a, **k)

db.init()
db.save_settings({
    "_uebernommen": True, "_hinweis_bestaetigt": 1, "_einrichtung_anbieten": False, "name": "Max Beispiel", "strasse": "Musterweg 1", "plz_ort": "12345 Musterstadt",
    "telefon": "0170/1234567", "ort_fuer_datum": "Musterstadt", "bank_name": "Sparkasse Musterstadt",
    "iban": "DE00 0000 0000 0000 0000 00", "bic": "ABCDEFGHXXX", "steuernummer": "12/345/67890",
    "kleinunternehmer": True, "startnummer": 37, "angebot_startnummer": 10, "angebot_gueltigkeit_tage": 30,
    "pdf_ordner": os.path.join(tmp, "pdf"),   # in den Einstellungen wird unten der übliche Pfad gezeigt
    "paperless_installiert": True, "paperless_eingangsordner": "/share/paperless/consume",
    "absender_email": "max@example.de", "smtp_server": "smtp.example.de", "smtp_port": 587,
    "smtp_sicherheit": "starttls", "smtp_passwort": "nur-ein-beispiel",
})
c = main.app.test_client()
c.environ_base["HTTP_X_DJOS"] = "1"
heute = date.today()
db.save_settings({"_letzte_sicherung": f"{heute - timedelta(days=12)}T19:42:00"})   # Startseite: Sicherung vor 12 Tagen
db.save_settings({"_rundgang_anbieten": False})   # Frage nach dem Rundgang nicht auf jedem Bild (eigenes Bild unten)
d = lambda n: (heute + timedelta(days=n)).isoformat()   # noqa: E731
ZB8 = "Bitte den Betrag innerhalb der nächsten 8 Tage auf das unten genannte Konto überweisen."
K = {
    "anna": {"name": "Anna und Jonas Muster", "strasse": "Lindenweg 12", "plz": "12345", "ort": "Musterstadt"},
    "bernd": {"name": "Bernd Probe", "strasse": "Am Markt 3", "plz": "12346", "ort": "Beispielhausen",
              "email": "bernd.probe@example.de"},
    "carla": {"name": "Carla Test", "strasse": "Rosenstr. 8", "plz": "12347", "ort": "Testdorf"},
    "dora": {"name": "Dora Alt", "strasse": "Feldweg 2", "plz": "12348", "ort": "Altstadt"},
    "verein": {"name": "Sportverein Musterstadt e. V.", "strasse": "Sportplatz 1", "plz": "12345", "ort": "Musterstadt"},
    "firma": {"name": "Beispiel GmbH", "strasse": "Industriestr. 5", "plz": "12349", "ort": "Neustadt"},
    "eva": {"name": "Eva und Tom Probe", "strasse": "Birkenallee 7", "plz": "12346", "ort": "Beispielhausen"},
    "musik": {"name": "Musikverein Beispiel", "strasse": "Am Markt 4", "plz": "12349", "ort": "Neustadt"},
}
H = "Jede weitere angefangene Stunde wird mit 80,- Euro berechnet.\nDie GEMA-Anmeldung erfolgt durch den Veranstalter."


def pos(text, datum, preis):
    return {"beschreibung": text, "lieferdatum": datum, "preis": preis}


def angebot(nr, kunde, datum, gueltig, positionen):
    r = c.post("/api/angebote", json={"art": "angebot", "nummer": nr, "datum": datum, "gueltig_bis": gueltig,
                                      "kunde": K[kunde], "positionen": positionen, "hinweise": H})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def rechnung(nr, kunde, datum, positionen, bezahlt=False, angebot_id=None):
    r = c.post("/api/rechnungen", json={"nummer": nr, "datum": datum, "kunde": K[kunde], "positionen": positionen,
                                        "zahlungsbedingung": ZB8, "angebot_id": angebot_id})
    assert r.status_code == 201, r.get_json()
    inv_id = r.get_json()["id"]
    if bezahlt:
        c.patch(f"/api/rechnungen/{inv_id}/bezahlt", json={"bezahlt": True})
    return inv_id


# Angebote
a010 = angebot("010", "anna", d(-60), d(-30), [pos("DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr", d(-18), 900)])
angebot("011", "carla", d(-40), d(-10), [pos("DJ – Tätigkeit Geburtstagsfeier – 20:00 Uhr bis 2:00 Uhr", d(10), 600)])
angebot("012", "verein", d(-28), d(2), [pos("DJ – Tätigkeit Vereinsfeier – 19:00 Uhr bis 1:00 Uhr", d(40), 700)])
a013 = angebot("013", "eva", d(-6), d(24), [pos("DJ – Tätigkeit Hochzeit – 16:00 Uhr bis 2:00 Uhr", d(200), 1100),
                                     pos("Fahrtkosten", d(200), 60)])
angebot("014", "firma", d(-2), d(28), [pos("DJ – Tätigkeit Weihnachtsfeier – 18:00 Uhr bis 0:00 Uhr", d(30), 650)])

db.add_versand("angebot", a013, "eva.probe@example.de", "Ihr Angebot 013")

# Verträge (seit 1.13): einer zum Angebot von Eva und Tom, einer ohne Angebot (verschickt)
v1 = c.post("/api/vertraege", json={"angebot_id": a013}).get_json()["vertrag"]["id"]
c.put(f"/api/vertraege/{v1}", json={"felder": {"aufbau": "15:30", "kontakt": "Trauzeugin Lisa, 0170 1234567", "verpflegung": "für 2 Personen"}})
v2 = c.post("/api/vertraege", json={}).get_json()["vertrag"]["id"]
c.put(f"/api/vertraege/{v2}", json={"kunde": K["dora"], "anlass": "Geburtstagsfeier", "datum": d(70), "von": "19:00", "bis": "01:00", "gage": 600})
c.post(f"/api/vertraege/{v2}/status", json={"status": "verschickt"})
# seit 1.14: Vertrag ohne Angebot, Feier vor drei Tagen, unterschrieben → Startseite „Rechnung schreiben“
v3 = c.post("/api/vertraege", json={}).get_json()["vertrag"]["id"]
c.put(f"/api/vertraege/{v3}", json={"kunde": K["carla"], "anlass": "Geburtstagsfeier", "datum": d(-3), "von": "19:00", "bis": "01:00", "gage": 650})
c.post(f"/api/vertraege/{v3}/unterschrieben", data={"weg": "vorort", "am": d(-40)}, content_type="multipart/form-data")

# Rechnungen: bezahlt, überfällig mit Zahlungserinnerung, offen, storniert
rechnung("030", "dora", f"{heute.year - 1}-11-15",
         [pos("DJ – Tätigkeit Geburtstagsfeier – 20:00 Uhr bis 2:00 Uhr", f"{heute.year - 1}-11-15", 800)], bezahlt=True)
rechnung("038", "firma", d(-30), [pos("DJ – Tätigkeit Firmenfeier – 19:00 Uhr bis 0:00 Uhr", d(-31), 500)])
rechnung("039", "carla", d(-21), [pos("DJ – Tätigkeit Geburtstagsfeier – 19:00 Uhr bis 1:00 Uhr", d(-21), 650)],
         bezahlt=True)
r040 = rechnung("040", "anna", d(-16), [pos("DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr", d(-18), 900),
                                        pos("Fahrtkosten", d(-18), 60)], angebot_id=a010)
r041 = rechnung("041", "bernd", d(-4), [pos("DJ – Tätigkeit Firmenfeier – 19:00 Uhr bis 0:00 Uhr", d(-4), 450)])
c.post(f"/api/rechnungen/{r040}/mahnung")                                        # Zahlungserinnerung
db.add_versand("rechnung", r040, "anna.muster@example.de", "Rechnung 040")     # per E-Mail verschickt
db.festschreiben(r040, main.absender_jetzt())
for k in db.list_items("kunden"):                                               # E-Mail-Adresse bei Bernd
    if k["name"] == "Bernd Probe":
        db.set_customer_email(k["id"], "bernd.probe@example.de")
# Stammkunde (seit 1.14): Sommerfest vor knapp zwei Jahren per Rechnung, letztes Jahr bar bezahlt → Jahres-Erinnerung
r019 = rechnung("019", "musik", d(-710), [pos("DJ – Tätigkeit Sommerfest – 18:00 Uhr bis 0:00 Uhr", d(-710), 650)], bezahlt=True)
c.put(f"/api/rechnungen/{r019}/bezahlt_am", json={"bezahlt_am": d(-706)})
c.post("/api/barzahlungen", data={"betrag": "700", "datum": d(-345), "quittung_nr": "0347", "anlass": "Sommerfest",
                                  "kunde": json.dumps(K["musik"])}, content_type="multipart/form-data")
# seit 1.15: Notiz zum Kunden
kid_musik = next(k["id"] for k in db.list_items("kunden") if k["name"] == "Musikverein Beispiel")
c.put(f"/api/kunden/{kid_musik}/notiz", json={"notiz": "Sommerfest im Vereinsheim · Ansprechpartnerin Frau Beispiel · Parken hinterm Haus"})
# seit 1.16: ein doppelt angelegter Kunde (Tippfehler), Abholregeln fürs Postfach
K["ana"] = {"name": "Ana und Jonas Muster", "strasse": "Lindenweg 12", "plz": "12345", "ort": "Musterstadt"}
rechnung("018", "ana", d(-400), [pos("DJ – Tätigkeit Geburtstagsfeier – 20:00 Uhr bis 1:00 Uhr", d(-400), 550)], bezahlt=True)
db.save_settings({"postfach_an": True, "postfach_ab": d(-30), "smtp_server": "smtp.web.de", "postfach_regeln": json.dumps([
    {"an": True, "ordner": "Geschäftlich/Belege/Musik", "von": "", "betreff": ""},
    {"an": True, "ordner": "Geschäftlich/Belege/Technik", "von": "", "betreff": ""},
    {"an": False, "ordner": "Posteingang", "von": "rechnung@musikpool-beispiel.de", "betreff": "Rechnung"}])})
r038 = next(r["id"] for r in db.list_invoices() if r["nummer"] == "038")
c.post(f"/api/rechnungen/{r038}/stornieren")                                    # 038 → Stornorechnung 042

# Finanzen: bezahlte Auftritte übers Jahr, Ausgaben (auch Kauf-Mails), Fahrten, ein Gerät mit Abschreibung
FRUEHER = [(2, 14, "carla", "Geburtstagsfeier", 650), (4, 26, "verein", "Vereinsfeier", 700), (5, 23, "eva", "Hochzeit", 1100),
           (6, 13, "firma", "Sommerfest", 850), (7, 18, "dora", "Geburtstagsfeier", 600), (8, 22, "anna", "Hochzeit", 1200),
           (9, 12, "bernd", "Firmenfeier", 750)]
nr = 31
for monat, tag, kunde, anlass, preis in FRUEHER:
    datum = date(heute.year, monat, tag)
    if datum >= heute - timedelta(days=40):
        continue
    inv = rechnung(f"0{nr}", kunde, datum.isoformat(), [pos(f"DJ – Tätigkeit {anlass} – 19:00 Uhr bis 1:00 Uhr", datum.isoformat(), preis)],
                   bezahlt=True)
    c.put(f"/api/rechnungen/{inv}/bezahlt_am", json={"bezahlt_am": (datum + timedelta(days=6)).isoformat()})
    nr += 1
# Vorjahr: ein paar Auftritte und Ausgaben (für den Jahresabschluss)
v = heute.year - 1
for i, (monat, tag, kunde, anlass, preis) in enumerate([(3, 8, "verein", "Vereinsfeier", 650), (6, 21, "anna", "Hochzeit", 1150),
                                                        (9, 6, "carla", "Geburtstagsfeier", 600), (12, 12, "firma", "Weihnachtsfeier", 700)]):
    datum = date(v, monat, tag)
    inv = rechnung(f"02{i}", kunde, datum.isoformat(), [pos(f"DJ – Tätigkeit {anlass} – 19:00 Uhr bis 1:00 Uhr", datum.isoformat(), preis)],
                   bezahlt=True)
    c.put(f"/api/rechnungen/{inv}/bezahlt_am", json={"bezahlt_am": (datum + timedelta(days=5)).isoformat()})
for datum, lieferant, betrag, kategorie, text in [(f"{v}-04-10", "Kabelshop Probe", 54.90, "technik", "Kabeltrommel"),
                                                  (f"{v}-08-02", "Versicherung Muster", 186.40, "versicherung", "Betriebshaftpflicht"),
                                                  (f"{v}-12-30", "Mobilfunk Beispiel", 29.99, "telefon", "Handyvertrag Januar")]:
    c.post("/api/ausgaben", json={"belegdatum": datum, "lieferant": lieferant, "betrag": betrag, "kategorie": kategorie,
                                  "beschreibung": text, "notiz": "Beleg in Papierform"})
with db.connect() as con:                                                       # km wie vom Kartendienst berechnet
    for i, (fid,) in enumerate(con.execute("SELECT id FROM fahrten ORDER BY datum DESC").fetchall()):
        con.execute("UPDATE fahrten SET km_einfach = ? WHERE id = ?", ([24.6, 12.3, 38.1, 7.9, 52.4, 18.0, 31.2, 9.6][i % 8], fid))
db.save_settings({"kartendienst": True})   # erst jetzt einschalten – beim Anlegen oben keine Abfrage ins Internet

# seit 1.21: altes Jahr mit abgelaufenen Fristen und eine Kundin ohne Auftrag seit über 10 Jahren (Aufbewahrungsfristen)
for nr, (datum, preis) in enumerate((("2013-05-18", 650), ("2013-09-07", 720)), 1):
    alt = c.post("/api/rechnungen", json={"nummer": f"A{nr:02d}", "datum": datum, "kunde": K["dora"], "zahlungsbedingung": ZB8,
                                          "fahrt_erfassen": False, "positionen": [pos("DJ – Tätigkeit Geburtstagsfeier – 20:00 Uhr bis 1:00 Uhr", datum, preis)]}).get_json()["id"]
    c.patch(f"/api/rechnungen/{alt}/bezahlt", json={"bezahlt": True})
    c.put(f"/api/rechnungen/{alt}/bezahlt_am", json={"bezahlt_am": datum})
with db.connect() as con:
    con.execute("INSERT INTO kunden (name, strasse, plz, ort, angelegt_am) VALUES ('Fritz Früher', 'Bachweg 1', '12350', 'Altdorf', '2012-03-01')")
    con.execute("INSERT INTO angebote (nummer, datum, gueltig_bis, kunde_json, positionen_json, gesamt) VALUES ('A90', '2014-02-10', '2014-03-12',"
                " '{\"name\": \"Fritz Früher\", \"ort\": \"Altdorf\"}', '[]', 480)")
# seit 1.21: Änderungsverlauf – Rechnung 041 bekommt einen geänderten Preis
inv041 = next(r for r in c.get("/api/rechnungen").get_json() if r["nummer"] == "041")
inv041["positionen"][0]["preis"] = float(inv041["positionen"][0]["preis"]) + 50
c.put(f"/api/rechnungen/{inv041['id']}", json=inv041)
# seit 1.22: Zuschläge – Beispiele, Feiertage in Bayern; seit 1.24 im Preiskalkulator je Jahr (erfundene Preise)
def _preise(h, g, f, st, k, licht, km):
    return {"leistungen": [
        {"name": "Hochzeit", "art": "grund", "preis": h[0], "stunden": 6, "weitere": h[1]},
        {"name": "Geburtstag", "art": "grund", "preis": g[0], "stunden": 5, "weitere": g[1]},
        {"name": "Firmenfeier", "art": "grund", "preis": f[0], "stunden": 5, "weitere": f[1]},
        {"name": "DJ stundenweise", "art": "stunde", "preis": st, "stunden": 3},
        {"name": "Kofferjob", "art": "fest", "preis": k[0]},
        {"name": "Sektempfang", "art": "fest", "preis": k[0] - 70}],
        "extras": [{"name": "Lichtpaket (Uplights, Tanzfläche)", "preis": licht, "je": "pauschal", "wahl": True},
                   {"name": "Zweites Funkmikrofon", "preis": 30, "je": "pauschal", "wahl": False},
                   {"name": "Nebelmaschine", "preis": 15, "je": "stunde", "wahl": True}],
        "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50},
                       {"name": "Heiligabend", "art": "datum", "wert": "12-24", "prozent": 30},
                       {"name": "Feiertag", "art": "feiertag", "wert": "", "prozent": 25}],
        "anfahrt": {"satz": km, "frei_km": 20, "hin_rueck": True}}
_jahr = date.today().year
c.put(f"/api/preislisten/{_jahr - 1}", json={"liste": _preise((800, 80), (500, 70), (680, 85), 75, (320, 50), 140, 0.45)})
c.put(f"/api/preislisten/{_jahr}", json={"liste": _preise((855, 85), (525, 75), (715, 90), 80, (335, 55), 150, 0.50), "bundesland": "BY"})
# seit 1.22: Speicher – feste Werte statt der Platte des Rechners, auf dem die Bilder entstehen
import pruefung  # noqa: E402
from collections import namedtuple  # noqa: E402
pruefung._platz = lambda _p: namedtuple("du", "total used free")(64 * 1024 ** 3, 23 * 1024 ** 3, 41 * 1024 ** 3)


def ausgabe(datum, lieferant, betrag, kategorie, beschreibung=""):
    r = c.post("/api/ausgaben", json={"belegdatum": datum, "lieferant": lieferant, "betrag": betrag, "kategorie": kategorie,
                                      "beschreibung": beschreibung, "notiz": "Beleg in Papierform"})
    assert r.status_code == 201, r.get_json()


j = heute.year
for datum, lieferant, betrag, kategorie, text in [
        (f"{j}-01-15", "Mobilfunk Beispiel", 29.99, "telefon", "Handyvertrag"), (f"{j}-02-03", "Versicherung Muster", 186.40, "versicherung", "Betriebshaftpflicht"),
        (f"{j}-03-12", "Musterhaus Technik", 2380, "anschaffung", "Aktivboxen (Paar)"), (f"{j}-04-08", "Kabelshop Probe", 64.80, "technik", "XLR-Kabel, Adapter"),
        (f"{j}-04-10", "Kabelshop Probe", 64.80, "technik", "XLR-Kabel (Foto vom Kassenbon)"),   # seit 1.25: doppelt bezahlt?
        (f"{j}-05-20", "Druckerei Beispiel", 89.00, "werbung", "Flyer und Visitenkarten"), (f"{j}-07-02", "Musterhaus Technik", 149.00, "technik", "Funkmikrofon"),
        (f"{j}-09-15", "Webhosting Muster", 59.88, "werbung", "Website (Jahr)")]:
    if datum < heute.isoformat():
        ausgabe(datum, lieferant, betrag, kategorie, text)
BEISPIELMAILS = ROOT / "tests" / "beispiele" / "mails"
mails = [("dateien", (open(BEISPIELMAILS / n, "rb"), n)) for n in ("beatport.eml", "apple.eml", "qobuz.eml")]
neu = c.post("/api/ausgaben/belege", data={"dateien": [m[1] for m in mails]}, content_type="multipart/form-data").get_json()["neu"]
for a in neu[:2]:                                                                   # zwei geprüft, eine wartet noch
    c.put(f"/api/ausgaben/{a['id']}", json={"uebernehmen": True})
# zwei Einträge im Papierkorb
for lieferant, betrag, datum, text in (("Druckerei Beispiel", 24.90, f"{j}-01-20", "Plakat (doppelt erfasst)"),
                                       ("Parkhaus am Markt", 12.50, f"{j}-01-27", "privat geparkt")):
    r = c.post("/api/ausgaben", json={"belegdatum": datum, "lieferant": lieferant, "betrag": betrag, "kategorie": "sonstiges",
                                      "beschreibung": text, "notiz": "Beispiel"}).get_json()
    c.delete(f"/api/ausgaben/{r['id']}")

# seit 1.19: Ausgaben ohne Beleg („Beleg kommt noch“ und Eigenbeleg), Garantie, DATEV und Steuerberater
for datum, lieferant, betrag, kategorie, text, kommt in ((d(-9), "Lichtladen Beispiel", 89.00, "technik", "LED-Leiste", True),
                                                         (d(-12), "Parkhaus am Markt", 8.50, "reise", "Parken Firmenfeier", False)):
    if datum[:4] == str(j):
        c.post("/api/ausgaben", json={"belegdatum": datum, "lieferant": lieferant, "betrag": betrag, "kategorie": kategorie, "beschreibung": text,
                                      "notiz": "" if kommt else "Automat, kein Bon", "beleg_erwartet": kommt})
db.save_settings({"datev_berater": "1234567", "datev_mandant": "10001", "datev_skr": "03", "steuerberater_email": "kanzlei@example.de"})

# seit 1.23: Bewirtung, Geschenk, Steuer-Fristen
BEWIRTUNG = c.post("/api/ausgaben", json={"belegdatum": d(-20) if d(-20)[:4] == str(j) else f"{j}-01-10", "lieferant": "Trattoria Beispiel",
                                          "betrag": 84.50, "kategorie": "bewirtung", "beschreibung": "Abendessen",
                                          "bewirtung_anlass": "Vorgespräch Hochzeit Muster (Ablauf, Musikwünsche)",
                                          "bewirtung_personen": "Anna Muster, Ben Muster, ich", "notiz": "Bewirtungsbeleg"}).get_json()["id"]
c.post("/api/ausgaben", json={"belegdatum": f"{j}-01-12", "lieferant": "Weinhandel Probe", "betrag": 34.90, "kategorie": "geschenke",
                              "beschreibung": "Wein als Dankeschön", "geschenk_empfaenger": "Eventagentur Beispiel", "notiz": "Kassenbon"})
db.save_settings({"steuer_fristen": True, "steuer_est_vz": True, "steuer_est_betrag": 400, "steuer_kist_betrag": 36, "steuer_gewst_vz": False})
# seit 1.26: Steuer-Schätzung (erfundenes Gehalt) und ein geplanter Investitionsabzug
c.put("/api/steuer-schaetzung", json={"andere": 32000, "abzuege": 4800, "kist": 8})
c.post("/api/iab", json={"beschreibung": "Line-Array-Anlage", "jahr": j, "kosten": 6400, "prozent": 50,
                         "notiz": "Angebot vom Musterhaus Technik"})
# seit 1.27: Steuerbescheid fürs Vorjahr (erfundene Zahlen), schon 500 € zurückgelegt
_bd = date.today() - timedelta(days=20)
_bescheid = {"jahr": str(j - 1), "datum": _bd.isoformat(), "soli": "0", "nachzahlung": "245,40",
             "zahlen_bis": (_bd + timedelta(days=30)).isoformat(), "vz_est": "400", "vz_kist": "36"}
_bid = c.post("/api/steuerbescheide", json=_bescheid).get_json()["id"]
_v = next(x for x in c.get("/api/steuerbescheide").get_json()["liste"] if x["id"] == _bid)["vergleich"]
_est = round(_v.get("est_geschaetzt") or 1900)   # Bescheid passt zur EÜR der Beispieldaten
c.put(f"/api/steuerbescheide/{_bid}", json=_bescheid | {"gewinn": str(round(_v["gewinn_app"])), "est": str(_est), "kist": str(round(_est * 0.08, 2)).replace(".", ",")})
c.post("/api/ruecklage", json={"gesamt": 500})

# seit 1.20: Unterlagen (erfundene Dokumente, ein Frist bald fällig)
import io  # noqa: E402
from fpdf import FPDF  # noqa: E402


def _pdf(titel):
    p = FPDF(); p.add_page(); p.set_font("Helvetica", size=16); p.cell(0, 10, titel); return bytes(p.output())


for datei, titel, bereich, datum, frist, notiz in (
        ("Gewerbeanmeldung.pdf", "Gewerbeanmeldung", "gewerbe", "2021-03-01", "", "Gewerbeamt Musterstadt"),
        ("Steuernummer.pdf", "Steuernummer vom Finanzamt", "finanzamt", "2021-04-12", "", ""),
        ("Haftpflicht.pdf", "Betriebshaftpflicht", "versicherung", "2026-01-15", d(21), "Vertragsnr. BH-000111"),
        ("GEMA.pdf", "GEMA-Vertrag", "gema_ksk", "2022-05-10", "", ""),
        ("KSK.pdf", "Bescheid Künstlersozialkasse", "gema_ksk", "2024-11-02", "", "")):
    c.post("/api/unterlagen", data={"datei": (io.BytesIO(_pdf(titel.encode("latin-1", "replace").decode("latin-1"))), datei), "titel": titel,
                                    "bereich": bereich, "datum": datum, "gueltig_bis": frist, "notiz": notiz},
           content_type="multipart/form-data")

from playwright.sync_api import sync_playwright  # noqa: E402
from waitress import create_server  # noqa: E402

srv = create_server(main.app, host="127.0.0.1", port=0)
threading.Thread(target=srv.run, daemon=True).start()
URL = f"http://127.0.0.1:{srv.effective_port}/"
ZIEL.mkdir(parents=True, exist_ok=True)
fehler = []


def oeffne(page, menue, tab):
    page.click(f"nav .menu-kopf >> text={menue}")
    page.click(f"nav [data-tab='{tab}']")
    page.wait_for_timeout(900)
    page.mouse.move(5, 890)


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--lang=de-DE"])
    ctx = browser.new_context(viewport={"width": 1240, "height": 900}, device_scale_factor=2, locale="de-DE")
    ctx.add_init_script("try { localStorage.setItem('theme','light') } catch (e) {}")
    ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => document.head.insertAdjacentHTML('beforeend', '<style>.eins-aktionen { position: static !important; }</style>'))")
    page = ctx.new_page()
    page.on("pageerror", lambda e: fehler.append(str(e)))

    page.goto(URL)
    page.wait_for_timeout(1500)
    page.screenshot(path=str(ZIEL / "startseite.png"), full_page=True)

    oeffne(page, "Rechnungen", "liste")
    page.screenshot(path=str(ZIEL / "rechnungen.png"), full_page=True)

    oeffne(page, "Angebote", "angebote")
    page.screenshot(path=str(ZIEL / "angebote.png"), full_page=True)

    page.click("#einstellungen-btn")
    page.wait_for_timeout(800)
    page.evaluate("document.querySelector('[name=pdf_ordner]').value = '/share/rechnungen'")   # üblicher Pfad statt Temp-Ordner
    page.mouse.move(5, 890)
    page.screenshot(path=str(ZIEL / "einstellungen.png"), full_page=True)
    # seit 1.24: Preiskalkulator (mit den Zuschlägen); seit 1.22: Prüfung & Speicher, Was ist neu?
    page.evaluate("showTab('preise')")
    page.wait_for_timeout(1200)
    page.mouse.move(5, 890)
    page.locator("#kalk-karte").screenshot(path=str(ZIEL / "preiskalkulator.png"))
    _box = page.evaluate("""() => { const r = s => document.querySelector(s).getBoundingClientRect(), y = window.scrollY;
      const von = document.querySelectorAll('#kalk-inhalt .kalk-abschnitt')[2].getBoundingClientRect(), bis = r('#kalk-inhalt .kalk-land'), k = r('#kalk-karte');
      return { x: k.x, y: von.y + y - 14, width: k.width, height: bis.bottom - von.y + 28 }; }""")
    page.screenshot(path=str(ZIEL / "zuschlaege.png"), full_page=True, clip=_box)
    # seit 1.25: Schnell-Angebot aus der Preisliste
    page.click("#kalk-karte [data-schnell]")
    page.wait_for_timeout(300)
    page.fill("#sa-datum", f"31.12.{_jahr}"); page.locator("#sa-datum").dispatch_event("change"); page.wait_for_timeout(300)
    page.select_option("#sa-leistung", label="Hochzeit"); page.fill("#sa-von", "19:00"); page.wait_for_timeout(200)
    page.fill("#sa-bis", "02:00"); page.locator("#sa-bis").dispatch_event("input")
    page.check("#sa-extras input[data-name='Zweites Funkmikrofon']"); page.check("#sa-extras input[data-name^='Lichtpaket']")
    page.wait_for_timeout(800)
    page.locator("#schnell-dialog").screenshot(path=str(ZIEL / "schnell-angebot.png"))
    page.evaluate("document.querySelector('#schnell-dialog').close()")
    # seit 1.26: Preisblatt für Kunden – Dialog und die erste Seite des PDFs
    page.click("#pb-oeffnen")
    page.wait_for_timeout(300)
    page.fill("#pb-hinweis", "Bei Buchung bis 31.03. gibt es 5 % Frühbucher-Rabatt.")
    page.locator("#pb-dialog").screenshot(path=str(ZIEL / "preisblatt-auswahl.png"))
    page.evaluate("document.querySelector('#pb-dialog').close()")
    _blatt = c.post(f"/api/preislisten/{_jahr}/blatt", json={"hinweis": "Bei Buchung bis 31.03. gibt es 5 % Frühbucher-Rabatt."}).data
    import pypdfium2  # noqa: E402
    _doc = pypdfium2.PdfDocument(_blatt)
    _doc[0].render(scale=1.1).to_pil().save(ZIEL / "preisblatt.png")
    _doc.close()
    page.click("#einstellungen-btn")
    page.wait_for_timeout(800)
    page.evaluate("pruefungZeigen()")
    page.wait_for_timeout(800)
    page.click("#pruef-jetzt")
    page.wait_for_timeout(3000)
    page.mouse.move(5, 890)
    page.locator("#pruef-karte").screenshot(path=str(ZIEL / "pruefung.png"))
    page.evaluate("einstellungenThema('app')")
    page.click("#neu-zeigen")
    page.wait_for_timeout(700)
    page.locator("#neu-dialog").screenshot(path=str(ZIEL / "neuigkeiten.png"))
    page.click("#neu-ok")
    page.evaluate("einstellungenThema('absender')")
    # Angebot für Silvester: Zuschlag kommt als eigene Zeile dazu
    page.evaluate("neuesAngebot()")
    page.wait_for_timeout(900)
    erste = page.locator("#positionen .pos").first
    erste.locator(".tb").select_option("frei")
    erste.locator(".beschreibung").fill("DJ – Silvesterparty – 21:00 Uhr bis 3:00 Uhr")
    erste.locator(".preis").fill("900")
    erste.locator(".lieferdatum").fill("2026-12-31")
    erste.locator(".lieferdatum").dispatch_event("change")
    page.wait_for_timeout(1200)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.wait_for_timeout(3500)     # bis die Meldung unten verschwunden ist
    page.locator("#positionen").locator("xpath=ancestor::*[contains(@class,'card')][1]").screenshot(path=str(ZIEL / "zuschlag-angebot.png"))
    page.evaluate("resetForm()")
    # seit 1.23: Angebot mit Auswahl (optionale Positionen)
    page.evaluate("neuesAngebot()")
    page.wait_for_timeout(900)
    erste = page.locator("#positionen .pos").first
    erste.locator(".tb").select_option("frei")
    erste.locator(".beschreibung").fill("DJ – Hochzeit – 18:00 Uhr bis 2:00 Uhr")
    erste.locator(".preis").fill("1100")
    page.evaluate("addPosition({ beschreibung: 'Lichtpaket (Uplights, Tanzfläche)', preis: 150, optional: true })")
    page.evaluate("addPosition({ beschreibung: 'Verlängerungsstunde', preis: 90, optional: true })")
    page.evaluate("updateTotal()")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.wait_for_timeout(3500)
    page.evaluate("document.querySelector('#tab-neu .actions').style.visibility = 'hidden'")
    page.locator("#positionen").locator("xpath=ancestor::*[contains(@class,'card')][1]").screenshot(path=str(ZIEL / "angebot-auswahl.png"))
    page.evaluate("document.querySelector('#tab-neu .actions').style.visibility = ''")
    page.evaluate("resetForm()")
    # seit 1.23: Steuer-Fristen
    page.evaluate("showTab('einstellungen'); einstellungenThema('fahrten')")
    page.wait_for_timeout(900)
    page.locator("#steuerfristen-karte").screenshot(path=str(ZIEL / "steuerfristen.png"))
    page.evaluate("einstellungenThema('absender')")

    # Versand-Dialog für Rechnung 041
    oeffne(page, "Rechnungen", "liste")
    page.locator("#offen tr[data-id]", has_text="_041_").locator("button[data-act=senden]").click()
    page.wait_for_timeout(800)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.screenshot(path=str(ZIEL / "versand.png"))
    page.click('#versand [data-weg="wa"]')   # seit 1.20: per WhatsApp
    page.fill("#wa-nummer", "0170 1234567")
    page.dispatch_event("#wa-nummer", "input")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.screenshot(path=str(ZIEL / "versand-whatsapp.png"))
    page.click('#versand [data-weg="mail"]')
    page.click("#versand-abbrechen")

    # seit 1.21: Änderungsverlauf von Rechnung 041
    page.locator("#offen tr[data-id]", has_text="_041_").locator("button[data-act=verlauf]").click()
    page.wait_for_timeout(800)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.screenshot(path=str(ZIEL / "verlauf.png"))
    page.click("#verlauf-zu")

    # QR-Code zum Bezahlen für Rechnung 041
    page.locator("#offen tr[data-id]", has_text="_041_").locator("button[data-act=qr]").click()
    page.wait_for_timeout(800)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.screenshot(path=str(ZIEL / "girocode.png"))
    page.click("#qr-zu")

    # Finanzen
    oeffne(page, "Finanzen", "finanzen")
    page.screenshot(path=str(ZIEL / "finanzen.png"), full_page=True)
    page.wait_for_timeout(600)   # seit 1.26: Steuer-Schätzung
    page.locator("#schaetzung-karte").screenshot(path=str(ZIEL / "steuer-schaetzung.png"))
    # seit 1.27: Rücklage, Jahresend-Check (sonst erst ab November sichtbar), Steuerbescheide
    page.locator("#rl-block").screenshot(path=str(ZIEL / "ruecklage.png"))
    page.evaluate("jeLaden(true)")
    page.wait_for_timeout(800)
    page.locator("#je-karte").screenshot(path=str(ZIEL / "jahresende.png"))
    page.locator("#bescheid-karte").screenshot(path=str(ZIEL / "steuerbescheide.png"))
    # seit 1.28: Umstieg auf Umsatzsteuer vormerken (danach wieder aufheben)
    page.click("#ust-vormerken")
    page.wait_for_selector("#ust-aufheben")
    page.wait_for_timeout(400)
    page.locator("#ust-karte").screenshot(path=str(ZIEL / "umsatzsteuer.png"))
    page.click("#ust-aufheben")
    page.wait_for_selector("#ust-vormerken")
    # seit 1.27: Eigenbeleg (nur der Dialog, mit Unterschrift; wird nicht angehängt)
    page.evaluate(f"""eigenbelegOeffnen({{ id: 0, lieferant: 'Parkhaus am Markt', betrag: 8.5, belegdatum: '{j}-01-27',
        beschreibung: 'Parken beim Auftritt Firmenfeier', notiz: '' }})""")
    page.wait_for_timeout(400)
    _box = page.locator("#eb-dialog canvas").bounding_box()
    page.mouse.move(_box["x"] + 30, _box["y"] + 100)
    page.mouse.down()
    for dx, dy in ((60, 40), (100, 90), (140, 50), (190, 100), (240, 60), (300, 85)):
        page.mouse.move(_box["x"] + dx, _box["y"] + dy, steps=6)
    page.mouse.up()
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#eb-dialog").screenshot(path=str(ZIEL / "eigenbeleg.png"))
    page.evaluate("document.querySelector('#eb-dialog').close()")
    oeffne(page, "Finanzen", "anschaffungen")   # seit 1.26: Investitionsabzug
    page.wait_for_timeout(800)
    page.locator("#iab-karte").screenshot(path=str(ZIEL / "investitionsabzug.png"))
    oeffne(page, "Finanzen", "ausgaben")
    page.screenshot(path=str(ZIEL / "ausgaben.png"), full_page=True)
    page.click("#papierkorb-oeffnen")
    page.wait_for_timeout(700)
    page.screenshot(path=str(ZIEL / "papierkorb.png"))
    page.click("#papierkorb-zurueck")
    page.wait_for_timeout(700)
    page.click("#alle-pruefen")
    page.wait_for_timeout(1500)
    page.mouse.move(5, 890)
    page.screenshot(path=str(ZIEL / "beleg-pruefen.png"))
    sys.path.insert(0, str(ROOT / "tests"))
    from erechnung_muster import ubl
    xml = ubl("2026-0815", str(date.today() - timedelta(days=3)), "178.50", "150.00", "28.50", posten="Funkmikrofon-Set")
    page.locator("#beleg-schliessen").click()
    page.set_input_files("#beleg-dateien", files=[{"name": "rechnung-2026-0815.xml", "mimeType": "application/xml", "buffer": xml}])
    page.wait_for_timeout(1500)
    page.locator("#ausgaben-neu .neu-beleg", has_text="Musikhaus Probe").locator("[data-act=pruefen]").click()
    page.wait_for_timeout(1500)
    page.screenshot(path=str(ZIEL / "e-rechnung.png"))
    page.once("dialog", lambda d: d.accept())     # danach wieder wegräumen, die übrigen Bilder bleiben ohne sie
    page.locator("#beleg-verwerfen").click()
    page.wait_for_timeout(6000)     # bis die Meldung unten verschwunden ist

    # seit 1.18: Beleg in US-Dollar und ein Beleg, der auf mehrere Kategorien aufgeteilt wird
    from email.message import EmailMessage

    def kaufmail(von, betreff, text):
        m = EmailMessage()
        m["From"], m["Subject"], m["Message-ID"] = von, betreff, f"<{betreff.replace(' ', '')}@example.com>"
        m["Date"] = (heute - timedelta(days=3)).strftime("%a, %d %b %Y 10:00:00 +0000")
        m.set_content(text)
        return m.as_bytes()
    for name, mail in (("plugin.eml", kaufmail("Plugin Shop <billing@example.com>", "Your receipt 4711",
                                               "Thanks for your order!\nReverb Pro (license)\nSubtotal $49.00\nTax $0.00\nOrder total: $49.00\n")),
                       ("musikhaus.eml", kaufmail("Musikhaus Probe <shop@example.de>", "Ihre Bestellung 2026-118",
                                                  "1 x Mischpult MX-12   949,00 €\n4 x XLR-Kabel 10 m   99,96 €\n1 x Kopfhörer   51,04 €\n"
                                                  "Gesamtbetrag 1.100,00 €\nenthaltene MwSt. 19 %   175,63 €\n"))):
        page.set_input_files("#beleg-dateien", files=[{"name": name, "mimeType": "message/rfc822", "buffer": mail}])
        page.wait_for_timeout(1500)
    page.locator("#ausgaben-neu .neu-beleg", has_text="Plugin Shop").locator("[data-act=pruefen]").click()
    page.wait_for_timeout(1500)
    page.mouse.move(5, 890)
    page.screenshot(path=str(ZIEL / "beleg-dollar.png"))
    page.locator("#beleg-schliessen").click()
    page.wait_for_timeout(800)
    page.locator("#ausgaben-neu .neu-beleg", has_text="Musikhaus Probe").locator("[data-act=pruefen]").click()
    page.wait_for_timeout(1500)
    page.click("#teile-an")
    zeilen = page.locator("#teile-zeilen .teil-zeile")
    zeilen.nth(0).locator("[data-t=beschreibung]").fill("Mischpult MX-12")
    zeilen.nth(0).locator("[data-t=kategorie]").select_option("anschaffung")
    zeilen.nth(1).locator("[data-t=beschreibung]").fill("XLR-Kabel")
    zeilen.nth(1).locator("[data-t=kategorie]").select_option("technik")
    zeilen.nth(1).locator("[data-t=betrag]").fill("99,96")
    page.click("#teil-neu")
    zeilen.nth(0).locator("[data-t=betrag]").fill("949,00")
    zeilen.nth(2).locator("[data-t=betrag]").fill("51,04")
    zeilen.nth(2).locator("[data-t=beschreibung]").fill("Kopfhörer für zu Hause")
    zeilen.nth(2).locator("[data-t=privatanteil]").fill("100")
    zeilen.nth(2).locator("[data-t=privatanteil]").dispatch_event("input")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.wait_for_timeout(400)
    page.mouse.move(5, 890)
    page.screenshot(path=str(ZIEL / "beleg-aufteilen.png"))
    page.locator("#beleg-schliessen").click()
    page.wait_for_timeout(800)
    for lieferant in ("Plugin Shop", "Musikhaus Probe"):   # wieder wegräumen, die übrigen Bilder bleiben ohne sie
        page.locator("#ausgaben-neu .neu-beleg", has_text=lieferant).locator("[data-act=pruefen]").click()
        page.wait_for_timeout(1200)
        page.once("dialog", lambda d: d.accept())
        page.locator("#beleg-verwerfen").click()
        page.wait_for_timeout(1500)
    page.wait_for_timeout(5000)     # bis die Meldung unten verschwunden ist
    oeffne(page, "Finanzen", "fahrten")
    page.screenshot(path=str(ZIEL / "fahrten.png"), full_page=True)
    oeffne(page, "Finanzen", "euer")
    page.screenshot(path=str(ZIEL / "euer.png"), full_page=True)
    # seit 1.23: Verfahrensdokumentation, Bewirtung
    page.locator("#vd-karte summary").click()
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('#vd-text').style.maxHeight = '420px'; document.querySelector('#vd-text').style.overflow = 'hidden'")
    page.locator("#vd-karte").screenshot(path=str(ZIEL / "verfahrensdoku.png"))
    page.locator("#vd-karte summary").click()
    page.evaluate(f"oeffneBeleg({BEWIRTUNG})")
    page.wait_for_timeout(1500)
    page.mouse.move(5, 890)
    page.screenshot(path=str(ZIEL / "bewirtung.png"))
    page.click("#beleg-schliessen")
    page.wait_for_timeout(500)
    oeffne(page, "Finanzen", "euer")
    # seit 1.21: Aufbewahrungsfristen und alte Kundendaten
    page.wait_for_timeout(600)
    page.locator("[data-aufb-kunde]").first.check()
    page.dispatch_event("[data-aufb-kunde]", "change")
    page.locator("#aufb-karte").screenshot(path=str(ZIEL / "aufbewahrung.png"))
    page.locator("[data-aufb-kunde]").first.uncheck()
    # seit 1.19: DATEV-Vorschau, An den Steuerberater, Stundenlohn, Ausgaben ohne Beleg
    page.click("#euer-datev")
    page.wait_for_timeout(1200)
    page.locator("#datev-dialog").screenshot(path=str(ZIEL / "datev.png"))
    page.click("[data-dv-knopf=zu]")
    page.click("#euer-stb")
    page.wait_for_timeout(1000)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#stb-dialog").screenshot(path=str(ZIEL / "steuerberater.png"))
    page.click("[data-stb=zu]")
    oeffne(page, "Finanzen", "finanzen")
    page.evaluate("document.querySelector('header').style.visibility = 'hidden'")   # klebende Kopfleiste verdeckt sonst den Titel
    page.locator("#stunden-karte").screenshot(path=str(ZIEL / "stundenlohn.png"))
    page.evaluate("document.querySelector('header').style.visibility = ''")
    oeffne(page, "Finanzen", "ausgaben")
    page.click("#ohne-beleg-filter")
    page.wait_for_timeout(500)
    page.mouse.move(5, 890)
    page.locator("#ausgaben-body").locator("xpath=ancestor::div[contains(@class,'card')]").screenshot(path=str(ZIEL / "ohne-beleg.png"))
    page.click("#ohne-beleg-filter")

    # Absender ändern: Rückfrage zu den noch nicht festgeschriebenen Rechnungen (wird abgebrochen)
    page.click("#einstellungen-btn")
    page.wait_for_timeout(800)
    page.fill("#einstellungen [name=strasse]", "Neuer Weg 9")
    page.click("#einstellungen button[type=submit]")
    page.wait_for_selector("#absender-dialog[open]")
    page.wait_for_timeout(400)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#absender-dialog").screenshot(path=str(ZIEL / "absender.png"))
    page.click("#absender-abbrechen")

    # Abos: zwei fällige Abbuchungen unter „Neu – bitte prüfen“ und die Abo-Liste
    for w in ({"lieferant": "Musikpool Beispiel", "beschreibung": "DJ-Musikpool (Monatsabo)", "betrag": "19,99", "rhythmus": "monatlich",
               "tag": 1, "beginn": date(heute.year, heute.month, 1).isoformat(), "nachtragen": True},
              {"lieferant": "DJ-Software Pro", "beschreibung": "Software-Abo (Jahreslizenz)", "betrag": "119", "rhythmus": "jaehrlich",
               "tag": (heute - timedelta(days=12)).day, "beginn": (heute - timedelta(days=12)).isoformat(), "nachtragen": True},
              {"lieferant": "Promo-Pool Muster", "beschreibung": "Promo-Downloads", "betrag": "4,99", "rhythmus": "vierwochen",
               "beginn": (heute - timedelta(days=3)).isoformat()}):
        assert c.post("/api/abos", json=w | {"kategorie": "musik"}).status_code == 201
    oeffne(page, "Finanzen", "ausgaben")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('#toast').classList.add('hidden'); document.querySelector('header').style.visibility = 'hidden'")
    page.locator("#ausgaben-neu-karte").screenshot(path=str(ZIEL / "abos-faellig.png"))
    page.evaluate("document.querySelector('header').style.visibility = ''")
    page.click("#abos-oeffnen")
    page.wait_for_selector("#abos-dialog[open]")
    page.wait_for_timeout(400)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#abos-dialog").screenshot(path=str(ZIEL / "abos.png"))
    page.click("[data-abos=schliessen]")
    for f in c.get("/api/abos/faellig").get_json():      # für die übrigen Bilder wieder erledigt
        c.post(f"/api/abos/{f['abo_id']}/termine/{f['datum']}", json={"aktion": "ok"})

    # Jahresabschluss des Vorjahres: Assistent (Schritt 1), danach abgeschlossen und „wieder öffnen“
    oeffne(page, "Finanzen", "euer")
    page.select_option("#euer-jahr", str(v))
    page.wait_for_timeout(900)
    page.click("#abschluss-band [data-abschluss=start]")
    page.wait_for_selector("#abschluss-dialog[open]")
    page.wait_for_timeout(600)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#abschluss-dialog").screenshot(path=str(ZIEL / "jahresabschluss.png"))
    page.click("[data-abschluss=schliessen]")
    for a in c.get("/api/ausgaben").get_json():           # wartenden Beleg übernehmen, dann abschließen
        if a["status"] == "neu":
            c.put(f"/api/ausgaben/{a['id']}", json={"uebernehmen": True})
    r = c.post(f"/api/abschluss/{v}", json={"bestaetigt": True})
    assert r.status_code == 201, r.get_json()
    page.reload()
    page.wait_for_timeout(1000)
    oeffne(page, "Finanzen", "euer")
    page.select_option("#euer-jahr", str(v))
    page.wait_for_timeout(1000)
    page.screenshot(path=str(ZIEL / "jahr-abgeschlossen.png"), clip={"x": 0, "y": 0, "width": 1240, "height": 560})
    page.click("#abschluss-band [data-abschluss-oeffnen]")
    page.wait_for_selector("#oeffnen-dialog[open]")
    page.locator("#oeffnen-vorschlaege button", has_text="Beleg nachgereicht").click()
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.wait_for_timeout(300)
    page.locator("#oeffnen-dialog").screenshot(path=str(ZIEL / "jahr-oeffnen.png"))
    page.click("#oeffnen-abbrechen")

    # Verträge (seit 1.13)
    page.evaluate("showTab('vertraege')")
    page.wait_for_timeout(900)
    page.locator("#tab-vertraege .card").first.screenshot(path=str(ZIEL / "vertraege.png"))
    page.evaluate(f"oeffneVertrag({v1})")
    page.wait_for_timeout(1200)
    page.locator("#vertrag").screenshot(path=str(ZIEL / "vertrag.png"))
    page.click("#vertrag [data-vt=zu]")
    page.evaluate("showTab('vertragsvorlage')")
    page.wait_for_timeout(900)
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=str(ZIEL / "vertragsvorlage.png"))
    page.evaluate("showTab('unterlagen')")   # seit 1.20
    page.wait_for_timeout(1200)
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=str(ZIEL / "unterlagen.png"), full_page=True)

    # Vertrag → Rechnung, Bar bezahlt, Kundenakte (seit 1.14)
    page.evaluate("showTab('start')")
    page.wait_for_timeout(1200)
    page.locator("#start [data-ka-start=rechnung]").first.click()
    page.wait_for_timeout(500)
    page.locator("#rv-wahl").screenshot(path=str(ZIEL / "zahlweg.png"))
    page.click("#rv-wahl [data-zahlweg=bar]")
    page.wait_for_timeout(500)
    page.fill("#bar-nr", "0412")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#bar-dialog").screenshot(path=str(ZIEL / "bar-bezahlt.png"))
    page.click("#bar-dialog [data-bar=zu]")
    page.evaluate("showTab('kunden')")
    page.wait_for_timeout(1200)
    page.locator("#tab-kunden .card").nth(1).screenshot(path=str(ZIEL / "kunden.png"))
    page.locator("#tab-kunden [data-akte]", has_text="Musikverein").click()
    page.wait_for_timeout(1000)
    page.locator("#kundenakte").screenshot(path=str(ZIEL / "kundenakte.png"))
    page.click("#kundenakte [data-ka=zu]")

    # seit 1.16: Kunden zusammenführen, Postfach, Handbuch, Unterschrift vor Ort
    page.evaluate("showTab('kunden')")
    page.wait_for_timeout(1200)
    page.click("#dup-oeffnen")
    page.wait_for_timeout(800)
    page.locator("#dup").screenshot(path=str(ZIEL / "zusammenfuehren.png"))
    page.click("#dup [data-dup=zu]")
    page.click("#einstellungen-btn")
    page.wait_for_timeout(900)
    page.click(".eins-nav [data-thema=mail]")
    page.wait_for_timeout(400)
    page.locator("#pf-karte").screenshot(path=str(ZIEL / "postfach.png"))
    page.click(".eins-nav [data-thema=app]")
    page.click("#handbuch-oeffnen")
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelectorAll('#hb-text img').forEach(i => i.loading = 'eager')")
    page.wait_for_timeout(800)
    page.locator("#hb-nav a[href='#kundenakte']").click()
    page.wait_for_timeout(600)
    page.locator("#handbuch").screenshot(path=str(ZIEL / "handbuch.png"))
    page.click("#handbuch [data-hb=zu]")
    page.evaluate("showTab('vertraege')")
    page.wait_for_timeout(1000)
    page.evaluate(f"oeffneUnterschrift(vtState.liste.find(v => v.id === {v2}))")
    page.wait_for_timeout(400)
    page.check("#vt-unterschrift [value=hier]")
    page.click("#vtu-form button[type=submit]")
    page.wait_for_timeout(600)
    for feld, versatz in (("0", 0), ("1", 12)):
        box = page.locator(f"#sign canvas[data-pad='{feld}']").bounding_box()
        x, y = box["x"] + 40, box["y"] + 112
        page.mouse.move(x, y)
        page.mouse.down()
        for i in range(1, 46):
            page.mouse.move(x + i * 6.5, y - 26 * abs(((i + versatz) % 10) - 5) / 5 + (i % 4) * 3)
        page.mouse.up()
    page.locator("#sign").screenshot(path=str(ZIEL / "unterschrift.png"))
    page.click("#sign [data-sign=zu]")

    # Sicherungs-Passwort (seit 1.15): Dialog zum Festlegen, danach die Karte in den Einstellungen
    page.click("#einstellungen-btn")
    page.wait_for_timeout(900)
    page.click(".eins-nav [data-thema=sicherung]")
    page.locator("#sp-box [data-sp-box]").click()
    page.wait_for_timeout(300)
    page.fill("#sp-neu", "Plattenkiste-1987!")
    page.fill("#sp-neu2", "Plattenkiste-1987!")
    page.click("#sp-notiert")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#sp-dialog").screenshot(path=str(ZIEL / "sicherung-passwort.png"))
    page.click("#sp-dialog [data-sp=speichern]")
    page.wait_for_timeout(1500)
    page.locator("#sicherung-btn").click()
    page.wait_for_timeout(500)
    page.fill("#sp-eingabe", "Plattenkiste-1987!")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#sp-laden").screenshot(path=str(ZIEL / "sicherung-laden.png"))
    page.keyboard.press("Escape")
    page.locator("#sp-box").evaluate("e => e.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(300)
    page.locator("#sicherung-btn").locator("xpath=ancestor::div[contains(@class,'card')]").screenshot(path=str(ZIEL / "sicherung.png"))
    with db.connect() as con:   # für die übrigen Bilder wieder ohne Passwort
        con.execute("DELETE FROM einstellungen WHERE schluessel LIKE '_sicherung%'")

    # Handy (seit 1.15): Menüleiste unten
    handy = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="de-DE")
    handy.add_init_script("try { localStorage.setItem('theme','light') } catch (e) {}")
    hp = handy.new_page()
    hp.on("pageerror", lambda e: fehler.append(str(e)))
    hp.goto(URL)
    hp.wait_for_timeout(1500)
    hp.screenshot(path=str(ZIEL / "handy-start.png"))
    hp.click("[data-unten=finanzen]")
    hp.wait_for_timeout(500)
    hp.screenshot(path=str(ZIEL / "handy-menue.png"))
    handy.close()

    # Einrichtungs-Assistent (seit 1.19.12) – Schritt „Absender“ mit den Beispieldaten
    page.evaluate("showTab('start')")
    page.wait_for_timeout(800)
    page.evaluate("einrichtungStarten()")
    page.wait_for_timeout(900)
    page.click("#einrichtung [data-ein=weiter]")
    page.wait_for_timeout(800)
    page.screenshot(path=str(ZIEL / "einrichtung.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(1200)

    # Rundgang und Schnellsuche (seit 1.12)
    page.evaluate("document.querySelector('#tour-frage').showModal()")
    page.wait_for_timeout(300)
    page.locator("#tour-frage").screenshot(path=str(ZIEL / "rundgang-frage.png"))
    page.click("#tour-frage [data-frage=los]")
    page.wait_for_timeout(500)
    for _ in range(3):
        page.click(".tour-karte [data-tour=weiter]")
        page.wait_for_timeout(600)
    page.screenshot(path=str(ZIEL / "rundgang.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    page.keyboard.press("Control+k")
    page.wait_for_timeout(800)
    page.keyboard.type("hochzeit")
    page.wait_for_timeout(400)
    page.screenshot(path=str(ZIEL / "suche.png"))
    page.keyboard.press("Escape")

    # Nachfrage zu einem Angebot ohne Antwort (seit 1.11)
    page.evaluate("showTab('start')")
    page.wait_for_timeout(1000)
    page.locator("#start [data-start=nachfragen]").first.click()
    page.wait_for_timeout(700)
    page.locator("#nachfrage").screenshot(path=str(ZIEL / "nachfrage.png"))
    page.keyboard.press("Escape")

    # Rechnungseditor mit Bestandskunde und zwei Positionen
    ctx2 = browser.new_context(viewport={"width": 1240, "height": 1180}, device_scale_factor=2, locale="de-DE")
    ctx2.add_init_script("try { localStorage.setItem('theme','light') } catch (e) {}")
    ctx2.add_init_script("document.addEventListener('DOMContentLoaded', () => document.head.insertAdjacentHTML('beforeend', '<style>.eins-aktionen { position: static !important; }</style>'))")
    page = ctx2.new_page()
    page.on("pageerror", lambda e: fehler.append(str(e)))
    page.goto(URL)
    page.wait_for_timeout(1000)
    oeffne(page, "Rechnungen", "neu")
    page.fill("#k-name", "Anna")
    page.wait_for_timeout(600)
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    erste = page.locator("#positionen .pos").nth(0)
    erste.locator(".tb").select_option(label="Hochzeit")
    erste.locator(".von").fill("17:00")
    erste.locator(".bis").fill("02:00")
    erste.locator(".lieferdatum").fill(d(-2))
    erste.locator(".preis").fill("960")
    page.click("#pos-add")
    zweite = page.locator("#positionen .pos:not(.zuschlag)").nth(1)   # an einem Feiertag kommt ein Zuschlag dazu (seit 1.22)
    zweite.locator(".tb").select_option(value="frei")
    zweite.locator(".beschreibung").fill("Fahrtkosten")
    zweite.locator(".preis").fill("60")
    page.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0)")
    page.mouse.move(5, 1100)
    page.wait_for_timeout(400)
    page.screenshot(path=str(ZIEL / "rechnungseditor.png"))
    # Preis-Spickzettel und Anzahlungsrechnung (seit 1.11)
    erste.locator(".spick").evaluate("e => e.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(200)
    erste.locator(".spick").screenshot(path=str(ZIEL / "spickzettel.png"))
    page.locator("#rechnungsart-box label", has_text="Anzahlungsrechnung").click()
    page.wait_for_timeout(400)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.locator("#positionen").locator("xpath=ancestor::div[contains(@class,'card')]").screenshot(path=str(ZIEL / "anzahlung.png"))
    page.locator("#rechnungsart-box label", has_text="Normale Rechnung").click()
    page.wait_for_timeout(300)
    page.click("#nl-add")
    page.fill("#nl-text", "Stammkundenrabatt")
    page.evaluate("document.activeElement && document.activeElement.blur()")
    page.wait_for_timeout(300)
    page.locator("#positionen").locator("xpath=ancestor::div[contains(@class,'card')]").screenshot(path=str(ZIEL / "nachlass.png"))
    # E-Rechnung (seit 1.15): Verein als Kunde → Haken automatisch gesetzt
    page.evaluate("neueRechnung()")
    page.wait_for_timeout(900)
    page.fill("#k-name", "Sportverein")
    page.wait_for_timeout(600)
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    page.wait_for_timeout(500)
    page.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0)")
    page.locator("#tab-neu .grid2").first.screenshot(path=str(ZIEL / "erechnung.png"))
    # seit 1.27: XRechnung für eine Behörde mit Leitweg-ID (nicht gespeichert)
    page.evaluate("neueRechnung()")
    page.wait_for_timeout(900)
    page.fill("#k-name", "Stadt Musterstadt – Kulturamt")
    page.fill("#k-strasse", "Rathausplatz 1"); page.fill("#k-plz", "12345"); page.fill("#k-ort", "Musterstadt")
    page.fill("#k-leitweg", "04011000-1234512345-06")
    page.locator("#k-name").dispatch_event("input")
    page.wait_for_timeout(500)
    page.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0)")
    page.locator("#tab-neu .grid2").first.screenshot(path=str(ZIEL / "xrechnung.png"))

    # seit 1.19.3: ältere Belege neu ausgelesen (zum Schluss – die zusätzlichen Ausgaben sollen auf keinem anderen Bild stehen)
    import belege_muster as bm
    for name, daten, alt_lieferant, alt_text in (
            ("Funknetz.pdf", bm.telefon(), "Funknetz Beispiel GmbH, Postfach 1000, 33333 Sendestadt", "Ihre Rechnung für Oktober 2026"),
            ("Licht.pdf", bm.ohne_rechtsform(), "Lichttechnik Probe · Inh. Jana Probe · Lampenweg 2 · 11111 Leuchtdorf", "")):
        import io
        a = c.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(daten), name)]}, content_type="multipart/form-data").get_json()["neu"][0]
        with db.connect() as con:      # so, wie eine ältere Version den Beleg gelesen hätte
            e = json.loads(con.execute("SELECT erkannt_json FROM ausgaben WHERE id = ?", (a["id"],)).fetchone()[0])
            e.update(lieferant=alt_lieferant, beschreibung=alt_text)
            con.execute("UPDATE ausgaben SET lieferant = ?, beschreibung = ?, kategorie = 'sonstiges', erkannt_json = ? WHERE id = ?",
                        (alt_lieferant, alt_text, json.dumps(e), a["id"]))
        assert c.put(f"/api/ausgaben/{a['id']}", json={"uebernehmen": True}).status_code == 200
    finanzen.nachlesen()
    oeffne(page, "Finanzen", "ausgaben")
    page.click("#nachgelesen-ansehen")
    page.wait_for_timeout(800)
    page.locator("#nachgelesen-dialog").screenshot(path=str(ZIEL / "belege-nachgelesen.png"))
    browser.close()

print("Bilder in", ZIEL, "– JavaScript-Fehler:", fehler or "keine")
# seit 1.16: Handbuch in der App aus README und Bildern (docs/handbuch.py – nicht das gleichnamige Modul der App)
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("handbuch_erzeugen", Path(__file__).resolve().parent / "handbuch.py")
_hb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hb)
_hb.erzeugen()
# seit 1.27.5: Flyer für DJ-Kollegen (DJ-Office-Studio-Flyer.pdf im Hauptordner) mit den neuen Bildern
_spec = importlib.util.spec_from_file_location("flyer_erzeugen", Path(__file__).resolve().parent / "flyer" / "flyer.py")
_fl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fl)
_fl.main()
sys.exit(1 if fehler else 0)
