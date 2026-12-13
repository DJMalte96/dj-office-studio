"""Seit 1.26: Investitionsabzugsbetrag (§ 7g EStG) planen.

Wer in den nächsten drei Jahren etwas Größeres kaufen will (Anlage, Boxen, Auto …), darf bis zu 50 % der voraussichtlichen
Kosten schon jetzt vom Gewinn abziehen – das senkt die Steuer im Abzugsjahr. Bedingungen: Gewinn im Abzugsjahr höchstens
200.000 €, alle offenen Abzüge zusammen höchstens 200.000 €, das Gerät wird (fast) nur betrieblich genutzt.

Im Jahr der Anschaffung wird der Abzug wieder hinzugerechnet (höchstens 50 % der tatsächlichen Kosten); die
Anschaffungskosten dürfen dann um denselben Betrag herabgesetzt werden – das gleicht die Hinzurechnung aus, mindert aber
die spätere Abschreibung. Ob man das will, entscheidet man in der Steuererklärung; die App rechnet ohne Herabsetzung.

Wird bis zum Ende des dritten Jahres nach dem Abzugsjahr nichts (oder etwas Billigeres) gekauft, wird der Abzug
(bzw. der Teil zu viel) im Abzugsjahr rückgängig gemacht – mit Nachzahlung und Zinsen. Darum erinnert die App rechtzeitig.

In der Anlage EÜR steht der Abzug bzw. die Hinzurechnung unterhalb der eigentlichen Gewinnermittlung.
Keine Steuerberatung.
"""
from datetime import date

from flask import Blueprint, jsonify, request

import db

bp = Blueprint("iab", __name__)

PROZENT_MAX = 50
GRENZE = 200_000       # Gewinngrenze im Abzugsjahr und Höchstbetrag aller offenen Abzüge
ERINNERN_TAGE = 120    # so lange vor Fristende erinnern


def _frist(jahr):
    return date(int(jahr) + 3, 12, 31)


def _anlagen():
    with db.connect() as con:
        return {r["id"]: dict(r) for r in con.execute("SELECT id, bezeichnung, anschaffung_am, kosten FROM anlagen")}


def _roh():
    with db.connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM investitionsabzug ORDER BY jahr, id")]


def _anreichern(x, anlagen, heute):
    abzug = round((x["kosten"] or 0) * (x["prozent"] or 0) / 100, 2)
    an = anlagen.get(x["anlage_id"]) if x.get("anlage_id") else None
    am = (an or {}).get("anschaffung_am") or x.get("angeschafft_am")
    ak = (an or {}).get("kosten") if an else x.get("ak_tatsaechlich")
    frist = _frist(x["jahr"])
    hinzu = round(min(abzug, (ak or 0) * PROZENT_MAX / 100), 2) if am else 0.0
    if x.get("rueckgaengig_am"):
        stand = "rueckgaengig"
    elif am:
        stand = "angeschafft"
    elif heute > frist:
        stand = "abgelaufen"
    else:
        stand = "geplant"
    return x | {"abzug": abzug, "frist": frist.isoformat(), "frist_tage": (frist - heute).days, "stand": stand,
                "anschaffung_am": am, "ak": ak, "anlage": (an or {}).get("bezeichnung"),
                "hinzurechnung": hinzu, "zu_viel": round(abzug - hinzu, 2) if am else 0.0,
                # im Abzugsjahr bleibt: bei Anschaffung nur, was hinzugerechnet wird; rückgängig gemacht: nichts
                "wirksam": 0.0 if stand == "rueckgaengig" else hinzu if am else abzug}


def liste(heute=None):
    heute = heute or date.today()
    anlagen = _anlagen()
    return [_anreichern(x, anlagen, heute) for x in _roh()]


def im_jahr(jahr, heute=None):
    """Für EÜR und Steuer-Schätzung: {abzug (im Jahr abgezogen), hinzurechnung (im Jahr angeschafft), posten}."""
    j = int(jahr)
    l = liste(heute)
    ab = [x for x in l if x["jahr"] == j and x["wirksam"]]
    hinzu = [x for x in l if x["anschaffung_am"] and int(x["anschaffung_am"][:4]) == j and x["hinzurechnung"]]
    return {"abzug": round(sum(x["wirksam"] for x in ab), 2), "hinzurechnung": round(sum(x["hinzurechnung"] for x in hinzu), 2),
            "posten": [{"id": x["id"], "beschreibung": x["beschreibung"], "betrag": x["wirksam"], "art": "abzug"} for x in ab]
            + [{"id": x["id"], "beschreibung": x["beschreibung"], "betrag": x["hinzurechnung"], "art": "hinzurechnung"} for x in hinzu]}


def fristen(heute=None):
    """Geplante Abzüge, deren Frist in höchstens ERINNERN_TAGE endet oder schon abgelaufen ist."""
    heute = heute or date.today()
    return [x for x in liste(heute) if x["stand"] == "abgelaufen" or (x["stand"] == "geplant" and x["frist_tage"] <= ERINNERN_TAGE)]


def _pruefen(w, ich=None, heute=None):
    heute = heute or date.today()
    if not w["beschreibung"]:
        return "Bitte beschreiben, was du kaufen willst"
    if not 2000 <= w["jahr"] <= heute.year + 1:
        return "Ungültiges Abzugsjahr"
    if not w["kosten"] or w["kosten"] <= 0:
        return "Bitte die voraussichtlichen Kosten angeben"
    if not 0 < w["prozent"] <= PROZENT_MAX:
        return f"Abziehen lassen sich höchstens {PROZENT_MAX} %"
    am = w.get("angeschafft_am")
    if w.get("anlage_id"):
        an = _anlagen().get(w["anlage_id"])
        if not an:
            return "Die Anschaffung gibt es nicht"
        am = an.get("anschaffung_am")
    if am and int(am[:4]) <= w["jahr"]:
        return "Der Abzug muss in einem Jahr vor der Anschaffung liegen"
    if am and am > _frist(w["jahr"]).isoformat():
        return f"Angeschafft nach der Frist ({_frist(w['jahr']).strftime('%d.%m.%Y')}) – dann zählt der Abzug nicht mehr"
    offen = sum(x["abzug"] for x in liste(heute) if x["id"] != ich and x["stand"] == "geplant")
    if w.get("rueckgaengig_am") is None and not am and offen + w["kosten"] * w["prozent"] / 100 > GRENZE:
        return "Alle offenen Investitionsabzugsbeträge zusammen dürfen höchstens 200.000 € sein"
    return None


def _werte(d, alt=None):
    import steuerschaetzung
    alt = alt or {}
    w = {"beschreibung": str(d.get("beschreibung", alt.get("beschreibung", "")) or "").strip()[:200],
         "notiz": str(d.get("notiz", alt.get("notiz", "")) or "").strip()[:1000]}
    try:
        w["jahr"] = int(d.get("jahr", alt.get("jahr")) or 0)
        w["kosten"] = steuerschaetzung.betrag(d.get("kosten", alt.get("kosten")) or 0)
        w["prozent"] = steuerschaetzung.betrag(d.get("prozent", alt.get("prozent", PROZENT_MAX)) or 0)
        ak = d.get("ak_tatsaechlich", alt.get("ak_tatsaechlich"))
        w["ak_tatsaechlich"] = None if ak in (None, "") else steuerschaetzung.betrag(ak)
        aid = d.get("anlage_id", alt.get("anlage_id"))
        w["anlage_id"] = int(aid) if aid not in (None, "") else None
    except (TypeError, ValueError):
        raise ValueError("Bitte Zahlen eingeben") from None
    for k in ("angeschafft_am", "rueckgaengig_am"):
        v = d.get(k, alt.get(k))
        w[k] = None if v in (None, "") else str(v)[:10]
        if w[k]:
            try:
                date.fromisoformat(w[k])
            except ValueError:
                raise ValueError("Ungültiges Datum") from None
    if w["anlage_id"]:
        w["angeschafft_am"] = None
        w["ak_tatsaechlich"] = None
    if w["angeschafft_am"] and not w["ak_tatsaechlich"]:
        raise ValueError("Bitte die tatsächlichen Anschaffungskosten angeben")
    return w


def _antwort(heute=None):
    import steuerschaetzung
    heute = heute or date.today()
    l = liste(heute)
    jahre = {}
    for x in l:   # grobe Ersparnis im Abzugsjahr: Steuer mit minus ohne diesen Abzug (mit den Angaben der Steuer-Schätzung)
        if x["stand"] in ("geplant", "angeschafft") and x["wirksam"]:
            s = jahre.get(x["jahr"]) or jahre.setdefault(x["jahr"], steuerschaetzung.schaetzen(x["jahr"], heute))
            e = s["einstellungen"]
            z = e["zusammen"]
            vorher = s["zve"] + x["wirksam"]
            d_est = steuerschaetzung.est(vorher, x["jahr"], z) - steuerschaetzung.est(s["zve"], x["jahr"], z)
            d_soli = (steuerschaetzung.soli(steuerschaetzung.est(vorher, x["jahr"], z), x["jahr"], z)
                      - steuerschaetzung.soli(steuerschaetzung.est(s["zve"], x["jahr"], z), x["jahr"], z))
            x["ersparnis"] = round(d_est + d_soli + d_est * e["kist"] / 100, 2)
    offen = round(sum(x["abzug"] for x in l if x["stand"] == "geplant"), 2)
    return {"liste": l, "offen": offen, "grenze": GRENZE, "prozent_max": PROZENT_MAX}


def _jahre(w):
    """Jahre, deren Gewinn sich mit diesem Abzug ändert (Abzugsjahr, Anschaffungsjahr)."""
    am = w.get("angeschafft_am")
    if w.get("anlage_id"):
        am = (_anlagen().get(w["anlage_id"]) or {}).get("anschaffung_am")
    return [w.get("jahr"), am[:4] if am else None]


WIRKT = ("jahr", "kosten", "prozent", "anlage_id", "angeschafft_am", "ak_tatsaechlich", "rueckgaengig_am")


@bp.get("/api/iab")
def api_liste():
    return jsonify(_antwort())


@bp.post("/api/iab")
def api_neu():
    try:
        w = _werte(request.get_json(silent=True) or {})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    fehler = _pruefen(w)
    if fehler:
        return jsonify({"error": fehler}), 400
    import abschluss
    abschluss.pruefen(*_jahre(w))
    with db.connect() as con:
        con.execute("INSERT INTO investitionsabzug (jahr, beschreibung, kosten, prozent, anlage_id, angeschafft_am,"
                    " ak_tatsaechlich, rueckgaengig_am, notiz) VALUES (:jahr, :beschreibung, :kosten, :prozent, :anlage_id,"
                    " :angeschafft_am, :ak_tatsaechlich, :rueckgaengig_am, :notiz)", w)
    return jsonify(_antwort())


@bp.put("/api/iab/<int:iid>")
def api_aendern(iid):
    with db.connect() as con:
        alt = con.execute("SELECT * FROM investitionsabzug WHERE id = ?", (iid,)).fetchone()
    if not alt:
        return jsonify({"error": "Nicht gefunden"}), 404
    try:
        w = _werte(request.get_json(silent=True) or {}, dict(alt))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    fehler = _pruefen(w, iid)
    if fehler:
        return jsonify({"error": fehler}), 400
    if any(w[k] != alt[k] for k in WIRKT):
        import abschluss
        abschluss.pruefen(*_jahre(dict(alt)), *_jahre(w))
    with db.connect() as con:
        con.execute("UPDATE investitionsabzug SET jahr = :jahr, beschreibung = :beschreibung, kosten = :kosten,"
                    " prozent = :prozent, anlage_id = :anlage_id, angeschafft_am = :angeschafft_am,"
                    " ak_tatsaechlich = :ak_tatsaechlich, rueckgaengig_am = :rueckgaengig_am, notiz = :notiz WHERE id = :id",
                    w | {"id": iid})
    return jsonify(_antwort())


@bp.delete("/api/iab/<int:iid>")
def api_loeschen(iid):
    with db.connect() as con:
        alt = con.execute("SELECT * FROM investitionsabzug WHERE id = ?", (iid,)).fetchone()
    if alt:
        import abschluss
        abschluss.pruefen(*_jahre(dict(alt)))
    with db.connect() as con:
        con.execute("DELETE FROM investitionsabzug WHERE id = ?", (iid,))
    return jsonify(_antwort())
