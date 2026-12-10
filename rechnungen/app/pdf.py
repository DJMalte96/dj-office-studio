"""PDF-Erzeugung im Layout der Vorlage-Rechnung (A4, Calibri-ähnliche Schrift)."""
import io
import os
import re
from datetime import date

from fpdf import FPDF
from fpdf.fonts import FontFace

import formate

FONT_CANDIDATES = [
    (os.environ.get("FONT_REGULAR", ""), os.environ.get("FONT_BOLD", "")),
    ("/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf",
     "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf"),
    # Desktop-Version: Calibri (Schrift der Word-Vorlage), sonst Arial
    (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "calibri.ttf"),
     os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "calibrib.ttf")),
    ("/Library/Fonts/Microsoft/Calibri.ttf", "/Library/Fonts/Microsoft/Calibri Bold.ttf"),
    ("/Applications/Microsoft Word.app/Contents/Resources/DFonts/Calibri.ttf",
     "/Applications/Microsoft Word.app/Contents/Resources/DFonts/Calibrib.ttf"),
    (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),
     os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arialbd.ttf")),
    ("/System/Library/Fonts/Supplemental/Arial.ttf",
     "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]

LEFT = 25.0
RIGHT = 24.0
COLS = (73.0, 34.0, 54.0)  # Beschreibung, Lieferdatum, Preis
BODY_PT = 11
FOOTER_TOP = 245.0


def _find_fonts():
    for reg, bold in FONT_CANDIDATES:
        if reg and bold and os.path.exists(reg) and os.path.exists(bold):
            return reg, bold
    raise RuntimeError("Keine passende TTF-Schrift gefunden (FONT_REGULAR/FONT_BOLD setzen).")


MONATE_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December")


def sprache_von(beleg):
    """Seit 1.17: Belege auf Englisch (pro Beleg wählbar) – sonst Deutsch."""
    return "en" if (beleg or {}).get("sprache") == "en" else "de"


def fmt_date(iso, sprache="de"):
    """'2026-10-31' -> '31.10.26' (englisch: '31 Oct 2026')"""
    if not iso:
        return ""
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return iso
    return f"{d.day} {MONATE_EN[d.month - 1][:3]} {d.year}" if sprache == "en" else d.strftime("%d.%m.%y")


def fmt_euro(value, sprache="de"):
    """960 -> '960,- Euro', 1234.5 -> '1.234,50 Euro' (englisch: 'EUR 1,234.50')"""
    value = round(float(value or 0), 2)
    if sprache == "en":
        return f"EUR {value:,.2f}"
    if value == int(value):
        s = f"{int(value):,}".replace(",", ".") + ",-"
    else:
        s = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} Euro"


# Kleinunternehmer-Hinweis: Seit der Reform 2025 ist die Kleinunternehmerregelung eine Steuerbefreiung.
# Belege ab dem Stichtag tragen die neue Formulierung; ältere behalten beim erneuten Öffnen ihren ursprünglichen
# Text, damit sich bereits ausgestellte (festgeschriebene) Rechnungen nicht nachträglich ändern.
HINWEIS19_STICHTAG = "2026-11-18"
HINWEIS19_ALT = ["Gem. §19 UStG als Kleinunternehmer", "nicht umsatzsteuerpflichtig"]
HINWEIS19_NEU = ["Steuerbefreiung nach § 19 UStG", "(Kleinunternehmerregelung)"]


HINWEIS19_EN = ["VAT exempt under § 19 UStG", "(German small business regulation)"]


def hinweis19(beleg_datum, sprache="de"):
    if sprache == "en":
        return HINWEIS19_EN
    return HINWEIS19_NEU if (beleg_datum or "") >= HINWEIS19_STICHTAG else HINWEIS19_ALT


# Seit 1.17: englische Texte der Belege. Schlüssel = deutscher Text; was fehlt, bleibt deutsch.
EN = {
    "Bankverbindung:": "Bank details:", "Steuernummer:": "Tax number:", "USt-IdNr.": "VAT ID",
    "Angebot": "Quotation", "Rechnung": "Invoice", "Stornorechnung": "Cancellation invoice",
    "Anzahlungsrechnung": "Deposit invoice", "Schlussrechnung": "Final invoice", "Nr.:": "No.",
    "Beschreibung": "Description", "Datum": "Date", "Lieferdatum": "Date of service", "Preis": "Price",
    "Nettobetrag": "Net amount", "Restbetrag": "Balance due", "Gesamtbetrag": "Total amount", "Gesamt": "Total",
    "Veranstaltungsort: ": "Venue: ", "Mit freundlichen Grüßen": "Kind regards",
    "Vielen Dank für Ihren Auftrag!": "Thank you for your business!",
    "Bequem bezahlen:\nmit der Banking-App scannen": "Pay easily:\nscan with your banking app",
    "Vielen Dank für Ihre Anfrage. Gerne biete ich Ihnen folgende Leistungen an:":
        "Thank you for your enquiry. I am pleased to offer you the following services:",
    "Wie vereinbart stelle ich Ihnen folgende Anzahlung in Rechnung:": "As agreed, I am invoicing the following deposit:",
    "Gemäß Ihrem Auftrag stelle ich abzüglich der geleisteten Anzahlung wie folgt in Rechnung:":
        "As per your order, I am invoicing the following, less the deposit already paid:",
    "Gemäß Ihrem Auftrag stelle ich wie folgt in Rechnung:": "As per your order, I am invoicing the following:",
    "Ich freue mich auf Ihre Rückmeldung und stehe für Rückfragen gerne zur Verfügung.":
        "I look forward to hearing from you and am happy to answer any questions.",
    "Zahlungserinnerung": "Payment reminder", "1. Mahnung": "First reminder", "2. Mahnung": "Final reminder",
    "Offener Betrag": "Amount due",
}
ANLASS_EN = {"Hochzeit": "Wedding", "Geburtstag": "Birthday party", "Geburtstagsfeier": "Birthday party",
             "Firmenfeier": "Corporate event", "Weihnachtsfeier": "Christmas party", "Abiball": "Graduation ball",
             "Silvester": "New Year's Eve party", "Silvesterfeier": "New Year's Eve party", "Polterabend": "Pre-wedding party",
             "Jubiläum": "Anniversary", "Sommerfest": "Summer party", "Vereinsfeier": "Club party", "Party": "Party"}


def tr(text, sprache):
    return EN.get(text, text) if sprache == "en" else text


def position_en(text):
    """„DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr“ → „DJ – Wedding – 17:00 to 2:00“ (eigene Texte bleiben)."""
    t = re.sub(r"(\d{1,2}:\d{2}) Uhr bis (\d{1,2}:\d{2}) Uhr", r"\1 to \2", text or "")
    t = re.sub(r"^DJ – (Tätigkeit )?", "DJ – ", t)
    return re.sub(r"^DJ – ([^–]+?)( –|$)", lambda m: f"DJ – {ANLASS_EN.get(m.group(1).strip(), m.group(1).strip())}{m.group(2)}", t)


def zahlung_en(text):
    """Zahlungsbedingung auf Englisch (gespeichert bleibt der deutsche Text – daraus liest die App die Frist)."""
    if not text:
        return ""
    m = re.search(r"(\d+)\s*Tage?n?\b", text, re.I)
    if m:
        return f"Please transfer the amount within {m.group(1)} days of the invoice date to the account below."
    if re.search(r"\bbar\b", text, re.I):
        return "Paid in cash."
    if re.search(r"bereits|beglichen|erhalten", text, re.I):
        return "Already paid – thank you."
    return text


def zahlungstext(inv, en=False):
    """Zahlungsbedingung, wie sie im PDF steht. Seit 1.21: zählt die Frist ab der Feier, steht das Datum dahinter."""
    text = inv.get("zahlungsbedingung") or ""
    if not text:
        return ""
    f = formate.faellig(inv) if formate.nach_feier(inv) else None
    if en:
        m = re.search(r"(\d+)\s*Tage?n?\b", text, re.I)
        if f and m:
            return (f"Please transfer the amount within {m.group(1)} days after the event "
                    f"(by {fmt_date_lang(f.isoformat(), 'en')}) to the account below.")
        return zahlung_en(text)
    return f"{text.rstrip()} (bis {f.strftime('%d.%m.%Y')})" if f else text


def fmt_satz(satz):
    return f"{float(satz):g}".replace(".", ",") + " %"


class InvoicePDF(FPDF):
    def __init__(self, absender, beleg_datum=None, kleinunternehmer=None, sprache="de"):
        super().__init__(format="A4", unit="mm")
        self.absender = absender
        self.sprache = sprache
        self.beleg_datum = beleg_datum
        # beim Beleg gespeichert; ältere Belege (None) richten sich wie bisher nach der Einstellung
        self.kleinunternehmer = absender.get("kleinunternehmer") if kleinunternehmer is None else kleinunternehmer
        reg, bold = _find_fonts()
        self.add_font("Body", "", reg)
        self.add_font("Body", "B", bold)
        self.set_margins(LEFT, 20, RIGHT)
        self.set_auto_page_break(True, margin=297 - FOOTER_TOP + 8)

    def footer(self):
        a, s = self.absender, self.sprache
        self.set_draw_color(0)
        self.set_line_width(0.2)
        self.line(LEFT, FOOTER_TOP, 210 - RIGHT - 4, FOOTER_TOP)
        self.set_font("Body", "", 10)
        lh = 5
        cols = [
            (LEFT, [a.get("name"), a.get("strasse"), a.get("plz_ort"), a.get("telefon")]),
            (LEFT + 38, [tr("Bankverbindung:", s), a.get("kontoinhaber") or a.get("name"),
                         f"IBAN: {a.get('iban', '')}", f"BIC : {a.get('bic', '')}", a.get("bank_name")]),
            (LEFT + 103, [*([tr("Steuernummer:", s), a.get("steuernummer")] if a.get("steuernummer") else []),
                          *([f"{tr('USt-IdNr.', s)}: {a['ust_idnr']}"] if a.get("ust_idnr") else []), "",
                          *(hinweis19(self.beleg_datum, s) if self.kleinunternehmer else [])]),
        ]
        for x, lines in cols:
            for i, text in enumerate(lines):
                self.set_xy(x, FOOTER_TOP + 1 + i * lh)
                self.cell(0, lh, text or "")


def fmt_date_lang(iso, sprache="de"):
    """'2026-10-31' -> '31.10.2026' (englisch: '31 October 2026')"""
    try:
        d = date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso or ""
    return f"{d.day} {MONATE_EN[d.month - 1]} {d.year}" if sprache == "en" else d.strftime("%d.%m.%Y")


def _briefkopf(pdf, absender, kunde, titel, datum_iso):
    """Absenderzeile, Empfänger, Titel (z. B. „Rechnung Nr.: 037“) und „Ort, den Datum“."""
    epw = pdf.epw
    pdf.set_font("Body", "", 7)
    pdf.set_xy(LEFT, 42)
    sender_line = " | ".join(x for x in (absender.get("name"), absender.get("strasse"),
                                         absender.get("plz_ort")) if x)
    pdf.cell(0, 4, sender_line)

    k = kunde
    pdf.set_font("Body", "", BODY_PT)
    pdf.set_xy(LEFT, 49)
    plz_ort = " ".join(x for x in (k.get("plz"), k.get("ort")) if x)
    for line in (k.get("name"), k.get("zusatz"), k.get("strasse"), plz_ort):
        if line:
            pdf.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(LEFT, 93)
    pdf.set_font("Body", "BU", 13)
    pdf.cell(epw * 0.6, 7, titel)
    pdf.set_font("Body", "", BODY_PT)
    ort = absender.get("ort_fuer_datum") or ""
    en = getattr(pdf, "sprache", "de") == "en"
    datum = fmt_date_lang(datum_iso, "en") if en else fmt_date(datum_iso)
    right_edge = LEFT + sum(COLS) - 8  # rechtsbündig, etwas vor dem Tabellenrand
    pdf.set_x(LEFT + epw * 0.6)
    pdf.cell(right_edge - pdf.get_x(), 7, (f"{ort}, {datum}" if en else f"{ort}, den {datum}") if ort else datum, align="R")


def _gruss(pdf, absender, abstand=22):
    """„Mit freundlichen Grüßen“ + Name immer zusammen: passt der Block (inkl. Abstand)
    nicht mehr auf die Seite, kommt er komplett auf die nächste."""
    gruss_block = 5 + 4 + 5
    if pdf.will_page_break(abstand + gruss_block):
        pdf.add_page()
    else:
        pdf.ln(abstand)
    pdf.cell(0, 5, tr("Mit freundlichen Grüßen", getattr(pdf, "sprache", "de")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.cell(0, 5, absender.get("name") or "", new_x="LMARGIN", new_y="NEXT")


# ---------- GiroCode (EPC-QR-Code für Überweisungen) ----------

QR = 28   # Kantenlänge des GiroCodes im PDF in mm
_OHNE_ZAHLUNG = re.compile(r"\bbar\b|bereits|beglichen|erhalten", re.I)   # „Bar erhalten“, „Bereits bezahlt“ …


def girocode_daten(absender, betrag, zweck):
    """Inhalt des GiroCodes (EPC069-12, Version 002) oder None, wenn kein QR-Code möglich/gewünscht ist."""
    iban = (absender.get("iban") or "").replace(" ", "").upper()
    name = (absender.get("kontoinhaber") or absender.get("name") or "").strip()[:70]
    betrag = round(float(betrag or 0), 2)
    if not (absender.get("girocode", True) and iban and name and 0.01 <= betrag <= 999999999.99):
        return None
    return "\n".join(["BCD", "002", "1", "SCT", (absender.get("bic") or "").replace(" ", "").upper(), name, iban,
                      f"EUR{betrag:.2f}", "", "", zweck[:140]])


def girocode_fuer_rechnung(inv, absender):
    """GiroCode-Inhalt für eine Rechnung – nicht bei Storno und nicht bei „Bar erhalten“ / „Bereits bezahlt“."""
    if inv.get("art") == "angebot" or inv.get("storno_zu") or inv.get("storno_von") \
            or _OHNE_ZAHLUNG.search(inv.get("zahlungsbedingung") or ""):
        return None
    return girocode_daten(absender, inv.get("gesamt", 0), f"Rechnung {inv['nummer']}")


def girocode_svg(daten):
    import segno
    buf = io.BytesIO()
    segno.make(daten, error="m", micro=False).save(buf, kind="svg", scale=8, border=2, xmldecl=False,
                                                     svgns=True, dark="#000", light="#fff")
    return buf.getvalue()


def _qr_rechts(pdf, daten, y):
    """GiroCode rechts neben dem Zahlungstext, mit kurzer Beschriftung darunter."""
    import segno
    x = LEFT + sum(COLS) - QR
    # Als Vektorgrafik zeichnen (kein Bild): Eingebettete Schwarz-Weiß-Bilder stellen manche
    # PDF-Programme fehlerhaft dar – Rechtecke sehen überall gleich aus und sind beim Druck scharf.
    matrix = [list(zeile) for zeile in segno.make(daten, error="m", micro=False).matrix_iter(border=2)]
    modul = QR / len(matrix)
    pdf.set_fill_color(255)
    pdf.rect(x, y, QR, QR, style="F")          # weißer Rand (Ruhezone)
    pdf.set_fill_color(0)
    for r, zeile in enumerate(matrix):
        c = 0
        while c < len(zeile):
            if zeile[c]:
                start = c
                while c < len(zeile) and zeile[c]:
                    c += 1
                # minimal überlappen, damit keine feinen Lücken zwischen den Modulen entstehen
                pdf.rect(x + start * modul, y + r * modul, (c - start) * modul + 0.01, modul + 0.01, style="F")
            else:
                c += 1
    pdf.set_font("Body", "", 7.5)
    pdf.set_xy(x - 6, y + QR + 0.5)
    pdf.multi_cell(QR + 12, 3.4, tr("Bequem bezahlen:\nmit der Banking-App scannen", getattr(pdf, "sprache", "de")), align="C")
    return y + QR + 8   # unterkante inkl. Beschriftung


def _neuer_stil(absender):
    """Seit 1.19.6: klassisch / kraeftig / farbig → pdf_stile; „bisher“ (und alles Unbekannte) → dieses Modul."""
    return (absender or {}).get("pdf_stil") in ("klassisch", "kraeftig", "farbig")


def _logo(absender):
    import db
    try:
        png = db.logo_lesen(absender.get("pdf_logo"))
        if png:   # seit 1.19.13: kaputtes Logo (z. B. aus einer fremden Sicherung) → PDF ohne Logo statt gar keiner
            from PIL import Image
            with Image.open(io.BytesIO(png)) as b:
                if b.format != "PNG" or b.width * b.height > 40_000_000 or min(b.size) < 1:
                    return None
                b.verify()
        return png
    except Exception:   # noqa: BLE001 – ohne Logo geht es immer
        return None


def wahl_zeilen(inv, s="de", geld=None):
    """Seit 1.23: Wahl-Positionen eines Angebots als Text unter der Tabelle – [Überschrift, „– Text: Preis“ …] oder []."""
    wahl = [p for p in inv.get("positionen") or [] if p.get("optional")]
    if not wahl:
        return []
    en = s == "en"
    netto = " (net)" if en and inv.get("ust_satz") else " netto" if inv.get("ust_satz") else ""
    kopf = ("Optional extras – not included in the total:" if en
            else "Auf Wunsch zusätzlich buchbar (nicht im Gesamtbetrag enthalten):")
    return [kopf] + [f"–  {(position_en(p.get('beschreibung')) if en else p.get('beschreibung')) or ''}: "
                     f"+ {(geld or (lambda x: fmt_euro(x, s)))(float(p.get('preis') or 0))}{netto}" for p in wahl]


def build_invoice_pdf(inv, absender):
    """inv: dict mit nummer, datum, kunde{...}, positionen[{beschreibung, lieferdatum, preis}],
    zahlungsbedingung. Mit art="angebot" (+ gueltig_bis, hinweise) entsteht ein Angebot,
    mit storno_zu={nummer, datum} eine Stornorechnung. Gibt PDF als bytes zurück."""
    if _neuer_stil(absender):
        import pdf_stile
        return pdf_stile.rechnung(inv, absender, _logo(absender))
    angebot = inv.get("art") == "angebot"
    storno = inv.get("storno_zu")
    s = sprache_von(inv)
    en = s == "en"
    euro = lambda x: fmt_euro(x, s)   # noqa: E731
    pdf = InvoicePDF(absender, inv.get("datum"), inv.get("kleinunternehmer"), s)
    pdf.add_page()

    art = None if angebot or storno else inv.get("rechnungsart")
    titel = ("Angebot" if angebot else "Stornorechnung" if storno else "Anzahlungsrechnung" if art == "anzahlung"
             else "Schlussrechnung" if art == "schluss" else "Rechnung")
    _briefkopf(pdf, absender, inv["kunde"], f"{tr(titel, s)} {tr('Nr.:', s)} {inv['nummer']}", inv["datum"])

    # Einleitung
    pdf.set_xy(LEFT, 110)
    if angebot:
        einleitung = "Vielen Dank für Ihre Anfrage. Gerne biete ich Ihnen folgende Leistungen an:"
    elif storno:
        einleitung = (f"I hereby cancel invoice No. {storno['nummer']} dated {fmt_date_lang(storno['datum'], s)} in full:" if en
                      else f"Hiermit storniere ich die Rechnung Nr. {storno['nummer']} vom {fmt_date_lang(storno['datum'])} vollständig:")
    elif art == "anzahlung":
        einleitung = "Wie vereinbart stelle ich Ihnen folgende Anzahlung in Rechnung:"
    elif art == "schluss":
        einleitung = "Gemäß Ihrem Auftrag stelle ich abzüglich der geleisteten Anzahlung wie folgt in Rechnung:"
    else:
        einleitung = "Gemäß Ihrem Auftrag stelle ich wie folgt in Rechnung:"
    pdf.cell(0, 5, tr(einleitung, s))
    pdf.set_xy(LEFT, 118)

    # Positionstabelle
    bold = FontFace(emphasis="BOLD")
    gesamt = 0.0
    with pdf.table(col_widths=COLS, width=sum(COLS), align="LEFT", text_align="LEFT",
                   line_height=5, padding=(1, 2, 1, 2), first_row_as_headings=True,
                   headings_style=bold, borders_layout="ALL", v_align="TOP") as table:
        head = table.row()
        for h in ("Beschreibung", "Datum" if angebot else "Lieferdatum", "Preis"):
            head.cell(tr(h, s))
        for p in inv["positionen"]:
            if p.get("optional"):
                continue                       # seit 1.23: Wahl-Positionen stehen unter der Tabelle
            preis = float(p.get("preis") or 0)
            gesamt += preis
            row = table.row()
            row.cell(position_en(p.get("beschreibung")) if en else p.get("beschreibung") or "")
            row.cell(fmt_date(p.get("lieferdatum"), s))
            row.cell(euro(preis))
        satz = inv.get("ust_satz")
        if satz:   # umsatzsteuerpflichtig: Netto, Steuer, Brutto ausweisen
            ust = round(gesamt * float(satz) / 100, 2)
            for text, betrag in ((tr("Nettobetrag", s), gesamt),
                                 (f"plus {fmt_satz(satz).replace(',', '.')} VAT" if en else f"zzgl. {fmt_satz(satz)} Umsatzsteuer", ust)):
                zeile = table.row()
                zeile.cell(text)
                zeile.cell("")
                zeile.cell(euro(betrag))
            gesamt = round(gesamt + ust, 2)
        total = table.row()
        total.cell(tr("Restbetrag" if art == "schluss" else "Gesamtbetrag" if satz else "Gesamt", s), style=bold)
        total.cell("")
        total.cell(euro(gesamt), style=bold if satz else None)

    wahl = wahl_zeilen(inv, s)
    if wahl:
        pdf.ln(4)
        pdf.set_font("Body", "B", BODY_PT)
        pdf.multi_cell(0, 5, wahl[0], align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Body", "", BODY_PT)
        for z in wahl[1:]:
            pdf.multi_cell(0, 5, z, align="L", new_x="LMARGIN", new_y="NEXT")

    ort = inv.get("veranstaltungsort")
    if ort:   # abweichender Veranstaltungsort (seit 1.1)
        teile = [ort.get("name"), ort.get("strasse"), " ".join(x for x in (ort.get("plz"), ort.get("ort")) if x)]
        pdf.ln(3)
        pdf.set_font("Body", "", BODY_PT)
        pdf.multi_cell(0, 5, tr("Veranstaltungsort: ", s) + ", ".join(t for t in teile if t), align="L", new_x="LMARGIN", new_y="NEXT")

    if angebot:
        # Gültigkeit, Hinweise (z. B. Verlängerung, Anfahrt, GEMA), optional Zahlungsbedingung
        pdf.ln(6)
        if inv.get("gueltig_bis"):
            pdf.set_font("Body", "B", BODY_PT)
            pdf.multi_cell(0, 5, f"This quotation is valid until {fmt_date_lang(inv['gueltig_bis'], s)}." if en
                           else f"Dieses Angebot ist gültig bis zum {fmt_date_lang(inv['gueltig_bis'])}.",
                           align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        pdf.set_font("Body", "", BODY_PT)
        for text in (inv.get("hinweise"), zahlungstext(inv, en)):
            if text:
                pdf.multi_cell(0, 5, text, align="L", new_x="LMARGIN", new_y="NEXT")
                pdf.ln(3)
        pdf.ln(7)
        pdf.set_font("Body", "B", BODY_PT)   # Schluss + Gruß fett wie bei der Rechnung
        pdf.multi_cell(0, 5, tr("Ich freue mich auf Ihre Rückmeldung und stehe für Rückfragen gerne zur Verfügung.", s),
                       align="L", new_x="LMARGIN", new_y="NEXT")
    elif storno:
        pdf.set_font("Body", "B", BODY_PT)
        pdf.ln(6)
        pdf.multi_cell(0, 5, f"Invoice No. {storno['nummer']} is hereby cancelled. Any amount already paid will be refunded." if en
                       else f"Die Rechnung Nr. {storno['nummer']} ist damit aufgehoben. Ein bereits gezahlter Betrag wird erstattet.",
                       align="L", new_x="LMARGIN", new_y="NEXT")
    else:
        # Zahlungsbedingung – rechts daneben ggf. der GiroCode
        pdf.set_font("Body", "B", BODY_PT)
        pdf.ln(6)
        qr = girocode_fuer_rechnung({**inv, "gesamt": gesamt}, absender)
        if qr and pdf.will_page_break(QR + 10):
            pdf.add_page()
        qr_y = pdf.get_y()
        text_w = sum(COLS) - QR - 8 if qr else 0
        pdf.multi_cell(text_w, 5, zahlungstext(inv, en),
                       align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(10)
        pdf.cell(text_w, 5, tr("Vielen Dank für Ihren Auftrag!", s), new_x="LMARGIN", new_y="NEXT")
        if qr:
            unten = _qr_rechts(pdf, qr, qr_y)
            pdf.set_font("Body", "B", BODY_PT)
            pdf.set_xy(LEFT, max(pdf.get_y(), unten - 16))
    _gruss(pdf, absender)
    return bytes(pdf.output())


MAHNSTUFEN = {1: "Zahlungserinnerung", 2: "1. Mahnung", 3: "2. Mahnung"}


def mahnung_summe(inv, mahnung):
    """Offener Betrag der Mahnung: Rechnung + Verzugszinsen + Pauschale (seit 1.17)."""
    return round(_offen_bei(inv, mahnung) + float(mahnung.get("zinsen") or 0) + float(mahnung.get("pauschale") or 0), 2)


def _zahlungen_bis(inv, mahnung):
    """Teilzahlungen, die bis zum Datum der Mahnung eingegangen waren (spätere ändern ein altes Schreiben nicht)."""
    return [z for z in inv.get("teilzahlungen") or [] if z["datum"] <= (mahnung.get("datum") or "9999")]


def _offen_bei(inv, mahnung):
    return round(float(inv["gesamt"]) - sum(float(z["betrag"]) for z in _zahlungen_bis(inv, mahnung)), 2)


def zins_text(z, sprache="de"):
    """„Verzugszinsen 9,27 % p. a. für 23 Tage ab 01.12.2026“ – Beschreibung der Zinszeile."""
    satz = f"{z['satz']:g}"
    if sprache == "en":
        return (f"Default interest {satz} % p.a. (§ 288 BGB, {z['basiszins']:g} % base rate + {9 if z['unternehmen'] else 5} points)"
                f" for {z['tage']} days from {fmt_date_lang(z['ab'], 'en')}")
    return (f"Verzugszinsen {satz.replace('.', ',')} % p. a. (§ 288 BGB: Basiszinssatz {str(z['basiszins']).replace('.', ',')} % "
            f"+ {9 if z['unternehmen'] else 5} Prozentpunkte) für {z['tage']} Tage ab {fmt_date_lang(z['ab'])}")


MAHN_EINLEITUNG_EN = {
    1: "you may have overlooked this: I have not yet received payment for the following invoice.",
    2: "despite my payment reminder, I have not yet received payment for the following invoice.",
    3: "despite my payment reminder and first reminder, the following invoice remains unpaid.",
}


def build_mahnung_pdf(inv, mahnung, absender, faellig_iso=None):
    """Zahlungserinnerung (Stufe 1) bzw. 1./2. Mahnung (Stufe 2/3) zu einer Rechnung – seit 1.17 auf Wunsch mit
    Verzugszinsen und Pauschale, auf Englisch, wenn die Rechnung englisch ist."""
    if _neuer_stil(absender):
        import pdf_stile
        return pdf_stile.mahnung(inv, mahnung, absender, faellig_iso, _logo(absender))
    stufe = mahnung["stufe"]
    s = sprache_von(inv)
    en = s == "en"
    euro = lambda x: fmt_euro(x, s)   # noqa: E731
    pdf = InvoicePDF(absender, mahnung.get("datum"), inv.get("kleinunternehmer"), s)
    pdf.add_page()
    _briefkopf(pdf, absender, inv["kunde"], tr(MAHNSTUFEN[stufe], s), mahnung["datum"])

    pdf.set_xy(LEFT, 110)
    pdf.set_font("Body", "", BODY_PT)
    einleitung = MAHN_EINLEITUNG_EN[stufe] if en else {
        1: "sicher ist es Ihrer Aufmerksamkeit entgangen: Für die folgende Rechnung konnte ich bisher "
           "keinen Zahlungseingang feststellen.",
        2: "leider konnte ich für die folgende Rechnung trotz Zahlungserinnerung noch keinen "
           "Zahlungseingang feststellen.",
        3: "trotz Zahlungserinnerung und Mahnung ist die folgende Rechnung weiterhin nicht beglichen.",
    }[stufe]
    pdf.multi_cell(0, 5, ("Hello,\n\n" if en else "Guten Tag,\n\n") + einleitung, align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    bold = FontFace(emphasis="BOLD")
    z = mahnung.get("zins") if (mahnung.get("zinsen") or mahnung.get("pauschale")) else None
    summe = mahnung_summe(inv, mahnung)
    with pdf.table(col_widths=COLS, width=sum(COLS), align="LEFT", text_align="LEFT",
                   line_height=5, padding=(1, 2, 1, 2), first_row_as_headings=True,
                   headings_style=bold, borders_layout="ALL", v_align="TOP") as table:
        head = table.row()
        for h in ("Rechnung", "Datum", "Offener Betrag"):
            head.cell(tr(h, s))
        row = table.row()
        if en:
            row.cell(f"Invoice No. {inv['nummer']}" + (f"\ndue since {fmt_date(faellig_iso, s)}" if faellig_iso else ""))
        else:
            row.cell(f"Rechnung Nr. {inv['nummer']}" + (f"\nfällig seit {fmt_date(faellig_iso)}" if faellig_iso else ""))
        row.cell(fmt_date(inv["datum"], s))
        row.cell(euro(inv["gesamt"]))
        teil = _zahlungen_bis(inv, mahnung)
        for tz in teil:   # seit 1.17: Teilzahlungen abziehen
            tr2 = table.row()
            tr2.cell(f"less part payment of {fmt_date(tz['datum'], s)}" if en else f"abzüglich Teilzahlung vom {fmt_date(tz['datum'])}")
            tr2.cell("")
            tr2.cell("− " + euro(tz["betrag"]))
        if teil and not z:
            tr3 = table.row()
            tr3.cell("Still due" if en else "Noch offen", style=bold)
            tr3.cell("")
            tr3.cell(euro(_offen_bei(inv, mahnung)), style=bold)
        if z:
            if mahnung.get("zinsen"):
                zr = table.row()
                zr.cell(zins_text(z, s))
                zr.cell(fmt_date(mahnung["datum"], s))
                zr.cell(euro(mahnung["zinsen"]))
            if mahnung.get("pauschale"):
                pr = table.row()
                pr.cell("Late payment fee (§ 288 (5) BGB)" if en else "Verzugspauschale (§ 288 Abs. 5 BGB)")
                pr.cell("")
                pr.cell(euro(mahnung["pauschale"]))
            tr_ = table.row()
            tr_.cell("Total due" if en else "Gesamt offen", style=bold)
            tr_.cell("")
            tr_.cell(euro(summe), style=bold)

    pdf.ln(6)
    pdf.set_font("Body", "B", BODY_PT)
    qr = girocode_daten(absender, summe, f"Rechnung {inv['nummer']}") \
        if not _OHNE_ZAHLUNG.search(inv.get("zahlungsbedingung") or "") else None
    qr_y = pdf.get_y()
    text_w = sum(COLS) - QR - 8 if qr else 0
    bitte = (f"Please transfer the outstanding amount of {euro(summe)} by {fmt_date_lang(mahnung['frist'], s)} to the account below."
             if en else f"Bitte überweisen Sie den offenen Betrag von {euro(summe)} bis spätestens "
                        f"{fmt_date_lang(mahnung['frist'])} auf das unten genannte Konto.")
    pdf.multi_cell(text_w, 5, bitte, align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Body", "", BODY_PT)
    if en:
        schluss = "If you have already made the payment, please disregard this letter."
        if stufe == 3:
            schluss = "This is the final reminder. If payment is not received by the deadline, I reserve the right to take further steps. " + schluss
    else:
        schluss = ("Sollten Sie die Zahlung bereits veranlasst haben, betrachten Sie dieses Schreiben bitte als "
                   "gegenstandslos.")
        if stufe == 3:
            schluss = ("Dies ist die letzte Mahnung. Geht der Betrag nicht fristgerecht ein, behalte ich mir weitere "
                       "Schritte vor. " + schluss)
    pdf.multi_cell(text_w, 5, schluss, align="L", new_x="LMARGIN", new_y="NEXT")
    if qr:
        unten = _qr_rechts(pdf, qr, qr_y)
        pdf.set_xy(LEFT, max(pdf.get_y(), unten - 16))
    pdf.set_font("Body", "B", BODY_PT)
    _gruss(pdf, absender, abstand=16)
    return bytes(pdf.output())


def _nr(nummer):
    """Belegnummer für Dateinamen: „2026/038“ → „2026-038“; nichts, was aus einem Ordner herausführt (seit 1.19.1)."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(nummer or "").replace("/", "-").replace("\\", "-")).strip(".") or "_"


def mahnung_filename(inv, mahnung):
    """Zahlungserinnerung_037_171126.pdf / 1-Mahnung_037_… / 2-Mahnung_037_…"""
    art = MAHNSTUFEN[mahnung["stufe"]].replace(". ", "-")
    try:
        suffix = "_" + date.fromisoformat(mahnung["datum"]).strftime("%d%m%y")
    except (TypeError, ValueError):
        suffix = ""
    return f"{art}_{_nr(inv['nummer'])}{suffix}.pdf"


def pdf_filename(inv):
    """Rechnung_036_311026.pdf / Angebot_012_311026.pdf (Datum der ersten Position, sonst Belegdatum)."""
    first = next((p.get("lieferdatum") for p in inv["positionen"] if p.get("lieferdatum")), None)
    d = first or inv["datum"]
    try:
        suffix = date.fromisoformat(d).strftime("%d%m%y")
    except (TypeError, ValueError):
        suffix = ""
    art = "Angebot" if inv.get("art") == "angebot" else "Stornorechnung" if inv.get("storno_von") else "Rechnung"
    if sprache_von(inv) == "en":
        art = {"Angebot": "Quotation", "Stornorechnung": "Cancellation", "Rechnung": "Invoice"}[art]
    return f"{art}_{_nr(inv['nummer'])}" + (f"_{suffix}" if suffix else "") + ".pdf"


def build_vertrag_pdf(inhalt, absender, unterschriften=None):
    """Booking-Vertrag (seit 1.13) aus der Struktur von vertraege.inhalt – Fußzeile wie Rechnung und Angebot."""
    pdf = InvoicePDF(absender, date.today().isoformat())
    pdf.add_page()
    epw = 210 - LEFT - RIGHT
    pdf.set_font("Body", "", 9)
    pdf.set_text_color(90)
    pdf.cell(epw * 0.65, 5, inhalt.get("kopf_links") or "")
    pdf.cell(epw * 0.35, 5, inhalt.get("kopf_rechts") or "", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0)
    pdf.ln(6)
    pdf.set_font("Body", "B", 18)
    pdf.cell(0, 9, inhalt.get("titel") or "DJ-Vertrag", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    for a in inhalt.get("abschnitte") or []:
        if pdf.get_y() > FOOTER_TOP - 40:          # Überschrift nie allein am Seitenende
            pdf.add_page()
        pdf.ln(3)
        pdf.set_font("Body", "B", BODY_PT)
        pdf.multi_cell(0, 6, a["titel"], new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Body", "", BODY_PT - 0.5)
        if a.get("text"):
            for absatz in a["text"].split("\n\n"):
                pdf.multi_cell(0, 5, absatz, markdown=bool(a.get("fett")), align="L", new_x="LMARGIN", new_y="NEXT")
                pdf.ln(1)
        for links, rechts in a.get("tabelle") or []:
            y = pdf.get_y()
            pdf.set_xy(LEFT, y)
            pdf.cell(34, 5, links)
            pdf.set_xy(LEFT + 34, y)
            pdf.multi_cell(epw - 34, 5, rechts, new_x="LMARGIN", new_y="NEXT")
    if inhalt.get("anlagen"):
        pdf.ln(3)
        pdf.set_font("Body", "", BODY_PT - 1.5)
        pdf.multi_cell(0, 5, "Anlage" + ("n" if len(inhalt["anlagen"]) > 1 else "") + ": " + ", ".join(inhalt["anlagen"])
                       + " (Bestandteil dieses Vertrags)", new_x="LMARGIN", new_y="NEXT")
    if pdf.get_y() > FOOTER_TOP - 38:
        pdf.add_page()
    pdf.ln(22)
    y = pdf.get_y()
    breite = (epw - 14) / 2
    pdf.set_draw_color(60)
    pdf.set_line_width(0.2)
    pdf.set_font("Body", "", 9)
    texte = [inhalt.get("unterschrift_links"), inhalt.get("unterschrift_rechts")]
    if unterschriften:   # seit 1.16: vor Ort auf dem Gerät unterschrieben – beide Unterschriften über den Linien
        texte = [f"{unterschriften['datum']} · Unterschrift Veranstalter", f"{unterschriften['datum']} · Unterschrift DJ"]
    for i, text in enumerate(texte):
        x = LEFT + i * (breite + 14)
        if unterschriften:
            pfad = unterschriften["kunde" if i == 0 else "dj"]
            try:
                from PIL import Image
                with Image.open(pfad) as b:
                    hoehe = 16
                    w = min(breite - 4, hoehe * b.width / max(b.height, 1))
                    hoehe = w * b.height / max(b.width, 1)
                pdf.image(pfad, x=x + 2, y=y - hoehe - 1, w=w, h=hoehe)
            except OSError:
                pass
        pdf.line(x, y, x + breite, y)
        pdf.set_xy(x, y + 1)
        pdf.multi_cell(breite, 4.5, text or "")
    pdf.set_xy(LEFT, y + 14)
    pdf.set_text_color(90)
    pdf.multi_cell(0, 4.5, inhalt.get("fuss") or "", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0)
    return bytes(pdf.output())
