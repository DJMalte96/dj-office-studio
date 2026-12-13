"""Version 1.25: Buchungsprotokoll mit Prüfsummenkette (GoBD)."""
import io
import sqlite3
import zipfile

import pytest

import db
import kette
import pruefung
from conftest import neue_rechnung


def eintraege(ohne_fahrten=True):
    """Zu jeder Rechnung legt die App auch die Fahrt an – die steht ebenfalls im Protokoll."""
    with db.connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM buchungsprotokoll ORDER BY nr") if not (ohne_fahrten and r["tabelle"] == "fahrten")]


def test_jede_aenderung_kommt_ins_protokoll(client):
    r = neue_rechnung(client)
    e = eintraege()
    assert [(x["tabelle"], x["bezeichnung"], x["aktion"]) for x in e] == [("rechnungen", "Rechnung 037", "Ausgangsstand")]
    rid = client.get("/api/rechnungen").get_json()[0]["id"]
    inv = client.get(f"/api/rechnungen/{rid}").get_json()
    inv["positionen"][0]["preis"] = 990
    assert client.put(f"/api/rechnungen/{rid}", json=inv).status_code == 200
    assert client.post(f"/api/rechnungen/{rid}/zahlungen", json={"datum": "2026-11-05", "betrag": 100}).status_code in (200, 201)
    e = eintraege()
    folge = [(x["tabelle"], x["aktion"]) for x in e[1:]]
    assert folge[0] == ("rechnungen", "geändert") and folge[-1] == ("teilzahlungen", "angelegt")
    alle = eintraege(False)
    assert all(x["vorher"] == y["hash"] for y, x in zip(alle, alle[1:]))
    assert alle[0]["vorher"] == kette.ANFANG and alle[0]["tabelle"] == "rechnungen"
    # nur Prüfsummen, keine Namen oder Beträge
    with db.connect() as con:
        text = " ".join(str(v) for row in con.execute("SELECT zeit, tabelle, ref_id, bezeichnung, aktion FROM buchungsprotokoll")
                        for v in tuple(row))
        assert all(len(x) == 64 for (x,) in con.execute("SELECT datensatz FROM buchungsprotokoll WHERE datensatz IS NOT NULL"))
    assert "Anna" not in text and "990" not in text
    # nichts geändert → kein neuer Eintrag
    assert kette.fortschreiben() == 0
    k = kette.pruefen()
    assert k["ok"] and k["anzahl"] == len(alle) and k["offen"] == 0 and k["kopf"]["nr"] == len(alle)
    # löschen wird protokolliert
    r2 = neue_rechnung(client, nummer="038")
    rid2 = [x for x in client.get("/api/rechnungen").get_json() if x["nummer"] == "038"][0]["id"]
    assert client.delete(f"/api/rechnungen/{rid2}").status_code == 204
    letzte = [x for x in eintraege() if x["bezeichnung"] == "Rechnung 038"]
    assert [(x["bezeichnung"], x["aktion"], x["datensatz"] is None) for x in letzte] == [("Rechnung 038", "angelegt", False), ("Rechnung 038", "gelöscht", True)]


def test_protokoll_laesst_sich_nicht_aendern(client):
    neue_rechnung(client)
    with db.connect() as con:
        for sql in ("UPDATE buchungsprotokoll SET aktion = 'x'", "DELETE FROM buchungsprotokoll"):
            with pytest.raises(sqlite3.IntegrityError, match=db.PROTOKOLL_FEST):
                con.execute(sql)


def test_nachtraeglich_veraendert_wird_erkannt(client):
    neue_rechnung(client)
    neue_rechnung(client, nummer="038")
    con = sqlite3.connect(db.DB_PATH)
    con.execute("DROP TRIGGER protokoll_fest_update")
    con.execute("UPDATE buchungsprotokoll SET datensatz = 'abc' WHERE nr = 1")
    con.commit(); con.close()
    k = kette.pruefen()
    assert not k["ok"] and any("nachträglich verändert" in f for f in k["fehler"])
    funde = pruefung.daten_pruefen()
    assert any(f["bereich"] == "Buchungsprotokoll" and f["schwer"] for f in funde)


def test_aenderung_ausserhalb_der_app(client):
    neue_rechnung(client)
    con = sqlite3.connect(db.DB_PATH)   # z. B. mit einem Datenbank-Programm, während die App nicht läuft
    con.execute("UPDATE rechnungen SET gesamt = 1")
    con.commit(); con.close()
    assert kette.fortschreiben(extern=True) == 1
    e = eintraege()[-1]
    assert e["aktion"] == kette.EXTERN and e["bezeichnung"] == "Rechnung 037"
    assert kette.pruefen()["ok"]                       # die Kette selbst ist in Ordnung …
    funde = pruefung.daten_pruefen()                   # … aber die Prüfung meldet die Änderung
    assert any("außerhalb der App geändert" in f["text"] and f["ziel"]["tab"] == "liste" for f in funde)
    d = client.get("/api/pruefung").get_json()
    assert d["kette"]["ok"] and d["kette"]["extern"] == 1


def test_hintergrundspalten_zaehlen_nicht(client):
    with db.connect() as con:
        con.execute("INSERT INTO ausgaben (status, belegdatum, lieferant, kategorie, betrag) VALUES ('neu', '2026-11-02', 'Musikhaus Beispiel', 'technik', 10)")
    kette.fortschreiben()
    n = len(eintraege())
    with db.connect() as con:
        con.execute("UPDATE ausgaben SET ocr = 'erkannter Text', ocr_versuche = 2")
    assert kette.fortschreiben() == 0 and len(eintraege()) == n
    with db.connect() as con:
        con.execute("UPDATE ausgaben SET betrag = 12")
    assert kette.fortschreiben() == 1


def test_export_und_csv(client):
    neue_rechnung(client)
    r = client.get("/api/buchungsprotokoll.csv")
    assert r.status_code == 200 and "Rechnung 037" in r.get_data(as_text=True)
    z = zipfile.ZipFile(io.BytesIO(client.get("/api/export/betriebspruefung?jahr=2026").data))
    assert "Buchungsprotokoll.csv" in z.namelist()
    k = client.get("/api/buchungsprotokoll").get_json()
    assert k["ok"] and k["anzahl"] >= 1
    assert f"Buchungsprotokoll: Eintrag {k['kopf']['nr']} vom" in z.read("LIESMICH.txt").decode()


def test_sicherung_einspielen_mit_veraenderter_kette(client, tmp_path):
    """Eine eingespielte Sicherung, in der jemand die Kette verändert hat, fällt bei der Prüfung auf."""
    import shutil
    neue_rechnung(client)
    pfad = tmp_path / "s.db"
    shutil.copy(db.DB_PATH, pfad)
    con = sqlite3.connect(pfad)
    con.execute("DROP TRIGGER protokoll_fest_update")
    con.execute("UPDATE rechnungen SET gesamt = 5")
    con.execute("UPDATE buchungsprotokoll SET datensatz = 'abc'")
    con.commit(); con.close()
    r = client.post("/api/backup", data={"datei": (io.BytesIO(pfad.read_bytes()), "s.db")}, content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    k = kette.pruefen()
    assert not k["ok"]
    with db.connect() as con:   # Sperre ist danach wieder da
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("DELETE FROM buchungsprotokoll")


# ---------- Preiskalkulator: Festpreis ohne Stunden ----------

def test_festpreis_ohne_stunden(client):
    import preisliste
    liste = {"leistungen": [{"name": "Kofferjob fest", "art": "fest", "preis": "400", "stunden": 5, "weitere": 50}],
             "extras": [], "zuschlaege": [], "anfahrt": {"satz": 0.5}}
    r = client.put("/api/preislisten/2026", json={"liste": liste})
    assert r.status_code == 200, r.get_json()
    l = r.get_json()["listen"]["2026"]["leistungen"][0]
    assert l == {"name": "Kofferjob fest", "art": "fest", "preis": 400.0, "stunden": 0.0, "weitere": None, "baustein": None}
    assert preisliste.preis_fuer(l, 0) == preisliste.preis_fuer(l, 3) == preisliste.preis_fuer(l, 11) == 400.0
    # neues Jahr mit Erhöhung: auch der Festpreis steigt
    assert client.post("/api/preislisten/2027/neu", json={"prozent": 10, "runden": 5}).status_code == 200
    assert client.get("/api/preislisten").get_json()["listen"]["2027"]["leistungen"][0]["preis"] == 440.0


# ---------- Doppelt bezahlt? ----------

def _ausgabe(client, **w):
    werte = {"belegdatum": "2026-05-03", "lieferant": "Musikhaus Klang", "betrag": "129", "kategorie": "technik", "notiz": "Quittung verloren"} | w
    r = client.post("/api/ausgaben", json=werte)
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def test_doppelt_bezahlt(client):
    a = _ausgabe(client)
    b = _ausgabe(client, belegdatum="2026-05-06", lieferant="MUSIKHAUS-Klang")   # Schreibweise egal
    _ausgabe(client, belegdatum="2026-05-30")                                      # zu weit weg
    _ausgabe(client, belegdatum="2026-05-04", betrag="130")                        # anderer Betrag
    _ausgabe(client, belegdatum="2026-05-04", lieferant="Parkhaus")                # anderer Lieferant
    p = client.get("/api/ausgaben/doppelt?jahr=2026").get_json()
    assert [(x["a"]["id"], x["b"]["id"]) for x in p] == [(a, b)]
    assert p[0]["a"]["betrag"] == 129 and p[0]["b"]["datum"] == "2026-05-06"
    assert client.get("/api/ausgaben/doppelt?jahr=2025").get_json() == []
    # „Beides richtig“ → nicht mehr gemeldet
    assert client.post("/api/ausgaben/kein-doppel", json={"a": b, "b": a}).status_code == 200
    assert client.get("/api/ausgaben/doppelt").get_json() == []
    assert client.post("/api/ausgaben/kein-doppel", json={"a": a, "b": a}).status_code == 400
    assert client.post("/api/ausgaben/kein-doppel", json={"a": "x"}).status_code == 400
    # dieselbe Datei (aufgeteilt o. Ä.) zählt nicht, Papierkorb auch nicht
    c = _ausgabe(client, lieferant="Kabelwelt", betrag="20")
    d = _ausgabe(client, lieferant="Kabelwelt", betrag="20", belegdatum="2026-05-05")
    with db.connect() as con:
        con.execute("UPDATE ausgaben SET beleg_pruefsumme = 'gleich' WHERE id IN (?, ?)", (c, d))
    e = _ausgabe(client, lieferant="Lichtladen", betrag="55")
    _ausgabe(client, lieferant="Lichtladen", betrag="55", belegdatum="2026-05-02")
    client.delete(f"/api/ausgaben/{e}")
    assert client.get("/api/ausgaben/doppelt").get_json() == []


# ---------- Jahres-Checkliste ----------

def test_checkliste(client):
    c = client.get("/api/finanzen/euer?jahr=2026").get_json()["checkliste"]
    assert c["jahr"] == 2026 and 0 < c["erledigt"] < c["gesamt"]
    texte = [p["text"] for p in c["punkte"]]
    assert "Keine doppelt erfassten Ausgaben gefunden" in texte and "Alle Abo-Abbuchungen bestätigt" in texte
    assert any(p["stufe"] == "warn" and "Sicherung" in p["text"] for p in c["punkte"])   # noch nie gesichert
    haken = [p for p in c["punkte"] if p["stufe"] == "haken"]
    assert [p["schluessel"] for p in haken] == ["konto", "bar", "privat"] and not any(p["an"] for p in haken)
    # doppelt bezahlt taucht auf
    _ausgabe(client)
    _ausgabe(client, belegdatum="2026-05-04")
    c2 = client.get("/api/finanzen/euer?jahr=2026").get_json()["checkliste"]
    assert any(p["stufe"] == "warn" and "doppelt" in p["text"] and p["aktion"] == "ausgaben" for p in c2["punkte"])
    # abhaken – je Jahr
    r = client.put("/api/checkliste/2026/haken", json={"schluessel": "konto", "an": True})
    assert r.status_code == 200 and r.get_json()["erledigt"] == c2["erledigt"] + 1
    assert [p["an"] for p in r.get_json()["punkte"] if p["stufe"] == "haken"] == [True, False, False]
    assert not any(p.get("an") for p in client.get("/api/finanzen/euer?jahr=2025").get_json()["checkliste"]["punkte"])
    r = client.put("/api/checkliste/2026/haken", json={"schluessel": "konto", "an": False})
    assert r.get_json()["erledigt"] == c2["erledigt"]
    assert client.put("/api/checkliste/2026/haken", json={"schluessel": "irgendwas", "an": True}).status_code == 400
    # geprüfte Sicherung und Datencheck → erledigt
    pruefung.sicherung_merken(True, "ok", "probe")
    pruefung.daten_jetzt("test")
    c3 = client.get("/api/finanzen/euer?jahr=2026").get_json()["checkliste"]
    assert any(p["stufe"] == "ok" and p["text"].startswith("Sicherung geprüft") for p in c3["punkte"])
    assert any(p["stufe"] == "ok" and p["text"].startswith("Datencheck ohne Probleme") for p in c3["punkte"])
