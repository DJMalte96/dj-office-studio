"""DJ Office Studio – Weboberfläche + REST-API.

Läuft als Home-Assistant-App (Ingress) oder als Desktop-App (desktop/start.py setzt DJOS_DESKTOP=1).
"""
import csv
import glob
import hashlib
import io
import shutil
import tempfile
import json
import os
import re
import ssl
import time
import urllib.request
import zipfile
from datetime import date, datetime, timedelta

from flask import Flask, Response, abort, jsonify, request, send_file, send_from_directory

import sqlite3

import abos
import applog
import abschluss
import datev
import db
import formate
import kundenakte
import unterlagen
import aufbewahrung
import selbstupdate
import zuschlaege
import preisliste
import checkliste
import iab
import steuerbescheid
import steuerschaetzung
import kette
import neuigkeiten
import pruefung
import betriebspruefung
import nachweise
import verfahren
import datenschutz
import steuerfristen
import umsatzsteuer
import handbuch
import meldungen
import termine
import postfach
import sicherung
import stundenlohn
import zugferd
import verschluesselung
import vertraege
import finanzen
import importer
import mail
import pdf as pdfmod
import pdf_stile  # noqa: E402 – seit 1.19.6
from pdf import MAHNSTUFEN, build_invoice_pdf, girocode_fuer_rechnung, girocode_svg, build_mahnung_pdf, fmt_euro, mahnung_filename, pdf_filename

OPTIONS_PATH = os.environ.get("OPTIONS_PATH", "/data/options.json")
DESKTOP = os.environ.get("DJOS_DESKTOP") == "1"   # Desktop-Version (Windows/Mac) statt Home Assistant
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

app = Flask(__name__, static_folder=None)


app.register_blueprint(finanzen.bp)   # Finanzen: Ausgaben, Belege (seit 1.1)
app.register_blueprint(abschluss.bp)  # Jahresabschluss (seit 1.8)
app.register_blueprint(abos.bp)       # Abos / wiederkehrende Ausgaben (seit 1.9)
app.register_blueprint(vertraege.bp)  # Booking-Verträge (seit 1.13)
app.register_blueprint(kundenakte.bp)  # Kundenakte, bar bezahlt (seit 1.14)
app.register_blueprint(sicherung.bp)   # Sicherungs-Passwort, Tageskopie (seit 1.15)
app.register_blueprint(postfach.bp)    # Belege aus dem Postfach (seit 1.16)
app.register_blueprint(handbuch.bp)    # Handbuch in der App (seit 1.16)
app.register_blueprint(unterlagen.bp)   # Unterlagen: Gewerbeanmeldung, Bescheide … (seit 1.20)
app.register_blueprint(aufbewahrung.bp)  # Aufbewahrungsfristen, alte Kundendaten löschen (seit 1.21)
app.register_blueprint(meldungen.bp)   # Benachrichtigungen (seit 1.17)
app.register_blueprint(zuschlaege.bp)   # Zuschläge für besondere Termine (seit 1.22)
app.register_blueprint(preisliste.bp)   # Preiskalkulator (seit 1.24)
app.register_blueprint(kette.bp)   # Buchungsprotokoll mit Prüfsummenkette (seit 1.25)
app.register_blueprint(checkliste.bp)   # Jahres-Checkliste vor der Steuererklärung (seit 1.25)
app.register_blueprint(steuerschaetzung.bp)   # Steuer-Schätzung (seit 1.26)
app.register_blueprint(iab.bp)          # Investitionsabzugsbetrag (seit 1.26)
app.register_blueprint(steuerbescheid.bp)   # Steuerbescheide (seit 1.27)
app.register_blueprint(nachweise.bp)    # Verlauf je Ausgabe, Geschenke, Bewirtungsbeleg (seit 1.23)
app.register_blueprint(verfahren.bp)    # Verfahrensdokumentation (seit 1.23)
app.register_blueprint(datenschutz.bp)  # Datenschutzhinweis und Verarbeitungsverzeichnis (seit 1.30)
app.register_blueprint(steuerfristen.bp)  # Steuer-Fristen (seit 1.23)
app.register_blueprint(umsatzsteuer.bp)   # Umstieg auf Umsatzsteuer, Voranmeldung (seit 1.28)
app.register_blueprint(neuigkeiten.bp)  # „Was ist neu?“ nach einem Update (seit 1.22)
app.register_blueprint(pruefung.bp)     # Sicherung/Daten prüfen, Speicher (seit 1.22)
app.register_blueprint(betriebspruefung.bp)  # Export für die Betriebsprüfung (seit 1.22)
app.register_blueprint(termine.bp)     # Termin schon belegt? (seit 1.17)
app.register_blueprint(datev.bp)       # DATEV-Export (seit 1.19)
app.register_blueprint(stundenlohn.bp)  # Stundenlohn je Auftritt (seit 1.19)
app.register_blueprint(applog.bp)       # Protokoll herunterladen (seit 1.27.6)


@app.errorhandler(abschluss.Gesperrt)
def _gesperrt(e):
    return jsonify({"error": str(e), "gesperrt": e.jahre}), 409


@app.errorhandler(sqlite3.IntegrityError)
def _db_fehler(e):
    """Die Datenbank weist Änderungen an abgeschlossenen Jahren ab (Trigger) – verständliche Meldung statt 500."""
    if db.ist_gesperrt_fehler(e):
        zu = sorted(db.abgeschlossene_jahre())
        return jsonify({"error": abschluss.meldung(zu), "gesperrt": zu}), 409
    app.logger.exception("Datenbankfehler")
    return jsonify({"error": "Datenbankfehler – bitte erneut versuchen"}), 500


# ---------- Schutz vor fremden Webseiten und anderen Programmen ----------
# Die App hat keine eigene Anmeldung. Darum:
#  - Desktop: nur Anfragen an 127.0.0.1/localhost. Eine fremde Domain, die auf 127.0.0.1 zeigt (DNS-Rebinding),
#    darf so nichts lesen.
#  - Home Assistant: nur der Ingress-Eingang (172.30.32.2) – andere Add-ons im internen Netz kommen nicht durch.
#  - Alles, was etwas ändert, braucht den Kopf „X-DJOS“. Den darf eine fremde Webseite nicht ohne Rückfrage beim
#    Server setzen (CORS-Vorabanfrage, die die App nie erlaubt) – Formulare und Uploads von fremden Seiten scheitern.
SCHUTZ_KOPF = "X-DJOS"
DESKTOP_HOSTS = ("127.0.0.1", "localhost")
HA_EINGANG = ("172.30.32.2", "127.0.0.1", "::1")
LESEND = ("GET", "HEAD", "OPTIONS")


def _hostname(host):
    host = (host or "").strip().lower()
    if host.startswith("["):
        return host[1:].split("]")[0]
    return host.rsplit(":", 1)[0] if host.count(":") == 1 else host


@app.before_request
def _schutz():
    if DESKTOP and _hostname(request.host) not in DESKTOP_HOSTS:
        return jsonify({"error": "Zugriff nur über 127.0.0.1"}), 403
    if os.environ.get("SUPERVISOR_TOKEN") and not DESKTOP and request.remote_addr not in HA_EINGANG:
        app.logger.warning("Anfrage von %s abgewiesen (nur über Home Assistant erlaubt)", request.remote_addr)
        return jsonify({"error": "Zugriff nur über Home Assistant"}), 403
    if request.headers.get("Sec-Fetch-Site") == "cross-site" and request.path.startswith("/api/"):
        # seit 1.19.1: auch Abrufe – eine fremde Seite soll z. B. keinen Download einer Sicherung anstoßen können
        return jsonify({"error": "Anfrage abgewiesen: Sie kam nicht aus DJ Office Studio."}), 403
    if request.method in LESEND:
        return None
    if request.headers.get(SCHUTZ_KOPF) != "1" or request.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
        return jsonify({"error": "Anfrage abgewiesen: Sie kam nicht aus DJ Office Studio. Bitte die Seite neu laden."}), 403
    return None


# Seit 1.13.1: Sicherheits-Header an jeder Antwort.
# - Content-Security-Policy: nur Skripte der App selbst (kein Inline-Code, kein eval) – zweite Verteidigungslinie gegen XSS
# - frame-ancestors/X-Frame-Options: keine fremde Seite darf die App einbetten (Clickjacking); Home Assistant bettet sie
#   über Ingress von derselben Adresse ein – das bleibt erlaubt
# - nosniff: der Browser hält sich an den angegebenen Dateityp (ein „PDF“ mit HTML darin bleibt ein PDF)
APP_CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
           "font-src 'self' data:; connect-src 'self'; frame-src 'self' blob:; object-src 'none'; base-uri 'none'; "
           "form-action 'self'; frame-ancestors 'self'")


@app.after_request
def _protokoll(resp):
    """Seit 1.25: nach jeder Änderung das Buchungsprotokoll fortschreiben (auch nach dem Einspielen einer Sicherung)."""
    if request.method not in LESEND and resp.status_code < 400 and kette.offen():
        try:
            kette.fortschreiben()
        except Exception as e:   # noqa: BLE001 – die Antwort ist schon fertig; der Takt im Hintergrund holt es nach
            app.logger.warning("Buchungsprotokoll: %s", e)
    return resp


@app.after_request
def _sicherheits_header(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    csp = resp.headers.get("Content-Security-Policy")
    if csp is None and resp.mimetype in ("text/html", "image/svg+xml"):
        resp.headers["Content-Security-Policy"] = APP_CSP
    elif csp is not None and "frame-ancestors" not in csp:
        resp.headers["Content-Security-Policy"] = csp + "; frame-ancestors 'self'"
    return resp


def _daten():
    """JSON aus der Anfrage – fehlt es oder ist es ungültig, ein leeres dict (→ verständliche Fehlermeldung statt 500)."""
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # Upload alter Rechnungen


@app.errorhandler(413)
def _zu_gross(_e):
    """Zu großer Upload (über 100 MB oder über 1000 Dateien) – verständliche Meldung statt HTML-Fehlerseite."""
    return jsonify({"error": "Zu viele oder zu große Dateien auf einmal (höchstens 1000 Dateien bzw. 100 MB)."}), 413


# Einstellungen der App: Name → (Typ, Standardwert). Gespeichert in der Datenbank, bearbeitbar unter ⚙ Einstellungen.
FELDER = {
    "name": (str, ""), "strasse": (str, ""), "plz_ort": (str, ""), "telefon": (str, ""),
    "ort_fuer_datum": (str, ""),
    "bank_name": (str, ""), "kontoinhaber": (str, ""), "iban": (str, ""), "bic": (str, ""),
    "girocode": (bool, True),         # QR-Code zum Bezahlen auf Rechnungen und Mahnungen
    "steuernummer": (str, ""), "kleinunternehmer": (bool, True),
    "ust_satz": (int, 19),            # nur ohne Kleinunternehmerregelung: Umsatzsteuersatz in %
    "ust_idnr": (str, ""),            # Umsatzsteuer-Identifikationsnummer (optional)
    # seit 1.19.6: Aussehen der PDFs – Stil (bisher | klassisch | kraeftig | farbig), Akzentfarbe (#rrggbb, leer = wie der Stil),
    # Logo (Prüfsumme in der Tabelle logos; wird nur über /api/einstellungen/logo gesetzt)
    "pdf_stil": (str, "bisher"), "pdf_akzent": (str, ""), "pdf_logo": (str, ""),
    # Finanzen: Fahrten
    "fahrzeug": (str, "privat"),      # privat (0,30 €/km) | betrieb (tatsächliche Kosten)
    "km_satz": (float, 0.30),
    "startadresse": (str, ""),        # leer = Absenderadresse
    "kartendienst": (bool, False),    # Strecken über OpenStreetMap berechnen (überträgt Adressen)
    "datenschutz_anhang": (bool, False),   # seit 1.30: Datenschutzhinweis an Angebots- und Vertragsmails hängen
    "fahrt_standard": (bool, True),   # neue Rechnungen: „Fahrt erfassen“ an
    "startnummer": (int, 1), "angebot_startnummer": (int, 1), "angebot_gueltigkeit_tage": (int, 30),
    # seit 1.17: Nummernformat – Präfix, Jahr davor, jedes Jahr wieder ab 1
    "nummer_praefix": (str, ""), "nummer_jahr": (bool, False), "nummer_jaehrlich": (bool, False),
    "angebot_praefix": (str, ""), "angebot_jahr": (bool, False), "angebot_jaehrlich": (bool, False),
    "pdf_ordner": (str, os.environ.get("STANDARD_PDF_ORDNER", "/share/rechnungen")),
    # Belege-Ordner: alles, was hier landet, wird automatisch als Ausgabe eingelesen (leer = aus)
    "belege_ordner": (str, "" if DESKTOP else "/share/belege"),
    "belege_ordner_verschieben": (bool, True),   # aus = nur lesen (z. B. Ablage von Paperless – Dateien bleiben liegen)
    "paperless_installiert": (bool, False),
    "paperless_eingangsordner": (str, "" if DESKTOP else "/share/paperless/consume"),
    # Belege aus Paperless abholen (Finanzen → Ausgaben): Adresse, API-Token (geheim) und Tag der Ausgaben-Belege
    "paperless_url": (str, ""), "paperless_token": (str, ""), "paperless_tag": (int, 0), "paperless_tag_name": (str, ""),
    "update_pruefen": (bool, True),   # nur Desktop-Version: beim Start nach neuer Version suchen
    "mahnfrist_tage": (int, 7),       # Frist in Zahlungserinnerung/Mahnung (Tage ab Datum)
    "basiszins": (float, 1.27),       # seit 1.17: zuletzt verwendeter Basiszinssatz (Verzugszinsen in der Mahnung)
    "ruecklage_prozent": (int, 25),   # seit 1.18: so viel vom Gewinn fürs Finanzamt zurücklegen (0 = nicht anzeigen)
    "ruecklage_art": (str, "schaetzung"),   # seit 1.27: schaetzung (nach der Steuer-Schätzung) | prozent (fester Anteil)
    # seit 1.19: Zeitaufwand je Auftritt (Stunden) für den Stundenlohn, wenn nichts Eigenes eingetragen ist
    "aufwand_vorbereitung": (float, 2.0), "aufwand_aufbau": (float, 1.5), "aufwand_abbau": (float, 1.0),
    # seit 1.19: DATEV-Export – Nummern vom Steuerberater, Kontenrahmen und eigene Konten (JSON)
    "datev_berater": (str, ""), "datev_mandant": (str, ""), "datev_skr": (str, "03"), "datev_konten": (str, ""),
    "steuerberater_email": (str, ""),   # seit 1.19: Export per Mail an den Steuerberater
    # seit 1.17: Anfahrt als Position im Angebot bzw. in der Rechnung (Kilometer × Satz, Freikilometer)
    "anfahrt_satz": (float, 0.50), "anfahrt_frei_km": (int, 0), "anfahrt_hin_rueck": (bool, True),
    "sicherung_erinnerung_tage": (int, 30),
    "sicherung_kopie_ordner": (str, ""),   # nur Desktop: tägliche verschlüsselte Sicherung in diesen Ordner (Cloud, NAS)
    "nachfassen_tage": (int, 7),      # Startseite erinnert an Angebote ohne Antwort nach so vielen Tagen (0 = nie)
    # seit 1.16: Belege aus dem Postfach (IMAP) nach eigenen Regeln abholen
    "postfach_an": (bool, False), "postfach_regeln": (str, "[]"), "postfach_ab": (str, ""),
    "imap_server": (str, ""), "imap_port": (int, 993),
    # seit 1.17: Benachrichtigungen (Glocke in Home Assistant bzw. Mitteilung am Computer – nicht aufs Handy)
    "meldung_an": (bool, False), "meldung_zeit": (str, "09:00"),
    "meldung_arten": (str, json.dumps(list(meldungen.ARTEN))),
    # E-Mail-Versand über das eigene Postfach (beliebiger Anbieter / eigener Server)
    "absender_email": (str, ""), "smtp_server": (str, ""), "smtp_port": (int, 587),
    "smtp_sicherheit": (str, "starttls"), "smtp_benutzer": (str, ""), "smtp_passwort": (str, ""),
    "mail_antwort_an": (str, ""), "mail_kopie_an_mich": (bool, True),
    **{k: (str, v) for k, v in mail.VORLAGEN.items()},
    **{k: (str, v) for k, v in mail.WA_VORLAGEN.items()},   # seit 1.20: WhatsApp-Texte
}
GEHEIM = set(db.GEHEIM)   # wird nie an den Browser zurückgegeben


def _ohne_geheimnisse(a):
    return {k: ("" if k in GEHEIM else v) for k, v in a.items()} | {"smtp_passwort_gesetzt": bool(a.get("smtp_passwort")),
                                                                    "paperless_token_gesetzt": bool(a.get("paperless_token"))}


def _app_version():
    """Version aus config.yaml (im Container nach /app kopiert, lokal eine Ebene höher)."""
    hier = os.path.dirname(os.path.abspath(__file__))
    for pfad in (os.path.join(hier, "config.yaml"), os.path.join(hier, "..", "config.yaml")):
        try:
            with open(pfad, encoding="utf-8") as f:
                for zeile in f:
                    if zeile.startswith("version:"):
                        return zeile.split(":", 1)[1].strip().strip('"\'')
        except OSError:
            continue
    return "unbekannt"


APP_VERSION = _app_version()


def _ha_optionen():
    """Werte aus der App-Konfiguration in Home Assistant (nur noch für die einmalige Übernahme)."""
    try:
        with open(OPTIONS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {}


def absender():
    """Alle Einstellungen (Absender, Bank, Nummernkreise, Paperless …) mit Standardwerten."""
    gespeichert = db.get_settings()
    if "_uebernommen" not in gespeichert:
        # Erster Start mit Einstellungen in der App: bisherige Home-Assistant-Konfiguration übernehmen
        ha = _ha_optionen()
        gespeichert = {k: ha[k] for k in FELDER if ha.get(k) is not None}
        db.save_settings(gespeichert | {"_uebernommen": True})
    return {k: gespeichert.get(k, standard) for k, (_, standard) in FELDER.items()}


# ---------- Absender eines ausgestellten Belegs ----------
#
# Ein festgeschriebener Beleg behält den Absender, mit dem er ausgestellt wurde (Anschrift, Bank, Steuerangaben) –
# sonst trüge die alte Rechnung nach einem Umzug die neue Anschrift. Regeln:
# - Jedes Erzeugen eines Beleg-PDFs nimmt absender_fuer(), jedes Festschreiben übergibt absender_jetzt().
# - Entwürfe und Angebote folgen den Einstellungen. Ändert sich dort der Absender, fragt settings_put,
#   welche Entwürfe schon verschickt sind – die werden mit dem bisherigen Absender festgeschrieben.
# - Eine Mahnung hält ihren eigenen fest (neues Schreiben), der GiroCode am Bildschirm nimmt immer das aktuelle Konto.

ABSENDER_FRAGE = ("name", "strasse", "plz_ort", "ort_fuer_datum", "telefon", "bank_name", "kontoinhaber", "iban", "bic",
                  "girocode", "steuernummer", "ust_idnr")
ABSENDER_FELDER = ABSENDER_FRAGE + ("kleinunternehmer",)    # nur für ältere Belege ohne eigene Steuerangabe
ABSENDER_FELDER += ("pdf_stil", "pdf_akzent", "pdf_logo")   # seit 1.19.6: ausgestellte Belege behalten ihr Aussehen


GIROCODE_SEIT = "2026-11-17"     # Version 0.15.0: erste Rechnungen mit QR-Code zum Bezahlen


def absender_jetzt(quelle="festgeschrieben", a=None):
    """Festzuhaltender Absender – None, solange noch keiner eingetragen ist (dann wird er später nachgetragen)."""
    a = a or absender()
    if not all(str(a.get(k) or "").strip() for k in ("name", "strasse", "plz_ort")):
        return None
    return {k: a.get(k) for k in ABSENDER_FELDER} | {"quelle": quelle}


def absender_fuer(beleg, a=None):
    """Einstellungen für das PDF dieses Belegs."""
    a, fest = a or absender(), beleg.get("absender") or {}
    if fest and "pdf_stil" not in fest:     # vor 1.19.6 ausgestellt: sieht weiter aus wie damals
        fest = fest | {"pdf_stil": "bisher", "pdf_akzent": "", "pdf_logo": ""}
    # seit 1.19.6: kein QR-Code auf Rechnungen, die nie einen hatten – importierte (Original ohne QR) und solche von vor
    # dem GiroCode (0.15.0 – angelegt vorher), deren Absender erst später nachgetragen wurde (mit den damals aktuellen Einstellungen)
    if fest.get("quelle") == "import" or (fest.get("quelle") == "nachgetragen" and (beleg.get("erstellt") or "9999") < GIROCODE_SEIT):
        fest = fest | {"girocode": False}
    return a | {k: fest[k] for k in ABSENDER_FELDER if k in fest}


def absender_festhalten():
    """Beim Programmstart, nach dem Einspielen einer Sicherung und nach dem Speichern der Einstellungen."""
    n = db.absender_nachtragen(absender_jetzt("nachgetragen"))
    if n:
        print(f"Absender bei {n} festgeschriebenen Belegen festgehalten", flush=True)
    return n


def pdf_dir():
    return absender().get("pdf_ordner") or os.path.join(db.DATA_DIR, "pdf")


# ---------- Frontend ----------

def _asset_version(name):
    """Kurzer Inhalts-Hash – ändert sich bei jedem Update, damit Browser keine alten Dateien nutzen."""
    with open(os.path.join(STATIC_DIR, name), "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:10]


@app.get("/")
def index():
    with open(os.path.join(STATIC_DIR, "index.html"), encoding="utf-8") as f:
        html = f.read()
    # seit 1.27.1: alle Skripte und Stile – früher nur eine feste Liste, neuere Dateien (z. B. preisliste.js) blieben alt im Browser
    html = re.sub(r'"static/([\w.-]+\.(?:js|css))"', lambda m: f'"static/{m.group(1)}?v={_asset_version(m.group(1))}"', html)
    return Response(html, mimetype="text/html", headers={"Cache-Control": "no-cache"})


@app.get("/static/<path:name>")
def static_files(name):
    resp = send_from_directory(STATIC_DIR, name)
    resp.headers["Cache-Control"] = "no-cache"
    return resp


# ---------- Einstellungen ----------

# ---------- Aussehen der PDFs (seit 1.19.6): Logo und Vorschau ----------

LOGO_MAX_BYTES = 5 * 1024 * 1024
LOGO_MAX_PIXEL = 40_000_000


def logo_pruefen(daten):
    """Hochgeladenes Bild → sauberes PNG (höchstens 1200 × 600 Pixel). Nur echte PNG/JPEG/WebP; alles wird neu
    gezeichnet, damit nichts Fremdes aus der Datei ins PDF gelangt. ValueError mit Text für den Nutzer."""
    from PIL import Image
    if not daten:
        raise ValueError("Keine Datei")
    if len(daten) > LOGO_MAX_BYTES:
        raise ValueError("Das Logo ist zu groß (höchstens 5 MB).")
    Image.MAX_IMAGE_PIXELS = LOGO_MAX_PIXEL
    try:
        with Image.open(io.BytesIO(daten)) as b:
            if b.format not in ("PNG", "JPEG", "WEBP"):
                raise ValueError("Bitte ein Logo als PNG, JPG oder WebP hochladen.")
            if b.width * b.height > LOGO_MAX_PIXEL:
                raise ValueError("Das Bild hat zu viele Pixel.")
            b.load()
            bild = b.convert("RGBA")
    except ValueError:
        raise
    except Exception as e:   # noqa: BLE001 – kaputtes oder unbekanntes Bild
        raise ValueError("Das Bild lässt sich nicht öffnen.") from e
    box = bild.getbbox()      # durchsichtigen Rand abschneiden
    if box:
        bild = bild.crop(box)
    bild.thumbnail((1200, 600))
    if min(bild.size) < 1:
        raise ValueError("Das Bild ist leer.")
    aus = io.BytesIO()
    bild.save(aus, "PNG", optimize=True)
    return aus.getvalue()


@app.post("/api/einstellungen/logo")
def logo_hochladen():
    datei = request.files.get("datei") or abort(400)
    try:
        png = logo_pruefen(datei.read(LOGO_MAX_BYTES + 1))
    except ValueError as e:
        return _fehler(str(e))
    db.save_settings({"pdf_logo": db.logo_speichern(png)})
    return jsonify({"ok": True, "pdf_logo": db.get_settings()["pdf_logo"]})


@app.delete("/api/einstellungen/logo")
def logo_entfernen():
    db.save_settings({"pdf_logo": ""})      # das Bild selbst bleibt – ausgestellte Belege zeigen es weiter
    return "", 204


@app.get("/api/einstellungen/logo")
def logo_bild():
    png = db.logo_lesen(absender().get("pdf_logo")) or abort(404)
    return Response(png, mimetype="image/png", headers={"Cache-Control": "no-cache"})


VORSCHAU_KUNDE = {"name": "Laura & Tim Muster", "strasse": "Lindenallee 12", "plz": "54321", "ort": "Beispielstadt"}


@app.get("/api/einstellungen/pdf-vorschau")
def pdf_vorschau():
    """Beispielrechnung mit dem eigenen Absender im gewählten Stil (noch ohne zu speichern) – ausgedachter Kunde."""
    a = absender()
    stil = request.args.get("stil", a.get("pdf_stil"))
    akzent = request.args.get("akzent", a.get("pdf_akzent")) or ""
    if stil not in pdf_stile.STILE or (akzent and not re.fullmatch(r"#[0-9a-fA-F]{6}", akzent)):
        return _fehler("Unbekannter Stil oder keine Farbe")
    a = a | {"pdf_stil": stil, "pdf_akzent": akzent}
    for k, v in (("name", "Max Beispiel"), ("strasse", "Plattenweg 7"), ("plz_ort", "12345 Musterstadt")):
        a[k] = a.get(k) or v
    heute = date.today()
    tag = (heute + timedelta(days=60)).isoformat()
    inv = {"nummer": "Beispiel", "datum": heute.isoformat(), "kunde": VORSCHAU_KUNDE, "art": request.args.get("art") or "rechnung",
           "gueltig_bis": (heute + timedelta(days=30)).isoformat(),
           "positionen": [{"beschreibung": "DJ – Hochzeit – 17:00 Uhr bis 2:00 Uhr", "lieferdatum": tag, "preis": 1150},
                          {"beschreibung": "Licht-Paket – 8 Akku-Uplights, Farbe passend zur Deko", "lieferdatum": tag, "preis": 180},
                          {"beschreibung": "Anfahrt – 48 km", "lieferdatum": tag, "preis": 40}],
           "zahlungsbedingung": "Bitte überweisen Sie den Betrag innerhalb von 14 Tagen auf das unten genannte Konto.",
           "kleinunternehmer": a.get("kleinunternehmer")}
    st = _steuer(1370, a)
    inv |= {"ust_satz": st["ust_satz"], "gesamt": st["gesamt"]}
    if inv["art"] != "angebot":
        inv.pop("art")
    return Response(build_invoice_pdf(inv, a), mimetype="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="Vorschau.pdf"', "Cache-Control": "no-store"})


@app.get("/api/einstellungen")
def settings_get():
    return jsonify(_ohne_geheimnisse(absender()))


@app.put("/api/einstellungen")
def settings_put():
    daten = _daten()
    werte, fehler = {}, []
    for k, (typ, standard) in FELDER.items():
        if k not in daten:
            continue
        v = daten[k]
        if k in GEHEIM:
            if v is None:          # ausdrücklich löschen
                werte[k] = ""
            elif v:                # leeres Feld = gespeichertes Passwort behalten
                werte[k] = v
            continue
        if typ is float:
            try:
                werte[k] = round(float(str(v).replace(",", ".")), 2)
            except (TypeError, ValueError):
                fehler.append(f"„{k}“ muss eine Zahl sein")
                continue
            if k == "basiszins":   # kann negativ sein (2013–2022)
                if not -10 <= werte[k] <= 20:
                    fehler.append("Basiszinssatz unplausibel")
            elif k.startswith("aufwand_"):   # seit 1.19: Stunden
                if not 0 <= werte[k] <= 24:
                    fehler.append("Zeitaufwand: 0 bis 24 Stunden")
            elif not 0 < werte[k] <= 5:
                fehler.append(f"„{k}“ muss zwischen 0 und 5 liegen")
        elif typ is bool:
            werte[k] = bool(v)
        elif typ is int:
            try:
                werte[k] = int(v)
            except (TypeError, ValueError):
                fehler.append(f"„{k}“ muss eine Zahl sein")
                continue
            null_erlaubt = k in ("sicherung_erinnerung_tage", "paperless_tag", "nachfassen_tage", "anfahrt_frei_km", "ruecklage_prozent")
            if k == "ruecklage_prozent" and werte[k] > 60:
                fehler.append("Rücklage: höchstens 60 %")
            if werte[k] < (0 if null_erlaubt else 1):
                fehler.append(f"„{k}“ muss mindestens {0 if null_erlaubt else 1} sein")
        elif k.startswith(("mail_text_", "wa_text_")):
            werte[k] = (v or "").rstrip() if (v or "").strip() else standard   # leere Vorlage → Standardtext
        else:
            werte[k] = (v or "").strip()
            if k.startswith("mail_betreff_") and not werte[k]:
                werte[k] = standard
    if "ruecklage_art" in werte and werte["ruecklage_art"] not in ("schaetzung", "prozent"):
        fehler.append("Rücklage: nach der Schätzung oder fester Anteil")
    if werte.get("datev_berater") and not re.fullmatch(r"\d{4,7}", werte["datev_berater"]):
        fehler.append("DATEV-Beraternummer: 4 bis 7 Ziffern")
    if werte.get("datev_mandant") and not re.fullmatch(r"\d{1,5}", werte["datev_mandant"]):
        fehler.append("DATEV-Mandantennummer: 1 bis 5 Ziffern")
    if "datev_skr" in werte and werte["datev_skr"] not in ("03", "04"):
        fehler.append("Kontenrahmen: SKR 03 oder SKR 04")
    if "datev_konten" in werte:
        werte["datev_konten"], f = datev.konten_pruefen(werte["datev_konten"])
        fehler += f
    if "postfach_regeln" in werte:   # seit 1.16: Liste von Regeln als JSON
        try:
            werte["postfach_regeln"] = postfach.regeln_pruefen(werte["postfach_regeln"])
        except ValueError as e:
            fehler.append(str(e))
    for k, pruefen in (("meldung_arten", meldungen.arten_pruefen), ("meldung_zeit", meldungen.zeit_pruefen)):
        if k in werte:   # seit 1.17
            try:
                werte[k] = pruefen(werte[k])
            except ValueError as e:
                fehler.append(str(e))
    werte.pop("pdf_logo", None)       # seit 1.19.6: nur über /api/einstellungen/logo
    if werte.get("pdf_stil", "bisher") not in pdf_stile.STILE:
        fehler.append("Unbekannter Stil für die PDFs")
    if werte.get("pdf_akzent") and not re.fullmatch(r"#[0-9a-fA-F]{6}", werte["pdf_akzent"]):
        fehler.append("Akzentfarbe: bitte eine Farbe wählen")
    for k in ("nummer_praefix", "angebot_praefix"):   # seit 1.17: kommt in Dateinamen – nur einfache Zeichen
        if werte.get(k) and not re.fullmatch(r"[A-Za-z0-9._-]{1,10}", werte[k]):
            fehler.append("Präfix: höchstens 10 Zeichen, nur Buchstaben, Ziffern, Punkt, Binde- und Unterstrich")
    if werte.get("postfach_ab") and not _ist_datum(werte["postfach_ab"]):
        fehler.append("„Mails ab“ ist kein gültiges Datum")
    if werte.get("belege_ordner") and not glob.has_magic(werte["belege_ordner"]):   # seit 1.19.13: nicht zu weit gefasst
        verschieben = werte.get("belege_ordner_verschieben", absender().get("belege_ordner_verschieben", True))
        grund = finanzen._ordner_zu_weit(werte["belege_ordner"], verschieben)
        if grund:
            fehler.append(grund)
    if werte.get("fahrzeug", "privat") not in ("privat", "betrieb"):
        fehler.append("Fahrzeug muss „privat“ oder „betrieb“ sein")
    if werte.get("smtp_sicherheit", "starttls") not in mail.SICHERHEIT:
        fehler.append("Unbekannte Verschlüsselung")
    for k in ("absender_email", "mail_antwort_an", "steuerberater_email"):
        if werte.get(k):
            try:
                mail.adressen(werte[k])
            except ValueError:
                fehler.append(f"Ungültige E-Mail-Adresse: {werte[k]}")
    if fehler:
        return jsonify({"error": "; ".join(fehler)}), 400
    alt = absender()
    bisher = absender_jetzt(a=alt)
    anders = {k for k in ABSENDER_FRAGE if k in werte and _normal(werte[k]) != _normal(alt.get(k))} if bisher else set()
    rechnungen = db.list_invoices() if anders else []
    entwuerfe = [r for r in rechnungen if not r["festgeschrieben"]]
    if entwuerfe:
        ids = daten.get("schon_verschickt")
        if not isinstance(ids, list) or not all(type(i) is int for i in ids):
            return jsonify({"error": "Absender geändert: Bitte angeben, welche offenen Rechnungen schon verschickt sind.",
                            "offene_rechnungen": [{"id": r["id"], "nummer": r["nummer"], "datum": r["datum"],
                                                   "kunde": r["kunde"].get("name", ""), "gesamt": r["gesamt"]} for r in entwuerfe]}), 409
        for r in entwuerfe:
            if r["id"] in ids:
                db.festschreiben(r["id"], bisher)
    hinweise = []
    if any(k in werte and _normal(werte[k]) != _normal(alt.get(k)) for k in ("kleinunternehmer", "fahrzeug")):
        abschluss.jahre_festhalten(alt)   # frühere Jahre behalten ihre bisherigen Werte
        hinweise.append(f"Kleinunternehmer bzw. Fahrzeug gelten ab {date.today().year}. Frühere Jahre behalten ihre Werte "
                        "(änderbar unter „Frühere Jahre“).")
    if (alt.get("smtp_passwort") and "smtp_passwort" not in werte
            and _smtp_anders((alt.get("smtp_server"), alt.get("smtp_benutzer")),
                             (werte.get("smtp_server", alt.get("smtp_server")), werte.get("smtp_benutzer", alt.get("smtp_benutzer"))))):
        werte["smtp_passwort"] = ""
        hinweise.append("Postausgangsserver oder Benutzer geändert: Das gespeicherte E-Mail-Passwort wurde entfernt – bitte neu eingeben.")
    if (alt.get("paperless_token") and "paperless_token" not in werte and "paperless_url" in werte
            and finanzen.paperless.adresse(werte["paperless_url"]) != finanzen.paperless.adresse(alt.get("paperless_url"))):
        werte["paperless_token"] = ""
        hinweise.append("Paperless-Adresse geändert: Bitte unter „Verbindung prüfen“ neu anmelden.")
    db.save_settings(werte)
    absender_festhalten()
    a = absender()
    # Hinweise zu Ordnern (kein Fehler – der Ordner kann z. B. erst später angelegt werden)
    ordner = (a.get("belege_ordner") or "").strip()
    if ordner and "*" not in ordner and not os.path.isdir(ordner) and not os.path.isdir(os.path.dirname(os.path.abspath(ordner))):
        hinweise.append(f"Belege-Ordner {ordner} wurde nicht gefunden.")
    if a["paperless_installiert"] and not os.path.isdir(a["paperless_eingangsordner"] or "-"):
        hinweise.append(f"Paperless-Eingangsordner {a['paperless_eingangsordner'] or '(leer)'} wurde nicht gefunden.")
    if anders & {"iban", "bic", "kontoinhaber"}:
        n = sum(1 for r in db.list_invoices() if r["festgeschrieben"] and not r["bezahlt"] and not r["storniert_durch"] and not r["storno_von"])
        if n:
            hinweise.append(f"{n} offene festgeschriebene Rechnung{'' if n == 1 else 'en'} zeig{'t' if n == 1 else 'en'} weiter das bisherige Konto. "
                            "Neue Mahnungen und der QR-Code am Bildschirm nehmen das neue.")
    return jsonify({"einstellungen": _ohne_geheimnisse(a), "hinweise": hinweise})


def _smtp_anders(alt, neu):
    """(Server, Benutzer) verglichen ohne Groß-/Kleinschreibung und Leerzeichen."""
    return [str(x or "").strip().lower() for x in alt] != [str(x or "").strip().lower() for x in neu]


def _normal(wert):
    return bool(wert) if isinstance(wert, bool) else " ".join(str(wert or "").split())


# ---------- Update-Prüfung (nur Desktop-Version) ----------

UPDATE_URL = os.environ.get("DJOS_UPDATE_URL",
                            "https://api.github.com/repos/DJMalte96/dj-office-studio/releases/latest")
_update_cache = {"zeit": 0, "ergebnis": None}


def _version_tupel(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


def _ssl_kontext():
    """Zertifikate aus certifi: Die gebündelte Desktop-App findet die System-Zertifikate sonst nicht."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


@app.get("/api/update")
def update_check():
    """Neuestes Release auf GitHub mit der installierten Version vergleichen (höchstens alle 6 Stunden)."""
    if not DESKTOP or not absender()["update_pruefen"]:
        return jsonify({"aktiv": False})
    if _update_cache["ergebnis"] and time.time() - _update_cache["zeit"] < 6 * 3600:
        return jsonify(_update_cache["ergebnis"])
    try:
        req = urllib.request.Request(UPDATE_URL, headers={"User-Agent": "DJ-Office-Studio-Desktop",
                                                          "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=5, context=_ssl_kontext()) as r:
            daten = json.loads(r.read())
        neueste = re.sub(r"^[^\d]*", "", daten.get("tag_name", ""))   # „desktop-v0.11.0“ → „0.11.0“
        selbstupdate.merken(daten)
        installierbar, grund = selbstupdate.moeglich(daten)
        ergebnis = {"aktiv": True, "installiert": APP_VERSION, "neueste": neueste,
                    "verfuegbar": _version_tupel(neueste) > _version_tupel(APP_VERSION),
                    "url": daten.get("html_url"),
                    "installierbar": installierbar, "installier_grund": grund}   # seit 1.21: Selbst-Update
    except Exception as e:   # offline o. Ä. – kein Fehler für den Nutzer, nur kein Hinweis
        app.logger.warning("Update-Prüfung nicht möglich: %s", e)
        return jsonify({"aktiv": True, "fehler": True, "installiert": APP_VERSION})
    _update_cache.update(zeit=time.time(), ergebnis=ergebnis)
    return jsonify(ergebnis)


@app.post("/api/update/installieren")
def update_installieren():
    """Seit 1.21: neueste Version herunterladen, prüfen, Daten sichern, App tauschen und neu starten (selbstupdate.py)."""
    if not DESKTOP:
        return jsonify({"error": "Nur in der Desktop-App möglich."}), 400
    u = _update_cache["ergebnis"]
    if not u or not u.get("verfuegbar"):
        return jsonify({"error": "Keine neuere Version gefunden."}), 409
    ok, grund = selbstupdate.starten(APP_VERSION)
    return (jsonify(selbstupdate.stand_json()), 202) if ok else (jsonify({"error": grund}), 409)


@app.get("/api/update/stand")
def update_stand():
    return jsonify(selbstupdate.stand_json())


def _absender_fehlt(a):
    """Angaben, ohne die eine Rechnung nicht vollständig ist (Absender, Bank, ggf. Steuernummer)."""
    fehlt = [t for k, t in (("name", "Name"), ("strasse", "Straße"), ("plz_ort", "PLZ und Ort"), ("iban", "IBAN"))
             if not (a.get(k) or "").strip()]
    if not a.get("kleinunternehmer") and not (a.get("steuernummer") or a.get("ust_idnr") or "").strip():
        fehlt.append("Steuernummer oder USt-IdNr.")
    return fehlt


@app.get("/api/absender")
def get_absender():
    a = absender()
    fehlt = _absender_fehlt(a)
    return jsonify({k: a.get(k) for k in ("name", "strasse", "plz_ort", "ort_fuer_datum")}
                   | {"vollstaendig": not fehlt, "fehlt": fehlt,
                      "kleinunternehmer": bool(a.get("kleinunternehmer")), "ust_satz": a.get("ust_satz") or 19,
                      "paperless": bool(a.get("paperless_installiert")),
                      "paperless_belege": bool(a.get("paperless_installiert") and a.get("paperless_url")
                                               and a.get("paperless_token") and a.get("paperless_tag")),
                      "paperless_tag_name": a.get("paperless_tag_name") or "",
                      "angebot_gueltigkeit_tage": a.get("angebot_gueltigkeit_tage") or 30,
                      "nachfassen_tage": a.get("nachfassen_tage", 7),
                      "mail": mail.konfiguriert(a),
                      "sicherung": _sicherung_status(a),
                      "hinweis_bestaetigt": db.get_settings().get("_hinweis_bestaetigt", 0) >= HINWEIS_VERSION,
                      "rundgang_anbieten": bool(db.get_settings().get("_rundgang_anbieten")),
                      "einrichtung_anbieten": bool(db.get_settings().get("_einrichtung_anbieten")),   # seit 1.19.12
                      "fahrt_standard": bool(a.get("fahrt_standard")), "kartendienst": bool(a.get("kartendienst")),
                      "fahrzeug": a.get("fahrzeug"), "km_satz": a.get("km_satz"),
                      "basiszins": a.get("basiszins"),   # seit 1.17
                      "ruecklage_prozent": a.get("ruecklage_prozent"),   # seit 1.18
                      "ruecklage_art": a.get("ruecklage_art") or "schaetzung",   # seit 1.27
                      "aufwand_vorbereitung": a.get("aufwand_vorbereitung"), "aufwand_aufbau": a.get("aufwand_aufbau"),
                      "aufwand_abbau": a.get("aufwand_abbau"),   # seit 1.19
                      "anfahrt_satz": a.get("anfahrt_satz"), "anfahrt_frei_km": a.get("anfahrt_frei_km"),
                      "anfahrt_hin_rueck": bool(a.get("anfahrt_hin_rueck")),
                      "version": APP_VERSION,
                      "fenster": DESKTOP and os.environ.get("DJOS_FENSTER") == "1",
                      "desktop": DESKTOP})


# Hinweis „Nutzung ohne Gewähr“ beim ersten Start. Bei einer inhaltlichen Änderung des Textes
# HINWEIS_VERSION erhöhen – dann erscheint er einmal erneut.
HINWEIS_VERSION = 1


@app.post("/api/rundgang")
def tour_offered():
    """Frage nach dem Rundgang beantwortet (Los geht's oder Später) – nicht noch einmal anbieten."""
    db.save_settings({"_rundgang_anbieten": False})
    return "", 204


@app.post("/api/einrichtung")
def setup_done():
    """Seit 1.19.12: Einrichtungs-Assistent beendet oder abgebrochen – nicht noch einmal von selbst öffnen."""
    db.save_settings({"_einrichtung_anbieten": False})
    return "", 204


@app.post("/api/hinweis")
def notice_confirm():
    db.save_settings({"_hinweis_bestaetigt": HINWEIS_VERSION,
                      "_hinweis_bestaetigt_am": datetime.now().isoformat(timespec="seconds")})
    return "", 204


# ---------- Stammdaten (Kunden, Textbausteine, Zahlungsbedingungen) ----------

STAMM_MAX = {"text": 5000, "titel": 200}   # Zeichen; übrige Textfelder (Name, Anschrift, E-Mail …) höchstens 300


def _clean(table, data):
    out = {}
    for col in db.TABLES[table]:
        v = data.get(col)
        if col in ("preis", "grundpreis", "grundstunden", "stundensatz"):
            v = float(v) if v not in (None, "") else None
        elif col.startswith("aufwand_"):   # seit 1.29: Stunden je Rechnungsposten, leer = Einstellungen
            try:
                v = round(float(str(v).replace(",", ".")), 2) if v not in (None, "") else None
            except ValueError:
                v = -1
            if v is not None and not 0 <= v <= 24:
                abort(Response(json.dumps({"error": "Vorbereitung, Aufbau und Abbau bitte in Stunden zwischen 0 und 24, z. B. 0,5"}),
                               400, mimetype="application/json"))
        elif col == "sortierung":
            v = int(v or 0)
        elif col == "erledigt":
            v = 1 if v in (True, 1, "1", "true", "on") else 0
        else:
            v = str(v or "").strip()[:STAMM_MAX.get(col, 300)]
        out[col] = v
    if table == "kunden":   # seit 1.27
        try:
            out["leitweg_id"] = zugferd.leitweg_id(out.get("leitweg_id"))
        except ValueError as e:
            abort(Response(json.dumps({"error": str(e)}), 400, mimetype="application/json"))
    if table == "textbausteine" and out["titel"] and not out["text"]:
        out["text"] = db.anlass_text(out["titel"])  # Anlass ohne eigene Vorlage → Standardtext
    required = {"kunden": "name", "textbausteine": "titel", "zahlungsbedingungen": "text"}[table]
    if not out[required]:
        abort(Response(json.dumps({"error": f"Feld '{required}' fehlt"}), 400,
                       mimetype="application/json"))
    if table != "kunden" and not out.get("titel"):
        out["titel"] = out["text"][:40]
    return out


def _register_crud(table):
    def list_():
        return jsonify(db.list_items(table, request.args.get("q")))

    def create():
        return jsonify({"id": db.save_item(table, _clean(table, _daten()))}), 201

    def update(item_id):
        db.save_item(table, _clean(table, _daten()), item_id)
        return jsonify({"id": item_id})

    def delete(item_id):
        db.delete_item(table, item_id)
        return "", 204

    app.add_url_rule(f"/api/{table}", f"{table}_list", list_, methods=["GET"])
    app.add_url_rule(f"/api/{table}", f"{table}_create", create, methods=["POST"])
    app.add_url_rule(f"/api/{table}/<int:item_id>", f"{table}_update", update, methods=["PUT"])
    app.add_url_rule(f"/api/{table}/<int:item_id>", f"{table}_delete", delete, methods=["DELETE"])


for _t in db.TABLES:
    _register_crud(_t)


# ---------- Rechnungen ----------

def _ist_datum(text):
    """Leer oder gültiges Datum JJJJ-MM-TT (die Datumsfelder der Oberfläche liefern bei Tippfehlern den Rohtext)."""
    if not text:
        return True
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", text)) and bool(date.fromisoformat(text))
    except ValueError:
        return False


def _nachlass(positionen):
    """Seit 1.16: eine Position „Nachlass“ – Prozent oder fester Betrag auf die übrigen Positionen (ohne Anzahlungs-Abzüge).
    Der Betrag wird hier berechnet, nicht aus dem Browser übernommen. Rückgabe: Fehlertexte."""
    nl = [p for p in positionen if p.get("nachlass")]
    if not nl:
        return []
    if len(nl) > 1:
        return ["Bitte nur einen Nachlass je Beleg"]
    p, n = nl[0], nl[0]["nachlass"]
    if not isinstance(n, dict) or n.get("art") not in ("prozent", "betrag"):
        return ["Nachlass ungültig"]
    try:
        wert = round(float(str(n.get("wert")).replace(",", ".")), 2)
    except (TypeError, ValueError):
        return ["Bitte beim Nachlass einen Wert eintragen"]
    basis = round(sum(q["preis"] for q in positionen if q is not p and not q.get("anzahlung_id") and not q.get("optional")
                      and isinstance(q.get("preis"), float)), 2)
    if wert <= 0 or (n["art"] == "prozent" and wert > 100) or (n["art"] == "betrag" and wert > max(basis, 0)):
        return ["Der Nachlass muss größer als 0 und höchstens so hoch wie der Betrag sein"]
    p["nachlass"] = {"art": n["art"], "wert": wert}
    p["preis"] = -(round(basis * wert / 100, 2) if n["art"] == "prozent" else wert)
    if not p.get("lieferdatum"):   # gleiches Datum wie die Leistung (Pflichtangabe je Position)
        p["lieferdatum"] = max((q.get("lieferdatum") or "" for q in positionen if q is not p), default="")
    return []


def _zuschlag(positionen):
    """Seit 1.22: eine Position „Zuschlag“ (Silvester, Feiertag …) – Prozent auf die übrigen Positionen (ohne Nachlass
    und Anzahlungs-Abzüge). Der Betrag wird hier berechnet. Rückgabe: Fehlertexte."""
    zs = [p for p in positionen if p.get("zuschlag")]
    if not zs:
        return []
    if len(zs) > 1:
        return ["Bitte nur einen Zuschlag je Beleg"]
    p, z = zs[0], zs[0]["zuschlag"]
    try:
        prozent = round(float(str(z.get("prozent")).replace(",", ".")), 2) if isinstance(z, dict) else None
    except (TypeError, ValueError):
        prozent = None
    if prozent is None or not 0 < prozent <= 200:
        return ["Zuschlag ungültig – bitte zwischen 0 und 200 %"]
    basis = round(sum(q["preis"] for q in positionen if q is not p and not q.get("anzahlung_id") and not q.get("nachlass")
                      and not q.get("optional") and isinstance(q.get("preis"), float)), 2)
    p["zuschlag"] = {"prozent": prozent}
    p["preis"] = round(max(basis, 0) * prozent / 100, 2)
    if not p.get("lieferdatum"):
        p["lieferdatum"] = max((q.get("lieferdatum") or "" for q in positionen if q is not p), default="")
    return []


def _wahl(positionen, angebot):
    """Seit 1.23: Wahl-Positionen („optional“) im Angebot – stehen mit Preis im PDF, zählen aber nicht zur Summe.
    In Rechnungen gibt es sie nicht: beim Übernehmen wählt man aus, was der Kunde gebucht hat."""
    for p in positionen:
        p["optional"] = p.get("optional") in (True, 1, "1", "true", "on")
    wahl = [p for p in positionen if p["optional"]]
    if not wahl:
        return []
    if not angebot:
        return ["Wahl-Positionen gibt es nur im Angebot – in der Rechnung bitte nur gebuchte Leistungen"]
    if any(p.get("nachlass") or p.get("zuschlag") or p.get("anzahlung_id") for p in wahl):
        return ["Nachlass und Zuschlag können keine Wahl-Position sein"]
    if len(wahl) == len(positionen):
        return ["Mindestens eine Position darf nicht optional sein"]
    if any(p["preis"] < 0 for p in wahl):
        return ["Eine Wahl-Position braucht einen Preis von mindestens 0 €"]
    return []


def _validate_invoice(data, inv_id=None, check_number=True, art="rechnung", pflicht=True):
    """pflicht=False (PDF-Vorschau): Pflichtangaben einer Rechnung noch nicht erzwingen."""
    angebot = art == "angebot"
    wort = "Angebotsnummer" if angebot else "Rechnungsnummer"
    errors = []
    kunde = data.get("kunde") or {}
    if not (kunde.get("name") or "").strip():
        errors.append("Kundenname fehlt")
    if kunde.get("leitweg_id"):   # seit 1.27: XRechnung an Behörden
        try:
            kunde["leitweg_id"] = zugferd.leitweg_id(kunde["leitweg_id"])
        except ValueError as e:
            errors.append(str(e))
    nummer = (data.get("nummer") or "").strip()
    if not nummer:
        errors.append(f"{wort} fehlt")
    elif check_number and db.number_taken(nummer, inv_id, "angebote" if angebot else "rechnungen"):
        errors.append(f"{wort} {nummer} ist bereits vergeben" + (" (an ein Angebot im Papierkorb – dort endgültig löschen, um die Nummer"
                                                                " wieder zu nutzen)" if angebot and db.nummer_im_papierkorb(nummer, "angebote") else ""))
    positionen = [p for p in data.get("positionen") or [] if (p.get("beschreibung") or "").strip()]
    if not positionen:
        errors.append("Mindestens eine Position mit Beschreibung angeben")
    if not _ist_datum(data.get("datum")):
        errors.append(f"Ungültiges {'Angebots' if angebot else 'Rechnungs'}datum: {data.get('datum')}")
    if angebot and not _ist_datum(data.get("gueltig_bis")):
        errors.append(f"Ungültiges Datum bei „Gültig bis“: {data.get('gueltig_bis')}")
    for p in positionen:
        if not _ist_datum(p.get("lieferdatum")):
            errors.append(f"Ungültiges Datum bei „{p['beschreibung'][:30]}“: {p.get('lieferdatum')}")
    for p in positionen:
        try:
            p["preis"] = round(float(p.get("preis") or 0), 2)
        except (TypeError, ValueError):
            errors.append(f"Ungültiger Preis bei '{p['beschreibung'][:30]}'")
    errors += _wahl(positionen, angebot)
    errors += _zuschlag(positionen)   # vor dem Nachlass: der Nachlass gilt auch auf den Zuschlag
    errors += _nachlass(positionen)
    if not angebot and not (data.get("zahlungsbedingung") or "").strip():
        errors.append("Zahlungsbedingung fehlt")
    if not angebot and pflicht:
        # Pflichtangaben einer Rechnung: vollständige Anschrift des Kunden und Datum der Leistung
        fehlt = [t for k, t in (("strasse", "Straße"), ("plz", "PLZ"), ("ort", "Ort")) if not (kunde.get(k) or "").strip()]
        if fehlt and (kunde.get("name") or "").strip():
            errors.append(f"Anschrift des Kunden unvollständig – {', '.join(fehlt)} fehlt (Pflichtangabe auf Rechnungen)")
        ohne_datum = [p for p in positionen if not p.get("lieferdatum")]
        if ohne_datum:
            errors.append("Bitte bei jeder Position das Lieferdatum (Datum der Veranstaltung) eintragen "
                          f"(fehlt bei „{ohne_datum[0]['beschreibung'][:40]}“)")
    if errors:
        abort(Response(json.dumps({"error": "; ".join(errors)}), 400, mimetype="application/json"))
    doc = {
        "nummer": nummer,
        "datum": data.get("datum") or date.today().isoformat(),
        "kunde": {k: (kunde.get(k) or "").strip() for k in db.TABLES["kunden"]},
        "kunde_id": kunde.get("id"),
        "positionen": [{"beschreibung": p["beschreibung"].strip(),
                        "lieferdatum": p.get("lieferdatum") or "",
                        "preis": p["preis"]} | ({"nachlass": p["nachlass"]} if p.get("nachlass") else {})
                       | ({"zuschlag": p["zuschlag"]} if p.get("zuschlag") else {})
                       | ({"optional": True} if p.get("optional") else {}) for p in positionen],
        "zahlungsbedingung": (data.get("zahlungsbedingung") or "").strip(),
    }
    doc |= _steuer(sum(p["preis"] for p in positionen if not p.get("optional")))
    doc["veranstaltungsort"] = _veranstaltungsort(data.get("veranstaltungsort"))
    doc["sprache"] = "en" if data.get("sprache") == "en" else "de"   # seit 1.17: Beleg auf Englisch
    if not angebot:
        doc["fahrt_erfassen"] = bool(data["fahrt_erfassen"]) if "fahrt_erfassen" in data else bool(absender()["fahrt_standard"])
    if angebot:
        doc |= {"art": "angebot", "gueltig_bis": data.get("gueltig_bis") or "",
                "hinweise": (data.get("hinweise") or "").strip()}
    else:
        doc["bezahlt"] = bool(data.get("bezahlt"))
        _rechnungsart(doc, data, positionen, inv_id)
        doc["erechnung"] = bool(data.get("erechnung"))
        if doc["erechnung"] and pflicht:   # seit 1.15: E-Rechnung braucht ein paar Angaben mehr
            fehlt = zugferd.fehlende_angaben(doc, absender())
            if fehlt:
                abort(Response(json.dumps({"error": "Für die E-Rechnung fehlt noch: " + ", ".join(fehlt)
                                           + " (⚙ Einstellungen bzw. Kunde)."}), 400, mimetype="application/json"))
    return doc


RECHNUNGSARTEN = ("normal", "anzahlung", "schluss")


def _rechnungsart(doc, data, positionen, inv_id):
    """Anzahlungs- bzw. Schlussrechnung (seit 1.11). Eine Schlussrechnung zieht Anzahlungsrechnungen desselben Kunden
    als eigene Zeile ab – der Betrag kommt immer aus der Anzahlungsrechnung (netto), nie aus dem Browser."""
    art = data.get("rechnungsart") or "normal"
    if art not in RECHNUNGSARTEN:
        abort(Response(json.dumps({"error": f"Unbekannte Rechnungsart: {art}"}), 400, mimetype="application/json"))
    doc["rechnungsart"] = art
    fehler = []
    gesehen = set()
    for p, roh in zip(doc["positionen"], positionen):
        aid = roh.get("anzahlung_id")
        if aid in (None, ""):
            continue
        if art != "schluss":
            fehler.append("Anzahlungen lassen sich nur in einer Schlussrechnung abziehen")
            break
        try:
            aid = int(aid)
        except (TypeError, ValueError):
            fehler.append("Ungültiger Bezug auf eine Anzahlung")
            continue
        a = db.get_invoice(aid)
        if not a or a.get("rechnungsart") != "anzahlung" or a["storno_von"] or a["storniert_durch"] or aid == inv_id:
            fehler.append("Die abgezogene Anzahlungsrechnung gibt es nicht (mehr) oder sie wurde storniert")
            continue
        if aid in gesehen:
            fehler.append(f"Die Anzahlung {a['nummer']} ist doppelt abgezogen")
            continue
        gesehen.add(aid)
        if (a["kunde"].get("name") or "").strip().lower() != doc["kunde"]["name"].strip().lower():
            fehler.append(f"Die Anzahlung {a['nummer']} gehört zu einem anderen Kunden")
            continue
        schon = db.anzahlung_verrechnet(aid, inv_id)
        if schon:
            fehler.append(f"Die Anzahlung {a['nummer']} ist schon in Rechnung {schon['nummer']} abgezogen")
            continue
        p["anzahlung_id"] = aid
        p["preis"] = -round(sum(float(x.get("preis") or 0) for x in a["positionen"]), 2)
    if art == "schluss" and not gesehen and not fehler:
        fehler.append("Eine Schlussrechnung braucht mindestens eine abgezogene Anzahlung – sonst „Normale Rechnung“ wählen")
    if fehler:
        abort(Response(json.dumps({"error": "; ".join(fehler)}), 400, mimetype="application/json"))
    if art == "anzahlung":
        doc["fahrt_erfassen"] = False          # die Fahrt gehört zur Schlussrechnung
    if gesehen:
        doc |= _steuer(sum(p["preis"] for p in doc["positionen"]))
        if doc["gesamt"] < 0:
            abort(Response(json.dumps({"error": "Die Anzahlungen sind höher als die Schlussrechnung"}), 400, mimetype="application/json"))


def _anzahlung_gebunden(inv):
    """Fehlertext, wenn eine Anzahlungsrechnung schon in einer Schlussrechnung abgezogen ist."""
    s = db.anzahlung_verrechnet(inv["id"]) if inv.get("rechnungsart") == "anzahlung" else None
    return (f"Die Anzahlung {inv['nummer']} ist in der Schlussrechnung {s['nummer']} abgezogen – "
            "erst die Schlussrechnung ändern bzw. stornieren.") if s else None


def _veranstaltungsort(d):
    """Abweichender Veranstaltungsort {name, strasse, plz, ort} – leer bzw. None = wie Kundenadresse."""
    if not isinstance(d, dict):
        return None
    ort = {k: (d.get(k) or "").strip() for k in ("name", "strasse", "plz", "ort")}
    return ort if any(ort.values()) else None


def _steuer(netto, a=None):
    """Steuer eines neuen bzw. bearbeiteten Belegs nach den aktuellen Einstellungen.
    Gesamtbetrag = Bruttobetrag (das, was der Kunde zahlt); Positionspreise sind Nettopreise."""
    a = a or absender()
    if a.get("kleinunternehmer"):
        return {"kleinunternehmer": True, "ust_satz": None, "gesamt": round(netto, 2)}
    satz = float(a.get("ust_satz") or 19)
    return {"kleinunternehmer": False, "ust_satz": satz, "gesamt": round(netto + round(netto * satz / 100, 2), 2)}


def beleg_pdf(b, a):
    """PDF einer Rechnung bzw. eines Angebots; bei einer E-Rechnung (seit 1.15) mit eingebettetem ZUGFeRD-XML.
    Seit 1.19.7: Importierte Belege kommen als unverändertes Original-PDF."""
    original = db.original_lesen(b.get("original_sha"))
    if original:
        return original
    pdf = build_invoice_pdf(b, a)
    if not b.get("erechnung") or b.get("art") == "angebot":
        return pdf
    try:
        return zugferd.einbetten(pdf, zugferd.xml(b, a, _faellig_am(b) if not b.get("storno_von") else None,
                                                  b.get("storno_zu")), b, a)
    except Exception as e:   # noqa: BLE001 – das PDF selbst muss immer kommen
        print(f"E-Rechnung {b.get('nummer')}: XML nicht eingebettet ({e})", flush=True)
        return pdf


def xrechnung_xml(b, a):
    """Seit 1.27: die Rechnung als XRechnung (XML) – für Kunden mit Leitweg-ID (Behörden, Schulen, Gemeinden …)."""
    return zugferd.xml(b, a, _faellig_am(b) if not b.get("storno_von") else None, b.get("storno_zu"), xrechnung=True)


def xrechnung_dateiname(b):
    return pdf_filename(b).removesuffix(".pdf") + "_XRechnung.xml"


@app.get("/api/rechnungen/<int:inv_id>/xrechnung")
def rechnung_xrechnung(inv_id):
    inv = db.get_invoice(inv_id) or abort(404)
    if not zugferd.ist_xrechnung(inv):
        return jsonify({"error": "Diese Rechnung hat keine Leitweg-ID – eine XRechnung gibt es nur für Behörden."}), 400
    return Response(xrechnung_xml(inv, absender_fuer(inv)), mimetype="application/xml",
                    headers={"Content-Disposition": f'attachment; filename="{xrechnung_dateiname(inv)}"'})


def _write_pdf_file(inv):
    """Legt eine Kopie des PDFs im konfigurierten Ordner ab (z. B. /share/rechnungen)."""
    try:
        target = pdf_dir()
        os.makedirs(target, exist_ok=True)
        path = os.path.join(target, pdf_filename(inv))
        with open(path, "wb") as f:
            f.write(beleg_pdf(inv, absender_fuer(inv)))
        return path
    except OSError as e:
        app.logger.warning("PDF konnte nicht gespeichert werden: %s", e)
        return None


@app.get("/api/rechnungen")
def invoices_list():
    # "name" = Dateiname ohne Endung, z. B. "Rechnung_037_311026" – gleicher Name wie das PDF
    zu = db.abgeschlossene_jahre()
    return jsonify([inv | {"name": pdf_filename(inv).removesuffix(".pdf"),
                           "gesperrt": any(int(j) in zu for j in _rechnung_jahre(inv | {"fahrt_erfassen": False})),
                           "original_datum": _original_datum_abweichend(inv),     # seit 1.19.9
                           "original_nummer": _original_nummer_abweichend(inv)}   # seit 1.19.10
                    for inv in db.list_invoices()])


def naechste_nummer(art="rechnungen", a=None):
    """Nächste Rechnungs- bzw. Angebotsnummer im eingestellten Format (seit 1.17)."""
    a = a or absender()
    k = "nummer" if art == "rechnungen" else "angebot"
    return db.next_number(a.get("startnummer" if art == "rechnungen" else "angebot_startnummer") or 1, art,
                          a.get(f"{k}_praefix") or "", bool(a.get(f"{k}_jahr")), bool(a.get(f"{k}_jaehrlich")))


@app.get("/api/rechnungen/naechste-nummer")
def invoices_next():
    return jsonify({"nummer": naechste_nummer("rechnungen")})


@app.get("/api/rechnungen/<int:inv_id>")
def invoices_get(inv_id):
    inv = db.get_invoice(inv_id) or abort(404)
    return jsonify(inv)


def _rechnung_jahre(inv):
    """Jahre, deren EÜR eine Rechnung berührt: Zahlungseingang bzw. Storno-Datum und – mit „Fahrt erfassen“ – die Fahrt."""
    if not inv:
        return []
    jahre = []
    if inv.get("storno_von"):
        jahre.append(inv["datum"][:4])
    else:   # seit 1.17: jede Teilzahlung bzw. das Bezahlt-Datum
        jahre += [d[:4] for d, _ in db.eingaenge(inv)]
    if inv.get("fahrt_erfassen") and not inv.get("storno_von"):
        jahre.append((next((p.get("lieferdatum") for p in inv.get("positionen") or [] if p.get("lieferdatum")), None) or inv["datum"])[:4])
    return jahre


@app.post("/api/rechnungen")
def invoices_create():
    inv = _validate_invoice(_daten())
    abschluss.pruefen(*_rechnung_jahre(inv))
    inv["kunde_id"] = db.upsert_customer({**inv["kunde"], "id": inv["kunde_id"]})
    angebot_id, vertrag_id = _daten().get("angebot_id"), _daten().get("vertrag_id")
    # seit 1.14: Rechnung aus einem Vertrag – gehört auch zu dessen Angebot; Rechnung aus einem Angebot mit Vertrag
    # gehört zum Vertrag (so findet die Startseite „Rechnung schreiben“ erledigt, egal welcher Weg genommen wurde)
    vertrag = vertraege.lesen(vertrag_id) if isinstance(vertrag_id, int) and not isinstance(vertrag_id, bool) else None
    if vertrag and vertrag.get("angebot_id") and not isinstance(angebot_id, int):
        angebot_id = vertrag["angebot_id"]
    angebot = db.get_offer(angebot_id) if isinstance(angebot_id, int) else None
    if angebot and not vertrag:
        vertrag = next((v for v in reversed(vertraege.liste()) if v["angebot_id"] == angebot["id"]), None)
    inv["angebot_id"] = angebot["id"] if angebot else None
    inv["vertrag_id"] = vertrag["id"] if vertrag else None
    inv_id = db.save_invoice(inv)
    if angebot:
        db.set_offer_status(angebot["id"], "angenommen", inv_id)
    finanzen.fahrt_aktualisieren(inv_id, absender())
    return jsonify({"id": inv_id, "datei": _write_pdf_file(inv)}), 201


def _fehler(text, code=400, **extra):
    return jsonify({"error": text, **extra}), code


FESTGESCHRIEBEN = ("Die Rechnung ist festgeschrieben und kann nicht mehr geändert oder gelöscht werden – "
                   "zum Korrigieren bitte stornieren und neu erstellen.")


@app.put("/api/rechnungen/<int:inv_id>")
def invoices_update(inv_id):
    alt = db.get_invoice(inv_id) or abort(404)
    if alt["festgeschrieben"]:
        return _fehler(FESTGESCHRIEBEN, 409)
    if _anzahlung_gebunden(alt):
        return _fehler(_anzahlung_gebunden(alt), 409)
    inv = _validate_invoice(_daten(), inv_id)
    abschluss.pruefen(*_rechnung_jahre(alt), *_rechnung_jahre(inv))
    inv["kunde_id"] = db.upsert_customer({**inv["kunde"], "id": inv["kunde_id"]})
    db.save_invoice(inv, inv_id)
    finanzen.fahrt_aktualisieren(inv_id, absender())
    return jsonify({"id": inv_id, "datei": _write_pdf_file(inv)})


@app.get("/api/rechnungen/<int:inv_id>/verlauf")
def invoice_verlauf(inv_id):
    """Seit 1.21: Änderungsverlauf (nur lesen)."""
    v = db.get_verlauf(inv_id)
    return jsonify(v) if v is not None else (jsonify({"error": "Rechnung nicht gefunden"}), 404)


@app.delete("/api/rechnungen/<int:inv_id>/paperless")
def invoices_paperless_reset(inv_id):
    """Markierung „an Paperless übertragen“ zurücksetzen (z. B. weil das Dokument dort gelöscht wurde)."""
    db.set_paperless(inv_id, None)
    return "", 204


@app.delete("/api/angebote/<int:offer_id>/paperless")
def offers_paperless_reset(offer_id):
    db.set_paperless(offer_id, None, "angebote")
    return "", 204


@app.patch("/api/rechnungen/<int:inv_id>/bezahlt")
def invoices_paid(inv_id):
    inv = db.get_invoice(inv_id) or abort(404)
    if inv["storno_von"] or inv["storniert_durch"]:
        return _fehler("Stornierte Rechnungen und Stornorechnungen haben keinen Zahlstatus.")
    neu = _daten().get("bezahlt")
    if not neu and inv["teilzahlungen"] and sum(z["betrag"] for z in inv["teilzahlungen"]) >= inv["gesamt"] - 0.005:
        return _fehler("Die Rechnung ist über Teilzahlungen bezahlt – zum Öffnen bitte eine Zahlung entfernen (€ Zahlung).")
    db.set_paid(inv_id, neu, absender_jetzt())
    return "", 204


@app.post("/api/rechnungen/<int:inv_id>/zahlungen")
def teilzahlung_neu(inv_id):
    """Seit 1.17: Teilzahlung vermerken – {betrag, datum, notiz}. Ist damit alles bezahlt, wird die Rechnung abgehakt."""
    inv = db.get_invoice(inv_id) or abort(404)
    if inv["storno_von"] or inv["storniert_durch"]:
        return _fehler("Stornierte Rechnungen und Stornorechnungen haben keinen Zahlstatus.")
    if inv["bezahlt"]:
        return _fehler("Die Rechnung ist schon bezahlt.")
    d = _daten()
    try:
        betrag = round(float(str(d.get("betrag", "")).replace(",", ".")), 2)
    except ValueError:
        return _fehler("Betrag bitte als Zahl")
    if betrag <= 0:
        return _fehler("Der Betrag muss größer als 0 sein.")
    if betrag > inv["offen_betrag"] + 0.005:
        return _fehler(f"Es sind nur noch {fmt_euro(inv['offen_betrag'])} offen.")
    datum = d.get("datum") or date.today().isoformat()
    if not _ist_datum(datum) or datum > (date.today() + timedelta(days=1)).isoformat():
        return _fehler("Ungültiges Datum (nicht in der Zukunft)")
    try:
        fertig = db.add_teilzahlung(inv_id, datum, betrag, str(d.get("notiz") or "").strip()[:200], absender_jetzt())
    except sqlite3.IntegrityError as e:
        if db.GESPERRT in str(e):
            return _fehler(f"Das Jahr {datum[:4]} ist abgeschlossen – dort lässt sich keine Zahlung mehr eintragen.", 409)
        raise
    return jsonify({"bezahlt": fertig, "rechnung": db.get_invoice(inv_id)}), 201


@app.delete("/api/rechnungen/<int:inv_id>/zahlungen/<int:zid>")
def teilzahlung_weg(inv_id, zid):
    try:
        if not db.delete_teilzahlung(inv_id, zid):
            abort(404)
    except sqlite3.IntegrityError as e:
        if db.GESPERRT in str(e):
            return _fehler("Das Jahr dieser Zahlung ist abgeschlossen – sie bleibt.", 409)
        raise
    return jsonify(db.get_invoice(inv_id))


@app.delete("/api/rechnungen/<int:inv_id>")
def invoices_delete(inv_id):
    inv = db.get_invoice(inv_id) or abort(404)
    if inv["festgeschrieben"]:
        return _fehler(FESTGESCHRIEBEN, 409)
    if _anzahlung_gebunden(inv):
        return _fehler(_anzahlung_gebunden(inv), 409)
    abschluss.pruefen(*_rechnung_jahre(inv))
    finanzen.fahrten_der_rechnung_entfernen(inv_id)
    db.delete_invoice(inv_id)
    return "", 204


@app.post("/api/rechnungen/<int:inv_id>/festschreiben")
def invoices_lock(inv_id):
    db.get_invoice(inv_id) or abort(404)
    db.festschreiben(inv_id, absender_jetzt())
    return "", 204


@app.post("/api/rechnungen/<int:inv_id>/stornieren")
def invoices_cancel(inv_id):
    """Stornorechnung mit eigener Nummer erzeugen (alle Beträge negativ) und die Rechnung als storniert markieren."""
    inv = db.get_invoice(inv_id) or abort(404)
    if inv["storno_von"]:
        return _fehler("Eine Stornorechnung kann nicht storniert werden.")
    if inv["storniert_durch"]:
        return _fehler(f"Die Rechnung wurde bereits storniert (Stornorechnung {inv['storniert_durch_nummer']}).")
    if _anzahlung_gebunden(inv):
        return _fehler(_anzahlung_gebunden(inv), 409)
    storno = {
        "nummer": naechste_nummer("rechnungen"),
        "datum": date.today().isoformat(),
        "kunde": inv["kunde"], "kunde_id": inv["kunde_id"],
        "positionen": [{k: v for k, v in p.items() if k != "anzahlung_id"} | {"preis": -round(float(p.get("preis") or 0), 2)}
                       for p in inv["positionen"]],
        "zahlungsbedingung": "", "gesamt": -inv["gesamt"],
        "kleinunternehmer": inv.get("kleinunternehmer"), "ust_satz": inv.get("ust_satz"),
        "veranstaltungsort": inv.get("veranstaltungsort"), "fahrt_erfassen": False,
        "bezahlt": True, "festgeschrieben": True, "storno_von": inv_id, "erechnung": inv.get("erechnung"), "sprache": inv.get("sprache"),
        "absender": absender_jetzt(),       # neues Dokument von heute
    }
    storno_id = db.save_invoice(storno)
    db.set_storniert(inv_id, storno_id, absender_jetzt())
    storno = db.get_invoice(storno_id)
    return jsonify({"id": storno_id, "nummer": storno["nummer"], "datei": _write_pdf_file(storno)}), 201


# ---------- Zahlungserinnerung / Mahnung ----------

def _faellig_am(inv):
    """Fälligkeitsdatum (ISO) aus der Zahlungsbedingung – ab Rechnungsdatum oder (seit 1.21) ab der Feier."""
    f = formate.faellig(inv)
    return f.isoformat() if f else None


def verzugszinsen(inv, heute, angaben):
    """Verzugszinsen nach § 288 BGB: Basiszinssatz + 5 Prozentpunkte (Verbraucher) bzw. + 9 (Unternehmen, dazu 40 € Pauschale
    nach § 288 Abs. 5 BGB). Verzug ab dem Tag nach der Frist der Zahlungserinnerung – erst dann, nie rückwirkend."""
    erste = (inv.get("mahnungen") or [None])[0]
    if not erste:
        raise ValueError("Verzugszinsen gibt es erst ab der 1. Mahnung – nach Ablauf der Frist aus der Zahlungserinnerung.")
    try:
        basis = round(float(str(angaben.get("basiszins", "")).replace(",", ".")), 2)
    except ValueError:
        raise ValueError("Basiszinssatz bitte als Zahl, z. B. 1,27") from None
    if not -10 <= basis <= 20:
        raise ValueError("Basiszinssatz unplausibel – bitte bei der Bundesbank nachsehen")
    unternehmen = bool(angaben.get("unternehmen"))
    ab = date.fromisoformat(erste["frist"]) + timedelta(days=1)
    tage = (heute - ab).days + 1
    if tage < 1:
        raise ValueError(f"Die Frist aus der Zahlungserinnerung läuft noch bis {_de(erste['frist'])} – erst danach gibt es Verzugszinsen.")
    satz = round(basis + (9 if unternehmen else 5), 2)
    zinsen = round(float(inv.get("offen_betrag", inv["gesamt"])) * satz / 100 * tage / 365, 2)   # auf den offenen Rest
    return {"basiszins": basis, "satz": satz, "unternehmen": unternehmen, "ab": ab.isoformat(), "tage": tage,
            "zinsen": zinsen, "pauschale": 40.0 if unternehmen else 0.0}


@app.get("/api/rechnungen/<int:inv_id>/verzugszinsen")
def verzugszinsen_vorschau(inv_id):
    """Vorschau für den Mahnungs-Dialog."""
    inv = db.get_invoice(inv_id) or abort(404)
    try:
        return jsonify(verzugszinsen(inv, date.today(), {"basiszins": request.args.get("basiszins", absender()["basiszins"]),
                                                        "unternehmen": request.args.get("unternehmen") == "1"}))
    except ValueError as e:
        return _fehler(str(e))


@app.post("/api/rechnungen/<int:inv_id>/mahnung")
def invoices_dunning(inv_id):
    """Nächste Stufe erzeugen: Zahlungserinnerung → 1. Mahnung → 2. Mahnung."""
    inv = db.get_invoice(inv_id) or abort(404)
    if inv["bezahlt"] or inv["storno_von"] or inv["storniert_durch"]:
        return _fehler("Für diese Rechnung ist keine Mahnung möglich (bezahlt oder storniert).")
    stufe = len(inv["mahnungen"]) + 1
    if stufe > 3:
        return _fehler("Es wurden bereits Zahlungserinnerung, 1. und 2. Mahnung erstellt.")
    heute = date.today()
    frist = (heute + timedelta(days=absender()["mahnfrist_tage"] or 7)).isoformat()
    d = request.get_json(silent=True) or {}
    zinsen = None
    if d.get("zinsen"):   # seit 1.17: Verzugszinsen (und bei Unternehmen 40-€-Pauschale) – ab der 1. Mahnung
        try:
            zinsen = verzugszinsen(inv, heute, d["zinsen"])
        except ValueError as e:
            return _fehler(str(e))
        db.save_settings({"basiszins": zinsen["basiszins"]})
    fest = absender_jetzt()
    mahnung_id = db.add_mahnung(inv_id, stufe, heute.isoformat(), frist, fest, zinsen)
    db.festschreiben(inv_id, fest)
    mahnung = db.get_mahnung(mahnung_id)
    datei = None
    try:   # Kopie im PDF-Ordner ablegen
        os.makedirs(pdf_dir(), exist_ok=True)
        datei = os.path.join(pdf_dir(), mahnung_filename(inv, mahnung))
        with open(datei, "wb") as f:
            f.write(build_mahnung_pdf(inv, mahnung, absender_fuer(mahnung), _faellig_am(inv)))
    except OSError as e:
        app.logger.warning("Mahnung konnte nicht gespeichert werden: %s", e)
        datei = None
    return jsonify({"id": mahnung_id, "stufe": stufe, "bezeichnung": MAHNSTUFEN[stufe], "datei": datei}), 201


@app.get("/api/mahnungen/<int:mahnung_id>/pdf")
def dunning_pdf(mahnung_id):
    mahnung = db.get_mahnung(mahnung_id) or abort(404)
    inv = db.get_invoice(mahnung["rechnung_id"]) or abort(404)
    return Response(build_mahnung_pdf(inv, mahnung, absender_fuer(mahnung), _faellig_am(inv)), mimetype="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{mahnung_filename(inv, mahnung)}"'})


# ---------- Datensicherung & Export ----------

def _letzte_auto_sicherung():
    """Desktop-Version: Datum der neuesten automatischen Tageskopie (Daten/Sicherungen/rechnungen_JJJJ-MM-TT.db)."""
    if not DESKTOP:
        return None
    try:
        namen = [n for n in os.listdir(os.path.join(db.DATA_DIR, "Sicherungen"))
                 if re.fullmatch(r"rechnungen_\d{4}-\d{2}-\d{2}\.db(\.djos)?", n)]
    except OSError:
        return None
    return max(namen)[11:21] if namen else None


def _sicherung_status(a):
    return {"letzte": db.get_settings().get("_letzte_sicherung"),   # letzte heruntergeladene Sicherung
            "erinnerung_tage": a.get("sicherung_erinnerung_tage", 30),
            "automatisch": _letzte_auto_sicherung()}


def sicherung_schreiben(ziel):
    """Komplette Sicherung als ZIP in das Datei-Objekt ziel: Datenbank (ohne Mail-Passwort) und alle Belege,
    Jahresabschlüsse, Verträge und Fotos von Barzahlungen. Rückgabe: Anzahl der Belege."""
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "rechnungen.db")
        db.sichern(pfad)
        db.geheimnisse_entfernen(pfad)   # Mail-Passwort nicht in die herunterladbare Datei
        with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
            zf.write(pfad, "rechnungen.db")
            anzahl_belege = 0
            for ordner in ("belege", abschluss.ORDNER, vertraege.ORDNER, kundenakte.ORDNER, unterlagen.ORDNER):   # seit 1.8 Abschlüsse, 1.13 Verträge, 1.14 Bar
                basis = os.path.join(db.DATA_DIR, ordner)
                for wurzel, _, dateien in os.walk(basis):
                    for n in sorted(dateien):
                        voll = os.path.join(wurzel, n)
                        zf.write(voll, f"{ordner}/" + os.path.relpath(voll, basis).replace(os.sep, "/"))
                        anzahl_belege += ordner == "belege"
            zf.writestr("info.json", json.dumps({"app": "DJ Office Studio", "version": APP_VERSION,
                                                 "erstellt": datetime.now().isoformat(timespec="seconds"),
                                                 "belege": anzahl_belege}))
    return anzahl_belege


@app.get("/api/backup")
def backup_download():
    """Unverschlüsselte Sicherung als ZIP – nur, solange kein Sicherungs-Passwort festgelegt ist (sonst
    /api/sicherung/vorbereiten mit Passwort)."""
    if sicherung.schluessel()[0]:
        return _fehler("Sicherungen sind verschlüsselt – bitte mit dem Sicherungs-Passwort herunterladen.", 409)
    buf = tempfile.TemporaryFile()   # mit allen Belegen schnell einige 100 MB: über eine Datei, nicht im Arbeitsspeicher
    sicherung_schreiben(buf)
    buf.seek(0)
    try:                             # seit 1.22: nur eine geprüfte Sicherung herausgeben
        e = pruefung.zip_pruefen(buf)
    except pruefung.SicherungKaputt as fehler:
        pruefung.sicherung_merken(False, str(fehler), "download")
        return _fehler(f"Die Sicherung ist fehlerhaft und wurde nicht heruntergeladen: {fehler}", 500)
    pruefung.sicherung_merken(True, pruefung._anzahl_text(e["anzahl"]), "download")
    db.save_settings({"_letzte_sicherung": datetime.now().isoformat(timespec="seconds")})   # für die Erinnerung
    name = f"DJ-Office-Studio-Sicherung_{date.today():%Y-%m-%d}.zip"
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name=name)


@app.post("/api/backup")
def backup_restore():
    """Sicherung (ZIP oder .db) einspielen. Der bisherige Stand wird vorher automatisch gesichert."""
    datei = request.files.get("datei") or abort(400)
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "upload.db")
        inhalt = datei.read()
        if verschluesselung.ist_verschluesselt(inhalt):   # seit 1.15: verschlüsselte Sicherung (.djos)
            if not request.form.get("passwort"):
                return _fehler("Diese Sicherung ist verschlüsselt – bitte das Sicherungs-Passwort eingeben.", passwort=True)
            try:
                inhalt = sicherung.entschluesseln_falls_noetig(inhalt, request.form["passwort"])
            except verschluesselung.FalschesPasswort:
                return _fehler("Das Passwort passt nicht zu dieser Sicherung.", passwort=True)
            except verschluesselung.KeineSicherung as e:
                return _fehler(f"Die Sicherung lässt sich nicht öffnen: {e}")
        belege_tmp = os.path.join(tmp, "belege")
        if inhalt[:2] == b"PK":   # ZIP
            rest = [SICHERUNG_FAKTOR * len(inhalt) + SICHERUNG_ZUSCHLAG]   # entpackt höchstens so viel (Zip-Bombe)
            try:
                with zipfile.ZipFile(io.BytesIO(inhalt)) as zf:
                    if len(zf.infolist()) > SICHERUNG_MAX_DATEIEN:
                        raise _ZuGross
                    with zf.open("rechnungen.db") as src, open(pfad, "wb") as dst:
                        _begrenzt_kopieren(src, dst, rest)
                    _belege_entpacken(zf, belege_tmp, rest)
                    _belege_entpacken(zf, os.path.join(tmp, abschluss.ORDNER), rest, abschluss.ORDNER)
                    _belege_entpacken(zf, os.path.join(tmp, vertraege.ORDNER), rest, vertraege.ORDNER)
                    _belege_entpacken(zf, os.path.join(tmp, kundenakte.ORDNER), rest, kundenakte.ORDNER)
                    _belege_entpacken(zf, os.path.join(tmp, unterlagen.ORDNER), rest, unterlagen.ORDNER)   # seit 1.20
            except (KeyError, zipfile.BadZipFile):
                return _fehler("Die ZIP-Datei enthält keine Sicherung von DJ Office Studio.")
            except _ZuGross:
                return _fehler("Diese Sicherung ist entpackt ungewöhnlich groß – aus Sicherheitsgründen nicht eingespielt.", 413)
            frei = shutil.disk_usage(db.DATA_DIR).free
            if frei < _ordner_groesse(tmp) + SICHERUNG_PLATZRESERVE:
                return _fehler("Nicht genug freier Speicherplatz, um diese Sicherung einzuspielen.", 507)
        else:
            with open(pfad, "wb") as f:
                f.write(inhalt)
        try:
            anzahl = db.pruefe_sicherung(pfad)
        except ValueError as e:
            return _fehler(str(e))
        ordner = os.path.join(db.DATA_DIR, "sicherungen")
        os.makedirs(ordner, exist_ok=True)
        vorher = os.path.join(ordner, f"vor-wiederherstellung_{datetime.now():%Y-%m-%d_%H-%M-%S}.db")
        db.sichern(vorher)
        letzte = db.get_settings().get("_letzte_sicherung")
        db.wiederherstellen(pfad)
        absender_festhalten()       # ältere Sicherung: mit dem Absender aus ihren eigenen Einstellungen
        abschluss.jahre_festhalten()
        belege = _belege_uebernehmen(belege_tmp)
        _belege_uebernehmen(os.path.join(tmp, abschluss.ORDNER), abschluss.ORDNER)
        _belege_uebernehmen(os.path.join(tmp, vertraege.ORDNER), vertraege.ORDNER)
        _belege_uebernehmen(os.path.join(tmp, kundenakte.ORDNER), kundenakte.ORDNER)
        _belege_uebernehmen(os.path.join(tmp, unterlagen.ORDNER), unterlagen.ORDNER)
        if letzte and letzte > (db.get_settings().get("_letzte_sicherung") or ""):
            db.save_settings({"_letzte_sicherung": letzte})   # Zeitpunkt der letzten Sicherung nicht zurückdrehen
    kette.geschrieben()   # seit 1.25: Buchungsprotokoll mit dem eingespielten Stand abgleichen (after_request)
    return jsonify({"anzahl": anzahl, "belege": belege, "vorher_gesichert": vorher})


SICHERUNG_FAKTOR = 20                     # Belege sind meist PDFs/Fotos (kaum packbar) – Faktor 20 lässt viel Luft
SICHERUNG_ZUSCHLAG = 64 * 1024 * 1024
SICHERUNG_MAX_DATEIEN = 50_000
SICHERUNG_PLATZRESERVE = 200 * 1024 * 1024


class _ZuGross(Exception):
    pass


def _begrenzt_kopieren(src, dst, rest):
    """Wie shutil.copyfileobj, aber höchstens rest[0] Bytes (über alle Dateien einer Sicherung zusammen)."""
    while True:
        block = src.read(1024 * 1024)
        if not block:
            return
        rest[0] -= len(block)
        if rest[0] < 0:
            raise _ZuGross
        dst.write(block)


def _ordner_groesse(pfad):
    return sum(os.path.getsize(os.path.join(w, n)) for w, _, dateien in os.walk(pfad) for n in dateien)


def _belege_entpacken(zf, ziel, rest, ordner="belege"):
    """Nur Dateien unter belege/ (bzw. abschluesse/) aus der Sicherung, ohne Pfad-Tricks (.., absolute Pfade)."""
    for info in zf.infolist():
        name = info.filename
        if info.is_dir() or not name.startswith(ordner + "/"):
            continue
        teile = name.split("/")[1:]
        if not teile or any(t in ("", ".", "..") or ":" in t or "\\" in t for t in teile):
            continue
        pfad = os.path.join(ziel, *teile)
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with zf.open(info) as src, open(pfad, "wb") as dst:
            _begrenzt_kopieren(src, dst, rest)


def _belege_uebernehmen(quelle, ordner="belege"):
    """Belege aus der Sicherung in den Datenordner kopieren. Vorhandene Dateien bleiben, nichts wird gelöscht."""
    ziel = os.path.join(db.DATA_DIR, ordner)
    anzahl = 0
    for wurzel, _, dateien in os.walk(quelle):
        for n in dateien:
            rel = os.path.relpath(os.path.join(wurzel, n), quelle)
            os.makedirs(os.path.dirname(os.path.join(ziel, rel)), exist_ok=True)
            shutil.copy2(os.path.join(wurzel, n), os.path.join(ziel, rel))
            anzahl += 1
    return anzahl


_betrag = formate.komma


@app.get("/api/export")
def export_year():
    """Export für den Steuerberater: Rechnungen (CSV + PDFs) und Finanzen (EÜR, Listen, Belege) eines Jahres."""
    jahr = request.args.get("jahr") or str(date.today().year)
    if not jahr.isdigit():
        abort(400)
    datei = tempfile.TemporaryFile()   # Belege können groß sein: über eine Datei, nicht im Arbeitsspeicher
    export_zip(jahr, ziel=datei)
    datei.seek(0)
    return send_file(datei, mimetype="application/zip", as_attachment=True, download_name=f"Export_{jahr}.zip")


def export_zip(jahr, a=None, ziel=None, mit_belegen=True):
    """Export als ZIP – in die Datei „ziel“ (auch Grundlage des Jahresabschluss-Pakets) bzw. ohne Ziel als Bytes.
    mit_belegen=False: ohne die Dateien der Ausgaben-Belege (für eine Mail, die sonst zu groß würde)."""
    rechnungen = sorted((r for r in db.list_invoices() if r["datum"].startswith(jahr)),
                        key=lambda r: (r["datum"], r["nummer"]))
    a = a or absender()
    csv_buf = io.StringIO()
    w = csv.writer(csv_buf, delimiter=";")
    w.writerow(["Rechnungsnummer", "Rechnungsdatum", "Leistungsdatum", "Kunde", "Ort", "Netto (EUR)", "USt-Satz",
                "USt (EUR)", "Betrag (EUR)", "Status", "Bezahlt am", "Bezug", "Datei"])
    buf = ziel or io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zf:
        for r in rechnungen:
            status = ("Storno" if r["storno_von"] else "storniert" if r["storniert_durch"]
                      else "bezahlt" if r["bezahlt"] else "offen")
            bezug = (f"Storno zu {r['storno_zu']['nummer']}" if r["storno_zu"]
                     else f"storniert durch {r['storniert_durch_nummer']}" if r["storniert_durch"] else "")
            if not r["storno_zu"] and r.get("rechnungsart") == "anzahlung":
                bezug = " · ".join(x for x in ("Anzahlungsrechnung", bezug) if x)
            elif not r["storno_zu"] and r.get("rechnungsart") == "schluss":
                abz = [x["beschreibung"].split("Rechnung ", 1)[-1].split(" ")[0] for x in r["positionen"] if x.get("anzahlung_id")]
                bezug = " · ".join(x for x in (f"Schlussrechnung, abzgl. Anzahlung {', '.join(abz)}", bezug) if x)
            leistung = next((p.get("lieferdatum") for p in r["positionen"] if p.get("lieferdatum")), "")
            name = pdf_filename(r)
            netto = round(sum(float(p.get("preis") or 0) for p in r["positionen"]), 2)
            satz = r.get("ust_satz")
            text = [finanzen._zelle(x) for x in (r["nummer"], r["datum"], leistung, r["kunde"].get("name", ""), r["kunde"].get("ort", ""))]
            w.writerow(text + [_betrag(netto), f"{satz:g} %" if satz else "", _betrag(r["gesamt"] - netto) if satz else "",
                               _betrag(r["gesamt"]), status, r.get("bezahlt_am") or "", finanzen._zelle(bezug), name])
            zf.writestr(f"PDFs/{name}", beleg_pdf(r, absender_fuer(r, a)))
        summe = sum(r["gesamt"] for r in rechnungen)
        bezahlt = sum(r["gesamt"] for r in rechnungen if r["bezahlt"] and not r["storno_von"])
        w.writerow([])
        w.writerow(["Summe aller Rechnungen (inkl. Storno)", "", "", "", "", "", "", "", _betrag(summe)])
        w.writerow(["davon bezahlt (ohne Stornorechnungen)", "", "", "", "", "", "", "", _betrag(bezahlt)])
        # BOM, damit Excel die Umlaute richtig erkennt
        zf.writestr(f"Rechnungen_{jahr}.csv", "\ufeff" + csv_buf.getvalue())
        finanzen.export_finanzen(zf, jahr, a, mit_belegen)   # seit 1.1: EÜR, Einnahmen, Ausgaben, Fahrten, Anlagen, Belege
        try:                                    # seit 1.19: DATEV-Buchungsstapel, wenn Berater/Mandant eingetragen sind
            zf.writestr(f"DATEV/{datev.dateiname(jahr)}", datev.buchungsstapel(jahr, a))
        except datev.DatevFehler:
            pass
    return None if ziel else buf.getvalue()


# ---------- E-Mail-Versand ----------

_de = formate.datum


def _versand_beleg(art, beleg_id, mahnung_id=None, a=None):
    """Beleg, Anhänge und Platzhalter-Werte für eine E-Mail. art: rechnung | angebot | mahnung."""
    a = a or absender()
    if art == "vertrag":
        v = vertraege.lesen(beleg_id) or abort(404)
        if not v["kunde_id"] and v["kunde"].get("name"):          # Vertrag ohne Angebot: Kunde über den Namen finden
            k = next((x for x in db.list_items("kunden") if x["name"].strip().lower() == v["kunde"]["name"].strip().lower()), None)
            v["kunde_id"] = k["id"] if k else None
        werte = {"kunde": v["kunde"].get("name", ""), "nummer": v["nummer"], "datum": _de(date.today().isoformat()),
                 "betrag": fmt_euro(v["gage"]), "faellig": "", "gueltig_bis": "", "leistungsdatum": _de(v["datum"]),
                 "stufe": "", "frist": "", "absender": a.get("name", ""), "telefon": a.get("telefon", "")}
        werte["vorname"] = mail.vorname(werte["kunde"]) or werte["kunde"]
        anhaenge = [(vertraege.dateiname(v), vertraege.pdf_bytes(v)), *vertraege.anlagen_dateien()]
        if a.get("datenschutz_anhang"):   # seit 1.30
            anhaenge.append((datenschutz.hinweis_dateiname(), datenschutz.hinweis_pdf(a)))
        return v | {"versand": [], "bezahlt": False, "storno_von": None}, None, anhaenge, werte
    if art in ("angebot", "nachfrage"):
        beleg = db.get_offer(beleg_id) or abort(404)
    elif art in ("rechnung", "mahnung"):
        beleg = db.get_invoice(beleg_id) or abort(404)
    else:
        abort(400)
    mahnung = None
    if art == "mahnung":
        mahnung = next((m for m in beleg["mahnungen"] if m["id"] == mahnung_id), None) or abort(404)
    anhaenge = [(pdf_filename(beleg), beleg_pdf(beleg, absender_fuer(beleg, a)))]
    if art in ("rechnung", "mahnung") and zugferd.ist_xrechnung(beleg):   # seit 1.27: XRechnung zusätzlich als XML
        anhaenge.append((xrechnung_dateiname(beleg), xrechnung_xml(beleg, absender_fuer(beleg, a))))
    if art == "angebot" and a.get("datenschutz_anhang"):   # seit 1.30: Datenschutzhinweis zum Angebot
        anhaenge.append((datenschutz.hinweis_dateiname(), datenschutz.hinweis_pdf(a)))
    if mahnung:
        anhaenge.insert(0, (mahnung_filename(beleg, mahnung),
                            build_mahnung_pdf(beleg, mahnung, absender_fuer(mahnung, a), _faellig_am(beleg))))
    offen = art in ("rechnung", "mahnung") and not beleg["bezahlt"] and not beleg["storno_von"]
    s = pdfmod.sprache_von(beleg)   # seit 1.17: englische Belege bekommen englische Mails
    tag = (lambda iso: pdfmod.fmt_date_lang(iso, "en") if iso else "") if s == "en" else _de
    stufe = pdfmod.tr(MAHNSTUFEN[mahnung["stufe"]], s) if mahnung else ""
    werte = {
        "kunde": beleg["kunde"].get("name", ""),
        "nummer": beleg["nummer"], "datum": tag(beleg["datum"]),
        "betrag": fmt_euro(beleg["gesamt"], s),
        "faellig": tag(_faellig_am(beleg)) if offen else "",
        "gueltig_bis": tag(beleg.get("gueltig_bis")) if art in ("angebot", "nachfrage") else "",
        "leistungsdatum": tag(next((p.get("lieferdatum") for p in beleg["positionen"] if p.get("lieferdatum")), "")),
        "stufe": stufe, "stufe_klein": stufe[:1].lower() + stufe[1:],
        "frist": tag(mahnung["frist"]) if mahnung else "",
        "absender": a.get("name", ""), "telefon": a.get("telefon", ""),
    }
    werte["vorname"] = mail.vorname(werte["kunde"]) or werte["kunde"]
    return beleg, mahnung, anhaenge, werte


@app.get("/api/versand/entwurf")
def mail_draft():
    """Vorausgefüllte E-Mail (Empfänger aus den Kundendaten, Betreff/Text aus den Vorlagen)."""
    art = request.args.get("art", "")
    mahnung_id = request.args.get("mahnung_id", type=int)
    beleg, mahnung, anhaenge, werte = _versand_beleg(art, request.args.get("id", type=int), mahnung_id)
    a = absender()
    kunde = db.get_customer(beleg.get("kunde_id")) if beleg.get("kunde_id") else None
    email = (kunde or {}).get("email") or beleg["kunde"].get("email") or ""
    telefon = (kunde or {}).get("telefon") or beleg["kunde"].get("telefon") or ""
    en = art != "vertrag" and pdfmod.sprache_von(beleg) == "en"
    vorlagen = mail.VORLAGEN_EN if en else a
    betreff, text = vorlagen[f"mail_betreff_{art}"], vorlagen[f"mail_text_{art}"]
    wa = (mail.WA_VORLAGEN_EN if en else a).get(f"wa_text_{art}") or mail.WA_VORLAGEN[f"wa_text_{art}"]
    if art == "rechnung" and beleg.get("storno_zu"):   # Stornorechnung: eigener Text statt „Vielen Dank für Ihren Auftrag“
        betreff, text = (mail.STORNO_BETREFF_EN, mail.STORNO_TEXT_EN) if en else (mail.STORNO_BETREFF, mail.STORNO_TEXT)
        wa = mail.WA_STORNO_EN if en else mail.WA_STORNO
        werte |= {"storno_nummer": beleg["storno_zu"]["nummer"],
                  "storno_datum": pdfmod.fmt_date_lang(beleg["storno_zu"]["datum"], "en") if en else _de(beleg["storno_zu"]["datum"])}
    return jsonify({
        "an": email, "kunde_email": email, "kunde_id": beleg.get("kunde_id"),
        "betreff": mail.fuellen(betreff, werte),
        "text": mail.fuellen(text, werte),
        "wa_text": mail.fuellen(wa, werte),            # seit 1.20: WhatsApp
        "telefon": telefon, "wa_nummer": mail.wa_nummer(telefon), "kunde_telefon": (kunde or {}).get("telefon") or "",
        "anhaenge": [name for name, _ in anhaenge],
        "konfiguriert": mail.konfiguriert(a),
        "kopie": bool(a.get("mail_kopie_an_mich")), "absender_email": a.get("absender_email", ""),
        "versand": [v for v in beleg.get("versand", []) if v.get("mahnung_id") == (mahnung["id"] if mahnung else None)],
    })


def _verschickt(art, beleg, mahnung, an, betreff, wie, a):
    """Nach dem Versand (Mail oder WhatsApp): Protokoll, Nachfrage vermerken, Vertrag verschickt, Rechnung festschreiben."""
    db.add_versand(art, beleg["id"], an, betreff, mahnung["id"] if mahnung else None)
    if art == "nachfrage":
        db.set_offer_nachgefragt(beleg["id"], date.today().isoformat(), wie)
    if art == "vertrag" and beleg["status"] == "entwurf":
        vertraege.festhalten(beleg["id"], "verschickt", ", verschickt_am = ?", (date.today().isoformat(),))
    if art in ("rechnung", "mahnung"):
        db.festschreiben(beleg["id"], absender_jetzt(a=a))   # verschickt = ausgestellt, genau mit diesem Absender


@app.post("/api/versand/whatsapp")
def whatsapp_vermerken():
    """Seit 1.20: Per WhatsApp verschickt (die App öffnet nur WhatsApp – abgeschickt wird dort). Auf „Ja, abgeschickt“
    hin wie beim Mailversand vermerken: Versand-Protokoll, Rechnung festschreiben, Vertrag „verschickt“, Nachfrage."""
    d = _daten()
    art = d.get("art", "")
    a = absender()
    beleg, mahnung, _, _ = _versand_beleg(art, d.get("id"), d.get("mahnung_id"), a)
    if art == "vertrag" and vertraege.fehlende_angaben(beleg):
        return _fehler(f"Bitte im Vertrag noch eintragen: {', '.join(vertraege.fehlende_angaben(beleg))}")
    if art == "vertrag" and beleg["status"] == "unterschrieben":
        return _fehler("Der Vertrag ist schon unterschrieben.", 409)
    roh = str(d.get("telefon") or "").strip()[:40]
    nummer = mail.wa_nummer(roh)
    if roh and not nummer:
        return _fehler("Die Handynummer sieht nicht richtig aus – z. B. 0170 1234567 oder +49 170 1234567")
    an = f"WhatsApp +{nummer}" if nummer else "WhatsApp"
    _verschickt(art, beleg, mahnung, an, "per WhatsApp", f"per WhatsApp{f' an +{nummer}' if nummer else ''}", a)
    if d.get("telefon_speichern") and roh and beleg.get("kunde_id"):
        db.set_customer_telefon(beleg["kunde_id"], roh)
    return jsonify({"an": an})


@app.post("/api/versand")
def mail_send():
    """E-Mail mit PDF(s) verschicken, im Versand-Protokoll vermerken; Rechnungen werden festgeschrieben."""
    d = _daten()
    art = d.get("art", "")
    a = absender()
    beleg, mahnung, anhaenge, _ = _versand_beleg(art, d.get("id"), d.get("mahnung_id"), a)
    if art == "nachfrage" and d.get("anhang") is False:
        anhaenge = []
    if art == "vertrag" and vertraege.fehlende_angaben(beleg):
        return _fehler(f"Bitte im Vertrag noch eintragen: {', '.join(vertraege.fehlende_angaben(beleg))}")
    if art == "vertrag" and beleg["status"] == "unterschrieben":
        return _fehler("Der Vertrag ist schon unterschrieben.", 409)
    try:
        an = mail.adressen(d.get("an"))
    except ValueError as e:
        return _fehler(str(e))
    betreff = (d.get("betreff") or "").strip()
    text = (d.get("text") or "").strip()
    if not betreff or not text:
        return _fehler("Betreff und Text dürfen nicht leer sein.")
    try:
        mail.senden(a, an, betreff, text, anhaenge,
                    kopie_an=a.get("absender_email") if d.get("kopie") else None, ssl_kontext=_ssl_kontext())
    except ValueError as e:
        return _fehler(str(e), 502)
    _verschickt(art, beleg, mahnung, ", ".join(an), betreff, f"per Mail an {', '.join(an)}", a)
    if d.get("email_speichern") and len(an) == 1:
        kid = beleg.get("kunde_id") or db.upsert_customer(beleg["kunde"])
        db.set_customer_email(kid, an[0])
    return jsonify({"an": an, "anhaenge": [n for n, _ in anhaenge]})


# ---------- Seit 1.19: Unterlagen per Mail an den Steuerberater ----------

MAIL_GRENZE_MB = 20      # größer nehmen viele Postfächer nicht an (Anhänge wachsen beim Versand um ein Drittel)
STB_ARTEN = {"export": "Export (EÜR, Listen, Rechnungen, Belege)", "datev": "DATEV-Buchungsstapel",
             "datev_belege": "DATEV-Buchungsstapel mit Belegen"}


def _stb_vorlage(jahr, a, art):
    name = a.get("name") or ""
    return (f"Unterlagen {jahr}" + (f" – {name}" if name else ""),
            f"Hallo,\n\nanbei meine Unterlagen für {jahr}: {STB_ARTEN[art]}.\n\nViele Grüße\n{name}".rstrip())


def _stb_anhang(jahr, art, a, ohne_belege):
    if art == "export":
        return f"Export_{jahr}.zip", export_zip(jahr, a, mit_belegen=not ohne_belege)
    if art == "datev_belege" and not ohne_belege:
        return f"DATEV_{jahr}_mit_Belegen.zip", datev.paket(jahr, a)
    return datev.dateiname(jahr), datev.buchungsstapel(jahr, a)


@app.get("/api/export/steuerberater")
def stb_stand():
    a = absender()
    jahr = request.args.get("jahr") or str(date.today().year)
    art = request.args.get("art") if request.args.get("art") in STB_ARTEN else "export"
    if not re.fullmatch(r"\d{4}", jahr):
        return _fehler("Ungültiges Jahr")
    betreff, text = _stb_vorlage(jahr, a, art)
    return jsonify({"an": a.get("steuerberater_email") or "", "konfiguriert": mail.konfiguriert(a), "betreff": betreff, "text": text,
                    "datev_bereit": datev._bereit(a), "arten": list(STB_ARTEN.items()),   # Liste: Reihenfolge bleibt "absender_email": a.get("absender_email", ""),
                    "verlauf": [v for v in (db.get_settings().get("_steuerberater_versand") or []) if isinstance(v, dict)][-5:][::-1]})


@app.post("/api/export/steuerberater")
def stb_senden():
    """{jahr, art, betreff, text, kopie, ohne_belege} – ist der Anhang zu groß, kommt 413 {zu_gross, mb}: dann ohne Belege senden."""
    d = _daten()
    a = absender()
    jahr, art = str(d.get("jahr") or ""), d.get("art")
    if not re.fullmatch(r"\d{4}", jahr) or art not in STB_ARTEN:
        return _fehler("Ungültige Angaben")
    try:
        an = mail.adressen(a.get("steuerberater_email"))
    except ValueError:
        return _fehler("Bitte zuerst die Mailadresse deines Steuerberaters eintragen (⚙ Einstellungen → Finanzen & Fahrten → Steuerberater).")
    betreff, text = (" ".join(str(d.get("betreff") or "").split())[:300], str(d.get("text") or "").strip()[:5000])   # Betreff: keine Zeilenumbrüche
    if not betreff or not text:
        return _fehler("Betreff und Text dürfen nicht leer sein.")
    ohne = bool(d.get("ohne_belege"))
    try:
        name, daten = _stb_anhang(jahr, art, a, ohne)
    except datev.DatevFehler as e:
        return _fehler(str(e))
    mb = round(len(daten) / 1024 / 1024, 1)
    if len(daten) > MAIL_GRENZE_MB * 1024 * 1024:
        if art == "datev" or ohne:
            return _fehler(f"Der Anhang ist mit {mb:g} MB zu groß für eine Mail – bitte herunterladen und anders weitergeben.", 413)
        return jsonify({"zu_gross": True, "mb": mb, "grenze": MAIL_GRENZE_MB}), 413
    try:
        mail.senden(a, an, betreff, text, [(name, daten)],
                    kopie_an=a.get("absender_email") if d.get("kopie") else None, ssl_kontext=_ssl_kontext())
    except ValueError as e:
        return _fehler(str(e), 502)
    verlauf = [v for v in (db.get_settings().get("_steuerberater_versand") or []) if isinstance(v, dict)][-19:]
    verlauf.append({"jahr": jahr, "art": art, "an": ", ".join(an), "am": datetime.now().isoformat(timespec="minutes"),
                    "ohne_belege": ohne and art != "datev", "mb": mb})
    db.save_settings({"_steuerberater_versand": verlauf})
    return jsonify({"an": an, "anhang": name, "mb": mb, "ohne_belege": ohne})


@app.post("/api/versand/test")
def mail_test():
    """Testmail an die eigene Adresse – mit den Werten aus dem Formular (noch nicht gespeichert)."""
    d = _daten()
    cfg = absender()
    gespeichert = (cfg.get("smtp_server"), cfg.get("smtp_benutzer"))
    for k in ("absender_email", "smtp_server", "smtp_port", "smtp_sicherheit", "smtp_benutzer", "smtp_passwort",
              "mail_antwort_an", "name"):
        if d.get(k) not in (None, ""):
            cfg[k] = d[k]
    # Das gespeicherte Passwort geht nie an einen anderen Server oder Benutzer
    if (cfg.get("smtp_passwort") and not d.get("smtp_passwort")
            and _smtp_anders(gespeichert, (cfg.get("smtp_server"), cfg.get("smtp_benutzer")))):
        return _fehler("Server oder Benutzer geändert: Bitte das Passwort neu eingeben.", 502)
    try:
        an = mail.adressen(cfg.get("absender_email"))
        cfg["smtp_port"] = int(cfg.get("smtp_port") or 587)
        mail.senden(cfg, an, "Testmail von DJ Office Studio",
                    "Hallo,\n\ndiese Testmail zeigt: Der E-Mail-Versand aus DJ Office Studio funktioniert.\n\n"
                    f"Server: {cfg['smtp_server']}:{cfg['smtp_port']} ({cfg.get('smtp_sicherheit')})",
                    ssl_kontext=_ssl_kontext())
    except ValueError as e:
        return _fehler(str(e), 502)
    return jsonify({"an": an[0]})


def _pdf_response(inv, download=False):
    disposition = "attachment" if download or request.args.get("download") else "inline"
    return Response(beleg_pdf(inv, absender_fuer(inv)), mimetype="application/pdf",
                    headers={"Content-Disposition": f'{disposition}; filename="{pdf_filename(inv)}"'})


@app.get("/api/rechnungen/<int:inv_id>/girocode")
def invoices_girocode(inv_id):
    """GiroCode zum Anzeigen in der App (z. B. Kunde bezahlt direkt nach der Feier am Handy)."""
    inv = db.get_invoice(inv_id) or abort(404)
    a = absender() | {"girocode": True}   # Anzeigen geht auch, wenn der Druck im PDF abgeschaltet ist
    if not (a.get("iban") and (a.get("kontoinhaber") or a.get("name"))):
        return _fehler("Für den QR-Code fehlen IBAN oder Name – bitte unter ⚙ Einstellungen eintragen.")
    daten = girocode_fuer_rechnung({**inv, "gesamt": inv["offen_betrag"]}, a)   # seit 1.17: nur der offene Rest
    if not daten or inv["bezahlt"] or inv["storniert_durch"]:
        return _fehler("Für diese Rechnung gibt es keinen offenen Betrag zum Überweisen.")
    if request.args.get("info"):
        return jsonify({"empfaenger": (a.get("kontoinhaber") or a.get("name")).strip()[:70],
                        "iban": a["iban"], "bic": a.get("bic", ""), "betrag": inv["offen_betrag"],
                        "zweck": f"Rechnung {inv['nummer']}"})
    return Response(girocode_svg(daten), mimetype="image/svg+xml", headers={"Cache-Control": "no-store"})


@app.get("/api/rechnungen/<int:inv_id>/pdf")
def invoices_pdf(inv_id):
    return _pdf_response(db.get_invoice(inv_id) or abort(404))


def _download(laden, zip_praefix):
    """Mehrere Belege auf einmal: ?ids=1,2,3 → ZIP (bei genau einem Beleg direkt das PDF)."""
    try:
        ids = [int(x) for x in request.args.get("ids", "").split(",") if x.strip()]
    except ValueError:
        abort(400)
    invoices = [inv for inv in (laden(i) for i in dict.fromkeys(ids)) if inv]
    if not invoices:
        abort(404)
    if len(invoices) == 1:
        return _pdf_response(invoices[0], download=True)

    buf = io.BytesIO()
    used = set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for inv in invoices:
            name = pdf_filename(inv)
            stem, n = name.removesuffix(".pdf"), 2
            while name in used:          # gleiche Dateinamen nicht überschreiben
                name, n = f"{stem}_{n}.pdf", n + 1
            used.add(name)
            zf.writestr(name, beleg_pdf(inv, absender_fuer(inv)))
    zip_name = f"{zip_praefix}_{date.today():%Y-%m-%d}.zip"
    return Response(buf.getvalue(), mimetype="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{zip_name}"'})


@app.get("/api/rechnungen/download")
def invoices_download():
    return _download(db.get_invoice, "Rechnungen")


@app.get("/api/angebote/download")
def offers_download():
    return _download(db.get_offer, "Angebote")


# ---------- Paperless-ngx (Eingangsordner) ----------

def _paperless_ordner(a=None):
    a = a if a is not None else absender()
    return (a.get("paperless_eingangsordner") or "").strip()


def _in_eingangsordner(ordner, name, pdf_bytes):
    """PDF in den Eingangsordner legen. Erst als .part schreiben und dann umbenennen,
    damit Paperless keine halb geschriebene Datei einliest. Gleichnamige Dateien werden nicht überschrieben."""
    stem, n = name.removesuffix(".pdf"), 2
    ziel = os.path.join(ordner, name)
    while os.path.exists(ziel):
        ziel, n = os.path.join(ordner, f"{stem}_{n}.pdf"), n + 1
    tmp = ziel + ".part"
    with open(tmp, "wb") as f:
        f.write(pdf_bytes)
    os.replace(tmp, ziel)
    return os.path.basename(ziel)


@app.post("/api/paperless")
def invoices_to_paperless():
    """Ausgewählte Rechnungen oder Angebote als PDF in den Eingangsordner von Paperless legen:
    {"ids": [1, 2, 3], "art": "rechnung" | "angebot"}."""
    a = absender()
    daten = _daten()
    angebot = daten.get("art") == "angebot"
    laden, table = (db.get_offer, "angebote") if angebot else (db.get_invoice, "rechnungen")
    ordner = _paperless_ordner(a)
    if not a.get("paperless_installiert"):
        return jsonify({"error": "Paperless ist nicht aktiviert – unter ⚙ Einstellungen "
                                 "„Paperless-ngx ist installiert“ einschalten."}), 400
    if not ordner:
        return jsonify({"error": "Paperless ist nicht eingerichtet – bitte unter ⚙ Einstellungen "
                                 "den Paperless-Eingangsordner eintragen."}), 400
    if not os.path.isdir(ordner):
        # Bewusst nicht anlegen: Bei falschem Pfad würden die PDFs sonst unbemerkt liegen bleiben
        return jsonify({"error": f"Eingangsordner {ordner} nicht gefunden – Pfad unter ⚙ Einstellungen prüfen"
                                 + ("." if DESKTOP else " (muss unter /share oder /media liegen).")}), 400

    ok, fehler = [], []
    for inv_id in dict.fromkeys(daten.get("ids") or []):
        inv = laden(inv_id)
        if not inv:
            continue
        name = pdf_filename(inv)
        if _import_ohne_original(inv):
            fehler.append({"id": inv_id, "name": name, "error": f"{name} wurde importiert, das Original-PDF fehlt – "
                           "nicht gesendet (sonst käme ein Nachbau statt des Originals an). Original unter "
                           "Import noch einmal hochladen."})
            continue
        try:
            _in_eingangsordner(ordner, name, beleg_pdf(inv, absender_fuer(inv, a)))
        except OSError as e:
            fehler.append({"id": inv_id, "name": name, "error": f"{name} konnte nicht abgelegt werden: {e}"})
            continue
        db.set_paperless(inv_id, datetime.now().isoformat(timespec="seconds"), table)
        if not angebot:
            db.festschreiben(inv_id, absender_jetzt(a=a))   # an Paperless übergeben = verschickt/abgelegt
        ok.append(inv_id)
    return jsonify({"ok": ok, "fehler": fehler})


@app.post("/api/vorschau")
def invoices_preview():
    data = _daten()
    data["nummer"] = (data.get("nummer") or "").strip() or "VORSCHAU"
    # id = gerade bearbeitete Rechnung – damit ihre eigenen Anzahlungs-Abzüge nicht als „schon abgezogen“ gelten
    inv_id = data.get("id") if isinstance(data.get("id"), int) else None
    return _pdf_response(_validate_invoice(data, inv_id, check_number=False, art=data.get("art") or "rechnung", pflicht=False))


# ---------- Angebote ----------

@app.get("/api/angebote")
def offers_list():
    return jsonify([a | {"name": pdf_filename(a).removesuffix(".pdf")} for a in db.list_offers()])


@app.get("/api/angebote/naechste-nummer")
def offers_next():
    return jsonify({"nummer": naechste_nummer("angebote")})


@app.get("/api/angebote/<int:offer_id>")
def offers_get(offer_id):
    return jsonify(db.get_offer(offer_id) or abort(404))


def _save_offer(offer_id=None):
    a = _validate_invoice(_daten(), offer_id, art="angebot")
    a["kunde_id"] = db.upsert_customer({**a["kunde"], "id": a["kunde_id"]})
    alt = db.get_offer(offer_id) if offer_id else None
    if alt and alt.get("original_sha") and any(alt.get(k) != a.get(k) for k in ("nummer", "datum", "kunde", "positionen", "gesamt")):
        db.original_setzen("angebote", offer_id, None)   # geändert → das importierte Original passt nicht mehr
    offer_id = db.save_offer(a, offer_id)
    return {"id": offer_id, "datei": _write_pdf_file(a)}


@app.post("/api/angebote")
def offers_create():
    return jsonify(_save_offer()), 201


@app.put("/api/angebote/<int:offer_id>")
def offers_update(offer_id):
    db.get_offer(offer_id) or abort(404)
    return jsonify(_save_offer(offer_id))


@app.patch("/api/angebote/<int:offer_id>/status")
def offers_status(offer_id):
    status = _daten().get("status")
    if status not in db.STATUS:
        abort(400)
    db.set_offer_status(offer_id, status)
    return "", 204


@app.post("/api/angebote/<int:offer_id>/nachgefragt")
def offers_followed_up(offer_id):
    """Nachfrage von Hand vermerken (z. B. angerufen) bzw. mit {"nachgefragt": false} zurücknehmen."""
    db.get_offer(offer_id) or abort(404)
    d = _daten()
    if d.get("nachgefragt") is False:
        db.set_offer_nachgefragt(offer_id, None)
    else:
        db.set_offer_nachgefragt(offer_id, date.today().isoformat(), str(d.get("wie") or "von Hand vermerkt"))
    return "", 204


@app.delete("/api/angebote/<int:offer_id>")
def offers_delete(offer_id):
    """Seit 1.17: in den Papierkorb – wiederherstellbar."""
    db.get_offer(offer_id) or abort(404)
    db.delete_offer(offer_id)
    return "", 204


@app.get("/api/papierkorb/dokumente")
def papierkorb_dokumente():
    """Gelöschte Angebote und Verträge (seit 1.17)."""
    return jsonify({"angebote": db.deleted_offers(), "vertraege": vertraege.geloeschte()})


@app.post("/api/angebote/<int:offer_id>/wiederherstellen")
def offers_restore(offer_id):
    if not db.restore_offer(offer_id):
        abort(404)
    return jsonify(db.get_offer(offer_id))


@app.delete("/api/angebote/<int:offer_id>/endgueltig")
def offers_purge(offer_id):
    if not db.purge_offer(offer_id):
        return _fehler("Endgültig löschen geht nur aus dem Papierkorb.", 409)
    return "", 204


@app.get("/api/angebote/<int:offer_id>/pdf")
def offers_pdf(offer_id):
    return _pdf_response(db.get_offer(offer_id) or abort(404))


# ---------- Import alter Rechnungen ----------

def _norm_key(s):
    return " ".join((s or "").lower().split())


ORIGINAL_NUR_ALT = ("Ein Original lässt sich nur bei importierten bzw. nachgetragenen Rechnungen hinterlegen – "
                    "bei Rechnungen aus der App ist deren PDF schon das Original.")


def _altes_original_erlaubt(inv):
    """Seit 1.19.13: Original hochladen bzw. Datum übernehmen nur bei importierten oder nachgetragenen Rechnungen
    (wie in der Oberfläche) – sonst lieferten PDF-Knopf, Mail und Paperless eine fremde Datei statt der Rechnung."""
    return (inv.get("absender") or {}).get("quelle") in ("import", "nachgetragen")


def _import_ohne_original(inv):
    """Importierte Rechnung, deren Original-PDF die App nicht hat (Import vor 1.19.7)."""
    return (inv.get("absender") or {}).get("quelle") == "import" and not db.original_vorhanden(inv.get("original_sha"))


def _importierte_ohne_original(nummer, gesamt=None, kunde_name=None):
    """Vorhandene Rechnung, an die das Original eines erneuten Imports gehört. Seit 1.19.8 auch Importe von vor
    1.7.2 (damals nicht als Import gekennzeichnet): dann müssen Nummer, Betrag und Empfänger übereinstimmen."""
    for inv in db.list_invoices():
        if inv["nummer"] != nummer or inv.get("storno_von") or not inv["festgeschrieben"] \
                or db.original_vorhanden(inv.get("original_sha")):
            continue
        if _import_ohne_original(inv):
            return inv
        if (inv.get("absender") or {}).get("quelle") != "nachgetragen":
            continue        # seit 1.19.9: von der App selbst ausgestellt – deren PDF ist schon das Original
        try:
            gleich = abs(float(gesamt) - float(inv["gesamt"])) < 0.005 \
                and _norm_key(kunde_name) == _norm_key(inv["kunde"].get("name")) != ""
        except (TypeError, ValueError):
            gleich = False
        if gleich:
            return inv
    return None


def _nummer_kern(n):
    return (n or "").strip().lstrip("0").lower()


def _nummer_basis(n):
    """Seit 1.19.10: „028-2“ → „028“ (doppelt vergebene Nummer mit Zusatz)."""
    return re.sub(r"-\d+$", "", (n or "").strip())


def _gleiche_nummer(a, b):
    """Nummer im Original passt zur Rechnung – auch, wenn die Rechnung in der App den Zusatz „-2“ trägt."""
    return _nummer_kern(a) in (_nummer_kern(b), _nummer_kern(_nummer_basis(b)))


def _freie_zusatznummer(nummer):
    i = 2
    while db.number_taken(f"{nummer}-{i}"):
        i += 1
    return f"{nummer}-{i}"


def _doppelt_vergeben(doc):
    """Seit 1.19.10: Nummer gibt es schon, aber für eine andere Rechnung (anderes Datum, anderer Betrag oder Kunde,
    anderes Original) → als zweite Rechnung mit Zusatz anbieten. None, wenn es dieselbe Rechnung ist."""
    vorhanden = [i for i in db.list_invoices() if i["nummer"] == doc["nummer"] or _nummer_basis(i["nummer"]) == doc["nummer"]]
    for i in vorhanden:
        if i.get("original_sha") and i["original_sha"] == doc.get("original"):
            return None                                     # genau diese Datei ist schon da
        if i["datum"] == doc.get("datum") and abs(float(i["gesamt"]) - float(doc.get("gesamt") or 0)) < 0.005 \
                and _norm_key(i["kunde"].get("name")) == _norm_key(doc["kunde"].get("name")):
            return None                                     # dieselbe Rechnung
    return {"nummer_neu": _freie_zusatznummer(doc["nummer"]),
            "vorhanden": [{"nummer": i["nummer"], "datum": i["datum"], "kunde": i["kunde"].get("name") or "", "gesamt": i["gesamt"]}
                          for i in vorhanden]}


def _original_daten(sha):
    """Seit 1.19.9: Rechnungsdatum und Lieferdaten aus dem Original-PDF (einmal gelesen, dann zwischengespeichert)."""
    if not sha:
        return {}
    d = db.original_gelesen(sha)
    if d is None:
        try:
            doc = importer.parse_document(importer.pdf_text(db.original_lesen(sha) or b""))
            d = {"datum": doc.get("datum") or "", "nummer": doc.get("nummer") or "",
                 "lieferdaten": [p.get("lieferdatum") or "" for p in doc.get("positionen") or []]}
        except Exception:  # noqa: BLE001 – nicht lesbar (Scan, fremdes Layout): dann eben nichts vergleichen
            d = {}
        db.original_gelesen_setzen(sha, d)
    return d


def _original_datum_abweichend(inv):
    """Datum laut Original, wenn es vom gespeicherten Rechnungsdatum abweicht – sonst None."""
    if not inv.get("original_sha"):
        return None
    d = _original_daten(inv["original_sha"])
    if not d.get("datum") or d["datum"] == inv["datum"]:
        return None
    if d.get("nummer") and not _gleiche_nummer(d["nummer"], inv["nummer"]):
        return None
    return d["datum"]


def _original_nummer_abweichend(inv):
    """Seit 1.19.10: Nummer im Original, wenn die Rechnung in der App einen Zusatz trägt (doppelt vergeben)."""
    if not inv.get("original_sha") or _nummer_basis(inv["nummer"]) == inv["nummer"]:
        return None
    n = _original_daten(inv["original_sha"]).get("nummer")
    return n if n and _nummer_kern(n) != _nummer_kern(inv["nummer"]) else None


@app.post("/api/rechnungen/<int:inv_id>/original/datum")
def invoices_original_datum(inv_id):
    """Seit 1.19.9: Rechnungsdatum (mit Bezahlt- und Lieferdatum) aus dem hinterlegten Original übernehmen."""
    inv = db.get_invoice(inv_id) or abort(404)
    if not _altes_original_erlaubt(inv):
        return _fehler(ORIGINAL_NUR_ALT, 409)
    neu_datum = _original_datum_abweichend(inv)
    if not neu_datum:
        return _fehler("Das Datum stimmt schon mit dem Original überein.")
    if not _ist_datum(neu_datum):
        return _fehler("Im Original steht kein gültiges Datum.")
    d = _original_daten(inv["original_sha"])
    positionen = [dict(p) for p in inv["positionen"]]
    lief = d.get("lieferdaten") or []
    if len(lief) == len(positionen):
        for p, l in zip(positionen, lief):
            if l and isinstance(l, str) and _ist_datum(l):
                p["lieferdatum"] = l
    # Bezahlt-Datum war beim Import das Rechnungsdatum (Zahlung unbekannt) → mitziehen; ein echtes Zahldatum bleibt
    bezahlt_am = neu_datum if inv.get("bezahlt_am") == inv["datum"] else inv.get("bezahlt_am")
    neu = inv | {"datum": neu_datum, "bezahlt_am": bezahlt_am, "positionen": positionen}
    abschluss.pruefen(*_rechnung_jahre(inv), *_rechnung_jahre(neu))
    db.rechnung_datum_korrigieren(inv_id, neu_datum, bezahlt_am, positionen)
    finanzen.fahrt_aktualisieren(inv_id, absender())
    return jsonify({"datum": neu_datum, "bezahlt_am": bezahlt_am})


@app.post("/api/rechnungen/<int:inv_id>/original")
def invoices_original(inv_id):
    """Seit 1.19.8: Original-PDF einer alten (festgeschriebenen) Rechnung hinterlegen – der PDF-Knopf zeigt dann genau diese Datei."""
    inv = db.get_invoice(inv_id) or abort(404)
    if not inv["festgeschrieben"] or inv.get("storno_von"):
        return _fehler("Ein Original lässt sich nur bei festgeschriebenen Rechnungen hinterlegen (nicht bei Entwürfen und Stornorechnungen).")
    if not _altes_original_erlaubt(inv):
        return _fehler(ORIGINAL_NUR_ALT, 409)
    f = request.files.get("datei")
    daten = f.read(20 * 1024 * 1024 + 1) if f else b""
    if daten[:5] != b"%PDF-":
        return _fehler("Bitte eine PDF-Datei auswählen.")
    if len(daten) > 20 * 1024 * 1024:
        return _fehler("Die PDF ist größer als 20 MB.")
    try:
        text = importer.pdf_text(daten)
    except Exception:  # noqa: BLE001 – defekt oder geschützt
        return _fehler("Die PDF konnte nicht gelesen werden (defekt oder geschützt).")
    m = importer.NUMMER.search(text or "")
    if m and m.group(1).lower() == "rechnung" and not _gleiche_nummer(m.group(2), inv["nummer"]):
        return _fehler(f"Diese PDF ist Rechnung Nr. {m.group(2)}, nicht Nr. {inv['nummer']} – bitte die passende Datei wählen.", 409)
    db.original_setzen("rechnungen", inv_id, db.original_speichern(daten))
    return jsonify({"ok": True, "original_datum": _original_datum_abweichend(db.get_invoice(inv_id))})


@app.delete("/api/rechnungen/<int:inv_id>/original")
def invoices_original_weg(inv_id):
    """Seit 1.19.9: hinterlegtes Original wieder entfernen (z. B. falsche Datei) – die Datei selbst bleibt gespeichert."""
    db.get_invoice(inv_id) or abort(404)
    db.original_setzen("rechnungen", inv_id, None)
    return "", 204


@app.post("/api/import/analyse")
def import_analyse():
    """PDFs (Rechnungen und Angebote gemischt) auslesen und Vorschläge liefern. Gespeichert wird nur das
    Original-PDF (seit 1.19.7) – übernommen wird erst mit /api/import/uebernehmen."""
    db.originale_aufraeumen()   # seit 1.19.13: Originale früherer, nicht übernommener Vorschauen
    rechnungen, angebote, fehler = [], [], []
    for f in request.files.getlist("dateien"):
        try:
            daten = f.read()
            doc = importer.parse_document(importer.pdf_text(daten))
            if not doc["kunde"].get("name") or not doc["positionen"]:
                raise ValueError("Empfänger oder Positionen nicht erkannt")
            doc["datei"] = f.filename
            doc["original"] = db.original_speichern(daten)
            if doc["art"] == "angebot":
                doc["nummer_vorhanden"] = bool(doc["nummer"]) and db.number_taken(doc["nummer"], table="angebote")
                angebote.append(doc)
            else:
                doc["nummer_vorhanden"] = db.number_taken(doc["nummer"])
                doc["original_nachtragen"] = doc["nummer_vorhanden"] and _importierte_ohne_original(
                    doc["nummer"], doc["gesamt"], doc["kunde"].get("name")) is not None
                if doc["nummer_vorhanden"] and not doc["original_nachtragen"]:
                    doc["doppelt"] = _doppelt_vergeben(doc)
                rechnungen.append(doc)
        except ValueError as e:
            fehler.append({"datei": f.filename, "fehler": str(e)})
        except Exception:  # defekte/fremde PDFs sollen den Rest nicht aufhalten
            app.logger.exception("Import von %s fehlgeschlagen", f.filename)
            fehler.append({"datei": f.filename, "fehler": "PDF konnte nicht gelesen werden (defekt oder geschützt)"})

    # Empfänger (einmalig je Name+Ort)
    bekannte = {(_norm_key(k["name"]), _norm_key(k["ort"])) for k in db.list_items("kunden")}
    kunden, seen = [], set()
    for inv in sorted(rechnungen + angebote, key=lambda r: r["datum"], reverse=True):  # neueste Adresse gewinnt
        k = inv["kunde"]
        key = (_norm_key(k["name"]), _norm_key(k["ort"]))
        if key not in seen:
            seen.add(key)
            kunden.append({**k, "vorhanden": key in bekannte})

    # Textbaustein-Vorschläge (gleiche Texte zusammengefasst, vorhandene ausgelassen)
    vorhandene = db.list_items("textbausteine")
    vorhandene_tb = {_norm_key(t["text"]) for t in vorhandene} | {_norm_key(t["titel"]) for t in vorhandene}
    vorschlaege = {}
    for inv in rechnungen + angebote:
        for p in inv["positionen"]:
            v = importer.textbaustein_vorschlag(p["beschreibung"])
            key = _norm_key(v["text"])
            if key in vorhandene_tb or _norm_key(v["titel"]) in vorhandene_tb:
                continue
            vorschlaege.setdefault(key, {**v, "anzahl": 0})["anzahl"] += 1
    textbausteine = sorted(vorschlaege.values(), key=lambda v: -v["anzahl"])

    rechnungen.sort(key=lambda r: r["nummer"])
    angebote.sort(key=lambda r: (r["datum"], r["nummer"]))
    return jsonify({"rechnungen": rechnungen, "angebote": angebote, "kunden": kunden,
                    "textbausteine": textbausteine, "fehler": fehler})


@app.post("/api/import/uebernehmen")
def import_uebernehmen():
    data = _daten()
    n_kunden = n_tb = n_rech = n_ang = 0
    for k in data.get("kunden") or []:
        if (k.get("name") or "").strip():
            db.upsert_customer(k)
            n_kunden += 1
    for t in data.get("textbausteine") or []:
        if (t.get("text") or "").strip():
            db.save_item("textbausteine", {"titel": (t.get("titel") or t["text"][:40]).strip(),
                                           "text": t["text"].strip()})
            n_tb += 1
    n_orig = 0
    for inv in data.get("rechnungen") or []:
        nummer = (inv.get("nummer") or "").strip()
        original = inv.get("original") if isinstance(inv.get("original"), str) and db.original_vorhanden(inv.get("original")) else None
        if nummer and db.number_taken(nummer):
            alt = _importierte_ohne_original(nummer, inv.get("gesamt"), (inv.get("kunde") or {}).get("name"))   # Original ergänzen
            if alt and original:
                db.original_setzen("rechnungen", alt["id"], original)
                n_orig += 1
                continue
            if not inv.get("als_doppelt"):
                continue
            nummer = _freie_zusatznummer(nummer)    # seit 1.19.10: doppelt vergebene Nummer → „028-2“
        if not nummer or not inv.get("positionen"):
            continue
        kunde = {k: (inv["kunde"].get(k) or "").strip() for k in db.TABLES["kunden"]}
        inv_id = db.save_invoice({
            "nummer": nummer, "datum": inv.get("datum") or date.today().isoformat(),
            "kunde": kunde, "kunde_id": db.upsert_customer(kunde),
            "positionen": inv["positionen"], "zahlungsbedingung": inv.get("zahlungsbedingung") or "",
            "gesamt": round(sum(float(p.get("preis") or 0) for p in inv["positionen"]), 2),
            "bezahlt": bool(data.get("bezahlt")),
            "bezahlt_am": (inv.get("datum") or date.today().isoformat()) if data.get("bezahlt") else None,  # Zahlung unbekannt → Rechnungsdatum
            "festgeschrieben": True,   # alte, bereits verschickte Rechnungen
            "absender": absender_jetzt("import"),   # den damaligen kennt die App nicht – Original ist die importierte PDF
        })
        if original:
            db.original_setzen("rechnungen", inv_id, original)
        n_rech += 1
    status = data.get("angebot_status") if data.get("angebot_status") in db.STATUS else "offen"
    for a in data.get("angebote") or []:
        nummer = (a.get("nummer") or "").strip() or naechste_nummer("angebote")  # ohne Nummer → nächste freie
        if db.number_taken(nummer, table="angebote") or not a.get("positionen"):
            continue
        kunde = {k: (a["kunde"].get(k) or "").strip() for k in db.TABLES["kunden"]}
        offer_id = db.save_offer({
            "nummer": nummer, "datum": a.get("datum") or date.today().isoformat(),
            "gueltig_bis": a.get("gueltig_bis") or "",
            "kunde": kunde, "kunde_id": db.upsert_customer(kunde),
            "positionen": a["positionen"], "zahlungsbedingung": "", "hinweise": a.get("hinweise") or "",
            "gesamt": round(sum(float(p.get("preis") or 0) for p in a["positionen"]), 2),
        })
        if isinstance(a.get("original"), str) and db.original_vorhanden(a["original"]):
            db.original_setzen("angebote", offer_id, a["original"])
        if status != "offen":
            db.set_offer_status(offer_id, status)
        n_ang += 1
    db.originale_aufraeumen()
    return jsonify({"kunden": n_kunden, "textbausteine": n_tb, "rechnungen": n_rech, "angebote": n_ang, "originale": n_orig})


if __name__ == "__main__":
    from waitress import serve

    applog.einrichten()                  # seit 1.27.6: Ausgaben auch in <Datenordner>/protokoll.txt (zum Herunterladen)
    db.init()
    kette.start()                        # seit 1.25: Buchungsprotokoll – vor allem anderen, was etwas ändert
    absender_festhalten()
    abschluss.jahre_festhalten()         # seit 1.8: Kleinunternehmer/Fahrzeug je Jahr
    umsatzsteuer.umstieg_faellig()       # seit 1.28: vorgemerkter Umstieg auf Umsatzsteuer
    finanzen.ordner_waechter_starten()   # Belege-Ordner regelmäßig einlesen
    postfach.waechter_starten()          # seit 1.16: Belege aus dem Postfach
    meldungen.waechter_starten()         # seit 1.17: Benachrichtigungen
    pruefung.waechter_starten()          # seit 1.22: Sicherung/Daten/Speicher prüfen
    finanzen.texterkennung_starten()     # Fotos und Scans im Hintergrund lesen
    port = int(os.environ.get("PORT", "8099"))
    print(f"DJ Office Studio läuft auf Port {port}")
    serve(app, host="0.0.0.0", port=port)
