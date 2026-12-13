"""Seit 1.23: Nachweise rund um die Ausgaben – Änderungsverlauf je Ausgabe (aus den Triggern in db.py), Geschenke je
Empfänger (50-€-Grenze) und das Blatt mit den Angaben zu einer Bewirtung (§ 4 Abs. 5 Satz 1 Nr. 2 EStG)."""
import json
from datetime import date

from flask import Blueprint, abort, jsonify, request, Response

import db
import finanzen
import formate

bp = Blueprint("nachweise", __name__)

FELD_NAMEN = {
    "belegdatum": "Belegdatum", "bezahlt_am": "Bezahlt am", "lieferant": "Lieferant", "beschreibung": "Beschreibung",
    "kategorie": "Kategorie", "betrag": "Betrag", "ust_satz": "Umsatzsteuer", "privatanteil": "Privatanteil", "notiz": "Notiz",
    "rechnung_id": "Zugeordnete Rechnung", "waehrung": "Währung", "betrag_original": "Betrag in Fremdwährung", "kurs": "Kurs",
    "euer_jahr": "EÜR-Jahr", "beleg_erwartet": "Beleg kommt noch", "garantie_bis": "Garantie bis",
    "bewirtung_anlass": "Anlass der Bewirtung", "bewirtung_personen": "Bewirtete Personen", "geschenk_empfaenger": "Empfänger",
}
DATUM = ("belegdatum", "bezahlt_am", "garantie_bis")


def _kurz(t, n=50):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n - 1] + "…"


def _wert(k, v, nummern):
    if v in (None, ""):
        return "–"
    if k in DATUM:
        return formate.datum(v) or str(v)
    if k in ("betrag", "betrag_original"):
        return formate.euro(v) if k == "betrag" else formate.komma(v)
    if k in ("ust_satz", "privatanteil", "kurs"):
        return f"{float(v):g}".replace(".", ",") + (" %" if k != "kurs" else "")
    if k == "kategorie":
        return finanzen.KATEGORIEN.get(v, (v,))[0]
    if k == "beleg_erwartet":
        return "ja" if v else "nein"
    if k == "rechnung_id":
        return nummern.get(v, f"#{v}")
    return f"„{_kurz(v)}“"


def _eintrag(e, nummern):
    """Eine Zeile des Verlaufs → {zeitpunkt, art, text, details}."""
    alt = json.loads(e["alt_json"] or "{}")
    neu = json.loads(e["neu_json"] or "{}")
    if e["art"] == "angelegt":
        if neu.get("status") == "neu":
            text = f"Beleg eingegangen: {_kurz(neu.get('beleg_name') or 'Datei')}"
        elif neu.get("beleg_datei"):
            text = "Angelegt (Teil eines aufgeteilten Belegs)"
        else:
            text = "Ohne Beleg angelegt"
        return {"art": "angelegt", "text": text, "details": []}
    if e["art"] == "geloescht":
        return {"art": "geloescht", "text": "Endgültig gelöscht" if alt.get("status") == finanzen.PAPIERKORB
                else "Mit einem anderen Beleg zusammengeführt", "details": []}
    details, art, text = [], "geaendert", None
    s_alt, s_neu = alt.get("status"), neu.get("status")
    if s_alt != s_neu:
        if s_neu == finanzen.PAPIERKORB:
            art, text = "papierkorb", "In den Papierkorb gelegt"
        elif s_alt == finanzen.PAPIERKORB:
            art, text = "wieder", "Aus dem Papierkorb wiederhergestellt"
        elif s_alt == "neu" and s_neu == "ok":
            art, text = "uebernommen", "Geprüft und übernommen"
    if alt.get("beleg_datei") != neu.get("beleg_datei") and neu.get("beleg_datei"):
        details.append(f"Beleg angehängt: {_kurz(neu.get('beleg_name') or 'Datei')}")
        art, text = (art, text) if text else ("beleg", details[-1])
    for k, name in FELD_NAMEN.items():
        if alt.get(k) != neu.get(k) and not (alt.get(k) in (None, "") and neu.get(k) in (None, "")):
            details.append(f"{name}: {_wert(k, alt.get(k), nummern)} → {_wert(k, neu.get(k), nummern)}")
    if not text:
        if not details:
            return None
        text = details[0] if len(details) == 1 else f"{len(details)} Angaben geändert"
    return {"art": art, "text": text, "details": details}


def verlauf(aid):
    """Älteste zuerst. Ausgaben von vor 1.23 bekommen einen nachträglich ermittelten Eintrag „angelegt“."""
    with db.connect() as con:
        a = con.execute("SELECT id, erstellt, status, beleg_name, beleg_datei FROM ausgaben WHERE id = ?", (aid,)).fetchone()
        zeilen = con.execute("SELECT * FROM ausgabe_verlauf WHERE ausgabe_id = ? ORDER BY id", (aid,)).fetchall()
        nummern = {r["id"]: r["nummer"] for r in con.execute("SELECT id, nummer FROM rechnungen")}
    if not a and not zeilen:
        return None
    liste = []
    for e in zeilen:
        x = _eintrag(e, nummern)
        if x:
            liste.append({"zeitpunkt": e["zeitpunkt"] or "", "nachtraeglich": False} | x)
    if a and not any(x["art"] == "angelegt" for x in liste):
        liste.insert(0, {"zeitpunkt": a["erstellt"] or "", "art": "angelegt", "nachtraeglich": True, "details": [],
                         "text": f"Beleg eingegangen: {_kurz(a['beleg_name'])}" if a["beleg_name"] else "Angelegt"})
    return liste


@bp.get("/api/ausgaben/<int:aid>/verlauf")
def verlauf_api(aid):
    v = verlauf(aid)
    if v is None:
        abort(404)
    return jsonify(v)


# ---------- Geschenke ----------

def _ausgaben_jahr(jahr):
    with db.connect() as con:
        return [dict(x) for x in con.execute(f"SELECT * FROM ausgaben WHERE status = 'ok' AND {finanzen.AUS_JAHR} = ?"
                                             " AND kategorie = 'geschenke'", (str(jahr),))]


@bp.get("/api/geschenke")
def geschenke_api():
    """?jahr= → Empfänger mit Summe; mit &empfaenger= (&ohne=ID) zusätzlich, was an diesen Empfänger schon ging – für den
    Hinweis im Formular, bevor gespeichert ist. namen: bisherige Empfänger für die Auswahl."""
    jahr = request.args.get("jahr") or str(date.today().year)
    if not (jahr.isdigit() and len(jahr) == 4):
        abort(400)
    ku = bool(finanzen.einstellungen_im_jahr(jahr).get("kleinunternehmer"))
    aus = _ausgaben_jahr(jahr)
    antwort = finanzen.geschenke_im_jahr(aus, ku)
    antwort.pop("je_ausgabe")
    antwort |= {"grenze": finanzen.GESCHENK_GRENZE, "netto": not ku}
    with db.connect() as con:
        antwort["namen"] = sorted({r[0] for r in con.execute("SELECT DISTINCT geschenk_empfaenger FROM ausgaben WHERE"
                                                              " geschenk_empfaenger != '' AND status != 'papierkorb'")}, key=str.casefold)[:200]
    name = request.args.get("empfaenger")
    if name is not None:
        schl = finanzen._empfaenger_schluessel(name)
        ohne = request.args.get("ohne", type=int)
        bisher = [x for x in aus if x["id"] != ohne and schl and finanzen._empfaenger_schluessel(x.get("geschenk_empfaenger")) == schl]
        antwort["bisher"] = finanzen.geschenke_im_jahr(bisher, ku)["empfaenger"][0] if bisher else {"summe": 0.0, "anzahl": 0}
    return jsonify(antwort)


# ---------- Bewirtungsbeleg ----------

def bewirtung_pdf(a, absender):
    """Angaben zum Nachweis von Bewirtungsaufwendungen – zum Ausdrucken, Unterschreiben und Ablegen beim Beleg."""
    from fpdf import FPDF

    from pdf import _find_fonts
    reg, bold = _find_fonts()
    pdf = FPDF(format="A4")
    pdf.set_margins(22, 22, 22)
    pdf.set_auto_page_break(True, 22)
    pdf.add_font("Body", "", reg)
    pdf.add_font("Body", "B", bold)
    pdf.add_page()
    breite = pdf.w - 44

    def text(t, groesse=10.5, fett=False, farbe=(17, 17, 17), h=5.6):
        pdf.set_font("Body", "B" if fett else "", groesse)
        pdf.set_text_color(*farbe)
        pdf.multi_cell(breite, h, t, new_x="LMARGIN", new_y="NEXT")

    def feld(name, wert):
        pdf.set_font("Body", "B", 10)
        pdf.set_text_color(85, 85, 85)
        pdf.multi_cell(breite, 5, name, new_x="LMARGIN", new_y="NEXT")
        text(wert or " ", 11, h=6)
        pdf.set_draw_color(200, 200, 200)
        pdf.line(22, pdf.get_y() + 1, 22 + breite, pdf.get_y() + 1)
        pdf.ln(4)

    text("Angaben zum Nachweis der Höhe und der betrieblichen Veranlassung von Bewirtungsaufwendungen", 14, True, h=7)
    text("nach § 4 Abs. 5 Satz 1 Nr. 2 EStG", 9.5, farbe=(85, 85, 85))
    pdf.ln(6)
    tag = a.get("belegdatum")
    feld("Tag der Bewirtung", formate.datum(tag) if tag else "")
    feld("Ort der Bewirtung (Name und Anschrift der Gaststätte)", a.get("lieferant") or "")
    feld("Bewirtete Personen", a.get("bewirtung_personen") or "")
    feld("Anlass der Bewirtung", a.get("bewirtung_anlass") or "")
    feld("Höhe der Aufwendungen (laut Rechnung, ggf. mit Trinkgeld)", formate.euro(a.get("betrag") or 0))
    pdf.ln(10)
    gastgeber = absender.get("name") or ""
    feld("Ort, Datum", f"{absender.get('ort_fuer_datum') or ''}, {formate.datum(date.today().isoformat())}".strip(", "))
    pdf.ln(8)
    pdf.set_draw_color(17, 17, 17)
    pdf.line(22, pdf.get_y(), 22 + 90, pdf.get_y())
    pdf.ln(1.5)
    text(f"Unterschrift des Gastgebers{f' ({gastgeber})' if gastgeber else ''}", 9.5, farbe=(85, 85, 85))
    pdf.ln(8)
    text("Bei Bewirtung in einer Gaststätte gehört die maschinell erstellte Rechnung der Gaststätte (mit Namen und Anschrift "
         "der Gaststätte, Tag, einzelnen Speisen und Getränken, Betrag und Angaben der Kasse) zu diesem Blatt. "
         "Abziehbar sind 70 % der Aufwendungen.", 8.5, farbe=(110, 110, 110), h=4.4)
    return bytes(pdf.output())


@bp.get("/api/ausgaben/<int:aid>/bewirtung.pdf")
def bewirtung_api(aid):
    a = finanzen.holen(aid) or abort(404)
    if a["kategorie"] != "bewirtung":
        return jsonify({"error": "Das ist keine Bewirtung"}), 400
    import main
    daten = bewirtung_pdf(a, main.absender())
    name = f"Bewirtung_{a.get('belegdatum') or a['id']}.pdf"
    return Response(daten, mimetype="application/pdf", headers={"Content-Disposition": f'inline; filename="{name}"'})


# ---------- Eigenbeleg (seit 1.27) ----------

EB_WEGE = {"bar": "bar", "karte": "mit Karte", "ueberweisung": "per Überweisung", "paypal": "per PayPal", "sonst": ""}
EB_MAX = {"empfaenger": 120, "zweck": 300, "grund": 300, "ort": 80}


def eigenbeleg_pdf(a, w, unterschrift_png, absender):
    """Ersatzbeleg für eine Ausgabe ohne Originalbeleg – mit allen Angaben, die das Finanzamt erwartet, und Unterschrift."""
    import io

    from fpdf import FPDF

    from pdf import _find_fonts
    reg, bold = _find_fonts()
    pdf = FPDF(format="A4")
    pdf.set_margins(22, 22, 22)
    pdf.set_auto_page_break(True, 22)
    pdf.add_font("Body", "", reg)
    pdf.add_font("Body", "B", bold)
    pdf.add_page()
    breite = pdf.w - 44

    def text(t, groesse=10.5, fett=False, farbe=(17, 17, 17), h=5.6):
        pdf.set_font("Body", "B" if fett else "", groesse)
        pdf.set_text_color(*farbe)
        pdf.multi_cell(breite, h, t, new_x="LMARGIN", new_y="NEXT")

    def feld(name, wert):
        pdf.set_font("Body", "B", 10)
        pdf.set_text_color(85, 85, 85)
        pdf.multi_cell(breite, 5, name, new_x="LMARGIN", new_y="NEXT")
        text(wert or " ", 11, h=6)
        pdf.set_draw_color(200, 200, 200)
        pdf.line(22, pdf.get_y() + 1, 22 + breite, pdf.get_y() + 1)
        pdf.ln(4)

    text("Eigenbeleg", 18, True, h=9)
    text("Ersatzbeleg für eine Ausgabe, zu der es keinen Originalbeleg (mehr) gibt", 9.5, farbe=(85, 85, 85))
    pdf.ln(6)
    weg = EB_WEGE.get(w["weg"]) or ""
    feld("Zahlungsempfänger", w["empfaenger"])
    feld("Tag der Zahlung", formate.datum(w["datum"]))
    feld("Betrag" + (f" ({weg} bezahlt)" if weg else ""), formate.euro(a["betrag"]) + " (Bruttobetrag, wie bezahlt)")
    feld("Wofür (Ware oder Leistung, betrieblicher Anlass)", w["zweck"])
    feld("Warum es keinen Originalbeleg gibt", w["grund"])
    aussteller = ", ".join(x for x in (absender.get("name"), absender.get("strasse"), absender.get("plz_ort")) if x)
    feld("Ausgestellt von", aussteller)
    feld("Ort, Datum der Ausstellung", ", ".join(x for x in (w["ort"], formate.datum(date.today().isoformat())) if x))
    pdf.ln(2)
    y = pdf.get_y()
    pdf.image(io.BytesIO(unterschrift_png), x=22, y=y, h=18, keep_aspect_ratio=True, w=90)
    pdf.set_y(y + 20)
    pdf.set_draw_color(17, 17, 17)
    pdf.line(22, pdf.get_y(), 22 + 90, pdf.get_y())
    pdf.ln(1.5)
    name = absender.get("name") or ""
    text(f"Unterschrift ({name})" if name else "Unterschrift", 9.5, farbe=(85, 85, 85))
    pdf.ln(8)
    text("Ein Eigenbeleg ersetzt den Originalbeleg nur ausnahmsweise – etwa bei Parkautomaten ohne Quittung oder einem verlorenen "
         "Kassenbon. Umsatzsteuer darf daraus nicht als Vorsteuer abgezogen werden. "
         f"Erstellt mit DJ Office Studio zur Ausgabe Nr. {a['id']}.", 8.5, farbe=(110, 110, 110), h=4.4)
    return bytes(pdf.output())


def _eb_werte(d, a):
    if not isinstance(d, dict):
        raise ValueError("Ungültige Angaben")
    w = {k: " ".join(str(d.get(k) or "").split())[:n] for k, n in EB_MAX.items()}
    w["datum"] = str(d.get("datum") or "")
    w["weg"] = d.get("weg") if d.get("weg") in EB_WEGE else "sonst"
    if not w["empfaenger"]:
        raise ValueError("Bitte eintragen, an wen du bezahlt hast.")
    if not w["zweck"]:
        raise ValueError("Bitte eintragen, wofür die Ausgabe war.")
    if len(w["grund"]) < 3:
        raise ValueError("Bitte kurz eintragen, warum es keinen Originalbeleg gibt.")
    try:
        tag = date.fromisoformat(w["datum"])
    except ValueError:
        raise ValueError("Bitte das Datum der Zahlung eintragen.") from None
    if tag > date.today() or tag.year < 2000:
        raise ValueError("Das Datum der Zahlung liegt in der Zukunft.")
    if a.get("betrag") is None or a["betrag"] <= 0:
        raise ValueError("Bei der Ausgabe fehlt noch ein Betrag.")
    return w


@bp.post("/api/ausgaben/<int:aid>/eigenbeleg")
def eigenbeleg_api(aid):
    """Eigenbeleg erstellen und als Beleg an die Ausgabe (ohne Beleg) hängen. Betrag, Kategorie usw. bleiben."""
    import main
    import vertraege
    a = finanzen.holen(aid) or abort(404)
    if a["status"] != "ok" or a.get("beleg_datei"):
        return jsonify({"error": "Diese Ausgabe hat schon einen Beleg."}), 409
    d = request.get_json(silent=True) or {}
    try:
        w = _eb_werte(d, a)
        try:
            png = vertraege._unterschrift_png(str(d.get("unterschrift") or ""))
        except ValueError as e:
            raise ValueError("Die Unterschrift ist ungültig." if "ungültig" in str(e) else "Bitte unterschreiben.") from None
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    absender = main.absender()
    daten = eigenbeleg_pdf(a, w, png, absender)
    name = f"Eigenbeleg_{w['datum']}_{w['empfaenger'][:40]}.pdf"
    neu, _ = finanzen.beleg_aufnehmen(name, daten)
    if not neu:
        return jsonify({"error": "Der Eigenbeleg konnte nicht gespeichert werden – bitte noch einmal versuchen."}), 409
    try:
        aus, hinweis = finanzen.anhaengen(neu["id"], aid)
    except ValueError as e:
        return jsonify({"error": str(e)}), 409
    hinweis = None   # der Betrag im Eigenbeleg ist der der Ausgabe – kein Vergleich nötig
    ku = bool(finanzen.einstellungen_im_jahr(str((aus.get("bezahlt_am") or aus.get("belegdatum") or "")[:4] or date.today().year)).get("kleinunternehmer"))
    if aus.get("ust_satz") and not ku:
        hinweis = "Aus einem Eigenbeleg darfst du keine Vorsteuer abziehen – bitte bei der Ausgabe die Umsatzsteuer auf „keine“ stellen."
    return jsonify({"ausgabe": aus, "hinweis": hinweis})
