"""Seit 1.22: Zuschläge für besondere Termine, „Was ist neu?“, Prüfung im Hintergrund (Sicherung, Daten, Speicher),
Export für die Betriebsprüfung. Nur ausgedachte Daten."""
import io
import os
import time
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from conftest import KUNDE


def rechnung(client, nummer="050", feier="2026-12-31", positionen=None, **extra):
    r = client.post("/api/rechnungen", json={
        "nummer": nummer, "datum": "2026-12-01", "kunde": KUNDE, "zahlungsbedingung": "Bitte innerhalb von 8 Tagen überweisen.",
        "positionen": positionen or [{"beschreibung": "DJ – Silvesterparty", "lieferdatum": feier, "preis": 800}], **extra})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


# ---------- Feiertage ----------

def test_feiertage_bund_und_laender():
    import zuschlaege as z
    assert z.ostersonntag(2026) == date(2026, 4, 5) and z.ostersonntag(2027) == date(2027, 3, 28)
    bund = z.feiertage(2026)
    assert bund[date(2026, 4, 3)] == "Karfreitag" and bund[date(2026, 5, 14)] == "Christi Himmelfahrt"
    assert bund[date(2026, 5, 25)] == "Pfingstmontag" and date(2026, 6, 4) not in bund   # Fronleichnam nur in einigen Ländern
    assert z.feiertage(2026, "BY")[date(2026, 6, 4)] == "Fronleichnam"
    assert z.feiertage(2026, "SN")[date(2026, 11, 18)] == "Buß- und Bettag"
    assert z.feiertage(2023, "SN")[date(2023, 11, 22)] == "Buß- und Bettag"
    assert z.feiertage(2026, "NI")[date(2026, 10, 31)] == "Reformationstag"
    assert date(2026, 10, 31) not in z.feiertage(2026, "BY")
    assert z.feiertage(2026, "BE")[date(2026, 3, 8)] == "Internationaler Frauentag"


# ---------- Zuschläge ----------

def test_regeln_speichern_und_hoechster_zuschlag_gilt(client):
    r = client.put("/api/zuschlaege", json={"bundesland": "BY", "regeln": [
        {"name": "Silvester", "art": "datum", "wert": "31.12.", "prozent": 50},
        {"name": "", "art": "wochentag", "wert": "3", "prozent": 10},          # Donnerstag
        {"name": "Feiertag", "art": "feiertag", "wert": "", "prozent": "25"}]})
    assert r.status_code == 200, r.get_json()
    d = r.get_json()
    assert d["bundesland"] == "BY" and d["regeln"][0]["wert"] == "12-31" and d["regeln"][1]["name"] == "Donnerstag"
    # 31.12.2026 ist ein Donnerstag: Silvester (50 %) schlägt Donnerstag (10 %) – nicht addiert
    t = client.get("/api/zuschlag?datum=2026-12-31").get_json()["zuschlag"]
    assert t == {"name": "Silvester", "prozent": 50.0, "grund": "31.12."}
    assert client.get("/api/zuschlag?datum=2026-06-04").get_json()["zuschlag"]["grund"] == "Fronleichnam"   # BY
    assert client.get("/api/zuschlag?datum=2026-06-05").get_json()["zuschlag"] is None
    assert client.get("/api/zuschlag?datum=kaputt").get_json()["zuschlag"] is None
    for falsch in ({"art": "datum", "wert": "31.02.", "prozent": 10}, {"art": "datum", "wert": "12-31", "prozent": 0},
                   {"art": "wochentag", "wert": "9", "prozent": 10}, {"art": "mond", "wert": "", "prozent": 10}):
        assert client.put("/api/zuschlaege", json={"regeln": [falsch]}).status_code == 400
    assert client.put("/api/zuschlaege", json={"regeln": [], "bundesland": "XX"}).status_code == 400


def test_kaputte_regeln_stoeren_nicht(app_modul):
    import db
    import zuschlaege
    db.save_settings({"zuschlag_regeln": "{kaputt"})
    assert zuschlaege.passend("2026-12-31") is None


def test_zuschlag_position_rechnet_der_server(client):
    rid = rechnung(client, positionen=[
        {"beschreibung": "DJ – Silvesterparty", "lieferdatum": "2026-12-31", "preis": 800},
        {"beschreibung": "Lichttechnik", "lieferdatum": "2026-12-31", "preis": 200},
        {"beschreibung": "Zuschlag Silvester 50 %", "lieferdatum": "", "preis": 1, "zuschlag": {"prozent": 50}},
        {"beschreibung": "Stammkundenrabatt", "lieferdatum": "", "preis": 0, "nachlass": {"art": "prozent", "wert": 10}}])
    inv = client.get(f"/api/rechnungen/{rid}").get_json()
    zs = next(p for p in inv["positionen"] if p.get("zuschlag"))
    nl = next(p for p in inv["positionen"] if p.get("nachlass"))
    assert zs["preis"] == 500.0 and zs["lieferdatum"] == "2026-12-31"     # 50 % von 1000, nicht vom Browser
    assert nl["preis"] == -150.0                                          # Nachlass gilt auch auf den Zuschlag
    assert inv["gesamt"] == 1350.0
    a = client.post("/api/angebote", json={"nummer": "A-050", "datum": "2026-11-01", "kunde": KUNDE, "positionen": [
        {"beschreibung": "DJ", "lieferdatum": "2026-12-31", "preis": 600},
        {"beschreibung": "Zuschlag", "preis": 0, "zuschlag": {"prozent": "25"}}]})
    assert a.status_code == 201, a.get_json()
    ang = client.get(f"/api/angebote/{a.get_json()['id']}").get_json()
    assert ang["gesamt"] == 750.0
    for falsch in ({"prozent": 0}, {"prozent": 500}, "ja", {"prozent": "viel"}):
        r = client.post("/api/rechnungen", json={"nummer": "051", "datum": "2026-12-01", "kunde": KUNDE, "zahlungsbedingung": "8 Tage",
                                                 "positionen": [{"beschreibung": "DJ", "lieferdatum": "2026-12-31", "preis": 100},
                                                                {"beschreibung": "Z", "preis": 0, "zuschlag": falsch}]})
        assert r.status_code == 400
    zwei = [{"beschreibung": "DJ", "lieferdatum": "2026-12-31", "preis": 100}] + [{"beschreibung": f"Z{i}", "preis": 0, "zuschlag": {"prozent": 10}} for i in range(2)]
    r = client.post("/api/rechnungen", json={"nummer": "052", "datum": "2026-12-01", "kunde": KUNDE, "zahlungsbedingung": "8 Tage", "positionen": zwei})
    assert r.status_code == 400 and "nur einen Zuschlag" in r.get_json()["error"]


# ---------- Was ist neu? ----------

def test_neuigkeiten_nur_nach_update(client, app_modul):
    import db
    import neuigkeiten
    assert neuigkeiten.eintraege()[0]["version"] == app_modul.APP_VERSION   # Text zur aktuellen Version ist geschrieben
    assert client.get("/api/neuigkeiten").get_json()["neu"] == []           # neue Installation: nichts zeigen …
    assert db.get_settings()["_neu_gesehen"] == app_modul.APP_VERSION      # … nur merken
    with db.connect() as con:
        con.execute("DELETE FROM einstellungen WHERE schluessel = '_neu_gesehen'")   # Update von einer Version vor 1.22
    neu = client.get("/api/neuigkeiten").get_json()["neu"]
    assert [v["version"] for v in neu] == [app_modul.APP_VERSION] and neu[0]["punkte"]
    assert client.post("/api/neuigkeiten/gesehen").status_code == 200
    assert client.get("/api/neuigkeiten").get_json()["neu"] == []
    db.save_settings({"_neu_gesehen": neuigkeiten.eintraege()[1]["version"]})   # von der Version davor
    assert [v["version"] for v in client.get("/api/neuigkeiten").get_json()["neu"]] == [app_modul.APP_VERSION]
    assert client.get("/api/neuigkeiten/alle").get_json()["neu"]


def test_neuigkeiten_mehrere_versionen(app_modul, tmp_path, monkeypatch):
    import db
    import neuigkeiten
    datei = tmp_path / "neu.md"
    datei.write_text("# x\n\n## 1.24.0\n- vier\n\n## 1.23.0\n- drei\n\n## 1.22.0\n- zwei\n\n## kaputt\n- nix\n", encoding="utf-8")
    monkeypatch.setattr(neuigkeiten, "DATEI", str(datei))
    db.save_settings({"_neu_gesehen": "1.22.0"})
    assert [v["version"] for v in neuigkeiten.offen("1.24.0")] == ["1.24.0", "1.23.0"]
    assert [v["version"] for v in neuigkeiten.offen("1.23.0")] == ["1.23.0"]


# ---------- Sicherung prüfen ----------

def test_komplette_sicherung_wird_geprueft(client, app_modul, tmp_path):
    import pruefung
    rechnung(client)
    buf = io.BytesIO()
    app_modul.sicherung_schreiben(buf)
    buf.seek(0)
    e = pruefung.zip_pruefen(buf)
    assert e["anzahl"]["rechnungen"] == 1
    # beschädigte ZIP: ein Byte mitten in der Datenbank verändert
    kaputt = bytearray(buf.getvalue())
    with zipfile.ZipFile(io.BytesIO(bytes(kaputt))) as zf:
        start = zf.getinfo("rechnungen.db").header_offset + 80
    kaputt[start] ^= 0xFF
    with pytest.raises(pruefung.SicherungKaputt):
        pruefung.zip_pruefen(io.BytesIO(bytes(kaputt)))
    with pytest.raises(pruefung.SicherungKaputt):
        pruefung.zip_pruefen(io.BytesIO(buf.getvalue()[:len(buf.getvalue()) // 2]))
    ohne = io.BytesIO()
    with zipfile.ZipFile(ohne, "w") as zf:
        zf.writestr("info.json", "{}")
    with pytest.raises(pruefung.SicherungKaputt, match="Datenbank"):
        pruefung.zip_pruefen(ohne)


def test_heruntergeladene_sicherung_ist_geprueft(client):
    import pruefung
    rechnung(client)
    r = client.get("/api/backup")
    assert r.status_code == 200
    s = pruefung.stand()["sicherung"]
    assert s["ok"] and s["quelle"] == "download" and "1 Rechnung," in s["text"]


def test_verschluesselte_sicherung_aufbau(client, app_modul, tmp_path):
    import pruefung
    import sicherung
    rechnung(client)
    client.post("/api/sicherung/passwort", json={"neu": "geheim-geheim-42"})
    pfad = tmp_path / "s.djos"
    sicherung.verschluesselt_schreiben(str(pfad))
    assert pruefung.stand()["sicherung"]["ok"]
    assert pruefung.verschluesselt_pruefen(str(pfad)) > 0
    assert "vollständig" in pruefung.datei_pruefen(str(pfad))
    assert "1 Rechnung," in pruefung.datei_pruefen(str(pfad), "geheim-geheim-42")
    daten = pfad.read_bytes()
    (tmp_path / "kurz.djos").write_bytes(daten[:-10])
    (tmp_path / "lang.djos").write_bytes(daten + b"x")
    for n in ("kurz.djos", "lang.djos"):
        with pytest.raises(pruefung.SicherungKaputt):
            pruefung.verschluesselt_pruefen(str(tmp_path / n))
    with pytest.raises(pruefung.SicherungKaputt, match="nicht vollständig"):
        pruefung.verschluesselt_pruefen(str(pfad), groesse=1)
    # Passwort-Prüfung über die API (ohne automatische Sicherungen: frisch verschlüsselte Probe)
    assert client.post("/api/pruefung/passwort", json={"passwort": "falsch-falsch"}).status_code == 400
    d = client.post("/api/pruefung/passwort", json={"passwort": "geheim-geheim-42"}).get_json()
    assert d["ok"] and "verschlüsselte Probe" in d["ergebnis"]


def test_verschluesselt_mit_genau_vollen_bloecken(tmp_path, app_modul, monkeypatch):
    import pruefung
    import verschluesselung as vs
    monkeypatch.setattr(vs, "BLOCK", 1024)
    pub, priv = vs.schluessel_erzeugen("geheim-geheim-42")
    for groesse in (2048, 2049, 10):
        pfad = tmp_path / f"{groesse}.djos"
        with open(pfad, "wb") as z:
            vs.verschluesseln(io.BytesIO(b"a" * groesse), z, pub, priv)
        assert pruefung.verschluesselt_pruefen(str(pfad), groesse) == groesse


def test_tageskopie_prueft(client, app_modul, tmp_path):
    import db
    import pruefung
    import sicherung
    client.post("/api/sicherung/passwort", json={"neu": "geheim-geheim-42"})
    ordner = tmp_path / "cloud"
    ordner.mkdir()
    db.save_settings({"sicherung_kopie_ordner": str(ordner)})
    assert sicherung.tageskopie(erzwingen=True)
    assert pruefung.stand()["sicherung"]["quelle"] == "verschluesselt"


# ---------- Datencheck ----------

def test_datencheck_findet_probleme(client, app_modul, tmp_path):
    import db
    import meldungen
    import pruefung
    rid = rechnung(client)
    assert pruefung.daten_pruefen() == []
    with db.connect() as con:
        con.execute("INSERT INTO ausgaben (status, lieferant, betrag, beleg_datei) VALUES ('ok', 'Musikhaus Beispiel', 99, 'belege/weg.pdf')")
        con.execute("UPDATE rechnungen SET gesamt = 999 WHERE id = ?", (rid,))
        con.execute("INSERT INTO teilzahlungen (rechnung_id, datum, betrag) VALUES (?, '2026-12-02', 5000)", (rid,))
    funde = pruefung.daten_pruefen()
    texte = " | ".join(f["text"] for f in funde)
    assert "Belegdatei fehlt: Musikhaus Beispiel" in texte
    assert "Gesamtbetrag passt nicht" in texte and "mehr Zahlungen" in texte
    assert any(f["ziel"].get("tab") == "ausgaben" for f in funde)
    s = client.post("/api/pruefung/jetzt").get_json()
    assert not s["stand"]["daten"]["ok"] and s["stand"]["daten"]["anzahl"] == 3
    assert s["stand"]["sicherung"]["ok"] and s["stand"]["sicherung"]["quelle"] == "probe"
    assert [p["art"] for p in client.get("/api/pruefung/kurz").get_json()["probleme"]] == ["daten"]
    punkte = [p for p in meldungen.anstehend(heute=date(2026, 12, 2)) if p["art"] == "pruefung"]
    assert punkte and "3 Probleme" in punkte[0]["text"]


def test_pruefung_faellig_nach_woche_und_update(app_modul):
    import pruefung
    assert pruefung.faellig() == "update"
    pruefung.alles_pruefen()
    assert pruefung.faellig() is None
    assert pruefung.faellig(datetime.now() + timedelta(days=8)) == "woche"
    pruefung._merken("version", "1.0.0")
    assert pruefung.faellig() == "update"


# ---------- Speicher ----------

def test_speicher_und_aufraeumen(app_modul, tmp_path, monkeypatch):
    import pruefung
    ordner = tmp_path / "sicherungen"
    ordner.mkdir()
    alt = time.time() - 90 * 86400
    for i in range(8):   # 8 alte Sicherungen vor dem Einspielen …
        p = ordner / f"vor-wiederherstellung_2026-0{i + 1}-01_10-00-00.db"
        p.write_bytes(b"x" * 100)
        os.utime(p, (alt, alt))
    frisch = ordner / "vor-wiederherstellung_2026-12-01_10-00-00.db"   # … und eine neue
    frisch.write_bytes(b"x" * 100)
    (ordner / "bereit").mkdir()
    rest = ordner / "bereit" / "abc"
    rest.write_bytes(b"y")
    os.utime(rest, (alt, alt))
    weg, frei = pruefung.alte_sicherungen_aufraeumen()
    bleiben = sorted(p.name for p in ordner.glob("vor-wiederherstellung_*.db"))
    assert len(bleiben) == 5 and frisch.name in bleiben and weg == 5 and frei == 401
    sp = pruefung.speicher()
    assert {t["name"] for t in sp["teile"]} >= {"Datenbank", "Belege", "Automatische Sicherungen"}
    assert sp["frei"] and not sp["knapp"]
    monkeypatch.setattr(pruefung, "KNAPP_BYTES", 10 ** 18)
    pruefung.speicher_pruefen()
    assert [p["art"] for p in pruefung.probleme()] == ["speicher"]


# ---------- Export für die Betriebsprüfung ----------

def test_export_betriebspruefung(client, app_modul):
    from lxml import etree
    rechnung(client, positionen=[{"beschreibung": "DJ – Silvester; mit \"Lichtshow\"", "lieferdatum": "2026-12-31", "preis": 800},
                                 {"beschreibung": "=Formel", "lieferdatum": "2026-12-31", "preis": 50}])
    rechnung(client, nummer="049", feier="2025-12-31")   # Rechnungsdatum 2026 zählt, nicht der Tag der Feier
    r = client.get("/api/export/betriebspruefung?jahr=2026")
    assert r.status_code == 200 and "Betriebspruefung_2026.zip" in r.headers["Content-Disposition"]
    zf = zipfile.ZipFile(io.BytesIO(r.data))
    namen = set(zf.namelist())
    assert {"index.xml", "gdpdu-01-09-2004.dtd", "LIESMICH.txt", "rechnungen.csv", "positionen.csv", "ausgaben.csv"} <= namen
    assert len([n for n in namen if n.startswith("Rechnungen/") and n.endswith(".pdf")]) == 2
    # index.xml ist gültig nach der DTD und beschreibt jede Tabelle mit allen Spalten
    # Die offizielle DTD hat zwei mehrdeutige Inhaltsmodelle („Command*“ vor und nach Table/Media), die libxml2
    # nicht annimmt – für die Prüfung wird nur dieses hintere „Command*“ weggelassen, sonst gilt sie unverändert.
    text = zf.read("gdpdu-01-09-2004.dtd").decode()
    text = text.replace("(Name, Command*, Table*, Command*, AcceptNoTables?)", "(Name, Command*, Table*, AcceptNoTables?)")
    text = text.replace("(Extension*, Version, DataSupplier?, Command*, Media+, Command*)", "(Extension*, Version, DataSupplier?, Command*, Media+)")
    dtd = etree.DTD(io.StringIO(text))
    xml = etree.fromstring(zf.read("index.xml"))
    assert dtd.validate(xml), dtd.error_log.filter_from_errors()
    for t in xml.iter("Table"):
        url = t.findtext("URL")
        spalten = len(t.findall(".//VariableColumn")) + len(t.findall(".//VariablePrimaryKey"))
        for zeile in zf.read(url).decode("utf-8").split("\r\n")[:-1]:
            assert len(_felder(zeile)) == spalten, (url, zeile)
    pos = zf.read("positionen.csv").decode("utf-8")
    assert '"DJ – Silvester; mit ""Lichtshow"""' in pos and "800,00" in pos and "31.12.2026" in pos
    assert "\"'=Formel\"" in pos                       # keine Formel für Excel
    re_ = zf.read("rechnungen.csv").decode("utf-8")
    assert re_.count("\r\n") == 2 and '"050";01.12.2026;31.12.2026' in re_
    assert client.get("/api/export/betriebspruefung?jahr=abc").status_code == 400


def _felder(zeile):
    """CSV-Zeile mit ; und "…" zerlegen (wie ein Prüfprogramm)."""
    import csv
    return next(csv.reader([zeile], delimiter=";", quotechar='"'))
