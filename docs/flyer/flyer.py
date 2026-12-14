"""Flyer für DJ-Kollegen (A4, 2 Seiten) → DJ-Office-Studio-Flyer.pdf im Hauptordner.

Bilder kommen aus docs/bilder (Demo-Daten, erfundene Namen) – nach neuen Screenshots einfach neu laufen lassen:
    python docs/flyer/flyer.py        (braucht Pillow, segno, playwright mit Chromium)
Keine Schatten/Transparenz im HTML: manche PDF-Betrachter zeigen die als graue Kästen."""
import shutil
import tempfile
from pathlib import Path

import segno
from PIL import Image
from playwright.sync_api import sync_playwright

HIER = Path(__file__).resolve().parent
PROJEKT = HIER.parent.parent
ZIEL = PROJEKT / "DJ-Office-Studio-Flyer.pdf"
REPO = "https://github.com/DJMalte96/dj-office-studio"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copy(HIER / "flyer.html", t / "flyer.html")
        shutil.copy(PROJEKT / "rechnungen" / "logo.png", t / "logo.png")
        shutil.copy(PROJEKT / "rechnungen" / "app" / "static" / "fonts" / "InterVariable.woff2", t)
        bilder = PROJEKT / "docs" / "bilder"
        Image.open(bilder / "startseite.png").crop((0, 0, 2480, 1640)).save(t / "start.png")
        Image.open(bilder / "handy-start.png").crop((0, 0, 780, 1560)).save(t / "handy.png")
        segno.make(REPO + "/releases/latest", error="m").save(t / "qr_dl.svg", scale=1, border=0)
        segno.make(REPO, error="m").save(t / "qr_repo.svg", scale=1, border=0)
        with sync_playwright() as p:
            b = p.chromium.launch()
            s = b.new_page()
            s.goto((t / "flyer.html").as_uri())
            s.wait_for_load_state("networkidle")
            s.pdf(path=str(ZIEL), format="A4", print_background=True, prefer_css_page_size=True)
            b.close()
    print(ZIEL)


if __name__ == "__main__":
    main()
