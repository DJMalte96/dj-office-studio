"""Version 1.29: Preisjahr verschieben – neue Preise gelten z. B. erst ab März."""
from datetime import date

import preisliste
from test_124 import LISTE


def _zuschlag(client, tag):
    return client.get(f"/api/zuschlag?datum={tag}").get_json()["zuschlag"]["prozent"]


def test_ohne_einstellung_gilt_januar():
    assert preisliste.ab_monat({}) == 1
    assert preisliste.ab_monat({"preise_ab_monat": 13}) == 1
    assert preisliste.ab_monat({"preise_ab_monat": "x"}) == 1
    assert preisliste.preisjahr("2028-02-10", {}) == 2028
    assert preisliste.zeitraum(2027, {}) == (date(2027, 1, 1), date(2027, 12, 31))


def test_preisjahr_ab_maerz():
    a = {"preise_ab_monat": 3}
    assert preisliste.preisjahr("2028-02-29", a) == 2027
    assert preisliste.preisjahr("2028-03-01", a) == 2028
    assert preisliste.preisjahr(date(2027, 12, 31), a) == 2027
    assert preisliste.zeitraum(2027, a) == (date(2027, 3, 1), date(2028, 2, 29))
    assert preisliste.zeitraum(2026, {"preise_ab_monat": 12}) == (date(2026, 12, 1), date(2027, 11, 30))


def test_ab_monat_speichern_und_zuschlaege_folgen(client):
    alt = dict(LISTE, zuschlaege=[{"name": "Feiertag", "art": "wochentag", "wert": "5", "prozent": 10}])
    neu = dict(LISTE, zuschlaege=[{"name": "Feiertag", "art": "wochentag", "wert": "5", "prozent": 20}])
    assert client.put("/api/preislisten/2027", json={"liste": alt}).status_code == 200
    assert client.put("/api/preislisten/2028", json={"liste": neu}).status_code == 200
    assert _zuschlag(client, "2028-02-12") == 20          # Samstag – bisher: Jahr der Feier
    r = client.put("/api/preislisten/ab-monat", json={"ab_monat": 3})
    assert r.status_code == 200 and r.get_json()["ab_monat"] == 3
    assert _zuschlag(client, "2028-02-12") == 10          # Februar 2028 gehört jetzt noch zu 2027
    assert _zuschlag(client, "2028-03-04") == 20
    for falsch in (0, 13, "3", True, None):
        assert client.put("/api/preislisten/ab-monat", json={"ab_monat": falsch}).status_code == 400
    assert client.get("/api/preislisten").get_json()["ab_monat"] == 3


def test_preisblatt_mit_zeitraum(client):
    assert client.put("/api/preislisten/2027", json={"liste": LISTE}).status_code == 200
    client.put("/api/preislisten/ab-monat", json={"ab_monat": 3})
    r = client.post("/api/preislisten/2027/blatt", json={})
    assert r.status_code == 200 and r.data[:4] == b"%PDF"


# ---------- Zeitaufwand je Rechnungsposten ----------

def _rechnung(client, nr, text, tag="2026-10-03", preis=350):
    r = client.post("/api/rechnungen", json={"nummer": nr, "datum": tag, "kunde": {"name": "Erfunden GmbH", "strasse": "Musterweg 1", "plz": "12345", "ort": "Musterstadt"}, "zahlungsbedingung": "8 Tage",
                                             "fahrt_erfassen": False, "positionen": [{"beschreibung": text, "lieferdatum": tag, "preis": preis}]})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id"]


def test_aufwand_je_rechnungsposten(client):
    client.put("/api/einstellungen", json={"aufwand_vorbereitung": "2", "aufwand_aufbau": "1,5", "aufwand_abbau": "1"})
    koffer = client.post("/api/textbausteine", json={"titel": "Kofferjob", "text": "",
                                                     "aufwand_vorbereitung": "0,5", "aufwand_aufbau": "0,25", "aufwand_abbau": ""})
    assert koffer.status_code == 201, koffer.get_json()
    t = next(x for x in client.get("/api/textbausteine").get_json() if x["titel"] == "Kofferjob")
    assert (t["aufwand_vorbereitung"], t["aufwand_aufbau"], t["aufwand_abbau"]) == (0.5, 0.25, None)
    k = _rechnung(client, "101", "DJ – Tätigkeit Kofferjob – 20:00 Uhr bis 2:00 Uhr")
    h = _rechnung(client, "102", "DJ – Tätigkeit Hochzeit – 18:00 Uhr bis 1:00 Uhr", preis=960)
    an = {x["rechnung_id"]: x for x in client.get("/api/stundenlohn?jahr=2026").get_json()["auftritte"]}
    assert an[k]["stunden"] == {"spiel": 6.0, "vorbereitung": 0.5, "aufbau": 0.25, "abbau": 1.0, "fahrt": 0.0}
    assert an[k]["summe_stunden"] == 7.75
    assert an[h]["stunden"]["aufbau"] == 1.5 and an[h]["summe_stunden"] == 11.5   # Hochzeit ohne eigene Zeiten: Einstellungen
    # eigene Zeiten am Auftritt gehen weiter vor
    client.put(f"/api/stundenlohn/{k}", json={"aufbau": "1"})
    x = client.get(f"/api/stundenlohn?rechnungen={k}").get_json()["auftritte"][0]
    assert x["stunden"]["aufbau"] == 1.0 and x["vorschlag"]["aufbau"] == 0.25


def test_aufwand_ungueltig(client):
    for falsch in ("abc", "-1", "30"):
        r = client.post("/api/textbausteine", json={"titel": "Kofferjob", "aufwand_aufbau": falsch})
        assert r.status_code == 400, falsch


def test_posten_erkennen():
    import stundenlohn
    bausteine = [{"titel": "Hochzeit", "text": "DJ – Tätigkeit Hochzeit – {von} Uhr bis {bis} Uhr"},
                 {"titel": "Kofferjob", "text": "Tätigkeit (Kofferjob) {von} bis {bis}"}]
    assert stundenlohn.posten_zu([{"beschreibung": "Tätigkeit (Kofferjob) 20:00 bis 2:00"}], bausteine)["titel"] == "Kofferjob"
    assert stundenlohn.posten_zu([{"beschreibung": "Anzahlung vom 01.02."}, {"beschreibung": "Hochzeit Müller"}], bausteine)["titel"] == "Hochzeit"
    assert stundenlohn.posten_zu([{"beschreibung": "Technikverleih"}], bausteine) is None


# ---------- Links in Hinweisen (data-gehe) ----------

def test_hinweis_links_zeigen_nicht_ins_leere():
    import re
    from pathlib import Path
    static = Path(__file__).resolve().parent.parent / "rechnungen" / "app" / "static"
    html = (static / "index.html").read_text(encoding="utf-8")
    quellen = html + "".join(p.read_text(encoding="utf-8") for p in static.glob("*.js"))
    links = re.findall(r'data-gehe="([^"]+)"(?: data-thema="([^"]*)")?(?: data-ziel="([^"]*)")?', quellen)
    assert len(links) >= 13
    for gehe, thema, ziel in links:
        assert f'id="tab-{gehe}"' in html, gehe
        if thema:
            assert f'data-thema="{thema}"' in html, thema
        if ziel.startswith("#"):
            assert f'id="{ziel[1:]}"' in html, ziel
        elif ziel:
            assert re.search(r"\[name=(\w+)\]", ziel) and f'name="{ziel[6:-1]}"' in html, ziel


def test_handbuch_oeffnet_internetlinks_im_browser():
    import handbuch
    h = handbuch.html()
    assert h and 'href="https://github.com/DJMalte96/dj-office-studio/blob/main/docs/video/DJ-Office-Studio-Schnelleinstieg.mp4" target="_blank" rel="noopener"' in h
    assert 'src="api/handbuch/bilder/schnelleinstieg-video.webp"' in h
