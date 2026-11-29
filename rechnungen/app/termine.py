"""Seit 1.17: Ist der Tag schon belegt? Warnung beim Schreiben eines Angebots, einer Rechnung oder eines Vertrags.

Gebucht ist ein Tag durch einen verschickten oder unterschriebenen Vertrag, ein angenommenes Angebot oder eine gültige
Rechnung (nicht storniert) mit diesem Veranstaltungsdatum. Einträge desselben Kunden zählen nicht – das ist dieselbe Feier
(Angebot → Vertrag → Rechnung). Mehrere Einträge eines anderen Kunden werden zu einer Buchung zusammengefasst.
"""
import re
from datetime import date

from flask import Blueprint, jsonify, request

import db

bp = Blueprint("termine", __name__)
RANG = {"vertrag_unterschrieben": 4, "vertrag_verschickt": 3, "rechnung": 2, "angebot": 1}


def veranstaltung_am(beleg):
    """Wie in der Oberfläche: spätestes Lieferdatum der Positionen."""
    tage = sorted(p.get("lieferdatum") for p in beleg.get("positionen") or [] if p.get("lieferdatum"))
    return tage[-1][:10] if tage else None


def _anlass(text):
    t = re.sub(r"\s*–\s*\d{1,2}:\d{2} Uhr bis.*$", "", text or "")
    return re.sub(r"^DJ – (Tätigkeit )?", "", t).strip()


def belegt(datum, kunde="", angebot_id=None, rechnung_id=None, vertrag_id=None):
    import vertraege
    selbst = (kunde or "").strip().casefold()
    treffer = {}

    def dazu(name, rang, text, anlass):
        k = (name or "").strip().casefold()
        if not k or k == selbst:
            return
        alt = treffer.get(k)
        if not alt or RANG[rang] > RANG[alt["rang"]]:
            treffer[k] = {"kunde": name.strip(), "rang": rang, "quelle": text, "anlass": anlass or (alt or {}).get("anlass", "")}
        elif anlass and not alt["anlass"]:
            alt["anlass"] = anlass

    for v in vertraege.liste():
        if v.get("datum") == datum and v["status"] in ("verschickt", "unterschrieben") and v["id"] != vertrag_id \
                and not (angebot_id and v.get("angebot_id") == angebot_id):
            dazu(v["kunde"].get("name"), f"vertrag_{v['status']}", f"Vertrag {v['nummer']}, {v['status']}", v.get("anlass"))
    for a in db.list_offers():
        if a.get("status") == "angenommen" and a["id"] != angebot_id and veranstaltung_am(a) == datum:
            dazu(a["kunde"]["name"], "angebot", f"Angebot {a['nummer']}, angenommen", _anlass(a["positionen"][0]["beschreibung"]))
    for r in db.list_invoices():
        if r.get("storno_von") or r.get("storniert_durch") or r["id"] == rechnung_id \
                or (angebot_id and r.get("angebot_id") == angebot_id) or veranstaltung_am(r) != datum:
            continue
        dazu(r["kunde"]["name"], "rechnung", f"Rechnung {r['nummer']}", _anlass(r["positionen"][0]["beschreibung"]))
    return sorted(treffer.values(), key=lambda t: -RANG[t["rang"]])


def _zahl(wert):
    try:
        return int(wert) if wert not in (None, "", "null", "undefined") else None
    except ValueError:
        return None


@bp.get("/api/termine/belegt")
def belegt_api():
    datum = request.args.get("datum", "")
    try:
        date.fromisoformat(datum)
    except ValueError:
        return jsonify({"error": "Datum fehlt oder ist ungültig"}), 400
    return jsonify({"datum": datum, "belegt": belegt(datum, request.args.get("kunde", ""), _zahl(request.args.get("angebot")),
                                                      _zahl(request.args.get("rechnung")), _zahl(request.args.get("vertrag")))})
