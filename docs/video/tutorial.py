"""Video-Tutorial (seit 1.30): das ganze Programm Kapitel für Kapitel – nur erfundene Daten.

Startet die App mit leerem Datenordner (Port 8796), klickt sie mit Playwright durch (Untertitel, Kapitelkarten, Mauszeiger,
grüner Rahmen um das, was gerade erklärt wird) und schreibt
    DJ-Office-Studio-Tutorial.mp4            (im Hauptordner wie der Flyer; H.264, 1280×800, mit Sprecher)
    docs/seite/tutorial-kapitel.json         (Kapitel mit Startsekunde – für die Sprungmarken auf der Webseite)
    docs/bilder/tutorial-video.png           (Vorschaubild mit Play-Knopf)
Das Schnelleinstieg-Video (aufnahme.py) bleibt davon unberührt.

Der Sprecher ist Piper (Stimme „Thorsten“, läuft lokal – kein Text verlässt den Rechner). Stimme und gesprochene Sätze liegen
in docs/video/.stimme (nicht im Repo); die Stimme wird beim ersten Mal von Hugging Face (rhasspy/piper-voices) geladen.

    pip install playwright imageio-ffmpeg pypdfium2 piper-tts && python -m playwright install chromium
    PROBE=1 python docs/video/tutorial.py    # schnell durchklicken ohne Video – prüft die Abläufe und spricht alle Sätze vor
    python docs/video/tutorial.py            # Aufnahme (Sätze kommen dann aus dem Cache, das Bild stockt nicht)
    OHNE_STIMME=1 …                          # stumm wie das Schnelleinstieg-Video
"""
import io
import json
import os
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIEL_VIDEO = ROOT / "DJ-Office-Studio-Tutorial.mp4"
ZIEL_KAPITEL = ROOT / "docs" / "seite" / "tutorial-kapitel.json"
ZIEL_BILD = ROOT / "docs" / "bilder" / "tutorial-video.png"
PROBE = bool(os.environ.get("PROBE"))
STIMME_ORDNER = Path(os.environ.get("DJOS_STIMME_ORDNER") or Path(__file__).resolve().parent / ".stimme")
STIMME = "de_DE-thorsten-high"
HIER = Path(tempfile.mkdtemp(prefix="djos-tutorial-"))
d = tempfile.mkdtemp(prefix="djos-tutorial-daten-")
os.environ["DATA_DIR"] = d
os.environ["OPTIONS_PATH"] = d + "/o.json"
sys.path.insert(0, str(ROOT / "rechnungen" / "app"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import db, main  # noqa: E402,E401
db.DATA_DIR = d; db.DB_PATH = d + "/rechnungen.db"; main.OPTIONS_PATH = d + "/o.json"; main.DESKTOP = False  # noqa: E702
import waehrung; waehrung.NETZ = False  # noqa: E401,E702
import finanzen; finanzen.HINTERGRUND = False  # noqa: E401,E702
import strecken  # noqa: E402 – im Video nie den Kartendienst im Internet fragen


def _ohne_netz(url, ssl_kontext=None):
    raise strecken.StreckenFehler("im Video ohne Kartendienst")


strecken._laden = _ohne_netz
db.init()
db.save_settings({"_uebernommen": True, "_rundgang_anbieten": False, "_einrichtung_anbieten": True,
                  "_hinweis_bestaetigt": main.HINWEIS_VERSION, "_neu_gesehen": main.APP_VERSION, "pdf_ordner": d + "/pdf"})
c = main.app.test_client(); c.environ_base["HTTP_X_DJOS"] = "1"
PORT = 8796
from waitress import serve  # noqa: E402
threading.Thread(target=lambda: serve(main.app, host="127.0.0.1", port=PORT, _quiet=True, threads=6), daemon=True).start()
time.sleep(1.5)

import belege_muster  # noqa: E402 – erfundene Belege aus den Tests
from film import OVERLAY, W, H, Film, Stimme, pdf_bild, tonspur  # noqa: E402


def stimme_laden():
    if os.environ.get("OHNE_STIMME"):
        return None
    modell = STIMME_ORDNER / f"{STIMME}.onnx"
    if not modell.exists():
        STIMME_ORDNER.mkdir(parents=True, exist_ok=True)
        basis = "https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/thorsten/high/"
        for endung in (".onnx", ".onnx.json"):
            urllib.request.urlretrieve(basis + STIMME + endung, STIMME_ORDNER / (STIMME + endung))
    return Stimme(modell, STIMME_ORDNER / "saetze")

HEUTE = date.today()
Y = HEUTE.year
ADR = {"strasse": "Lindenweg 12", "plz": "12345", "ort": "Musterstadt"}


def tag(n):
    return (HEUTE + timedelta(days=n)).isoformat()


def ok(r, *codes):
    assert r.status_code in (codes or (200, 201)), (r.status_code, r.get_json(silent=True))
    return r.get_json(silent=True)


def daten_im_hintergrund():
    """Nach der Einrichtung: ein Jahr Geschäft – damit jede Seite etwas zu zeigen hat."""
    liste = {"leistungen": [{"name": "Hochzeit", "art": "grund", "preis": 900, "stunden": 6, "weitere": 90},
                            {"name": "Geburtstag", "art": "grund", "preis": 550, "stunden": 5, "weitere": 75},
                            {"name": "Firmenfeier", "art": "grund", "preis": 650, "stunden": 5, "weitere": 80},
                            {"name": "Kofferjob", "art": "fest", "preis": 350}],
             "extras": [{"name": "Lichtpaket", "preis": 150, "je": "pauschal", "wahl": True},
                        {"name": "Nebelmaschine", "preis": 60, "je": "pauschal", "wahl": True}],
             "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50},
                            {"name": "Sonntag", "art": "wochentag", "wert": "6", "prozent": 15}],
             "anfahrt": {"satz": 0.5, "frei_km": 20, "hin_rueck": True}}
    db.save_settings({**db.get_settings(), "belege_ordner": ""})   # im Video kein Belege-Ordner (sonst Hinweis „nicht gefunden“)
    ok(c.put(f"/api/preislisten/{Y}", json={"liste": liste}))
    ok(c.put(f"/api/preislisten/{Y + 1}", json={"liste": liste}))
    # Rechnungsposten: Kofferjob braucht kaum Aufbau
    for t in c.get("/api/textbausteine").get_json():
        if t["titel"].lower().startswith("koffer"):
            c.put(f"/api/textbausteine/{t['id']}", json={**t, "aufwand_aufbau": 0.25, "aufwand_abbau": 0.25})
    nr = 0
    feiern = [("01-24", "Club Nord GmbH", "Firmenfeier", 680, "Hafenstraße 4"), ("03-14", "Anna Beispiel", "Geburtstag", 625, "Rosenweg 3"),
              ("04-26", "Lena Muster", "Hochzeit", 1170, "Kirchplatz 1"), ("05-30", "Tim Erfunden", "Geburtstag", 590, "Bahnhofstraße 9"),
              ("06-21", "Sophie Probe", "Hochzeit", 1260, "Am Anger 7"), ("07-19", "Gasthof Beispiel", "Firmenfeier", 720, "Dorfstraße 2"),
              ("08-23", "Paul Beispiel", "Hochzeit", 1080, "Wiesenweg 5"), ("09-13", "Club Nord GmbH", "Firmenfeier", 760, "Hafenstraße 4"),
              ("10-31", "Club Nord GmbH", "Firmenfeier", 820, "Hafenstraße 4")]
    for t, name, anlass, preis, strasse in feiern:
        nr += 1
        r = ok(c.post("/api/rechnungen", json={"nummer": f"{nr:03d}", "datum": f"{Y}-{t}", "kunde": {"name": name, **ADR, "strasse": strasse},
                                               "zahlungsbedingung": "Bitte innerhalb von 8 Tagen überweisen.", "fahrt_erfassen": False,
                                               "positionen": [{"beschreibung": f"DJ – Tätigkeit {anlass} – 19:00 Uhr bis 1:00 Uhr",
                                                               "lieferdatum": f"{Y}-{t}", "preis": preis}]}))
        c.patch(f"/api/rechnungen/{r['id']}/bezahlt", json={"bezahlt": True})
        c.put(f"/api/rechnungen/{r['id']}/bezahlt_am", json={"bezahlt_am": f"{Y}-{t}"})
        c.post("/api/fahrten", json={"datum": f"{Y}-{t}", "anlass": anlass, "ziel": f"{strasse}, 12345 Musterstadt", "km_einfach": 18 + nr * 3, "rechnung_id": r["id"]})
    # eine überfällige und eine frische offene Rechnung
    for tage, name, anlass, preis in ((-40, "Markus Säumig", "Geburtstag", 640), (-5, "Clara Beispiel", "Hochzeit", 1150)):
        nr += 1
        ok(c.post("/api/rechnungen", json={"nummer": f"{nr:03d}", "datum": tag(tage), "kunde": {"name": name, **ADR},
                                           "zahlungsbedingung": "Bitte innerhalb von 14 Tagen überweisen.", "fahrt_erfassen": False,
                                           "positionen": [{"beschreibung": f"DJ – Tätigkeit {anlass} – 20:00 Uhr bis 2:00 Uhr",
                                                           "lieferdatum": tag(tage), "preis": preis}]}))
    db.save_settings({**db.get_settings(), "startnummer": nr + 1})
    # Angebote
    for tage, name, anlass, preis in ((-20, "Familie Erfunden", "Geburtstag", 610), (-3, "Hotel Beispiel", "Firmenfeier", 900)):
        ok(c.post("/api/angebote", json={"nummer": f"A-{Y}-{tage * -1:02d}", "datum": tag(tage), "gueltig_bis": tag(tage + 30),
                                         "kunde": {"name": name, **ADR}, "positionen": [{"beschreibung": f"DJ – {anlass} 19:00 bis 1:00 Uhr", "preis": preis}]}))
    # zwei Feiern mit Vertrag – für „Deine Feiern“ auf der Startseite
    v = ok(c.post("/api/vertraege", json={}))["vertrag"]["id"]
    c.put(f"/api/vertraege/{v}", json={"kunde": {"name": "Jana Beispiel", **ADR}, "anlass": "Hochzeit", "datum": tag(24), "von": "18:00", "bis": "02:00", "gage": 1200})
    c.post(f"/api/vertraege/{v}/status", json={"status": "verschickt"})
    v = ok(c.post("/api/vertraege", json={}))["vertrag"]["id"]
    c.put(f"/api/vertraege/{v}", json={"kunde": {"name": "Oskar Probe", **ADR}, "anlass": "Geburtstagsfeier", "datum": tag(-4), "von": "19:00", "bis": "01:00", "gage": 620})
    c.post(f"/api/vertraege/{v}/unterschrieben", data={"weg": "vorort", "am": tag(-30)}, content_type="multipart/form-data")
    # Ausgaben übers Jahr
    for t, lief, betrag, kat, was in (("01-20", "Musikpool Beispiel", "29,90", "musik", "Musikpool Januar"),
                                      ("02-11", "Technikhaus Muster", "189,00", "technik", "Funkmikrofon"),
                                      ("03-05", "Druckerei Beispiel", "45,00", "werbung", "Visitenkarten"),
                                      ("05-11", "Technikhaus Muster", "64,90", "technik", "Kabel und Adapter"),
                                      ("06-02", "Versicherung Muster AG", "118,00", "versicherung", "Betriebshaftpflicht"),
                                      ("08-02", "Musikpool Beispiel", "29,90", "musik", "Musikpool August"),
                                      ("09-18", "Tankstelle Beispiel", "72,40", "reise", "Tanken für Auftritt"),
                                      ("11-03", "Bürobedarf Probe", "23,80", "buero", "Druckerpapier und Toner")):
        c.post("/api/ausgaben", json={"belegdatum": f"{Y}-{t}", "bezahlt_am": f"{Y}-{t}", "lieferant": lief, "beschreibung": was,
                                      "betrag": betrag, "kategorie": kat, "notiz": ""})
    c.post("/api/abos", json={"lieferant": "Musikpool Beispiel", "betrag": "29,90", "rhythmus": "monatlich", "kategorie": "musik",
                              "beginn": f"{Y}-01-20", "laufzeit_monate": 12, "frist_anzahl": 1, "frist_einheit": "monate"})
    c.post("/api/anlagen", json={"bezeichnung": "DJ-Controller", "anschaffung_am": f"{Y}-02-20", "kosten": "1299", "nutzungsdauer": 5})
    c.post("/api/unterlagen", data={"datei": (io.BytesIO(belege_muster.pdf(["Gewerbeanmeldung (Muster)", "Max Beispiel"])), "Gewerbeanmeldung.pdf"),
                                    "titel": "Gewerbeanmeldung", "bereich": "gewerbe", "datum": f"{Y - 3}-03-01"}, content_type="multipart/form-data")


# ---------------------------------------------------------------- Aufnahme
from playwright.sync_api import sync_playwright  # noqa: E402

KAPITEL = ["Einrichtung", "Rundgang durch die App", "Kunden & Rechnungsposten", "Preiskalkulator", "Angebote", "Verträge",
           "Rechnungen", "Zahlungen & Mahnungen", "Ausgaben & Belege", "Anschaffungen & Fahrten", "Finanzen & Steuer",
           "EÜR & Export", "Unterlagen", "Einstellungen & Sicherung", "Handy & Hilfe"]

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", args=["--lang=de-DE"], env={**os.environ, "LANG": "de_DE.UTF-8", "LC_ALL": "de_DE.UTF-8", "LANGUAGE": "de"})
    opt = dict(viewport={"width": W, "height": H}, device_scale_factor=1, locale="de-DE", timezone_id="Europe/Berlin")
    if not PROBE:
        opt.update(record_video_dir=str(HIER / "roh"), record_video_size={"width": W, "height": H})
    ctx = b.new_context(**opt)
    ctx.add_init_script(OVERLAY)
    t0 = time.monotonic()                              # die Videoaufnahme beginnt mit der Seite
    pg = ctx.new_page()
    fehler = []
    pg.on("pageerror", lambda e: fehler.append(str(e)))
    pg.on("dialog", lambda dlg: dlg.accept())          # confirm() der App – im Video immer „OK“
    f = Film(pg, HIER, start=t0, stimme=stimme_laden())
    f.probe = PROBE
    if PROBE:
        echt = f.warte
        f.warte = lambda s: echt(min(s, 0.35))
    nr = iter(range(1, 99))

    def kapitel(name, worum, dauer=3.2):
        n = next(nr)
        f.kapitel(n, name, worum, dauer)
        if PROBE:
            pg.screenshot(path=str(HIER / f"k{n:02d}.png"))

    pg.set_content('<html><body style="margin:0;background:#0d0f0e"></body></html>')
    pg.evaluate(OVERLAY)
    f.titel('DJ Office <span>Studio</span>', "Das komplette Video-Tutorial", 3.5,
            sprich="Willkommen bei DJ Office Studio! In diesem Tutorial zeige ich dir das ganze Programm, Kapitel für Kapitel.")
    f.titel("Das erwartet dich", "", 7, liste=KAPITEL,
            sprich="Wir fangen mit der Einrichtung an und gehen dann einmal durch alles: von Angeboten über Verträge und Rechnungen "
                   "bis zu Ausgaben, Finanzen, Steuer und Datensicherung. Auf der Webseite kannst du jedes Kapitel direkt anspringen.")
    pg.goto(f"http://127.0.0.1:{PORT}/")
    pg.wait_for_selector("#einrichtung[open]", timeout=15000)
    f.warte(0.6)

    # ================================================================ 1 Einrichtung
    kapitel("Einrichtung", "Beim ersten Start fragt die App das Wichtigste ab – alles lässt sich später ändern")
    f.text("Die Einrichtung führt dich Schritt für Schritt", "Du kannst sie jederzeit unter ⚙ Einstellungen → Über die App wiederholen", 3.5)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Deine Angaben als Absender", "Sie stehen auf jeder Rechnung, jedem Angebot und jedem Vertrag")
    f.tippe("#ein-form [name=name]", "Max Beispiel")
    f.tippe("#ein-form [name=strasse]", "Musterweg 1")
    f.tippe("#ein-form [name=plz_ort]", "12345 Musterstadt")
    f.tippe("#ein-form [name=telefon]", "0170 1234567", 1.0)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Kleinunternehmer oder mit Umsatzsteuer?", "Die App druckt den passenden Hinweis – und rechnet Steuer und EÜR richtig")
    f.klick('#ein-form [name=kleinunternehmer][value=ja]', 0.4)
    f.tippe("#ein-form [name=steuernummer]", "12/345/67890", 1.2)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Bankverbindung – auf Wunsch mit QR-Code", "Der Kunde scannt ihn mit seiner Banking-App, Betrag und Verwendungszweck sind schon drin")
    f.tippe("#ein-form [name=iban]", "DE89 3704 0044 0532 0130 00")
    f.klick("#ein-form [name=girocode]", 1.2)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Rechnungs- und Angebotsnummern", "Mach dort weiter, wo du bisher aufgehört hast – das Format (z. B. RE-2027-001) stellst du später ein", 3.2,
           sprich="Rechnungs- und Angebotsnummern. Mach dort weiter, wo du bisher aufgehört hast. Ein eigenes Format, zum Beispiel mit Jahreszahl, stellst du später ein.")
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Wie sollen deine PDFs aussehen?", "Vier Stile – Farbe und Logo kannst du später in den Einstellungen ergänzen")
    for stil in ("klassisch", "kraeftig", "farbig", "klassisch"):
        f.klick(f"#ein-form [data-stil={stil}]", 0.7)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Fahrten zu deinen Auftritten", "Die App berechnet die Strecke und bucht die Kilometerpauschale für deine Steuer", 3.0)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Ablage der PDFs", "Ein Ordner für Kopien – auf Wunsch gehen Rechnungen auch an Paperless", 3.0)
    f.klick("[data-ein=weiter]", 1.0)
    f.text("Fertig eingerichtet!", "", 1.8)
    f.klick("[data-ein=ohne]" if pg.locator("[data-ein=ohne]").is_visible() else "[data-ein=weiter]", 1.0)
    f.schliesse_dialoge()
    daten_im_hintergrund()
    pg.reload(); pg.wait_for_load_state("networkidle")
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    f.warte(0.8)

    # ================================================================ 2 Rundgang
    kapitel("Rundgang durch die App", "Startseite, Menü, Suche und Hell/Dunkel")
    f.text("Für das Video haben wir ein Jahr mit erfundenen Daten gefüllt", "Alle Namen und Beträge sind ausgedacht", 3.2)
    f.zeige(".start-kopf", "Die Startseite: was heute wichtig ist", "Überfällige Rechnungen, Angebote ohne Antwort, Fristen – ein Klick führt hin", 4.5)
    f.zeige(".start-strecke", "Deine Feiern auf einen Blick", "Je Feier Angebot, Vertrag, Rechnung und Zahlung – was fehlt oder zu spät ist, ist markiert", 4.5, block="start")
    f.nach_oben()
    f.zeige("nav", "Links das Menü", "Rechnungen, Angebote und Verträge oben – darunter Finanzen und deine Stammdaten", 4.0, block="start")
    f.klick("#leiste-knopf", 1.2)
    f.text("Mit diesem Knopf klappst du das Menü auf oder zu", "Praktisch in Home Assistant, wenn wenig Platz ist", 2.6)
    f.klick("#leiste-knopf", 1.0)
    f.klick("#suche-knopf", 0.6)
    f.text("Die Schnellsuche findet alles", "Rechnungen, Angebote, Kunden, Belege, Unterlagen – und sogar Seiten der App")
    f.pg.locator("#suche-eingabe").press_sequentially("Club Nord", delay=90)
    f.warte(3.0)
    pg.keyboard.press("Escape"); f.warte(0.5)
    f.klick("#theme-toggle", 1.4)
    f.text("Hell oder dunkel – ganz wie du magst", "", 2.4)
    f.klick("#theme-toggle", 1.0)
    f.text_weg()

    # ================================================================ 3 Stammdaten
    kapitel("Kunden & Rechnungsposten", "Deine Stammdaten – einmal anlegen, überall wiederverwenden")
    f.tab("kunden", 1.5)
    f.text("Alle Kunden mit Umsatz und Feiern", "Kunden entstehen automatisch, sobald du ein Angebot oder eine Rechnung schreibst", 3.5)
    f.klick("#tab-kunden [data-akte]", 1.6)
    f.text("Die Kundenakte: alles zu einem Kunden", "Angebote, Verträge, Rechnungen, Notizen – und wie viel er dir bisher gebracht hat", 4.5)
    f.schliesse_dialoge()
    f.tab("textbausteine", 1.5)
    f.text("Rechnungsposten: deine Anlässe mit fertigem Text", "Hochzeit, Geburtstag, Kofferjob … – mit Preis und Zeitaufwand für Auf- und Abbau", 4.5)
    f.tab("zahlungsbedingungen", 1.2)
    f.text("Zahlungsbedingungen zum Auswählen", "z. B. 8 Tage, 14 Tage – oder „bis 7 Tage nach der Feier“", 3.5)

    # ================================================================ 4 Preiskalkulator
    kapitel("Preiskalkulator", "Deine Preise je Jahr – nur für dich, Angebote und Rechnungen schlagen sie vor")
    f.tab("preise", 1.5)
    f.zeige("#kalk-leistungen", "Leistungen: Grundpreis mit Stunden, Stundenpreis oder Festpreis", "Überstunden rechnet die App selbst dazu", 4.5)
    f.zeige("#kalk-extras", "Extras wie Lichtpaket oder Nebelmaschine", "Im Angebot stehen sie zum Ankreuzen", 3.5)
    f.zeige("#kalk-zuschlaege", "Zuschläge für besondere Termine", "Silvester, Sonntag, Feiertage – kommen automatisch dazu, wenn das Datum passt", 4.0)
    f.zeige("#kalk-anfahrt", "Anfahrt: Preis je Kilometer und Freikilometer", "Die Strecke berechnet die App aus der Adresse", 3.5)
    f.nach_oben()
    f.zeige("#kalk-ab-monat", "Neue Preise gelten ab …", "z. B. ab März – eine Feier im Februar bekommt noch die alten Preise", 3.8)
    if pg.locator("#pb-oeffnen").is_visible():
        f.klick("#pb-oeffnen", 1.2)
        f.text("Das Preisblatt für Kunden", "Du wählst, was draufsteht – als PDF im Stil deiner Rechnungen", 3.5)
        f.klick("#pb-zu", 0.6)

    # ================================================================ 5 Angebote
    kapitel("Angebote", "In Sekunden zum Angebot – per Mail oder WhatsApp verschicken")
    f.tab("preise", 0.8)
    f.text("Am schnellsten geht's mit dem Schnell-Angebot")
    f.klick("#kalk-karte [data-schnell]", 0.8)
    pg.fill("#sa-datum", f"{Y + 1}-06-20"); pg.locator("#sa-datum").dispatch_event("change"); f.warte(0.4)
    f.waehle("#sa-leistung", "Hochzeit")
    f.setze("#sa-von", "18:00"); f.setze("#sa-bis", "02:00", 0.5)
    f.klick("#sa-extras input", 0.8)
    f.text("Datum, Leistung, Uhrzeiten – der Preis kommt aus deiner Liste", "Acht Stunden statt sechs: zwei Überstunden rechnet die App dazu", 3.5)
    f.klick("#sa-ok", 1.5)
    f.text("Im Editor nur noch den Kunden eintragen", "Bekannte Kunden schlägt die App beim Tippen vor")
    f.tippe("#k-name", "Sophie Erfunden")
    f.tippe("#k-strasse", "Lindenweg 12")
    f.tippe("#k-plz", "12345")
    f.tippe("#k-ort", "Musterstadt", 0.6)
    f.zeige("#positionen", "Die Positionen stehen schon da", "Das Lichtpaket ist eine Wahl-Position: im PDF „optional“, nicht in der Summe", 4.0)
    f.klick("#btn-speichern", 2.0)
    for p in ctx.pages[1:]:
        p.close()
    angebot = max(c.get("/api/angebote").get_json(), key=lambda a: a["id"])
    f.text("Das Angebot als PDF", "Im Stil, den du bei der Einrichtung gewählt hast")
    f.bild(pdf_bild(PORT, f"angebote/{angebot['id']}/pdf", str(HIER / "angebot.png")), 4.5)
    f.tab("angebote", 1.4)
    f.zeige("#angebote-offen", "Offene Angebote mit Ablaufdatum", "Nach einer Woche ohne Antwort erinnert die App ans Nachfragen", 4.0)
    f.klick(f"#angebote-offen tr[data-id='{angebot['id']}'] [data-act=senden]", 1.2)
    f.text("Verschicken: per Mail direkt aus der App, per WhatsApp oder als Download", "Die Texte dafür stellst du einmal in den Einstellungen ein", 4.5)
    f.schliesse_dialoge()

    # ================================================================ 6 Verträge
    kapitel("Verträge", "Aus dem Angebot wird ein Booking-Vertrag – unterschreiben geht auch mit dem Finger")
    f.tab("vertraege", 1.2)
    f.klick("#vt-neu-knopf", 1.0)
    f.text("Zu welchem Angebot?", "Alle Angaben übernimmt der Vertrag von dort")
    f.klick(f"#vt-wahl [data-wahl-id='{angebot['id']}']", 1.2)
    if pg.locator("#wahl-dialog[open]").count():
        f.text("Was hat der Kunde gebucht?", "Wahl-Positionen aus dem Angebot hakst du hier an")
        f.klick("#wahl-dialog input[type=checkbox]", 0.8)
        f.klick("#wahl-ok", 1.5)
    pg.wait_for_selector("#vertrag[open]", timeout=10000)
    f.warte(1.0)
    f.text("Der Vertrag mit allen Abschnitten", "Verpflegung, Ersatz-DJ, GEMA, Haftung – links anpassen, rechts die Vorschau", 4.5)
    f.zeige("#vt-zahlung", "Zahlung: mit Anzahlung oder alles nach der Feier", "Mit Anzahlung schreibt die App zuerst die Anzahlungsrechnung – hier ohne", 3.0)
    f.waehle("#vt-zahlung", "Ohne Anzahlung, per Rechnung", 1.5)
    f.schliesse_dialoge()
    pg.evaluate("ladeVertraege()"); f.warte(1.0)
    vid = max(v["id"] for v in c.get("/api/vertraege").get_json())
    f.klick(f"#vt-body tr[data-id='{vid}'] [data-vt-act=unterschrieben]", 1.0)
    f.text("Unterschrieben – auf Papier, per Mail oder direkt hier auf dem Gerät")
    f.klick("#vt-unterschrift [value=hier]", 0.6)
    f.klick("#vt-unterschrift [type=submit]", 1.2)
    f.text("Kunde und DJ unterschreiben mit dem Finger (oder der Maus)", "Die Unterschriften kommen ins Vertrags-PDF")
    pads = pg.locator("#sign canvas")
    for i in range(pads.count()):
        sel = f"#sign canvas >> nth={i}"
        f.zeichne(sel, [(.1, .65), (.2, .35), (.3, .7), (.42, .3), (.55, .68), (.65, .4), (.78, .62), (.9, .45)])
    f.klick("#sign-ok", 2.0)
    f.text("Der Vertrag ist unterschrieben", "Nach der Feier wird daraus mit einem Klick die Rechnung", 3.5)

    # ================================================================ 7 Rechnungen
    kapitel("Rechnungen", "Vom Vertrag zur Rechnung – oder ganz neu im Editor")
    f.tab("vertraege", 1.0)
    f.klick(f"#vt-body tr[data-id='{vid}'] [data-vt-act=oeffnen] >> nth=0", 1.4)
    f.text("Im unterschriebenen Vertrag: → Rechnung")
    f.klick("#vt-zur-rechnung", 1.8)
    f.text("Die Rechnung ist schon ausgefüllt", "Kunde, Anlass, Uhrzeiten und Preis kommen aus dem Vertrag", 3.5)
    f.zeige("#veranstaltung-karte", "Veranstaltung & Fahrt", "Aus der Adresse berechnet die App die Kilometer für deine Steuer", 3.5)
    f.zeige("#positionen", "Die Positionen", "Mit ＋ Anfahrt, ＋ Extra und ＋ Nachlass ergänzt du, was dazukommt", 3.8)
    if pg.locator("#anfahrt-add").is_visible():
        f.klick("#anfahrt-add", 1.0)
        if pg.locator("#anfahrt-dialog[open]").count():
            f.text("Anfahrt: Kilometer von der Karte oder von Hand", "Der Preis kommt aus deinem Preiskalkulator")
            f.setze("#anf-km", "45", 1.2)
            f.klick("#anf-ok", 1.0)
    f.zeige(".spickzettel, #spickzettel, [class*=spick]", "Der Preis-Spickzettel kennt deine Preisliste", "", 3.0) if pg.locator(".spickzettel, #spickzettel, [class*=spick]").count() else None
    f.klick("#btn-speichern", 2.0)
    for p in ctx.pages[1:]:
        p.close()
    rid = max(r["id"] for r in c.get("/api/rechnungen").get_json())
    f.text("Die fertige Rechnung – mit QR-Code zum Bezahlen", "Alle Pflichtangaben stehen drauf, auf Wunsch auch als E-Rechnung (ZUGFeRD)")
    f.bild(pdf_bild(PORT, f"rechnungen/{rid}/pdf", str(HIER / "rechnung.png")), 5.0)
    f.text_weg()

    # ================================================================ 8 Zahlungen & Mahnungen
    kapitel("Zahlungen & Mahnungen", "Wer hat bezahlt, wer nicht – und was tun, wenn's hakt")
    f.tab("liste", 1.4)
    f.zeige("#offen", "Offene Rechnungen mit Frist", "Rot heißt überfällig", 3.8, block="start")
    saeumig = next(r for r in c.get("/api/rechnungen").get_json() if r["kunde"]["name"] == "Markus Säumig")
    zeile = f"#offen tr[data-id='{saeumig['id']}']"
    f.klick(f"{zeile} [data-act=mahnung]", 1.2)
    f.text("Zahlungserinnerung, 1. und 2. Mahnung", "Als PDF – auf Wunsch mit Verzugszinsen und 40-€-Pauschale bei Firmen", 4.0)
    f.klick("#mahn-ok", 2.0)
    for p in ctx.pages[1:]:
        p.close()
    f.klick(f"{zeile} [data-act=qr]", 1.2)
    f.text("Direkt nach der Feier: QR-Code zeigen", "Der Kunde überweist mit dem Handy – du hakst ab", 3.5)
    f.schliesse_dialoge()
    f.klick(f"{zeile} [data-act=zahlung]", 1.0)
    f.text("Zahlung eingegangen – ganz oder in Teilen", "Teilzahlungen rechnet die App mit, die EÜR bucht nach Zahlungsdatum")
    f.setze("#tz-betrag", "300", 1.2)
    f.klick("#tz-ok", 1.5)
    f.klick(f"{zeile} [data-act=verlauf]", 1.2)
    f.text("Der Verlauf jeder Rechnung", "Erstellt, verschickt, gemahnt, bezahlt – alles mit Datum", 3.5)
    f.schliesse_dialoge()
    f.zeige("#offen .offen-haken >> nth=0", "Ganz bezahlt? Haken setzen", "Die Rechnung wandert ins Archiv darunter", 3.2)
    f.rahmen_weg()

    # ================================================================ 9 Ausgaben
    kapitel("Ausgaben & Belege", "Beleg hochladen – die App liest Betrag, Datum, Händler und Kategorie selbst aus")
    f.tab("ausgaben", 1.4)
    f.text("Belege hochladen: PDF, Foto, E-Mail oder E-Rechnung", "Hier per Klick – oder automatisch aus Postfach, Ordner oder Paperless", 3.5)
    datei = HIER / "Rechnung-Technikhaus.pdf"
    datei.write_bytes(belege_muster.technik_rechnung(f"{HEUTE.day:02d}.{HEUTE.month:02d}.{Y}"))
    pg.locator("#beleg-dateien").set_input_files(str(datei))
    pg.wait_for_selector("#ausgaben-neu-karte:not([hidden])", timeout=20000)
    f.warte(1.0)
    f.zeige("#ausgaben-neu-karte", "Neu – bitte prüfen", "Die App hat den Beleg schon ausgelesen", 3.0)
    f.klick("#alle-pruefen", 1.6)
    f.text("Links der Beleg, rechts was die App erkannt hat", "Händler, Datum, Betrag, Artikel und Kategorie – du prüfst nur noch", 4.5)
    f.klick("#beleg-speichern", 1.6)
    f.tab("ausgaben", 1.2)
    f.text("Alle Ausgaben des Jahres", "Mit Kategorie für die EÜR – Belege kannst du nachreichen, aufteilen oder als Eigenbeleg erstellen", 4.0)
    f.klick("#abos-oeffnen", 1.2)
    f.text("Abos: Musikpool, Software & Co.", "Die App schlägt fällige Buchungen vor und erinnert an Kündigungsfristen", 3.8)
    f.schliesse_dialoge()

    # ================================================================ 10 Anschaffungen & Fahrten
    kapitel("Anschaffungen & Fahrten", "Abschreibung, Investitionsabzug und die Kilometerpauschale")
    f.tab("anschaffungen", 1.4)
    f.text("Anschaffungen über 800 € schreibt die App über die Jahre ab", "Bis 800 € netto: Sofortabzug als geringwertiges Wirtschaftsgut", 4.0)
    f.zeige("#iab-karte", "Investitionsabzug (§ 7g)", "Eine größere Anschaffung planen und schon jetzt bis zu 50 % absetzen", 4.0)
    f.zeige("#garantien-karte", "Garantien im Blick", "Die App erinnert, bevor eine Garantie abläuft", 3.0)
    f.tab("fahrten", 1.4)
    f.text("Fahrten zu den Auftritten", "Entstehen automatisch mit der Rechnung – 0,30 € je Kilometer für deine Steuer", 4.0)
    f.klick("#fahrt-ergaenzen", 1.0)
    f.text("Oder von Hand ergänzen", "z. B. die Fahrt zum Musikhaus", 3.0)
    f.schliesse_dialoge()

    # ================================================================ 11 Finanzen
    kapitel("Finanzen & Steuer", "Gewinn, Steuer-Schätzung und Kleinunternehmer-Grenze – rechnet laufend mit")
    f.tab("finanzen", 1.6)
    f.text("Einnahmen, Ausgaben und Gewinn des Jahres", "", 3.0)
    f.zeige("#ku-grenzen", "Kleinunternehmer-Grenzen", "Mit Vorschau: gebuchte Feiern zählen schon mit", 3.8)
    f.zeige(".card:has(#diagramm-umschalten)", "Einnahmen und Ausgaben je Monat", "Als Diagramm oder Tabelle", 3.0)
    f.zeige("#schaetzung-karte", "Steuer-Schätzung", "Wie viel Einkommensteuer ungefähr anfällt – und wie viel du zurücklegen solltest", 4.0)
    f.zeige("#je-karte", "Jahresend-Check (ab November)", "Was eine Anschaffung noch in diesem Jahr spart – und welche Zahlungen ins nächste Jahr rutschen", 4.0)
    f.zeige("#bescheid-karte", "Steuerbescheide erfassen", "Die App liest sie aus, vergleicht mit der Schätzung und merkt sich die Einspruchsfrist", 3.8)
    f.zeige("#stunden-karte", "Dein echter Stundenlohn je Auftritt", "Mit Vorbereitung, Auf- und Abbau und Fahrzeit", 4.0)
    f.rahmen_weg()

    # ================================================================ 12 EÜR & Export
    kapitel("EÜR & Export", "Zum Jahresende: alles für die Steuererklärung")
    f.tab("euer", 1.6)
    f.text("Die Einnahmen-Überschuss-Rechnung", "Nach Zahlungseingang, mit Fahrten und Abschreibung – fertig für die Anlage EÜR", 4.0)
    f.zeige("#euer-pruefliste-karte", "Checkliste vor der Steuererklärung", "Fehlt ein Beleg? Ist eine Rechnung ohne Bezahlt-Datum?", 3.8)
    f.zeige("#euer-export", "Export für den Steuerberater", "Alle Listen und PDFs als ZIP – auch als DATEV-Stapel oder direkt per Mail", 4.0)
    f.zeige("#vd-karte", "Verfahrensdokumentation (GoBD)", "Beschreibt, wie du deine Buchhaltung führst – erzeugt die App für dich", 3.5)
    f.zeige("#aufb-karte", "Aufbewahrungsfristen", "Was du nach 8 oder 10 Jahren löschen darfst", 3.2)
    f.rahmen_weg()

    # ================================================================ 13 Unterlagen
    kapitel("Unterlagen", "Gewerbeanmeldung, Versicherung, Verträge – mit Erinnerung an Fristen")
    f.tab("unterlagen", 1.4)
    f.text("Wichtige Dokumente an einem Ort", "Mit Ablaufdatum erinnert die App rechtzeitig", 3.5)
    f.klick("#ul-neu", 1.0)
    f.text("Neue Unterlage hinzufügen", "Datei wählen, Bereich und Gültigkeit eintragen")
    f.tippe("#ul-name", "Haftpflichtversicherung", 1.2)
    f.schliesse_dialoge()

    # ================================================================ 14 Einstellungen
    kapitel("Einstellungen & Sicherung", "Alles einstellen – und deine Daten sicher aufbewahren")
    f.klick("#einstellungen-btn", 1.2)
    pg.evaluate("""() => { const i = document.querySelector('#einstellungen [name=pdf_ordner]'); if (i) i.value = '/share/dj-office-studio/pdf'; }""")
    for thema, titel, unter in (("absender", "Absender, Bank und Steuer", "Was auf deinen Rechnungen steht"),
                                ("belege-re", "Rechnungen & Angebote", "PDF-Stil mit Farbe und Logo, Nummernformat, Fristen, E-Rechnung"),
                                ("mail", "E-Mail und WhatsApp", "Versand direkt aus der App – mit deinen eigenen Texten"),
                                ("belege", "Belege & Ablage", "Postfach, Ordner und Paperless – Belege kommen von selbst"),
                                ("fahrten", "Finanzen & Fahrten", "Steuer-Fristen, Rücklage, Zeitaufwand, Steuerberater & DATEV"),
                                ("datenschutz", "Datenschutz", "Datenschutzhinweis für deine Kunden und dein Verarbeitungsverzeichnis – fertig als PDF"),
                                ("sicherung", "Datensicherung", "Mit Passwort verschlüsselt, auf Wunsch täglich in einen Cloud-Ordner – und ein Datencheck im Hintergrund"),
                                ("meldungen", "Benachrichtigungen", "In Home Assistant an der Glocke, am Desktop als Mitteilung")):
        f.text(titel, unter)
        f.klick(f".eins-nav [data-thema={thema}]", 3.4)
    f.text_weg()

    # ================================================================ 15 Handy & Hilfe
    kapitel("Handy & Hilfe", "Unterwegs nutzen und Antworten finden")
    bilder = [ROOT / "docs" / "bilder" / n for n in ("handy-start.png", "handy-menue.png")]
    if all(p.exists() for p in bilder):
        f.text("Auf dem Handy: eigene Leiste unten", "Über die Home-Assistant-App oder den Browser – auch unterwegs nach der Feier")
        f.bild(bilder, 5.0)
    f.text_weg()
    f.schliesse_dialoge()
    f.klick("#einstellungen-btn", 1.0)
    f.klick(".eins-nav [data-thema=app]", 0.8)
    f.klick("#handbuch-oeffnen", 1.6)
    f.text("Das Handbuch – mit Suche und Bildern", "Unter ⚙ Einstellungen → Über die App, dort auch Rundgang und Einrichtung", 4.5)
    f.schliesse_dialoge()
    f.titel('DJ Office <span>Studio</span>', "Viel Spaß beim Auflegen – den Papierkram machen wir.", 4.5,
            sprich="Das war DJ Office Studio. Viel Spaß beim Auflegen – den Papierkram machen wir.")
    f.ausreden()
    f.warte(0.8)
    kapitel_liste = f.kapitel_liste
    ton, rate, laenge = f.ton, (f.stimme.rate if f.stimme else 0), f.jetzt()
    video = None if PROBE else pg.video.path()
    ctx.close(); b.close()
    print("Fehler:", fehler or "keine")
    print("Kapitel:", kapitel_liste)
    if PROBE:
        print("Probe-Bilder:", HIER)
        sys.exit(0)

# ---------------------------------------------------------------- MP4, Kapitel, Vorschaubild
import subprocess  # noqa: E402
import imageio_ffmpeg  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ff = imageio_ffmpeg.get_ffmpeg_exe()
mit_ton = []
if ton:
    wav = tonspur(ton, rate, laenge, HIER / "sprecher.wav")
    mit_ton = ["-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "96k", "-shortest"]
subprocess.run([ff, "-v", "error", "-y", "-i", video, *mit_ton, "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(ZIEL_VIDEO)], check=True)
ZIEL_KAPITEL.write_text(json.dumps([{"start": s, "titel": t} for s, t in kapitel_liste], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
standbild = HIER / "titel.png"
subprocess.run([ff, "-v", "error", "-y", "-ss", "2", "-i", str(ZIEL_VIDEO), "-frames:v", "1", str(standbild)], check=True)
with Image.open(standbild) as im:
    im = im.convert("RGB")
    zeichnen = ImageDraw.Draw(im, "RGBA")
    cx, cy, r = im.width // 2, int(im.height * 0.72), 46
    zeichnen.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(61, 220, 132, 235))
    zeichnen.polygon([(cx - 14, cy - 22), (cx - 14, cy + 22), (cx + 24, cy)], fill=(13, 15, 14, 255))
    im.save(ZIEL_BILD, optimize=True)
print("Video:", ZIEL_VIDEO.relative_to(ROOT), f"({ZIEL_VIDEO.stat().st_size / 1024 / 1024:.1f} MB)")
print("Kapitel:", ZIEL_KAPITEL.relative_to(ROOT))
print("Vorschau:", ZIEL_BILD.relative_to(ROOT))
