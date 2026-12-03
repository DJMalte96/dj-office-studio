"""Seit 1.19.5: Die Belegerkennung lernt aus Korrekturen (Schreibweise des Lieferanten, Kategorie nach Wörtern);
offene Belege werden nachgezogen, gleiche Ausgaben lassen sich auf einmal umstellen. Alle Belege sind ausgedacht."""
import io

import beleginhalt
import belege_muster as bm


def beleg(laden, artikel, nr):
    return bm.pdf([
        f"{laden} · Lagerweg 1 · 34567 Versandstadt",
        "Herrn", "Max Beispiel", "Plattenweg 7", "12345 Musterstadt",
        f"Rechnung Nr. {nr}", "Rechnungsdatum: 14.11.2026",
        ["Artikel", "Menge", "Einzelpreis", "Gesamt"],
        *[[a, "1", "19,90 EUR", "19,90 EUR"] for a in artikel],
        f"Gesamtbetrag {19.9 * len(artikel):.2f} EUR".replace(".", ","),
        f"{laden} | Amtsgericht Versandstadt HRB 99 | USt-IdNr. DE999999999",
    ])


def hoch(client, name, daten):
    e = client.post("/api/ausgaben/belege", data={"dateien": [(io.BytesIO(daten), name)]}, content_type="multipart/form-data").get_json()
    assert len(e["neu"]) == 1, e
    return e["neu"][0]


def pruefen(client, aid, **werte):
    r = client.put(f"/api/ausgaben/{aid}", json=werte | {"uebernehmen": True})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def test_schreibweise_und_kategorie_werden_gelernt(client):
    a = hoch(client, "a.pdf", beleg("ALLERLEI VERSAND GmbH", ["Konfettikanone Profi"], "A-1"))
    assert a["kategorie"] == "sonstiges"
    r = pruefen(client, a["id"], lieferant="Allerlei", kategorie="technik")
    assert r["gelernt"] == {"lieferant": "Allerlei", "kategorie": "technik"}
    # nächster Beleg vom selben Laden: so geschrieben wie beim letzten Mal, Kategorie wie gelernt
    b = hoch(client, "b.pdf", beleg("ALLERLEI VERSAND GmbH", ["Konfettikanone Profi", "Nachfüllpack"], "A-2"))
    assert (b["lieferant"], b["kategorie"]) == ("Allerlei", "technik")


def test_woerter_helfen_bei_fremdem_laden_und_offene_werden_nachgezogen(client):
    for i in (1, 2):    # zweimal dasselbe Wort für dieselbe Kategorie – dann gilt es
        a = hoch(client, f"{i}.pdf", beleg(f"Laden {i} Beispiel GmbH", ["Konfettikanone Profi"], f"L-{i}"))
        if i == 2:
            offen = hoch(client, "o.pdf", beleg("Partyhandel Muster KG", ["Konfettikanone Mini"], "P-1"))
            assert offen["kategorie"] == "sonstiges"
        r = pruefen(client, a["id"], kategorie="technik")
    assert r["nachgezogen"] == 1
    neu = [x for x in client.get("/api/ausgaben").get_json() if x["id"] == offen["id"]][0]
    assert neu["kategorie"] == "technik"
    c = hoch(client, "c.pdf", beleg("Noch ein Laden GmbH", ["Konfettikanone Gold"], "N-1"))
    assert c["kategorie"] == "technik"


def test_widerspruechliche_woerter_sagen_nichts(client):
    import lernen
    assert lernen.kategorie_aus_woertern(["Unbekanntes Teil"]) == (None, None)
    assert "material" not in lernen.woerter(["Material: Stahl Konfettikanone"])
    assert lernen.namen(["A", {"name": "B"}, None]) == ["A", "B", ""]


def test_gleiche_ausgaben_umstellen(client):
    ids = []
    for i in (1, 2, 3):
        a = hoch(client, f"g{i}.pdf", beleg("Druckhaus Beispiel GmbH", [f"Flyer Auflage {i}"], f"D-{i}"))
        pruefen(client, a["id"], kategorie="sonstiges")
        ids.append(a["id"])
    r = pruefen(client, ids[0], kategorie="werbung")
    assert r["gleiche"] == {"von": "sonstiges", "von_name": "Sonstiges", "anzahl": 2}
    u = client.post(f"/api/ausgaben/{ids[0]}/kategorie-uebertragen", json={"von": "sonstiges"}).get_json()
    assert u == {"geaendert": 2, "gesperrt": 0}
    alle = {x["id"]: x["kategorie"] for x in client.get("/api/ausgaben?jahr=2026").get_json()}
    assert [alle[i] for i in ids] == ["werbung"] * 3
    assert client.post(f"/api/ausgaben/{ids[0]}/kategorie-uebertragen", json={"von": "quatsch"}).status_code == 400


def test_vergessen(client):
    a = hoch(client, "v.pdf", beleg("ALLERLEI VERSAND GmbH", ["Konfettikanone Profi"], "V-1"))
    pruefen(client, a["id"], lieferant="Allerlei", kategorie="technik")
    g = client.get("/api/gelernt").get_json()
    assert g["lieferanten"] == 1 and g["woerter"] >= 2
    assert client.delete("/api/gelernt").status_code == 204
    assert client.get("/api/gelernt").get_json() == {"lieferanten": 0, "woerter": 0}


def test_technische_angaben_sind_kein_artikel():
    z = ["Pos | Artikel | Menge | Einzelpreis | Gesamt", "1 | Rackwinkel 2 HE | 1 | 22,29 | 22,29",
         "Material: 1,5 mm Stahl, Abmessungen: 44 x 11 mm, Gewicht: 0,272 kg",
         "2 | XLR-Kabel 10 m | 2 | 12,00 | 24,00", "Summe 46,29"]
    assert beleginhalt.beschreibung(beleginhalt.artikel(z)) == "Rackwinkel 2 HE, 2 × XLR-Kabel 10 m"
    assert beleginhalt.ist_spezifikation("Farbe: schwarz, Länge: 10 m")
    assert not beleginhalt.ist_spezifikation("XLR-Kabel 10 m")
