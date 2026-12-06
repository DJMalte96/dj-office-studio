"""Seit 1.21: Aufbewahrungsfristen – was darf nach Ablauf der Fristen weg? – und alte Kundendaten löschen (DSGVO).

Fristen (§ 147 AO, § 257 HGB, Stand 2025): Rechnungen und Belege 8 Jahre, Bücher/Aufzeichnungen, EÜR und Jahresabschluss
10 Jahre. Die Frist beginnt mit dem Ende des Kalenderjahres, in dem die Unterlage entstanden ist – die EÜR eines Jahres
entsteht erst im Jahr danach. Ein Jahr lässt sich deshalb erst aufräumen, wenn alle Fristen abgelaufen sind:
Jahr J → ab dem 01.01. des Jahres J + 12. Vorher zeigt die App nur, bis wann was aufzubewahren ist.

Zu welchem Jahr gehört etwas? Zum spätesten Jahr, in dem es eine Rolle spielt: Rechnung (Datum, Zahlung, Teilzahlungen,
Storno-Partner), Beleg (Belegdatum, Zahlung, EÜR-Jahr), Angebot/Vertrag (Datum und daraus entstandene Rechnung).

Bewusst nie angefasst: Unterlagen (eigene Ablage), Paperless, die PDF-Dateien im Rechnungsordner, Belege zu
Anlagegütern (Abschreibung läuft über Jahre), Abos. Vor dem Löschen lädt die Oberfläche eine Sicherung herunter.
Keine Rechtsberatung – bei offenen Bescheiden, Außenprüfung oder Einspruch läuft die Frist nicht ab (§ 147 Abs. 3 AO).
"""
import json
import os
import re
from datetime import date, datetime

from flask import Blueprint, jsonify, request

import abschluss
import db
import kundenakte
import vertraege

bp = Blueprint("aufbewahrung", __name__)

JAHRE_BELEGE = 8        # Rechnungen, Belege (Buchungsbelege)
JAHRE_BUECHER = 10      # EÜR, Jahresabschluss, Aufzeichnungen
KUNDE_JAHRE = 10        # DSGVO: Kunden ohne Auftrag seit so vielen Jahren vorschlagen


def _jahr(*werte):
    """Spätestes Jahr aus ISO-Daten bzw. Jahreszahlen; None, wenn keins erkennbar ist."""
    jahre = [int(m.group(1)) for w in werte if w for m in [re.match(r"(\d{4})", str(w))] if m]
    return max(jahre) if jahre else None


def frei_ab(jahr):
    """Ab wann darf alles aus diesem Jahr weg? (EÜR des Jahres entsteht im Folgejahr, dann 10 Jahre.)"""
    return date(jahr + 1 + JAHRE_BUECHER + 1, 1, 1)


def _belege_bis(jahr):
    return date(jahr + JAHRE_BELEGE, 12, 31)


def _buecher_bis(jahr):
    return date(jahr + 1 + JAHRE_BUECHER, 12, 31)


# ---------- Was gehört zu welchem Jahr? ----------

def _zuordnung(con):
    """{jahr: {"rechnungen": [ids], "angebote": [...], "vertraege": [...], "belege": [...], "fahrten": [...],
    "einnahmen": [...], "abschluss": [fassungen], "anlagen_belege": n}}"""
    out = {}

    def dazu(jahr, art, wert):
        if jahr:
            out.setdefault(jahr, {}).setdefault(art, []).append(wert)

    tz = {}
    for z in con.execute("SELECT rechnung_id, datum FROM teilzahlungen"):
        tz.setdefault(z["rechnung_id"], []).append(z["datum"])
    rech = {r["id"]: dict(r) for r in con.execute(
        "SELECT id, datum, bezahlt_am, storno_von, storniert_durch, angebot_id, vertrag_id FROM rechnungen")}
    jahr_r = {i: _jahr(r["datum"], r["bezahlt_am"], *tz.get(i, [])) for i, r in rech.items()}
    for i, r in rech.items():     # Storno und stornierte Rechnung bleiben zusammen
        partner = r["storno_von"] or r["storniert_durch"]
        if partner in jahr_r:
            jahr_r[i] = _jahr(jahr_r[i], jahr_r[partner])
    for i, j in jahr_r.items():
        dazu(j, "rechnungen", i)
    aus_angebot, aus_vertrag = {}, {}
    for i, r in rech.items():
        if r["angebot_id"]:
            aus_angebot[r["angebot_id"]] = _jahr(aus_angebot.get(r["angebot_id"]), jahr_r[i])
        if r["vertrag_id"]:
            aus_vertrag[r["vertrag_id"]] = _jahr(aus_vertrag.get(r["vertrag_id"]), jahr_r[i])
    for a in con.execute("SELECT id, datum, rechnung_id FROM angebote"):
        dazu(_jahr(a["datum"], aus_angebot.get(a["id"]), jahr_r.get(a["rechnung_id"])), "angebote", a["id"])
    for v in con.execute("SELECT id, datum, erstellt, verschickt_am FROM vertraege"):
        dazu(_jahr(v["datum"], v["erstellt"], v["verschickt_am"], aus_vertrag.get(v["id"])), "vertraege", v["id"])
    anlagen = {r[0] for r in con.execute("SELECT ausgabe_id FROM anlagen WHERE ausgabe_id IS NOT NULL")}
    for a in con.execute("SELECT id, belegdatum, bezahlt_am, euer_jahr FROM ausgaben WHERE status != 'papierkorb'"):
        j = _jahr(a["belegdatum"], a["bezahlt_am"], a["euer_jahr"])
        if a["id"] in anlagen:
            if j:
                out.setdefault(j, {})["anlagen_belege"] = out.get(j, {}).get("anlagen_belege", 0) + 1
            continue
        dazu(j, "belege", a["id"])
    for f in con.execute("SELECT id, datum FROM fahrten"):
        dazu(_jahr(f["datum"]), "fahrten", f["id"])
    for e in con.execute("SELECT id, datum FROM einnahmen_sonstige"):
        dazu(_jahr(e["datum"]), "einnahmen", e["id"])
    for a in con.execute("SELECT jahr, fassung FROM jahresabschluss"):
        dazu(a["jahr"], "abschluss", a["fassung"])
    return out


ARTEN = (("rechnungen", "Rechnung", "Rechnungen"), ("belege", "Beleg", "Belege"), ("angebote", "Angebot", "Angebote"),
         ("vertraege", "Vertrag", "Verträge"), ("fahrten", "Fahrt", "Fahrten"), ("einnahmen", "sonstige Einnahme", "sonstige Einnahmen"),
         ("abschluss", "Jahresabschluss", "Jahresabschluss-Fassungen"))


def uebersicht(heute=None):
    heute = heute or date.today()
    with db.connect() as con:
        z = _zuordnung(con)
    jahre = []
    for jahr in sorted(z):
        if jahr >= heute.year:
            continue
        d = z[jahr]
        teile = [f"{len(d[k])} {ein if len(d[k]) == 1 else mehr}" for k, ein, mehr in ARTEN if d.get(k)]
        if not teile:
            continue
        frei = frei_ab(jahr)
        jahre.append({"jahr": jahr, "teile": teile, "anzahl": {k: len(d.get(k) or []) for k, _, _ in ARTEN},
                      "anlagen_belege": d.get("anlagen_belege", 0),
                      "belege_bis": _belege_bis(jahr).isoformat(), "buecher_bis": _buecher_bis(jahr).isoformat(),
                      "frei_ab": frei.isoformat(), "darf_weg": heute >= frei})
    return {"jahre": jahre, "kunden": alte_kunden(heute)}


@bp.get("/api/aufbewahrung")
def uebersicht_api():
    return jsonify(uebersicht())


# ---------- Jahr aufräumen ----------

def _dateien_entfernen(pfade):
    for p in pfade:
        try:
            os.remove(p)
        except OSError:
            pass


def _kunden_merken(con, kunden, datum):
    """Kunden, deren Unterlagen gelöscht werden: Datum des letzten Auftrags behalten – sonst schlüge die DSGVO-Liste
    sie sofort zum Löschen vor bzw. wüsste nicht mehr, wann sie zuletzt gebucht haben."""
    for kid, name in kunden:
        con.execute("UPDATE kunden SET letzter_auftrag_am = MAX(COALESCE(letzter_auftrag_am, ''), ?)"
                    " WHERE id = ? OR (? != '' AND name = ? COLLATE NOCASE)", (datum, kid, name or "", name or ""))


def jahr_aufraeumen(jahr, heute=None):
    """Alles aus diesem Jahr entfernen (Belege in den Papierkorb). → Anzahl je Art. Wirft ValueError, wenn zu früh."""
    heute = heute or date.today()
    if jahr >= heute.year or heute < frei_ab(jahr):
        raise ValueError(f"Für {jahr} laufen die Aufbewahrungsfristen noch bis {_buecher_bis(jahr):%d.%m.%Y}.")
    dateien = []
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        d = _zuordnung(con).get(jahr, {})
        ids = lambda k: d.get(k) or []   # noqa: E731
        frage = lambda liste: ",".join("?" * len(liste))   # noqa: E731
        # Jahresabschluss zuerst (danach greifen die Sperren des Jahres nicht mehr); die Sperr-Trigger kommen am Ende neu
        for r in con.execute("SELECT datei FROM jahresabschluss WHERE jahr = ?", (jahr,)).fetchall():
            pfad = os.path.realpath(os.path.join(db.DATA_DIR, r["datei"] or ""))
            if pfad.startswith(os.path.realpath(os.path.join(db.DATA_DIR, abschluss.ORDNER)) + os.sep) and os.path.isfile(pfad):
                dateien.append(pfad)
        con.execute("DELETE FROM jahresabschluss WHERE jahr = ?", (jahr,))
        for name in [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'sperre_%'")]:
            con.execute(f'DROP TRIGGER IF EXISTS "{name}"')
        if ids("rechnungen"):
            r_ids = ids("rechnungen")
            kunden = con.execute(f"SELECT kunde_id, kunde_json, datum FROM rechnungen WHERE id IN ({frage(r_ids)})", r_ids).fetchall()
            for k in kunden:
                _kunden_merken(con, [(k["kunde_id"], _name(k["kunde_json"]))], k["datum"])
            con.execute(f"DELETE FROM versand WHERE art IN ('rechnung', 'mahnung') AND beleg_id IN ({frage(r_ids)})", r_ids)
            con.execute(f"UPDATE rechnungen SET storno_von = NULL WHERE storno_von IN ({frage(r_ids)})", r_ids)
            con.execute(f"DELETE FROM rechnungen WHERE id IN ({frage(r_ids)})", r_ids)
        if ids("angebote"):
            a_ids = ids("angebote")
            for k in con.execute(f"SELECT kunde_id, kunde_json, datum FROM angebote WHERE id IN ({frage(a_ids)})", a_ids).fetchall():
                _kunden_merken(con, [(k["kunde_id"], _name(k["kunde_json"]))], k["datum"])
            con.execute(f"DELETE FROM versand WHERE art = 'angebot' AND beleg_id IN ({frage(a_ids)})", a_ids)
            con.execute(f"DELETE FROM angebote WHERE id IN ({frage(a_ids)})", a_ids)
        if ids("vertraege"):
            v_ids = ids("vertraege")
            for v in con.execute(f"SELECT kunde_id, kunde_json, datum, unterschrift_datei FROM vertraege WHERE id IN ({frage(v_ids)})",
                                 v_ids).fetchall():
                _kunden_merken(con, [(v["kunde_id"], _name(v["kunde_json"]))], v["datum"])
                pfad = vertraege._sicherer_pfad("unterschrieben", v["unterschrift_datei"])
                if pfad:
                    dateien.append(pfad)
            con.execute(f"DELETE FROM versand WHERE art = 'vertrag' AND beleg_id IN ({frage(v_ids)})", v_ids)
            con.execute(f"DELETE FROM vertraege WHERE id IN ({frage(v_ids)})", v_ids)
        if ids("belege"):   # wie „Löschen“ in den Finanzen: in den Papierkorb, Datei bleibt bis zum Leeren
            b_ids = ids("belege")
            con.execute(f"UPDATE ausgaben SET status_vorher = status, status = 'papierkorb', geloescht_am = ?"
                        f" WHERE id IN ({frage(b_ids)}) AND status != 'papierkorb'",
                        (datetime.now().isoformat(timespec="seconds"), *b_ids))
        if ids("fahrten"):
            con.execute(f"DELETE FROM fahrten WHERE id IN ({frage(ids('fahrten'))})", ids("fahrten"))
        if ids("einnahmen"):
            con.execute(f"DELETE FROM einnahmen_sonstige WHERE id IN ({frage(ids('einnahmen'))})", ids("einnahmen"))
        con.execute("DELETE FROM jahr_einstellungen WHERE jahr = ?", (jahr,))
        con.execute("DELETE FROM originale WHERE sha NOT IN (SELECT original_sha FROM rechnungen WHERE original_sha IS NOT NULL)"
                    " AND sha NOT IN (SELECT original_sha FROM angebote WHERE original_sha IS NOT NULL)")
        db._trigger_anlegen(con)
    _dateien_entfernen(dateien)
    return {k: len(d.get(k) or []) for k, _, _ in ARTEN}


def _name(kunde_json):
    try:
        k = json.loads(kunde_json or "{}")
    except ValueError:
        return ""
    return str(k.get("name") or "").strip() if isinstance(k, dict) else ""


def _gesichert():
    """Die Oberfläche lädt vorher eine Sicherung herunter und bestätigt das hier – ohne das wird nichts gelöscht."""
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) and d.get("gesichert") is True else None


@bp.post("/api/aufbewahrung/jahr")
def jahr_api():
    d = _gesichert()
    if d is None:
        return jsonify({"error": "Bitte vorher eine Sicherung speichern."}), 400
    try:
        jahr = int(d.get("jahr"))
    except (TypeError, ValueError):
        return jsonify({"error": "Bitte ein Jahr angeben."}), 400
    try:
        return jsonify({"jahr": jahr, "entfernt": jahr_aufraeumen(jahr)})
    except ValueError as e:
        return jsonify({"error": str(e)}), 409


# ---------- Alte Kundendaten (DSGVO) ----------

def _kunden_spalten():
    with db.connect() as con:
        # wer noch kein Datum hat, gilt ab heute als angelegt – so wird niemand vorgeschlagen, den man gerade erst angelegt hat
        con.execute("UPDATE kunden SET angelegt_am = date('now', 'localtime') WHERE angelegt_am IS NULL OR angelegt_am = ''")


def alte_kunden(heute=None):
    """Kunden ohne Rechnung und ohne Angebot, Vertrag oder Barzahlung in den letzten 10 Jahren.
    Wer noch eine Rechnung in der App hat, wird nie vorgeschlagen (die muss aufbewahrt werden)."""
    heute = heute or date.today()
    _kunden_spalten()
    grenze = date(heute.year - KUNDE_JAHRE, heute.month, min(heute.day, 28)).isoformat()
    with db.connect() as con:
        letzte = {}     # Kunden-ID bzw. Name (klein) → letztes Datum

        def merke(kid, name, datum):
            for s in (("id", kid), ("name", (name or "").strip().lower())):
                if s[1] and datum:
                    letzte[s] = max(letzte.get(s, ""), str(datum)[:10])
        mit_rechnung_id, mit_rechnung_name = set(), set()
        for r in con.execute("SELECT kunde_id, kunde_json FROM rechnungen"):
            mit_rechnung_id.add(r["kunde_id"])
            mit_rechnung_name.add(_name(r["kunde_json"]).lower())
        for t in ("angebote", "vertraege", "barzahlungen"):
            for r in con.execute(f"SELECT kunde_id, kunde_json, datum FROM {t}"):
                merke(r["kunde_id"], _name(r["kunde_json"]), r["datum"])
        out = []
        for k in con.execute("SELECT id, name, ort, angelegt_am, letzter_auftrag_am FROM kunden ORDER BY name COLLATE NOCASE"):
            namen = {(k["name"] or "").strip().lower()}
            if k["id"] in mit_rechnung_id or namen & mit_rechnung_name:
                continue
            zuletzt = max([str(k["angelegt_am"] or "")[:10], str(k["letzter_auftrag_am"] or "")[:10],
                           letzte.get(("id", k["id"]), ""), *(letzte.get(("name", n), "") for n in namen)])
            if zuletzt and zuletzt < grenze:
                out.append({"id": k["id"], "name": k["name"], "ort": k["ort"] or "", "zuletzt": zuletzt})
    return out


def kunden_loeschen(ids, heute=None):
    """Nur Kunden, die gerade vorgeschlagen werden. Entfernt Stammdaten, Notiz, Erinnerungen und ihre alten Angebote,
    Verträge und Barzahlungs-Vermerke (alle älter als 10 Jahre). → Anzahl gelöschter Kunden."""
    erlaubt = {k["id"]: k for k in alte_kunden(heute)}
    ids = [i for i in ids if i in erlaubt]
    dateien = []
    with db.connect() as con:
        for kid in ids:
            name = erlaubt[kid]["name"] or ""
            treffer = lambda t: con.execute(   # noqa: E731
                f"SELECT * FROM {t} WHERE kunde_id = ? OR json_extract(kunde_json, '$.name') = ? COLLATE NOCASE", (kid, name)).fetchall()
            for a in treffer("angebote"):
                con.execute("DELETE FROM versand WHERE art = 'angebot' AND beleg_id = ?", (a["id"],))
                con.execute("DELETE FROM angebote WHERE id = ?", (a["id"],))
            for v in treffer("vertraege"):
                pfad = vertraege._sicherer_pfad("unterschrieben", v["unterschrift_datei"])
                if pfad:
                    dateien.append(pfad)
                con.execute("DELETE FROM versand WHERE art = 'vertrag' AND beleg_id = ?", (v["id"],))
                con.execute("DELETE FROM vertraege WHERE id = ?", (v["id"],))
            for b in treffer("barzahlungen"):
                pfad = kundenakte._sicherer_pfad(b["beleg_datei"])
                if pfad:
                    dateien.append(pfad)
                con.execute("DELETE FROM barzahlungen WHERE id = ?", (b["id"],))
            con.execute("DELETE FROM kunden_erinnerung WHERE kunde = ?", (kundenakte._schluessel(name),))
            con.execute("DELETE FROM kunden_kein_duplikat WHERE a = ? OR b = ?", (kid, kid))
            con.execute("DELETE FROM kunden WHERE id = ?", (kid,))
    _dateien_entfernen(dateien)
    return len(ids)


@bp.post("/api/aufbewahrung/kunden")
def kunden_api():
    d = _gesichert()
    if d is None:
        return jsonify({"error": "Bitte vorher eine Sicherung speichern."}), 400
    ids = d.get("ids")
    if not isinstance(ids, list) or not ids or not all(type(i) is int for i in ids):
        return jsonify({"error": "Bitte mindestens einen Kunden auswählen."}), 400
    return jsonify({"geloescht": kunden_loeschen(ids)})
