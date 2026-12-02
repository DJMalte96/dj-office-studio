"""Seit 1.19: DATEV-Export (Buchungsstapel, EXTF 700, Formatversion 13)."""
import io
import zipfile


def stapel(client, jahr=2026):
    r = client.get(f"/api/export/datev?jahr={jahr}")
    assert r.status_code == 200, r.get_json()
    text = r.data.decode("cp1252")
    zeilen = text.split("\r\n")
    assert zeilen[-1] == ""
    return zeilen[0].split(";"), zeilen[1].split(";"), [z.split(";") for z in zeilen[2:-1]]


def einrichten(client, **mehr):
    r = client.put("/api/einstellungen", json={"datev_berater": "1234567", "datev_mandant": "42", "datev_skr": "03"} | mehr)
    assert r.status_code == 200, r.get_json()


def rechnung(client, nummer="037", datum="2026-03-14", preis=800.0, bezahlt_am="2026-03-20"):
    r = client.post("/api/rechnungen", json={"nummer": nummer, "datum": datum, "kunde": {"name": "Anna Muster", "strasse": "Weg 1",
                                                                                          "plz": "12345", "ort": "Musterstadt"},
                                             "positionen": [{"beschreibung": "DJ – Hochzeit – 18:00 Uhr bis 2:00 Uhr", "preis": preis,
                                                             "lieferdatum": datum}],
                                             "zahlungsbedingung": "Bitte überweisen.", "fahrt": False})
    assert r.status_code in (200, 201), r.get_json()
    rid = r.get_json()["id"]
    if bezahlt_am:
        assert client.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": True}).status_code == 204
        assert client.put(f"/api/rechnungen/{rid}/bezahlt_am", json={"bezahlt_am": bezahlt_am}).status_code in (200, 204)
    return rid


def test_ohne_nummern_kein_export(client):
    r = client.get("/api/export/datev?jahr=2026")
    assert r.status_code == 400 and "Beraternummer" in r.get_json()["error"].replace("Berater- und Mandantennummer", "Beraternummer")
    assert client.get("/api/export/datev?jahr=20x6").status_code == 400


def test_kopf_und_spalten(client):
    einrichten(client)
    kopf, spalten, _ = stapel(client)
    assert len(kopf) == 31 and kopf[:5] == ['"EXTF"', "700", "21", '"Buchungsstapel"', "13"]
    assert len(kopf[5]) == 17 and kopf[5].isdigit()
    assert kopf[10:16] == ["1234567", "42", "20260101", "4", "20260101", "20261231"]
    assert kopf[21] == '"EUR"' and kopf[26] == '"03"'
    assert len(spalten) == 125 and spalten[:3] == ["Umsatz (ohne Soll/Haben-Kz)", "Soll/Haben-Kennzeichen", "WKZ Umsatz"]


def test_buchungen(client):
    einrichten(client)
    rechnung(client)
    client.post("/api/ausgaben", json={"belegdatum": "2026-04-02", "lieferant": "Kabelshop", "betrag": "64,80", "kategorie": "technik",
                                       "beschreibung": "XLR", "notiz": "Papier"})
    client.post("/api/ausgaben", json={"belegdatum": "2026-01-15", "lieferant": "Mobilfunk", "betrag": "40,00", "kategorie": "telefon",
                                       "privatanteil": 25, "notiz": "Papier"})
    _, _, b = stapel(client)
    def finde(text):
        return [z for z in b if text in z[13]]
    z = finde("Rechnung 037")[0]
    assert z[0:3] == ["800,00", '"S"', '"EUR"'] and z[6:10] == ["1200", "8192", '""', "2003"] and z[10] == '"037"'
    z = finde("Kabelshop")[0]
    assert z[0] == "64,80" and z[6:8] == ["4985", "1200"] and z[9] == "0204"
    tel = finde("Mobilfunk")
    assert {(x[0], x[6]) for x in tel} == {("30,00", "4920"), ("10,00", "1800")}
    assert all(len(x) == 125 for x in b)


def test_skr04_und_eigene_konten(client):
    einrichten(client, datev_skr="04", datev_konten='{"technik": "6850"}')
    client.post("/api/ausgaben", json={"belegdatum": "2026-04-02", "lieferant": "Kabelshop", "betrag": "10", "kategorie": "technik", "notiz": "x"})
    rechnung(client)
    _, _, b = stapel(client)
    assert any(z[6:8] == ["6850", "1800"] for z in b)
    assert any(z[6:8] == ["1800", "4184"] for z in b)
    assert client.put("/api/einstellungen", json={"datev_konten": '{"technik": "12"}'}).status_code == 400
    assert client.put("/api/einstellungen", json={"datev_berater": "12ab"}).status_code == 400
    assert client.put("/api/einstellungen", json={"datev_skr": "05"}).status_code == 400


def test_texte_sicher(client):
    einrichten(client)
    client.post("/api/ausgaben", json={"belegdatum": "2026-04-02", "lieferant": 'Shop "X"; Ü€', "betrag": "10", "kategorie": "technik",
                                       "notiz": "x", "beschreibung": "Zeile1\nZeile2"})
    _, _, b = stapel(client)
    z = b[0]
    assert z[13].startswith('"Shop ""X""') and "\n" not in z[13] and len(z) == 125


def test_im_jahresexport(client):
    einrichten(client)
    rechnung(client)
    z = zipfile.ZipFile(io.BytesIO(client.get("/api/export?jahr=2026").data))
    assert "DATEV/EXTF_Buchungsstapel_2026.csv" in z.namelist()
