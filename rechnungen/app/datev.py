"""Seit 1.19: DATEV-Export – ein Buchungsstapel (DATEV-Format, EXTF 700, Formatversion 13) für den Steuerberater.

Enthält dieselben Geldbewegungen wie die EÜR der App: Zahlungseingänge (auch Teilzahlungen und Erstattungen),
sonstige Einnahmen, übernommene Ausgaben (Privatanteil auf Privatentnahme), Kilometerpauschale (Privateinlage) und die
Abschreibung. Konten nach SKR 03 oder SKR 04 – ein Vorschlag, den der Steuerberater anpassen kann (Einstellungen).
Der Steuerberater liest die Datei in DATEV Rechnungswesen über „Buchungsstapel importieren“ ein.
"""
import io
import json
import os
import re
import zipfile
from datetime import date, datetime

from flask import Blueprint, Response, jsonify, request

import db
import finanzen

# Spalten eines Buchungsstapels, Formatversion 13 (125 Spalten, Reihenfolge laut DATEV-Formatbeschreibung)
SPALTEN = (
    "Umsatz (ohne Soll/Haben-Kz)", "Soll/Haben-Kennzeichen", "WKZ Umsatz", "Kurs", "Basis-Umsatz", "WKZ Basis-Umsatz",
    "Kontonummer", "Gegenkonto (ohne BU-Schlüssel)", "BU-Schlüssel", "Belegdatum", "Belegfeld 1", "Belegfeld 2", "Skonto",
    "Buchungstext", "Postensperre", "Diverse Adressnummer", "Geschäftspartnerbank", "Sachverhalt", "Zinssperre", "Beleglink",
    *[f"Beleginfo - {a} {i}" for i in range(1, 9) for a in ("Art", "Inhalt")],
    "Kost 1 - Kostenstelle", "Kost 2 - Kostenstelle", "Kost-Menge", "EU-Land u. UStID (Bestimmung)", "EU-Steuersatz (Bestimmung)",
    "Abw. Versteuerungsart", "Sachverhalt L+L", "Funktionsergänzung L+L", "BU 49 Hauptfunktionstyp", "BU 49 Hauptfunktionsnummer",
    "BU 49 Funktionsergänzung",
    *[x for i in range(1, 21) for x in (f"Zusatzinformation - Art {i}", f"Zusatzinformation- Inhalt {i}")],
    "Stück", "Gewicht", "Zahlweise", "Forderungsart", "Veranlagungsjahr", "Zugeordnete Fälligkeit", "Skontotyp", "Auftragsnummer",
    "Buchungstyp (Anzahlungen)", "USt-Schlüssel (Anzahlungen)", "EU-Land (Anzahlungen)", "Sachverhalt L+L (Anzahlungen)",
    "EU-Steuersatz (Anzahlungen)", "Erlöskonto (Anzahlungen)", "Herkunft-Kz", "Buchungs GUID", "Kost-Datum", "SEPA-Mandatsreferenz",
    "Skontosperre", "Gesellschaftername", "Beteiligtennummer", "Identifikationsnummer", "Zeichnernummer", "Postensperre bis",
    "Bezeichnung SoBil-Sachverhalt", "Kennzeichen SoBil-Buchung", "Festschreibung", "Leistungsdatum", "Datum Zuord. Steuerperiode",
    "Fälligkeit", "Generalumkehr (GU)", "Steuersatz", "Land", "Abrechnungsreferenz", "BVV-Position", "EU-Land u. UStID (Ursprung)",
    "EU-Steuersatz (Ursprung)", "Abw. Skontokonto",
)
assert len(SPALTEN) == 125

# Kontenvorschlag (SKR 03, SKR 04) – Schlüssel: Ausgaben-Kategorien der App und feste Rollen
KONTEN = {
    "bank": ("1200", "1800", "Bank"),
    "privatentnahme": ("1800", "2100", "Privatentnahmen (Privatanteil von Ausgaben)"),
    "privateinlage": ("1890", "2180", "Privateinlagen (Kilometerpauschale Privatfahrzeug)"),
    "erloes_ku": ("8195", "4185", "Erlöse als Kleinunternehmer (§ 19 UStG) bis 2025"),
    "erloes_ku_2026": ("8192", "4184", "Erlöse als Kleinunternehmer (§ 19 UStG) ab 2026"),
    "erloes_19": ("8400", "4400", "Erlöse 19 % USt"),
    "erloes_7": ("8300", "4300", "Erlöse 7 % USt"),
    "sonstige_einnahme": ("2700", "4830", "Sonstige Erträge"),
    "fahrten": ("4673", "6673", "Fahrtkosten (Kilometerpauschale)"),
    "afa": ("4830", "6220", "Abschreibungen auf Sachanlagen"),
    "technik": ("4985", "6845", "Werkzeuge und Kleingeräte"),
    "anschaffung": ("0490", "0690", "Sonstige Betriebs- und Geschäftsausstattung"),
    "miete": ("4960", "6835", "Mieten für Einrichtungen"),
    "musik": ("4964", "6837", "Lizenzen"),
    "fahrzeug": ("4500", "6500", "Fahrzeugkosten"),
    "reise": ("4670", "6670", "Reisekosten Unternehmer"),
    "telefon": ("4920", "6805", "Telefon"),
    "werbung": ("4600", "6600", "Werbekosten"),
    "versicherung": ("4360", "6400", "Versicherungen"),
    "fortbildung": ("4945", "6821", "Fortbildungskosten"),
    "buero": ("4930", "6815", "Bürobedarf"),
    "bewirtung": ("4650", "6640", "Bewirtungskosten"),                              # seit 1.23
    "bewirtung_nicht": ("4654", "6644", "Nicht abzugsfähige Bewirtungskosten"),
    "geschenke": ("4630", "6610", "Geschenke abzugsfähig"),
    "geschenke_nicht": ("4635", "6620", "Geschenke nicht abzugsfähig"),
    "ust": ("1780", "3820", "Umsatzsteuer-Vorauszahlungen"),
    "sonstiges": ("4900", "6300", "Sonstige betriebliche Aufwendungen"),
}
bp = Blueprint("datev", __name__)
VORSTEUER_BU = {19: "9", 7: "8"}     # nur ohne Kleinunternehmerregelung
BELEGFELD = re.compile(r"[^A-Za-z0-9$&%*+\-/]")   # in Belegfeld 1 erlaubte Zeichen


class DatevFehler(ValueError):
    pass


def konten(a):
    """Kontenplan nach Einstellung (SKR 03/04) mit eigenen Abweichungen → {schluessel: konto}."""
    i = 1 if a.get("datev_skr") == "04" else 0
    k = {s: v[i] for s, v in KONTEN.items()}
    try:
        eigene = json.loads(a.get("datev_konten") or "{}")
    except ValueError:
        eigene = {}
    k |= {s: str(v) for s, v in eigene.items() if s in KONTEN and re.fullmatch(r"\d{4}", str(v))}
    return k


def konten_pruefen(text):
    """Einstellung datev_konten (JSON {schluessel: "1234"}) prüfen → (normalisiertes JSON, fehler)."""
    try:
        d = json.loads(text or "{}")
    except ValueError:
        return None, ["Konten: ungültige Angaben"]
    if not isinstance(d, dict):
        return None, ["Konten: ungültige Angaben"]
    fehler = [f"Konto „{v}“ für {KONTEN[s][2]}: bitte 4 Ziffern" for s, v in d.items()
              if s in KONTEN and v not in ("", None) and not re.fullmatch(r"\d{4}", str(v))]
    sauber = {s: str(v) for s, v in d.items() if s in KONTEN and v not in ("", None)}
    return json.dumps(sauber, sort_keys=True), fehler


def _text(s, n):
    s = re.sub(r"[\r\n\t;]+", " ", str(s or "")).strip()
    s = ("'" + s if s[:1] in ("=", "+", "-", "@") else s)[:n]   # öffnet jemand die Datei in Excel: keine Formel (seit 1.19.1)
    return '"' + s.replace('"', '""') + '"'


def _betrag(x):
    return f"{abs(x):.2f}".replace(".", ",")


def _ttmm(tag, jahr):
    """Belegdatum TTMM; Buchungen aus dem Vorjahr (10-Tage-Regel) auf den 1.1., aus dem Folgejahr auf den 31.12."""
    d = tag[:10] if tag and tag[:4] == str(jahr) else (f"{jahr}-01-01" if (tag or "") < str(jahr) else f"{jahr}-12-31")
    return d[8:10] + d[5:7]


def buchungen(jahr, a=None):
    """Alle Buchungen des Jahres → [{betrag, konto, gegenkonto, bu, datum, beleg, text}] (Betrag > 0: Soll auf konto)."""
    a = finanzen.einstellungen_im_jahr(jahr, a)
    k = konten(a)
    ku_konto = k["erloes_ku_2026"] if int(jahr) >= 2026 else k["erloes_ku"]
    out = []

    def buche(betrag, konto, gegen, datum, beleg, text, bu="", quelle=None):
        betrag = round(betrag, 2)
        if abs(betrag) >= 0.005:
            out.append({"betrag": betrag, "konto": konto, "gegenkonto": gegen, "bu": bu, "datum": datum, "beleg": beleg, "text": text,
                        "quelle": quelle})

    alle = db.list_invoices()
    for r in alle:
        for datum, brutto, _netto in finanzen.buchungen(r, alle):
            if not datum.startswith(str(jahr)):
                continue
            if r.get("kleinunternehmer") is False and r.get("ust_satz"):
                erloes = k["erloes_7"] if float(r["ust_satz"]) == 7 else k["erloes_19"]
            else:
                erloes = ku_konto
            kunde = (r.get("kunde") or {}).get("name", "")
            art = "Erstattung" if r.get("storno_von") else "Zahlung"
            buche(brutto, k["bank"], erloes, datum, r["nummer"], f"{art} Rechnung {r['nummer']} {kunde}", quelle=("rechnung", r["id"]))

    e = finanzen.euer(jahr, a)
    for x in e["sonstige"]:
        buche(x["betrag"], k["bank"], k["sonstige_einnahme"], x["datum"], f"E{x.get('id', '')}", x["beschreibung"])

    with db.connect() as con:
        ausgaben = [finanzen._zeile(x) for x in con.execute(
            f"SELECT * FROM ausgaben WHERE status = 'ok' AND {finanzen.AUS_JAHR} = ? ORDER BY COALESCE(bezahlt_am, belegdatum), id",
            (str(jahr),))]
    ueber = finanzen.geschenke_im_jahr(ausgaben, bool(a.get("kleinunternehmer")))["je_ausgabe"]
    for x in ausgaben:
        betrag = x["betrag"] or 0
        privat = round(betrag * (x.get("privatanteil") or 0) / 100, 2)
        bu = "" if a.get("kleinunternehmer") else VORSTEUER_BU.get(int(x.get("ust_satz") or 0), "")
        text = " ".join(filter(None, [x["lieferant"], x["beschreibung"]]))
        datum = x["bezahlt_am"] or x["belegdatum"]
        quelle = ("ausgabe", x["id"]) if x.get("beleg_datei") else ("ohne_beleg", x["id"])
        konto = k.get(x["kategorie"], k["sonstiges"])
        if x["kategorie"] == "bewirtung":      # seit 1.23: 70 % abziehbar, 30 % auf das Konto „nicht abzugsfähig“
            nicht = round((betrag - privat) * (1 - finanzen.BEWIRTUNG_ABZIEHBAR), 2)
            buche(-nicht, k["bank"], k["bewirtung_nicht"], datum, f"A{x['id']}", f"30 % nicht abzugsfähig {text}", bu, quelle)
            betrag -= nicht
        elif x["kategorie"] == "geschenke" and ueber.get(x["id"]):
            konto = k["geschenke_nicht"]
        buche(-(betrag - privat), k["bank"], konto, datum, f"A{x['id']}", text, bu, quelle)
        buche(-privat, k["bank"], k["privatentnahme"], datum, f"A{x['id']}", f"Privatanteil {text}", quelle=quelle)

    if a.get("fahrzeug") != "betrieb":
        for f in finanzen.fahrten_liste(jahr):
            if not f.get("betrag") or not f.get("km_gesamt"):
                continue                       # Kilometer noch nicht berechnet – zählt auch in der EÜR noch nicht
            km = f"{f['km_gesamt']:g}".replace(".", ",")
            buche(-(f["betrag"] or 0), k["privateinlage"], k["fahrten"], f["datum"], f"F{f['id']}",
                  f"Fahrt {km} km {f.get('ziel') or f.get('anlass') or ''}")

    for x in finanzen.anlagen_liste(jahr):
        if x.get("afa"):
            buche(-x["afa"], k["anschaffung"], k["afa"], f"{jahr}-12-31", f"AfA{x['id']}", f"Abschreibung {x['bezeichnung']}")
    return out


def _zeile(b, jahr):
    """Eine Buchung: Betrag > 0 → Soll auf konto (Geld kommt aufs Konto), < 0 → Soll auf Gegenkonto (Ausgabe)."""
    if b["betrag"] > 0:
        konto, gegen = b["konto"], b["gegenkonto"]
    else:
        konto, gegen = b["gegenkonto"], b["konto"]
    werte = [""] * len(SPALTEN)
    werte[0:14] = [_betrag(b["betrag"]), '"S"', '"EUR"', "", "", "", konto, gegen, _text(b["bu"], 4), _ttmm(b["datum"], jahr),
                   _text(BELEGFELD.sub("", b["beleg"] or "")[:36], 36), '""', "", _text(b["text"], 60)]
    return ";".join(werte)


def buchungsstapel(jahr, a=None, jetzt=None):
    """DATEV-Datei (bytes, Windows-1252) für ein Jahr. DatevFehler, wenn Berater- oder Mandantennummer fehlt."""
    a = a or finanzen._einstellungen()
    berater, mandant = str(a.get("datev_berater") or ""), str(a.get("datev_mandant") or "")
    if not _bereit(a):
        raise DatevFehler("Für den DATEV-Export bitte Berater- und Mandantennummer eintragen "
                          "(⚙ Einstellungen → Finanzen & Fahrten → DATEV) – beides bekommst du vom Steuerberater.")
    jahr = int(jahr)
    jetzt = jetzt or datetime.now()
    skr = "04" if a.get("datev_skr") == "04" else "03"
    kopf = ["\"EXTF\"", "700", "21", "\"Buchungsstapel\"", "13", jetzt.strftime("%Y%m%d%H%M%S") + f"{jetzt.microsecond // 1000:03d}",
            "", "\"RE\"", "\"\"", "\"\"", berater, mandant, f"{jahr}0101", "4", f"{jahr}0101", f"{jahr}1231",
            _text(f"DJ Office Studio {jahr}", 30), "\"\"", "1", "0", "0", "\"EUR\"", "", "\"\"", "", "", f"\"{skr}\"", "", "", "\"\"", "\"\""]
    assert len(kopf) == 31
    zeilen = [";".join(kopf), ";".join(SPALTEN)]
    zeilen += [_zeile(b, jahr) for b in buchungen(jahr, a)]
    return ("\r\n".join(zeilen) + "\r\n").encode("cp1252", errors="replace")


def dateiname(jahr):
    return f"EXTF_Buchungsstapel_{int(jahr)}.csv"


def _bereit(a):
    return bool(re.fullmatch(r"\d{4,7}", str(a.get("datev_berater") or "")) and re.fullmatch(r"\d{1,5}", str(a.get("datev_mandant") or "")))


def vorschau(jahr, a=None):
    """Seit 1.19: Was beim Steuerberater ankommt – jede Buchung mit Kontonamen, dazu Summen und Hinweise."""
    a = a or finanzen._einstellungen()
    aj = finanzen.einstellungen_im_jahr(jahr, a)
    k = konten(aj)
    namen = {}
    for s, (_k3, _k4, n) in KONTEN.items():
        namen.setdefault(k[s], n.split(" (")[0])
    liste, ein, aus, ohne = [], 0.0, 0.0, set()
    for b in buchungen(jahr, a):
        soll, haben = (b["konto"], b["gegenkonto"]) if b["betrag"] > 0 else (b["gegenkonto"], b["konto"])
        if b["konto"] == k["bank"]:
            ein, aus = (ein + b["betrag"], aus) if b["betrag"] > 0 else (ein, aus - b["betrag"])
        art, _id = b["quelle"] or ("", None)
        if art == "ohne_beleg":
            ohne.add(_id)
        liste.append({"datum": b["datum"], "betrag": abs(b["betrag"]), "soll": soll, "haben": haben,
                      "soll_name": namen.get(soll, ""), "haben_name": namen.get(haben, ""), "bu": b["bu"],
                      "beleg": BELEGFELD.sub("", b["beleg"] or "")[:36], "text": b["text"],
                      "beleg_datei": art in ("rechnung", "ausgabe"), "ohne_beleg": art == "ohne_beleg",
                      "sonstiges": soll == k["sonstiges"] or haben == k["sonstiges"]})
    liste.sort(key=lambda x: (x["datum"] or "", x["beleg"]))
    return {"jahr": int(jahr), "bereit": _bereit(a), "skr": "04" if a.get("datev_skr") == "04" else "03", "buchungen": liste,
            "einnahmen": round(ein, 2), "ausgaben": round(aus, 2), "ohne_beleg": len(ohne),
            "sonstiges": len({x["beleg"] for x in liste if x["sonstiges"]}),
            "mit_beleg": len({x["beleg"] for x in liste if x["beleg_datei"]})}


def paket(jahr, a=None):
    """Seit 1.19: ZIP mit dem Buchungsstapel und allen Belegen. Jede Datei beginnt mit dem Belegfeld der Buchung
    (Rechnungsnummer bzw. A12), damit der Steuerberater sie der Buchung zuordnen kann."""
    a = a or finanzen._einstellungen()
    stapel = buchungsstapel(jahr, a)
    from main import absender_fuer, beleg_pdf, pdf_filename   # zur Laufzeit (main bindet datev ein)
    benutzt, erledigt = set(), set()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(dateiname(jahr), stapel)
        for b in buchungen(jahr, a):
            if not b["quelle"] or b["quelle"] in erledigt or b["quelle"][0] == "ohne_beleg":
                continue
            erledigt.add(b["quelle"])
            art, bid = b["quelle"]
            vorne = BELEGFELD.sub("", b["beleg"] or "")[:36]
            if art == "rechnung":
                r = db.get_invoice(bid)
                if not r:
                    continue
                daten, name = beleg_pdf(r, absender_fuer(r, a)), pdf_filename(r)
            else:
                x = finanzen.holen(bid)
                pfad = x and finanzen._beleg_pfad(x)
                if not pfad:
                    continue
                endung = ".xml" if x["beleg_typ"] == "xml" else os.path.splitext(x["beleg_name"] or x["beleg_datei"])[1].lower() or ".dat"
                name = f"{x['bezahlt_am'] or x['belegdatum']}_{x['lieferant']}{endung}"
                with open(pfad, "rb") as f:
                    daten = f.read()
            datei = finanzen._dateiname(f"{vorne}_{name}")
            stamm, endung = os.path.splitext(datei)
            n = 2
            while datei in benutzt:
                datei, n = f"{stamm}_{n}{endung}", n + 1
            benutzt.add(datei)
            zf.writestr(f"Belege/{datei}", daten)
    return buf.getvalue()


@bp.get("/api/datev/konten")
def konten_api():
    """Für die Einstellungen: Kontenvorschläge je Kontenrahmen und ob Berater/Mandant eingetragen sind."""
    a = finanzen._einstellungen()
    return jsonify({"bereit": _bereit(a), "konten": [{"schluessel": s, "name": n, "skr03": k3, "skr04": k4} for s, (k3, k4, n) in KONTEN.items()]})


@bp.get("/api/export/datev")
def export_datev():
    jahr = request.args.get("jahr") or str(date.today().year)
    if not re.fullmatch(r"\d{4}", jahr):
        return jsonify({"error": "Ungültiges Jahr"}), 400
    mit_belegen = request.args.get("belege") == "1"
    try:
        daten = paket(jahr) if mit_belegen else buchungsstapel(jahr)
    except DatevFehler as e:
        return jsonify({"error": str(e)}), 400
    if mit_belegen:
        return Response(daten, mimetype="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="DATEV_{int(jahr)}_mit_Belegen.zip"'})
    return Response(daten, mimetype="text/csv; charset=windows-1252",
                    headers={"Content-Disposition": f'attachment; filename="{dateiname(jahr)}"'})


@bp.get("/api/datev/vorschau")
def vorschau_api():
    jahr = request.args.get("jahr") or str(date.today().year)
    if not re.fullmatch(r"\d{4}", jahr):
        return jsonify({"error": "Ungültiges Jahr"}), 400
    return jsonify(vorschau(jahr))
