"""Seit 1.19.6: Vorschaubilder der PDF-Stile für die Einstellungen (rechnungen/app/static/pdfstile/*.png).
Nur ausgedachte Daten. Aufruf: python docs/pdfstil_bilder.py"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rechnungen", "app"))
import pdf  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402
from PIL import Image  # noqa: E402

ZIEL = os.path.join(ROOT, "rechnungen", "app", "static", "pdfstile")
A = {"name": "Max Beispiel", "strasse": "Plattenweg 7", "plz_ort": "12345 Musterstadt", "ort_fuer_datum": "Musterstadt",
     "telefon": "0151 2345678", "bank_name": "Beispielbank", "kontoinhaber": "Max Beispiel", "iban": "DE02 1203 0000 0000 2020 51",
     "bic": "BYLADEM1001", "steuernummer": "12/345/67890", "kleinunternehmer": True, "girocode": True}
INV = {"nummer": "037", "datum": "2026-11-28", "kleinunternehmer": True,
       "kunde": {"name": "Laura & Tim Muster", "strasse": "Lindenallee 12", "plz": "54321", "ort": "Beispielstadt"},
       "positionen": [{"beschreibung": "DJ – Hochzeit – 17:00 Uhr bis 2:00 Uhr", "lieferdatum": "2026-08-15", "preis": 1150},
                      {"beschreibung": "Licht-Paket – 8 Akku-Uplights", "lieferdatum": "2026-08-15", "preis": 180},
                      {"beschreibung": "Anfahrt – 48 km", "lieferdatum": "2026-08-15", "preis": 40}],
       "zahlungsbedingung": "Bitte überweisen Sie den Betrag innerhalb von 14 Tagen auf das unten genannte Konto."}


def main():
    os.makedirs(ZIEL, exist_ok=True)
    for stil in ("bisher", "klassisch", "kraeftig", "farbig"):
        daten = pdf.build_invoice_pdf(INV, A | {"pdf_stil": stil})
        seite = pdfium.PdfDocument(daten)[0]
        bild = seite.render(scale=320 / 595).to_pil().convert("RGB")    # 320 px breit (doppelt für scharfe Bildschirme)
        bild = bild.crop((0, 0, bild.width, int(bild.height * 0.62)))
        aus = io.BytesIO()
        bild.save(aus, "PNG", optimize=True)
        with open(os.path.join(ZIEL, f"{stil}.png"), "wb") as f:
            f.write(aus.getvalue())
        print(stil, len(aus.getvalue()) // 1024, "KB")
    # Übersicht für README und Handbuch: die drei neuen Stile nebeneinander (ganze erste Seite)
    seiten = [pdfium.PdfDocument(pdf.build_invoice_pdf(INV, A | {"pdf_stil": s}))[0].render(scale=0.9).to_pil().convert("RGB")
              for s in ("klassisch", "kraeftig", "farbig")]
    rand = 24
    gesamt = Image.new("RGB", (sum(s.width for s in seiten) + rand * 4, seiten[0].height + rand * 2), (210, 213, 218))
    x = rand
    for s in seiten:
        gesamt.paste(s, (x, rand))
        x += s.width + rand
    gesamt.save(os.path.join(ROOT, "docs", "bilder", "pdf-stile.png"), optimize=True)


if __name__ == "__main__":
    main()
