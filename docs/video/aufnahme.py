"""Schnelleinstieg-Video (seit 1.29): Einrichtung und Benutzung im Schnelldurchlauf – nur erfundene Daten.

Startet die App mit leerem Datenordner (Port 8795), klickt sie mit Playwright durch (Untertitel und Mauszeiger werden
eingeblendet) und schreibt
    DJ-Office-Studio-Schnelleinstieg.mp4              (im Hauptordner wie der Flyer; H.264, 1280×800, ohne Ton)
    docs/bilder/schnelleinstieg-video.png             (Vorschaubild mit Play-Knopf für die README)
Nach sichtbaren Änderungen an Einrichtung, Editor oder Finanzen neu aufnehmen:
    pip install playwright imageio-ffmpeg pypdfium2 && python -m playwright install chromium
    python docs/video/aufnahme.py
Der volle Chromium (channel="chromium") ist nötig, damit Uhrzeitfelder deutsch (18:00 statt 06:00 PM) erscheinen.
"""
import os
import sys
import tempfile
import threading
import time
import json
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIEL_VIDEO = ROOT / "DJ-Office-Studio-Schnelleinstieg.mp4"   # im Hauptordner, wie der Flyer
ZIEL_BILD = ROOT / "docs" / "bilder" / "schnelleinstieg-video.png"
HIER = Path(tempfile.mkdtemp(prefix="djos-video-aufnahme-"))
d = tempfile.mkdtemp(prefix="djos-video-")
os.environ["DATA_DIR"] = d
os.environ["OPTIONS_PATH"] = d + "/o.json"
sys.path.insert(0, str(ROOT / "rechnungen" / "app"))
import db, main  # noqa: E402
db.DATA_DIR = d; db.DB_PATH = d + "/rechnungen.db"; main.OPTIONS_PATH = d + "/o.json"; main.DESKTOP = False
import waehrung; waehrung.NETZ = False  # noqa: E401,E702
import finanzen; finanzen.HINTERGRUND = False  # noqa: E401,E702
db.init()
db.save_settings({"_uebernommen": True, "_rundgang_anbieten": False, "_einrichtung_anbieten": True,
                  "_hinweis_bestaetigt": main.HINWEIS_VERSION, "_neu_gesehen": main.APP_VERSION, "pdf_ordner": d + "/pdf"})
c = main.app.test_client(); c.environ_base["HTTP_X_DJOS"] = "1"
PORT = 8795
from waitress import serve  # noqa: E402
threading.Thread(target=lambda: serve(main.app, host="127.0.0.1", port=PORT, _quiet=True), daemon=True).start()
time.sleep(1.5)

Y = date.today().year
KUNDE = {"strasse": "Lindenweg 12", "plz": "12345", "ort": "Musterstadt"}


def daten_im_hintergrund():
    """Nach der Einrichtung: Preisliste und ein paar Monate Geschäft – damit Übersicht und Kalkulator nicht leer sind."""
    liste = {"leistungen": [{"name": "Hochzeit", "art": "grund", "preis": 900, "stunden": 6, "weitere": 90},
                            {"name": "Geburtstag", "art": "grund", "preis": 550, "stunden": 5, "weitere": 75},
                            {"name": "Kofferjob", "art": "fest", "preis": 350}],
             "extras": [{"name": "Lichtpaket", "preis": 150, "je": "pauschal", "wahl": True}],
             "zuschlaege": [{"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50}],
             "anfahrt": {"satz": 0.5, "frei_km": 20, "hin_rueck": True}}
    c.put(f"/api/preislisten/{Y}", json={"liste": liste})
    c.put(f"/api/preislisten/{Y + 1}", json={"liste": liste})
    for i, (tag, name, anlass, preis) in enumerate([("02-14", "Club Nord GmbH", "Firmenfeier", 680), ("04-26", "Anna Beispiel", "Hochzeit", 1170),
                                                     ("06-07", "Tim Erfunden", "Geburtstag", 625), ("07-19", "Lena Muster", "Hochzeit", 1080),
                                                     ("09-13", "Gasthof Beispiel", "Firmenfeier", 720), ("10-31", "Club Nord GmbH", "Firmenfeier", 760)]):
        r = c.post("/api/rechnungen", json={"nummer": str(1 + i), "datum": f"{Y}-{tag}", "kunde": {"name": name, **KUNDE}, "zahlungsbedingung": "8 Tage",
                                            "fahrt_erfassen": False, "positionen": [{"beschreibung": f"DJ – Tätigkeit {anlass} – 19:00 Uhr bis 1:00 Uhr",
                                                                                      "lieferdatum": f"{Y}-{tag}", "preis": preis}]})
        assert r.status_code == 201, r.get_json()
        rid = r.get_json()["id"]
        c.patch(f"/api/rechnungen/{rid}/bezahlt", json={"bezahlt": True}); c.put(f"/api/rechnungen/{rid}/bezahlt_am", json={"bezahlt_am": f"{Y}-{tag}"})
    for tag, lief, betrag, kat, was in (("01-20", "Musikpool Beispiel", "29,90", "musik", "Musikpool Januar"), ("03-05", "Technikhaus Muster", "189,00", "technik", "Funkmikrofon"),
                                        ("05-11", "Technikhaus Muster", "64,90", "technik", "Kabel und Adapter"), ("08-02", "Druckerei Beispiel", "45,00", "werbung", "Visitenkarten")):
        c.post("/api/ausgaben", json={"belegdatum": f"{Y}-{tag}", "bezahlt_am": f"{Y}-{tag}", "lieferant": lief, "beschreibung": was,
                                      "betrag": betrag, "kategorie": kat, "notiz": "Video"})


# ---------------------------------------------------------------- Aufnahme
from playwright.sync_api import sync_playwright  # noqa: E402

W, H = 1280, 800
OVERLAY = """
(() => {
  const st = document.createElement('style');
  st.textContent = `
  #vid-cap { position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%); z-index: 2147483647; max-width: 980px;
    background: rgba(17,17,17,.92); color: #fff; font: 600 22px/1.35 Inter, system-ui, sans-serif; padding: 14px 24px;
    border-radius: 14px; box-shadow: 0 8px 30px rgba(0,0,0,.35); text-align: center; transition: opacity .35s; pointer-events: none; }
  #vid-cap small { display: block; font-weight: 500; font-size: 16px; color: #b9f5cf; margin-top: 4px; }
  #vid-cap.weg { opacity: 0; }
  #vid-titel { position: fixed; inset: 0; z-index: 2147483646; background: #0d0f0e; color: #fff; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 16px; font-family: Inter, system-ui, sans-serif; transition: opacity .5s; pointer-events: none; }
  #vid-titel h1 { font-size: 54px; margin: 0; letter-spacing: -.02em; } #vid-titel h1 span { color: #3ddc84; }
  #vid-titel p { font-size: 24px; color: #cfd8d3; margin: 0; } #vid-titel.weg { opacity: 0; }
  #vid-maus { position: fixed; z-index: 2147483647; width: 22px; height: 22px; margin: -11px 0 0 -11px; border-radius: 50%;
    background: rgba(61,220,132,.35); border: 2px solid #1f9d58; pointer-events: none; transition: transform .12s; left: -50px; top: -50px; }
  #vid-maus.klick { transform: scale(.65); background: rgba(61,220,132,.75); }
  #vid-bild { position: fixed; inset: 0; z-index: 2147483645; background: rgba(13,15,14,.88); display: flex; align-items: center; justify-content: center;
    transition: opacity .4s; pointer-events: none; } #vid-bild img { max-height: 92vh; box-shadow: 0 10px 50px rgba(0,0,0,.6); border-radius: 6px; }
  #vid-bild.weg { opacity: 0; }`;
  const setup = () => {
    if (document.getElementById('vid-maus')) return;
    document.head.append(st);
    const m = document.createElement('div'); m.id = 'vid-maus'; document.body.append(m);
    addEventListener('mousemove', e => { m.style.left = e.clientX + 'px'; m.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => m.classList.add('klick'), true);
    addEventListener('mouseup', () => setTimeout(() => m.classList.remove('klick'), 120), true);
  };
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', setup) : setup();
})();
"""


class Film:
    def __init__(self, pg):
        self.pg = pg
        self.maus = (W / 2, H / 2)

    def warte(self, s):
        self.pg.wait_for_timeout(int(s * 1000))

    def text(self, titel, unter="", dauer=None):
        """Untertitel einblenden; dauer = None → bleibt stehen."""
        self.pg.evaluate("""([t, u]) => { let c = document.getElementById('vid-cap');
          if (!c) { c = document.createElement('div'); c.id = 'vid-cap'; document.body.append(c); }
          for (const dlg of document.querySelectorAll('dialog[open]')) { dlg.append(c); }
          if (!document.querySelector('dialog[open]')) document.body.append(c);
          c.innerHTML = t + (u ? '<small>' + u + '</small>' : ''); c.classList.remove('weg'); }""", [titel, unter])
        if dauer:
            self.warte(dauer)

    def text_weg(self):
        self.pg.evaluate("document.getElementById('vid-cap')?.classList.add('weg')")

    def titel(self, gross, klein, dauer=3.5):
        self.pg.evaluate("""([g, k]) => { let t = document.getElementById('vid-titel'); if (!t) { t = document.createElement('div'); t.id = 'vid-titel'; }
          document.body.append(t); t.innerHTML = '<h1>' + g + '</h1><p>' + k + '</p>'; t.classList.remove('weg'); }""", [gross, klein])
        self.warte(dauer)
        self.pg.evaluate("document.getElementById('vid-titel').classList.add('weg')")
        self.warte(0.6)

    def bild(self, png, dauer):
        import base64
        b = base64.b64encode(Path(png).read_bytes()).decode()
        self.pg.evaluate("""src => { let t = document.getElementById('vid-bild'); if (!t) { t = document.createElement('div'); t.id = 'vid-bild'; }
          (document.querySelector('dialog[open]') || document.body).append(t); t.innerHTML = '<img src=\"' + src + '\">'; t.classList.remove('weg');
          const c = document.getElementById('vid-cap'); if (c) t.after(c); }""", "data:image/png;base64," + b)
        self.warte(dauer)
        self.pg.evaluate("document.getElementById('vid-bild').classList.add('weg')")
        self.warte(0.5)

    def hin(self, sel, schritte=22):
        loc = self.pg.locator(sel).first
        try:
            loc.scroll_into_view_if_needed(timeout=5000)
        except Exception:
            self.pg.screenshot(path=str(HIER / "fehler.png"))
            raise
        bb = loc.bounding_box()
        x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
        self.pg.mouse.move(x, y, steps=schritte)
        self.maus = (x, y)
        return loc

    def klick(self, sel, nach=0.6):
        self.hin(sel)
        self.warte(0.25)
        self.pg.mouse.down(); self.pg.mouse.up()
        self.warte(nach)

    def tippe(self, sel, text, nach=0.3):
        self.klick(sel, 0.15)
        self.pg.locator(sel).first.fill("")
        self.pg.locator(sel).first.press_sequentially(text, delay=45)
        self.warte(nach)

    def setze(self, sel, wert, nach=0.4):
        self.klick(sel, 0.2)
        loc = self.pg.locator(sel).first
        loc.fill(wert); loc.dispatch_event("input"); loc.dispatch_event("change")
        self.warte(nach)

    def scroll(self, dy, schritte=12):
        for _ in range(schritte):
            self.pg.mouse.wheel(0, dy / schritte)
            self.warte(0.04)


def pdf_bild(pfad_api, ziel):
    import pypdfium2 as pdfium
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/{pfad_api}")
    data = urllib.request.urlopen(req).read()
    doc = pdfium.PdfDocument(data)
    doc[0].render(scale=1.6).to_pil().save(ziel)
    return ziel


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chromium", args=["--lang=de-DE"], env={**os.environ, "LANG": "de_DE.UTF-8", "LC_ALL": "de_DE.UTF-8", "LANGUAGE": "de"})
    ctx = b.new_context(viewport={"width": W, "height": H}, record_video_dir=str(HIER / "roh"), record_video_size={"width": W, "height": H},
                        device_scale_factor=1, locale="de-DE", timezone_id="Europe/Berlin")
    ctx.add_init_script(OVERLAY)
    pg = ctx.new_page()
    fehler = []
    pg.on("pageerror", lambda e: fehler.append(str(e)))
    f = Film(pg)
    pg.set_content('<html><body style="margin:0;background:#0d0f0e"></body></html>')
    pg.evaluate(OVERLAY)
    f.titel('DJ Office <span>Studio</span>', "Einrichten und loslegen – in drei Minuten", 4)
    pg.goto(f"http://127.0.0.1:{PORT}/")
    pg.wait_for_selector("#einrichtung[open]", timeout=15000)
    f.warte(0.8)

    # ---------- Einrichtung ----------
    f.text("Beim ersten Start führt dich die Einrichtung durch das Wichtigste", "Alles lässt sich später unter ⚙ Einstellungen ändern", 3.5)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Deine Angaben als Absender – sie stehen auf jeder Rechnung")
    f.tippe("#ein-form [name=name]", "Max Beispiel")
    f.tippe("#ein-form [name=strasse]", "Musterweg 1")
    f.tippe("#ein-form [name=plz_ort]", "12345 Musterstadt")
    f.tippe("#ein-form [name=telefon]", "0170 1234567", 1.0)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Kleinunternehmer oder mit Umsatzsteuer?", "Die App druckt die passenden Hinweise auf jede Rechnung")
    f.klick('#ein-form [name=kleinunternehmer][value=ja]', 0.4)
    f.tippe("#ein-form [name=steuernummer]", "12/345/67890", 1.0)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Bankverbindung – auf Wunsch mit QR-Code zum Bezahlen", "Der Kunde scannt ihn mit seiner Banking-App")
    f.tippe("#ein-form [name=iban]", "DE89 3704 0044 0532 0130 00")
    f.klick("#ein-form [name=girocode]", 1.0)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Rechnungs- und Angebotsnummern", "Mach einfach da weiter, wo du bisher aufgehört hast", 2.5)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Wie sollen deine PDFs aussehen?", "Vier Stile zur Auswahl – Farbe und Logo kommen später dazu")
    f.klick("#ein-form [data-stil=klassisch]", 0.6)
    f.klick("#ein-form [data-stil=farbig]", 0.6)
    f.klick("#ein-form [data-stil=klassisch]", 1.2)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Fahrten zu den Auftritten", "Für die Kilometerpauschale in deiner Steuer – die Strecke rechnet die App selbst", 2.8)
    f.klick("[data-ein=weiter]", 0.8)
    f.text("Ablage: wohin die PDF-Kopien sollen", "Auf Wunsch auch direkt an Paperless", 2.5)
    f.klick("[data-ein=weiter]", 1.0)
    f.text("Fertig eingerichtet!", "", 2.0)
    if pg.locator("[data-ein=ohne]").is_visible():
        f.klick("[data-ein=ohne]", 1.0)
    else:
        f.klick("[data-ein=weiter]", 1.0)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    daten_im_hintergrund()
    pg.evaluate("loadLookups && loadLookups()")
    pg.evaluate("kalkLaden && kalkLaden()")

    # ---------- Start ----------
    pg.evaluate("showTab('start')"); f.warte(1.5)
    f.text("Die Startseite zeigt, was gerade ansteht", "Offene Rechnungen, nächste Feiern, Fristen – auf einen Blick", 3.5)

    # ---------- Preiskalkulator ----------
    f.klick("nav [data-tab=preise]", 1.5)
    f.text("Im Preiskalkulator stehen deine Preise", "Je Jahr – Angebote und Rechnungen schlagen sie dir automatisch vor", 3.5)
    f.text("Mit dem Schnell-Angebot steht ein Angebot in Sekunden")
    f.klick("#kalk-karte [data-schnell]", 0.8)
    pg.fill("#sa-datum", f"{Y + 1}-06-20"); pg.locator("#sa-datum").dispatch_event("change"); f.warte(0.4)
    f.hin("#sa-leistung"); pg.select_option("#sa-leistung", label="Hochzeit"); f.warte(0.5)
    f.setze("#sa-von", "18:00"); f.setze("#sa-bis", "02:00", 0.5)
    f.klick("#sa-extras input", 1.0)
    f.text("Feier, Leistung, Uhrzeiten – der Preis kommt aus deiner Liste", "Extras wie das Lichtpaket stehen im Angebot zum Ankreuzen", 3)
    f.klick("#sa-ok", 1.5)
    f.text("Kunde eintragen – fertig ist das Angebot")
    f.tippe("#k-name", "Sophie Beispiel")
    f.tippe("#k-strasse", "Lindenweg 12")
    f.tippe("#k-plz", "12345")
    f.tippe("#k-ort", "Musterstadt", 0.8)
    f.klick("#btn-speichern", 2.0)
    for p in ctx.pages[1:]:
        p.close()
    angebote = c.get("/api/angebote").get_json()
    aid = (angebote[0] if isinstance(angebote, list) else angebote.get("angebote", [{}])[0])["id"]
    f.text("Das Angebot als PDF – im Stil, den du gewählt hast", "Zum Verschicken per Mail oder WhatsApp")
    f.bild(pdf_bild(f"angebote/{aid}/pdf", str(HIER / "angebot.png")), 4.0)
    f.text_weg()

    # ---------- Rechnung ----------
    f.text("Nach der Feier: die Rechnung", "Rechnungsposten wählen, Zeiten eintragen – der Text entsteht von selbst")
    f.klick("nav [data-tab=neu]", 1.2)
    f.tippe("#k-name", "Jonas Probe")
    f.tippe("#k-strasse", "Am Markt 3")
    f.tippe("#k-plz", "12345")
    f.tippe("#k-ort", "Musterstadt", 0.5)
    pos = "#positionen .pos >> nth=0"
    f.hin(f"{pos} >> .tb"); pg.locator(f"{pos} >> .tb").select_option(label="Geburtstag"); f.warte(0.6)
    f.setze(f"{pos} >> .von", "20:00"); f.setze(f"{pos} >> .bis", "01:30", 0.5)
    pg.locator(f"{pos} >> .lieferdatum").fill(f"{Y}-11-28"); pg.locator(f"{pos} >> .lieferdatum").dispatch_event("change"); f.warte(1.0)
    f.text("Der Preis-Spickzettel kennt deine Preisliste", "Anfahrt, Extras und Überstunden kommen mit einem Klick dazu", 3.5)
    f.klick("#btn-speichern", 2.0)
    for p in ctx.pages[1:]:
        p.close()
    rid = max(r["id"] for r in c.get("/api/rechnungen").get_json())
    f.text("Die fertige Rechnung – mit QR-Code zum Bezahlen", "Verschicken per Mail oder WhatsApp direkt aus der App")
    f.bild(pdf_bild(f"rechnungen/{rid}/pdf", str(HIER / "rechnung.png")), 4.5)

    # ---------- Rechnungsliste ----------
    f.text("Alle Rechnungen im Überblick", "Zahlungseingang abhaken – Erinnerungen und Mahnungen schreibt die App mit")
    f.klick("nav [data-tab=liste]", 3.5)

    # ---------- Ausgaben ----------
    f.text("Ausgaben: Beleg hochladen oder fotografieren", "Die App liest Betrag, Datum und Händler selbst aus – oder holt die Belege aus Paperless")
    f.klick("nav [data-tab=ausgaben]", 4.0)

    # ---------- Finanzen ----------
    f.text("Finanzen: Gewinn, Steuer-Schätzung und Kleinunternehmer-Grenze", "Rechnet laufend mit – ohne dass du etwas tun musst")
    f.klick("nav [data-tab=finanzen]", 4.0)
    f.text("Dein echter Stundenlohn je Auftritt", "Mit Vorbereitung, Auf- und Abbau und Fahrt")
    pg.evaluate("document.querySelector('#stunden-karte').scrollIntoView({behavior: 'smooth', block: 'center'})"); f.warte(3.5)
    pg.evaluate("scrollTo({top: 0, behavior: 'smooth'})"); f.warte(0.8)
    f.text("Zum Jahresende: EÜR und Export für den Steuerberater", "Mit allen Rechnungen und Belegen – auf Wunsch auch als DATEV-Stapel")
    f.klick("nav [data-tab=euer]", 4.0)

    # ---------- Hilfe ----------
    f.text("Überall helfen die kleinen ⓘ-Knöpfe weiter", "Das Handbuch und einen Rundgang findest du unter ⚙ Einstellungen", 3.5)
    f.text_weg()
    f.titel('DJ Office <span>Studio</span>', "Viel Spaß beim Auflegen – den Papierkram machen wir.", 4)
    video = pg.video.path()
    ctx.close(); b.close()
    print("Video:", video)
    print("Fehler:", fehler or "keine")

# ---------------------------------------------------------------- MP4 und Vorschaubild
import subprocess  # noqa: E402
import imageio_ffmpeg  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ff = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ff, "-v", "error", "-y", "-i", video, "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(ZIEL_VIDEO)], check=True)
standbild = HIER / "titel.png"
subprocess.run([ff, "-v", "error", "-y", "-ss", "2", "-i", str(ZIEL_VIDEO), "-frames:v", "1", str(standbild)], check=True)
with Image.open(standbild) as im:
    im = im.convert("RGB")
    zeichnen = ImageDraw.Draw(im, "RGBA")
    cx, cy, r = im.width // 2, int(im.height * 0.72), 46
    zeichnen.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(61, 220, 132, 235))
    zeichnen.polygon([(cx - 14, cy - 22), (cx - 14, cy + 22), (cx + 24, cy)], fill=(13, 15, 14, 255))
    im.save(ZIEL_BILD, optimize=True)
print("Video:", ZIEL_VIDEO.relative_to(ROOT), f"({ZIEL_VIDEO.stat().st_size / 1024 / 1024:.1f} MB)")
print("Vorschau:", ZIEL_BILD.relative_to(ROOT))
