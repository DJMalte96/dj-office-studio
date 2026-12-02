"""Seit 1.19 (zweite Runde): DATEV-Vorschau und ZIP mit Belegen, Fahrzeit aus der Route, Erinnerung „Belege fehlen“."""
import io
import zipfile
from datetime import date, timedelta

from erechnung_muster import mail
from test_datev import einrichten, rechnung


def ohne_beleg(client, betrag="12,50", datum="2026-03-03", **mehr):
    r = client.post("/api/ausgaben", json={"belegdatum": datum, "lieferant": "Parkhaus am Markt", "betrag": betrag,
                                           "kategorie": "reise", "notiz": "Automat"} | mehr)
    assert r.status_code == 201, r.get_json()
    return r.get_json()


# ---------- DATEV ----------

def test_vorschau(client):
    assert client.get("/api/datev/vorschau?jahr=2026").get_json()["bereit"] is False
    assert client.get("/api/datev/vorschau?jahr=x").status_code == 400
    einrichten(client)
    rechnung(client)
    ohne_beleg(client, kategorie="sonstiges", betrag="20")
    d = client.get("/api/datev/vorschau?jahr=2026").get_json()
    assert d["bereit"] and d["skr"] == "03" and len(d["buchungen"]) == 2
    ein = next(b for b in d["buchungen"] if b["beleg"] == "037")
    assert ein["soll"] == "1200" and ein["soll_name"] == "Bank" and ein["haben"] == "8192" and ein["betrag"] == 800 and ein["beleg_datei"]
    aus = next(b for b in d["buchungen"] if b["beleg"].startswith("A"))
    assert aus["soll"] == "4900" and aus["haben"] == "1200" and aus["ohne_beleg"] and aus["sonstiges"]
    assert d["einnahmen"] == 800 and d["ausgaben"] == 20 and d["ohne_beleg"] == 1 and d["sonstiges"] == 1 and d["mit_beleg"] == 1


def test_zip_mit_belegen(client):
    einrichten(client)
    rechnung(client)
    a = ohne_beleg(client)
    r = client.post(f"/api/ausgaben/{a['id']}/beleg", data={"datei": (io.BytesIO(mail(text="Parkhaus am Markt\nBetrag 12,50 €\n")), "bon.eml")},
                    content_type="multipart/form-data")
    assert r.status_code == 200, r.get_json()
    ohne_beleg(client, betrag="3", notiz="kein Bon")
    r = client.get("/api/export/datev?jahr=2026&belege=1")
    assert r.status_code == 200 and r.mimetype == "application/zip"
    assert "DATEV_2026_mit_Belegen.zip" in r.headers["Content-Disposition"]
    zf = zipfile.ZipFile(io.BytesIO(r.data))
    namen = zf.namelist()
    assert "EXTF_Buchungsstapel_2026.csv" in namen
    belege = sorted(n for n in namen if n.startswith("Belege/"))
    assert len(belege) == 2, belege                                 # Rechnung 037 + Parkhaus; die Ausgabe ohne Beleg fehlt
    assert any(n.startswith("Belege/037_") and n.endswith(".pdf") for n in belege)
    assert any(n.startswith(f"Belege/A{a['id']}_") and n.endswith(".eml") for n in belege)
    assert zf.read(next(n for n in belege if n.startswith("Belege/037_")))[:4] == b"%PDF"
    assert all(".." not in n and not n.startswith("/") for n in namen)
    # ohne Nummern: Fehler statt ZIP
    client.put("/api/einstellungen", json={"datev_berater": ""})
    assert client.get("/api/export/datev?jahr=2026&belege=1").status_code == 400


# ---------- Fahrzeit aus der Route ----------

def test_fahrzeit_aus_route(client, app_modul, monkeypatch):
    import db
    import strecken
    rid = rechnung(client, bezahlt_am=None)
    with db.connect() as con:
        con.execute("DELETE FROM fahrten")
        con.execute("INSERT INTO fahrten (rechnung_id, datum, start, ziel, km_einfach, hin_zurueck, km_satz)"
                    " VALUES (?, '2026-03-14', 'Weg 1, 12345 Start', 'Halle 2, 54321 Ziel', 100, 1, 0.30)", (rid,))
    x = client.get("/api/stundenlohn?jahr=2026").get_json()["auftritte"][0]
    assert x["stunden"]["fahrt"] == round(200 / 60 * 4) / 4 and not x["fahrzeit_route"]     # noch ohne Route: 60 km/h
    # Kartendienst liefert die Route: 100 km in 75 Minuten → 80 km/h
    antworten = iter([[{"lat": "50.0", "lon": "8.0"}], [{"lat": "51.0", "lon": "9.0"}],
                      {"code": "Ok", "routes": [{"distance": 100000, "duration": 4500}]}])
    monkeypatch.setattr(strecken, "_laden", lambda url, ssl=None: next(antworten))
    assert strecken.strecke_km("Weg 1, 12345 Start", "Halle 2, 54321 Ziel") == 100
    assert round(strecken.fahrzeit_kmh("Weg 1, 12345 Start", "Halle 2, 54321 Ziel")) == 80
    x = client.get("/api/stundenlohn?jahr=2026").get_json()["auftritte"][0]
    assert x["stunden"]["fahrt"] == 2.5 and x["fahrzeit_route"]                               # 200 km / 80 km/h


def test_fahrzeit_nachholen(app_modul, monkeypatch):
    import strecken
    strecken._merken("km:a→b", 50)
    strecken._merken("geo:a", [50, 8])
    strecken._merken("geo:b", [51, 9])
    monkeypatch.setattr(strecken, "_laden", lambda url, ssl=None: {"code": "Ok", "routes": [{"distance": 50000, "duration": 1800}]})
    assert strecken.fahrzeit_nachholen([("a", "b"), ("a", "b"), ("x", "y")]) == 1                # ohne km im Speicher: nichts
    assert strecken.fahrzeit_kmh("a", "b") == 100
    assert strecken.fahrzeit_nachholen([("a", "b")]) == 0                                       # schon da
    strecken._merken("km:c→d", 10)
    monkeypatch.setattr(strecken, "_laden", lambda url, ssl=None: {"code": "Ok", "routes": [{"distance": 1, "duration": float("nan")}]})
    strecken._merken("geo:c", [50, 8]); strecken._merken("geo:d", [50, 8])
    assert strecken.fahrzeit_nachholen([("c", "d")]) == 0 and strecken.fahrzeit_kmh("c", "d") is None


# ---------- Belege fehlen ----------

def test_beleg_kommt_noch(client):
    # ohne Häkchen ist die Notiz Pflicht, mit Häkchen nicht
    r = client.post("/api/ausgaben", json={"belegdatum": "2026-03-03", "lieferant": "Musikhaus", "betrag": "89", "kategorie": "technik"})
    assert r.status_code == 400
    a = ohne_beleg(client, lieferant="Musikhaus", betrag="89", notiz="", beleg_erwartet=True)
    assert a["beleg_erwartet"] == 1
    ohne_beleg(client, betrag="2")                                                                # Parkautomat: kommt nichts mehr
    d = client.get("/api/ausgaben/fehlende-belege").get_json()
    assert d["anzahl"] == 1 and d["liste"][0]["lieferant"] == "Musikhaus" and d["jahre"] == ["2026"]
    pl = client.get("/api/finanzen/euer?jahr=2026").get_json()["pruefliste"]
    assert any(p["text"] == "1 Beleg fehlt noch" and p["aktion"] == "ohne_beleg" for p in pl)
    assert any("1 Ausgabe ohne Beleg – mit Notiz" in p["text"] for p in pl)
    # nachreichen → erledigt
    r = client.post(f"/api/ausgaben/{a['id']}/beleg", data={"datei": (io.BytesIO(mail(text="Musikhaus\nBetrag 89,00 €\n")), "r.eml")},
                    content_type="multipart/form-data")
    assert r.status_code == 200 and r.get_json()["ausgabe"]["beleg_erwartet"] == 0
    assert client.get("/api/ausgaben/fehlende-belege").get_json()["anzahl"] == 0


def test_haekchen_wieder_aus(client):
    a = ohne_beleg(client, beleg_erwartet=True)
    r = client.put(f"/api/ausgaben/{a['id']}", json={"beleg_erwartet": False, "notiz": "kommt doch nicht"})
    assert r.status_code == 200 and r.get_json()["beleg_erwartet"] == 0
    assert client.get("/api/ausgaben/fehlende-belege").get_json()["anzahl"] == 0


def test_abo_ohne_beleg_erinnert(client):
    from test_abos import abo, faellig
    a = abo(client, nachtragen=True)
    f = faellig(client, a["id"])[0]
    r = client.post(f"/api/abos/{a['id']}/termine/{f['datum']}", json={"aktion": "ok"})
    assert r.status_code in (200, 201), r.get_json()
    d = client.get("/api/ausgaben/fehlende-belege").get_json()
    assert d["anzahl"] == 1 and d["liste"][0]["lieferant"] == "Musikpool Beispiel"


def test_meldung_und_abschluss(client, app_modul):
    import abschluss
    import meldungen
    tag = (date.today() - timedelta(days=10)).isoformat()
    ohne_beleg(client, lieferant="Musikhaus", datum=tag, beleg_erwartet=True)
    ohne_beleg(client, lieferant="Ganz neu", datum=date.today().isoformat(), beleg_erwartet=True)   # erst nach einer Woche
    p = [x for x in meldungen.anstehend() if x["art"] == "belege"]
    assert len(p) == 1 and p[0]["text"] == "1 Beleg fehlt noch (Musikhaus)" and p[0]["wieder"] == 7
    jahr = int(tag[:4])
    punkte = abschluss.pruefung(jahr)["punkte"]
    fehlt = [x for x in punkte if x.get("aktion") == "ohne_beleg"]
    assert len(fehlt) == 1 and fehlt[0]["stufe"] == "gelb" and "Musikhaus" in fehlt[0]["klein"]
