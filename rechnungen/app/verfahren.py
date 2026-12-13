"""Seit 1.23: Verfahrensdokumentation nach den GoBD – beschreibt, wie die Buchführung mit DJ Office Studio abläuft.

Der Text entsteht aus den Einstellungen (welche Eingangswege für Belege, Sicherung, Steuerstatus …) und ist ein Vorschlag:
Wer anders arbeitet, ergänzt das Blatt (Notizfeld) oder schreibt seine eigene. „In Unterlagen ablegen“ speichert die
aktuelle Fassung als PDF unter Unterlagen → Finanzamt & Steuer; frühere Fassungen bleiben dort liegen (die GoBD wollen
nachvollziehen können, wie es zu welcher Zeit lief). Keine Steuerberatung.
"""
import os
import uuid
from datetime import date

from flask import Blueprint, Response, jsonify, request

import db
import formate

bp = Blueprint("verfahren", __name__)
TITEL = "Verfahrensdokumentation"
NOTIZ_MAX = 4000


def _main():
    import main   # zur Laufzeit (main bindet dieses Modul ein)
    return main


def abschnitte(a=None, heute=None):
    """→ [(Überschrift, [Absatz, …]), …] – aus den aktuellen Einstellungen."""
    m = _main()
    a = a or m.absender()
    s = db.get_settings()
    heute = heute or date.today()
    desktop = m.DESKTOP
    name = a.get("name") or "(Name in den Einstellungen eintragen)"
    anschrift = ", ".join(x for x in (a.get("strasse"), a.get("plz_ort")) if x)
    ku = bool(a.get("kleinunternehmer"))
    out = []

    out.append(("1. Allgemeines", [
        f"Unternehmer: {name}{f', {anschrift}' if anschrift else ''}."
        + (f" Steuernummer: {a['steuernummer']}." if a.get("steuernummer") else ""),
        "Tätigkeit: DJ und Veranstaltungsdienstleistungen (Musik und Technik für Feiern, Firmen- und Clubveranstaltungen).",
        "Gewinnermittlung durch Einnahmenüberschussrechnung (§ 4 Abs. 3 EStG). "
        + ("Umsatzsteuer: Kleinunternehmerregelung (§ 19 UStG) – auf Rechnungen wird keine Umsatzsteuer ausgewiesen."
           if ku else f"Umsatzsteuer: Regelbesteuerung, Regelsatz {a.get('ust_satz') or 19} %."),
        "Die Bücher werden allein vom Unternehmer geführt. Für die Steuererklärung "
        + ("wird eine Steuerberatung beauftragt." if (a.get("steuerberater_email") or a.get("datev_berater")) else
           "erstellt der Unternehmer die Unterlagen selbst bzw. gibt sie an die Steuerberatung weiter."),
    ]))

    out.append(("2. Eingesetzte Software und Datenhaltung", [
        f"DJ Office Studio, Version {m.APP_VERSION} – "
        + ("als Programm auf dem eigenen Computer (Windows/macOS)." if desktop
           else "als App in Home Assistant auf einem eigenen Server im Haus."),
        "Alle Daten (Rechnungen, Angebote, Kunden, Ausgaben, Fahrten) liegen in einer SQLite-Datenbank im Datenordner der App; "
        "Belege und Unterlagen als Dateien daneben. Die App läuft lokal, Daten werden nicht bei einem fremden Anbieter gespeichert"
        + (", ausgenommen der Versand per E-Mail über das eigene Postfach" if a.get("smtp_server") else "") + ".",
        ("Zugriff: über die Anmeldung von Home Assistant (Benutzerkonto)." if not desktop
         else "Zugriff: über das Benutzerkonto des Computers; die App nimmt nur Verbindungen vom selben Computer an."),
    ]))

    nummer = []
    if a.get("nummer_praefix") or a.get("nummer_jahr"):
        nummer.append("Rechnungsnummern haben das Format " + (f"„{a['nummer_praefix']}“ + " if a.get("nummer_praefix") else "")
                      + ("Jahr + " if a.get("nummer_jahr") else "") + "laufende Nummer"
                      + (", die jedes Jahr wieder bei 1 beginnt." if a.get("nummer_jaehrlich") else "."))
    out.append(("3. Ausgangsrechnungen", [
        "Angebote, Verträge und Rechnungen werden in der App erstellt. Rechnungsnummern vergibt die App fortlaufend und "
        "eindeutig; eine Nummer kann nicht doppelt vergeben werden." + (" " + nummer[0] if nummer else ""),
        "Sobald eine Rechnung verschickt oder bezahlt ist, wird sie festgeschrieben und kann nicht mehr geändert werden – "
        "Korrekturen erfolgen über eine Stornorechnung und eine neue Rechnung. Jede Änderung an einer Rechnung (angelegt, "
        "geändert, verschickt, gemahnt, bezahlt, storniert) protokolliert die App im Änderungsverlauf.",
        "Rechnungen gehen als PDF per E-Mail, WhatsApp oder ausgedruckt an den Kunden"
        + (f"; zusätzlich legt die App jedes PDF im Ordner „{a['pdf_ordner']}“ ab." if a.get("pdf_ordner") else ".")
        + " Zahlungseingänge (auch Teil- und Barzahlungen mit Quittung) werden mit Datum an der Rechnung vermerkt.",
    ]))

    wege = ["Hochladen in der App (PDF, Foto vom Handy, E-Mail-Datei)"]
    if a.get("postfach_an") and a.get("imap_server"):
        wege.append("automatisches Abholen aus dem E-Mail-Postfach nach festgelegten Regeln")
    if a.get("belege_ordner"):
        wege.append(f"Einlesen aus dem Ordner „{a['belege_ordner']}“")
    if a.get("paperless_url"):
        wege.append("Abholen aus dem Dokumentenarchiv Paperless-ngx")
    out.append(("4. Eingangsbelege (Ausgaben)", [
        "Belege kommen auf diesen Wegen in die App: " + "; ".join(wege) + ". Elektronische Rechnungen (XRechnung, ZUGFeRD) "
        "werden im Originalformat gespeichert und lesbar angezeigt.",
        "Jeder neue Beleg steht zunächst unter „Neu – bitte prüfen“. Erst nach Sichtprüfung (Lieferant, Datum, Betrag, "
        "Kategorie) wird er übernommen und zählt in der EÜR. Doppelte Belege erkennt die App an der Prüfsumme der Datei.",
        "Seit Version 1.23 protokolliert die App jede Änderung an einer Ausgabe (Betrag, Datum, Kategorie, Beleg, Papierkorb) "
        "mit Zeitpunkt im Änderungsverlauf. Gelöschte Ausgaben liegen zuerst im Papierkorb; auch das endgültige Löschen wird "
        "protokolliert.",
        "Bewirtungen werden mit Anlass und bewirteten Personen erfasst (70 % abziehbar), Geschenke an Geschäftspartner mit "
        "Empfänger (Grenze 50 € je Empfänger und Jahr). Ausgaben ohne Beleg brauchen eine Notiz mit dem Grund.",
    ]))

    out.append(("5. Ersetzendes Scannen von Papierbelegen", [
        "Papierbelege werden zeitnah nach Erhalt mit dem Smartphone oder einem Scanner vollständig und lesbar erfasst "
        "(farbig, alle Seiten, auch die Rückseite, wenn sie beschrieben ist) und in die App übernommen.",
        "Beim Übernehmen prüft der Unternehmer, dass die Datei lesbar ist und mit dem Papier übereinstimmt (Betrag, Datum, "
        "Aussteller). Danach wird der Papierbeleg nicht mehr benötigt und vernichtet. Die Datei wird unverändert gespeichert; "
        "Änderungen an den Angaben stehen im Änderungsverlauf.",
        "Ausgenommen sind Unterlagen, die im Original aufbewahrt werden müssen (z. B. Zollbelege) sowie Belege, bei denen "
        "der Scan nicht einwandfrei lesbar ist – diese bleiben in Papier im Ordner des Jahres.",
    ]))

    sicherung = ["Die App prüft jede Sicherung gleich nach dem Anlegen darauf, ob sie sich wieder einspielen lässt, und prüft "
                 "einmal pro Woche und nach jedem Update ihre Daten (fehlende Belege, Beträge, Datenbank)."]
    if desktop:
        sicherung.insert(0, "Die App legt täglich eine Sicherung im Datenordner an"
                         + (f" und kopiert sie verschlüsselt in den Ordner „{a['sicherung_kopie_ordner']}“"
                            if a.get("sicherung_kopie_ordner") else "") + ".")
    else:
        sicherung.insert(0, "Die Daten der App sind Teil der Sicherungen von Home Assistant; zusätzlich lädt der Unternehmer "
                         f"regelmäßig (Erinnerung alle {a.get('sicherung_erinnerung_tage') or 30} Tage) eine Sicherung herunter.")
    if s.get("_sicherung_pub"):
        sicherung.append("Sicherungen werden mit einem Sicherungs-Passwort verschlüsselt.")
    out.append(("6. Datensicherung", sicherung))

    out.append(("7. Aufbewahrung und Jahresabschluss", [
        "Rechnungen und Belege werden 8 Jahre, Aufzeichnungen, EÜR und Jahresabschluss 10 Jahre aufbewahrt (§ 147 AO); die "
        "Frist beginnt mit dem Ende des Kalenderjahres. Die App zeigt unter „Aufbewahrungsfristen“, was wann gelöscht werden darf.",
        "Nach Abgabe der Steuererklärung wird das Jahr in der App abgeschlossen: Rechnungen und Ausgaben des Jahres sind dann "
        "gesperrt, ein Paket mit allen Unterlagen und einer Prüfsumme wird abgelegt.",
        "Für eine Betriebsprüfung erzeugt die App einen Export nach dem Beschreibungsstandard für die Datenträgerüberlassung "
        "(index.xml, Tabellen als CSV, Rechnungen und Belege).",
        "Seit Version 1.25 führt die App ein Buchungsprotokoll: Jede Änderung an Rechnungen, Zahlungen, Mahnungen, Ausgaben, "
        "sonstigen Einnahmen, Fahrten, Anschaffungen und Barzahlungen erhält einen Eintrag mit Zeitpunkt und der Prüfsumme "
        "(SHA-256) des Datensatzes. Jeder Eintrag enthält die Prüfsumme des vorigen (Prüfsummenkette); die Datenbank lässt "
        "Einträge weder ändern noch löschen. Beim Start und bei jeder Prüfung rechnet die App die Kette nach und meldet "
        "Änderungen, die außerhalb der App vorgenommen wurden. Der Stand der Kette (Nummer und Prüfsumme) steht im "
        "Jahresabschluss und im Export für die Betriebsprüfung.",
    ]))
    notiz = (s.get("verfahren_notiz") or "").strip()
    if notiz:
        out.append(("8. Ergänzungen des Unternehmers", [x for x in notiz.split("\n\n") if x.strip()]))
    out.append(("Stand", [f"Diese Fassung beschreibt den Ablauf ab dem {formate.datum(heute.isoformat())}. Ändert sich etwas am "
                          "Ablauf (anderes Programm, neue Eingangswege, Steuerberatung), wird eine neue Fassung erstellt; "
                          "frühere Fassungen bleiben aufbewahrt."]))
    return out


def pdf_bauen(a=None, heute=None):
    from fpdf import FPDF

    from pdf import _find_fonts
    a = a or _main().absender()
    heute = heute or date.today()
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

    text(TITEL, 18, True, h=9)
    text(f"nach den GoBD · {a.get('name') or ''} · Stand {formate.datum(heute.isoformat())}".replace(" ·  · ", " · "), 9.5,
         farbe=(85, 85, 85))
    pdf.ln(4)
    for kopf, absaetze in abschnitte(a, heute):
        pdf.ln(2)
        text(kopf, 12, True, h=6.5)
        for x in absaetze:
            text(x)
            pdf.ln(1.5)
    pdf.ln(10)
    pdf.set_draw_color(17, 17, 17)
    pdf.line(22, pdf.get_y(), 22 + 90, pdf.get_y())
    pdf.ln(1.5)
    wer = f" ({a['name']})" if a.get("name") else ""
    text(f"Ort, Datum, Unterschrift{wer}", 9.5, farbe=(85, 85, 85))
    return bytes(pdf.output())


@bp.get("/api/verfahrensdoku")
def uebersicht():
    """Vorschau (Abschnitte), Notiz und bisher abgelegte Fassungen (Unterlagen)."""
    with db.connect() as con:
        fassungen = [dict(r) for r in con.execute(
            "SELECT id, titel, datum FROM unterlagen WHERE titel LIKE ? AND geloescht_am IS NULL ORDER BY datum DESC, id DESC",
            (f"{TITEL}%",))]
    return jsonify({"abschnitte": [{"titel": k, "absaetze": v} for k, v in abschnitte()],
                    "notiz": db.get_settings().get("verfahren_notiz") or "", "fassungen": fassungen})


@bp.put("/api/verfahrensdoku/notiz")
def notiz_speichern():
    d = request.get_json(silent=True) or {}
    t = str(d.get("notiz") or "").strip() if isinstance(d, dict) else ""
    if len(t) > NOTIZ_MAX:
        return jsonify({"error": f"Höchstens {NOTIZ_MAX} Zeichen"}), 400
    db.save_settings({"verfahren_notiz": t})
    return jsonify({"notiz": t})


@bp.get("/api/verfahrensdoku.pdf")
def pdf_api():
    name = f"{TITEL}_{date.today().isoformat()}.pdf"
    return Response(pdf_bauen(), mimetype="application/pdf", headers={"Content-Disposition": f'inline; filename="{name}"'})


@bp.post("/api/verfahrensdoku/ablegen")
def ablegen():
    """Aktuelle Fassung als PDF in die Unterlagen (Finanzamt & Steuer)."""
    import unterlagen
    inhalt = pdf_bauen()
    heute = date.today().isoformat()
    gespeichert = f"{uuid.uuid4().hex}.pdf"
    with open(os.path.join(unterlagen._ordner(), gespeichert), "wb") as out:
        out.write(inhalt)
    try:
        with db.connect() as con:
            uid = con.execute(
                "INSERT INTO unterlagen (titel, bereich, datum, gueltig_bis, notiz, datei, datei_name, groesse)"
                " VALUES (?, 'finanzamt', ?, NULL, ?, ?, ?, ?)",
                (f"{TITEL} (Stand {formate.datum(heute)})", heute, "Erstellt mit DJ Office Studio – bei Änderungen am Ablauf neu erstellen",
                 gespeichert, f"{TITEL}_{heute}.pdf", len(inhalt))).lastrowid
    except Exception:
        os.remove(os.path.join(unterlagen._ordner(), gespeichert))
        raise
    return jsonify({"id": uid, "titel": f"{TITEL} (Stand {formate.datum(heute)})"}), 201
