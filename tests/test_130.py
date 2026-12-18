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
