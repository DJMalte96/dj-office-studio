"""Erfundene Belege für die Erkennung von Lieferant, Artikeln und Kategorie (seit 1.19.3). Alle Namen, Adressen und
Nummern sind ausgedacht; Domains enden auf .example."""
from email.message import EmailMessage

ICH = {"name": "Max Beispiel", "strasse": "Plattenweg 7", "plz_ort": "12345 Musterstadt", "absender_email": "max@beispiel-dj.example"}


def pdf(zeilen, spalten=None):
    """zeilen: Texte untereinander; spalten: Liste von Tabellenzeilen (Zellen nebeneinander)."""
    from fpdf import FPDF
    p = FPDF()
    p.add_page()
    p.set_font("Helvetica", size=9)
    for z in zeilen:
        if isinstance(z, (list, tuple)):
            breiten = [80, 25, 35, 35][:len(z)]
            for zelle, b in zip(z, breiten):
                p.cell(b, 5, zelle)
            p.ln(5)
        else:
            p.cell(0, 5, z, new_x="LMARGIN", new_y="NEXT")
    return bytes(p.output())


def technik_rechnung(datum="14.11.2026"):
    return pdf([
        "Klangwerk Beispiel GmbH · Tonstraße 5 · 54321 Hallstadt",
        "Herrn", "Max Beispiel", "Plattenweg 7", "12345 Musterstadt",
        "Rechnung Nr. KW-2026-0815", f"Rechnungsdatum: {datum}", "Kundennummer: 47110",
        ["Artikel", "Menge", "Einzelpreis", "Gesamt"],
        ["XLR-Kabel 10 m", "2", "23,02 EUR", "46,04 EUR"],
        ["Mikrofonstativ mit Galgen", "1", "29,90 EUR", "29,90 EUR"],
        ["Versandkosten", "1", "4,90 EUR", "4,90 EUR"],
        "Gesamtbetrag 80,84 EUR", "darin enthalten 19 % MwSt. 12,91 EUR",
        "Bankverbindung: Beispielbank AG · IBAN DE00 1234 5678 9012 3456 78",
        "Klangwerk Beispiel GmbH | Geschäftsführer: Tom Ton | Amtsgericht Hallstadt HRB 1234 | USt-IdNr. DE123456789",
        "www.klangwerk-beispiel.example",
    ])


def ohne_rechtsform():
    return pdf([
        "Lichttechnik Probe · Inh. Jana Probe · Lampenweg 2 · 11111 Leuchtdorf",
        "Max Beispiel", "Plattenweg 7", "12345 Musterstadt",
        "Rechnung 2026-031", "Datum: 03.03.2026",
        ["Pos. Bezeichnung", "Anzahl", "Preis", "Summe"],
        ["1 LED-Par 18x10W RGBW", "4", "89,00 EUR", "356,00 EUR"],
        ["2 DMX-Kabel 3-polig 5 m", "4", "7,50 EUR", "30,00 EUR"],
        "Summe 386,00 EUR", "Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.",
        "Lichttechnik Probe · Tel. 0123 456789 · info@lichttechnik-probe.example",
    ])


def teuer():
    return pdf([
        "Beschallung Muster KG · Bassweg 1 · 22222 Tieftonhausen",
        "Max Beispiel", "Plattenweg 7", "12345 Musterstadt",
        "RECHNUNG", "Rechnungsdatum 02.02.2026",
        ["Beschreibung", "Menge", "Preis", "Betrag"],
        ["Aktiver Lautsprecher 15 Zoll 1300 W", "1", "1.299,00 EUR", "1.299,00 EUR"],
        "Gesamtbetrag 1.299,00 EUR", "enthaltene MwSt 19 %: 207,40 EUR",
    ])


def telefon():
    return pdf([
        "Funknetz Beispiel GmbH, Postfach 1000, 33333 Sendestadt",
        "Max Beispiel", "Plattenweg 7", "12345 Musterstadt",
        "Ihre Rechnung für Oktober 2026", "Rechnungsdatum 05.11.2026",
        ["Leistung", "Zeitraum", "Betrag"],
        ["Mobilfunk Tarif L", "01.10.-31.10.", "29,99 EUR"],
        ["Datenvolumen Zusatzpaket", "", "5,00 EUR"],
        "Rechnungsbetrag 34,99 EUR", "Enthaltene USt. 19 % 5,59 EUR",
        "Funknetz Beispiel GmbH · Sitz Sendestadt · Registergericht Sendestadt HRB 99 · www.funknetz-beispiel.example",
    ])


def shop_mail(html=True):
    m = EmailMessage()
    m["From"], m["Subject"], m["Date"] = ("Kundenservice <noreply@mail.kabelhaus-beispiel.example>",
                                          "Ihre Bestellung 302-4711 ist unterwegs", "Fri, 13 Nov 2026 10:00:00 +0100")
    m["Message-ID"] = "<b1@kabelhaus-beispiel.example>"
    if html:
        m.set_content("Bitte HTML ansehen.")
        m.add_alternative("""<html><body><p>Hallo Max Beispiel,</p><p>vielen Dank für Ihre Bestellung.</p>
<table><tr><th>Artikel</th><th>Menge</th><th>Preis</th></tr>
<tr><td>Speakon-Kabel 2x2,5 mm² 10 m</td><td>2</td><td>19,90 €</td></tr>
<tr><td>Kabeltrommel 25 m</td><td>1</td><td>34,95 €</td></tr>
<tr><td>Gaffa Tape schwarz 50 m</td><td>3</td><td>9,99 €</td></tr></table>
<p>Zwischensumme 104,72 €</p><p>Versand 0,00 €</p><p>Gesamtsumme 104,72 €</p><p>inkl. 19 % MwSt. 16,72 €</p>
<p>Kabelhaus Beispiel GmbH &amp; Co. KG · Drahtweg 3 · 44444 Kupferberg · Amtsgericht Kupferberg HRA 12</p>
</body></html>""", subtype="html")
    return m.as_bytes()


def druck_mail():
    m = EmailMessage()
    m["From"], m["Subject"], m["Date"] = ("Druckerei Beispiel <auftrag@druck-beispiel.example>", "Auftragsbestätigung 88812",
                                          "Mon, 02 Mar 2026 09:00:00 +0100")
    m["Message-ID"] = "<d1@druck-beispiel.example>"
    m.set_content("Guten Tag,\n\nwir bestätigen Ihren Auftrag:\n\n1 x Flyer DIN A6, 1000 Stück  39,90 EUR\n"
                  "1 x Visitenkarten 250 Stück  19,90 EUR\n\nGesamt 59,80 EUR (inkl. 19 % MwSt. 9,55 EUR)\n\n"
                  "Druckerei Beispiel e.K. · Papierstraße 9 · 55555 Druckstadt")
    return m.as_bytes()


PARKHAUS_OCR = """PARKHAUS AM MARKT
Marktplatz 1
66666 Altstadt
Datum 12.09.26 Zeit 23:41
Parkgebühr 6,00 EUR
Gesamt 6,00 EUR
inkl. 19% MwSt 0,96
Vielen Dank"""

TANK_OCR = """ARAL Tankstelle
Hauptstr. 12
77777 Tankdorf
Super E10 45,30 l
1,799 EUR/l   81,49 A
Summe EUR 81,49
MwSt 19% A 13,01
12.09.26 18:05"""
