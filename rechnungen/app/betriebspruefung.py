"""Seit 1.22: Export für die Betriebsprüfung („Datenträgerüberlassung“ nach GoBD, Beschreibungsstandard GDPdU).

Ein ZIP je Jahr mit
- Tabellen als CSV (UTF-8, Semikolon, Text in Anführungszeichen, Dezimalkomma, Datum TT.MM.JJJJ),
- index.xml, die jede Tabelle und Spalte beschreibt, und der zugehörigen gdpdu-01-09-2004.dtd –
  so lassen sich die Daten in Prüfprogramme wie IDEA einlesen,
- den Rechnungen als PDF und den Belegen der Ausgaben,
- LIESMICH.txt.
Die Daten sind dieselben wie in der App; es wird nichts verändert. Keine Steuerberatung.
"""
import os
import tempfile
import zipfile
from datetime import date
from xml.sax.saxutils import escape

from flask import Blueprint, abort, request, send_file

import db
import finanzen
import nachweise
import verfahren

bp = Blueprint("betriebspruefung", __name__)
DTD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gdpdu-01-09-2004.dtd")

# Spaltenarten: "text", "zahl" (2 Nachkommastellen), "ganz" (ohne Nachkommastellen), "datum"
TABELLEN = {
    "rechnungen": ("Rechnungen", "Ausgestellte Rechnungen des Jahres (nach Rechnungsdatum), inkl. Storno", [
        ("Rechnungsnummer", "text", "Eindeutige Nummer der Rechnung"), ("Rechnungsdatum", "datum", ""),
        ("Leistungsdatum", "datum", "Tag der Veranstaltung"), ("Kunde", "text", ""), ("Strasse", "text", ""),
        ("PLZ", "text", ""), ("Ort", "text", ""), ("Netto", "zahl", "Summe der Positionen in EUR"),
        ("UStSatz", "zahl", "Umsatzsteuersatz in Prozent (leer: Kleinunternehmer)"), ("USt", "zahl", "Umsatzsteuer in EUR"),
        ("Brutto", "zahl", "Rechnungsbetrag in EUR"), ("Status", "text", "offen, bezahlt, storniert, Storno"),
        ("BezahltAm", "datum", ""), ("Bezug", "text", "Storno-, Anzahlungs- oder Schlussrechnung"),
        ("PDFDatei", "text", "Datei im Ordner Rechnungen")]),
    "positionen": ("Rechnungspositionen", "Positionen der Rechnungen", [
        ("Rechnungsnummer", "text", "Verweis auf Rechnungen"), ("Position", "ganz", "Laufende Nummer"),
        ("Beschreibung", "text", ""), ("Lieferdatum", "datum", ""), ("Betrag", "zahl", "Nettobetrag in EUR")]),
    "zahlungen": ("Zahlungseingaenge", "Zahlungseingänge des Jahres (nach Zahlungsdatum) zu Rechnungen", [
        ("Rechnungsnummer", "text", "Verweis auf Rechnungen"), ("Zahlungsdatum", "datum", ""),
        ("Art", "text", "Rechnung, Teilzahlung oder Storno (Erstattung)"), ("Brutto", "zahl", "EUR"), ("Netto", "zahl", "EUR")]),
    "einnahmen": ("SonstigeEinnahmen", "Sonstige Betriebseinnahmen des Jahres", [
        ("Datum", "datum", ""), ("Beschreibung", "text", ""), ("Betrag", "zahl", "EUR")]),
    "ausgaben": ("Ausgaben", "Betriebsausgaben des Jahres (nach Zahlungsdatum bzw. zugeordnetem Jahr)", [
        ("AusgabeID", "ganz", "Interne Nummer der Ausgabe"), ("BezahltAm", "datum", ""), ("Belegdatum", "datum", ""),
        ("Lieferant", "text", ""), ("Beschreibung", "text", ""), ("Kategorie", "text", ""), ("Brutto", "zahl", "EUR"),
        ("UStSatz", "zahl", "Prozent"), ("Privatanteil", "zahl", "Prozent"), ("Betrieblich", "zahl", "EUR"),
        ("Belegdatei", "text", "Datei im Ordner Belege"), ("Notiz", "text", ""),
        ("Abziehbar", "zahl", "Als Betriebsausgabe abziehbar in EUR (Bewirtung 70 %, Geschenke bis 50 EUR je Empfänger)"),
        ("BewirtungAnlass", "text", ""), ("BewirtetePersonen", "text", ""), ("GeschenkEmpfaenger", "text", "")]),
    "fahrten": ("Fahrten", "Fahrten zu Veranstaltungen", [
        ("Datum", "datum", ""), ("Anlass", "text", ""), ("Kunde", "text", ""), ("Start", "text", ""), ("Ziel", "text", ""),
        ("KmGesamt", "zahl", "Kilometer"), ("SatzProKm", "zahl", "EUR"), ("Betrag", "zahl", "EUR")]),
    "verlauf": ("Aenderungsverlauf", "Änderungen an den Rechnungen des Jahres (angelegt, geändert, verschickt, bezahlt …)", [
        ("Rechnungsnummer", "text", "Verweis auf Rechnungen"), ("Zeitpunkt", "text", "TT.MM.JJJJ HH:MM"),
        ("Ereignis", "text", ""), ("Nachtraeglich", "text", "ja: aus gespeicherten Daten ergänzt (vor 1.21)")]),
    "verlauf_ausgaben": ("AenderungenAusgaben", "Änderungen an den Ausgaben des Jahres (seit 1.23 protokolliert)", [
        ("AusgabeID", "ganz", "Verweis auf Ausgaben"), ("Zeitpunkt", "text", "TT.MM.JJJJ HH:MM"), ("Ereignis", "text", ""),
        ("Details", "text", "Geänderte Angaben: alt → neu"), ("Nachtraeglich", "text", "ja: aus gespeicherten Daten ergänzt")]),
}


def _zahl(x, stellen=2):
    try:
        return f"{float(x):.{stellen}f}".replace(".", ",")
    except (TypeError, ValueError):
        return ""


def _datum(iso):
    iso = str(iso or "")[:10]
    return f"{iso[8:10]}.{iso[5:7]}.{iso[0:4]}" if len(iso) == 10 and iso[4] == "-" else ""


def _text(x):
    t = finanzen._zelle(str(x if x is not None else "").replace("\r", " ").replace("\n", " "))
    return '"' + t.replace('"', '""') + '"'


def _csv(art, zeilen):
    arten = [s[1] for s in TABELLEN[art][2]]
    aus = []
    for z in zeilen:
        aus.append(";".join(_text(w) if a == "text" else _zahl(w, 0) if a == "ganz" else _zahl(w) if a == "zahl"
                            else _datum(w) for a, w in zip(arten, z)))
    return ("\r\n".join(aus) + ("\r\n" if aus else "")).encode("utf-8")


def index_xml(jahr, a, vorhanden):
    """Beschreibung aller Tabellen nach dem Beschreibungsstandard (gdpdu-01-09-2004.dtd)."""
    def spalte(name, art, beschreibung, primaer=False):
        tag = "VariablePrimaryKey" if primaer else "VariableColumn"
        typ = {"text": "<AlphaNumeric/>", "zahl": "<Numeric><Accuracy>2</Accuracy></Numeric>",
               "ganz": "<Numeric/>", "datum": "<Date><Format>DD.MM.YYYY</Format></Date>"}[art]
        return (f"        <{tag}><Name>{escape(name)}</Name>" + (f"<Description>{escape(beschreibung)}</Description>" if beschreibung else "")
                + f"{typ}</{tag}>\n")
    tabellen = []
    for art, (name, beschreibung, spalten) in TABELLEN.items():
        if art not in vorhanden:
            continue
        primaer = art in ("rechnungen", "ausgaben")
        fremd = ("        <ForeignKey><Name>Rechnungsnummer</Name><References>Rechnungen</References></ForeignKey>\n"
                 if art in ("positionen", "zahlungen", "verlauf") else
                 "        <ForeignKey><Name>AusgabeID</Name><References>Ausgaben</References></ForeignKey>\n"
                 if art == "verlauf_ausgaben" else "")
        tabellen.append(
            f"    <Table>\n      <URL>{art}.csv</URL>\n      <Name>{name}</Name>\n      <Description>{escape(beschreibung)}</Description>\n"
            f"      <Validity><Range><From>01.01.{jahr}</From><To>31.12.{jahr}</To></Range><Format>DD.MM.YYYY</Format></Validity>\n"
            "      <UTF8/>\n      <DecimalSymbol>,</DecimalSymbol>\n      <DigitGroupingSymbol>.</DigitGroupingSymbol>\n"
            "      <VariableLength>\n        <ColumnDelimiter>;</ColumnDelimiter>\n        <RecordDelimiter>&#13;&#10;</RecordDelimiter>\n"
            '        <TextEncapsulator>"</TextEncapsulator>\n'
            + "".join(spalte(*s, primaer=primaer and i == 0) for i, s in enumerate(spalten))
            + fremd + "      </VariableLength>\n    </Table>\n")
    anbieter = " ".join(x for x in (a.get("name"), a.get("strasse"), a.get("plz_ort")) if x) or "DJ Office Studio"
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE DataSet SYSTEM "gdpdu-01-09-2004.dtd">\n<DataSet>\n'
            "  <Version>1.0</Version>\n"
            f"  <DataSupplier>\n    <Name>{escape(a.get('name') or 'DJ Office Studio')}</Name>\n"
            f"    <Location>{escape(anbieter)}</Location>\n"
            f"    <Comment>Export aus DJ Office Studio für das Jahr {jahr}, erstellt am {date.today():%d.%m.%Y}</Comment>\n  </DataSupplier>\n"
            f"  <Media>\n    <Name>Jahr {jahr}</Name>\n" + "".join(tabellen) + "  </Media>\n</DataSet>\n")


def _status(r):
    return ("Storno" if r.get("storno_von") else "storniert" if r.get("storniert_durch")
            else "bezahlt" if r.get("bezahlt") else "offen")


def paket(jahr, ziel):
    """ZIP für das Jahr in das Datei-Objekt ziel."""
    import main
    jahr = str(jahr)
    a = main.absender()
    alle = db.list_invoices()
    rechnungen = sorted((r for r in alle if r["datum"].startswith(jahr)), key=lambda r: (r["datum"], r["nummer"]))
    t = {k: [] for k in TABELLEN}
    with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for r in rechnungen:
            netto = round(sum(float(p.get("preis") or 0) for p in r["positionen"]), 2)
            satz = r.get("ust_satz") if not r.get("kleinunternehmer") else None
            name = main.pdf_filename(r)
            bezug = (f"Storno zu {r['storno_zu']['nummer']}" if r.get("storno_zu")
                     else f"storniert durch {r['storniert_durch_nummer']}" if r.get("storniert_durch") else "")
            if not r.get("storno_zu") and r.get("rechnungsart") in ("anzahlung", "schluss"):
                bezug = " · ".join(x for x in ({"anzahlung": "Anzahlungsrechnung", "schluss": "Schlussrechnung"}[r["rechnungsart"]], bezug) if x)
            k = r["kunde"]
            t["rechnungen"].append([r["nummer"], r["datum"], max((p.get("lieferdatum") or "" for p in r["positionen"]), default=""),
                                    k.get("name"), k.get("strasse"), k.get("plz"), k.get("ort"), netto, satz,
                                    round(float(r["gesamt"]) - netto, 2) if satz else None, r["gesamt"], _status(r),
                                    r.get("bezahlt_am"), bezug, name])
            for i, p in enumerate(r["positionen"], 1):
                t["positionen"].append([r["nummer"], i, p.get("beschreibung"), p.get("lieferdatum"), p.get("preis")])
            for v in db.get_verlauf(r["id"]):
                zp = str(v.get("zeitpunkt") or "")
                t["verlauf"].append([r["nummer"], f"{_datum(zp)} {zp[11:16]}".strip(), v.get("text"), "ja" if v.get("nachtraeglich") else ""])
            zf.writestr(f"Rechnungen/{name}", main.beleg_pdf(r, main.absender_fuer(r, a)))
        for r in alle:
            for datum, brutto, n in finanzen.buchungen(r, alle):
                if datum.startswith(jahr):
                    art = ("Storno (Erstattung)" if r.get("storno_von")
                           else "Teilzahlung" if r.get("teilzahlungen") and abs(brutto - float(r["gesamt"])) >= 0.01 else "Rechnung")
                    t["zahlungen"].append([r["nummer"], datum, art, brutto, n])
        t["zahlungen"].sort(key=lambda z: (z[1], z[0]))
        e = finanzen.euer(jahr, finanzen.einstellungen_im_jahr(jahr, a))
        t["einnahmen"] = [[x["datum"], x["beschreibung"], x["betrag"]] for x in e["sonstige"]]
        benutzt = set()
        with db.connect() as con:
            ausgaben = [finanzen._zeile(x) for x in con.execute(
                f"SELECT * FROM ausgaben WHERE status = 'ok' AND {finanzen.AUS_JAHR} = ? ORDER BY COALESCE(bezahlt_am, belegdatum), id", (jahr,))]
        ueber = finanzen.geschenke_im_jahr(ausgaben, bool(finanzen.einstellungen_im_jahr(jahr, a).get("kleinunternehmer")))["je_ausgabe"]
        for x in ausgaben:
            datei = ""
            pfad = finanzen._beleg_pfad(x) if x.get("beleg_datei") else None
            if pfad:
                endung = ".xml" if x["beleg_typ"] == "xml" else os.path.splitext(x["beleg_name"] or x["beleg_datei"])[1].lower() or ".dat"
                stamm = finanzen._dateiname(f"{x['id']}_{x['bezahlt_am'] or x['belegdatum']}_{x['lieferant']}")
                datei, n = f"{stamm}{endung}", 2
                while datei in benutzt:
                    datei, n = f"{stamm}_{n}{endung}", n + 1
                benutzt.add(datei)
                zf.write(pfad, f"Belege/{datei}")
            betrieblich = (x["betrag"] or 0) * (1 - (x.get("privatanteil") or 0) / 100)
            abziehbar = (0.0 if x["kategorie"] == "anschaffung" else 0.0 if ueber.get(x["id"])
                         else betrieblich * finanzen.BEWIRTUNG_ABZIEHBAR if x["kategorie"] == "bewirtung" else betrieblich)
            t["ausgaben"].append([x["id"], x["bezahlt_am"], x["belegdatum"], x["lieferant"], x["beschreibung"],
                                  x.get("kategorie_name") or x.get("kategorie"), x["betrag"], x.get("ust_satz"),
                                  x.get("privatanteil") or 0, round(betrieblich, 2), datei, x.get("notiz"), round(abziehbar, 2),
                                  x.get("bewirtung_anlass"), x.get("bewirtung_personen"), x.get("geschenk_empfaenger")])
            for v in nachweise.verlauf(x["id"]) or []:
                zp = v.get("zeitpunkt") or ""
                t["verlauf_ausgaben"].append([x["id"], f"{_datum(zp)} {zp[11:16]}".strip(), v.get("text"),
                                              " · ".join(v.get("details") or []), "ja" if v.get("nachtraeglich") else ""])
        for f in sorted(finanzen.fahrten_liste(jahr), key=lambda f: f["datum"]):
            t["fahrten"].append([f["datum"], f["anlass"], f.get("kunde"), f["start"], f["ziel"], f["km_gesamt"], f["km_satz"], f["betrag"]])
        for art, zeilen in t.items():
            zf.writestr(f"{art}.csv", _csv(art, zeilen))
        zf.writestr("index.xml", index_xml(jahr, a, set(t)))
        zf.write(DTD, "gdpdu-01-09-2004.dtd")
        zf.writestr("Verfahrensdokumentation.pdf", verfahren.pdf_bauen(a))   # seit 1.23: aktuelle Fassung
        import kette   # seit 1.25: Buchungsprotokoll mit Prüfsummenkette (alle Jahre – die Kette gehört zusammen)
        kette.fortschreiben()
        zf.writestr("Buchungsprotokoll.csv", ("\ufeff" + kette.csv_text()).encode("utf-8"))
        zf.writestr("LIESMICH.txt", liesmich(jahr, {k: len(v) for k, v in t.items()}, kette.kopf_text()).encode("utf-8"))


def liesmich(jahr, anzahl, protokoll=None):
    zeilen = [f"Export für die Betriebsprüfung – Jahr {jahr}", f"Erstellt mit DJ Office Studio am {date.today():%d.%m.%Y}.", "",
              "Inhalt:",
              "- index.xml und gdpdu-01-09-2004.dtd: Beschreibung der Tabellen nach dem Beschreibungsstandard",
              "  (z. B. für IDEA: „Importassistent → Beschreibungsstandard“ und index.xml wählen).",
              "- Tabellen (CSV, UTF-8, Semikolon, Dezimalkomma, Datum TT.MM.JJJJ):"]
    for art, (name, beschreibung, _) in TABELLEN.items():
        zeilen.append(f"    {art}.csv – {beschreibung} ({anzahl.get(art, 0)} Zeilen)")
    zeilen += ["- Rechnungen/: alle Rechnungen des Jahres als PDF", "- Belege/: die Belege der Ausgaben (Dateiname beginnt mit AusgabeID)",
               "- Verfahrensdokumentation.pdf: Beschreibung des Ablaufs der Buchführung (aktuelle Fassung; frühere Fassungen",
               "  liegen in der App unter Unterlagen)",
               "- Buchungsprotokoll.csv: jede Änderung an Rechnungen, Zahlungen, Ausgaben, Fahrten und Anschaffungen mit",
               "  Prüfsummenkette (SHA-256; Pruefsumme = SHA-256 über „vorher|Nr|Zeit|Tabelle|Datensatz-ID|Aktion|",
               "  Pruefsumme_Datensatz“). Wird ein Eintrag verändert oder entfernt, passt die Kette ab dort nicht mehr.",
               *([f"  {protokoll}"] if protokoll else []),
               "", "Die Daten entsprechen dem Stand in der App beim Erstellen. Keine Steuerberatung – bitte bei Fragen",
               "an die Steuerberatung wenden."]
    return "\r\n".join(zeilen) + "\r\n"


@bp.get("/api/export/betriebspruefung")
def herunterladen():
    jahr = request.args.get("jahr") or str(date.today().year - 1)
    if not jahr.isdigit() or len(jahr) != 4:
        abort(400)
    datei = tempfile.TemporaryFile()
    paket(jahr, datei)
    datei.seek(0)
    return send_file(datei, mimetype="application/zip", as_attachment=True, download_name=f"Betriebspruefung_{jahr}.zip")
