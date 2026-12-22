"""Seit 1.30: Datenschutz-Vorlagen – Datenschutzhinweis für Kunden (Art. 13 DSGVO) und Verzeichnis der
Verarbeitungstätigkeiten (Art. 30 DSGVO).

Beide Texte entstehen aus den Einstellungen: Genannt wird nur, was wirklich genutzt wird (Mail-Versand, Kartendienst,
Postfach, Paperless, Sicherungskopie …). Sie sind ein Vorschlag, keine Rechtsberatung. Der Hinweis kann Angeboten
und Verträgen beim Mailversand als PDF beiliegen (Einstellung „datenschutz_anhang“); das Verzeichnis lässt sich wie
die Verfahrensdokumentation als PDF in den Unterlagen ablegen – frühere Fassungen bleiben dort liegen.
"""
import os
import uuid
from datetime import date

from flask import Blueprint, Response, jsonify, request

import aufbewahrung
import db
import formate

bp = Blueprint("datenschutz", __name__)

HINWEIS_TITEL = "Datenschutzhinweis"
VERZEICHNIS_TITEL = "Verzeichnis der Verarbeitungstätigkeiten"
NOTIZ_MAX = 4000


def _main():
    import main
    return main


def _lage(a=None):
    """Was ist eingerichtet? – daraus ergeben sich Empfänger und Maßnahmen."""
    m = _main()
    a = a or m.absender()
    s = db.get_settings()
    return {
        "a": a, "desktop": m.DESKTOP,
        "name": (a.get("name") or "").strip() or "(Name in den Einstellungen eintragen)",
        "anschrift": ", ".join(x for x in (a.get("strasse"), a.get("plz_ort")) if x),
        "telefon": (a.get("telefon") or "").strip(),
        "email": (a.get("absender_email") or "").strip(),
        "mail": bool((a.get("smtp_server") or "").strip() and (a.get("absender_email") or "").strip()),
        "karte": bool(a.get("kartendienst")),
        "stb": bool((a.get("steuerberater_email") or "").strip() or (a.get("datev_berater") or "").strip()),
        "postfach": bool(a.get("postfach_an") and (a.get("imap_server") or "").strip()),
        "paperless": bool(a.get("paperless_installiert") or (a.get("paperless_url") or "").strip()),
        "passwort": bool(s.get("_sicherung_pub")),
        "kopie": bool((a.get("sicherung_kopie_ordner") or "").strip()),
        "belege_j": aufbewahrung.JAHRE_BELEGE, "buecher_j": aufbewahrung.JAHRE_BUECHER, "kunde_j": aufbewahrung.KUNDE_JAHRE,
    }


# ---------- Datenschutzhinweis für Kunden (Art. 13) ----------

def hinweis_abschnitte(a=None):
    """→ [(Überschrift, [Absatz, …]), …] – in der Sie-Form, für Kunden und Veranstalter."""
    x = _lage(a)
    kontakt = ", ".join(t for t in (x["anschrift"], f"Telefon {x['telefon']}" if x["telefon"] else "",
                                    f"E-Mail {x['email']}" if x["email"] else "") if t)
    out = [("Wer ist verantwortlich?", [f"{x['name']}{f', {kontakt}' if kontakt else ''}. "
                                         "Ein Datenschutzbeauftragter ist nicht benannt (gesetzlich nicht erforderlich)."])]
    out.append(("Welche Daten verarbeite ich?", [
        "Name und Anschrift, Ihre Kontaktdaten (E-Mail, Telefon), Angaben zur Veranstaltung (Datum, Ort, Anlass, Ablauf, "
        "Ansprechpartner vor Ort, Musikwünsche), vereinbarte Preise und Zahlungseingänge sowie – wenn Sie den Vertrag auf "
        "meinem Gerät unterschreiben – Ihre Unterschrift."]))
    out.append(("Wozu und auf welcher Grundlage?", [
        "Für Angebot, Vertrag, die Durchführung Ihrer Veranstaltung und die Abrechnung (Art. 6 Abs. 1 lit. b DSGVO).",
        "Für die gesetzlichen Aufbewahrungspflichten aus Steuer- und Handelsrecht (Art. 6 Abs. 1 lit. c DSGVO, § 147 AO, "
        "§ 257 HGB).",
        "Wenn Sie schon bei mir gebucht haben, frage ich vor einem ähnlichen Anlass im Folgejahr gegebenenfalls einmal nach, "
        "ob Sie wieder einen DJ brauchen (berechtigtes Interesse, Art. 6 Abs. 1 lit. f DSGVO). Dem können Sie jederzeit "
        "formlos widersprechen."]))
    empf = []
    if x["stb"]:
        empf.append("mein Steuerberater (für Buchhaltung und Steuererklärung)")
    empf.append("das Finanzamt, soweit gesetzlich vorgeschrieben")
    empf.append("ein Ersatz-DJ, falls ich ausfalle und Sie einer Vertretung zustimmen")
    if x["mail"]:
        empf.append("mein E-Mail-Anbieter, über den E-Mails an Sie und von Ihnen laufen (Auftragsverarbeitung)")
    absaetze = ["Ihre Daten bekommen nur, wer sie für den Auftrag oder von Gesetzes wegen braucht: " + "; ".join(empf) + "."]
    if x["karte"]:
        absaetze.append("Zur Berechnung der Anfahrt wird nur die Adresse des Veranstaltungsorts – ohne Namen – an den "
                        "Kartendienst OpenStreetMap übermittelt (OpenStreetMap Foundation, Vereinigtes Königreich; für das "
                        "Vereinigte Königreich gilt ein Angemessenheitsbeschluss der EU-Kommission).")
    absaetze.append("Darüber hinaus gebe ich nichts weiter und verkaufe keine Daten. Meine Buchhaltung führe ich mit einer "
                    "Software auf meinem eigenen Gerät" + ("; Sicherungskopien sind verschlüsselt." if x["passwort"] else "."))
    out.append(("Wer bekommt Ihre Daten?", absaetze))
    out.append(("Wie lange speichere ich Ihre Daten?", [
        f"Rechnungen und Buchungsbelege {x['belege_j']} Jahre, Bücher und Aufzeichnungen {x['buecher_j']} Jahre – jeweils ab "
        "dem Ende des Kalenderjahres, in dem sie entstanden sind. Die übrigen Angaben (z. B. Kontaktdaten, Angebote ohne "
        f"Auftrag) lösche ich, wenn sie nicht mehr gebraucht werden, spätestens {x['kunde_j']} Jahre nach dem letzten "
        "Auftrag oder auf Ihren Wunsch, soweit keine Aufbewahrungspflicht entgegensteht."]))
    out.append(("Ihre Rechte", [
        "Sie können Auskunft über Ihre Daten verlangen (Art. 15), ihre Berichtigung (Art. 16), Löschung (Art. 17), "
        "Einschränkung der Verarbeitung (Art. 18) und die Herausgabe in einem gängigen Format (Art. 20). Der Verarbeitung "
        "aus berechtigtem Interesse können Sie widersprechen (Art. 21). Eine kurze Nachricht an mich genügt.",
        "Sie haben außerdem das Recht, sich bei einer Datenschutz-Aufsichtsbehörde zu beschweren (Art. 77 DSGVO), zum "
        "Beispiel in dem Bundesland, in dem Sie wohnen."]))
    out.append(("Müssen Sie Ihre Daten angeben?", [
        "Für Angebot, Vertrag und Rechnung brauche ich Name, Anschrift und die Angaben zur Veranstaltung – ohne sie kann ich "
        "den Auftrag nicht annehmen. Es gibt keine automatisierte Entscheidungsfindung und kein Profiling."]))
    return out


# ---------- Verzeichnis der Verarbeitungstätigkeiten (Art. 30) ----------

def verzeichnis_abschnitte(a=None, heute=None):
    """→ [(Überschrift, [Absatz, …]), …] – für die eigenen Unterlagen (Ich-Form)."""
    x = _lage(a)
    heute = heute or date.today()
    b, k = x["belege_j"], x["buecher_j"]
    wer = ", ".join(t for t in (x["name"], x["anschrift"], f"Telefon {x['telefon']}" if x["telefon"] else "",
                                f"E-Mail {x['email']}" if x["email"] else "") if t)
    out = [("1. Verantwortlicher", [
        wer + ".",
        "Tätigkeit: DJ und Veranstaltungsdienstleistungen. Ein Datenschutzbeauftragter ist nicht benannt – nicht erforderlich, "
        "weil weniger als 20 Personen ständig personenbezogene Daten verarbeiten (§ 38 BDSG).",
        f"Stand: {formate.datum(heute.isoformat())}."])]

    taetigkeiten = []
    empf_kunde = ["Steuerberater" if x["stb"] else None, "Finanzamt (gesetzlich)", "Ersatz-DJ im Verhinderungsfall",
                  "E-Mail-Anbieter (Auftragsverarbeitung)" if x["mail"] else None]
    taetigkeiten.append(("Kunden, Angebote, Verträge und Rechnungen", [
        "Zweck: Angebote erstellen, Verträge schließen, Veranstaltungen durchführen, abrechnen und Zahlungen überwachen "
        "(Zahlungserinnerung, Mahnung).",
        "Rechtsgrundlage: Art. 6 Abs. 1 lit. b DSGVO (Vertrag), lit. c (Aufbewahrungspflicht).",
        "Betroffene: Kunden und Veranstalter, Ansprechpartner vor Ort.",
        "Daten: Name, Anschrift, E-Mail, Telefon, Angaben zur Veranstaltung, Preise, Zahlungseingänge, Unterschriften auf "
        "Verträgen, Versand-Protokoll.",
        "Empfänger: " + ", ".join(e for e in empf_kunde if e) + ".",
        f"Löschfrist: Rechnungen {b} Jahre, Aufzeichnungen {k} Jahre ab Jahresende; übrige Kundendaten spätestens "
        f"{x['kunde_j']} Jahre nach dem letzten Auftrag (die App schlägt sie unter Unterlagen → Aufbewahrung zum Löschen vor)."]))
    taetigkeiten.append(("Erinnerung an Stammkunden", [
        "Zweck: Kunden, die schon gebucht haben, vor einem ähnlichen Anlass im Folgejahr einmal ansprechen.",
        "Rechtsgrundlage: Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse); Widerspruch wird in der Kundenakte vermerkt "
        "(„nie erinnern“).",
        "Betroffene und Daten: wie oben (Name, Datum der letzten Feier). Empfänger: keine."]))
    eingang = ["Hochladen in der App"]
    if x["postfach"]:
        eingang.append("Abholen aus dem eigenen Postfach (IMAP)")
    if x["paperless"]:
        eingang.append("Übernahme aus Paperless-ngx (eigener Server)")
    taetigkeiten.append(("Buchhaltung und Belege", [
        "Zweck: Einnahmen-Überschuss-Rechnung, Steuererklärungen, Belegablage nach den GoBD.",
        "Rechtsgrundlage: Art. 6 Abs. 1 lit. c DSGVO (§ 147 AO, § 4 Abs. 3 EStG).",
        "Betroffene: Kunden, Lieferanten, Geschäftspartner (z. B. auf Bewirtungs- und Geschenkbelegen).",
        "Daten: Namen und Anschriften auf Belegen, Beträge, Bankangaben auf Rechnungen. Eingang: " + ", ".join(eingang) + ". "
        "Belegtexte werden auf dem eigenen Gerät ohne Netzverbindung gelesen.",
        "Empfänger: " + ("Steuerberater, " if x["stb"] else "") + "Finanzamt (gesetzlich).",
        f"Löschfrist: Belege {b} Jahre, Bücher und Aufzeichnungen {k} Jahre ab Jahresende."]))
    taetigkeiten.append(("Fahrten", [
        "Zweck: Fahrtkosten nachweisen (Kilometerpauschale bzw. Fahrzeugkosten).",
        "Rechtsgrundlage: Art. 6 Abs. 1 lit. c DSGVO.",
        "Daten: Datum, Start und Ziel (Adressen der Veranstaltungsorte), Kilometer.",
        ("Empfänger: Kartendienst OpenStreetMap (nur Adressen, keine Namen; Vereinigtes Königreich mit "
         "Angemessenheitsbeschluss)." if x["karte"] else "Empfänger: keine – Kilometer werden von Hand eingetragen."),
        f"Löschfrist: {b} Jahre ab Jahresende."]))
    if x["mail"]:
        taetigkeiten.append(("E-Mail-Versand", [
            "Zweck: Angebote, Verträge, Rechnungen und Mahnungen per Mail verschicken.",
            "Rechtsgrundlage: Art. 6 Abs. 1 lit. b DSGVO.",
            "Daten: E-Mail-Adresse, Inhalt der Nachricht, angehängte PDFs.",
            "Empfänger: der eigene E-Mail-Anbieter (Auftragsverarbeitungsvertrag abschließen, meist im Kundenkonto).",
            "Löschfrist: Geschäftsbriefe 6 Jahre (§ 257 HGB), soweit sie Buchungsbelege sind 8 Jahre."]))
    taetigkeiten.append(("Datensicherung", [
        "Zweck: Verlust der Daten vermeiden.",
        "Rechtsgrundlage: Art. 6 Abs. 1 lit. c und f DSGVO (Aufbewahrungspflicht, Schutz der Daten).",
        "Daten: alle oben genannten.",
        ("Speicherort: tägliche verschlüsselte Kopie in einen eigenen Ordner (z. B. Cloud oder NAS) – der Anbieter sieht "
         "nur verschlüsselte Dateien." if x["kopie"] else "Speicherort: Sicherungen auf eigenen Datenträgern.")]))
    for i, (titel, absaetze) in enumerate(taetigkeiten, start=2):
        out.append((f"{i}. {titel}", absaetze))

    tom = [("Die Daten liegen auf meinem eigenen Computer; die App ist nur auf diesem Gerät erreichbar." if x["desktop"] else
            "Die Daten liegen auf meinem eigenen Home-Assistant-Server; die App ist nur nach Anmeldung bei Home Assistant "
            "erreichbar, es ist kein Port nach außen offen."),
           "Keine Verbindung zu Werbe- oder Statistikdiensten, keine Cookies; Schriften liegen in der App.",
           ("Sicherungen sind mit einem Passwort verschlüsselt." if x["passwort"] else
            "Offen: Sicherungs-Passwort festlegen (Einstellungen → Datensicherung), damit Sicherungen verschlüsselt sind."),
           "Belegtexte werden ohne Netzverbindung gelesen; im heruntergeladenen Protokoll sind E-Mail-Adressen und IBANs "
           "unkenntlich gemacht.",
           "Löschen nach Ablauf der Fristen über Unterlagen → Aufbewahrung; Kundendaten lassen sich dort gezielt löschen.",
           "Selbst sicherstellen: Festplattenverschlüsselung des Geräts (FileVault bzw. BitLocker), gutes Passwort für "
           "Gerät bzw. Home Assistant, Bildschirmsperre."]
    out.append((f"{len(taetigkeiten) + 2}. Technische und organisatorische Maßnahmen (Art. 32)", tom))
    notiz = (db.get_settings().get("datenschutz_notiz") or "").strip()
    if notiz:
        out.append((f"{len(taetigkeiten) + 3}. Ergänzungen", [notiz]))
    return out


# ---------- PDF ----------

def _pdf(titel, unterzeile, abschnitte, unterschrift):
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

    def text(t, groesse=10.2, fett=False, farbe=(17, 17, 17), h=5.2):
        pdf.set_font("Body", "B" if fett else "", groesse)
        pdf.set_text_color(*farbe)
        pdf.multi_cell(breite, h, t, new_x="LMARGIN", new_y="NEXT")

    text(titel, 18, True, h=9)
    text(unterzeile, 9.5, farbe=(85, 85, 85))
    pdf.ln(4)
    for kopf, absaetze in abschnitte:
        pdf.ln(2)
        text(kopf, 12, True, h=6.5)
        for x in absaetze:
            text(x)
            pdf.ln(1.5)
    if unterschrift:
        pdf.ln(10)
        pdf.set_draw_color(17, 17, 17)
        pdf.line(22, pdf.get_y(), 22 + 90, pdf.get_y())
        pdf.ln(1.5)
        text(unterschrift, 9.5, farbe=(85, 85, 85))
    return bytes(pdf.output())


def hinweis_pdf(a=None):
    a = a or _main().absender()
    name = (a.get("name") or "").strip()
    return _pdf(HINWEIS_TITEL, f"Informationen nach Art. 13 DSGVO{f' · {name}' if name else ''} · Stand "
                f"{formate.datum(date.today().isoformat())}", hinweis_abschnitte(a), None)


def verzeichnis_pdf(a=None, heute=None):
    a = a or _main().absender()
    heute = heute or date.today()
    wer = f" ({a['name']})" if a.get("name") else ""
    return _pdf(VERZEICHNIS_TITEL, f"nach Art. 30 DSGVO · Stand {formate.datum(heute.isoformat())}",
                verzeichnis_abschnitte(a, heute), f"Ort, Datum, Unterschrift{wer}")


def hinweis_dateiname():
    return f"{HINWEIS_TITEL}.pdf"


# ---------- Schnittstelle ----------

@bp.get("/api/datenschutz")
def uebersicht():
    with db.connect() as con:
        fassungen = [dict(r) for r in con.execute(
            "SELECT id, titel, datum FROM unterlagen WHERE titel LIKE ? AND geloescht_am IS NULL ORDER BY datum DESC, id DESC",
            (f"{VERZEICHNIS_TITEL}%",))]
    a = _main().absender()
    return jsonify({"hinweis": [{"titel": k, "absaetze": v} for k, v in hinweis_abschnitte(a)],
                    "verzeichnis": [{"titel": k, "absaetze": v} for k, v in verzeichnis_abschnitte(a)],
                    "notiz": db.get_settings().get("datenschutz_notiz") or "", "fassungen": fassungen,
                    "anhang": bool(a.get("datenschutz_anhang"))})


@bp.put("/api/datenschutz/notiz")
def notiz_speichern():
    d = request.get_json(silent=True) or {}
    t = str(d.get("notiz") or "").strip() if isinstance(d, dict) else ""
    if len(t) > NOTIZ_MAX:
        return jsonify({"error": f"Höchstens {NOTIZ_MAX} Zeichen"}), 400
    db.save_settings({"datenschutz_notiz": t})
    return jsonify({"notiz": t})


@bp.get("/api/datenschutz/hinweis.pdf")
def hinweis_api():
    return Response(hinweis_pdf(), mimetype="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{hinweis_dateiname()}"'})


@bp.get("/api/datenschutz/verzeichnis.pdf")
def verzeichnis_api():
    name = f"{VERZEICHNIS_TITEL}_{date.today().isoformat()}.pdf"
    return Response(verzeichnis_pdf(), mimetype="application/pdf", headers={"Content-Disposition": f'inline; filename="{name}"'})


@bp.post("/api/datenschutz/verzeichnis/ablegen")
def ablegen():
    """Aktuelle Fassung des Verzeichnisses als PDF in die Unterlagen (Bereich Gewerbe)."""
    import unterlagen
    inhalt = verzeichnis_pdf()
    heute = date.today().isoformat()
    gespeichert = f"{uuid.uuid4().hex}.pdf"
    with open(os.path.join(unterlagen._ordner(), gespeichert), "wb") as out:
        out.write(inhalt)
    titel = f"{VERZEICHNIS_TITEL} (Stand {formate.datum(heute)})"
    try:
        with db.connect() as con:
            uid = con.execute(
                "INSERT INTO unterlagen (titel, bereich, datum, gueltig_bis, notiz, datei, datei_name, groesse)"
                " VALUES (?, 'gewerbe', ?, NULL, ?, ?, ?, ?)",
                (titel, heute, "Erstellt mit DJ Office Studio – bei Änderungen (neuer Mail-Anbieter, Kartendienst …) neu erstellen",
                 gespeichert, f"Verarbeitungsverzeichnis_{heute}.pdf", len(inhalt))).lastrowid
    except Exception:
        os.remove(os.path.join(unterlagen._ordner(), gespeichert))
        raise
    return jsonify({"id": uid, "titel": titel}), 201
