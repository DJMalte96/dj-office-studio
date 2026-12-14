"""Seit 1.21: Fälligkeit nach der Feier, Änderungsverlauf, Aufbewahrungsfristen, alte Kundendaten (DSGVO),
Selbst-Update der Desktop-App. Nur ausgedachte Daten."""
import hashlib
import http.server
import io
import os
import threading
import time
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pytest

from conftest import KUNDE, neue_rechnung, pdf_text

NACH_FEIER = "Bitte den Betrag bis spätestens 7 Tage nach der Veranstaltung auf das unten genannte Konto überweisen."


def rechnung(client, nummer="040", datum="2026-11-01", feier="2026-11-20", preis=900, zb=NACH_FEIER, **extra):
    r = client.post("/api/rechnungen", json={
        "nummer": nummer, "datum": datum, "kunde": KUNDE, "zahlungsbedingung": zb,
        "positionen": [{"beschreibung": "DJ – Hochzeit", "lieferdatum": feier, "preis": preis}], **extra})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


# ---------- Fälligkeit nach der Feier ----------

def test_faellig_ab_feier_oder_rechnungsdatum():
    import formate
    inv = {"datum": "2026-11-01", "zahlungsbedingung": NACH_FEIER,
           "positionen": [{"lieferdatum": "2026-11-20"}, {"lieferdatum": "2026-11-21"}]}
    assert formate.faellig(inv) == date(2026, 11, 28)            # letzter Leistungstag + 7
    assert formate.faellig(inv | {"datum": "2026-12-01"}) == date(2026, 12, 8)   # Rechnung erst nach der Feier
    acht = {"datum": "2026-11-01", "zahlungsbedingung": "Bitte innerhalb der nächsten 8 Tage überweisen.", "positionen": inv["positionen"]}
    assert formate.faellig(acht) == date(2026, 11, 9)            # wie bisher ab Rechnungsdatum
    assert formate.faellig(inv | {"positionen": []}) == date(2026, 11, 8)       # ohne Leistungsdatum: ab Rechnungsdatum
    assert formate.faellig(inv | {"datum": "kaputt"}) is None
    assert formate.faellig({"datum": "2026-11-01", "zahlungsbedingung": "bar erhalten"}) is None
    assert formate.nach_feier(inv) and not formate.nach_feier(acht)


def test_pdf_zeigt_datum_und_mahnung_nutzt_es(client, app_modul):
    rid = rechnung(client)
    text = pdf_text(client.get(f"/api/rechnungen/{rid}/pdf").data)
    assert "(bis 27.11.2026)" in " ".join(text.split())
    inv = client.get(f"/api/rechnungen/{rid}").get_json()
    assert app_modul._faellig_am(inv) == "2026-11-27"
    en = rechnung(client, nummer="041", sprache="en")
    assert "within 7 days after the event (by 27 November 2026)" in " ".join(pdf_text(client.get(f"/api/rechnungen/{en}/pdf").data).split())


def test_erinnerung_erst_nach_der_feier(client, app_modul):
    import meldungen
    rid = rechnung(client, datum="2026-11-01", feier="2026-11-20")
    art = lambda h: [p for p in meldungen.anstehend(heute=h) if p["art"] == "ueberfaellig"]   # noqa: E731
    assert not art(date(2026, 11, 20))     # nach altem Muster (ab Rechnungsdatum) wäre sie schon überfällig
    assert art(date(2026, 11, 28))[0]["schluessel"] == f"ueberfaellig|{rid}"


def test_standard_bedingung_neu_und_beim_update(client, app_modul):
    import db
    texte = lambda: [z["text"] for z in client.get("/api/zahlungsbedingungen").get_json()]   # noqa: E731
    assert NACH_FEIER in texte()
    with db.connect() as con:      # Stand vor 1.21: Bedingung fehlt, Merker fehlt
        con.execute("DELETE FROM zahlungsbedingungen WHERE text = ?", (NACH_FEIER,))
        con.execute("DELETE FROM einstellungen WHERE schluessel = '_zb_nach_feier'")
    db.init()
    assert texte().count(NACH_FEIER) == 1
    with db.connect() as con:      # selbst gelöscht → kommt nicht wieder
        con.execute("DELETE FROM zahlungsbedingungen WHERE text = ?", (NACH_FEIER,))
    db.init()
    assert NACH_FEIER not in texte()


# ---------- Änderungsverlauf ----------

def verlauf(client, rid):
    return client.get(f"/api/rechnungen/{rid}/verlauf").get_json()


def test_verlauf_schreibt_alles_mit(client):
    rid = neue_rechnung(client, preis=900)
    inv = client.get(f"/api/rechnungen/{rid}").get_json()
    inv["positionen"][0]["preis"] = 950
    inv["datum"] = "2026-11-02"
    inv["positionen"][0]["lieferdatum"] = "2026-11-02"
    assert client.put(f"/api/rechnungen/{rid}", json=inv).status_code == 200
    client.put(f"/api/rechnungen/{rid}", json=inv)                     # ohne Änderung → kein Eintrag
    client.post("/api/versand/whatsapp", json={"art": "rechnung", "id": rid, "telefon": "0170 1234567"})
    client.post(f"/api/rechnungen/{rid}/mahnung")
    client.post(f"/api/rechnungen/{rid}/zahlungen", json={"datum": "2026-11-20", "betrag": "500"})
    client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": True})
    v = verlauf(client, rid)
    texte = [e["text"] for e in v]
    assert texte[0].startswith("Rechnung angelegt – 900,00 €")
    geaendert = [e for e in v if e["art"] == "geaendert"]
    assert len(geaendert) == 1 and "„DJ – Tätigkeit Hochzeit – 17:00 Uhr bis…“: Preis 900,00 € → 950,00 €" in geaendert[0]["details"]
    assert any("Rechnungsdatum 01.11.2026 → 02.11.2026" == d for d in geaendert[0]["details"])
    assert "Rechnung per WhatsApp verschickt an +491701234567" in texte
    assert any(t.startswith("Festgeschrieben") for t in texte)
    assert any(t.startswith("Zahlungserinnerung erstellt (Frist bis") for t in texte)
    assert "Zahlung 500,00 € vom 20.11.2026 eingetragen" in texte
    assert texte[-1] == "Als bezahlt abgehakt"
    assert not any(e["nachtraeglich"] for e in v)
    assert [e["zeitpunkt"] for e in v] == sorted(e["zeitpunkt"] for e in v)


def test_verlauf_storno_und_wieder_offen(client):
    rid = neue_rechnung(client)
    client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": True})
    client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": False})
    sid = client.post(f"/api/rechnungen/{rid}/stornieren").get_json()["id"]
    texte = [e["text"] for e in verlauf(client, rid)]
    assert "Wieder als offen markiert" in texte and texte[-1].startswith("Storniert durch Stornorechnung Nr.")
    assert verlauf(client, sid)[0]["text"].startswith("Stornorechnung zu Nr. 037 angelegt")


def test_verlauf_aelterer_rechnungen_nachtraeglich(client, app_modul):
    import db
    rid = neue_rechnung(client)
    client.post(f"/api/rechnungen/{rid}/mahnung")
    client.post("/api/versand/whatsapp", json={"art": "rechnung", "id": rid})
    client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": True})
    with db.connect() as con:     # so sieht eine Rechnung aus der Zeit vor 1.21 aus
        con.execute("DELETE FROM rechnung_verlauf")
    v = verlauf(client, rid)
    assert all(e["nachtraeglich"] for e in v)
    arten = [e["art"] for e in v]
    assert arten[0] == "angelegt" and {"mahnung", "versand", "bezahlt", "festgeschrieben"} <= set(arten)
    assert v[-1]["text"] == "Festgeschrieben (Zeitpunkt nicht bekannt)"
    assert client.get("/api/rechnungen/999/verlauf").status_code == 404


def test_verlauf_mit_rechnung_geloescht(client, app_modul):
    import db
    rid = neue_rechnung(client)
    client.delete(f"/api/rechnungen/{rid}")
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM rechnung_verlauf").fetchone()[0] == 0


# ---------- Aufbewahrungsfristen ----------

def test_uebersicht_und_frist(client, app_modul):
    import aufbewahrung
    neue_rechnung(client, nummer="001", datum="2014-05-01", bezahlt=True)
    neue_rechnung(client, nummer="002", datum="2020-05-01")
    u = aufbewahrung.uebersicht(heute=date(2026, 12, 6))
    j = {x["jahr"]: x for x in u["jahre"]}
    assert j[2014]["belege_bis"] == "2022-12-31" and j[2014]["buecher_bis"] == "2025-12-31"
    assert j[2014]["frei_ab"] == "2026-01-01" and j[2014]["darf_weg"]
    assert not j[2020]["darf_weg"] and j[2020]["frei_ab"] == "2032-01-01"
    assert "1 Rechnung" in j[2014]["teile"]


def test_jahr_aufraeumen(client, app_modul):
    import aufbewahrung
    import db
    alt = neue_rechnung(client, nummer="001", datum="2013-05-01", bezahlt=True)
    spaet = neue_rechnung(client, nummer="002", datum="2013-12-20")       # erst 2014 bezahlt → gehört zu 2014
    client.post(f"/api/rechnungen/{spaet}/zahlungen", json={"datum": "2014-01-10", "betrag": "960"})
    neu = neue_rechnung(client, nummer="003", datum="2026-05-01")
    with db.connect() as con:
        con.execute("INSERT INTO ausgaben (status, belegdatum, bezahlt_am, lieferant, kategorie, betrag) VALUES ('ok', '2013-03-01', '2013-03-01', 'Musikladen', 'musik', 50)")
        con.execute("INSERT INTO jahresabschluss (jahr, fassung, abgeschlossen_am, gewinn, euer_json, pruefsumme, datei) VALUES (2013, 1, '2014-02-01', 1, '{}', 'x', 'abschluesse/fehlt.zip')")
    with pytest.raises(ValueError):
        aufbewahrung.jahr_aufraeumen(2013, heute=date(2024, 12, 31))   # EÜR 2013 entsteht 2014 → bis Ende 2024
    r = aufbewahrung.jahr_aufraeumen(2013, heute=date(2025, 1, 1))
    assert r["rechnungen"] == 1 and r["belege"] == 1 and r["abschluss"] == 1
    ids = [x["id"] for x in client.get("/api/rechnungen").get_json()]
    assert alt not in ids and spaet in ids and neu in ids
    assert len(client.get("/api/papierkorb").get_json()) == 1
    with db.connect() as con:      # Sperr-Trigger sind wieder da
        assert con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'sperre_%'").fetchone()[0] > 10
        assert con.execute("SELECT letzter_auftrag_am FROM kunden WHERE name = ?", (KUNDE["name"],)).fetchone()[0] == "2013-05-01"


def test_aufraeumen_nur_mit_sicherung(client):
    assert client.post("/api/aufbewahrung/jahr", json={"jahr": 2010}).status_code == 400
    r = client.post("/api/aufbewahrung/jahr", json={"jahr": 2024, "gesichert": True})
    assert r.status_code == 409 and "laufen die Aufbewahrungsfristen noch" in r.get_json()["error"]
    assert client.get("/api/aufbewahrung").status_code == 200


# ---------- Alte Kundendaten (DSGVO) ----------

def test_alte_kunden_vorschlagen_und_loeschen(client, app_modul):
    import aufbewahrung
    import db
    with db.connect() as con:
        con.execute("INSERT INTO kunden (name, ort, notiz, angelegt_am) VALUES ('Bernd Alt', 'Altstadt', 'mag Schlager', '2012-01-01')")
        con.execute("INSERT INTO kunden (name, ort, angelegt_am) VALUES ('Clara Neu', 'Neustadt', '2025-06-01')")
        con.execute("INSERT INTO kunden_erinnerung (kunde, ruhe) VALUES ('bernd alt', 'nie')")
        con.execute("INSERT INTO angebote (nummer, datum, kunde_json, positionen_json, gesamt) VALUES ('A01', '2013-04-01', '{\"name\": \"Bernd Alt\"}', '[]', 500)")
        con.execute("INSERT INTO kunden (name, ort, angelegt_am) VALUES (?, ?, '2010-01-01')", (KUNDE["name"], KUNDE["ort"]))
    neue_rechnung(client, datum="2013-01-01", bezahlt=True)      # Kundin mit Rechnung → nie vorschlagen
    vorschlag = aufbewahrung.alte_kunden(heute=date(2026, 12, 6))
    assert [k["name"] for k in vorschlag] == ["Bernd Alt"] and vorschlag[0]["zuletzt"] == "2013-04-01"
    clara = next(k["id"] for k in client.get("/api/kunden").get_json() if k["name"] == "Clara Neu")
    assert aufbewahrung.kunden_loeschen([vorschlag[0]["id"], clara], heute=date(2026, 12, 6)) == 1   # Clara nicht
    namen = [k["name"] for k in client.get("/api/kunden").get_json()]
    assert "Bernd Alt" not in namen and "Clara Neu" in namen
    with db.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM angebote").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM kunden_erinnerung").fetchone()[0] == 0


def test_neue_kunden_nicht_sofort_vorgeschlagen(client, app_modul):
    import aufbewahrung
    import db
    with db.connect() as con:
        con.execute("INSERT INTO kunden (name) VALUES ('Dora Ohne Datum')")    # Bestand vor 1.21: ohne Datum
    assert aufbewahrung.alte_kunden() == []
    assert client.post("/api/aufbewahrung/kunden", json={"ids": [1]}).status_code == 400
    assert client.post("/api/aufbewahrung/kunden", json={"ids": [1], "gesichert": True}).get_json()["geloescht"] == 0


# ---------- Selbst-Update der Desktop-App ----------

def test_paket_passend_zum_rechner():
    import selbstupdate
    assert selbstupdate.paket_endung("win32", "AMD64") == "-Windows-Setup.exe"   # seit 1.27.7 der Installer
    assert selbstupdate.paket_endung("darwin", "arm64") == "-macOS-AppleSilicon.zip"
    assert selbstupdate.paket_endung("darwin", "x86_64") == "-macOS-Intel.zip"
    assert selbstupdate.paket_endung("linux", "x86_64") is None


@pytest.fixture
def release_server(tmp_path):
    """Lokaler Server mit einem Schein-Release (Setup.exe für Windows + SHA256SUMS.txt)."""
    ordner = tmp_path / "server"
    ordner.mkdir()
    puffer = io.BytesIO(b"neue Version")
    name = "DJ-Office-Studio-9.9.9-Windows-Setup.exe"
    (ordner / name).write_bytes(puffer.getvalue())

    class Leise(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(ordner), **k)

        def log_message(self, *a):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Leise)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    basis = f"http://127.0.0.1:{server.server_port}/"

    def summen(text=None):
        (ordner / "SHA256SUMS.txt").write_text(text if text is not None else
                                                f"{hashlib.sha256(puffer.getvalue()).hexdigest()}  {name}\n")
    summen()
    release = {"tag_name": "desktop-v9.9.9", "assets": [
        {"name": name, "browser_download_url": basis + name},
        {"name": "SHA256SUMS.txt", "browser_download_url": basis + "SHA256SUMS.txt"}]}
    yield basis, release, summen
    server.shutdown()


@pytest.fixture
def update_umgebung(app_modul, tmp_path, monkeypatch, release_server):
    import selbstupdate
    basis, release, summen = release_server
    app = tmp_path / "Programme" / "DJ Office Studio"
    app.mkdir(parents=True)
    (app / "DJ Office Studio.exe").write_text("alte Version")
    monkeypatch.setenv("DJOS_UPDATE_ZIEL", str(app))
    monkeypatch.setenv("DJOS_UPDATE_ERLAUBT", basis)
    monkeypatch.setenv("DJOS_UPDATE_NICHT_BEENDEN", "1")
    monkeypatch.setattr(selbstupdate, "paket_endung", lambda *a: "-Windows-Setup.exe")
    gestartet = []
    monkeypatch.setattr(selbstupdate, "hilfsskript_starten", lambda *a, **k: gestartet.append((a, k)))
    selbstupdate.stand.update(schritt=None, prozent=0, fehler=None)
    selbstupdate.merken(release)
    monkeypatch.setattr(app_modul, "DESKTOP", True)
    app_modul._update_cache.update(zeit=time.time(), ergebnis={"aktiv": True, "verfuegbar": True, "neueste": "9.9.9"})
    return selbstupdate, app, gestartet, summen


def warten(selbstupdate):
    for _ in range(100):
        if selbstupdate.stand["schritt"] in ("neustart", "fehler"):
            return selbstupdate.stand
        time.sleep(0.1)
    raise AssertionError(selbstupdate.stand)


def test_selbst_update_laedt_prueft_sichert(client, update_umgebung, app_modul):
    import db
    selbstupdate, app, gestartet, _ = update_umgebung
    r = client.post("/api/update/installieren")
    assert r.status_code == 202, r.get_json()
    st = warten(selbstupdate)
    assert st["schritt"] == "neustart", st
    (art, ziel, neu, arbeit), k = gestartet[0]
    assert art == "win" and ziel == app and neu.name.endswith("-Windows-Setup.exe") and neu.read_text() == "neue Version"
    assert neu.parent == arbeit and arbeit.parent == app.parent
    assert k["version"] == "9.9.9" and str(k["protokoll"]).endswith("protokoll.txt")
    assert (app / "DJ Office Studio.exe").read_text() == "alte Version"     # installiert wird erst vom Skript
    assert not (app / ".djos-schreibtest").exists()
    assert list((Path(db.DATA_DIR) / "Sicherungen").glob("vor-update_*.db"))
    assert client.get("/api/update/stand").get_json()["schritt"] == "neustart"


def test_selbst_update_falsche_pruefsumme(client, update_umgebung):
    selbstupdate, app, gestartet, summen = update_umgebung
    summen("0" * 64 + "  DJ-Office-Studio-9.9.9-Windows-Setup.exe\n")
    client.post("/api/update/installieren")
    st = warten(selbstupdate)
    assert st["schritt"] == "fehler" and "Prüfsumme" in st["fehler"] and not gestartet
    assert not [p for p in app.parent.iterdir() if p.name.startswith(".djos-update-")]   # nichts liegen gelassen
    assert (app / "DJ Office Studio.exe").read_text() == "alte Version"


def test_selbst_update_ohne_pruefsumme_und_fremde_adresse(client, update_umgebung):
    selbstupdate, app, gestartet, summen = update_umgebung
    summen("")
    client.post("/api/update/installieren")
    assert "fehlt die Prüfsumme" in warten(selbstupdate)["fehler"]
    selbstupdate.stand.update(schritt=None)
    selbstupdate.merken({"tag_name": "desktop-v9.9.9", "assets": [
        {"name": "x-Windows-Setup.exe", "browser_download_url": "https://boese.example/x-Windows-Setup.exe"}]})
    r = client.post("/api/update/installieren")
    assert r.status_code == 409 and "kein passendes Paket" in r.get_json()["error"]


def test_selbst_update_nur_desktop(client):
    assert client.post("/api/update/installieren").status_code == 400
