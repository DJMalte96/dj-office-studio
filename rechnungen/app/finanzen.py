"""Finanzen: Ausgaben mit Belegen (Stufe 1 von Version 1.1).

Belege (PDF, E-Rechnungen, Fotos, Kauf-Mails) werden unverändert im Datenordner unter belege/<Jahr>/ abgelegt;
die Datenbank speichert Pfad, Prüfsumme und die bestätigten Werte. Neu hochgeladene Belege haben den
Status „neu“, bis sie in der App geprüft und übernommen wurden. Die Tabellen stehen in db.SCHEMA.
"""
import json
import math
import os
import re
import threading
import sqlite3
from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, Response, abort, jsonify, request

import beleginhalt
import belege
import dateilesen
import db
import formate
import lernen
import erechnung
import pdflesen
import texterkennung
import waehrung

bp = Blueprint("finanzen", __name__)

# Schlüssel → (Anzeige, Zuordnung zur Anlage EÜR). Die genauen Zeilen der Anlage EÜR werden je Steuerjahr geprüft.
KATEGORIEN = {
    "technik": ("Technik (Kleingeräte, Verbrauch)", "Geringwertige Wirtschaftsgüter / laufende Betriebsausgaben"),
    "anschaffung": ("Anschaffung über 800 €", "Absetzung für Abnutzung (AfA)"),
    "miete": ("Miete Technik", "Miete / Leasing beweglicher Wirtschaftsgüter"),
    "musik": ("Musik & Lizenzen", "Übrige Betriebsausgaben (Lizenzen, Musik)"),
    "fahrzeug": ("Fahrzeug", "Kfz-Kosten (nur Betriebsfahrzeug)"),
    "reise": ("Reisekosten", "Reisekosten (Parken, Maut, Übernachtung)"),
    "telefon": ("Telefon & Internet", "Telekommunikation"),
    "werbung": ("Werbung", "Werbekosten"),
    "versicherung": ("Versicherungen & Beiträge", "Versicherungen und Beiträge"),
    "fortbildung": ("Fortbildung", "Fortbildungskosten"),
    "buero": ("Bürobedarf & Gebühren", "Bürobedarf, Porto, Kontoführung"),
    "bewirtung": ("Bewirtung (Geschäftsessen)", "Bewirtungsaufwendungen – 70 % abziehbar"),         # seit 1.23
    "geschenke": ("Geschenke an Geschäftspartner", "Geschenke – bis 50 € je Empfänger und Jahr abziehbar"),
    "ust": ("Umsatzsteuer an das Finanzamt", "Gezahlte Umsatzsteuer (nur ohne Kleinunternehmerregelung)"),
    "sonstiges": ("Sonstiges", "Übrige Betriebsausgaben"),
}

FELDER = ("belegdatum", "bezahlt_am", "lieferant", "beschreibung", "kategorie", "betrag", "ust_satz", "privatanteil",
          "notiz", "rechnung_id", "waehrung", "betrag_original", "kurs", "kurs_datum",   # Fremdwährung seit 1.18
          "beleg_erwartet", "garantie_bis",                                            # seit 1.19: Beleg kommt noch, Garantie
          "bewirtung_anlass", "bewirtung_personen", "geschenk_empfaenger")             # seit 1.23

BEWIRTUNG_ABZIEHBAR = 0.7          # § 4 Abs. 5 Nr. 2 EStG
GESCHENK_GRENZE = 50.0             # § 4 Abs. 5 Nr. 1 EStG – je Empfänger und Jahr


PAPIERKORB = "papierkorb"       # Status: zählt nirgends mit, ist aber wiederherstellbar
LIEGT_IM_PAPIERKORB = "Diese Ausgabe liegt im Papierkorb – bitte dort zuerst wiederherstellen"
UNSICHER = "Keine Summenzeile gefunden – vorgeschlagen ist der höchste Betrag, bitte genau prüfen"


def _belege_ordner():
    return os.path.join(db.DATA_DIR, "belege")


def _beleg_pfad(a):
    """Pfad der Belegdatei – nur innerhalb von belege/, sonst None. beleg_datei kann aus einer eingespielten
    Sicherung stammen und ist deshalb nicht vertrauenswürdig."""
    try:
        pfad = os.path.realpath(os.path.join(db.DATA_DIR, a["beleg_datei"] or ""))
        if pfad.startswith(os.path.realpath(_belege_ordner()) + os.sep) and os.path.isfile(pfad):
            return pfad
    except (ValueError, OSError):
        pass
    return None


# Jahr einer Ausgabe in der EÜR: Bezahlt-Datum, außer sie ist nach der 10-Tage-Regel einem anderen Jahr zugeordnet (seit 1.8)
AUS_JAHR = "COALESCE(euer_jahr, substr(COALESCE(bezahlt_am, belegdatum), 1, 4))"


def _zeile(r):
    d = dict(r)
    d["erkannt"] = json.loads(d.pop("erkannt_json") or "{}")
    d.pop("beleg_text", None)                  # nur für die Suche – zu groß für jede Liste
    d["kategorie_name"] = KATEGORIEN.get(d["kategorie"], (d["kategorie"],))[0]
    d["jahr"] = d.get("euer_jahr") or (d.get("bezahlt_am") or d.get("belegdatum") or "")[:4]
    return d


def liste(jahr=None):
    """Alle neuen (ungeprüften) Ausgaben + die übernommenen des Jahres (nach Bezahlt-Datum)."""
    with db.connect() as con:
        if jahr:
            rows = con.execute(f"SELECT * FROM ausgaben WHERE (status = 'neu' OR {AUS_JAHR} = ?)"
                               " AND status != 'papierkorb'"
                               " ORDER BY status = 'ok', COALESCE(bezahlt_am, belegdatum) DESC, id DESC", (str(jahr),))
        else:
            rows = con.execute("SELECT * FROM ausgaben WHERE status != 'papierkorb' ORDER BY status = 'ok', COALESCE(bezahlt_am, belegdatum) DESC, id DESC")
        return [_zeile(r) for r in rows]


def holen(aid):
    with db.connect() as con:
        r = con.execute("SELECT * FROM ausgaben WHERE id = ?", (aid,)).fetchone()
        return _zeile(r) if r else None


def _kategorie_fuer(lieferant, ohne_id=None, sonstiges=True):
    """Zuletzt verwendete Kategorie beim selben Lieferanten (lernt mit).
    sonstiges=False: „Sonstiges“ nicht als gelernt zählen (beim Neu-Auslesen war das meist nur der alte Ersatzwert)."""
    if not lieferant:
        return None
    with db.connect() as con:
        r = con.execute("SELECT kategorie FROM ausgaben WHERE status = 'ok' AND lieferant = ? COLLATE NOCASE AND id IS NOT ?"
                        + ("" if sonstiges else " AND kategorie != 'sonstiges'") + " ORDER BY id DESC LIMIT 1",
                        (lieferant, ohne_id)).fetchone()
        return r["kategorie"] if r else None


def _gemischter_laden(lieferant, ohne_id=None):
    """Kauft man dort Verschiedenes? Marktplatz oder schon mit mehreren Kategorien übernommen."""
    if any(m in (lieferant or "").casefold() for m in beleginhalt.MARKTPLATZ):
        return True
    if not lieferant:
        return False
    with db.connect() as con:
        return con.execute("SELECT COUNT(DISTINCT kategorie) FROM ausgaben WHERE status = 'ok' AND lieferant = ? COLLATE NOCASE"
                           " AND kategorie NOT IN ('sonstiges', 'anschaffung') AND id IS NOT ?", (lieferant, ohne_id)).fetchone()[0] > 1


def _kategorie_waehlen(lieferant, vorschlag, ohne_id=None, sonstiges=True, texte=()):
    """Seit 1.19.3: gelernte Kategorie (zuletzt beim selben Lieferanten) gegen den Vorschlag aus dem Beleg.
    Gelernt gewinnt – außer bei Marktplätzen (dort zählt, was gekauft wurde) und bei Technik ↔ Anschaffung (Preis).
    Seit 1.19.5 zählen auch gelernte Wörter aus Artikeln und Beschreibung – vor allem in Läden mit gemischtem Sortiment."""
    gelernt = _kategorie_fuer(lieferant, ohne_id, sonstiges)
    wort_k = lernen.kategorie_aus_woertern(texte)[0] if texte else None
    if wort_k and vorschlag != "anschaffung" and (not gelernt or _gemischter_laden(lieferant, ohne_id)):
        return wort_k
    if not vorschlag:
        return gelernt
    if not gelernt or any(m in (lieferant or "").casefold() for m in beleginhalt.MARKTPLATZ):
        return vorschlag
    if {gelernt, vorschlag} == {"technik", "anschaffung"}:
        return vorschlag
    return gelernt


def _bekannter_lieferant(name, ohne_id=None):
    """Seit 1.19.3: Schreibweise, die schon in den Ausgaben steht („KLANGWERK GMBH“ → „Klangwerk“) – die häufigste."""
    if not name:
        return name
    gelernt = lernen.lieferant(name)      # seit 1.19.5: so hast du ihn beim letzten Mal geschrieben
    if gelernt:
        return gelernt
    with db.connect() as con:
        for (n,) in con.execute("SELECT lieferant FROM ausgaben WHERE lieferant != '' AND status != 'papierkorb' AND id IS NOT ?"
                                " GROUP BY lieferant ORDER BY COUNT(*) DESC, MAX(id) DESC LIMIT 2000", (ohne_id,)):
            if n == name or beleginhalt.gleicher_name(n, name):
                return n
    return name


def _doppelt(pruefsumme, message_id):
    with db.connect() as con:
        r = con.execute("SELECT id FROM ausgaben WHERE beleg_pruefsumme = ? OR (? IS NOT NULL AND mail_message_id = ?)"
                        " ORDER BY status = 'papierkorb', id LIMIT 1",   # lebende Ausgabe vor gelöschter
                        (pruefsumme, message_id, message_id)).fetchone()
        return r["id"] if r else None


def _endgueltig_geloescht(pruefsumme):
    with db.connect() as con:
        return bool(con.execute("SELECT 1 FROM ausgaben_geloescht WHERE pruefsumme = ?", (pruefsumme,)).fetchone())


def _im_papierkorb(aid):
    a = holen(aid) if aid else None
    return bool(a) and a["status"] == PAPIERKORB


def _dateiname(name):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name or "Beleg").strip(" .") or "Beleg"
    return name[-100:]


EIGENER_NAME = ("An der Stelle des Lieferanten stand dein eigener Name oder deine Anschrift – bitte den Händler eintragen. "
                "Ist es eine Rechnung von dir, gehört sie nicht in die Ausgaben: bitte verwerfen.")


EIGENE_ERECHNUNG = ("Laut E-Rechnung bist du selbst der Verkäufer – das ist keine Ausgabe, bitte verwerfen. "
                    "Sie würde deinen Gewinn zu Unrecht senken.")


def _lieferant_vorschlagen(v, paperless):
    """Bester Vorschlag, der nicht man selbst ist. Lieber keiner als die nächstbeste Zeile (oft Straße oder Kunde)."""
    ich = _einstellungen()
    adresse = v.pop("absender_adresse", None)
    er = v.get("erechnung")
    if er and belege.ist_eigener_verkaeufer(er, ich):
        v["lieferant"] = None       # auch kein Korrespondent aus Paperless: das wäre der Kunde
        v["hinweise"].insert(0, EIGENE_ERECHNUNG)
        return
    if er and er["steuer_gemischt"] and not er.get("mehrere") and not ich.get("kleinunternehmer"):
        v["hinweise"].append("Mehrere oder ungewöhnliche Steuersätze – die App kann die Vorsteuer hier nicht ausrechnen, "
                             "bitte je Steuersatz eine Ausgabe erfassen")
    erkannt = v["lieferant"]
    selbst = belege.ist_eigen(erkannt, ich) or belege.ist_eigene_adresse(adresse, ich)
    # seit 1.19.3: weitere Namen aus dem Beleg (z. B. bei einer selbst weitergeleiteten Mail)
    weitere = [k for k in v.pop("lieferant_kandidaten", None) or [] if k != erkannt]
    auswahl = [None if selbst else erkannt, *weitere]
    if paperless:
        korrespondent, titel = paperless.get("korrespondent"), paperless.get("titel")
        selbst = selbst or belege.ist_eigen(korrespondent, ich)
        auswahl = [korrespondent, *auswahl, None if selbst else titel]
    v["lieferant"] = next((x for x in auswahl if x and not belege.ist_eigen(x, ich)), None)
    if not (paperless and v["lieferant"] == paperless.get("korrespondent")):
        v["lieferant"] = _bekannter_lieferant(v["lieferant"])
    if selbst and not v["lieferant"]:
        v["hinweise"].append(EIGENER_NAME)


def beleg_aufnehmen(name, daten, paperless=None, automatisch=False, in_papierkorb=False):
    """Beleg speichern und auswerten → (neue Ausgabe | None, ID der vorhandenen bei Duplikat).
    paperless: Angaben aus Paperless (id, korrespondent, datum, titel, text) – haben Vorrang vor der eigenen Auswertung.
    automatisch: aus einer fremden Ablage (Paperless) – endgültig Gelöschtes bleibt draußen → (None, None).
    in_papierkorb: gleich dort anlegen (Abgleich von vor 1.6)."""
    pruef = belege.pruefsumme(daten)
    schon = _doppelt(pruef, None)
    if schon:
        return None, schon
    if (automatisch or paperless) and _endgueltig_geloescht(pruef):
        return None, None
    v = belege.auswerten(name, daten, _einstellungen())
    volltext = v.pop("_volltext", None)
    vorhanden = _doppelt(pruef, v["message_id"])
    if vorhanden:
        return None, vorhanden
    pl_id = None
    if paperless:
        pl_id = paperless["id"]
        if v["betrag"] is None and not v.get("erechnung") and (paperless.get("text") or "").strip():   # z. B. Foto/Scan: Texterkennung von Paperless nutzen
            t = belege.ocr_vorschlaege(paperless["text"], _einstellungen())
            v["betrag"], v["ust_satz"], v["ust_betrag"] = t["betrag"], t["ust_satz"], t["ust_betrag"]
            v["beschreibung"] = v["beschreibung"] or t["beschreibung"]
            v["kategorie"] = v["kategorie"] or t["kategorie"]
            if t["hinweis"]:
                v["hinweise"].append(t["hinweis"])
            v["fundstellen"]["betrag"] = t["fundstelle"]
            v["belegdatum"] = v["belegdatum"] or t["belegdatum"]
            v["hinweise"] = [h for h in v["hinweise"] if "bitte Betrag eintragen" not in h and "Gesamtbetrag nicht" not in h]
            v["hinweise"].append("Werte aus der Texterkennung von Paperless" if t["betrag"] is not None
                                 else "Gesamtbetrag nicht gefunden – bitte eintragen")
            if t["unsicher"]:
                v["hinweise"].append(UNSICHER)
        v["belegdatum"] = v["belegdatum"] or paperless.get("datum")   # Datum im Beleg schlägt Paperless (dort oft der Importtag)
        v["beschreibung"] = v["beschreibung"] or paperless.get("titel")
        v["hinweise"].append(f"Aus Paperless (Dokument {pl_id})")
    _lieferant_vorschlagen(v, paperless)
    fx = _fremdwaehrung(v)
    kategorie = _kategorie_waehlen(v["lieferant"], v["kategorie"],
                                   texte=lernen.namen(v.get("artikel")) + [v.get("beschreibung") or ""]) or "sonstiges"
    if kategorie == "anschaffung" and (v["betrag"] or 0) < 0:
        kategorie = "sonstiges"     # gelernt vom Kauf, aber eine Gutschrift ist keine Anschaffung
    belegdatum = v["belegdatum"] or date.today().isoformat()
    ocr = "wartet" if not v.get("erechnung") and belege.braucht_texterkennung(v["typ"], v["betrag"], daten) else None
    if not v["belegdatum"]:
        v["datum_ersatz"] = belegdatum      # Platzhalter: den darf die Texterkennung später ersetzen
    text = belege.suchtext_kuerzen(volltext) if volltext is not None else belege.suchtext(name, daten)
    if paperless and (paperless.get("text") or "").strip():
        text = belege.suchtext_kuerzen(f"{text}\n{paperless['text']}")
    with db.connect() as con:
        aid = con.execute(
            "INSERT INTO ausgaben (status, belegdatum, bezahlt_am, lieferant, beschreibung, kategorie, betrag, ust_satz,"
            " beleg_name, beleg_typ, beleg_pruefsumme, mail_message_id, erkannt_json, paperless_id, ocr,"
            " waehrung, betrag_original, kurs, kurs_datum, beleg_text)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (PAPIERKORB if in_papierkorb else "neu", belegdatum, belegdatum, v["lieferant"] or "", v["beschreibung"] or "", kategorie, v["betrag"], v["ust_satz"],
             name, v["typ"], pruef, v["message_id"], json.dumps(v), pl_id, ocr,
             fx.get("waehrung"), fx.get("betrag_original"), fx.get("kurs"), fx.get("kurs_datum"), text)).lastrowid
        rel = os.path.join("belege", belegdatum[:4], f"{aid}_{_dateiname(name)}")
        ziel = os.path.join(db.DATA_DIR, rel)
        os.makedirs(os.path.dirname(ziel), exist_ok=True)
        with open(ziel, "wb") as f:
            f.write(daten)
        con.execute("UPDATE ausgaben SET beleg_datei = ? WHERE id = ?", (rel, aid))
    if ocr:
        _ocr_wecker.set()
    return holen(aid), None


HINWEIS_13B = ("Rechnung einer Firma außerhalb der EU ohne deutsche Umsatzsteuer: Für Leistungen aus dem Ausland (z. B. Software, "
               "Musikpool) kann auch für Kleinunternehmer Umsatzsteuer nach § 13b UStG anfallen – im Zweifel den Steuerberater fragen.")


BETRAG_FEHLT = re.compile(r"Gesamtbetrag nicht gefunden|keinen Gesamtbetrag gefunden|bitte Betrag eintragen")


def _fremdwaehrung(v):
    """Seit 1.18: Beleg in Dollar, Pfund oder Franken → Euro-Betrag zum EZB-Kurs vom Belegdatum in das Betragsfeld.
    Steht auf dem Kontoauszug ein anderer Betrag, trägt man den ein. Rückgabe: Spalten für die Ausgabe."""
    w, original = v.get("waehrung"), v.get("betrag_original")
    if not w:
        return {}
    tag = v.get("belegdatum") or date.today().isoformat()
    fx = {"waehrung": w, "betrag_original": original}
    v["ust_satz"] = v["ust_betrag"] = None   # ausländische Steuer ist keine deutsche Umsatzsteuer
    v["hinweise"] = [h for h in v["hinweise"] if not h.startswith("Fremdwährung")]
    if original is None:
        return fx
    try:
        u = waehrung.umrechnen(original, w, tag)
    except waehrung.KursFehler as e:
        v["betrag"] = None
        v["hinweise"].append(f"Beleg über {waehrung.geld(original, w)} – {e}. Bitte den abgebuchten Euro-Betrag eintragen.")
        return fx
    v["betrag"] = u["euro"]
    fx |= {"kurs": u["kurs"], "kurs_datum": u["kurs_datum"]}
    v["hinweise"] = [h for h in v["hinweise"] if not BETRAG_FEHLT.search(h)]   # seit 1.19.6: der Betrag ist ja da
    v["fundstellen"]["betrag"] = (f"{v['fundstellen'].get('betrag') or waehrung.geld(original, w)} → {_euro(u['euro'])} "
                                  f"(EZB-Kurs vom {date.fromisoformat(u['kurs_datum']):%d.%m.%Y}: 1 € = {str(u['kurs']).replace('.', ',')} {w})")
    v["hinweise"].append(f"Beleg in {waehrung.NAMEN[w]}: umgerechnet mit dem Kurs der Europäischen Zentralbank. "
                         "Steht auf dem Kontoauszug ein anderer Euro-Betrag (z. B. mit Auslandsgebühr), bitte den eintragen.")
    v["hinweise"].append(HINWEIS_13B)          # alle angebotenen Währungen sind außerhalb der EU
    return fx


MAX_TEILE = 30


@bp.post("/api/ausgaben/<int:aid>/aufteilen")
def ausgabe_aufteilen(aid):
    """Seit 1.18: Einen Beleg auf mehrere Kategorien verteilen – {"werte": Formularwerte, "teile": [{beschreibung, kategorie,
    betrag, privatanteil}, …]}. Der erste Teil bleibt diese Ausgabe, jeder weitere wird eine eigene Ausgabe mit derselben
    Belegdatei (teil_von = diese ID). So rechnen EÜR, Anlagen, Export und Papierkorb unverändert. Die Teile müssen
    zusammen den Betrag des Belegs ergeben."""
    alt = holen(aid) or abort(404)
    if alt["status"] == PAPIERKORB:
        return _fehler(LIEGT_IM_PAPIERKORB, 409)
    if alt.get("teil_von"):
        return _fehler("Dieser Teil gehört schon zu einem aufgeteilten Beleg – bitte den ersten Teil aufteilen.")
    d = _daten()
    roh_werte, roh_teile = d.get("werte") or {}, d.get("teile") or []
    if not isinstance(roh_werte, dict) or not isinstance(roh_teile, list) or not all(isinstance(t, dict) for t in roh_teile):
        return _fehler("Ungültige Angaben")
    if len(roh_teile) > MAX_TEILE:
        return _fehler(f"Höchstens {MAX_TEILE} Teile")
    w, fehler = _pruefen(roh_werte)
    teile = []
    for t in roh_teile:
        tw, tf = _pruefen({k: t.get(k) for k in ("beschreibung", "kategorie", "betrag", "privatanteil")})
        fehler += tf
        tw.setdefault("privatanteil", 0)
        if tw.get("betrag") in (None, 0):
            fehler.append("Jeder Teil braucht einen Betrag")
        if not tw.get("kategorie"):
            fehler.append("Jeder Teil braucht eine Kategorie")
        teile.append(tw)
    if len(teile) < 2:
        fehler.append("Zum Aufteilen mindestens zwei Teile angeben")
    gesamt = w.get("betrag", alt["betrag"])
    if not fehler and (gesamt is None or abs(sum(t["betrag"] for t in teile) - gesamt) > 0.005):
        fehler.append(f"Die Teile ergeben {_euro(sum(t['betrag'] for t in teile))}, der Beleg hat {_euro(gesamt or 0)}")
    if not fehler:
        for t in teile:
            fehler += _gutschrift_pruefen(t)
    basis = {**alt, **w}
    fehlt = _pflicht(basis)
    if fehlt:
        fehler.append(f"Bitte ergänzen: {', '.join(fehlt)}")
    if fehler:
        return _fehler("; ".join(dict.fromkeys(fehler)))
    if basis.get("waehrung") and basis.get("betrag_original") is not None:   # Beleg in Fremdwährung: Originalbetrag anteilig
        for t in teile:
            t["betrag_original"] = round(basis["betrag_original"] * t["betrag"] / gesamt, 2)
    w |= teile[0] | {"status": "ok"}
    if not basis.get("bezahlt_am"):
        w["bezahlt_am"] = basis.get("belegdatum")
    erben = ("status", "belegdatum", "bezahlt_am", "lieferant", "ust_satz", "notiz", "rechnung_id", "beleg_datei", "beleg_name",
             "beleg_typ", "euer_jahr", "waehrung", "kurs", "kurs_datum")
    neue = []
    try:
        with db.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            if not con.execute(f"UPDATE ausgaben SET {', '.join(k + ' = ?' for k in w)} WHERE id = ? AND status != 'papierkorb'",
                               [*w.values(), aid]).rowcount:
                return _fehler(LIEGT_IM_PAPIERKORB, 409)
            r = dict(con.execute("SELECT * FROM ausgaben WHERE id = ?", (aid,)).fetchone())
            for t in teile[1:]:
                werte = {k: r[k] for k in erben} | t | {"teil_von": aid, "erkannt_json": json.dumps({"hinweise": [], "fundstellen": {}})}
                neue.append(con.execute(f"INSERT INTO ausgaben ({', '.join(werte)}) VALUES ({', '.join('?' * len(werte))})",
                                        list(werte.values())).lastrowid)
    except sqlite3.IntegrityError as e:
        if db.GESPERRT in str(e):
            return _fehler("Das Jahr dieser Ausgabe ist abgeschlossen – aufteilen geht nicht mehr.", 409)
        raise
    for x in (aid, *neue):
        anlage_zur_ausgabe(x)
    return jsonify({"teile": [holen(x) for x in (aid, *neue)]})


@bp.get("/api/waehrung/umrechnen")
def waehrung_umrechnen():
    """Für das Prüf-Formular: Originalbetrag in Euro zum EZB-Kurs vom Tag."""
    w = (request.args.get("waehrung") or "").upper()
    try:
        betrag = float((request.args.get("betrag") or "").replace(",", "."))
        tag = request.args.get("datum") or date.today().isoformat()
        date.fromisoformat(tag)
        return jsonify(waehrung.umrechnen(betrag, w, tag) | {"waehrung": w})
    except ValueError:
        return jsonify({"error": "Betrag oder Datum ungültig"}), 400
    except waehrung.KursFehler as e:
        return jsonify({"error": str(e)}), 400


def _endlich(x):
    """nan/inf sind für float() Zahlen – für Geldbeträge nicht."""
    if not math.isfinite(x):
        raise ValueError(x)
    return x


def _pruefen(d, ohne_beleg=False):
    """Eingaben einer Ausgabe prüfen und normalisieren → (werte, fehler)."""
    fehler, w = [], {}
    for k in FELDER:
        if k in d:
            w[k] = d[k]
    for k in ("belegdatum", "bezahlt_am", "garantie_bis"):
        if k in w:
            w[k] = (w[k] or "").strip() or None
            if w[k] and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", w[k]):
                fehler.append(f"Ungültiges Datum: {w[k]}")
    for k in ("lieferant", "beschreibung", "notiz", "bewirtung_anlass", "bewirtung_personen", "geschenk_empfaenger"):
        if k in w:
            w[k] = " ".join(str(w[k] or "").split()) if k == "geschenk_empfaenger" else str(w[k] or "").strip()
            if len(w[k]) > 2000:
                fehler.append("Text zu lang")
    if "beleg_erwartet" in w:
        w["beleg_erwartet"] = 1 if w["beleg_erwartet"] in (True, 1, "1", "true", "on") else 0
    if "kategorie" in w and w["kategorie"] not in KATEGORIEN:
        fehler.append("Unbekannte Kategorie")
    for k in ("betrag", "ust_satz", "privatanteil"):
        if k in w:
            if w[k] in (None, ""):
                w[k] = None if k != "privatanteil" else 0
                continue
            try:
                w[k] = _endlich(round(float(str(w[k]).replace(",", ".")), 2))
            except ValueError:
                fehler.append(f"„{k}“ muss eine Zahl sein")
    if w.get("privatanteil") is not None and not 0 <= w["privatanteil"] <= 100:
        fehler.append("Privatanteil muss zwischen 0 und 100 % liegen")
    if "rechnung_id" in w:
        w["rechnung_id"] = int(w["rechnung_id"]) if str(w["rechnung_id"] or "").isdigit() else None
    if "waehrung" in w:   # seit 1.18: leer = Euro
        w["waehrung"] = (w["waehrung"] or "").strip().upper() or None
        if w["waehrung"] and w["waehrung"] not in waehrung.WAEHRUNGEN:
            fehler.append("Unbekannte Währung")
    for k in ("betrag_original", "kurs"):
        if k in w:
            try:
                w[k] = None if w[k] in (None, "") else _endlich(round(float(str(w[k]).replace(",", ".")), 6 if k == "kurs" else 2))
            except ValueError:
                fehler.append(f"„{k}“ muss eine Zahl sein")
    if "kurs_datum" in w:
        w["kurs_datum"] = w["kurs_datum"] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(w["kurs_datum"] or "")) else None
    if "waehrung" in w and not w["waehrung"]:   # zurück auf Euro: Fremdwährungsangaben weg
        w.update(betrag_original=None, kurs=None, kurs_datum=None)
    if w.get("waehrung") and w.get("betrag") is None and w.get("betrag_original") and w.get("kurs"):
        w["betrag"] = round(w["betrag_original"] / w["kurs"], 2)   # seit 1.19.6: Euro-Feld leer gelassen → zum Kurs umrechnen
    return w, fehler


def _pflicht(a):
    """Vor dem Übernehmen: Datum, Lieferant, Betrag – ohne Beleg zusätzlich eine Notiz (außer der Beleg kommt noch)."""
    fehlt = [t for k, t in (("belegdatum", "Belegdatum"), ("lieferant", "Lieferant"), ("betrag", "Betrag")) if a.get(k) in (None, "")]
    if not a.get("beleg_datei") and not a.get("beleg_erwartet") and not (a.get("notiz") or "").strip():
        fehlt.append("Notiz (warum kein Beleg)")
    if a.get("kategorie") == "bewirtung":      # seit 1.23: Pflichtangaben für den Abzug
        fehlt += [t for k, t in (("bewirtung_anlass", "Anlass der Bewirtung"), ("bewirtung_personen", "bewirtete Personen"))
                  if not (a.get(k) or "").strip()]
    if a.get("kategorie") == "geschenke" and not (a.get("geschenk_empfaenger") or "").strip():
        fehlt.append("Empfänger des Geschenks")
    return fehlt


def _gutschrift_pruefen(a):
    if a.get("kategorie") == "anschaffung" and (a.get("betrag") or 0) < 0:
        return ["Eine Gutschrift kann keine Anschaffung sein – bitte eine andere Kategorie wählen "
                "und das Gerät ggf. unter Anschaffungen anpassen"]
    return []


def _fehler(text, code=400):
    return jsonify({"error": text}), code


def _daten():
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


# ---------- Schnittstellen ----------

@bp.get("/api/finanzen/kategorien")
def kategorien():
    return jsonify([{"id": k, "name": n, "euer": e} for k, (n, e) in KATEGORIEN.items()])


@bp.get("/api/ausgaben")
def ausgaben_liste():
    jahr = request.args.get("jahr")
    return jsonify(_mit_sperre(liste(jahr if jahr and jahr.isdigit() else None)))


# ---------- Seit 1.25: Doppelt bezahlt? ----------

DOPPELT_TAGE = 7


def _wer(name):
    return re.sub(r"[\W_]+", "", (name or "").lower())


def doppelt_bezahlt(jahr=None):
    """Übernommene Ausgaben mit gleichem Lieferanten und Betrag, höchstens 7 Tage auseinander, aus verschiedenen Belegen
    (z. B. dieselbe Rechnung einmal per Mail und einmal als Foto). Nur ein Hinweis – gelöscht wird nichts.
    Nicht gemeldet: Teile desselben aufgeteilten Belegs, dieselbe Datei und Paare, die als „beides richtig“ markiert sind.
    jahr: nur Paare, bei denen mindestens eine Ausgabe in diesem EÜR-Jahr liegt."""
    with db.connect() as con:
        zeilen = [dict(r) for r in con.execute(
            "SELECT id, lieferant, beschreibung, betrag, belegdatum, bezahlt_am, beleg_name, beleg_pruefsumme, teil_von,"
            f" {AUS_JAHR} AS jahr FROM ausgaben WHERE status = 'ok' AND betrag IS NOT NULL AND betrag > 0")]
        nein = {(r[0], r[1]) for r in con.execute("SELECT a, b FROM ausgaben_kein_doppel")}
    gruppen = {}
    for z in zeilen:
        try:
            z["tag"] = date.fromisoformat((z["bezahlt_am"] or z["belegdatum"] or "")[:10])
        except ValueError:
            continue
        if _wer(z["lieferant"]):
            gruppen.setdefault((_wer(z["lieferant"]), round(z["betrag"], 2)), []).append(z)
    paare = []
    for liste in gruppen.values():
        liste.sort(key=lambda z: (z["tag"], z["id"]))
        for i, a in enumerate(liste):
            for b in liste[i + 1:]:
                if (b["tag"] - a["tag"]).days > DOPPELT_TAGE:
                    break
                x, y = sorted((a["id"], b["id"]))
                if (x, y) in nein or (a["beleg_pruefsumme"] and a["beleg_pruefsumme"] == b["beleg_pruefsumme"]):
                    continue
                if ({a["id"], a["teil_von"]} - {None}) & ({b["id"], b["teil_von"]} - {None}):   # Teile eines aufgeteilten Belegs
                    continue
                if jahr and str(jahr) not in (a["jahr"], b["jahr"]):
                    continue
                paare.append({"a": _doppelt_teil(a), "b": _doppelt_teil(b)})
    return sorted(paare, key=lambda p: p["a"]["datum"], reverse=True)


def _doppelt_teil(z):
    return {"id": z["id"], "lieferant": z["lieferant"], "beschreibung": z["beschreibung"] or "", "betrag": z["betrag"],
            "datum": z["tag"].isoformat(), "beleg": z["beleg_name"] or "", "jahr": z["jahr"]}


@bp.get("/api/ausgaben/doppelt")
def doppelt_api():
    jahr = request.args.get("jahr")
    return jsonify(doppelt_bezahlt(jahr if jahr and jahr.isdigit() else None))


@bp.post("/api/ausgaben/kein-doppel")
def kein_doppel():
    d = request.get_json(silent=True) or {}
    try:
        a, b = sorted((int(d.get("a")), int(d.get("b"))))
    except (TypeError, ValueError):
        return jsonify({"error": "Ungültige Anfrage"}), 400
    if a == b:
        return jsonify({"error": "Ungültige Anfrage"}), 400
    with db.connect() as con:
        con.execute("INSERT OR IGNORE INTO ausgaben_kein_doppel (a, b) VALUES (?, ?)", (a, b))
    return jsonify({"ok": True})


def _mit_sperre(ausgaben, zu=None):
    """„gesperrt“: übernommene Ausgabe eines abgeschlossenen Jahres – nur ansehen."""
    zu = db.abgeschlossene_jahre() if zu is None else zu
    for a in ausgaben:
        a["gesperrt"] = a["status"] == "ok" and a["jahr"].isdigit() and int(a["jahr"]) in zu
    return ausgaben


@bp.get("/api/ausgaben/lieferanten")
def lieferanten():
    ich = _einstellungen()
    with db.connect() as con:
        return jsonify([r[0] for r in con.execute(
            "SELECT lieferant FROM ausgaben WHERE lieferant != '' AND status != 'papierkorb' GROUP BY lieferant COLLATE NOCASE ORDER BY COUNT(*) DESC, lieferant")
            if not belege.ist_eigen(r[0], ich)])


@bp.post("/api/ausgaben/belege")
def belege_hochladen():
    """Mehrere Belege auf einmal: speichern, auswerten, als „neu“ anlegen. Doppelte werden erkannt."""
    return jsonify(dateien_aufnehmen(((f.filename or "Beleg", f.read()) for f in request.files.getlist("dateien")), fotos_pruefen=True))


def foto_hinweise(a):
    """Seit 1.26: Fotos gleich beim Hochladen prüfen (unscharf, dunkel, klein) → Liste von Texten."""
    if not a or a.get("beleg_typ") != "bild":
        return []
    pfad = _beleg_pfad(a)
    if not pfad:
        return []
    import fotopruefung
    try:
        return [p["text"] for p in fotopruefung.pruefen(pfad)]
    except Exception:   # die Prüfung darf das Hochladen nie aufhalten
        return []


def dateien_aufnehmen(eingang, automatisch=False, fotos_pruefen=False):
    """[(name, bytes)] → {neu, doppelt, papierkorb, fehler, foto}. Postfach-Exporte (.mbox) werden in einzelne Mails aufgeteilt.
    foto (seit 1.26, nur beim Hochladen von Hand): [{datei, id, probleme}] für schlecht lesbare Fotos."""
    neu, doppelt, papierkorb, fehler, foto = [], [], [], [], []
    dateien = []
    for name, daten in eingang:
        if not daten:
            continue
        if belege.ist_mbox(name, daten):          # Postfach-Export → jede Mail ein eigener Beleg
            try:
                dateien += belege.mbox_aufteilen(daten)
            except Exception as e:
                fehler.append({"datei": name, "fehler": f"Postfach konnte nicht gelesen werden ({type(e).__name__})"})
        else:
            dateien.append((name, daten))
    for name, daten in dateien:
        try:
            if belege.typ_von(name, daten) == "xml":    # XML nur als E-Rechnung – sonst sagen, warum nicht
                try:
                    erechnung.lesen(daten)
                except erechnung.Unlesbar as e:
                    fehler.append({"datei": name, "fehler": str(e), "unpassend": True})
                    continue
            a, vorhanden = beleg_aufnehmen(name, daten, automatisch=automatisch)
        except Exception as e:   # defekte Datei darf den Rest nicht aufhalten
            fehler.append({"datei": name, "fehler": f"Konnte nicht gelesen werden ({type(e).__name__})"})
            continue
        if a:
            neu.append(a)
            probleme = foto_hinweise(a) if fotos_pruefen else []
            if probleme:
                foto.append({"datei": name, "id": a["id"], "probleme": probleme})
        elif vorhanden:
            (papierkorb if _im_papierkorb(vorhanden) else doppelt).append({"datei": name, "id": vorhanden})
    return {"neu": neu, "doppelt": doppelt, "papierkorb": papierkorb, "fehler": fehler, "foto": foto}


# ---------- Beleg nachreichen (seit 1.19): Ausgabe ohne Beleg bekommt ihren Beleg ----------

ABO_OHNE_BELEG = "aus Abo – Beleg fehlt (z. B. Kontoauszug)"   # = abos.NOTIZ (abos importiert finanzen)


def _ohne_beleg_passend(a):
    """Für einen neuen Beleg: übernommene Ausgabe ohne Beleg mit gleichem Betrag, höchstens 14 Tage daneben – die nächste."""
    if a["status"] != "neu" or a["betrag"] is None or not a.get("belegdatum"):
        return None
    try:
        tag = date.fromisoformat(a["belegdatum"])
    except ValueError:
        return None
    with db.connect() as con:
        kandidaten = [dict(x) for x in con.execute(
            "SELECT id, lieferant, beschreibung, betrag, belegdatum, bezahlt_am FROM ausgaben WHERE status = 'ok' AND beleg_datei IS NULL"
            " AND ABS(betrag - ?) < 0.005", (a["betrag"],))]
    beste = None
    for x in kandidaten:
        try:
            tage = min(abs((date.fromisoformat(d) - tag).days) for d in (x["belegdatum"], x["bezahlt_am"]) if d)
        except ValueError:
            continue
        if tage <= 14 and (not beste or tage < beste[0]):
            beste = (tage, x)
    return beste[1] if beste else None


def anhaengen(quelle_id, ziel_id):
    """Den Beleg der neuen Ausgabe quelle an die übernommene Ausgabe ziel (ohne Beleg) hängen; quelle verschwindet.
    Betrag, Kategorie usw. von ziel bleiben – geändert wird nur der Beleg. Auch in abgeschlossenen Jahren erlaubt."""
    q, z = holen(quelle_id), holen(ziel_id)
    if not q or not z:
        abort(404)
    if q["status"] != "neu" or not q.get("beleg_datei"):
        raise ValueError("Dieser Beleg ist schon übernommen – bitte die Liste neu laden.")
    if z["status"] != "ok" or z.get("beleg_datei"):
        raise ValueError("Diese Ausgabe hat schon einen Beleg.")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        n = con.execute(
            "UPDATE ausgaben SET beleg_datei = ?, beleg_name = ?, beleg_typ = ?, beleg_pruefsumme = ?, mail_message_id = ?,"
            " paperless_id = COALESCE(paperless_id, ?), notiz = CASE WHEN notiz = ? THEN '' ELSE notiz END, beleg_erwartet = 0,"
            " beleg_text = (SELECT beleg_text FROM ausgaben WHERE id = ?)"
            " WHERE id = ? AND status = 'ok' AND beleg_datei IS NULL",
            (q["beleg_datei"], q["beleg_name"], q["beleg_typ"], q["beleg_pruefsumme"], q["mail_message_id"], q["paperless_id"],
             ABO_OHNE_BELEG, quelle_id, ziel_id)).rowcount
        if not n:
            raise ValueError("Diese Ausgabe hat schon einen Beleg.")
        con.execute("DELETE FROM ausgaben WHERE id = ? AND status = 'neu'", (quelle_id,))
    hinweis = None
    if q["betrag"] is not None and z["betrag"] is not None and abs(q["betrag"] - z["betrag"]) >= 0.005:
        hinweis = f"Auf dem Beleg stehen {_euro(q['betrag'])}, eingetragen sind {_euro(z['betrag'])} – bitte prüfen."
    return holen(ziel_id), hinweis


@bp.post("/api/ausgaben/<int:aid>/anhaengen")
def beleg_anhaengen(aid):
    """Neuer Beleg aid → an die Ausgabe {"an": id} ohne Beleg hängen."""
    ziel = _daten().get("an")
    if not isinstance(ziel, int):
        return _fehler("Ungültige Ausgabe")
    try:
        a, hinweis = anhaengen(aid, ziel)
    except ValueError as e:
        return _fehler(str(e), 409)
    return jsonify({"ausgabe": a, "hinweis": hinweis})


@bp.post("/api/ausgaben/<int:aid>/beleg")
def beleg_nachreichen(aid):
    """Datei hochladen und an die Ausgabe aid (ohne Beleg) hängen. Ist die Datei schon als neuer Beleg da, wird der genommen."""
    z = holen(aid) or abort(404)
    if z["status"] != "ok" or z.get("beleg_datei"):
        return _fehler("Diese Ausgabe hat schon einen Beleg.", 409)
    f = request.files.get("datei")
    daten = f.read() if f else b""
    if not daten:
        return _fehler("Keine Datei")
    name = f.filename or "Beleg"
    if belege.ist_mbox(name, daten):
        return _fehler("Bitte eine einzelne Datei (PDF, Foto, Mail) wählen, keinen ganzen Mail-Ordner.")
    try:
        neu, vorhanden = beleg_aufnehmen(name, daten)
    except Exception as e:
        return _fehler(f"Datei konnte nicht gelesen werden ({type(e).__name__})")
    if not neu:
        alt = holen(vorhanden) if vorhanden else None
        if not alt or alt["status"] != "neu":
            return _fehler("Diesen Beleg gibt es schon bei einer anderen Ausgabe" + (" (im Papierkorb)" if alt and _im_papierkorb(vorhanden) else "") + ".", 409)
        neu = alt
    probleme = foto_hinweise(neu)
    try:
        a, hinweis = anhaengen(neu["id"], aid)
    except ValueError as e:
        return _fehler(str(e), 409)
    if probleme:   # seit 1.26
        hinweis = " ".join(x for x in (hinweis, f"Das Foto {', '.join(probleme)} – lieber noch einmal fotografieren.") if x)
    return jsonify({"ausgabe": a, "hinweis": hinweis, "foto": probleme})


def fehlende_belege():
    """Seit 1.19: Ausgaben, deren Beleg noch kommen soll (Abo-Abbuchungen, „Beleg kommt noch“) – älteste zuerst."""
    with db.connect() as con:
        return [dict(x) for x in con.execute(
            f"SELECT id, lieferant, betrag, COALESCE(bezahlt_am, belegdatum) AS datum, {AUS_JAHR} AS jahr FROM ausgaben"
            " WHERE status = 'ok' AND beleg_datei IS NULL AND beleg_erwartet = 1 ORDER BY datum, id")]


@bp.get("/api/ausgaben/fehlende-belege")
def fehlende_belege_api():
    liste_ = fehlende_belege()
    return jsonify({"anzahl": len(liste_), "liste": liste_[:50], "jahre": sorted({x["jahr"] for x in liste_ if x["jahr"]}, reverse=True)})


# ---------- Suche im Belegtext (seit 1.19) ----------

_suchtext_sperre = threading.Lock()


def suchtext_nachholen(hoechstens=None):
    """Belege von vor 1.19 haben noch keinen Suchtext: Dateien lesen und eintragen. Rückgabe: Anzahl."""
    if not _suchtext_sperre.acquire(blocking=False):
        return 0
    n = 0
    try:
        with db.connect() as con:
            rows = [dict(r) for r in con.execute("SELECT id, beleg_datei, beleg_name, beleg_pruefsumme FROM ausgaben"
                                                 " WHERE beleg_text IS NULL AND beleg_datei IS NOT NULL ORDER BY id DESC")]
        for r in rows[:hoechstens]:
            pfad = _beleg_pfad(r)
            text = ""
            if pfad:
                try:
                    with open(pfad, "rb") as f:
                        text = belege.suchtext(r["beleg_name"] or os.path.basename(pfad), f.read())
                except OSError:
                    text = ""
            with db.connect() as con:
                con.execute("UPDATE ausgaben SET beleg_text = ? WHERE id = ? AND beleg_pruefsumme IS ? AND beleg_text IS NULL",
                            (text, r["id"], r["beleg_pruefsumme"]))
            n += 1
    finally:
        _suchtext_sperre.release()
    return n


def _ausschnitt(text, wort, rand=45):
    i = text.casefold().find(wort)
    if i < 0:
        return ""
    a, b = max(0, i - rand), min(len(text), i + len(wort) + rand)
    return ("…" if a else "") + " ".join(text[a:b].split()) + ("…" if b < len(text) else "")


def belegtext_suche(q, hoechstens=8):
    """Ausgaben, auf deren Beleg alle Wörter stehen → [{id, lieferant, belegdatum, betrag, status, ausschnitt}]."""
    woerter = [w for w in str(q or "").casefold().split() if len(w) >= 2][:6]
    if not woerter or len(" ".join(woerter)) < 3:
        return []
    sql = "SELECT id, lieferant, beschreibung, belegdatum, betrag, status, kategorie, beleg_text FROM ausgaben" \
          " WHERE status != 'papierkorb' AND teil_von IS NULL AND beleg_text != ''" + " AND beleg_text LIKE ? ESCAPE '\\'" * len(woerter)
    muster = ["%" + w.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%" for w in woerter]
    out = []
    with db.connect() as con:
        for r in con.execute(sql + " ORDER BY COALESCE(bezahlt_am, belegdatum) DESC, id DESC LIMIT 200", muster):
            text = r["beleg_text"] or ""
            klein = text.casefold()
            if all(w in klein for w in woerter):   # LIKE kennt Groß/klein nur bei a–z
                out.append({k: r[k] for k in ("id", "lieferant", "beschreibung", "belegdatum", "betrag", "status")}
                           | {"kategorie_name": KATEGORIEN.get(r["kategorie"], (r["kategorie"],))[0], "ausschnitt": _ausschnitt(text, woerter[0])})
                if len(out) >= hoechstens:
                    break
    return out


@bp.get("/api/ausgaben/textsuche")
def belegtext_suche_api():
    with db.connect() as con:
        offen = con.execute("SELECT COUNT(*) FROM ausgaben WHERE beleg_text IS NULL AND beleg_datei IS NOT NULL").fetchone()[0]
    if offen and not _suchtext_sperre.locked():
        _im_hintergrund(suchtext_nachholen)
    return jsonify({"treffer": belegtext_suche(request.args.get("q", "")), "wird_gelesen": offen})


# ---------- Garantie (seit 1.19) ----------

GARANTIE_VORLAUF = 30   # Tage vorher erinnern


def garantien(heute=None):
    """Ausgaben mit Garantie, die noch läuft oder vor höchstens 60 Tagen endete – die bald endenden zuerst."""
    heute = heute or date.today()
    with db.connect() as con:
        rows = [dict(r) for r in con.execute(
            "SELECT id, lieferant, beschreibung, belegdatum, betrag, garantie_bis, beleg_datei IS NOT NULL AS hat_beleg FROM ausgaben"
            " WHERE status = 'ok' AND garantie_bis IS NOT NULL AND garantie_bis >= ? ORDER BY garantie_bis, id",
            ((heute - timedelta(days=60)).isoformat(),))]
    for r in rows:
        try:
            r["tage"] = (date.fromisoformat(r["garantie_bis"]) - heute).days
        except ValueError:
            r["tage"] = None
        r["bald"] = r["tage"] is not None and 0 <= r["tage"] <= GARANTIE_VORLAUF
        r["hat_beleg"] = bool(r["hat_beleg"])
    return [r for r in rows if r["tage"] is not None]


@bp.get("/api/garantien")
def garantien_api():
    return jsonify(garantien())


@bp.put("/api/ausgaben/<int:aid>/garantie")
def garantie_setzen(aid):
    """Auch in abgeschlossenen Jahren – die Garantie zählt nicht in der EÜR."""
    bis = (_daten().get("garantie_bis") or "").strip() or None
    if bis:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", bis):
                raise ValueError
            date.fromisoformat(bis)
        except ValueError:
            return _fehler("Ungültiges Datum")
    with db.connect() as con:
        if not con.execute("UPDATE ausgaben SET garantie_bis = ? WHERE id = ? AND status != 'papierkorb'", (bis, aid)).rowcount:
            abort(404)
    return jsonify({"id": aid, "garantie_bis": bis})


@bp.post("/api/ausgaben")
def ausgabe_anlegen():
    """Ausgabe ohne Beleg (z. B. Parkautomat) – direkt übernommen."""
    w, fehler = _pruefen(_daten(), ohne_beleg=True)
    if not fehler:
        fehler += _gutschrift_pruefen(w)
    w.setdefault("kategorie", "sonstiges")
    w.setdefault("bezahlt_am", w.get("belegdatum"))
    fehlt = _pflicht(w)
    if fehler or fehlt:
        return _fehler("; ".join(fehler + ([f"Bitte ergänzen: {', '.join(fehlt)}"] if fehlt else [])))
    spalten = list(w)
    with db.connect() as con:
        aid = con.execute(f"INSERT INTO ausgaben (status, {', '.join(spalten)}) VALUES ('ok', {', '.join('?' * len(spalten))})",
                          [w[k] for k in spalten]).lastrowid
    anlage_zur_ausgabe(aid)
    return jsonify(holen(aid)), 201


@bp.get("/api/ausgaben/<int:aid>")
def ausgabe_holen(aid):
    a = holen(aid) or abort(404)
    return jsonify(_mit_sperre([a])[0] | {"doppelt_verdacht": _doppelt_verdacht(a), "ohne_beleg": _ohne_beleg_passend(a)})


def _doppelt_verdacht(a):
    """Dieselbe Rechnung schon in anderer Form da (PDF, Mail, XML)? Nur Warnung, beim Öffnen frisch ermittelt.
    Sicher: gleiche Nummer, gleiches Datum, gleicher Verkäufer. Vermutlich: gleicher Betrag binnen 10 Tagen, wenn
    genau eine der beiden eine E-Rechnung ist – zwei E-Rechnungen mit verschiedenen Nummern sind zwei Käufe."""
    if a["status"] != "neu":
        return None
    e = a["erkannt"].get("erechnung")
    with db.connect() as con:
        andere = [_zeile(r) for r in con.execute("SELECT * FROM ausgaben WHERE id != ? AND status != 'papierkorb'"
                                                 " ORDER BY status = 'neu', id", (a["id"],))]

    def wer(er):
        return re.sub(r"[\W_]+", "", (er.get("verkaeufer") or "").lower())

    def treffer(x, sicher):
        return {"id": x["id"], "sicher": sicher, "status": x["status"], "lieferant": x["lieferant"] or x["beleg_name"] or "",
                "datum": x["belegdatum"], "betrag": x["betrag"]}

    for x in andere:
        e2 = x["erkannt"].get("erechnung")
        if e and e2 and e["nummer"] and (e["nummer"], e["datum"], wer(e)) == (e2["nummer"], e2["datum"], wer(e2)):
            return treffer(x, True)
    for x in andere:
        if bool(e) == bool(x["erkannt"].get("erechnung")) or a["betrag"] is None or x["betrag"] is None:
            continue
        if abs(a["betrag"] - x["betrag"]) > 0.004:
            continue
        try:
            tage = abs((date.fromisoformat(a["belegdatum"]) - date.fromisoformat(x["belegdatum"])).days)
        except (TypeError, ValueError):
            continue
        if tage <= 10:
            return treffer(x, False)
    return None


@bp.put("/api/ausgaben/<int:aid>")
def ausgabe_aendern(aid):
    """Werte speichern; mit {"uebernehmen": true} wird eine neue Ausgabe bestätigt (Status ok)."""
    alt = holen(aid) or abort(404)
    if alt["status"] == PAPIERKORB:
        return _fehler(LIEGT_IM_PAPIERKORB, 409)
    d = _daten()
    w, fehler = _pruefen(d)
    gesamt = {**alt, **w}
    if d.get("uebernehmen") or alt["status"] == "ok":
        fehlt = _pflicht(gesamt)
        if fehlt:
            fehler.append(f"Bitte ergänzen: {', '.join(fehlt)}")
        if not fehler:
            fehler += _gutschrift_pruefen(gesamt)
    if fehler:
        return _fehler("; ".join(fehler))
    if d.get("uebernehmen"):
        w["status"] = "ok"
        if not gesamt.get("bezahlt_am"):
            w["bezahlt_am"] = gesamt.get("belegdatum")
    # Datum geändert: eine Zuordnung nach der 10-Tage-Regel passt dann nicht mehr – wieder nach dem Datum zählen
    neu_tag, alt_tag = ({**alt, **w}.get("bezahlt_am") or {**alt, **w}.get("belegdatum")), (alt.get("bezahlt_am") or alt.get("belegdatum"))
    if alt.get("euer_jahr") and neu_tag != alt_tag:
        w["euer_jahr"] = None
    if w:
        with db.connect() as con:
            # Status auch hier prüfen: kann seit dem Lesen oben in einem anderen Fenster gelöscht worden sein
            if not con.execute(f"UPDATE ausgaben SET {', '.join(k + ' = ?' for k in w)} WHERE id = ? AND status != 'papierkorb'",
                               [*w.values(), aid]).rowcount:
                return _fehler(LIEGT_IM_PAPIERKORB, 409)
    anlage_zur_ausgabe(aid)
    neu = holen(aid)
    antwort = dict(neu)
    if neu["status"] == "ok":       # seit 1.19.5: aus der Korrektur lernen und offene Belege nachziehen
        antwort["gelernt"] = lernen.merken(alt, neu)
        antwort["nachgezogen"] = _offene_nachziehen(neu["lieferant"]) if antwort["gelernt"] else 0
        von = alt["kategorie"]
        if von and neu["kategorie"] != von and neu["lieferant"]:
            antwort["gleiche"] = {"von": von, "von_name": KATEGORIEN.get(von, (von,))[0], "anzahl": len(_gleiche(neu, von))}
    return jsonify(antwort)


def _gleiche(a, von):
    """Andere übernommene Ausgaben desselben Lieferanten, die noch in der alten Kategorie stehen."""
    with db.connect() as con:
        return [r["id"] for r in con.execute("SELECT id FROM ausgaben WHERE status = 'ok' AND id != ? AND kategorie = ?"
                                             " AND lieferant = ? COLLATE NOCASE", (a["id"], von, a["lieferant"]))]


def _offene_nachziehen(lieferant):
    """Belege unter „Neu – bitte prüfen“ mit dem Gelernten neu einordnen (Schreibweise, Kategorie). → Anzahl geänderter.
    Nur Belege, die das Gelernte betrifft: derselbe Lieferant, eine gelernte Schreibweise oder gelernte Wörter."""
    n = 0
    with db.connect() as con:
        offen = [dict(r) for r in con.execute("SELECT * FROM ausgaben WHERE status = 'neu'")]
    for a in offen:
        e = lernen._erkannt(a)
        w = {}
        l = (lernen.lieferant(a["lieferant"]) or lernen.lieferant(e.get("lieferant"))) if a["lieferant"] else None
        if l and l != a["lieferant"] and not a["paperless_id"]:
            w["lieferant"] = l
        betrifft = l or lernen.kategorie_aus_woertern(lernen.texte_von(a, e))[0] or (
            lieferant and a["lieferant"] and beleginhalt.gleicher_name(a["lieferant"], lieferant))
        if not betrifft:
            continue
        k = _kategorie_waehlen(w.get("lieferant") or a["lieferant"], e.get("kategorie") or a["kategorie"], a["id"],
                               texte=lernen.texte_von(a, e))
        if k and k != a["kategorie"] and not (k == "anschaffung" and (a["betrag"] or 0) < 0):
            w["kategorie"] = k
        if w:
            with db.connect() as con:
                con.execute(f"UPDATE ausgaben SET {', '.join(f + ' = ?' for f in w)} WHERE id = ? AND status = 'neu'",
                            [*w.values(), a["id"]])
            n += 1
    return n


@bp.post("/api/ausgaben/<int:aid>/kategorie-uebertragen")
def kategorie_uebertragen(aid):
    """Seit 1.19.5: die neue Kategorie auch für die anderen Ausgaben desselben Lieferanten (mit der alten Kategorie).
    Abgeschlossene Jahre bleiben, wie sie sind."""
    a = holen(aid) or abort(404)
    von = (_daten().get("von") or "").strip()
    if von not in KATEGORIEN or von == a["kategorie"]:
        return _fehler("Unbekannte Kategorie")
    n = gesperrt = 0
    for i in _gleiche(a, von):
        try:
            with db.connect() as con:
                con.execute("UPDATE ausgaben SET kategorie = ? WHERE id = ? AND status = 'ok'", (a["kategorie"], i))
            anlage_zur_ausgabe(i)
            n += 1
        except sqlite3.IntegrityError as e:
            if not db.ist_gesperrt_fehler(e):
                raise
            gesperrt += 1
    return jsonify({"geaendert": n, "gesperrt": gesperrt})


@bp.get("/api/gelernt")
def gelernt_anzahl():
    return jsonify(lernen.anzahl())


@bp.delete("/api/gelernt")
def gelernt_vergessen():
    lernen.vergessen()
    return "", 204


@bp.delete("/api/ausgaben/<int:aid>")
def ausgabe_loeschen(aid):
    """Verwerfen (neu) bzw. Löschen (übernommen): in den Papierkorb. Datei und zugehöriges Gerät bleiben erhalten."""
    with db.connect() as con:
        n = con.execute("UPDATE ausgaben SET status_vorher = status, status = 'papierkorb', geloescht_am = ?"
                        " WHERE id = ? AND status != 'papierkorb'",
                        (datetime.now().isoformat(timespec="seconds"), aid)).rowcount
        if not n and not con.execute("SELECT 1 FROM ausgaben WHERE id = ?", (aid,)).fetchone():
            abort(404)
    return "", 204


# ---------- Papierkorb ----------

@bp.get("/api/papierkorb")
def papierkorb_liste():
    with db.connect() as con:
        zeilen = [_zeile(r) for r in con.execute("SELECT * FROM ausgaben WHERE status = 'papierkorb'"
                                                 " ORDER BY geloescht_am DESC, id DESC")]
        for z in zeilen:
            # Warnung vorm Wiederherstellen: sonst zählt z. B. Original + Archivfassung desselben Belegs doppelt
            r = con.execute("SELECT lieferant FROM ausgaben WHERE status != 'papierkorb' AND betrag = ?"
                            " AND belegdatum = ? LIMIT 1", (z["betrag"], z["belegdatum"])).fetchone() if z["betrag"] else None
            z["aehnlich"] = (r["lieferant"] or "ohne Lieferant") if r else None
    return jsonify(zeilen)


@bp.get("/api/papierkorb/anzahl")
def papierkorb_anzahl():
    with db.connect() as con:
        return jsonify({"anzahl": con.execute("SELECT COUNT(*) FROM ausgaben WHERE status = 'papierkorb'").fetchone()[0]})


@bp.post("/api/papierkorb/<int:aid>/wiederherstellen")
def papierkorb_wiederherstellen(aid):
    """Zurück in den vorherigen Status. Das Gerät im Anlagenverzeichnis blieb unverändert und zählt damit wieder."""
    with db.connect() as con:
        n = con.execute("UPDATE ausgaben SET status = CASE WHEN status_vorher = 'ok' THEN 'ok' ELSE 'neu' END,"
                        " status_vorher = NULL, geloescht_am = NULL WHERE id = ? AND status = 'papierkorb'", (aid,)).rowcount
        if not n:
            abort(404)
    _ocr_wecker.set()       # evtl. wartet noch die Texterkennung
    return jsonify(holen(aid))


def _endgueltig_loeschen(aid):
    """Nur aus dem Papierkorb heraus. → True, wenn gelöscht."""
    pfad = None
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        r = con.execute("SELECT * FROM ausgaben WHERE id = ? AND status = 'papierkorb'", (aid,)).fetchone()
        if not r:
            return False
        a = dict(r)
        if a["beleg_pruefsumme"] or a["paperless_id"]:
            con.execute("INSERT INTO ausgaben_geloescht (pruefsumme, paperless_id, geloescht_am) VALUES (?, ?, ?)",
                        (a["beleg_pruefsumme"], a["paperless_id"], datetime.now().isoformat(timespec="seconds")))
        con.execute("DELETE FROM anlagen WHERE ausgabe_id = ?", (aid,))
        con.execute("DELETE FROM ausgaben WHERE id = ?", (aid,))
        pfad = _beleg_pfad(a)
        if pfad:    # beleg_datei kann aus einer fremden Sicherung stammen: keine Datei einer anderen Ausgabe entfernen
            for x in con.execute("SELECT beleg_datei FROM ausgaben WHERE beleg_datei IS NOT NULL"):
                if os.path.basename(x["beleg_datei"]) == os.path.basename(pfad) and _beleg_pfad(dict(x)) == pfad:
                    pfad = None
                    break
    if pfad:
        try:
            os.remove(pfad)
        except OSError:
            pass
    return True


@bp.delete("/api/papierkorb/<int:aid>")
def papierkorb_endgueltig(aid):
    if not _endgueltig_loeschen(aid):
        abort(404)
    return "", 204


@bp.post("/api/papierkorb/leeren")
def papierkorb_leeren():
    """Nur die angezeigten Einträge – nicht, was seitdem dazugekommen ist. Ohne ids wird nichts gelöscht."""
    ids = _daten().get("ids")
    if not isinstance(ids, list) or not all(type(i) is int for i in ids):
        return _fehler("Bitte angeben, welche Einträge gelöscht werden sollen")
    return jsonify({"anzahl": sum(_endgueltig_loeschen(i) for i in ids)})


def _beleg_bytes(a):
    pfad = _beleg_pfad(a)
    if not pfad:
        abort(404)
    with open(pfad, "rb") as f:
        return f.read()


MIME = {"pdf": "application/pdf", "mail": "message/rfc822", "msg": "application/vnd.ms-outlook", "xml": "application/xml"}


@bp.get("/api/ausgaben/<int:aid>/beleg")
def beleg_original(aid):
    """Originaldatei – PDFs und Bilder inline, Mails und XML nur zum Herunterladen (XHTML darin würde Skripte ausführen)."""
    a = holen(aid) or abort(404)
    daten = _beleg_bytes(a)
    name = a["beleg_name"] or "Beleg"
    typ = MIME.get(a["beleg_typ"]) or _bild_mime(daten) or "application/octet-stream"
    inline = a["beleg_typ"] in ("pdf", "bild")
    return Response(daten, mimetype=typ, headers={
        "X-Content-Type-Options": "nosniff",
        "Content-Disposition": f'{"inline" if inline else "attachment"}; filename="{_ascii(name)}"; filename*=UTF-8\'\'{_url(name)}'})


def _ascii(s):
    return s.encode("ascii", "replace").decode().replace('"', "'")


def _url(s):
    from urllib.parse import quote
    return quote(s)


def _bild_mime(daten):
    if daten[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if daten[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if daten[8:12] == b"WEBP":
        return "image/webp"
    return None


# Vorschau für Mails: keine Skripte, keine nachgeladenen Inhalte (Tracking-Pixel), nur eingebettete Bilder
MAIL_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"


@bp.get("/api/ausgaben/<int:aid>/ansicht")
def beleg_ansicht(aid):
    """Vorschau zum Prüfen: PDF/Bild direkt, Mails als bereinigtes HTML, HEIC-Fotos als JPEG (falls möglich)."""
    a = holen(aid) or abort(404)
    daten = _beleg_bytes(a)
    if a["beleg_typ"] == "xml" or (a["beleg_typ"] == "pdf" and request.args.get("daten")):
        rechnungen, probleme = belege.erechnungen(a["beleg_typ"], daten)
        inhalt = "<hr>".join(erechnung.lesefassung(r) for r in rechnungen) or \
            f"<p>{_esc('; '.join(probleme) or 'Keine E-Rechnung in dieser Datei.')} Über „Original öffnen“ ansehen.</p>"
        return _seite(inhalt)
    if a["beleg_typ"] == "pdf":
        return Response(daten, mimetype="application/pdf", headers={"X-Content-Type-Options": "nosniff"})
    if a["beleg_typ"] == "bild":
        mime = _bild_mime(daten)
        if mime:
            return Response(daten, mimetype=mime)
        jpeg = dateilesen.als_jpeg(daten)
        if jpeg:
            return Response(jpeg, mimetype="image/jpeg")
        return _fehler("Für dieses Foto ist keine Vorschau möglich – über „Original öffnen“ ansehen.", 415)
    if a["beleg_typ"] in ("mail", "msg"):
        try:
            mail, anhaenge = belege.mail_lesen(daten) if a["beleg_typ"] == "mail" else belege.msg_lesen(daten)
        except Exception as e:
            grund = f" ({e.grund})" if isinstance(e, pdflesen.Abgebrochen) else ""
            return _seite(f"<p>Für diese Mail ist keine Vorschau möglich{_esc(grund)}. Über „Original öffnen“ ansehen.</p>")
        inhalt = _html_bereinigen(mail["html"]) if mail["html"].strip() else \
            f"<pre style='white-space:pre-wrap;font:13px/1.45 Arial,sans-serif'>{_esc(mail['text'])}</pre>"
        kopf = (f"<div style='font:12px/1.5 Arial,sans-serif;color:#555;border-bottom:1px solid #e5e5e5;padding:0 0 10px;margin:0 0 14px'>"
                f"Von: {_esc(mail['absender'])}<br>Betreff: {_esc(mail['betreff'])}<br>Datum: {_esc(_de_datum(mail['datum']))}"
                + (f"<br>Anhänge: {_esc(', '.join(n for n, _, _ in anhaenge))}" if anhaenge else "") + "</div>")
        # E-Rechnungen aus den Anhängen stehen vor dem Mailtext
        daraus = "".join(f"{erechnung.lesefassung(r)}<hr style='margin:18px 0;border:0;border-top:2px solid #ddd'>"
                         for r in belege.erechnungen(a["beleg_typ"], daten)[0])
        return _seite(f"{daraus}{kopf}{inhalt}")
    return _fehler("Keine Vorschau für diesen Dateityp.", 415)


def _seite(inhalt):
    seite = f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body style='margin:16px;background:#fff;color:#111'>{inhalt}</body></html>"
    return Response(seite, mimetype="text/html", headers={"Content-Security-Policy": MAIL_CSP,
                                                         "X-Content-Type-Options": "nosniff"})


_de_datum = formate.datum


def _esc(s):
    import html
    return html.escape(s or "")


def _html_bereinigen(roh):
    aktiv = ("script", "iframe", "object", "embed", "form", "link", "meta", "base")
    roh = belege.ohne_bloecke(roh[:belege.MAX_HTML], aktiv)
    roh = belege.ohne_tags(roh, rf"(?is)<(?:{'|'.join(aktiv)})[^>]*>", "")
    roh = re.sub(r"(?i)\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", roh)       # onclick, onload …
    roh = re.sub(r"(?i)(href|src)\s*=\s*([\"'])\s*javascript:[^\"']*\2", r'\1="#"', roh)
    return roh


# ======================= Fahrten =======================

import strecken  # noqa: E402


def _einstellungen():
    from main import absender   # zur Laufzeit (main bindet dieses Modul ein)
    return absender()


def einstellungen_im_jahr(jahr, a=None):
    """Einstellungen mit Kleinunternehmer und Fahrzeug, wie sie in diesem Jahr galten (seit 1.8 je Jahr festgehalten;
    fehlt ein Jahr – z. B. das laufende –, gelten die aktuellen)."""
    a = dict(a or _einstellungen())
    try:
        with db.connect() as con:
            r = con.execute("SELECT kleinunternehmer, fahrzeug FROM jahr_einstellungen WHERE jahr = ?", (int(jahr),)).fetchone()
    except (TypeError, ValueError):
        r = None
    if r:
        a.update(kleinunternehmer=bool(r["kleinunternehmer"]), fahrzeug=r["fahrzeug"])
    return a


def _ssl():
    from main import _ssl_kontext
    return _ssl_kontext()


HINTERGRUND = True   # Tests: False → Berechnung sofort statt im Hintergrund-Thread


def _im_hintergrund(funktion, *args):
    if HINTERGRUND:
        threading.Thread(target=funktion, args=args, daemon=True).start()
    else:
        funktion(*args)


def startadresse(a):
    return (a.get("startadresse") or "").strip() or strecken.adresse_text({"strasse": a.get("strasse"), "plz_ort": a.get("plz_ort")})


def zieladresse(beleg):
    """Veranstaltungsort, sonst Kundenadresse."""
    return strecken.adresse_text(beleg.get("veranstaltungsort") or beleg.get("kunde") or {})


def _fahrt_zeile(r):
    d = dict(r)
    d["hin_zurueck"] = bool(d["hin_zurueck"])
    d["km_gesamt"] = None if d["km_einfach"] is None else round(d["km_einfach"] * (2 if d["hin_zurueck"] else 1), 1)
    d["betrag"] = None if d["km_gesamt"] is None else round(d["km_gesamt"] * (d["km_satz"] or 0), 2)
    return d


def fahrten_liste(jahr=None):
    with db.connect() as con:
        rows = con.execute(
            "SELECT f.*, r.nummer AS rechnung_nummer, r.kunde_json, r.storniert_durch, r.positionen_json, r.veranstaltungsort_json"
            " FROM fahrten f LEFT JOIN rechnungen r ON r.id = f.rechnung_id"
            + (" WHERE f.datum LIKE ?" if jahr else "") + " ORDER BY f.datum DESC, f.id DESC", ((f"{jahr}%",) if jahr else ()))
        out = []
        for r in rows:
            d = _fahrt_zeile(r)
            kunde = json.loads(d.pop("kunde_json") or "{}")
            d["kunde"] = kunde.get("name", "")
            pos = json.loads(d.pop("positionen_json") or "[]")
            text = pos[0]["beschreibung"].split(" – ")[1] if pos and " – " in pos[0].get("beschreibung", "") else ""
            d["rechnung_text"] = re.sub(r"^(DJ[- ]?)?Tätigkeit\s+", "", text).strip()
            ort = json.loads(d.pop("veranstaltungsort_json") or "null") or {}
            d["ziel_name"] = ort.get("name") or ""
            d["rechnung_storniert"] = bool(d.pop("storniert_durch"))
            out.append(d)
        return out


def _fahrt_holen(fid):
    with db.connect() as con:
        r = con.execute("SELECT * FROM fahrten WHERE id = ?", (fid,)).fetchone()
        return _fahrt_zeile(r) if r else None


def fahrt_aktualisieren(inv_id, a, berechnen=True):
    """Automatische Fahrt zur Rechnung anlegen bzw. anpassen (nach dem Speichern einer Rechnung)."""
    inv = db.get_invoice(inv_id)
    if not inv or inv.get("storno_von"):
        return None
    with db.connect() as con:
        vorhanden = con.execute("SELECT * FROM fahrten WHERE rechnung_id = ? AND quelle IN ('auto', 'korrigiert')"
                                " ORDER BY id LIMIT 1", (inv_id,)).fetchone()
        if not inv.get("fahrt_erfassen"):
            con.execute("DELETE FROM fahrten WHERE rechnung_id = ? AND quelle IN ('auto', 'korrigiert')", (inv_id,))
            return None
        datum = next((p.get("lieferdatum") for p in inv["positionen"] if p.get("lieferdatum")), inv["datum"])
        ziel, start = zieladresse(inv), startadresse(a)
        anlass = f"Rechnung {inv['nummer']}"
        if vorhanden:
            neu_berechnen = vorhanden["quelle"] == "auto" and (vorhanden["ziel"] != ziel or vorhanden["start"] != start)
            con.execute("UPDATE fahrten SET datum = ?, anlass = ?, ziel = ?, start = ?" + (", km_einfach = NULL, fehler = NULL" if neu_berechnen else "")
                        + " WHERE id = ?", (datum, anlass, ziel, start, vorhanden["id"]))
            fid = vorhanden["id"]
        else:
            fid = con.execute("INSERT INTO fahrten (rechnung_id, datum, anlass, start, ziel, km_satz, quelle) VALUES (?, ?, ?, ?, ?, ?, 'auto')",
                              (inv_id, datum, anlass, start, ziel, float(a.get("km_satz") or 0.30))).lastrowid
    if berechnen and a.get("kartendienst"):
        _im_hintergrund(offene_berechnen, [fid])
    return fid


def fahrten_der_rechnung_entfernen(inv_id):
    """Rechnung wird gelöscht: automatische Fahrt entfernen, von Hand ergänzte behalten (ohne Bezug)."""
    with db.connect() as con:
        con.execute("DELETE FROM fahrten WHERE rechnung_id = ? AND quelle IN ('auto', 'korrigiert')", (inv_id,))
        con.execute("UPDATE fahrten SET rechnung_id = NULL WHERE rechnung_id = ?", (inv_id,))


_berechnung = threading.Lock()


def offene_berechnen(ids=None):
    """Fahrten ohne Kilometer über den Kartendienst berechnen (nur wenn eingeschaltet)."""
    if not _einstellungen().get("kartendienst"):
        return 0
    with _berechnung:
        with db.connect() as con:
            sql = ("SELECT id, start, ziel FROM fahrten WHERE km_einfach IS NULL AND CAST(substr(datum, 1, 4) AS INTEGER)"
                   " NOT IN (SELECT jahr FROM jahresabschluss WHERE geoeffnet_am IS NULL)")
            rows = [dict(r) for r in con.execute(sql + (f" AND id IN ({','.join('?' * len(ids))})" if ids else ""), ids or ())]
        fertig = 0
        for f in rows:
            try:
                km, fehler = strecken.strecke_km(f["start"], f["ziel"], _ssl()), None
            except strecken.StreckenFehler as e:
                km, fehler = None, str(e)
            except Exception as e:   # Unerwartetes darf den Hintergrund-Thread nicht lautlos beenden („wird berechnet …“ für immer)
                km, fehler = None, f"Berechnung fehlgeschlagen ({type(e).__name__})"
            try:
                with db.connect() as con:
                    con.execute("UPDATE fahrten SET km_einfach = ?, fehler = ? WHERE id = ?", (km, fehler, f["id"]))
            except sqlite3.IntegrityError as e:   # Jahr wurde inzwischen abgeschlossen
                if not db.ist_gesperrt_fehler(e):
                    raise
                continue
            fertig += km is not None
        return fertig


@bp.get("/api/fahrten")
def fahrten_api_liste():
    jahr = request.args.get("jahr")
    a = _einstellungen()
    liste_ = fahrten_liste(jahr if jahr and jahr.isdigit() else None)
    # Offene Fahrten ohne laufende Berechnung (Kartendienst später eingeschaltet, App neu gestartet …) → jetzt anstoßen
    zu_jahre = db.abgeschlossene_jahre()
    offen = [f["id"] for f in liste_ if f["km_einfach"] is None and not f["fehler"] and int(f["datum"][:4]) not in zu_jahre]
    if offen and a.get("kartendienst") and not _berechnung.locked():
        _im_hintergrund(offene_berechnen, offen)
        liste_ = fahrten_liste(jahr if jahr and jahr.isdigit() else None)
    ohne = []
    if jahr and jahr.isdigit():
        with db.connect() as con:
            mit = {r[0] for r in con.execute("SELECT rechnung_id FROM fahrten WHERE rechnung_id IS NOT NULL")}
            ohne = [{"id": r["id"], "nummer": r["nummer"], "kunde": json.loads(r["kunde_json"]).get("name", "")}
                    for r in con.execute("SELECT id, nummer, kunde_json FROM rechnungen WHERE datum LIKE ? AND storno_von IS NULL"
                                         " AND fahrt_erfassen = 0 ORDER BY nummer", (f"{jahr}%",)) if r["id"] not in mit]
    zu = db.abgeschlossene_jahre()
    for f in liste_:
        f["gesperrt"] = int(f["datum"][:4]) in zu
    fz = einstellungen_im_jahr(jahr, a).get("fahrzeug") if jahr and jahr.isdigit() else a.get("fahrzeug")
    return jsonify({"fahrten": liste_, "ohne_fahrt": ohne, "fahrzeug": fz, "km_satz": a.get("km_satz"),
                    "start": startadresse(a), "kartendienst": bool(a.get("kartendienst"))})


def _fahrt_werte(d):
    fehler, w = [], {}
    if "datum" in d:
        w["datum"] = (d.get("datum") or "").strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", w["datum"]):
            fehler.append("Bitte ein Datum angeben")
    for k in ("anlass", "ziel", "start"):
        if k in d:
            w[k] = (d.get(k) or "").strip()
    if "km_einfach" in d:
        v = d.get("km_einfach")
        if v in (None, ""):
            w["km_einfach"] = None
        else:
            try:
                w["km_einfach"] = round(float(str(v).replace(",", ".")), 1)
                if not 0 <= w["km_einfach"] <= 2000:
                    fehler.append("Kilometer zwischen 0 und 2000")
            except ValueError:
                fehler.append("Kilometer müssen eine Zahl sein")
    if "hin_zurueck" in d:
        w["hin_zurueck"] = int(bool(d.get("hin_zurueck")))
    if "rechnung_id" in d:
        w["rechnung_id"] = int(d["rechnung_id"]) if str(d.get("rechnung_id") or "").isdigit() else None
    return w, fehler


@bp.post("/api/fahrten")
def fahrt_anlegen():
    """Fahrt von Hand ergänzen (z. B. Aufbau am Vortag). Ohne km und mit Kartendienst wird berechnet."""
    a = _einstellungen()
    w, fehler = _fahrt_werte(_daten())
    if not w.get("ziel"):
        fehler.append("Bitte ein Ziel angeben")
    if fehler:
        return _fehler("; ".join(fehler))
    w.setdefault("start", startadresse(a))
    w.setdefault("hin_zurueck", 1)
    w["km_satz"], w["quelle"] = float(a.get("km_satz") or 0.30), "hand"
    with db.connect() as con:
        fid = con.execute(f"INSERT INTO fahrten ({', '.join(w)}) VALUES ({', '.join('?' * len(w))})", list(w.values())).lastrowid
    if w.get("km_einfach") is None and a.get("kartendienst"):
        offene_berechnen([fid])
    return jsonify(_fahrt_holen(fid)), 201


@bp.put("/api/fahrten/<int:fid>")
def fahrt_aendern(fid):
    alt = _fahrt_holen(fid) or abort(404)
    w, fehler = _fahrt_werte(_daten())
    if fehler:
        return _fehler("; ".join(fehler))
    if alt["quelle"] == "auto" and "km_einfach" in w and w["km_einfach"] != alt["km_einfach"]:
        w["quelle"] = "korrigiert"   # von Hand geändert → bleibt beim erneuten Speichern der Rechnung erhalten
    if w:
        with db.connect() as con:
            con.execute(f"UPDATE fahrten SET {', '.join(k + ' = ?' for k in w)} WHERE id = ?", [*w.values(), fid])
    return jsonify(_fahrt_holen(fid))


@bp.delete("/api/fahrten/<int:fid>")
def fahrt_loeschen(fid):
    """Fahrt entfernen. Gehört sie automatisch zu einer Rechnung, wird dort „Fahrt erfassen“ ausgeschaltet,
    damit sie nicht wieder angelegt wird."""
    f = _fahrt_holen(fid) or abort(404)
    with db.connect() as con:
        con.execute("DELETE FROM fahrten WHERE id = ?", (fid,))
        if f["rechnung_id"] and f["quelle"] in ("auto", "korrigiert"):
            con.execute("UPDATE rechnungen SET fahrt_erfassen = 0 WHERE id = ?", (f["rechnung_id"],))
    return "", 204


@bp.post("/api/fahrten/nachberechnen")
def fahrten_nachberechnen():
    """Fahrten für Rechnungen des Jahres anlegen, die noch keine haben (außer „Fahrt erfassen“ aus), und offene berechnen."""
    jahr = str(_daten().get("jahr") or date.today().year)
    a = _einstellungen()
    with db.connect() as con:
        ids = [r[0] for r in con.execute(
            "SELECT id FROM rechnungen WHERE datum LIKE ? AND storno_von IS NULL AND fahrt_erfassen != 0"
            " AND id NOT IN (SELECT rechnung_id FROM fahrten WHERE rechnung_id IS NOT NULL)", (f"{jahr}%",))]
    for inv_id in ids:
        fahrt_aktualisieren(inv_id, a, berechnen=False)
    with db.connect() as con:
        offen = con.execute("SELECT COUNT(*) FROM fahrten WHERE km_einfach IS NULL").fetchone()[0]
    if a.get("kartendienst") and offen:
        _im_hintergrund(offene_berechnen)
    return jsonify({"angelegt": len(ids), "offen": offen, "kartendienst": bool(a.get("kartendienst"))})


@bp.get("/api/fahrten/vorschau")
def fahrt_vorschau():
    """Für den Editor: Entfernung zu einer Adresse (nur mit Kartendienst; meist aus dem Zwischenspeicher)."""
    a = _einstellungen()
    ziel = strecken.adresse_text({k: request.args.get(k, "") for k in ("strasse", "plz", "ort")})
    satz = float(a.get("km_satz") or 0.30)
    antwort = {"kartendienst": bool(a.get("kartendienst")), "fahrzeug": a.get("fahrzeug"), "km_satz": satz, "ziel": ziel}
    if not a.get("kartendienst") or not ziel:
        return jsonify(antwort)
    try:
        km = strecken.strecke_km(startadresse(a), ziel, _ssl())
        return jsonify(antwort | {"km_einfach": km, "km_gesamt": round(km * 2, 1), "betrag": round(km * 2 * satz, 2)})
    except strecken.StreckenFehler as e:
        return jsonify(antwort | {"fehler": str(e)})


# ======================= Anschaffungen (Abschreibung) =======================

COMPUTER = re.compile(r"(?i)laptop|notebook|macbook|computer|\bpc\b|imac|mac mini|tablet|ipad|monitor|drucker|software|lizenz")


def nutzungsdauer_vorschlag(text):
    """Vorschlag: Computer/Software 1 Jahr, sonstige Technik 7 Jahre (mit dem Steuerberater abstimmen)."""
    return 1 if COMPUTER.search(text or "") else 7


def _monat(iso):
    return int(iso[5:7]) if iso and len(iso) >= 7 else 1


def afa_plan(a):
    """Abschreibung je Jahr → [(jahr, betrag, restwert_ende)]. Linear, im ersten Jahr anteilig nach Monaten;
    Nutzungsdauer 1 Jahr = voll im Kaufjahr; im Abgangsjahr anteilig bis zum Abgangsmonat."""
    if a.get("restwert_start") is not None and a.get("start_jahr"):
        jahr, rest, nd = int(a["start_jahr"]), float(a["restwert_start"]), max(1, int(a.get("rest_nutzungsdauer") or 1))
        raten = [(jahr + i, 12) for i in range(nd)]
        basis = rest
    else:
        if not a.get("anschaffung_am") or not a.get("kosten"):
            return []
        jahr, basis, nd = int(a["anschaffung_am"][:4]), float(a["kosten"]), max(1, int(a.get("nutzungsdauer") or 1))
        rest = basis
        if nd == 1:
            raten = [(jahr, 12)]
        else:
            erste = 13 - _monat(a["anschaffung_am"])          # Monate im Kaufjahr (März → 10)
            monate, raten, j = nd * 12, [], jahr
            while monate > 0:
                m = min(12 if j != jahr else erste, monate)
                raten.append((j, m))
                monate -= m
                j += 1
    abgang_jahr = int(a["abgang_am"][:4]) if a.get("abgang_am") else None
    gesamt_monate = sum(m for _, m in raten)
    plan = []
    for i, (j, m) in enumerate(raten):
        if abgang_jahr and j > abgang_jahr:
            break
        if abgang_jahr and j == abgang_jahr:
            erstes = i == 0 and a.get("restwert_start") is None
            m = min(m, _monat(a["abgang_am"]) - ((13 - m) - 1 if erstes else 0))   # nur bis zum Abgangsmonat
        betrag = rest if i == len(raten) - 1 and not (abgang_jahr and j == abgang_jahr) else round(basis * m / gesamt_monate, 2)
        betrag = min(round(betrag, 2), round(rest, 2))
        rest = round(rest - betrag, 2)
        plan.append((j, betrag, rest))
        if abgang_jahr and j == abgang_jahr:
            break
    return plan


def anlage_im_jahr(a, jahr):
    """Werte für ein Jahr: Wert am Jahresanfang bzw. Zugang, Abschreibung, Restwert am Jahresende, Abgang."""
    jahr = int(jahr)
    plan = afa_plan(a)
    vorjahre = [r for j, _, r in plan if j < jahr]
    if a.get("restwert_start") is not None and a.get("start_jahr"):
        anfang = float(a["restwert_start"]) if jahr == int(a["start_jahr"]) else (vorjahre[-1] if vorjahre else 0.0)
    else:
        kaufjahr = int((a.get("anschaffung_am") or "0")[:4])
        anfang = float(a.get("kosten") or 0) if jahr == kaufjahr else (vorjahre[-1] if vorjahre else 0.0)
    afa = round(sum(b for j, b, _ in plan if j == jahr), 2)
    ende = next((r for j, _, r in plan if j == jahr), vorjahre[-1] if vorjahre else anfang)
    abgang = bool(a.get("abgang_am")) and a["abgang_am"][:4] == str(jahr)
    return {"afa": afa, "restwert_anfang": round(anfang, 2), "restwert_ende": 0.0 if abgang else round(ende, 2),
            "abgang_restwert": round(ende, 2) if abgang else 0.0,
            "abgang_erloes": round(float(a.get("abgang_erloes") or 0), 2) if abgang else 0.0}


def anlagen_liste(jahr=None):
    with db.connect() as con:
        rows = [dict(r) for r in con.execute(
            "SELECT an.*, au.lieferant AS ausgabe_lieferant, au.beleg_datei IS NOT NULL AS ausgabe_mit_beleg FROM anlagen an"
            " LEFT JOIN ausgaben au ON au.id = an.ausgabe_id WHERE COALESCE(au.status, '') != 'papierkorb' ORDER BY COALESCE(an.anschaffung_am, an.start_jahr || '-01-01') DESC, an.id DESC")]
    if not jahr:
        return rows
    out = []
    for a in rows:
        kauf = int((a.get("anschaffung_am") or f"{a.get('start_jahr') or 0}")[:4] or 0)
        abgang = int(a["abgang_am"][:4]) if a.get("abgang_am") else 9999
        if kauf <= int(jahr) <= abgang:
            out.append(a | anlage_im_jahr(a, jahr) | {"plan": afa_plan(a)})
    return out


def _anlage_werte(d):
    fehler, w = [], {}
    for k in ("bezeichnung", "notiz"):
        if k in d:
            w[k] = (d.get(k) or "").strip()
    for k in ("anschaffung_am", "abgang_am"):
        if k in d:
            w[k] = (d.get(k) or "").strip() or None
            if w[k] and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", w[k]):
                fehler.append(f"Ungültiges Datum: {w[k]}")
    for k in ("kosten", "restwert_start", "abgang_erloes"):
        if k in d:
            v = d.get(k)
            try:
                w[k] = None if v in (None, "") else round(float(str(v).replace(".", "").replace(",", ".") if "," in str(v) else v), 2)
            except ValueError:
                fehler.append(f"„{k}“ muss ein Betrag sein")
    for k in ("nutzungsdauer", "start_jahr", "rest_nutzungsdauer"):
        if k in d:
            v = d.get(k)
            w[k] = int(v) if str(v or "").strip().isdigit() else None
    return w, fehler


def _anlage_pruefen(a):
    if not a.get("bezeichnung"):
        return "Bitte eine Bezeichnung angeben"
    if a.get("restwert_start") is not None:
        if not a.get("start_jahr") or not a.get("rest_nutzungsdauer"):
            return "Bei übernommenem Restwert bitte Jahr und verbleibende Nutzungsdauer angeben"
    elif not (a.get("anschaffung_am") and a.get("kosten") and a.get("nutzungsdauer")):
        return "Bitte Kaufdatum, Kosten und Nutzungsdauer angeben"
    if a.get("abgang_am") and a.get("anschaffung_am") and a["abgang_am"] < a["anschaffung_am"]:
        return "Der Abgang kann nicht vor dem Kauf liegen"
    return None


@bp.get("/api/anlagen")
def anlagen_api():
    jahr = request.args.get("jahr")
    return jsonify(anlagen_sperre(anlagen_liste(jahr if jahr and jahr.isdigit() else None)))


def anlagen_sperre(anlagen, zu=None):
    """„gesperrt“: Kauf und Abschreibung nicht mehr änderbar (ein abgeschlossenes Jahr liegt ab dem Kauf);
    „abgang_gesperrt“: auch Verkauf/Verschrottung nicht (abgeschlossenes Jahr ab dem Abgang)."""
    zu = db.abgeschlossene_jahre() if zu is None else zu
    for a in anlagen:
        start = a.get("start_jahr") or int((a.get("anschaffung_am") or "0")[:4] or 0)
        a["gesperrt"] = any(j >= start for j in zu) if start else False
        abgang = int(a["abgang_am"][:4]) if a.get("abgang_am") else None
        a["abgang_gesperrt"] = bool(abgang) and any(j >= abgang for j in zu)
    return anlagen


@bp.post("/api/anlagen")
def anlage_anlegen():
    w, fehler = _anlage_werte(_daten())
    fehler_text = "; ".join(fehler) or _anlage_pruefen(w)
    if fehler_text:
        return _fehler(fehler_text)
    with db.connect() as con:
        aid = con.execute(f"INSERT INTO anlagen ({', '.join(w)}) VALUES ({', '.join('?' * len(w))})", list(w.values())).lastrowid
        r = dict(con.execute("SELECT * FROM anlagen WHERE id = ?", (aid,)).fetchone())
    return jsonify(r | {"plan": afa_plan(r)}), 201


@bp.put("/api/anlagen/<int:aid>")
def anlage_aendern(aid):
    with db.connect() as con:
        alt = con.execute("SELECT * FROM anlagen WHERE id = ?", (aid,)).fetchone() or abort(404)
    if _im_papierkorb(alt["ausgabe_id"]):
        return _fehler(LIEGT_IM_PAPIERKORB, 409)
    w, fehler = _anlage_werte(_daten())
    fehler_text = "; ".join(fehler) or _anlage_pruefen(dict(alt) | w)
    if fehler_text:
        return _fehler(fehler_text)
    with db.connect() as con:
        if w:
            con.execute(f"UPDATE anlagen SET {', '.join(k + ' = ?' for k in w)} WHERE id = ?", [*w.values(), aid])
        r = dict(con.execute("SELECT * FROM anlagen WHERE id = ?", (aid,)).fetchone())
    return jsonify(r | {"plan": afa_plan(r)})


@bp.delete("/api/anlagen/<int:aid>")
def anlage_loeschen(aid):
    with db.connect() as con:
        a = con.execute("SELECT * FROM anlagen WHERE id = ?", (aid,)).fetchone() or abort(404)
        if a["ausgabe_id"]:
            return _fehler("Dieses Gerät stammt aus einer Ausgabe – bitte dort die Kategorie ändern oder die Ausgabe löschen (kommt dann in den Papierkorb).", 409)
        con.execute("DELETE FROM anlagen WHERE id = ?", (aid,))
    return "", 204


def anlage_zur_ausgabe(aid):
    """Ausgabe der Kategorie „Anschaffung über 800 €“ → Gerät im Anlagenverzeichnis anlegen bzw. abgleichen;
    andere Kategorie → automatisch angelegtes Gerät wieder entfernen."""
    a = holen(aid)
    if not a or a["status"] != "ok":
        return
    with db.connect() as con:
        vorhanden = con.execute("SELECT id FROM anlagen WHERE ausgabe_id = ?", (aid,)).fetchone()
        if a["kategorie"] != "anschaffung":
            if vorhanden:
                con.execute("DELETE FROM anlagen WHERE id = ?", (vorhanden["id"],))
                con.execute("UPDATE ausgaben SET anlage_id = NULL WHERE id = ?", (aid,))
            return
        a_ein = einstellungen_im_jahr((a["bezahlt_am"] or a["belegdatum"] or "0")[:4])
        kosten = a["betrag"] or 0
        if not a_ein.get("kleinunternehmer") and a.get("ust_satz"):
            kosten = round(kosten / (1 + a["ust_satz"] / 100), 2)    # Umsatzsteuerpflichtige schreiben netto ab
        bezeichnung = a["beschreibung"] or a["lieferant"]
        datum = a["bezahlt_am"] or a["belegdatum"]
        if vorhanden:
            con.execute("UPDATE anlagen SET kosten = ?, anschaffung_am = ? WHERE id = ?", (kosten, datum, vorhanden["id"]))
        else:
            nid = con.execute("INSERT INTO anlagen (bezeichnung, anschaffung_am, kosten, nutzungsdauer, ausgabe_id) VALUES (?, ?, ?, ?, ?)",
                              (bezeichnung, datum, kosten, nutzungsdauer_vorschlag(f"{bezeichnung} {a['lieferant']}"), aid)).lastrowid
            con.execute("UPDATE ausgaben SET anlage_id = ? WHERE id = ?", (nid, aid))


# ======================= Kleinunternehmer-Grenzen (§ 19 UStG, seit 2025) =======================

KU_GRENZE_VORJAHR = 25000.0     # Umsatz im Vorjahr höchstens 25.000 € …
KU_GRENZE_JAHR = 100000.0       # … und im laufenden Jahr höchstens 100.000 € (Überschreiten → sofort steuerpflichtig)


_euro = formate.euro


def _zahlungen(rechnungen, jahr):
    """Vereinnahmte Entgelte (netto) aus Rechnungen eines Jahres → [(datum, betrag)]; Erstattungen (Storno) negativ."""
    jahr = str(jahr)
    out = []
    for r in rechnungen:
        for datum, brutto, netto in buchungen(r, rechnungen):
            if datum.startswith(jahr):
                out.append((datum, netto))
    return sorted(out)


def buchungen(r, rechnungen):
    """Geldbewegungen einer Rechnung → [(datum, brutto, netto)]. Seit 1.17 mit Teilzahlungen: jede Zahlung zählt
    an ihrem Tag. Eine Stornorechnung erstattet, was auf die stornierte Rechnung schon gezahlt war (negativ)."""
    netto = sum(float(p.get("preis") or 0) for p in r["positionen"])
    gesamt = float(r["gesamt"] or 0)
    anteil = (netto / gesamt) if gesamt else 1.0
    if r.get("storno_von"):
        orig = next((x for x in rechnungen if x["id"] == r["storno_von"]), None)
        gezahlt = sum(b for _, b in db.eingaenge(orig)) if orig else 0.0
        if not gezahlt:
            return []                      # unbezahlte Rechnung storniert → keine Geldbewegung
        if abs(gezahlt + gesamt) < 0.01:   # voll bezahlt: ganze Stornorechnung
            return [(r["datum"], gesamt, netto)]
        return [(r["datum"], -gezahlt, -gezahlt * anteil)]
    return [(d, b, b * anteil) for d, b in db.eingaenge(r)]


def _feiern_text(liste):
    return "der gebuchten Feier" if len(liste) == 1 else f"den {len(liste)} gebuchten Feiern"


def kleinunternehmer_grenzen(jahr, a=None, rechnungen=None, heute=None, feiern=None):
    """Stand gegenüber den Grenzen der Kleinunternehmerregelung. Umsatz = vereinnahmte Entgelte aus Rechnungen
    (nach Zahlungseingang, wie in der EÜR; ohne sonstige Einnahmen und Geräteverkäufe). Nur für Kleinunternehmer.
    Seit 1.28 mit Vorschau: gebuchte Feiern des Jahres (Verträge, angenommene Angebote) ohne Rechnung zählen mit."""
    a = a or _einstellungen()
    if not a.get("kleinunternehmer"):
        return None
    rechnungen = rechnungen if rechnungen is not None else db.list_invoices()
    heute = heute or date.today()
    jahr = int(jahr)
    zahlungen = _zahlungen(rechnungen, jahr)
    umsatz = _r2(sum(b for _, b in zahlungen))
    vorjahr = _r2(sum(b for _, b in _zahlungen(rechnungen, jahr - 1)))
    offen = _r2(sum(sum(float(p.get("preis") or 0) for p in r["positionen"]) for r in rechnungen
                    if not r["bezahlt"] and not r.get("storno_von") and not r.get("storniert_durch")
                    and r["datum"].startswith(str(jahr))))
    laufend = jahr == heute.year
    gebucht_liste = []
    if laufend:
        if feiern is None:
            import kundenakte
            feiern = kundenakte.gebuchte_feiern(rechnungen)
        gebucht_liste = [f for f in feiern if f["feier"].startswith(str(jahr)) and f["betrag"] > 0]
    gebucht = _r2(sum(f["betrag"] for f in gebucht_liste))
    erwartet = _r2(umsatz + offen + gebucht)
    tag = heute.timetuple().tm_yday
    tage = 366 if jahr % 4 == 0 and (jahr % 100 or jahr % 400 == 0) else 365
    hochrechnung = _r2(umsatz / tag * tage) if laufend and tag >= 60 and umsatz > 0 else None
    gruendungsjahr = not any(r["datum"] < f"{jahr}-01-01" for r in rechnungen)   # vorher keine Rechnungen in der App
    ueber_100_am = None
    summe = 0.0
    for d, b in zahlungen:
        summe += b
        if summe > KU_GRENZE_JAHR:
            ueber_100_am = d
            break

    h = []   # (stufe, text) – stufe: rot | gelb | info | ok
    naechstes = jahr + 1
    if vorjahr > KU_GRENZE_VORJAHR and not gruendungsjahr:
        h.append(("rot", f"Umsatz {jahr - 1}: {_euro(vorjahr)} – mehr als 25.000 €. Damit gilt die Kleinunternehmerregelung "
                         f"für {jahr} nicht: Rechnungen müssen Umsatzsteuer ausweisen (⚙ Einstellungen). Bitte mit dem Steuerberater klären."))
    if ueber_100_am:
        h.append(("rot", f"Seit {ueber_100_am[8:10]}.{ueber_100_am[5:7]}.{ueber_100_am[:4]} mehr als 100.000 € Umsatz in {jahr} – "
                         "ab diesem Umsatz besteht sofort Umsatzsteuerpflicht. Bitte umgehend mit dem Steuerberater klären."))
    elif umsatz >= 0.8 * KU_GRENZE_JAHR:
        h.append(("gelb", f"Umsatz {jahr} schon {_euro(umsatz)} – ab mehr als 100.000 € im Jahr besteht sofort Umsatzsteuerpflicht."))
    if gruendungsjahr and umsatz > KU_GRENZE_VORJAHR and not ueber_100_am:
        h.append(("gelb", f"Ist {jahr} dein Gründungsjahr? Dann liegt die Grenze schon bei 25.000 € – mit dem Umsatz, "
                          "der sie überschreitet, wird man umsatzsteuerpflichtig. Bitte mit dem Steuerberater klären."))
    if umsatz > KU_GRENZE_VORJAHR:
        h.append(("gelb", f"Umsatz {jahr}: {_euro(umsatz)} – mehr als 25.000 €. Für {naechstes} gilt die Kleinunternehmerregelung "
                          f"dann nicht mehr: ab 1.1.{naechstes} Rechnungen mit Umsatzsteuer. Bitte mit dem Steuerberater klären."))
    elif laufend and umsatz + offen > KU_GRENZE_VORJAHR:
        h.append(("gelb", f"Mit den offenen Rechnungen ({_euro(offen)}) käme der Umsatz {jahr} auf {_euro(umsatz + offen)} – "
                          f"über 25.000 €. Dann gilt die Kleinunternehmerregelung für {naechstes} nicht mehr."))
    elif laufend and erwartet > KU_GRENZE_VORJAHR:
        h.append(("gelb", f"Mit {_feiern_text(gebucht_liste)} ({_euro(gebucht)}) kommst du {jahr} auf rund {_euro(erwartet)} – "
                          f"über 25.000 €. Dann gilt die Kleinunternehmerregelung für {naechstes} nicht mehr. "
                          "Rechtzeitig mit dem Steuerberater sprechen – den Umstieg kannst du unten unter „Umsatzsteuer“ vormerken."))
    elif laufend and gebucht and erwartet >= 0.8 * KU_GRENZE_VORJAHR:
        h.append(("info", f"Mit {_feiern_text(gebucht_liste)} ({_euro(gebucht)}) kommst du {jahr} auf rund {_euro(erwartet)} – "
                          f"noch {_euro(KU_GRENZE_VORJAHR - erwartet)} bis 25.000 €."))
    elif laufend and hochrechnung and hochrechnung > KU_GRENZE_VORJAHR:
        h.append(("info", f"Grobe Hochrechnung für {jahr}: rund {_euro(round(hochrechnung, -2))} – über 25.000 €. "
                          f"Bleibt es dabei, gilt die Kleinunternehmerregelung für {naechstes} nicht mehr."))
    elif laufend and umsatz >= 0.8 * KU_GRENZE_VORJAHR:
        h.append(("info", f"Noch {_euro(KU_GRENZE_VORJAHR - umsatz)} bis 25.000 € Umsatz in {jahr}."))
    if not h:
        h.append(("ok", f"Umsatz {jahr} unter den Grenzen der Kleinunternehmerregelung."))
    rang = {"rot": 3, "gelb": 2, "info": 1, "ok": 0}
    return {"jahr": jahr, "umsatz": umsatz, "vorjahr": vorjahr, "offen": offen, "hochrechnung": hochrechnung,
            "gebucht": gebucht, "gebucht_anzahl": len(gebucht_liste), "erwartet": erwartet,
            "grenze_vorjahr": KU_GRENZE_VORJAHR, "grenze_jahr": KU_GRENZE_JAHR, "laufend": laufend,
            "gruendungsjahr": gruendungsjahr, "ueber_100_am": ueber_100_am,
            "stufe": max((s for s, _ in h), key=rang.get), "hinweise": [{"stufe": s, "text": t} for s, t in h]}


# ======================= EÜR (Einnahmen-Überschuss-Rechnung) =======================

def _r2(v):
    return round(v + 0.0, 2)


def _empfaenger_schluessel(name):
    return re.sub(r"[^\w]+", " ", (name or "").casefold()).strip()


def geschenke_im_jahr(ausgaben, ku):
    """Seit 1.23: Geschenke eines Jahres je Empfänger. Zählt brutto (Kleinunternehmer) bzw. netto; über 50 € im Jahr ist
    für diesen Empfänger nichts abziehbar. Ohne Empfänger zählt jedes Geschenk für sich (und fällt in der Prüfliste auf).
    → {"empfaenger": [{name, summe, anzahl, ueber}], "je_ausgabe": {id: True wenn nicht abziehbar}}"""
    gruppen = {}
    for x in ausgaben:
        if x["kategorie"] != "geschenke":
            continue
        brutto = (x["betrag"] or 0) * (1 - (x.get("privatanteil") or 0) / 100)
        wert = brutto / (1 + x["ust_satz"] / 100) if x.get("ust_satz") and not ku else brutto
        schl = _empfaenger_schluessel(x.get("geschenk_empfaenger")) or f"#{x['id']}"
        g = gruppen.setdefault(schl, {"name": x.get("geschenk_empfaenger") or "ohne Empfänger", "summe": 0.0, "ids": []})
        g["summe"] += wert
        g["ids"].append(x["id"])
    aus = {"empfaenger": [], "je_ausgabe": {}}
    for g in sorted(gruppen.values(), key=lambda g: -g["summe"]):
        ueber = round(g["summe"], 2) > GESCHENK_GRENZE
        aus["empfaenger"].append({"name": g["name"], "summe": _r2(g["summe"]), "anzahl": len(g["ids"]), "ueber": ueber})
        for i in g["ids"]:
            aus["je_ausgabe"][i] = ueber
    return aus


def euer(jahr, a=None):
    """EÜR eines Jahres: Einnahmen nach Zahlungseingang, Ausgaben nach Bezahlt-Datum, Fahrten, Abschreibung.
    Kleinunternehmer rechnen brutto; Umsatzsteuerpflichtige netto mit Umsatzsteuer/Vorsteuer als eigenen Zeilen."""
    a = einstellungen_im_jahr(jahr, a)
    jahr = str(jahr)
    ku = bool(a.get("kleinunternehmer"))
    monate = {m: {"einnahmen": 0.0, "ausgaben": 0.0} for m in range(1, 13)}

    # --- Einnahmen ---
    rechnungen = db.list_invoices()
    erloese = umsatzsteuer = 0.0
    anzahl = 0
    for r in rechnungen:
        b_jahr = [(d, b, n) for d, b, n in buchungen(r, rechnungen) if d.startswith(jahr)]   # seit 1.17 auch Teilzahlungen
        if not b_jahr:
            continue
        if not r.get("storno_von") and r["bezahlt"] and (r.get("bezahlt_am") or "").startswith(jahr):
            anzahl += 1
        for datum, brutto, netto in b_jahr:
            erloese += netto if not ku else brutto
            umsatzsteuer += 0 if ku else (brutto - netto if r.get("ust_satz") else 0.0)
            monate[int(datum[5:7])]["einnahmen"] += brutto
    with db.connect() as con:
        sonstige = [dict(x) for x in con.execute("SELECT * FROM einnahmen_sonstige WHERE datum LIKE ? ORDER BY datum", (f"{jahr}%",))]
    sonstige_summe = 0.0
    for e in sonstige:
        brutto = e["betrag"]
        netto = brutto / (1 + e["ust_satz"] / 100) if e.get("ust_satz") and not ku else brutto
        sonstige_summe += netto
        umsatzsteuer += brutto - netto
        monate[int(e["datum"][5:7])]["einnahmen"] += brutto

    # --- Anschaffungen: Abschreibung, Abgänge ---
    anlagen = anlagen_liste(jahr)
    afa = sum(x["afa"] for x in anlagen)
    abgang_restwert = sum(x["abgang_restwert"] for x in anlagen)
    abgang_erloes = sum(x["abgang_erloes"] for x in anlagen)
    monate[12]["ausgaben"] += afa + abgang_restwert
    monate[12]["einnahmen"] += abgang_erloes

    # --- Ausgaben ---
    kategorien = {k: 0.0 for k in KATEGORIEN}
    vorsteuer = 0.0
    with db.connect() as con:
        ausgaben = [dict(x) for x in con.execute(
            f"SELECT * FROM ausgaben WHERE status = 'ok' AND {AUS_JAHR} = ?", (str(jahr),))]
    nicht_abziehbar = {"bewirtung": 0.0, "geschenke": 0.0}       # seit 1.23
    geschenke = geschenke_im_jahr(ausgaben, ku)
    for x in ausgaben:
        brutto = (x["betrag"] or 0) * (1 - (x.get("privatanteil") or 0) / 100)
        if x["kategorie"] == "anschaffung":   # über die Abschreibung (netto) – die Vorsteuer zählt sofort (seit 1.28)
            if x.get("ust_satz") and not ku:
                vorsteuer += brutto - brutto / (1 + x["ust_satz"] / 100)
            continue
        netto = brutto / (1 + x["ust_satz"] / 100) if x.get("ust_satz") and not ku and x["kategorie"] != "ust" else brutto
        if x["kategorie"] == "bewirtung":     # 70 % abziehbar, die Vorsteuer voll
            ab = netto * BEWIRTUNG_ABZIEHBAR
            nicht_abziehbar["bewirtung"] += netto - ab
            netto, brutto = ab, ab + (brutto - netto)
        elif x["kategorie"] == "geschenke" and geschenke["je_ausgabe"].get(x["id"]):   # über 50 €: gar nichts abziehbar
            nicht_abziehbar["geschenke"] += brutto
            continue
        kategorien[x["kategorie"]] = kategorien.get(x["kategorie"], 0) + netto
        vorsteuer += brutto - netto
        tag = x["bezahlt_am"] or x["belegdatum"]
        monat = int(tag[5:7]) if tag[:4] == jahr else (12 if tag[:4] > jahr else 1)   # 10-Tage-Regel: anderes Jahr
        monate[monat]["ausgaben"] += brutto

    privat = a.get("fahrzeug", "privat") != "betrieb"
    fahrten = fahrten_liste(jahr)
    fahrtkosten = sum(f["betrag"] or 0 for f in fahrten) if privat else 0.0
    if privat:
        for f in fahrten:
            monate[int(f["datum"][5:7])]["ausgaben"] += f["betrag"] or 0

    zeilen_aus = [{"id": k, "name": KATEGORIEN[k][0], "euer": KATEGORIEN[k][1], "betrag": _r2(v)}
                  for k, v in kategorien.items() if v and k != "anschaffung"]
    for z in zeilen_aus:
        if z["id"] == "bewirtung" and nicht_abziehbar["bewirtung"]:
            z["hinweis"] = f"30 % ({_euro(nicht_abziehbar['bewirtung'])}) sind nicht abziehbar"
    if nicht_abziehbar["geschenke"]:
        z = next((z for z in zeilen_aus if z["id"] == "geschenke"), None)
        if not z:
            z = {"id": "geschenke", "name": KATEGORIEN["geschenke"][0], "euer": KATEGORIEN["geschenke"][1], "betrag": 0.0}
            zeilen_aus.append(z)
        z["hinweis"] = (f"{_euro(nicht_abziehbar['geschenke'])} nicht abziehbar – an "
                        + ", ".join(e["name"] for e in geschenke["empfaenger"] if e["ueber"]) + " ging mehr als 50 € im Jahr")
    if fahrtkosten:
        zeilen_aus.append({"id": "fahrten", "name": "Fahrten (Kilometerpauschale)", "euer": "Fahrten mit dem Privatfahrzeug", "betrag": _r2(fahrtkosten)})
    if afa:
        zeilen_aus.append({"id": "afa", "name": "Abschreibungen", "euer": "Absetzung für Abnutzung (AfA)", "betrag": _r2(afa)})
    if abgang_restwert:
        zeilen_aus.append({"id": "abgang", "name": "Restwert verkaufter/verschrotteter Geräte", "euer": "Restbuchwert ausgeschiedener Anlagegüter", "betrag": _r2(abgang_restwert)})
    if vorsteuer:
        zeilen_aus.append({"id": "vorsteuer", "name": "Gezahlte Vorsteuer", "euer": "Vorsteuerbeträge", "betrag": _r2(vorsteuer)})
    zeilen_aus.sort(key=lambda z: -z["betrag"])
    zeilen_ein = [z for z in (
        {"id": "rechnungen", "name": "Rechnungen (nach Zahlungseingang)" + ("" if ku else ", netto"), "betrag": _r2(erloese)},
        {"id": "sonstige", "name": "Sonstige Einnahmen", "betrag": _r2(sonstige_summe)},
        {"id": "abgang_erloes", "name": "Verkauf von Geräten", "betrag": _r2(abgang_erloes)},
        {"id": "umsatzsteuer", "name": "Vereinnahmte Umsatzsteuer", "betrag": _r2(umsatzsteuer)}) if z["betrag"] or z["id"] == "rechnungen"]
    einnahmen = _r2(sum(z["betrag"] for z in zeilen_ein))
    ausgaben_summe = _r2(sum(z["betrag"] for z in zeilen_aus))
    grenzen = kleinunternehmer_grenzen(jahr, a, rechnungen)
    grenzen_pruefliste = [{"stufe": "warn", "text": x["text"], "aktion": "grenzen"}
                          for x in (grenzen or {}).get("hinweise", []) if x["stufe"] in ("rot", "gelb")]
    return {"jahr": int(jahr), "kleinunternehmer": ku, "einnahmen": einnahmen, "ausgaben": ausgaben_summe,
            "gewinn": _r2(einnahmen - ausgaben_summe), "einnahmen_zeilen": zeilen_ein, "ausgaben_zeilen": zeilen_aus,
            "anzahl_rechnungen": anzahl, "fahrtkosten": _r2(fahrtkosten), "afa": _r2(afa), "sonstige": sonstige,
            "nicht_abziehbar": {k: _r2(v) for k, v in nicht_abziehbar.items()},
            "monate": [{"monat": m, "einnahmen": _r2(v["einnahmen"]), "ausgaben": _r2(v["ausgaben"])} for m, v in monate.items()],
            "pruefliste": pruefliste(jahr, a, rechnungen) + grenzen_pruefliste,
            "grenzen": grenzen}


def _pruefliste_123(jahr, a):
    """Seit 1.23: Bewirtung ohne Anlass/Personen, Geschenke ohne Empfänger bzw. über 50 € je Empfänger."""
    with db.connect() as con:
        aus = [dict(x) for x in con.execute(f"SELECT * FROM ausgaben WHERE status = 'ok' AND {AUS_JAHR} = ?"
                                            " AND kategorie IN ('bewirtung', 'geschenke')", (str(jahr),))]
    hinweise = []
    bew = [x for x in aus if x["kategorie"] == "bewirtung"
           and not ((x.get("bewirtung_anlass") or "").strip() and (x.get("bewirtung_personen") or "").strip())]
    if bew:
        hinweise.append({"stufe": "warn", "text": f"{len(bew)} Bewirtung{'en' if len(bew) > 1 else ''} ohne Anlass oder bewirtete "
                         "Personen – ohne diese Angaben erkennt das Finanzamt sie nicht an", "aktion": "ausgaben"})
    ohne = [x for x in aus if x["kategorie"] == "geschenke" and not (x.get("geschenk_empfaenger") or "").strip()]
    if ohne:
        hinweise.append({"stufe": "warn", "text": f"{len(ohne)} Geschenk{'e' if len(ohne) > 1 else ''} ohne Empfänger", "aktion": "ausgaben"})
    for e in geschenke_im_jahr(aus, bool(einstellungen_im_jahr(jahr, a).get("kleinunternehmer")))["empfaenger"]:
        if e["ueber"] and e["name"] != "ohne Empfänger":
            hinweise.append({"stufe": "info", "text": f"Geschenke an {e['name']}: {_euro(e['summe'])} – über 50 € im Jahr, "
                             "deshalb nicht abziehbar", "aktion": "ausgaben"})
    return hinweise


def pruefliste(jahr, a, rechnungen=None):
    """Hinweise vor dem Export: (stufe ok|warn|info, text, aktion)."""
    rechnungen = rechnungen if rechnungen is not None else db.list_invoices()
    jahr = str(jahr)
    p = []
    with db.connect() as con:
        neu = con.execute("SELECT COUNT(*) FROM ausgaben WHERE status = 'neu'").fetchone()[0]
        ohne_beleg, erwartet = con.execute("SELECT COUNT(*), COALESCE(SUM(beleg_erwartet), 0) FROM ausgaben WHERE status = 'ok'"
                                           f" AND beleg_datei IS NULL AND {AUS_JAHR} = ?", (str(jahr),)).fetchone()
        tank = con.execute("SELECT COUNT(*) FROM ausgaben WHERE status = 'ok' AND kategorie = 'fahrzeug'"
                           f" AND {AUS_JAHR} = ?", (str(jahr),)).fetchone()[0]
        km_fehlen = con.execute("SELECT COUNT(*) FROM fahrten WHERE km_einfach IS NULL AND datum LIKE ?", (f"{jahr}%",)).fetchone()[0]
    ohne_datum = [r for r in rechnungen if r["bezahlt"] and not r.get("bezahlt_am") and not r.get("storno_von")
                  and r["datum"][:4] in (jahr, str(int(jahr) - 1))]
    offen = [r for r in rechnungen if not r["bezahlt"] and not r.get("storno_von") and not r.get("storniert_durch") and r["datum"].startswith(jahr)]
    p.append(("warn", f"{neu} Beleg{'' if neu == 1 else 'e'} noch nicht geprüft", "ausgaben") if neu else ("ok", "Alle Belege geprüft", None))
    if ohne_datum:
        p.append(("warn", f"{len(ohne_datum)} bezahlte Rechnung{'' if len(ohne_datum) == 1 else 'en'} ohne Bezahlt-Datum – zählen erst, wenn das Datum nachgetragen ist", "bezahlt_am"))
    if km_fehlen:
        p.append(("warn", f"{km_fehlen} Fahrt{'' if km_fehlen == 1 else 'en'} ohne Kilometer", "fahrten"))
    if a.get("fahrzeug", "privat") != "betrieb":
        p.append(("warn", f"{tank} Ausgabe{'' if tank == 1 else 'n'} in der Kategorie „Fahrzeug“ – beim Privatfahrzeug dürfen Tankbelege usw. "
                          "nicht zusätzlich zur Kilometerpauschale angesetzt werden", "ausgaben") if tank else ("ok", "Keine Tankbelege (Privatfahrzeug)", None))
    if erwartet:
        p.append(("info", f"{erwartet} Beleg{'' if erwartet == 1 else 'e'} fehl{'t' if erwartet == 1 else 'en'} noch", "ohne_beleg"))
    if ohne_beleg - erwartet:
        p.append(("info", f"{ohne_beleg - erwartet} Ausgabe{'' if ohne_beleg - erwartet == 1 else 'n'} ohne Beleg – mit Notiz", None))
    if offen:
        p.append(("info", f"{len(offen)} Rechnung{'' if len(offen) == 1 else 'en'} des Jahres noch offen – zählen erst bei Zahlung", None))
    if not a.get("kleinunternehmer"):
        p.append(("info", "Umsatzsteuer-Zahlungen an das Finanzamt bitte als Ausgabe (Kategorie „Umsatzsteuer an das Finanzamt“) erfassen", None))
    return [{"stufe": s, "text": t, "aktion": x} for s, t, x in p] + _pruefliste_123(jahr, a)


def jahre(heute=None):
    """Auswahl für alle Jahresmenüs, neuestes zuerst: lückenlos vom ältesten Jahr im Bestand (mindestens drei zurück)
    bis heute. Ausreißer durch vertippte Daten (vor 2000, Zukunft) einzeln – sonst kommt man nicht zum Korrigieren hin."""
    aktuell = (heute or date.today()).year
    with db.connect() as con:
        werte = [r[0] for r in con.execute(
            f"SELECT {AUS_JAHR} FROM ausgaben WHERE status != 'papierkorb'"
            " UNION SELECT datum FROM rechnungen UNION SELECT bezahlt_am FROM rechnungen"
            " UNION SELECT datum FROM fahrten UNION SELECT datum FROM einnahmen_sonstige")]
    for a in anlagen_liste():               # ohne Anlagen aus dem Papierkorb
        werte += [a.get("anschaffung_am"), a.get("start_jahr"), a.get("abgang_am")]
    da = {int(m[0]) for w in werte if (m := re.match(r"[1-9]\d{3}(?=-|$)", str(w or "")))}
    beginn = min([aktuell - 3, *(j for j in da if j >= 2000)])
    return sorted(da | set(range(beginn, aktuell + 1)), reverse=True)


@bp.get("/api/finanzen/jahre")
def jahre_api():
    return jsonify(jahre())


@bp.get("/api/finanzen/euer")
def euer_api():
    jahr = request.args.get("jahr") or str(date.today().year)
    if not jahr.isdigit():
        abort(400)
    import abschluss   # zur Laufzeit (abschluss bindet dieses Modul ein)
    import checkliste
    import iab
    e = euer(jahr)
    # iab (seit 1.26) bewusst nicht in euer(): die EÜR abgeschlossener Jahre bleibt so, wie sie festgehalten wurde
    return jsonify(e | {"abschluss": abschluss.status(jahr), "checkliste": checkliste.punkte(jahr, e), "iab": iab.im_jahr(jahr)})


@bp.get("/api/finanzen/ohne-bezahltdatum")
def ohne_bezahltdatum():
    return jsonify([{"id": r["id"], "nummer": r["nummer"], "datum": r["datum"], "kunde": r["kunde"].get("name", ""), "gesamt": r["gesamt"]}
                    for r in db.list_invoices() if r["bezahlt"] and not r.get("bezahlt_am") and not r.get("storno_von")])


@bp.post("/api/finanzen/bezahlt-am-rechnungsdatum")
def bezahlt_am_aus_rechnungsdatum():
    """Alle bezahlten Rechnungen ohne Bezahlt-Datum bekommen ihr Rechnungsdatum (z. B. nach einem Import)."""
    with db.connect() as con:
        n = con.execute("UPDATE rechnungen SET bezahlt_am = datum WHERE bezahlt = 1 AND bezahlt_am IS NULL"
                        " AND storno_von IS NULL AND CAST(substr(datum, 1, 4) AS INTEGER)"
                        " NOT IN (SELECT jahr FROM jahresabschluss WHERE geoeffnet_am IS NULL)").rowcount
    return jsonify({"anzahl": n})


@bp.put("/api/rechnungen/<int:inv_id>/bezahlt_am")
def bezahlt_am_setzen(inv_id):
    d = (_daten().get("bezahlt_am") or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
        return _fehler("Bitte ein Datum angeben")
    with db.connect() as con:
        alt = con.execute("SELECT bezahlt_am FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
        if not con.execute("UPDATE rechnungen SET bezahlt_am = ? WHERE id = ? AND bezahlt = 1", (d, inv_id)).rowcount:
            return _fehler("Nur bei bezahlten Rechnungen möglich", 404)
    if alt and alt[0] != d:
        db.verlauf_eintragen(inv_id, "geaendert", f"Zahlungsdatum {formate.datum(alt[0]) or '–'} → {formate.datum(d)}")
    return "", 204


@bp.get("/api/einnahmen")
def einnahmen_liste():
    jahr = request.args.get("jahr") or str(date.today().year)
    zu = db.abgeschlossene_jahre()
    with db.connect() as con:
        return jsonify([dict(x) | {"gesperrt": int(x["datum"][:4]) in zu}
                        for x in con.execute("SELECT * FROM einnahmen_sonstige WHERE datum LIKE ? ORDER BY datum DESC", (f"{jahr}%",))])


@bp.post("/api/einnahmen")
def einnahme_anlegen():
    d = _daten()
    datum, text = (d.get("datum") or "").strip(), (d.get("beschreibung") or "").strip()
    try:
        betrag = round(float(str(d.get("betrag")).replace(".", "").replace(",", ".") if "," in str(d.get("betrag")) else d.get("betrag")), 2)
    except (TypeError, ValueError):
        return _fehler("Bitte einen Betrag angeben")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", datum) or not text:
        return _fehler("Bitte Datum und Beschreibung angeben")
    satz = float(d["ust_satz"]) if str(d.get("ust_satz") or "").replace(".", "").isdigit() else None
    with db.connect() as con:
        eid = con.execute("INSERT INTO einnahmen_sonstige (datum, beschreibung, betrag, ust_satz) VALUES (?, ?, ?, ?)",
                          (datum, text, betrag, satz)).lastrowid
    return jsonify({"id": eid}), 201


@bp.delete("/api/einnahmen/<int:eid>")
def einnahme_loeschen(eid):
    with db.connect() as con:
        con.execute("DELETE FROM einnahmen_sonstige WHERE id = ?", (eid,))
    return "", 204


# ======================= Export für den Steuerberater =======================

def _csv(zeilen):
    import csv
    import io
    buf = io.StringIO()
    csv.writer(buf, delimiter=";").writerows([[_zelle(x) for x in z] for z in zeilen])
    return "﻿" + buf.getvalue()           # BOM: Excel erkennt Umlaute


def _zelle(x):
    """Text von Fremden (Mail, E-Rechnung) darf in Excel keine Formel werden. Zahlen wie -12,00 bleiben Zahlen."""
    if isinstance(x, str) and x[:1] in ("=", "+", "-", "@", "\t", "\r") and not re.fullmatch(r"-?\d+(?:,\d+)?", x):
        return "'" + x
    return x


_b = formate.komma


def export_finanzen(zf, jahr, a, mit_belegen=True):
    """EÜR, Einnahmen, Ausgaben, Fahrten, Anlagenverzeichnis als CSV und alle Ausgaben-Belege in die Export-ZIP."""
    a = einstellungen_im_jahr(jahr, a)
    e = euer(jahr, a)
    zeilen = [["Bereich", "Position", "Zuordnung Anlage EÜR", "Betrag (EUR)"]]
    zeilen += [["Betriebseinnahmen", z["name"], "", _b(z["betrag"])] for z in e["einnahmen_zeilen"]]
    zeilen.append(["Betriebseinnahmen", "Summe", "", _b(e["einnahmen"])])
    zeilen += [["Betriebsausgaben", z["name"], z.get("euer", ""), _b(z["betrag"])] for z in e["ausgaben_zeilen"]]
    zeilen.append(["Betriebsausgaben", "Summe", "", _b(e["ausgaben"])])
    zeilen += [[], ["Gewinn", "", "", _b(e["gewinn"])], [],
               [f"Erstellt mit DJ Office Studio am {date.today():%d.%m.%Y} – "
                f"{'Kleinunternehmer (brutto)' if e['kleinunternehmer'] else 'umsatzsteuerpflichtig (netto)'}; ohne Gewähr, bitte prüfen."]]
    zf.writestr(f"EUeR_{jahr}.csv", _csv(zeilen))

    ein = [["Zahlungsdatum", "Art", "Nummer / Beschreibung", "Kunde", "Betrag (EUR)"]]
    alle = db.list_invoices()
    zeilen_ein = []
    for r in alle:
        for datum, brutto, _n in buchungen(r, alle):
            if not datum.startswith(str(jahr)):
                continue
            art = ("Storno (Erstattung)" if r.get("storno_von")
                   else "Teilzahlung" if r.get("teilzahlungen") and abs(brutto - float(r["gesamt"])) >= 0.01 else "Rechnung")
            zeilen_ein.append([datum, art, r["nummer"], r["kunde"].get("name", ""), _b(brutto)])
    ein += sorted(zeilen_ein)
    ein += [[x["datum"], "Sonstige Einnahme", x["beschreibung"], "", _b(x["betrag"])] for x in e["sonstige"]]
    zf.writestr(f"Einnahmen_{jahr}.csv", _csv(ein))

    aus = [["Bezahlt am", "Belegdatum", "Lieferant", "Beschreibung", "Kategorie", "Betrag brutto (EUR)", "USt-Satz",
            "Privatanteil %", "Betrieblich (EUR)", "Beleg-Datei", "Notiz", "Betrag in Fremdwährung", "Währung", "EZB-Kurs (1 EUR =)"]]
    benutzt = set()
    with db.connect() as con:
        liste_ = [_zeile(x) for x in con.execute(f"SELECT * FROM ausgaben WHERE status = 'ok' AND {AUS_JAHR} = ?"
                                                 " ORDER BY COALESCE(bezahlt_am, belegdatum), id", (str(jahr),))]
    for x in liste_:
        datei = ""
        if x.get("beleg_datei") and mit_belegen:
            pfad = _beleg_pfad(x)
            if pfad:
                endung = ".xml" if x["beleg_typ"] == "xml" else os.path.splitext(x["beleg_name"] or x["beleg_datei"])[1].lower() or ".dat"
                stamm = _dateiname(f"{x['bezahlt_am'] or x['belegdatum']}_{x['lieferant']}_{_b(x['betrag'])}")
                datei, n = f"{stamm}{endung}", 2
                while datei in benutzt:
                    datei, n = f"{stamm}_{n}{endung}", n + 1
                benutzt.add(datei)
                zf.write(pfad, f"Belege/{datei}")
        betrieblich = (x["betrag"] or 0) * (1 - (x.get("privatanteil") or 0) / 100)
        aus.append([x["bezahlt_am"] or "", x["belegdatum"] or "", x["lieferant"], x["beschreibung"], x["kategorie_name"],
                    _b(x["betrag"]), f"{x['ust_satz']:g} %" if x.get("ust_satz") else "", f"{x.get('privatanteil') or 0:g}",
                    _b(betrieblich), datei, x.get("notiz") or "",
                    _b(x["betrag_original"]) if x.get("waehrung") and isinstance(x.get("betrag_original"), (int, float)) else "", x.get("waehrung") or "",
                    f"{x['kurs']:g}".replace(".", ",") if x.get("waehrung") and isinstance(x.get("kurs"), (int, float)) else ""])   # seit 1.18
    zf.writestr(f"Ausgaben_{jahr}.csv", _csv(aus))

    fa = [["Datum", "Anlass", "Kunde", "Start", "Ziel", "km einfach", "Hin und zurück", "km gesamt", "Satz (EUR/km)", "Betrag (EUR)", "Quelle"]]
    for f in sorted(fahrten_liste(jahr), key=lambda f: f["datum"]):
        fa.append([f["datum"], f["anlass"], f.get("kunde") or "", f["start"], f["ziel"], _b(f["km_einfach"]).replace(",00", ""),
                   "ja" if f["hin_zurueck"] else "nein", _b(f["km_gesamt"]).replace(",00", ""), _b(f["km_satz"]),
                   _b(f["betrag"]), {"auto": "automatisch", "korrigiert": "korrigiert", "hand": "von Hand"}.get(f["quelle"], f["quelle"])])
    if a.get("fahrzeug") == "betrieb":
        fa.append(["Hinweis: Betriebsfahrzeug – Fahrten nur als Nachweis, nicht als Ausgabe angesetzt."])
    zf.writestr(f"Fahrten_{jahr}.csv", _csv(fa))

    an = [["Gerät", "Kaufdatum", "Kosten (EUR)", "Nutzungsdauer (Jahre)", "Wert 1.1. bzw. Zugang (EUR)", f"Abschreibung {jahr} (EUR)",
           "Restwert 31.12. (EUR)", "Abgang am", "Restwert bei Abgang (EUR)", "Verkaufserlös (EUR)"]]
    for x in anlagen_liste(jahr):
        an.append([x["bezeichnung"], x.get("anschaffung_am") or f"(übernommen, Restwert 1.1.{x.get('start_jahr')})", _b(x.get("kosten")),
                   x.get("nutzungsdauer") or (f"noch {x.get('rest_nutzungsdauer')}" if x.get("rest_nutzungsdauer") else ""),
                   _b(x["restwert_anfang"]), _b(x["afa"]), _b(x["restwert_ende"]), x.get("abgang_am") or "",
                   _b(x["abgang_restwert"]) if x.get("abgang_am") else "", _b(x["abgang_erloes"]) if x.get("abgang_am") else ""])
    zf.writestr(f"Anlagenverzeichnis_{jahr}.csv", _csv(an))


# ---------- Paperless-ngx: Belege mit einem Tag abholen (nur per Knopf) ----------

import paperless  # noqa: E402

_pl_sperre = threading.Lock()
_pl_status = {"laeuft": False}


def _pl_zugang(d=None):
    """Adresse und Token – aus der Anfrage (Einstellungen noch nicht gespeichert) oder den gespeicherten Einstellungen."""
    a, d = _einstellungen(), d or {}
    url = paperless.adresse(d.get("url") if d.get("url") is not None else a.get("paperless_url"))
    token = (d.get("token") or "").strip() or a.get("paperless_token") or ""
    return url, token


def _pl_token_fuer(url, token, d):
    """Der gespeicherte Token geht nur an die gespeicherte Adresse – an jede andere nur ein frisch eingegebener."""
    if (d.get("token") or "").strip():
        return token
    return token if url == paperless.adresse(_einstellungen().get("paperless_url")) else ""


def _pl_https(url):
    return _ssl() if url.lower().startswith("https") else None


def _nur_scan(daten):
    return (daten[:5] == b"%PDF-" and belege.braucht_texterkennung("pdf", None, daten)
            and not belege.erechnungen("pdf", daten)[0])


def paperless_abholen():
    """Alle Dokumente mit dem Tag holen, die noch nicht übernommen sind (läuft im Hintergrund, Stand in _pl_status)."""
    st = _pl_status
    try:
        a = _einstellungen()
        url, token = _pl_zugang()
        tag = int(a.get("paperless_tag") or 0)
        if not url or not token or not tag:
            raise paperless.PaperlessFehler("Paperless ist noch nicht eingerichtet (⚙ Einstellungen → Paperless)")
        ssl_k = _pl_https(url)
        st["meldung"] = "Dokumente werden gesucht …"
        docs = paperless.dokumente(url, token, tag, ssl_k)
        with db.connect() as con:
            schon = {r[0] for r in con.execute("SELECT paperless_id FROM ausgaben WHERE paperless_id IS NOT NULL"
                                              " AND status != 'papierkorb'")}
            weg = {r[0] for r in con.execute("SELECT paperless_id FROM ausgaben WHERE paperless_id IS NOT NULL"
                                            " AND status = 'papierkorb' UNION SELECT paperless_id FROM ausgaben_geloescht"
                                            " WHERE paperless_id IS NOT NULL")} - schon
        offen = [d for d in docs if d["id"] not in schon and d["id"] not in weg]
        verworfen = sum(d["id"] in weg for d in docs)
        st.update(gesamt=len(offen), vorhanden=len(docs) - len(offen) - verworfen, verworfen=verworfen, meldung="")
        namen = paperless.korrespondenten(url, token, ssl_k) if offen else {}
        for d in offen:
            try:
                original = paperless.original_noetig(d)
                daten, name, _typ = paperless.herunterladen(url, token, d["id"], ssl_k, original=original)
                if original and _nur_scan(daten):   # Scan: die Archivfassung hat die Texterkennung von Paperless
                    daten, name, _typ = paperless.herunterladen(url, token, d["id"], ssl_k)
                name = name or d.get("original_file_name") or f"{d.get('title') or 'Paperless'}.pdf"
                datum = str(d.get("created_date") or d.get("created") or "")[:10] or None
                a_neu, vorhanden = beleg_aufnehmen(name, daten, {
                    "id": d["id"], "korrespondent": namen.get(d.get("correspondent")), "datum": datum,
                    "titel": (d.get("title") or "").strip() or None, "text": d.get("content") or ""})
                if a_neu:
                    st["neu"] += 1
                elif not vorhanden:     # endgültig gelöscht: Nummer merken, damit nicht jedes Mal heruntergeladen wird
                    with db.connect() as con:
                        con.execute("INSERT INTO ausgaben_geloescht (paperless_id) VALUES (?)", (d["id"],))
                    st["verworfen"] += 1
                else:   # gleicher Beleg schon von Hand hochgeladen → mit Paperless verknüpfen, damit er nicht erneut kommt
                    with db.connect() as con:
                        con.execute("UPDATE ausgaben SET paperless_id = ? WHERE id = ? AND paperless_id IS NULL", (d["id"], vorhanden))
                    st["verworfen" if _im_papierkorb(vorhanden) else "doppelt"] += 1
            except paperless.PaperlessFehler:
                raise
            except Exception as e:   # ein kaputtes Dokument hält den Rest nicht auf
                st["fehler"].append(f"{d.get('title') or d['id']} ({type(e).__name__})")
            st["fertig"] += 1
    except paperless.PaperlessFehler as e:
        st["abbruch"] = str(e)
    except Exception as e:
        st["abbruch"] = f"Abholen fehlgeschlagen ({type(e).__name__})"
    finally:
        st["laeuft"] = False
        _pl_sperre.release()


@bp.post("/api/paperless/abholen")
def paperless_abholen_start():
    if not _pl_sperre.acquire(blocking=False):
        return jsonify(_pl_status)
    _pl_status.clear()
    _pl_status.update(laeuft=True, gesamt=None, fertig=0, neu=0, doppelt=0, vorhanden=0, verworfen=0, fehler=[], abbruch=None,
                      meldung="Verbindung zu Paperless …")
    _im_hintergrund(paperless_abholen)
    return jsonify(_pl_status)


@bp.get("/api/paperless/abholen")
def paperless_abholen_stand():
    return jsonify(_pl_status)


@bp.post("/api/paperless/verbinden")
def paperless_verbinden():
    """Einstellungen: Verbindung prüfen und Tags laden. Ohne Adresse wird nach Paperless gesucht."""
    d = _daten()
    url, token = _pl_zugang(d)
    benutzer, passwort = (d.get("benutzer") or "").strip(), d.get("passwort") or ""
    versucht, gefunden, erster_fehler = [], None, None
    # Zuerst die eingetragene/gespeicherte Adresse; antwortet dort kein Paperless, wird gesucht (eine früher
    # automatisch gefundene, aber falsche Adresse blockiert so nichts). Gespeichert wird erst nach Erfolg.
    while True:
        if not url or (versucht and url in versucht):
            url, gefunden = paperless.suchen(ausser=versucht)
            if not url:
                return _fehler(erster_fehler or gefunden)
        versucht.append(url)
        if not paperless.erreichbar(url):
            erster_fehler = erster_fehler or f"Unter {url} antwortet kein Paperless."
            url = None
            continue
        try:
            neu = paperless.token_holen(url, benutzer, passwort, _pl_https(url)) if benutzer and passwort else None
            token = _pl_token_fuer(url, token, d)
            if not (neu or token):
                return jsonify({"url": url, "gefunden": gefunden, "tags": None,
                                "hinweis": f"{gefunden or 'Paperless erreichbar'} – jetzt mit Benutzername und Passwort anmelden."})
            tags = paperless.tags(url, neu or token, _pl_https(url))
        except paperless.PaperlessFehler as e:
            return _fehler(str(e))
        db.save_settings({"paperless_url": url} | ({"paperless_token": neu} if neu else {}))
        return jsonify({"url": url, "gefunden": gefunden, "token_gespeichert": bool(neu), "tags": tags})


# ---------- Belege-Ordner: alles, was dort landet, automatisch einlesen ----------

import glob  # noqa: E402
import shutil  # noqa: E402
import time  # noqa: E402

BELEG_ENDUNGEN = (".pdf", ".xml", ".eml", ".msg", ".mbox", ".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp")
UEBERNOMMEN, NICHT_LESBAR = "übernommen", "nicht lesbar"
ORDNER_TAKT = 60          # Sekunden zwischen zwei Durchläufen im Hintergrund
_ordner_sperre = threading.Lock()
_ordner_stand = {"laeuft": False, "geprueft": None, "neu": 0, "doppelt": 0, "papierkorb": [], "fehler": [], "problem": None,
                 "uebergangen": [], "uebergangen_anzahl": 0}
_unpassend = {}     # (pfad, größe, geändert) → Grund – damit fremde XML nicht jede Minute neu gelesen werden
# Hilfsdateien von Systemen und Programmen: weder Beleg noch eine Meldung wert
NEBENDATEIEN = ("table_of_contents", "thumbs.db", "desktop.ini", "icon\r")
HALBFERTIG = (".tmp", ".part", ".partial", ".crdownload", ".download")


def belege_ordner(a=None):
    return ((a or _einstellungen()).get("belege_ordner") or "").strip()


def _ordner_liste(muster):
    """Pfad mit Platzhaltern (z. B. …/DJ/*/Ausgaben für alle Jahre) → vorhandene Ordner."""
    if glob.has_magic(muster):
        return sorted(p for p in glob.glob(muster) if os.path.isdir(p))
    return [muster] if os.path.isdir(muster) else []


def _schon_gesehen(pfad):
    """Nur-lesen-Modus: Datei unverändert seit dem letzten Einlesen?"""
    s = os.stat(pfad)
    with db.connect() as con:
        r = con.execute("SELECT groesse, geaendert FROM belege_ordner_dateien WHERE pfad = ?", (pfad,)).fetchone()
    return bool(r) and r["groesse"] == s.st_size and r["geaendert"] == s.st_mtime


def _gesehen_merken(pfad):
    s = os.stat(pfad)
    with db.connect() as con:
        con.execute("INSERT OR REPLACE INTO belege_ordner_dateien (pfad, groesse, geaendert) VALUES (?, ?, ?)",
                    (pfad, s.st_size, s.st_mtime))


PAPERLESS_ABLAGE = ("originals", "archive", "thumbnails")   # <media>/documents/… – Paperless' eigene Dateien


def _ist_paperless_ablage(pfad):
    """Seit 1.19.13: Ordner gehört zur Ablage von Paperless (…/documents/originals, …/documents/archive …)?"""
    teile = os.path.realpath(pfad).split(os.sep)
    return any(a == "documents" and b in PAPERLESS_ABLAGE for a, b in zip(teile, teile[1:]))


def _geschuetzte_ordner(a):
    """Seit 1.19.13: Ordner, aus denen nie etwas als Beleg geholt wird – die PDF-Kopien und der Paperless-Eingang der App."""
    import main
    return {os.path.realpath(p) for p in (a.get("pdf_ordner"), main._paperless_ordner(a)) if (p or "").strip()}


def _ordner_zu_weit(ordner, verschieben):
    """Seit 1.19.13: Grund, warum dieser Belege-Ordner nicht eingelesen wird – oder None.
    Ein zu weit gefasster Ordner (z. B. „/share“ statt „/share/belege“) würde sonst fremde Dateien einlesen und
    verschieben, etwa die Ablage von Paperless."""
    echt = os.path.realpath(ordner)
    wurzeln = {os.path.realpath(p) for p in ("/", "/share", "/media", "/config", "/homeassistant", os.path.expanduser("~"))}
    if echt in wurzeln:
        return (f"Der Belege-Ordner {ordner} ist zu allgemein – bitte einen eigenen Unterordner wählen "
                "(z. B. /share/belege), sonst würden fremde Dateien eingelesen")
    if verschieben and _ist_paperless_ablage(echt):
        return ("Der Belege-Ordner ist die Ablage von Paperless – dort darf nichts verschoben werden. "
                "Bitte „Dateien nach dem Einlesen verschieben“ ausschalten (nur lesen)")
    return None


def _ordner_dateien(ordner, ruhe=5, gemeldet=None, auslassen=(), ablage_schuetzen=False):
    """Belegdateien im Ordner (auch in Unterordnern), ohne „übernommen“/„nicht lesbar“, versteckte Dateien und
    Dateien, die gerade noch geschrieben werden (in den letzten Sekunden geändert).
    gemeldet: Liste, in die alles kommt, was liegen bleibt → (pfad, grund).
    auslassen: Ordner (echte Pfade), die nie gelesen werden; ablage_schuetzen: Paperless-Ablagen überspringen (seit 1.19.13)."""
    jetzt = time.time()

    def gesperrt(e):
        if gemeldet is not None:
            gemeldet.append((e.filename or ordner, "Ordner nicht lesbar – bitte Leserechte prüfen"))

    for wurzel, ordner_namen, namen in os.walk(ordner, onerror=gesperrt):
        ordner_namen[:] = [o for o in ordner_namen if not o.startswith(".") and
                           not (wurzel == ordner and o in (UEBERNOMMEN, NICHT_LESBAR))
                           and os.path.realpath(os.path.join(wurzel, o)) not in auslassen
                           and not (ablage_schuetzen and o in PAPERLESS_ABLAGE and os.path.basename(wurzel) == "documents")]
        for n in sorted(namen):
            pfad = os.path.join(wurzel, n)
            if n.startswith("."):
                continue
            klein = n.lower()
            if not (klein.endswith(BELEG_ENDUNGEN) or n == "mbox"):
                if gemeldet is not None and klein not in NEBENDATEIEN and not klein.endswith(HALBFERTIG) and not n.startswith("~$"):
                    gemeldet.append((pfad, "Dateityp wird nicht gelesen"))
                continue
            try:
                if ruhe <= 0 or jetzt - os.path.getmtime(pfad) >= ruhe:   # Windows: Zeitstempel kann minimal vorgehen
                    yield pfad
            except OSError:
                continue


def _verschieben(pfad, ordner, ziel_name):
    """Datei nach <ordner>/<ziel_name>/<relativer Pfad> verschieben, ohne etwas zu überschreiben."""
    rel = os.path.relpath(pfad, ordner)
    ziel = os.path.join(ordner, ziel_name, rel)
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    stamm, endung = os.path.splitext(ziel)
    n = 2
    while os.path.exists(ziel):
        ziel = f"{stamm} ({n}){endung}"
        n += 1
    shutil.move(pfad, ziel)
    quelle = os.path.dirname(pfad)          # leer gewordene Unterordner aufräumen (nur leere, nie den Ordner selbst)
    while os.path.abspath(quelle) != os.path.abspath(ordner):
        try:
            os.rmdir(quelle)
        except OSError:
            break
        quelle = os.path.dirname(quelle)


ABGLEICH_ERLEDIGT = "_papierkorb_abgleich"


def _standard_ordner():
    from main import FELDER
    return FELDER["belege_ordner"][1]


def _abgleich_vor_16(a):
    """Einmalig nach dem Update: Was vor 1.6 aus einem Ordner verworfen wurde, liegt dort noch → in den Papierkorb.

    - Nur-lesen-Ordner: Dateien, die die App schon gesehen hat, die aber keine Ausgabe (mehr) sind.
    - „übernommen“ im eingestellten und im Standard-Ordner.
    Gelesen wird nur, was auch der Wächter lesen würde – nie Pfade aus der Datenbank (können aus einer fremden
    Sicherung stammen). Ist der eingestellte Ordner gerade nicht da, wird es später noch einmal versucht."""
    if db.get_settings().get(ABGLEICH_ERLEDIGT):
        return 0
    muster = belege_ordner(a)
    eingestellt = _ordner_liste(muster) if muster else []
    if muster and not eingestellt:
        return 0
    eigene = os.path.realpath(_belege_ordner())

    def fremd(o):
        echt = os.path.realpath(o)
        return echt != eigene and not echt.startswith(eigene + os.sep) and not eigene.startswith(echt + os.sep)

    with db.connect() as con:
        gesehen = {r[0] for r in con.execute("SELECT pfad FROM belege_ordner_dateien")}
    standard = _standard_ordner()
    pfade = {}
    for o in dict.fromkeys(eingestellt + (_ordner_liste(standard) if standard else [])):
        if not fremd(o):
            continue
        if o in eingestellt and gesehen:
            pfade.update(dict.fromkeys(p for p in _ordner_dateien(o, 0) if p in gesehen))
        erledigt = os.path.join(o, UEBERNOMMEN)
        if os.path.isdir(erledigt) and fremd(erledigt):
            pfade.update(dict.fromkeys(_ordner_dateien(erledigt, 0)))
    n = 0
    pfade = [p for p in pfade if not p.lower().endswith(".xml")]    # vor 1.6 gab es keine XML-Belege
    for pfad in pfade:
        name = os.path.basename(pfad)
        if name == "mbox":
            name = os.path.basename(os.path.dirname(pfad)) or name
        try:
            with open(pfad, "rb") as f:
                daten = f.read()
            teile = belege.mbox_aufteilen(daten) if belege.ist_mbox(name, daten) else [(name, daten)]
            for teil_name, teil in teile:
                if teil:
                    neu, _ = beleg_aufnehmen(teil_name, teil, automatisch=True, in_papierkorb=True)
                    n += bool(neu)
        except Exception as x:
            print(f"Papierkorb-Abgleich, {name}: {type(x).__name__}", flush=True)
    db.save_settings({ABGLEICH_ERLEDIGT: datetime.now().isoformat(timespec="seconds")})
    if n:
        print(f"Papierkorb-Abgleich: {n} früher verworfene Belege in den Papierkorb gelegt", flush=True)
    return n


def _melden(st, gemeldet, muster):
    """Was im Belege-Ordner liegen blieb, für die Anzeige (relativ zum Ordner, sofern es nur einer ist)."""
    def kurz(pfad):
        if muster and not glob.has_magic(muster) and pfad.startswith(os.path.join(muster, "")):
            return pfad[len(os.path.join(muster, "")):]
        return pfad

    st["uebergangen"] = [{"datei": kurz(p), "grund": g} for p, g in gemeldet[:50]]
    st["uebergangen_anzahl"] = len(gemeldet)


NACHGELESEN = "_erechnung_nachgelesen"


def _nachlesen_17():
    """Einmalig nach dem Update: ungeprüfte Belege, in denen eine E-Rechnung steckt, noch einmal auswerten.
    Ändert nur Felder, die noch den alten Vorschlag enthalten – nie etwas Übernommenes."""
    if db.get_settings().get(NACHGELESEN):
        return 0
    with db.connect() as con:
        ids = [r[0] for r in con.execute(
            "SELECT id FROM ausgaben WHERE beleg_datei IS NOT NULL AND (beleg_typ = 'unbekannt' OR (beleg_typ IN ('pdf', 'mail', 'msg', 'xml')"
            " AND (status = 'neu' OR (status = 'papierkorb' AND COALESCE(status_vorher, '') != 'ok'))))")]
    n = 0
    for aid in ids:
        try:
            n += _neu_auswerten(aid)
        except Exception as x:
            print(f"E-Rechnung nachlesen, Beleg {aid}: {type(x).__name__}", flush=True)
    db.save_settings({NACHGELESEN: datetime.now().isoformat(timespec="seconds")})
    if n:
        print(f"E-Rechnungen: {n} vorhandene Belege nachgelesen", flush=True)
    return n


def _neu_auswerten(aid):
    a = holen(aid)
    pfad = _beleg_pfad(a) if a else None
    if not pfad:
        return 0
    with open(pfad, "rb") as f:
        daten = f.read()
    neu = belege.auswerten(a["beleg_name"] or os.path.basename(pfad), daten, _einstellungen())
    neu.pop("_volltext", None)
    if not neu.get("erechnung"):
        return 0
    _lieferant_vorschlagen(neu, None)
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        r = con.execute("SELECT * FROM ausgaben WHERE id = ? AND beleg_pruefsumme IS ?", (aid, a["beleg_pruefsumme"])).fetchone()
        if not r:
            return 0
        w = {}
        if r["beleg_typ"] == "unbekannt":
            w["beleg_typ"] = neu["typ"]         # damit es die Lesefassung gibt
        if r["status"] == "neu" or (r["status"] == PAPIERKORB and r["status_vorher"] != "ok"):
            alt = json.loads(r["erkannt_json"] or "{}")
            if r["betrag"] == alt.get("betrag"):
                w.update(betrag=neu["betrag"])
                if r["ust_satz"] == alt.get("ust_satz"):
                    w.update(ust_satz=neu["ust_satz"])
                if r["kategorie"] == "anschaffung" and (neu["betrag"] or 0) < 0:
                    w.update(kategorie="sonstiges")
            selbst = EIGENE_ERECHNUNG in neu["hinweise"]
            behalten = r["paperless_id"] and r["lieferant"]     # Korrespondent aus Paperless
            if (r["lieferant"] or "") == (alt.get("lieferant") or "") and (selbst or (neu["lieferant"] and not behalten)):
                w["lieferant"] = neu["lieferant"] or ""
            if (r["beschreibung"] or "") == (alt.get("beschreibung") or "") and neu["beschreibung"]:
                w["beschreibung"] = neu["beschreibung"]
            if neu["belegdatum"]:
                bisher = {alt["belegdatum"]} if alt.get("belegdatum") else _platzhalter_tage(dict(r), alt)
                for feld in ("belegdatum", "bezahlt_am"):
                    if r[feld] in bisher:
                        w[feld] = neu["belegdatum"]
            neu["hinweise"] += [h for h in alt.get("hinweise", []) if h.startswith("Aus Paperless")]
            w["erkannt_json"] = json.dumps(neu)
            if r["ocr"] == "wartet":
                w["ocr"] = None
        if not w:
            return 0
        con.execute(f"UPDATE ausgaben SET {', '.join(k + ' = ?' for k in w)} WHERE id = ?", [*w.values(), aid])
    return 1


def ordner_einlesen(ruhe=5):
    """Einen Durchlauf machen. Gibt den Stand zurück; läuft schon einer, passiert nichts."""
    st = _ordner_stand
    if not _ordner_sperre.acquire(blocking=False):
        return st
    gemeldet, muster = [], ""
    try:
        st["laeuft"] = True
        a = _einstellungen()
        try:
            _abgleich_vor_16(a)                # muss vor dem Einlesen laufen (unter derselben Sperre)
        except Exception as x:                 # darf das Einlesen nie blockieren
            print(f"Papierkorb-Abgleich: {type(x).__name__}: {x}", flush=True)
        try:
            _nachlesen_17()
        except Exception as x:
            print(f"E-Rechnungen nachlesen: {type(x).__name__}: {x}", flush=True)
        muster = belege_ordner(a)
        verschieben = a.get("belege_ordner_verschieben", True)
        st["problem"] = None
        if not muster:
            return st
        if not glob.has_magic(muster) and not os.path.isdir(muster) and verschieben:
            try:   # z. B. /share/belege beim ersten Start anlegen, wenn /share existiert
                if os.path.isdir(os.path.dirname(os.path.abspath(muster))):
                    os.makedirs(muster, exist_ok=True)
            except OSError:
                pass
        ordner_liste = _ordner_liste(muster)
        eigene = os.path.realpath(os.path.join(db.DATA_DIR, "belege"))   # Belegablage der App selbst
        if any(os.path.realpath(o) == eigene or os.path.realpath(o).startswith(eigene + os.sep) or
               eigene.startswith(os.path.realpath(o) + os.sep) for o in ordner_liste):
            st["problem"] = "Der Belege-Ordner darf nicht die Ablage der App selbst sein – bitte einen anderen Ordner wählen"
            return st
        if not ordner_liste:
            st["problem"] = f"Belege-Ordner {muster} wurde nicht gefunden"
            return st
        geschuetzt = _geschuetzte_ordner(a)
        for o in ordner_liste:
            grund = _ordner_zu_weit(o, verschieben)
            if not grund and os.path.realpath(o) in geschuetzt:
                grund = "Der Belege-Ordner ist der PDF-Ordner bzw. der Paperless-Eingang der App – bitte einen anderen Ordner wählen"
            if grund:
                st["problem"] = grund
                return st
        for ordner, pfad in [(o, p) for o in ordner_liste
                             for p in _ordner_dateien(o, ruhe, gemeldet, geschuetzt, ablage_schuetzen=verschieben)]:
            try:
                if not verschieben and _schon_gesehen(pfad):
                    continue
                s = os.stat(pfad)
            except OSError:         # gerade verschoben oder gelöscht
                continue
            schluessel = (pfad, s.st_size, s.st_mtime)
            if schluessel not in _unpassend and pfad.lower().endswith(".xml") and s.st_size > erechnung.MAX_BYTES:
                _unpassend[schluessel] = "XML-Datei ist zu groß (über 20 MB)"
            if schluessel in _unpassend:
                gemeldet.append((pfad, _unpassend[schluessel]))
                continue
            name = os.path.basename(pfad)
            if name == "mbox":   # Apple-Mail-Export „Name.mbox/mbox“ → Name des Postfachs verwenden
                name = os.path.basename(os.path.dirname(pfad)) or name
            try:
                with open(pfad, "rb") as f:
                    daten = f.read()
                e = dateien_aufnehmen([(name, daten)], automatisch=not verschieben)
            except Exception as x:
                e = {"neu": [], "doppelt": [], "papierkorb": [], "fehler": [{"datei": name, "fehler": type(x).__name__}]}
            nichts = not (e["neu"] or e["doppelt"] or e["papierkorb"])
            if nichts and e["fehler"] and all(f.get("unpassend") for f in e["fehler"]):
                # kein Beleg (z. B. irgendeine XML): liegen lassen und melden, nicht anfassen
                _unpassend[schluessel] = e["fehler"][0]["fehler"]
                gemeldet.append((pfad, _unpassend[schluessel]))
                continue
            st["neu"] += len(e["neu"])
            st["doppelt"] += len(e["doppelt"])
            st["fehler"] = (st["fehler"] + [f["datei"] for f in e["fehler"]])[-20:]
            if verschieben:       # absichtlich noch einmal abgelegt → Wiederherstellen anbieten
                st["papierkorb"] = list(dict.fromkeys(st.get("papierkorb", []) + [x["id"] for x in e["papierkorb"]]))[-500:]
            if not verschieben:   # fremde Ablage (z. B. Paperless): nichts anfassen, nur merken
                if e["fehler"]:
                    gemeldet.append((pfad, "Konnte nicht gelesen werden"))
                    if nichts:
                        continue    # nicht merken – beim nächsten Durchlauf noch einmal versuchen
                try:
                    _gesehen_merken(pfad)
                except OSError:
                    pass
                continue
            try:
                _verschieben(pfad, ordner, NICHT_LESBAR if e["fehler"] and not (e["neu"] or e["doppelt"] or e["papierkorb"]) else UEBERNOMMEN)
            except OSError as x:
                st["problem"] = f"Konnte {name} nicht verschieben ({type(x).__name__}) – bitte Schreibrechte des Ordners prüfen"
                break
        if verschieben:
            for o in ordner_liste:
                for wurzel, _, namen in os.walk(os.path.join(o, NICHT_LESBAR)):
                    gemeldet += [(os.path.join(wurzel, n), "Konnte nicht gelesen werden, liegt in „nicht lesbar“")
                                 for n in sorted(namen) if not n.startswith(".")]
        return st
    finally:
        _melden(st, gemeldet, muster)
        st["laeuft"] = False
        st["geprueft"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        _ordner_sperre.release()


_ordner_waechter = []


def _ordner_schleife():
    while True:
        try:
            ordner_einlesen()
        except Exception:   # der Wächter darf nie sterben
            pass
        time.sleep(ORDNER_TAKT)


def ordner_waechter_starten():
    """Hintergrund-Wächter für den Belege-Ordner – nur beim echten Programmstart (main.py bzw. Desktop-App),
    nie in den Tests, damit er dort nicht gleichzeitig mit einem Test Dateien einliest."""
    if HINTERGRUND and not _ordner_waechter:
        t = threading.Thread(target=_ordner_schleife, daemon=True, name="belege-ordner")
        _ordner_waechter.append(t)
        t.start()


@bp.post("/api/belege-ordner/einlesen")
def ordner_jetzt_einlesen():
    """Beim Öffnen der Ausgaben: sofort nachsehen (im Hintergrund), Stand zurückgeben."""
    vorher = (_ordner_stand["neu"], _ordner_stand["doppelt"])
    if HINTERGRUND:
        threading.Thread(target=ordner_einlesen, daemon=True).start()
        time.sleep(0.05)
    else:
        ordner_einlesen(ruhe=0)
    return jsonify(_ordner_status(vorher))


@bp.get("/api/belege-ordner")
def ordner_stand():
    return jsonify(_ordner_status())


def _ordner_status(vorher=None):
    ids = _ordner_stand.get("papierkorb", [])
    return {**_ordner_stand, "ordner": belege_ordner(), "papierkorb": [i for i in ids if _im_papierkorb(i)],
            "start_neu": vorher[0] if vorher else None, "start_doppelt": vorher[1] if vorher else None}


SUCH_WURZELN = ("/share", "/media")


@bp.post("/api/belege-ordner/suchen")
def ordner_suchen():
    """Ablage von Paperless finden: Ordner „Ausgaben“ unterhalb von …/documents/originals (in /share oder /media).
    Liegen sie je Jahr (DJ/2025/Ausgaben, DJ/2026/Ausgaben), wird daraus ein Muster mit * für alle Jahre."""
    wurzeln = [w for w in (_daten().get("wurzeln") or SUCH_WURZELN) if os.path.isdir(w)]
    funde = []
    for w in wurzeln:
        for wurzel, ordner_namen, _ in os.walk(w):
            tiefe = wurzel[len(w):].count(os.sep)
            if tiefe > 8 or os.path.basename(wurzel) in ("thumbnails", "archive", "consume", "trash", UEBERNOMMEN):
                ordner_namen[:] = []
                continue
            ordner_namen[:] = [o for o in ordner_namen if not o.startswith(".")]
            if "originals" in wurzel.split(os.sep):
                for o in ordner_namen:
                    if o.lower() == "ausgaben":
                        funde.append(os.path.join(wurzel, o))
    muster = []
    for p in funde:   # Jahreszahl im Pfad → *
        teile = p.split(os.sep)
        m = os.sep.join("*" if re.fullmatch(r"(19|20)\d\d", t) else t for t in teile)
        if m not in muster:
            muster.append(m)
    if not muster:
        return _fehler("Kein Ordner „Ausgaben“ in der Ablage von Paperless gefunden (gesucht in "
                       + ", ".join(wurzeln or SUCH_WURZELN) + "). Bitte den Pfad von Hand eintragen.")
    return jsonify({"muster": muster, "ordner": muster[0], "anzahl": sum(len(list(_ordner_dateien(o, 0)))
                                                                       for o in _ordner_liste(muster[0]))})


# ---------- Texterkennung: Warteschlange für Fotos und Scans ----------

_ocr_wecker = threading.Event()
_ocr_sperre = threading.Lock()      # immer nur ein Beleg gleichzeitig (Arbeitsspeicher)
_ocr_waechter = []


def _platzhalter_tage(a, v):
    """Tage, die als „kein Datum erkannt“ gelten: das beim Anlegen eingesetzte Tagesdatum."""
    if v.get("belegdatum"):
        return set()
    if v.get("datum_ersatz"):
        return {v["datum_ersatz"]}
    try:    # Belege von vor 1.5: Tag des Anlegens (gespeichert in UTC, eingesetzt in Ortszeit)
        utc = datetime.fromisoformat(a["erstellt"]).replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return set()
    return {utc.date().isoformat(), utc.astimezone().date().isoformat()}


def _ocr_uebernehmen(aid, pruef, stand, text=None, problem=None):
    """Ergebnis eintragen: nur in unangetastete Felder und nur, solange derselbe Beleg noch ungeprüft ist."""
    t = belege.ocr_vorschlaege(text, _einstellungen()) if text else {}
    if t.get("lieferant"):
        t["lieferant"] = _bekannter_lieferant(t["lieferant"], aid)
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        a = con.execute("SELECT * FROM ausgaben WHERE id = ? AND beleg_pruefsumme IS ?", (aid, pruef)).fetchone()
        if not a:
            return                          # inzwischen verworfen oder Sicherung eingespielt
        w = {"ocr": stand}
        if text:   # seit 1.19: erkannter Text kommt in die Suche
            w["beleg_text"] = belege.suchtext_kuerzen(f"{a['beleg_text'] or ''}\n{text}")
        if a["status"] == "neu" or (a["status"] == PAPIERKORB and a["status_vorher"] != "ok"):
            v = json.loads(a["erkannt_json"] or "{}")
            hinweise = [h for h in v.get("hinweise", []) if not re.search(
                r"Betrag eintragen|keine automatische|Gesamtbetrag nicht|Texterkennung", h) and h != UNSICHER]
            if t:
                if a["betrag"] is None and t["betrag"] is not None:
                    w["betrag"] = t["betrag"]
                    if a["ust_satz"] is None and t["ust_satz"]:
                        w["ust_satz"] = t["ust_satz"]
                if not a["lieferant"] and t["lieferant"]:
                    w["lieferant"] = t["lieferant"]
                    v["lieferant"] = t["lieferant"]
                if not a["beschreibung"] and t.get("beschreibung"):       # seit 1.19.3: was gekauft wurde
                    w["beschreibung"] = v["beschreibung"] = t["beschreibung"]
                kategorie = _kategorie_waehlen(w.get("lieferant") or a["lieferant"], t.get("kategorie"),
                                               texte=[w.get("beschreibung") or a["beschreibung"] or ""])
                if kategorie and a["kategorie"] == "sonstiges":
                    w["kategorie"] = kategorie
                if t.get("hinweis") and t["hinweis"] not in hinweise:
                    hinweise.append(t["hinweis"])
                if t["belegdatum"]:
                    platzhalter = _platzhalter_tage(a, v)
                    for feld in ("belegdatum", "bezahlt_am"):
                        if a[feld] in platzhalter:
                            w[feld] = t["belegdatum"]
                    if "belegdatum" in w:
                        v["belegdatum"] = t["belegdatum"]
                if "betrag" in w:
                    v.update(betrag=t["betrag"], ust_satz=t["ust_satz"], ust_betrag=t["ust_betrag"])
                    v.setdefault("fundstellen", {})["betrag"] = t["fundstelle"]
            if problem:
                hinweise.append(f"{problem} – bitte Betrag eintragen")
            elif t.get("betrag") is None:
                hinweise.append("Texterkennung: keinen Gesamtbetrag gefunden – bitte eintragen")
            else:
                hinweise.append("Werte aus der Texterkennung – bitte mit dem Beleg vergleichen")
                if t["unsicher"] and "betrag" in w:
                    hinweise.append(UNSICHER)
            v["hinweise"] = hinweise
            w["erkannt_json"] = json.dumps(v)
        con.execute(f"UPDATE ausgaben SET {', '.join(k + ' = ?' for k in w)} WHERE id = ?", [*w.values(), aid])


def texterkennung_durchlauf():
    """Warteschlange abarbeiten → Anzahl der bearbeiteten Belege."""
    if not _ocr_sperre.acquire(blocking=False):
        return 0
    n = 0
    try:
        with db.connect() as con:
            # „laeuft“ ohne laufende Erkennung: App wurde mittendrin beendet. Einmal wiederholen, dann aufgeben –
            # falls der Beleg das Gerät überfordert, darf daraus keine Neustart-Schleife werden.
            con.execute("UPDATE ausgaben SET ocr = CASE WHEN ocr_versuche < 2 THEN 'wartet' ELSE 'fehler' END WHERE ocr = 'laeuft'")
            con.execute("UPDATE ausgaben SET ocr = NULL WHERE ocr = 'wartet' AND status = 'ok'")
        while True:
            with db.connect() as con:
                a = con.execute("SELECT id, beleg_datei, beleg_pruefsumme FROM ausgaben WHERE ocr = 'wartet' AND status = 'neu'"
                                " ORDER BY id LIMIT 1").fetchone()
                if not a:
                    return n
                con.execute("UPDATE ausgaben SET ocr = 'laeuft', ocr_versuche = COALESCE(ocr_versuche, 0) + 1 WHERE id = ?", (a["id"],))
            stand, text, problem = "fertig", None, None
            try:
                pfad = _beleg_pfad(a)
                if not pfad:
                    raise texterkennung.Fehlgeschlagen("Datei fehlt")
                text = texterkennung.lesen(pfad)
            except texterkennung.NichtVerfuegbar as e:
                print(f"Texterkennung nicht verfügbar: {e}", flush=True)
                stand, problem = "nicht_verfuegbar", "Texterkennung auf diesem Gerät nicht verfügbar (am Mac ab macOS 13)"
            except Exception as e:
                stand, problem = "fehler", f"Texterkennung fehlgeschlagen ({e})"
            _ocr_uebernehmen(a["id"], a["beleg_pruefsumme"], stand, text, problem)
            n += 1
    finally:
        _ocr_sperre.release()


def _ocr_schleife():
    while True:
        _ocr_wecker.clear()
        try:
            texterkennung_durchlauf()
        except Exception as e:      # der Wächter darf nie sterben
            print(f"Texterkennung: {type(e).__name__}: {e}", flush=True)
        _ocr_wecker.wait(30)


def texterkennung_starten():
    """Nur beim echten Programmstart (main.py bzw. Desktop-App), nie in den Tests."""
    if HINTERGRUND and not _ocr_waechter:
        t = threading.Thread(target=_ocr_schleife, daemon=True, name="texterkennung")
        _ocr_waechter.append(t)
        t.start()
        if not db.get_settings().get(NACHGELESEN_1193):   # seit 1.19.3: einmal alle vorhandenen Belege neu auslesen
            threading.Thread(target=nachlesen, daemon=True, name="belege-nachlesen").start()


# ---------- Vorhandene Belege neu auslesen (seit 1.19.3) ----------

NACHGELESEN_1193 = "_belege_nachgelesen_1193"
_nachlesen_sperre = threading.Lock()
_nachlesen_stand = {"laeuft": False, "fertig": 0, "gesamt": 0}


def nachlesen():
    """Alle Belege mit der neuen Erkennung lesen. Ändert nur Lieferant, Beschreibung und Kategorie – und nur, was noch so
    steht, wie es erkannt wurde (Lieferant, Beschreibung) bzw. noch „Sonstiges“ ist. Beträge und Daten bleiben.
    Jede Änderung kommt in belege_nachgelesen und lässt sich rückgängig machen. Rückgabe: Anzahl geänderter Ausgaben."""
    if not _nachlesen_sperre.acquire(blocking=False):
        return 0
    n = 0
    try:
        with db.connect() as con:
            ids = [r[0] for r in con.execute(
                "SELECT id FROM ausgaben a WHERE status != 'papierkorb' AND teil_von IS NULL"
                " AND (beleg_datei IS NOT NULL OR COALESCE(beleg_text, '') != '')"
                " AND NOT EXISTS (SELECT 1 FROM ausgaben t WHERE t.teil_von = a.id) ORDER BY id")]
        _nachlesen_stand.update(laeuft=True, fertig=0, gesamt=len(ids))
        ich = _einstellungen()
        for aid in ids:
            try:
                n += _nachlesen_eine(aid, ich)
            except Exception as x:          # ein kaputter Beleg darf den Rest nicht aufhalten
                print(f"Beleg {aid} neu auslesen: {type(x).__name__}", flush=True)
            _nachlesen_stand["fertig"] += 1
        db.save_settings({NACHGELESEN_1193: datetime.now().isoformat(timespec="seconds")})
        if n:
            print(f"Belege neu ausgelesen: {n} Ausgaben verbessert", flush=True)
    finally:
        _nachlesen_stand["laeuft"] = False
        _nachlesen_sperre.release()
    return n


def _nachlesen_eine(aid, ich):
    with db.connect() as con:
        a = con.execute("SELECT * FROM ausgaben WHERE id = ?", (aid,)).fetchone()
    if not a or a["status"] == PAPIERKORB:
        return 0
    a = dict(a)
    neu = {}
    pfad = _beleg_pfad(a)
    if pfad and a["beleg_typ"] != "bild":
        with open(pfad, "rb") as f:
            neu = belege.auswerten(a["beleg_name"] or os.path.basename(pfad), f.read(), ich)
        neu.pop("_volltext", None)
        _lieferant_vorschlagen(neu, None)
        if EIGENE_ERECHNUNG in neu["hinweise"]:
            return 0
    if not neu.get("lieferant") and not neu.get("artikel") and (a["beleg_text"] or "").strip():
        t = belege.ocr_vorschlaege(a["beleg_text"], ich)        # Foto oder Scan: der erkannte Text
        neu = {"lieferant": t["lieferant"] and _bekannter_lieferant(t["lieferant"], aid), "beschreibung": t["beschreibung"],
               "artikel": [1] if t["beschreibung"] else [], "kategorie": t["kategorie"]}
    if not neu:
        return 0
    alt_erkannt = json.loads(a["erkannt_json"] or "{}")
    if alt_erkannt.get("nicht_nachlesen"):
        return 0                        # Änderung wurde schon einmal rückgängig gemacht
    alt, w = {}, {}
    lieferant = neu.get("lieferant")
    if lieferant and not a["paperless_id"] and (a["lieferant"] or "") in ("", alt_erkannt.get("lieferant") or "") \
            and lieferant != a["lieferant"] and not belege.ist_eigen(lieferant, ich):
        lieferant = _bekannter_lieferant(lieferant, aid)
        if lieferant != a["lieferant"]:
            w["lieferant"] = lieferant
    besch = neu.get("beschreibung") if neu.get("artikel") else None     # nur, was aus den Artikeln kommt
    if besch and (a["beschreibung"] or "") in ("", alt_erkannt.get("beschreibung") or "") and besch != a["beschreibung"]:
        w["beschreibung"] = besch
    if a["kategorie"] == "sonstiges":
        k = _kategorie_waehlen(w.get("lieferant") or a["lieferant"], neu.get("kategorie"), aid, sonstiges=False,
                               texte=lernen.namen(neu.get("artikel")) + [w.get("beschreibung") or a["beschreibung"] or ""])
        if k and k != "sonstiges" and not (k == "anschaffung" and (a["status"] == "ok" or (a["betrag"] or 0) < 0)):
            w["kategorie"] = k          # Anschaffung bei schon geprüften nicht von selbst – das zieht das Anlagenverzeichnis nach
    if not w:
        return 0
    alt = {k: a[k] for k in w}
    erkannt = alt_erkannt | {k: v for k, v in w.items() if k != "kategorie"}
    if neu.get("artikel") and neu["artikel"] != [1]:
        erkannt["artikel"] = neu["artikel"]
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        jetzt = con.execute("SELECT lieferant, beschreibung, kategorie, beleg_pruefsumme FROM ausgaben WHERE id = ?", (aid,)).fetchone()
        if not jetzt or jetzt["beleg_pruefsumme"] != a["beleg_pruefsumme"] or any(jetzt[k] != a[k] for k in alt):
            return 0                    # inzwischen geändert
        try:
            con.execute("SAVEPOINT nachlesen")
            _setzen(con, aid, w, erkannt)
        except sqlite3.IntegrityError as e:
            if not db.ist_gesperrt_fehler(e) or "kategorie" not in w:
                raise
            con.execute("ROLLBACK TO nachlesen")        # Jahr abgeschlossen: Kategorie bleibt
            w.pop("kategorie")
            alt.pop("kategorie")
            if not w:
                return 0
            _setzen(con, aid, w, erkannt)
        con.execute("INSERT INTO belege_nachgelesen (ausgabe_id, alt_json, neu_json, erkannt_vorher, am) VALUES (?, ?, ?, ?, ?)",
                    (aid, json.dumps(alt), json.dumps(w), a["erkannt_json"], datetime.now().isoformat(timespec="seconds")))
    return 1


def _setzen(con, aid, w, erkannt):
    con.execute(f"UPDATE ausgaben SET {', '.join(k + ' = ?' for k in w)}, erkannt_json = ? WHERE id = ?",
                [*w.values(), json.dumps(erkannt), aid])


@bp.get("/api/belege/nachgelesen")
def nachgelesen_liste():
    with db.connect() as con:
        rows = [dict(r) for r in con.execute(
            "SELECT n.id, n.ausgabe_id, n.alt_json, n.neu_json, a.belegdatum, a.betrag, a.lieferant, a.status FROM belege_nachgelesen n"
            " JOIN ausgaben a ON a.id = n.ausgabe_id WHERE n.erledigt = 0 AND a.status != 'papierkorb' ORDER BY a.belegdatum DESC, n.id")]
    aus = []
    for r in rows:
        alt, neu = json.loads(r.pop("alt_json") or "{}"), json.loads(r.pop("neu_json") or "{}")
        for x in (alt, neu):
            if "kategorie" in x:
                x["kategorie_name"] = KATEGORIEN.get(x["kategorie"], (x["kategorie"],))[0]
        aus.append(r | {"alt": alt, "neu": neu})
    return jsonify({"aenderungen": aus, "laeuft": _nachlesen_stand["laeuft"], "fertig": _nachlesen_stand["fertig"],
                    "gesamt": _nachlesen_stand["gesamt"]})


@bp.post("/api/belege/nachgelesen/<int:nid>/zurueck")
def nachgelesen_zurueck(nid):
    """Eine Änderung rückgängig machen – nur Felder, die seitdem niemand mehr angefasst hat."""
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        n = con.execute("SELECT * FROM belege_nachgelesen WHERE id = ? AND erledigt = 0", (nid,)).fetchone()
        if not n:
            return _fehler("Diese Änderung gibt es nicht mehr.", 404)
        a = con.execute("SELECT * FROM ausgaben WHERE id = ?", (n["ausgabe_id"],)).fetchone()
        alt, neu = json.loads(n["alt_json"] or "{}"), json.loads(n["neu_json"] or "{}")
        w = {k: alt[k] for k in alt if k in ("lieferant", "beschreibung", "kategorie") and a and a[k] == neu.get(k)
             and isinstance(alt[k], str) and (k != "kategorie" or alt[k] in KATEGORIEN)}   # seit 1.19.13 geprüft
        if a and w:
            erkannt = json.loads(a["erkannt_json"] or "{}")
            vorher = json.loads(n["erkannt_vorher"] or "{}")
            for k in ("lieferant", "beschreibung", "artikel"):
                if k in vorher:
                    erkannt[k] = vorher[k]
                else:
                    erkannt.pop(k, None)
            erkannt["nicht_nachlesen"] = True       # beim nächsten „Neu auslesen“ nicht wieder ändern
            try:
                _setzen(con, a["id"], w, erkannt)
            except sqlite3.IntegrityError as e:
                if db.ist_gesperrt_fehler(e):
                    return _fehler("Das Jahr ist abgeschlossen – die Kategorie lässt sich dort nicht mehr ändern.", 409)
                raise
        con.execute("UPDATE belege_nachgelesen SET erledigt = 1 WHERE id = ?", (nid,))
    return jsonify({"ok": True, "zurueck": sorted(w) if a else []})


@bp.post("/api/belege/nachgelesen/ok")
def nachgelesen_ok():
    with db.connect() as con:
        con.execute("UPDATE belege_nachgelesen SET erledigt = 1 WHERE erledigt = 0")
    return jsonify({"ok": True})


@bp.post("/api/belege/nachlesen")
def nachlesen_anstossen():
    """„Alle Belege neu auslesen“ (Einstellungen) – läuft im Hintergrund."""
    if not _nachlesen_stand["laeuft"]:
        _nachlesen_stand.update(laeuft=True, fertig=0, gesamt=0)
        _im_hintergrund(nachlesen)
    return jsonify({"laeuft": _nachlesen_stand["laeuft"]})


@bp.post("/api/ausgaben/<int:aid>/texterkennung")
def texterkennung_anstossen(aid):
    """„Text erkennen“: (noch einmal) lesen, z. B. nach einem Fehler."""
    a = holen(aid) or abort(404)
    if a["status"] != "neu" or a["beleg_typ"] not in ("pdf", "bild") or not a["beleg_datei"]:
        return _fehler("Texterkennung gibt es nur für ungeprüfte Fotos und PDFs")
    with db.connect() as con:
        con.execute("UPDATE ausgaben SET ocr = 'wartet', ocr_versuche = 0 WHERE id = ? AND COALESCE(ocr, '') != 'laeuft'", (aid,))
    _ocr_wecker.set()
    return jsonify(holen(aid))
