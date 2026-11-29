"""Seit 1.17: Benachrichtigungen (Home Assistant / Desktop) und die „i“-Infos mit Sprung ins Handbuch."""
import io
import json
import re
from datetime import date
from pathlib import Path

import pytest

from conftest import KUNDE, neue_rechnung

HEUTE = date(2026, 11, 29)
STATIC = Path(__file__).resolve().parents[1] / "rechnungen" / "app" / "static"


@pytest.fixture
def gemeldet(monkeypatch, client):
    """Desktop-Meldungen in eine Liste statt ans Betriebssystem."""
    import meldungen
    liste = []
    monkeypatch.setattr(meldungen, "DESKTOP_ZUSTELLER", lambda titel, text: liste.append((titel, text)))
    monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
    client.put("/api/einstellungen", json={"meldung_an": True})
    return liste


def _vertrag(client, verschickt_am):
    import db
    v = client.post("/api/vertraege", json={}).get_json()["vertrag"]
    client.put(f"/api/vertraege/{v['id']}", json={"kunde": {"name": "Carla Test", "strasse": "Rosenstr. 8", "plz": "12347", "ort": "Testdorf"},
                                                 "anlass": "Geburtstagsfeier", "datum": "2027-03-20", "gage": 650})
    with db.connect() as con:
        con.execute("UPDATE vertraege SET status = 'verschickt', verschickt_am = ? WHERE id = ?", (verschickt_am, v["id"]))
    return v["id"]


def _angebot(client, datum):
    r = client.post("/api/angebote", json={"nummer": "012", "datum": datum, "gueltig_bis": "2026-12-31", "kunde": KUNDE,
                                          "positionen": [{"beschreibung": "DJ – Tätigkeit Hochzeit", "lieferdatum": "2027-06-12", "preis": 1200}]})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def test_einstellungen_werden_geprueft(client):
    import db
    assert client.put("/api/einstellungen", json={"meldung_zeit": "25:00"}).status_code == 400
    assert client.put("/api/einstellungen", json={"meldung_arten": json.dumps(["gibtsnicht"])}).status_code == 400
    r = client.put("/api/einstellungen", json={"meldung_zeit": "07:30",
                                              "meldung_arten": json.dumps(["sicherung", "ueberfaellig"])})
    assert r.status_code == 200, r.get_json()
    a = db.get_settings()
    assert a["meldung_zeit"] == "07:30" and json.loads(a["meldung_arten"]) == ["ueberfaellig", "sicherung"]   # feste Reihenfolge


def test_was_ansteht(client):
    import meldungen
    neue_rechnung(client, "037", datum="2026-11-10")                       # 8 Tage → fällig 18.11., 11 Tage überfällig
    neue_rechnung(client, "038", datum="2026-11-25")                       # noch nicht fällig
    neue_rechnung(client, "039", datum="2026-10-01", bezahlt=True)         # bezahlt
    _vertrag(client, "2026-11-20")
    _angebot(client, "2026-11-15")
    texte = {p["art"]: p["text"] for p in meldungen.anstehend(HEUTE)}
    assert texte["ueberfaellig"] == "Rechnung 037 (Anna Muster) seit 11 Tagen überfällig"
    assert "Vertrag V001 (Carla Test) seit 9 Tagen nicht unterschrieben zurück" == texte["vertrag"]
    assert texte["nachfragen"].startswith("Angebot 012 an Anna: keine Antwort seit 14 Tagen")
    assert texte["sicherung"] == "Datensicherung fällig"                    # noch nie gesichert, aber Daten da
    assert len([p for p in meldungen.anstehend(HEUTE) if p["art"] == "ueberfaellig"]) == 1


def test_tagesmeldung_einmal_und_nach_einer_woche_wieder(client, gemeldet):
    import db
    import meldungen
    neue_rechnung(client, "037", datum="2026-11-10")
    db.save_settings({"_letzte_sicherung": "2026-11-28T10:00:00"})
    assert meldungen.tagesmeldung(HEUTE) == 1
    assert gemeldet == [("DJ Office Studio", "Rechnung 037 (Anna Muster) seit 11 Tagen überfällig")]
    assert meldungen.tagesmeldung(HEUTE) == 0 and len(gemeldet) == 1        # nichts doppelt
    assert meldungen.tagesmeldung(date(2026, 12, 5)) == 0                 # 6 Tage nach der Meldung: Ruhe
    assert meldungen.tagesmeldung(date(2026, 12, 6)) == 1                 # eine Woche danach noch einmal
    assert "seit 18 Tagen" in gemeldet[-1][1]
    assert meldungen.tagesmeldung(date(2026, 12, 7)) == 0
    _vertrag(client, "2026-11-01")
    _angebot(client, "2026-11-01")
    assert meldungen.tagesmeldung(HEUTE) == 2
    titel, text = gemeldet[-1]
    assert titel == "DJ Office Studio: 2 Punkte stehen an" and "Vertrag V001" in text and "Angebot 012" in text


def test_abgeschaltete_arten_und_postfach(client, gemeldet):
    import meldungen
    neue_rechnung(client, "037", datum="2026-11-10")
    client.put("/api/einstellungen", json={"meldung_arten": json.dumps(["postfach"])})
    assert meldungen.tagesmeldung(HEUTE) == 0 and not gemeldet
    assert meldungen.postfach_gemeldet(2) and "2 neue Belege aus dem Postfach" in gemeldet[-1][1]
    assert meldungen.postfach_gemeldet(1) and gemeldet[-1][1].startswith("1 neuer Beleg ")
    assert not meldungen.postfach_gemeldet(0)
    client.put("/api/einstellungen", json={"meldung_an": False})
    assert not meldungen.postfach_gemeldet(3) and len(gemeldet) == 2


def test_uhrzeit_im_hintergrund(client):
    import meldungen
    from datetime import datetime
    a = {"meldung_an": True, "meldung_zeit": "09:00"}
    assert not meldungen._faellig_jetzt(a, datetime(2026, 11, 29, 8, 59))
    assert meldungen._faellig_jetzt(a, datetime(2026, 11, 29, 9, 0))
    assert not meldungen._faellig_jetzt(a | {"_meldung_tag": "2026-11-29"}, datetime(2026, 11, 29, 18, 0))
    assert not meldungen._faellig_jetzt(a | {"meldung_an": False}, datetime(2026, 11, 29, 18, 0))


class FakeHA:
    def __init__(self):
        self.aufrufe = []

    def __call__(self, req, timeout=None):
        assert req.full_url.startswith("http://supervisor/core/api/") and req.headers["Authorization"] == "Bearer geheim"
        self.aufrufe.append((req.get_method(), req.full_url[len("http://supervisor/core/api"):], json.loads(req.data) if req.data else None))
        antwort = []

        class R(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        return R(json.dumps(antwort).encode())


def test_home_assistant_nur_glocke(client, monkeypatch):
    """Gewünscht: nie aufs Handy – in Home Assistant nur die Glocke in der Seitenleiste (persistent_notification)."""
    import meldungen
    import urllib.request
    fake = FakeHA()
    monkeypatch.setenv("SUPERVISOR_TOKEN", "geheim")
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    d = client.get("/api/meldungen").get_json()
    assert d["weg"] == "ha" and "ziele" not in d and not fake.aufrufe          # keine Geräte abgefragt
    assert client.post("/api/meldungen/probe", json={"ziel": "mobile_app_pixel_8"}).status_code == 200   # Ziel wird ignoriert
    methode, pfad, daten = fake.aufrufe[-1]
    assert (methode, pfad) == ("POST", "/services/persistent_notification/create")
    assert "Probemeldung" in daten["message"] and daten["notification_id"] == "dj_office_studio"
    client.put("/api/einstellungen", json={"meldung_an": True})
    neue_rechnung(client, "037", datum="2026-11-10")
    assert meldungen.tagesmeldung(HEUTE) >= 1
    assert all(p == "/services/persistent_notification/create" for _, p, _ in fake.aufrufe)
    assert "meldung_ziel" not in client.get("/api/einstellungen").get_json()


def test_ohne_weg(client, monkeypatch):
    import meldungen
    monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
    monkeypatch.setattr(meldungen, "DESKTOP_ZUSTELLER", None)
    assert client.get("/api/meldungen").get_json()["weg"] is None
    r = client.post("/api/meldungen/probe", json={})
    assert r.status_code == 400 and "Desktop-App" in r.get_json()["error"]


def test_desktop_befehl_ohne_text_im_befehl(monkeypatch):
    """Titel und Text gehen als Argument bzw. Umgebungsvariable – nie in den Skripttext (keine Einschleusung)."""
    import meldungen
    import subprocess
    aufrufe = []
    monkeypatch.setattr(subprocess, "run", lambda befehl, **k: aufrufe.append((befehl, k.get("env"))))
    boese = 'x" & do shell script "rm -rf ~" & "'
    for plattform in ("darwin", "win32"):
        monkeypatch.setattr(meldungen.sys, "platform", plattform)
        meldungen.desktop_melden("DJ Office Studio", boese)
    mac, win = aufrufe
    assert mac[0][-1] == boese and not any(boese in teil for teil in mac[0][:-1])
    assert not any(boese in teil for teil in win[0]) and win[1]["DJOS_TEXT"] == boese


# ---------- „i“-Infos ----------

def test_info_anker_gibt_es_im_handbuch(client):
    js = (STATIC / "info.js").read_text(encoding="utf-8")
    anker = re.findall(r'^  \["[^"]+", "[^"]+", "([^"]+)"\],$', js, re.M)
    assert len(anker) >= 15
    ids = set(re.findall(r'id="([^"]+)"', client.get("/api/handbuch").get_json()["html"]))
    assert not [a for a in anker if a not in ids], "„i“ zeigt auf fehlende Handbuch-Abschnitte"


def test_info_ziele_gibt_es_in_der_seite():
    """Grobe Prüfung: jede Ziel-ID aus info.js steht in index.html (sonst fehlt das „i“ still)."""
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    js = (STATIC / "info.js").read_text(encoding="utf-8")
    for sel in re.findall(r'^  \["([^"]+)",', js, re.M):
        for i in re.findall(r"#([\w-]+)", sel):
            assert f'id="{i}"' in html, sel
        for n in re.findall(r"\[name=(\w+)\]", sel):
            assert f'name="{n}"' in html, sel
