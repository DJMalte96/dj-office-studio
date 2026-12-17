"""Seit 1.19.6: Wählbare PDF-Stile für Rechnungen, Angebote und Mahnungen – „klassisch“ (Serifen, Doppellinie),
„kraeftig“ (dunkler Balken) und „farbig“ (Seitenstreifen), jeweils mit eigener Akzentfarbe und optionalem Logo.
Der bisherige Stil („bisher“) bleibt in pdf.py. Schriften: Inter und Libre Baskerville (SIL OFL, static/fonts)."""
import io
from datetime import date
import os
import re

from fpdf import FPDF

import pdf as basis

STILE = ("bisher", "klassisch", "kraeftig", "farbig")
STANDARD_AKZENT = {"klassisch": "#8a6d3b", "kraeftig": "#c9a227", "farbig": "#2f7d6d"}
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "fonts")

L, R = 22.0, 20.0
W = 210 - L - R
FUSS = 266.0                 # Oberkante der Fußzeile
UNTEN = FUSS - 4             # bis hierhin darf Inhalt stehen
TINTE, GRAU, HELL, LINIE = (28, 31, 35), (100, 105, 113), (138, 143, 150), (222, 224, 228)
WEISS = (255, 255, 255)

EN = {"Rechnung Nr.": "Invoice No.", "Angebot Nr.": "Quotation No.", "Storno Nr.": "Cancellation No.", "Datum": "Date",
      "Leistungsdatum": "Date of service", "Gültig bis": "Valid until", "Rechnung vom": "Invoice date", "Rechnung": "Invoice", "Zahlbar bis": "Payable by",
      "Pos.": "No.", "Leistung": "Service", "Betrag": "Amount", "Zahlung": "Payment", "Empfänger": "Account holder",
      "IBAN": "IBAN", "Verwendungszweck": "Reference", "Kontakt": "Contact", "Bankverbindung": "Bank details", "Steuer": "Tax",
      "Mit der Banking-App scannen": "Scan with your banking app", "Gesamt offen": "Total due", "Noch offen": "Still due",
      "Offener Betrag": "Amount due", "Gesamtbetrag": "Total amount", "Nettobetrag": "Net amount", "Restbetrag": "Balance due",
      "Steuernr.": "Tax no.", "Seite": "Page", "von": "of"}


def tr(text, s):
    return EN.get(text, basis.tr(text, s)) if s == "en" else text


# ---------- Farben ----------

def rgb(h):
    h = (h or "").strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError("keine Farbe")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lum(c):
    def k(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (k(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mischen(c, ziel, anteil):
    return tuple(round(x + (z - x) * anteil) for x, z in zip(c, ziel))


def lesbar(c, hintergrund, mindest=3.0):
    """Farbe so weit abdunkeln bzw. aufhellen, dass sie als Schrift auf dem Hintergrund lesbar ist (z. B. helles Gelb auf Weiß)."""
    ziel = TINTE if _lum(hintergrund) > 0.4 else WEISS
    for i in range(21):
        f = mischen(c, ziel, i / 20)
        if kontrast(f, hintergrund) >= mindest:
            return f
    return ziel


def akzent_von(absender, stil):
    try:
        return rgb(absender.get("pdf_akzent"))
    except ValueError:
        return rgb(STANDARD_AKZENT[stil])


def geld(x, s="de"):
    x = round(float(x or 0), 2)
    if s == "en":
        return ("−" if x < 0 else "") + f"EUR {abs(x):,.2f}"
    t = f"{abs(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if x < 0 else "") + f"{t} €"


# ---------- Dokument ----------

class StilPDF(FPDF):
    def __init__(self, absender, stil, beleg_datum, kleinunternehmer, sprache, logo=None, seitenzahl=False):
        super().__init__(format="A4", unit="mm")
        self.a, self.stil, self.s, self.beleg_datum = absender, stil, sprache, beleg_datum
        self.kleinunternehmer = absender.get("kleinunternehmer") if kleinunternehmer is None else kleinunternehmer
        self.akz = akzent_von(absender, stil)
        self.akz_text = lesbar(self.akz, WEISS)
        self.logo, self.seitenzahl = logo, seitenzahl
        for stil_k, datei in (("", "Inter-Regular"), ("B", "Inter-SemiBold")):
            self.add_font("Inter", stil_k, os.path.join(FONTS, f"{datei}.ttf"))
        self.add_font("InterM", "", os.path.join(FONTS, "Inter-Medium.ttf"))
        self.add_font("Serif", "", os.path.join(FONTS, "LibreBaskerville-Regular.ttf"))
        self.add_font("Serif", "I", os.path.join(FONTS, "LibreBaskerville-Italic.ttf"))
        self.set_margins(L, 18, R)
        self.set_auto_page_break(False)
        self.alias_nb_pages()
        self.set_title(absender.get("name") or "")
        self.set_author(absender.get("name") or "")

    # kleine Helfer
    def text(self, x, y, w, h, t, f=("Inter", "", 9.5), c=TINTE, align="L", sperr=0.0):
        self.set_xy(x, y)
        self.set_font(*f)
        self.set_text_color(*c)
        self.set_char_spacing(sperr)
        self.cell(w, h, t or "", align=align)
        self.set_char_spacing(0)

    def absatz(self, x, y, w, h, t, f=("Inter", "", 9.5), c=TINTE):
        """Mehrzeiliger Text → Unterkante."""
        self.set_xy(x, y)
        self.set_font(*f)
        self.set_text_color(*c)
        self.multi_cell(w, h, t or "", align="L", new_x="LMARGIN", new_y="NEXT")
        return self.get_y()

    def hoehe(self, w, h, t, f=("Inter", "", 9.5)):
        self.set_font(*f)
        return len(self.multi_cell(w, h, t or "", dry_run=True, output="LINES")) * h

    def label(self, x, y, t, w=40, align="L", c=HELL):
        self.text(x, y, w, 3.5, tr(t, self.s).upper(), ("Inter", "B", 6.4), c, align, 0.7)

    def oben(self):
        """Erste freie Zeile auf Folgeseiten."""
        return 24 if self.stil == "kraeftig" else 20

    def platz(self, y, h):
        """Passt ein Block der Höhe h noch auf die Seite? Sonst neue Seite → neue y-Position."""
        if y + h <= UNTEN:
            return y
        self.add_page()
        return self.oben()

    def header(self):
        if self.stil == "farbig":
            self.set_fill_color(*self.akz)
            self.rect(0, 0, 7, 297, style="F")
        elif self.stil == "kraeftig" and self.page_no() > 1:
            self.set_fill_color(*TINTE)
            self.rect(0, 0, 210, 10, style="F")
            self.set_fill_color(*self.akz)
            self.rect(0, 10, 210, 0.8, style="F")
        elif self.stil == "klassisch" and self.page_no() > 1:
            self.set_draw_color(*self.akz)
            self.set_line_width(0.4)
            self.line(L, 12, 210 - R, 12)

    def footer(self):
        a, s = self.a, self.s
        if self.stil == "kraeftig":
            self.set_fill_color(*mischen(TINTE, WEISS, 0.95))
            self.rect(0, FUSS - 3, 210, 297 - FUSS + 3, style="F")
        else:
            self.set_draw_color(*LINIE)
            self.set_line_width(0.2)
            self.line(L, FUSS, 210 - R, FUSS)
        kontakt = " · ".join(x for x in (a.get("telefon"),) if x)
        steuer = [*([f"{tr('Steuernr.', s)} {a['steuernummer']}"] if a.get("steuernummer") else []),
                  *([f"{basis.tr('USt-IdNr.', s)} {a['ust_idnr']}"] if a.get("ust_idnr") else []),
                  *(basis.hinweis19(self.beleg_datum, s) if self.kleinunternehmer else [])]
        spalten = [("Kontakt", [a.get("name"), a.get("strasse"), a.get("plz_ort"), kontakt]),
                   ("Bankverbindung", [a.get("bank_name"), f"IBAN {a['iban']}" if a.get("iban") else "",
                                       f"BIC {a['bic']}" if a.get("bic") else ""]),
                   ("Steuer", steuer)]
        b = W / 3
        for i, (titel, zeilen) in enumerate(spalten):
            zeilen = [z for z in zeilen if z]
            if not zeilen:
                continue
            self.label(L + i * b, FUSS + 3, titel, b)
            for j, z in enumerate(zeilen[:5]):
                self.text(L + i * b, FUSS + 7.2 + j * 3.6, b - 2, 3.6, z, ("Inter", "", 7.3), GRAU)
        if self.seitenzahl:
            self.text(L, 290, W, 3, f"{tr('Seite', s)} {self.page_no()} {tr('von', s)} {{nb}}", ("Inter", "", 6.5), HELL, "R")


def _logo_bild(daten):
    """(Bild, Breite/Höhe) – das Logo kommt schon als geprüftes PNG aus der Datenbank."""
    from PIL import Image
    with Image.open(io.BytesIO(daten)) as b:
        return io.BytesIO(daten), b.width / b.height


def _logo(pdf, x, y, h, max_w, rechts=False):
    if not pdf.logo:
        return 0
    bild, verh = _logo_bild(pdf.logo)
    w = min(max_w, h * verh)
    h = w / verh
    pdf.image(bild, x - w if rechts else x, y, w=w, h=h)
    return w


# ---------- Bausteine ----------

def _empfaenger(pdf, kunde):
    a = pdf.a
    pdf.text(L, 46, 110, 3, " · ".join(x for x in (a.get("name"), a.get("strasse"), a.get("plz_ort")) if x), ("Inter", "", 6.8), HELL)
    plz_ort = " ".join(x for x in (kunde.get("plz"), kunde.get("ort")) if x)
    y = 52
    for z in (kunde.get("name"), kunde.get("zusatz"), kunde.get("strasse"), plz_ort):
        if z:
            pdf.text(L, y, 95, 5.2, z, ("Inter", "", 10.5))
            y += 5.2


def _eckdaten_rechts(pdf, daten, y=52):
    x0 = 210 - R - 64
    for lab, wert in daten:
        if pdf.stil == "klassisch":
            pdf.text(x0, y, 30, 4.5, tr(lab, pdf.s), ("Serif", "I", 8.8), GRAU)
            pdf.text(x0 + 26, y, 38, 4.5, wert, ("Inter", "", 9.2), TINTE, "R")
            y += 6
        else:
            pdf.label(x0, y + 0.6, lab, 32)
            pdf.text(x0 + 26, y, 38, 4.5, wert, ("InterM", "", 9), TINTE, "R")
            y += 6.6


def _kopf(pdf, titel, daten, kunde, einleitung):
    """Erste Seite: Kopf je Stil, Empfänger, Eckdaten, Titel, Einleitung → y für die Tabelle."""
    s = pdf.s
    if pdf.stil == "klassisch":
        if pdf.logo:
            bild, verh = _logo_bild(pdf.logo)
            w = min(50, 16 * verh)
            pdf.image(bild, 105 - w / 2, 13, w=w, h=w / verh)
            linie_y = 33
        else:
            linie_y = 24
        pdf.set_draw_color(*pdf.akz)
        pdf.set_line_width(0.5)
        pdf.line(L, linie_y, 210 - R, linie_y)
        pdf.set_line_width(0.15)
        pdf.line(L, linie_y + 1.4, 210 - R, linie_y + 1.4)
        _empfaenger(pdf, kunde)
        _eckdaten_rechts(pdf, daten)
        pdf.text(L, 86, W, 12, titel, ("Serif", "", 26))
        unten = pdf.absatz(L, 99, W, 5, einleitung, ("Serif", "I", 10), GRAU)
        return unten + 6
    if pdf.stil == "kraeftig":
        pdf.set_fill_color(*TINTE)
        pdf.rect(0, 0, 210, 34, style="F")
        pdf.set_fill_color(*pdf.akz)
        pdf.rect(0, 34, 210, 1.2, style="F")
        x = L
        if pdf.logo:
            bild, verh = _logo_bild(pdf.logo)
            w = min(40, 16 * verh)
            pdf.set_fill_color(*WEISS)
            pdf.rect(L - 2, 7, w + 4, w / verh + 4, style="F", round_corners=True, corner_radius=1.5)
            pdf.image(bild, L, 9, w=w, h=w / verh)
            x = L + w + 7
        pdf.text(x, 12.5, 120, 10, titel.upper(), ("Inter", "B", 19 if len(titel) < 14 else 15), WEISS, sperr=2.6)
        hell = lesbar(pdf.akz, TINTE, 4.5)
        pdf.text(210 - R - 60, 12, 60, 4, tr(daten[0][0], s).upper(), ("Inter", "B", 6.5), mischen(TINTE, WEISS, 0.55), "R", 0.7)
        pdf.text(210 - R - 60, 16.5, 60, 7, daten[0][1], ("Inter", "B", 14), hell, "R")
        _empfaenger(pdf, kunde)
        _eckdaten_rechts(pdf, daten[1:])
        unten = pdf.absatz(L, 90, W, 5.2, einleitung, ("Inter", "", 10), GRAU)
        return unten + 6
    # farbig
    if pdf.logo:
        _logo(pdf, 210 - R, 14, 16, 45, rechts=True)
    _empfaenger(pdf, kunde)
    pdf.text(L, 78, W, 12, titel, ("Inter", "B", 25), pdf.akz_text)
    kw = (W - 3 * (len(daten) - 1)) / len(daten)
    flaeche = mischen(pdf.akz, WEISS, 0.9)
    for i, (lab, wert) in enumerate(daten):
        x = L + i * (kw + 3)
        pdf.set_fill_color(*flaeche)
        pdf.rect(x, 91.5, kw, 13, style="F", round_corners=True, corner_radius=1.8)
        pdf.label(x + 4, 94, lab, kw - 8, c=lesbar(pdf.akz, flaeche, 3.5))
        pdf.text(x + 4, 98.5, kw - 8, 4.5, wert, ("InterM", "", 9.5))
    unten = pdf.absatz(L, 108, W, 5, einleitung, ("Inter", "", 10), GRAU)
    return unten + 5


SPALTEN = (10, W - 10 - 28 - 34, 28, 34)


def _tabellenkopf(pdf, y, titel):
    xs = [L, L + SPALTEN[0], L + SPALTEN[0] + SPALTEN[1], L + SPALTEN[0] + SPALTEN[1] + SPALTEN[2]]
    if pdf.stil == "kraeftig":
        pdf.set_fill_color(*mischen(TINTE, WEISS, 0.93))
        pdf.rect(L, y - 2.5, W, 8.5, style="F")
    for i, (t, al) in enumerate(zip(titel, "LLLR")):
        einzug = 2 if pdf.stil == "kraeftig" and i in (0, 3) else 0
        pdf.label(xs[i] + (einzug if i == 0 else 0), y, t, SPALTEN[i] - (einzug if i == 3 else 0), al,
                  GRAU if pdf.stil == "kraeftig" else HELL)
    y += 6 if pdf.stil == "kraeftig" else 5.5
    if pdf.stil != "kraeftig":
        pdf.set_draw_color(*TINTE)
        pdf.set_line_width(0.35)
        pdf.line(L, y, 210 - R, y)
    return y, xs


def _tabelle(pdf, y, titel, zeilen, eng=False):
    """zeilen: [{nr, titel, unter, datum, betrag}] – bricht bei Bedarf auf die nächste Seite um (mit Tabellenkopf).
    eng (Preisblatt, seit 1.26): weniger Abstand je Zeile."""
    oben, unten_pad = (1.7, 1.9) if eng else (2.7, 2.9)
    y, xs = _tabellenkopf(pdf, y, titel)
    zebra = mischen(pdf.akz, WEISS, 0.95) if pdf.stil == "farbig" else None
    einzug = 2 if pdf.stil in ("kraeftig", "farbig") else 0
    tw = SPALTEN[1] - 4
    for n, z in enumerate(zeilen, 1):
        h_titel = pdf.hoehe(tw, 5, z["titel"], ("InterM", "", 10))
        h_unter = pdf.hoehe(tw, 4.3, z.get("unter"), ("Inter", "", 8.5)) if z.get("unter") else 0
        h = oben + h_titel + h_unter + unten_pad
        if y + h > UNTEN:
            pdf.add_page()
            y, xs = _tabellenkopf(pdf, pdf.oben() + 2, titel)
        if zebra and n % 2 == 0:
            pdf.set_fill_color(*zebra)
            pdf.rect(L, y, W, h, style="F")
        y0 = y + oben
        if z.get("nr"):
            nr_farbe = pdf.akz_text if pdf.stil in ("klassisch", "farbig") else HELL
            pdf.text(xs[0] + einzug, y0, 10, 5, z["nr"], ("Inter", "", 9), nr_farbe)
        unten = pdf.absatz(xs[1], y0, tw, 5, z["titel"], ("InterM", "", 10) if not z.get("fett") else ("Inter", "B", 10))
        if z.get("unter"):
            pdf.absatz(xs[1], unten, tw, 4.3, z["unter"], ("Inter", "", 8.5), GRAU)
        pdf.text(xs[2], y0, 28, 5, z.get("datum") or "", ("Inter", "", 9.3), GRAU)
        pdf.text(xs[3], y0, SPALTEN[3] - einzug, 5, z.get("betrag") or "", ("InterM", "", 10), TINTE, "R")
        y += h
        if not zebra:
            pdf.set_draw_color(*LINIE)
            pdf.set_line_width(0.2)
            pdf.line(L, y, 210 - R, y)
    if pdf.stil == "farbig":
        pdf.set_draw_color(*pdf.akz)
        pdf.set_line_width(0.5)
        pdf.line(L, y, 210 - R, y)
    return y


def _summen(pdf, y, zwischen, text, betrag, hinweis=""):
    """Zwischenzeilen (Netto, Umsatzsteuer …) rechtsbündig, dann der hervorgehobene Gesamtbetrag; links ein Hinweis."""
    s = pdf.s
    h = len(zwischen) * 5.5 + 18
    y = pdf.platz(y + 3, h)
    rx, rw = 210 - R - 82, 82
    for t, b in zwischen:
        pdf.text(rx, y, 50, 5, t, ("Inter", "", 9.3), GRAU)
        pdf.text(rx + 40, y, rw - 40 - (2 if pdf.stil != "klassisch" else 0), 5, geld(b, s), ("InterM", "", 9.5), TINTE, "R")
        y += 5.5
    y += 1.5 if zwischen else 1
    if hinweis:
        pdf.absatz(L, y + (5 if pdf.stil != "klassisch" else 1.5), rx - L - 8, 3.8, hinweis, ("Inter", "", 7.6), GRAU)
    if pdf.stil == "klassisch":
        pdf.text(rx, y, 40, 6, text, ("Serif", "I", 11), TINTE)
        pdf.text(rx + 30, y - 0.5, rw - 30, 7, geld(betrag, s), ("Serif", "", 14.5), TINTE, "R")
        pdf.set_draw_color(*TINTE)
        pdf.set_line_width(0.3)
        pdf.line(rx, y + 8.5, 210 - R, y + 8.5)
        pdf.set_line_width(0.15)
        pdf.line(rx, y + 9.6, 210 - R, y + 9.6)
        return y + 14
    if pdf.stil == "kraeftig":
        pdf.set_fill_color(*TINTE)
        pdf.rect(rx, y, rw, 16, style="F")
        pdf.text(rx + 6, y + 5.2, 40, 6, text.upper(), ("Inter", "B", 7), mischen(TINTE, WEISS, 0.6), sperr=0.8)
        pdf.text(rx + 28, y + 4, rw - 34, 8, geld(betrag, s), ("Inter", "B", 15), WEISS, "R")
        return y + 21
    pdf.text(rx, y + 2.6, 40, 5, text, ("InterM", "", 10), GRAU)
    pdf.text(rx + 26, y, rw - 28, 9, geld(betrag, s), ("Inter", "B", 17), pdf.akz_text, "R")
    return y + 14


def _zahlungskarte(pdf, y, text, konto, qr, verwendung):
    """Karte mit Zahlungstext, darunter Empfänger/IBAN/Verwendungszweck und rechts der GiroCode."""
    s = pdf.s
    q = 25 if qr else 0
    tw = W - 14 - (q + 12 if qr else 0)
    h_text = pdf.hoehe(tw, 4.8, text, ("Inter", "", 9.5))
    zeilen = [("Empfänger", pdf.a.get("kontoinhaber") or pdf.a.get("name")), ("IBAN", pdf.a.get("iban")),
              ("Verwendungszweck", verwendung)] if konto and pdf.a.get("iban") else []
    h = max(11 + h_text + (3 + len(zeilen) * 4.6 if zeilen else 0) + 5, (q + 11) if qr else 0)
    y = pdf.platz(y, h)
    if pdf.stil == "klassisch":
        pdf.set_draw_color(*LINIE)
        pdf.set_line_width(0.25)
        pdf.rect(L, y, W, h, style="D", round_corners=True, corner_radius=2.5)
    else:
        flaeche = mischen(TINTE, WEISS, 0.95) if pdf.stil == "kraeftig" else mischen(pdf.akz, WEISS, 0.94)
        pdf.set_fill_color(*flaeche)
        pdf.rect(L, y, W, h, style="F", round_corners=True, corner_radius=2.5)
    pdf.label(L + 7, y + 6, "Zahlung")
    yy = pdf.absatz(L + 7, y + 11, tw, 4.8, text, ("Inter", "", 9.5)) + 3
    for lab, wert in zeilen:
        pdf.label(L + 7, yy + 0.4, lab, 34)
        pdf.text(L + 40, yy, tw - 33, 4, wert, ("InterM", "", 8.8))
        yy += 4.6
    if qr:
        qx, qy = 210 - R - q - 6, y + 5
        pdf.set_fill_color(*WEISS)
        pdf.rect(qx - 1.5, qy - 1.5, q + 3, q + 3, style="F")
        _qr(pdf, qr, qx, qy, q)
        pdf.text(qx - 6, qy + q + 1.8, q + 12, 3, tr("Mit der Banking-App scannen", s), ("Inter", "", 6.3), GRAU, "C")
    return y + h


def _qr(pdf, daten, x, y, q):
    import segno
    m = [list(z) for z in segno.make(daten, error="m", micro=False).matrix_iter(border=0)]
    mod = q / len(m)
    pdf.set_fill_color(*TINTE)
    for r, z in enumerate(m):
        c = 0
        while c < len(z):
            if z[c]:
                s0 = c
                while c < len(z) and z[c]:
                    c += 1
                pdf.rect(x + s0 * mod, y + r * mod, (c - s0) * mod + 0.01, mod + 0.01, style="F")
            else:
                c += 1


def _text(pdf, y, t, f=("Inter", "", 9.5), c=GRAU, abstand=2.5, h=4.8):
    if not t:
        return y
    y = pdf.platz(y, pdf.hoehe(W, h, t, f))
    return pdf.absatz(L, y, W, h, t, f, c) + abstand


def _gruss(pdf, y):
    y = pdf.platz(y, 13)
    f = ("Serif", "I", 10.5) if pdf.stil == "klassisch" else ("Inter", "", 10)
    pdf.text(L, y, W, 5, basis.tr("Mit freundlichen Grüßen", pdf.s), f, GRAU)
    pdf.text(L, y + 7.5, W, 5, pdf.a.get("name") or "", ("InterM", "", 10.5), TINTE)


def _zweimal(bauen):
    """Seitenzahlen nur bei mehreren Seiten: erst ohne bauen, bei mehr als einer Seite noch einmal mit."""
    pdf = bauen(False)
    if pdf.page_no() > 1:
        pdf = bauen(True)
    return bytes(pdf.output())


def _ust_hinweis(pdf):
    return " ".join(basis.hinweis19(pdf.beleg_datum, pdf.s)) if pdf.kleinunternehmer else ""


# ---------- Rechnung / Angebot ----------

def rechnung(inv, absender, logo=None):
    stil = absender.get("pdf_stil")
    angebot = inv.get("art") == "angebot"
    storno = inv.get("storno_zu")
    s = basis.sprache_von(inv)
    en = s == "en"
    art = None if angebot or storno else inv.get("rechnungsart")
    titel = basis.tr("Angebot" if angebot else "Stornorechnung" if storno else "Anzahlungsrechnung" if art == "anzahlung"
                     else "Schlussrechnung" if art == "schluss" else "Rechnung", s)
    if angebot:
        einleitung = "Vielen Dank für Ihre Anfrage. Gerne biete ich Ihnen folgende Leistungen an:"
    elif storno:
        einleitung = (f"I hereby cancel invoice No. {storno['nummer']} dated {basis.fmt_date_lang(storno['datum'], s)} in full:" if en
                      else f"Hiermit storniere ich die Rechnung Nr. {storno['nummer']} vom {basis.fmt_date_lang(storno['datum'])} vollständig:")
    elif art == "anzahlung":
        einleitung = "Wie vereinbart stelle ich Ihnen folgende Anzahlung in Rechnung:"
    elif art == "schluss":
        einleitung = "Gemäß Ihrem Auftrag stelle ich abzüglich der geleisteten Anzahlung wie folgt in Rechnung:"
    else:
        einleitung = "Gemäß Ihrem Auftrag stelle ich wie folgt in Rechnung:"
    einleitung = basis.tr(einleitung, s)
    erstes = next((p.get("lieferdatum") for p in inv["positionen"] if p.get("lieferdatum")), None)
    daten = [("Angebot Nr." if angebot else "Rechnung Nr.", str(inv["nummer"])), ("Datum", basis.fmt_date_lang(inv["datum"], s))]
    if angebot and inv.get("gueltig_bis"):
        daten.append(("Gültig bis", basis.fmt_date_lang(inv["gueltig_bis"], s)))
    elif storno:
        daten.append(("Rechnung vom", basis.fmt_date_lang(storno["datum"], s)))
    elif erstes:
        daten.append(("Leistungsdatum", basis.fmt_date_lang(erstes, s)))

    zeilen, netto = [], 0.0
    for n, p in enumerate([p for p in inv["positionen"] if not p.get("optional")], 1):   # Wahl-Positionen: unter den Summen
        preis = float(p.get("preis") or 0)
        netto += preis
        b = (basis.position_en(p.get("beschreibung")) if en else p.get("beschreibung")) or ""
        kopf, _, rest = b.partition(" – ")
        zeilen.append({"nr": f"{n:02d}", "titel": kopf, "unter": rest.replace(" – ", " · "),
                       "datum": basis.fmt_date_lang(p.get("lieferdatum"), s) if p.get("lieferdatum") else "", "betrag": geld(preis, s)})
    satz = inv.get("ust_satz")
    zwischen, gesamt = [], round(netto, 2)
    if satz:
        ust = round(netto * float(satz) / 100, 2)
        zwischen = [(basis.tr("Nettobetrag", s), netto),
                    (f"plus {basis.fmt_satz(satz).replace(',', '.')} VAT" if en else f"zzgl. {basis.fmt_satz(satz)} USt.", ust)]
        gesamt = round(netto + ust, 2)
    summe_text = tr("Restbetrag" if art == "schluss" else "Gesamtbetrag", s)

    def bauen(seitenzahl):
        pdf = StilPDF(absender, stil, inv.get("datum"), inv.get("kleinunternehmer"), s, logo, seitenzahl)
        pdf.add_page()
        y = _kopf(pdf, titel, daten, inv["kunde"], einleitung)
        y = _tabelle(pdf, y, ("Pos.", "Leistung", "Datum", "Betrag"), zeilen)
        y = _summen(pdf, y, zwischen, summe_text, gesamt, _ust_hinweis(pdf) if not satz else "")
        wahl = basis.wahl_zeilen(inv, s, lambda x: geld(x, s))
        if wahl:
            y = _text(pdf, y + 2, wahl[0], ("InterM", "", 9.8), TINTE, 1)
            y = _text(pdf, y, "\n".join(wahl[1:]), c=TINTE)
        ort = inv.get("veranstaltungsort")
        if ort:
            teile = [ort.get("name"), ort.get("strasse"), " ".join(x for x in (ort.get("plz"), ort.get("ort")) if x)]
            y = _text(pdf, y + 2, basis.tr("Veranstaltungsort: ", s) + ", ".join(t for t in teile if t), c=TINTE)
        y += 5
        if angebot:
            if inv.get("gueltig_bis"):
                y = _text(pdf, y, f"This quotation is valid until {basis.fmt_date_lang(inv['gueltig_bis'], s)}." if en
                          else f"Dieses Angebot ist gültig bis zum {basis.fmt_date_lang(inv['gueltig_bis'])}.", ("InterM", "", 9.8), TINTE, 3)
            y = _text(pdf, y, inv.get("hinweise"), abstand=3)
            y = _text(pdf, y, basis.zahlungstext(inv, en), abstand=3)
            y = _text(pdf, y + 3, basis.tr("Ich freue mich auf Ihre Rückmeldung und stehe für Rückfragen gerne zur Verfügung.", s),
                      ("Inter", "", 10), TINTE, 6)
        elif storno:
            y = _text(pdf, y, f"Invoice No. {storno['nummer']} is hereby cancelled. Any amount already paid will be refunded." if en
                      else f"Die Rechnung Nr. {storno['nummer']} ist damit aufgehoben. Ein bereits gezahlter Betrag wird erstattet.",
                      ("Inter", "", 10), TINTE, 6)
        else:
            text = basis.zahlungstext(inv, en)
            qr = basis.girocode_fuer_rechnung({**inv, "gesamt": gesamt}, absender)
            ohne = bool(basis._OHNE_ZAHLUNG.search(inv.get("zahlungsbedingung") or ""))
            if text or qr:
                y = _zahlungskarte(pdf, y, text, not ohne, qr, f"{'Invoice' if en else 'Rechnung'} {inv['nummer']}") + 5
            y = pdf.platz(y, 21)       # Dank und Gruß zusammen
            y = _text(pdf, y, basis.tr("Vielen Dank für Ihren Auftrag!", s), ("InterM", "", 10), TINTE, 3)
        _gruss(pdf, y)
        return pdf

    return _zweimal(bauen)


# ---------- Mahnung ----------

def mahnung(inv, mahn, absender, faellig_iso=None, logo=None):
    stil = absender.get("pdf_stil")
    stufe = mahn["stufe"]
    s = basis.sprache_von(inv)
    en = s == "en"
    titel = basis.tr(basis.MAHNSTUFEN[stufe], s)
    einleitung = basis.MAHN_EINLEITUNG_EN[stufe] if en else {
        1: "sicher ist es Ihrer Aufmerksamkeit entgangen: Für die folgende Rechnung konnte ich bisher keinen Zahlungseingang feststellen.",
        2: "leider konnte ich für die folgende Rechnung trotz Zahlungserinnerung noch keinen Zahlungseingang feststellen.",
        3: "trotz Zahlungserinnerung und Mahnung ist die folgende Rechnung weiterhin nicht beglichen.",
    }[stufe]
    einleitung = ("Hello,\n\n" if en else "Guten Tag,\n\n") + einleitung
    daten = [("Rechnung Nr.", str(inv["nummer"])), ("Datum", basis.fmt_date_lang(mahn["datum"], s)),
             ("Zahlbar bis", basis.fmt_date_lang(mahn["frist"], s))]
    z = mahn.get("zins") if (mahn.get("zinsen") or mahn.get("pauschale")) else None
    summe = basis.mahnung_summe(inv, mahn)
    zeilen = [{"titel": f"{'Invoice No.' if en else 'Rechnung Nr.'} {inv['nummer']}",
               "unter": (f"due since {basis.fmt_date_lang(faellig_iso, s)}" if en else f"fällig seit {basis.fmt_date_lang(faellig_iso)}")
               if faellig_iso else "", "datum": basis.fmt_date_lang(inv["datum"], s), "betrag": geld(inv["gesamt"], s)}]
    teil = basis._zahlungen_bis(inv, mahn)
    for tz in teil:
        zeilen.append({"titel": f"less part payment of {basis.fmt_date_lang(tz['datum'], s)}" if en
                       else f"abzüglich Teilzahlung vom {basis.fmt_date_lang(tz['datum'])}", "betrag": geld(-float(tz["betrag"]), s)})
    if z and mahn.get("zinsen"):
        zeilen.append({"titel": basis.zins_text(z, s), "datum": basis.fmt_date_lang(mahn["datum"], s), "betrag": geld(mahn["zinsen"], s)})
    if z and mahn.get("pauschale"):
        zeilen.append({"titel": "Late payment fee (§ 288 (5) BGB)" if en else "Verzugspauschale (§ 288 Abs. 5 BGB)",
                       "betrag": geld(mahn["pauschale"], s)})
    summe_text = tr("Gesamt offen" if z else "Noch offen" if teil else "Offener Betrag", s)
    qr = basis.girocode_daten(absender, summe, f"Rechnung {inv['nummer']}") \
        if not basis._OHNE_ZAHLUNG.search(inv.get("zahlungsbedingung") or "") else None
    bitte = (f"Please transfer the outstanding amount of {geld(summe, s)} by {basis.fmt_date_lang(mahn['frist'], s)} to the account below."
             if en else f"Bitte überweisen Sie den offenen Betrag von {geld(summe, s)} bis spätestens "
                        f"{basis.fmt_date_lang(mahn['frist'])} auf das unten genannte Konto.")
    if en:
        schluss = "If you have already made the payment, please disregard this letter."
        if stufe == 3:
            schluss = "This is the final reminder. If payment is not received by the deadline, I reserve the right to take further steps. " + schluss
    else:
        schluss = "Sollten Sie die Zahlung bereits veranlasst haben, betrachten Sie dieses Schreiben bitte als gegenstandslos."
        if stufe == 3:
            schluss = "Dies ist die letzte Mahnung. Geht der Betrag nicht fristgerecht ein, behalte ich mir weitere Schritte vor. " + schluss

    def bauen(seitenzahl):
        pdf = StilPDF(absender, stil, mahn.get("datum"), inv.get("kleinunternehmer"), s, logo, seitenzahl)
        pdf.add_page()
        y = _kopf(pdf, titel, daten, inv["kunde"], einleitung)
        y = _tabelle(pdf, y, ("", "Rechnung", "Datum", "Betrag"), zeilen)
        y = _summen(pdf, y, [], summe_text, summe) + 5
        y = _zahlungskarte(pdf, y, bitte, True, qr, f"{'Invoice' if en else 'Rechnung'} {inv['nummer']}") + 7
        y = pdf.platz(y, pdf.hoehe(W, 4.8, schluss, ("Inter", "", 9.8)) + 18)    # Schlusssatz und Gruß zusammen
        y = _text(pdf, y, schluss, ("Inter", "", 9.8), TINTE, 5)
        _gruss(pdf, y)
        return pdf

    return _zweimal(bauen)


# ---------- Preisblatt für Kunden (seit 1.26) ----------

def _kopf_blatt(pdf, titel, daten, einleitung):
    """Kompakter Kopf ohne Empfänger (Preisblatt) → y für die erste Tabelle."""
    a = pdf.a
    absender = " · ".join(x for x in (a.get("name"), a.get("strasse"), a.get("plz_ort")) if x)
    if pdf.stil == "kraeftig":
        pdf.set_fill_color(*TINTE)
        pdf.rect(0, 0, 210, 34, style="F")
        pdf.set_fill_color(*pdf.akz)
        pdf.rect(0, 34, 210, 1.2, style="F")
        x = L
        if pdf.logo:
            bild, verh = _logo_bild(pdf.logo)
            w = min(40, 16 * verh)
            pdf.set_fill_color(*WEISS)
            pdf.rect(L - 2, 7, w + 4, w / verh + 4, style="F", round_corners=True, corner_radius=1.5)
            pdf.image(bild, L, 9, w=w, h=w / verh)
            x = L + w + 7
        pdf.text(x, 12.5, 120, 10, titel.upper(), ("Inter", "B", 19 if len(titel) < 14 else 15), WEISS, sperr=2.6)
        pdf.text(x, 23, 120, 4, absender, ("Inter", "", 7.5), mischen(TINTE, WEISS, 0.55))
        _eckdaten_rechts(pdf, daten, 42)
        return pdf.absatz(L, 42, 105, 5.2, einleitung, ("Inter", "", 10), GRAU) + 10
    if pdf.stil == "klassisch":
        oben = 14
        if pdf.logo:
            bild, verh = _logo_bild(pdf.logo)
            w = min(50, 16 * verh)
            pdf.image(bild, 105 - w / 2, 13, w=w, h=w / verh)
            oben = 33
        else:
            oben = 24
        pdf.set_draw_color(*pdf.akz)
        pdf.set_line_width(0.5)
        pdf.line(L, oben, 210 - R, oben)
        pdf.set_line_width(0.15)
        pdf.line(L, oben + 1.4, 210 - R, oben + 1.4)
        pdf.text(L, oben + 8, W, 12, titel, ("Serif", "", 26))
        pdf.text(L, oben + 21, 120, 4, absender, ("Inter", "", 7.5), HELL)
        _eckdaten_rechts(pdf, daten, oben + 10)
        return pdf.absatz(L, oben + 29, W, 5, einleitung, ("Serif", "I", 10), GRAU) + 8
    # farbig
    if pdf.logo:
        _logo(pdf, 210 - R, 14, 16, 45, rechts=True)
    pdf.text(L, 16, 140, 12, titel, ("Inter", "B", 25), pdf.akz_text)
    pdf.text(L, 29, 140, 4, absender, ("Inter", "", 7.5), HELL)
    kw = (W - 3 * (len(daten) - 1)) / len(daten)
    flaeche = mischen(pdf.akz, WEISS, 0.9)
    for i, (lab, wert) in enumerate(daten):
        x = L + i * (kw + 3)
        pdf.set_fill_color(*flaeche)
        pdf.rect(x, 37, kw, 13, style="F", round_corners=True, corner_radius=1.8)
        pdf.label(x + 4, 39.5, lab, kw - 8, c=lesbar(pdf.akz, flaeche, 3.5))
        pdf.text(x + 4, 44, kw - 8, 4.5, wert, ("InterM", "", 9.5))
    return pdf.absatz(L, 55, W, 5, einleitung, ("Inter", "", 10), GRAU) + 5


def preisblatt(titel, jahr, abschnitte, hinweis, absender, logo=None, gueltig=None):
    """abschnitte: [{titel, zeilen: [{titel, unter, betrag}]}] – im Stil der Rechnungen (beim Stil „bisher“: klassisch)."""
    stil = absender.get("pdf_stil") if absender.get("pdf_stil") in ("klassisch", "kraeftig", "farbig") else "klassisch"
    heute = date.today().isoformat()
    ku = absender.get("kleinunternehmer")
    einleitung = "Meine Preise auf einen Blick – gerne schreibe ich Ihnen ein Angebot für Ihre Feier."
    kontakt = [x for x in (absender.get("telefon"), absender.get("mail_antwort_an") or absender.get("absender_email")) if x]
    if kontakt:
        einleitung += " Anfragen gerne an: " + " · ".join(kontakt)
    daten = [("Gültig", gueltig) if gueltig else ("Preise", str(jahr)), ("Stand", basis.fmt_date_lang(heute))]

    def bauen(seitenzahl):
        pdf = StilPDF(absender, stil, heute, ku, "de", logo, seitenzahl)
        pdf.add_page()
        y = _kopf_blatt(pdf, titel, daten, einleitung)
        for ab in abschnitte:
            y = pdf.platz(y, 30)
            y = _tabelle(pdf, y, ("", ab["titel"], "", "Preis"), ab["zeilen"], eng=True)
            y += 2.5
        steuer = "Alle Preise sind Endpreise – ohne Umsatzsteuer (Kleinunternehmer nach § 19 UStG)." if ku else \
            f"Alle Preise zzgl. {absender.get('ust_satz') or 19} % Umsatzsteuer."
        y = _text(pdf, y + 1, steuer, abstand=2)
        _text(pdf, y, hinweis, c=TINTE, abstand=3)
        return pdf

    return _zweimal(bauen)
