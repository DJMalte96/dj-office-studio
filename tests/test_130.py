"""1.30 – Pflege: Protokoll-Schalter je Thread, Steuer-Schätzung einmal je Abfrage, alte Aufgaben-Schnittstelle weg."""
import re
import threading
from datetime import date
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "rechnungen" / "app" / "static"


def test_protokoll_schalter_gilt_nur_im_eigenen_thread(app_modul):
    """Bis 1.29 überschrieb eine gleichnamige Hilfsfunktion den Thread-Speicher – „nicht protokollieren“ galt dann für alle Threads."""
    import db
    assert isinstance(db._lokal, threading.local)
    gemeldet = []
    alt = db.NACH_SCHREIBEN
    db.NACH_SCHREIBEN = lambda: gemeldet.append(threading.current_thread().name)
    try:
        db.ohne_protokoll(True)          # z. B. kette.fortschreiben läuft gerade in diesem Thread
        t = threading.Thread(target=lambda: db.save_item("kunden", {"name": "Anna Muster"}), name="oberflaeche")
        t.start()
        t.join()
        db.save_item("kunden", {"name": "Ben Beispiel"})   # eigener Thread: bewusst nicht gemeldet
    finally:
        db.ohne_protokoll(False)
        db.NACH_SCHREIBEN = alt
    assert gemeldet == ["oberflaeche"]


def test_startseite_rechnet_die_schaetzung_nur_einmal(client, monkeypatch):
    import finanzen
    import meldungen
    aufrufe = []
    echt = finanzen.euer
    monkeypatch.setattr(finanzen, "euer", lambda jahr, a=None: aufrufe.append(jahr) or echt(jahr, a))
    november = date(date.today().year, 11, 20)   # ab November kommt der Jahresend-Hinweis dazu
    meldungen.anstehend(november)
    assert len(aufrufe) <= 2, aufrufe           # laufendes Jahr + Vorjahr (Hochrechnung), nicht doppelt
    aufrufe.clear()
    assert client.get("/api/steuer/start").status_code == 200
    assert len(aufrufe) <= 2, aufrufe


def test_hinweise_rechnen_ohne_vorgabe_wie_bisher(app_modul):
    import steuerschaetzung
    heute = date(date.today().year, 11, 20)
    assert steuerschaetzung.jahresende_hinweisen(heute) is False      # leere Datenbank: kein Gewinn
    assert steuerschaetzung.jahresende_hinweisen(heute, {"gewinn_jahr": 500}) is True
    assert steuerschaetzung.jahresende_hinweisen(date(heute.year, 6, 1), {"gewinn_jahr": 500}) is False


def test_alte_aufgaben_schnittstelle_ist_weg(client):
    assert client.get("/api/aufgaben").status_code == 404
    assert client.post("/api/aufgaben", json={"titel": "x"}).status_code in (404, 405)


def test_handy_layout_regeln():
    """Lange Auswahllisten (Steuer-Fristen) und Beispieltexte dürfen die Seite auf dem Handy nicht breiter machen."""
    css = (STATIC / "style.css").read_text(encoding="utf-8")
    assert ".eins-gruppe.aktiv { display: grid; grid-template-columns: minmax(0, 1fr);" in css
    assert re.search(r"\.eins-raster \{ grid-template-columns: minmax\(0, 1fr\); \}", css)
    assert ".aufwand-felder, .datev-felder { flex-wrap: wrap; }" in css
    assert "#jahre-tabelle { overflow-x: auto; }" in css
    assert ".zs-zeile" not in css   # alte Zuschläge-Karte (bis 1.23) – seit 1.24 im Preiskalkulator


def test_tutorial_ist_verlinkt_und_hat_kapitel():
    import json
    root = STATIC.parents[2]
    assert "https://djmalte96.github.io/dj-office-studio/#tutorial" in (root / "README.md").read_text(encoding="utf-8")
    seite = (root / "docs" / "seite" / "index.html").read_text(encoding="utf-8")
    assert 'src="DJ-Office-Studio-Tutorial.mp4"' in seite and '<script src="kapitel.js">' in seite and "<script>" not in seite
    kapitel = json.loads((root / "docs" / "seite" / "tutorial-kapitel.json").read_text(encoding="utf-8"))
    assert len(kapitel) == 15 and all(a["start"] < b["start"] for a, b in zip(kapitel, kapitel[1:]))


# ---------- Neudesign und Datenschutz-Vorlagen ----------

def test_neudesign_eingebunden_und_schriften_mit_lizenz():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert html.index('href="static/design.css"') < html.index('href="static/neudesign.css"')
    css = (STATIC / "neudesign.css").read_text(encoding="utf-8")
    assert css.lstrip().startswith("/* Hallmark ·")
    for datei in ("HostGrotesk", "AtkinsonHyperlegibleMono"):
        assert f'url("fonts/{datei}.woff2")' in css
        assert (STATIC / "fonts" / f"{datei}.woff2").stat().st_size > 10_000
        assert "SIL Open Font License" in (STATIC / "fonts" / f"{datei}-LICENSE.txt").read_text(encoding="utf-8")
    assert "http" not in css.split("*/", 2)[-1]   # keine Schrift oder Grafik aus dem Netz
    js = (STATIC / "design.js").read_text(encoding="utf-8")
    assert "sk-suche" not in js                   # kein Suchfeld mehr in der Kopfzeile


def test_feier_strecke_auf_der_startseite():
    js = (STATIC / "kundenakte.js").read_text(encoding="utf-8")
    assert "function feierStrecke(" in js and "function feierStreckeHtml(" in js
    assert "feierStreckeHtml(heute)" in (STATIC / "app.js").read_text(encoding="utf-8")


def test_datenschutz_vorlagen_nennen_nur_was_genutzt_wird(client):
    import db
    d = client.get("/api/datenschutz").get_json()
    hinweis = " ".join(x for a in d["hinweis"] for x in a["absaetze"])
    assert "Max Beispiel, Musterweg 1, 12345 Musterstadt" in hinweis
    assert "OpenStreetMap" not in hinweis and "E-Mail-Anbieter" not in hinweis and "Steuerberater" not in hinweis
    assert "verschlüsselt" not in hinweis                    # ohne Sicherungs-Passwort nicht behaupten
    assert "Art. 77" in hinweis and "8 Jahre" in hinweis
    db.save_settings({"kartendienst": True, "absender_email": "max@example.de", "smtp_server": "smtp.example.de",
                      "steuerberater_email": "stb@example.de"})
    d = client.get("/api/datenschutz").get_json()
    hinweis = " ".join(x for a in d["hinweis"] for x in a["absaetze"])
    vvt = " ".join(x for a in d["verzeichnis"] for x in a["absaetze"])
    assert "OpenStreetMap" in hinweis and "E-Mail-Anbieter" in hinweis and "Steuerberater" in hinweis
    assert "E-Mail-Versand" in [a["titel"].split(". ", 1)[1] for a in d["verzeichnis"]]
    assert "Offen: Sicherungs-Passwort festlegen" in vvt
    assert client.get("/api/datenschutz/hinweis.pdf").data[:4] == b"%PDF"
    assert client.get("/api/datenschutz/verzeichnis.pdf").data[:4] == b"%PDF"


def test_verzeichnis_mit_notiz_und_ablage(client):
    assert client.put("/api/datenschutz/notiz", json={"notiz": "Musikwünsche per Formular"}).status_code == 200
    d = client.get("/api/datenschutz").get_json()
    assert d["verzeichnis"][-1]["absaetze"] == ["Musikwünsche per Formular"]
    assert client.put("/api/datenschutz/notiz", json={"notiz": "x" * 4001}).status_code == 400
    r = client.post("/api/datenschutz/verzeichnis/ablegen")
    assert r.status_code == 201
    d = client.get("/api/datenschutz").get_json()
    assert len(d["fassungen"]) == 1 and d["fassungen"][0]["titel"].startswith("Verzeichnis der Verarbeitungstätigkeiten (Stand ")
    u = client.get("/api/unterlagen").get_json()
    eintrag = next(x for x in u["unterlagen"] if x["id"] == r.get_json()["id"])
    assert eintrag["bereich"] == "gewerbe"


def test_datenschutzhinweis_als_anhang_nur_wenn_eingeschaltet(client):
    import db
    from conftest import KUNDE, neue_rechnung
    aid = client.post("/api/angebote", json={"art": "angebot", "nummer": "001", "datum": "2026-12-01", "gueltig_bis": "2026-12-31",
                                             "kunde": KUNDE, "positionen": [{"beschreibung": "DJ", "lieferdatum": "2027-01-10",
                                                                             "preis": "500"}]}).get_json()["id"]
    namen = lambda: client.get(f"/api/versand/entwurf?art=angebot&id={aid}").get_json()["anhaenge"]
    assert "Datenschutzhinweis.pdf" not in namen()
    db.save_settings({"datenschutz_anhang": True})
    assert namen()[-1] == "Datenschutzhinweis.pdf"
    rid = neue_rechnung(client)
    assert "Datenschutzhinweis.pdf" not in client.get(f"/api/versand/entwurf?art=rechnung&id={rid}").get_json()["anhaenge"]
