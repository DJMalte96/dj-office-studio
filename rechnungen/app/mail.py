"""E-Mail-Versand über das eigene Postfach (SMTP) – funktioniert mit jedem Anbieter oder eigenem Server."""
import re
import smtplib
import socket
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

SICHERHEIT = ("starttls", "ssl", "keine")

# Standard-Textvorlagen. Platzhalter in {geschweiften Klammern}; eine Zeile, deren Platzhalter leer bleiben,
# entfällt automatisch (z. B. „bis zum {faellig}“ bei Rechnungen ohne Zahlungsfrist).
VORLAGEN = {
    "mail_betreff_rechnung": "Rechnung {nummer} vom {datum}",
    "mail_text_rechnung": (
        "Hallo {kunde},\n\n"
        "vielen Dank für Ihren Auftrag! Im Anhang finden Sie die Rechnung {nummer} über {betrag}.\n"
        "Bitte überweisen Sie den Betrag bis zum {faellig}.\n\n"
        "Viele Grüße\n{absender}\n{telefon}"),
    "mail_betreff_angebot": "Ihr Angebot {nummer}",
    "mail_text_angebot": (
        "Hallo {kunde},\n\n"
        "vielen Dank für Ihre Anfrage! Im Anhang finden Sie mein Angebot {nummer} über {betrag}.\n"
        "Das Angebot gilt bis zum {gueltig_bis}.\n\n"
        "Bei Fragen melden Sie sich gerne jederzeit.\n\n"
        "Viele Grüße\n{absender}\n{telefon}"),
    "mail_betreff_mahnung": "{stufe} zur Rechnung {nummer}",
    "mail_text_mahnung": (
        "Hallo {kunde},\n\n"
        "sicher ist es nur untergegangen: Die Rechnung {nummer} vom {datum} über {betrag} ist noch offen. "
        "Im Anhang finden Sie die {stufe} und die Rechnung.\n"
        "Bitte überweisen Sie den Betrag bis zum {frist}.\n\n"
        "Sollte sich Ihre Zahlung mit dieser E-Mail überschnitten haben, betrachten Sie sie bitte als gegenstandslos.\n\n"
        "Viele Grüße\n{absender}\n{telefon}"),
    "mail_betreff_vertrag": "Ihr DJ-Vertrag für den {leistungsdatum}",
    "mail_text_vertrag": (
        "Hallo {kunde},\n\n"
        "wie besprochen erhalten Sie im Anhang den Vertrag für den {leistungsdatum}. "
        "Bitte unterschreiben Sie ihn und senden ihn mir zurück – gern als Scan oder Foto. "
        "Eine kurze Bestätigung per E-Mail genügt mir ebenfalls.\n\n"
        "Bei Fragen melden Sie sich gerne jederzeit.\n\n"
        "Viele Grüße\n{absender}\n{telefon}"),
    "mail_betreff_nachfrage": "Kurze Nachfrage zu meinem Angebot {nummer}",
    "mail_text_nachfrage": (
        "Hallo {kunde},\n\n"
        "vor ein paar Tagen habe ich Ihnen mein Angebot {nummer} über {betrag} für den {leistungsdatum} geschickt. "
        "Haben Sie schon entschieden, oder sind noch Fragen offen?\n\n"
        "Gern halte ich Ihnen den Termin bis zum {gueltig_bis} frei.\n\n"
        "Viele Grüße\n{absender}\n{telefon}"),
}

# Seit 1.17: englische Texte für Belege auf Englisch (nicht einstellbar)
VORLAGEN_EN = {
    "mail_betreff_rechnung": "Invoice {nummer} dated {datum}",
    "mail_text_rechnung": (
        "Hello {kunde},\n\n"
        "thank you for your business! Please find attached invoice {nummer} for {betrag}.\n"
        "Please transfer the amount by {faellig}.\n\n"
        "Kind regards\n{absender}\n{telefon}"),
    "mail_betreff_angebot": "Your quotation {nummer}",
    "mail_text_angebot": (
        "Hello {kunde},\n\n"
        "thank you for your enquiry! Please find attached my quotation {nummer} for {betrag}.\n"
        "The quotation is valid until {gueltig_bis}.\n\n"
        "If you have any questions, please do not hesitate to contact me.\n\n"
        "Kind regards\n{absender}\n{telefon}"),
    "mail_betreff_mahnung": "{stufe} for invoice {nummer}",
    "mail_text_mahnung": (
        "Hello {kunde},\n\n"
        "this has probably just slipped through: invoice {nummer} dated {datum} for {betrag} is still outstanding. "
        "Please find attached the {stufe_klein} and the invoice.\n"
        "Please transfer the amount by {frist}.\n\n"
        "If your payment has crossed with this e-mail, please disregard it.\n\n"
        "Kind regards\n{absender}\n{telefon}"),
    "mail_betreff_nachfrage": "Quick follow-up on my quotation {nummer}",
    "mail_text_nachfrage": (
        "Hello {kunde},\n\n"
        "a few days ago I sent you my quotation {nummer} for {betrag} for {leistungsdatum}. "
        "Have you already made a decision, or do you have any questions?\n\n"
        "I am happy to keep the date free for you until {gueltig_bis}.\n\n"
        "Kind regards\n{absender}\n{telefon}"),
}
STORNO_BETREFF_EN = "Cancellation invoice {nummer} for invoice {storno_nummer}"
STORNO_TEXT_EN = ("Hello {kunde},\n\n"
                  "please find attached cancellation invoice {nummer} for invoice {storno_nummer} dated {storno_datum}. "
                  "Invoice {storno_nummer} is hereby cancelled; any amount already paid will be refunded.\n\n"
                  "Kind regards\n{absender}\n{telefon}")

# Stornorechnung (nicht einstellbar – kommt selten vor)
STORNO_BETREFF = "Stornorechnung {nummer} zur Rechnung {storno_nummer}"
STORNO_TEXT = ("Hallo {kunde},\n\n"
               "im Anhang finden Sie die Stornorechnung {nummer} zur Rechnung {storno_nummer} vom {storno_datum}. "
               "Die Rechnung {storno_nummer} ist damit aufgehoben; ein bereits gezahlter Betrag wird erstattet.\n\n"
               "Viele Grüße\n{absender}\n{telefon}")

# Seit 1.20: kurze Texte für WhatsApp – ohne Betreff, ohne „Sie/du“, mit Vornamen. Das PDF hängt man selbst an
# (WhatsApp lässt das Anhängen von außen nicht zu); einstellbar wie die Mailtexte.
WA_VORLAGEN = {
    "wa_text_rechnung": (
        "Hallo {vorname}, hier kommt die Rechnung {nummer} über {betrag} 🎶\n"
        "Zahlbar bis zum {faellig}.\n"
        "Vielen Dank und viele Grüße\n{absender}"),
    "wa_text_angebot": (
        "Hallo {vorname}, hier kommt mein Angebot {nummer} über {betrag}.\n"
        "Es gilt bis zum {gueltig_bis}.\n"
        "Bei Fragen einfach melden!\n"
        "Viele Grüße\n{absender}"),
    "wa_text_mahnung": (
        "Hallo {vorname}, kurze Erinnerung: Die Rechnung {nummer} vom {datum} über {betrag} ist noch offen.\n"
        "Bitte bis zum {frist} überweisen – falls schon erledigt, einfach ignorieren 🙂\n"
        "Viele Grüße\n{absender}"),
    "wa_text_vertrag": (
        "Hallo {vorname}, hier kommt der Vertrag für den {leistungsdatum}.\n"
        "Bitte unterschreiben und zurückschicken – ein Foto genügt.\n"
        "Viele Grüße\n{absender}"),
    "wa_text_nachfrage": (
        "Hallo {vorname}, kurze Nachfrage zu meinem Angebot {nummer} für den {leistungsdatum}: "
        "Gibt es schon eine Entscheidung oder noch Fragen?\n"
        "Den Termin halte ich bis zum {gueltig_bis} frei.\n"
        "Viele Grüße\n{absender}"),
}
WA_VORLAGEN_EN = {
    "wa_text_rechnung": "Hi {vorname}, here is invoice {nummer} for {betrag} 🎶\nPayable by {faellig}.\nThanks a lot and best regards\n{absender}",
    "wa_text_angebot": "Hi {vorname}, here is my quotation {nummer} for {betrag}.\nIt is valid until {gueltig_bis}.\nJust let me know if you have any questions!\nBest regards\n{absender}",
    "wa_text_mahnung": ("Hi {vorname}, a quick reminder: invoice {nummer} dated {datum} for {betrag} is still open.\n"
                        "Please transfer by {frist} – if you already have, just ignore this 🙂\nBest regards\n{absender}"),
    "wa_text_nachfrage": ("Hi {vorname}, a quick follow-up on my quotation {nummer} for {leistungsdatum}: "
                          "have you decided yet, or do you have any questions?\nI am keeping the date free until {gueltig_bis}.\nBest regards\n{absender}"),
}
WA_STORNO = "Hallo {vorname}, hier kommt die Stornorechnung {nummer} zur Rechnung {storno_nummer}.\nViele Grüße\n{absender}"
WA_STORNO_EN = "Hi {vorname}, here is cancellation invoice {nummer} for invoice {storno_nummer}.\nBest regards\n{absender}"


def vorname(name):
    """„Anna Beispiel“ → „Anna“; Firmen, Paare und Einzelwörter bleiben ganz („Anna & Ben“, „Musik GmbH“)."""
    name = (name or "").strip()
    paar = re.fullmatch(r"(\w[\w-]*)\s*(&|\+|und|and)\s*(\w[\w-]*)\s+\w[\w-]*", name)   # „Anna & Ben Muster“ → „Anna & Ben“
    if paar:
        return f"{paar.group(1)} {paar.group(2)} {paar.group(3)}"
    teile = name.split()
    if len(teile) == 2 and not re.search(r"[&+/]|\b(und|and|gmbh|ug|ag|kg|e\.?\s?v\.?|ohg|gbr|mbh|hotel|gasthof|restaurant)\b",
                                          name, re.I):
        return teile[0]
    return name


def wa_nummer(text, land="49"):
    """Telefonnummer → Ziffern im internationalen Format ohne „+“ (für wa.me). „0170 1234567“ → „491701234567“.
    Leer, wenn es keine plausible Nummer ist."""
    t = re.sub(r"[\s/().-]", "", text or "")
    if not t:
        return ""
    if t.startswith("+"):
        t = t[1:]
    elif t.startswith("00"):
        t = t[2:]
    elif t.startswith("0"):
        t = land + t[1:]
    if t.startswith(land + "0"):          # „+49 (0) 170 …“
        t = land + t[len(land) + 1:]
    return t if re.fullmatch(r"[1-9]\d{7,14}", t) else ""


_PLATZHALTER = re.compile(r"\{(\w+)\}")
_ADRESSE = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$")


def fuellen(vorlage, werte):
    """Platzhalter ersetzen. Zeilen, in denen ein Platzhalter leer bleibt, werden weggelassen;
    unbekannte Platzhalter bleiben stehen, damit Tippfehler auffallen."""
    zeilen = []
    for zeile in (vorlage or "").split("\n"):
        namen = _PLATZHALTER.findall(zeile)
        if any(n in werte and not werte[n] for n in namen):
            continue
        zeilen.append(_PLATZHALTER.sub(lambda m: str(werte.get(m.group(1), m.group(0))), zeile))
    text = "\n".join(zeilen)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def adressen(text):
    """„a@x.de, b@y.de“ → Liste; ValueError bei ungültigen Adressen."""
    liste = [a.strip() for a in re.split(r"[,;\s]+", text or "") if a.strip()]
    falsch = [a for a in liste if not _ADRESSE.match(a)]
    if falsch:
        raise ValueError(f"Ungültige E-Mail-Adresse: {', '.join(falsch)}")
    if not liste:
        raise ValueError("Bitte eine Empfänger-Adresse angeben.")
    return liste


def konfiguriert(cfg):
    return bool(cfg.get("smtp_server") and cfg.get("absender_email"))


def senden(cfg, an, betreff, text, anhaenge=(), kopie_an=None, ssl_kontext=None):
    """E-Mail mit PDF-Anhängen über SMTP versenden. cfg = Einstellungen der App.
    anhaenge: [(dateiname, bytes)]. Wirft ValueError mit verständlicher Meldung."""
    if not konfiguriert(cfg):
        raise ValueError("Der E-Mail-Versand ist noch nicht eingerichtet (⚙ Einstellungen → E-Mail-Versand).")
    absender = cfg["absender_email"].strip()
    msg = EmailMessage()
    msg["From"] = formataddr((cfg.get("name") or "", absender))
    msg["To"] = ", ".join(an)
    if cfg.get("mail_antwort_an"):
        msg["Reply-To"] = cfg["mail_antwort_an"].strip()
    msg["Subject"] = betreff
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=absender.rsplit("@", 1)[-1])
    msg.set_content(text)
    for name, daten in anhaenge:   # seit 1.19 auch ZIP und CSV (Export an den Steuerberater)
        endung = name.rsplit(".", 1)[-1].lower()
        subtype = {"pdf": "pdf", "zip": "zip", "csv": "octet-stream", "xml": "xml"}.get(endung, "octet-stream")
        msg.add_attachment(daten, maintype="application", subtype=subtype, filename=name)
    empfaenger = list(an) + ([kopie_an] if kopie_an and kopie_an not in an else [])

    server, port = cfg["smtp_server"].strip(), int(cfg.get("smtp_port") or 587)
    sicherheit = cfg.get("smtp_sicherheit") or "starttls"
    kontext = ssl_kontext or ssl.create_default_context()
    try:
        if sicherheit == "ssl":
            verbindung = smtplib.SMTP_SSL(server, port, context=kontext, timeout=30)
        else:
            verbindung = smtplib.SMTP(server, port, timeout=30)
        with verbindung as s:
            s.ehlo()
            if sicherheit == "starttls":
                s.starttls(context=kontext)
                s.ehlo()
            if cfg.get("smtp_passwort"):
                s.login(cfg.get("smtp_benutzer") or absender, cfg["smtp_passwort"])
            s.send_message(msg, from_addr=absender, to_addrs=empfaenger)
    except smtplib.SMTPAuthenticationError as e:
        raise ValueError("Anmeldung beim Mailserver fehlgeschlagen – Benutzername und Passwort prüfen. "
                         "Viele Anbieter verlangen dafür ein eigenes App-Passwort oder müssen den Versand über "
                         f"externe Programme (SMTP) erst im Postfach freischalten. ({_kurz(e)})") from e
    except smtplib.SMTPRecipientsRefused as e:
        raise ValueError(f"Der Mailserver hat den Empfänger abgelehnt: {', '.join(e.recipients)}") from e
    except smtplib.SMTPSenderRefused as e:
        raise ValueError(f"Der Mailserver akzeptiert die Absenderadresse {absender} nicht – sie muss zum "
                         f"Postfach gehören. ({_kurz(e)})") from e
    except smtplib.SMTPNotSupportedError as e:
        raise ValueError("Der Server unterstützt die gewählte Verschlüsselung oder Anmeldung nicht – "
                         "Port und Verschlüsselung prüfen (587 = STARTTLS, 465 = SSL/TLS).") from e
    except ssl.SSLError as e:
        raise ValueError("Verschlüsselte Verbindung fehlgeschlagen – passt die Verschlüsselung zum Port? "
                         f"(üblich: 587 = STARTTLS, 465 = SSL/TLS) ({_kurz(e)})") from e
    except socket.gaierror as e:
        raise ValueError(f"Mailserver „{server}“ wurde nicht gefunden – Adresse prüfen (oder keine Internetverbindung).") from e
    except smtplib.SMTPException as e:
        raise ValueError(f"Der Mailserver hat den Versand abgelehnt: {_kurz(e)}") from e
    except (socket.timeout, TimeoutError, ConnectionError, OSError) as e:
        raise ValueError(f"Keine Verbindung zu {server}:{port} – Server, Port und Verschlüsselung prüfen. ({_kurz(e)})") from e


def _kurz(e):
    if isinstance(e, smtplib.SMTPResponseException):
        t = e.smtp_error.decode(errors="replace") if isinstance(e.smtp_error, bytes) else str(e.smtp_error)
        return f"{e.smtp_code} {t}"[:200]
    return str(e)[:200] or type(e).__name__
