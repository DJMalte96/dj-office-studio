"""Unterlagen (seit 1.20): Ablage für wichtige Dokumente rund ums Gewerbe – Gewerbeanmeldung, Bescheide vom Finanzamt,
Versicherungen, GEMA/KSK, Verträge, Ausweise und Nachweise.

Dateien (PDF oder Foto) liegen unter DATA_DIR/unterlagen und kommen mit in die Datensicherung. Gelöscht wird erst in den
Papierkorb. Optional hat eine Unterlage ein Datum „gültig bis / Frist“ – 30 Tage vorher erinnert die App (Startseite und
Benachrichtigungen). Nur Hochladen in der App: Paperless bleibt bewusst außen vor.
"""
import os
import re
import uuid
from datetime import date, timedelta

from flask import Blueprint, Response, abort, jsonify, request, send_file

import db

bp = Blueprint("unterlagen", __name__)
ORDNER = "unterlagen"                # unter DATA_DIR (kommt in die Datensicherung)
MAX_DATEI = 30 * 1024 * 1024
VORLAUF_TAGE = 30                    # so lange vor der Frist erinnert die App
ENDUNGEN = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
            ".heic": "image/heic", ".heif": "image/heif"}
ANSEHEN = {".pdf", ".jpg", ".jpeg", ".png"}     # im Browser anzeigbar – HEIC nur zum Herunterladen
BEREICHE = {                         # Schlüssel → Name (Reihenfolge = Anzeige)
    "gewerbe": "Gewerbe",
    "finanzamt": "Finanzamt & Steuer",
    "versicherung": "Versicherungen",
    "gema_ksk": "GEMA & KSK",
    "vertraege": "Verträge",
    "nachweise": "Ausweise & Nachweise",
    "sonstiges": "Sonstiges",
}
TITEL_MAX, NOTIZ_MAX = 200, 2000


def _fehler(text, code=400):
    return jsonify({"error": text}), code


def _ist_datum(text):
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", text or "")) and bool(date.fromisoformat(text))
    except ValueError:
        return False


def _ordner():
    pfad = os.path.join(db.DATA_DIR, ORDNER)
    os.makedirs(pfad, exist_ok=True)
    return pfad


def _sicherer_pfad(rel):
    """Datei nur innerhalb von unterlagen/ – auch nach einer manipulierten Sicherung."""
    if not rel or "/" in rel or "\\" in rel or rel in (".", ".."):
        return None
    basis = os.path.realpath(_ordner())
    pfad = os.path.realpath(os.path.join(basis, rel))
    return pfad if os.path.dirname(pfad) == basis and os.path.isfile(pfad) else None


def _stand(frist, heute):
    """'abgelaufen' | 'bald' (innerhalb von 30 Tagen) | '' – und Tage bis zur Frist."""
    if not frist:
        return "", None
    try:
        tage = (date.fromisoformat(frist) - heute).days
    except (TypeError, ValueError):
        return "", None
    return ("abgelaufen" if tage < 0 else "bald" if tage <= VORLAUF_TAGE else ""), tage


def _aus_zeile(r, heute=None):
    d = dict(r)
    d.pop("datei", None)
    d["bereich_name"] = BEREICHE.get(d["bereich"], "Sonstiges")
    d["ansehen"] = os.path.splitext(d.get("datei_name") or "")[1].lower() in ANSEHEN
    d["frist_stand"], d["frist_tage"] = _stand(d.get("gueltig_bis"), heute or date.today())
    return d


def liste(papierkorb=False, heute=None):
    with db.connect() as con:
        rows = con.execute("SELECT * FROM unterlagen WHERE geloescht_am IS " + ("NOT NULL" if papierkorb else "NULL")
                           + " ORDER BY COALESCE(datum, erstellt) DESC, id DESC").fetchall()
        bescheide = {r["unterlage_id"]: r["id"] for r in   # seit 1.27.3: als Steuerbescheid erfasst?
                     con.execute("SELECT id, unterlage_id FROM steuerbescheide WHERE unterlage_id IS NOT NULL")}
    return [_aus_zeile(r, heute) | {"bescheid_id": bescheide.get(r["id"])} for r in rows]


def datei_holen(uid):
    """(Dateiname, Inhalt) einer Unterlage – auch aus dem Papierkorb; ValueError, wenn es sie nicht gibt."""
    with db.connect() as con:
        r = con.execute("SELECT datei, datei_name, titel FROM unterlagen WHERE id = ?", (uid,)).fetchone()
    pfad = _sicherer_pfad(r["datei"]) if r else None
    if not pfad:
        raise ValueError("Diese Unterlage gibt es nicht")
    with open(pfad, "rb") as f:
        return r["datei_name"] or f"{r['titel']}{os.path.splitext(pfad)[1]}", f.read()


def fristen(heute=None):
    """Unterlagen, deren Frist in den nächsten 30 Tagen liegt oder schon abgelaufen ist (für Startseite und Meldungen)."""
    heute = heute or date.today()
    grenze = (heute + timedelta(days=VORLAUF_TAGE)).isoformat()
    with db.connect() as con:
        rows = con.execute("SELECT * FROM unterlagen WHERE geloescht_am IS NULL AND gueltig_bis IS NOT NULL"
                           " AND gueltig_bis <= ? AND frist_erledigt = 0 ORDER BY gueltig_bis", (grenze,)).fetchall()
    return [_aus_zeile(r, heute) for r in rows]


def _felder(f, alt=None):
    """Angaben prüfen (Formular oder JSON). Liefert (werte, fehler)."""
    alt = alt or {}
    titel = str(f.get("titel", alt.get("titel", "")) or "").strip()[:TITEL_MAX]
    bereich = str(f.get("bereich", alt.get("bereich", "sonstiges")) or "sonstiges")
    if bereich not in BEREICHE:
        bereich = "sonstiges"
    werte = {"titel": titel, "bereich": bereich,
             "notiz": str(f.get("notiz", alt.get("notiz", "")) or "").strip()[:NOTIZ_MAX]}
    for k, name in (("datum", "Das Datum"), ("gueltig_bis", "„Gültig bis / Frist“")):
        v = str(f.get(k, alt.get(k) or "") or "").strip()
        if v and not _ist_datum(v):
            return None, f"{name} ist kein gültiges Datum"
        werte[k] = v or None
    if not titel:
        return None, "Bitte einen Namen eintragen, z. B. „Gewerbeanmeldung“"
    return werte, None


@bp.get("/api/unterlagen")
def liste_api():
    return jsonify({"unterlagen": liste(papierkorb=request.args.get("papierkorb") == "1"),
                    "bereiche": [{"id": k, "name": v} for k, v in BEREICHE.items()]})


@bp.get("/api/unterlagen/fristen")
def fristen_api():
    return jsonify(fristen())


@bp.post("/api/unterlagen")
def anlegen():
    """Formular: datei (PDF/Foto), titel, bereich, datum, gueltig_bis, notiz."""
    datei = request.files.get("datei")
    if not datei or not datei.filename:
        return _fehler("Bitte eine Datei auswählen (PDF oder Foto)")
    endung = os.path.splitext(datei.filename)[1].lower()
    if endung not in ENDUNGEN:
        return _fehler("Bitte ein PDF oder ein Foto (JPG, PNG, HEIC) hochladen")
    name = os.path.basename(datei.filename.replace("\\", "/"))[:200]
    f = dict(request.form)
    if not (f.get("titel") or "").strip():
        f["titel"] = os.path.splitext(name)[0].replace("_", " ").strip()
    werte, fehler = _felder(f)
    if fehler:
        return _fehler(fehler)
    inhalt = datei.read(MAX_DATEI + 1)
    if len(inhalt) > MAX_DATEI:
        return _fehler("Die Datei ist größer als 30 MB", 413)
    try:
        neu = ablegen(name, inhalt, werte)
    except ValueError as e:
        return _fehler(str(e))
    import steuerbescheid   # seit 1.27.3: Einkommensteuerbescheid erkannt → die Oberfläche bietet „erfassen“ an
    return jsonify(neu | {"steuerbescheid": steuerbescheid.erkennen(name, inhalt, werte["titel"]), "bescheid_id": None}), 201


def datei_pruefen(name, inhalt):
    """Endung und Inhalt einer hochgeladenen Datei prüfen → Endung; ValueError mit verständlichem Text."""
    endung = os.path.splitext(name)[1].lower()
    if endung not in ENDUNGEN:
        raise ValueError("Bitte ein PDF oder ein Foto (JPG, PNG, HEIC) hochladen")
    if len(inhalt) > MAX_DATEI:
        raise ValueError("Die Datei ist größer als 30 MB")
    if not inhalt:
        raise ValueError("Die Datei ist leer")
    import vertraege
    if not vertraege._inhalt_passt(endung, inhalt):
        raise ValueError("Die Datei passt nicht zu ihrer Endung – bitte ein echtes PDF oder Foto hochladen")
    return endung


def ablegen(name, inhalt, werte):
    """Datei als Unterlage speichern (werte: titel, bereich, datum, gueltig_bis, notiz – schon geprüft) → Eintrag.
    Seit 1.27 auch für Steuerbescheide (steuerbescheid.py)."""
    endung = datei_pruefen(name, inhalt)
    gespeichert = f"{uuid.uuid4().hex}{endung}"
    with open(os.path.join(_ordner(), gespeichert), "wb") as out:
        out.write(inhalt)
    try:
        with db.connect() as con:
            uid = con.execute(
                "INSERT INTO unterlagen (titel, bereich, datum, gueltig_bis, notiz, datei, datei_name, groesse)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (werte["titel"], werte["bereich"], werte["datum"], werte["gueltig_bis"], werte["notiz"],
                 gespeichert, name, len(inhalt))).lastrowid
            r = con.execute("SELECT * FROM unterlagen WHERE id = ?", (uid,)).fetchone()
    except Exception:
        os.remove(os.path.join(_ordner(), gespeichert))
        raise
    return _aus_zeile(r)


def _zeile(con, uid, papierkorb=False):
    return con.execute("SELECT * FROM unterlagen WHERE id = ? AND geloescht_am IS " + ("NOT NULL" if papierkorb else "NULL"),
                       (uid,)).fetchone() or abort(404)


@bp.put("/api/unterlagen/<int:uid>")
def aendern(uid):
    d = request.get_json(silent=True) or {}
    with db.connect() as con:
        alt = dict(_zeile(con, uid))
        werte, fehler = _felder(d, alt)
        if fehler:
            return _fehler(fehler)
        erledigt = 0 if werte["gueltig_bis"] != alt.get("gueltig_bis") else alt.get("frist_erledigt", 0)   # neue Frist: wieder erinnern
        con.execute("UPDATE unterlagen SET titel = ?, bereich = ?, datum = ?, gueltig_bis = ?, notiz = ?, frist_erledigt = ? WHERE id = ?",
                    (werte["titel"], werte["bereich"], werte["datum"], werte["gueltig_bis"], werte["notiz"], erledigt, uid))
        return jsonify(_aus_zeile(_zeile(con, uid)))


@bp.post("/api/unterlagen/<int:uid>/frist-erledigt")
def frist_erledigt(uid):
    """„Erledigt“ an der Erinnerung: nicht mehr erinnern, bis eine neue Frist eingetragen wird."""
    with db.connect() as con:
        _zeile(con, uid)
        con.execute("UPDATE unterlagen SET frist_erledigt = 1 WHERE id = ?", (uid,))
    return "", 204


@bp.delete("/api/unterlagen/<int:uid>")
def loeschen(uid):
    """Erst in den Papierkorb; mit ?endgueltig=1 aus dem Papierkorb entfernen (samt Datei)."""
    with db.connect() as con:
        if request.args.get("endgueltig") == "1":
            r = _zeile(con, uid, papierkorb=True)
            con.execute("DELETE FROM unterlagen WHERE id = ?", (uid,))
            con.execute("UPDATE steuerbescheide SET unterlage_id = NULL WHERE unterlage_id = ?", (uid,))
        else:
            _zeile(con, uid)
            con.execute("UPDATE unterlagen SET geloescht_am = datetime('now') WHERE id = ?", (uid,))
            return "", 204
    pfad = _sicherer_pfad(r["datei"])
    if pfad:
        try:
            os.remove(pfad)
        except OSError:   # z. B. unter Windows gerade geöffnet – der Eintrag ist trotzdem weg
            pass
    return "", 204


@bp.post("/api/unterlagen/<int:uid>/wiederherstellen")
def wiederherstellen(uid):
    with db.connect() as con:
        _zeile(con, uid, papierkorb=True)
        con.execute("UPDATE unterlagen SET geloescht_am = NULL WHERE id = ?", (uid,))
        return jsonify(_aus_zeile(_zeile(con, uid)))


def _ascii(name):
    return re.sub(r'[^A-Za-z0-9._ -]', "_", name)


@bp.get("/api/unterlagen/<int:uid>/datei")
def datei(uid):
    """PDF und JPG/PNG zum Ansehen im Browser, sonst (und mit ?download=1) als Download.
    Nie als Seite der App: nosniff + eigener Dateityp; eine Unterlage im Papierkorb lässt sich weiter ansehen."""
    with db.connect() as con:
        r = con.execute("SELECT datei, datei_name, titel FROM unterlagen WHERE id = ?", (uid,)).fetchone() or abort(404)
    pfad = _sicherer_pfad(r["datei"]) or abort(404)
    endung = os.path.splitext(pfad)[1].lower()
    name = r["datei_name"] or f"{r['titel']}{endung}"
    if endung in (".heic", ".heif") and request.args.get("vorschau") == "1":   # seit 1.27.3: Vorschau im Bescheid-Dialog
        import dateilesen
        with open(pfad, "rb") as f:
            jpeg = dateilesen.als_jpeg(f.read())
        if jpeg:
            return Response(jpeg, mimetype="image/jpeg", headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
        abort(415)
    inline = endung in ANSEHEN and request.args.get("download") != "1"
    from urllib.parse import quote
    resp = send_file(pfad, mimetype=ENDUNGEN.get(endung, "application/octet-stream"))
    resp.headers["Content-Disposition"] = (f'{"inline" if inline else "attachment"}; filename="{_ascii(name)}"; '
                                           f"filename*=UTF-8''{quote(name)}")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "no-store"
    return resp
