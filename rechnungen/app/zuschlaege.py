"""Seit 1.22: Zuschläge für besondere Termine (Silvester, Feiertage, Sonntag …).

Regeln (Einstellung zuschlag_regeln, JSON-Liste): {"name", "art", "wert", "prozent"}
- art "datum":     wert "MM-TT" (z. B. "12-31" für Silvester)
- art "feiertag":  gesetzlicher Feiertag – bundesweit und im eingestellten Bundesland (Einstellung bundesland)
- art "wochentag": wert "0" … "6" (0 = Montag, 6 = Sonntag)

Passen mehrere Regeln auf einen Tag, gilt die mit dem höchsten Zuschlag – Zuschläge werden nie addiert.
Im Angebot bzw. in der Rechnung wird daraus eine eigene Position; den Betrag rechnet der Server (main._zuschlag).
"""
import json
import re
from datetime import date, timedelta

from flask import Blueprint, jsonify, request

import db

bp = Blueprint("zuschlaege", __name__)

LAENDER = {
    "": "nur bundesweite Feiertage", "BW": "Baden-Württemberg", "BY": "Bayern", "BE": "Berlin", "BB": "Brandenburg",
    "HB": "Bremen", "HH": "Hamburg", "HE": "Hessen", "MV": "Mecklenburg-Vorpommern", "NI": "Niedersachsen",
    "NW": "Nordrhein-Westfalen", "RP": "Rheinland-Pfalz", "SL": "Saarland", "SN": "Sachsen", "ST": "Sachsen-Anhalt",
    "SH": "Schleswig-Holstein", "TH": "Thüringen",
}
WOCHENTAGE = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
ARTEN = ("datum", "feiertag", "wochentag")
MAX_REGELN = 20
VORSCHLAEGE = [   # für „Beispiele einfügen“ – Werte frei änderbar
    {"name": "Silvester", "art": "datum", "wert": "12-31", "prozent": 50},
    {"name": "Heiligabend", "art": "datum", "wert": "12-24", "prozent": 30},
    {"name": "Feiertag", "art": "feiertag", "wert": "", "prozent": 25},
]


def ostersonntag(jahr):
    """Gaußsche Osterformel (gregorianisch, anonymer Algorithmus)."""
    a, b, c = jahr % 19, jahr // 100, jahr % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    monat = (h + l_ - 7 * m + 114) // 31
    tag = (h + l_ - 7 * m + 114) % 31 + 1
    return date(jahr, monat, tag)


def feiertage(jahr, land=""):
    """{Datum: Name} der gesetzlichen Feiertage – bundesweit plus die des Bundeslands (Kürzel wie in LAENDER)."""
    o = ostersonntag(jahr)
    t = {date(jahr, 1, 1): "Neujahr", o - timedelta(days=2): "Karfreitag", o + timedelta(days=1): "Ostermontag",
         date(jahr, 5, 1): "Tag der Arbeit", o + timedelta(days=39): "Christi Himmelfahrt",
         o + timedelta(days=50): "Pfingstmontag", date(jahr, 10, 3): "Tag der Deutschen Einheit",
         date(jahr, 12, 25): "1. Weihnachtstag", date(jahr, 12, 26): "2. Weihnachtstag"}
    if land in ("BW", "BY", "ST"):
        t[date(jahr, 1, 6)] = "Heilige Drei Könige"
    if land == "BE" and jahr >= 2019 or land == "MV" and jahr >= 2023:
        t[date(jahr, 3, 8)] = "Internationaler Frauentag"
    if land == "BB":
        t[o] = "Ostersonntag"
        t[o + timedelta(days=49)] = "Pfingstsonntag"
    if land in ("BW", "BY", "HE", "NW", "RP", "SL"):
        t[o + timedelta(days=60)] = "Fronleichnam"
    if land in ("BY", "SL"):
        t[date(jahr, 8, 15)] = "Mariä Himmelfahrt"
    if land == "TH" and jahr >= 2019:
        t[date(jahr, 9, 20)] = "Weltkindertag"
    if land in ("BB", "MV", "SN", "ST", "TH") or land in ("HB", "HH", "NI", "SH") and jahr >= 2018 or jahr == 2017:
        t[date(jahr, 10, 31)] = "Reformationstag"
    if land in ("BW", "BY", "NW", "RP", "SL"):
        t[date(jahr, 11, 1)] = "Allerheiligen"
    if land == "SN":
        nov22 = date(jahr, 11, 22)
        t[nov22 - timedelta(days=(nov22.weekday() - 2) % 7)] = "Buß- und Bettag"   # Mittwoch vor dem 23.11.
    return t


# ---------- Regeln ----------

def _regel_pruefen(r):
    if not isinstance(r, dict):
        raise ValueError("Zuschlag ungültig")
    name = str(r.get("name") or "").strip()[:40]
    art = r.get("art")
    wert = str(r.get("wert") if r.get("wert") is not None else "").strip()
    try:
        prozent = round(float(str(r.get("prozent")).replace(",", ".")), 2)
    except (TypeError, ValueError):
        raise ValueError(f"Bitte beim Zuschlag „{name or 'ohne Namen'}“ einen Prozentwert eintragen") from None
    if art not in ARTEN:
        raise ValueError("Unbekannte Art von Zuschlag")
    if not 0 < prozent <= 200:
        raise ValueError(f"Zuschlag „{name or 'ohne Namen'}“: bitte zwischen 0 und 200 %")
    if art == "datum":
        m = re.fullmatch(r"(\d{1,2})[-.](\d{1,2})\.?", wert)
        if not m:
            raise ValueError(f"Zuschlag „{name or 'ohne Namen'}“: bitte einen Tag wählen")
        a, b = int(m.group(1)), int(m.group(2))
        monat, tag = (a, b) if "-" in wert else (b, a)       # „12-31“ (MM-TT) oder „31.12.“ (TT.MM.)
        try:
            date(2024, monat, tag)                            # Schaltjahr: 29.02. ist erlaubt
        except ValueError:
            raise ValueError(f"Zuschlag „{name or 'ohne Namen'}“: diesen Tag gibt es nicht") from None
        wert = f"{monat:02d}-{tag:02d}"
    elif art == "wochentag":
        if wert not in [str(i) for i in range(7)]:
            raise ValueError(f"Zuschlag „{name or 'ohne Namen'}“: bitte einen Wochentag wählen")
    else:
        wert = ""
    if not name:
        name = {"datum": "Zuschlag", "feiertag": "Feiertag", "wochentag": WOCHENTAGE[int(wert or 0)]}[art]
    return {"name": name, "art": art, "wert": wert, "prozent": prozent}


def regeln_pruefen(liste):
    """Für die Einstellungen: geprüfte Liste (JSON-Text), sonst ValueError."""
    liste = json.loads(liste) if isinstance(liste, str) else liste
    if not isinstance(liste, list) or len(liste) > MAX_REGELN:
        raise ValueError("Zuschläge ungültig")
    return [_regel_pruefen(r) for r in liste]


def regeln(a=None):
    a = a if a is not None else db.get_settings()
    try:
        return regeln_pruefen(a.get("zuschlag_regeln") or "[]")
    except (ValueError, TypeError):
        return []   # kaputte Einstellung (z. B. aus einer fremden Sicherung): lieber kein Zuschlag als ein Fehler


def land(a=None):
    a = a if a is not None else db.get_settings()
    x = a.get("bundesland") or ""
    return x if x in LAENDER else ""


def passend(tag, a=None):
    """Höchster Zuschlag für diesen Tag: {name, prozent, grund} oder None."""
    if isinstance(tag, str):
        try:
            tag = date.fromisoformat(tag[:10])
        except ValueError:
            return None
    a = a if a is not None else db.get_settings()
    import preisliste   # seit 1.24: Zuschläge stehen in der Preisliste des Jahres der Feier
    fei = None
    treffer = []
    for r in preisliste.liste_fuer(tag.year, a)["zuschlaege"]:
        if r["art"] == "datum" and tag.strftime("%m-%d") == r["wert"]:
            grund = tag.strftime("%d.%m.")
        elif r["art"] == "wochentag" and tag.weekday() == int(r["wert"]):
            grund = WOCHENTAGE[tag.weekday()]
        elif r["art"] == "feiertag":
            fei = fei if fei is not None else feiertage(tag.year, land(a))
            if tag not in fei:
                continue
            grund = fei[tag]
        else:
            continue
        treffer.append({"name": r["name"], "prozent": r["prozent"], "grund": grund})
    return max(treffer, key=lambda t: t["prozent"]) if treffer else None


# ---------- API ----------

@bp.get("/api/zuschlaege")
def lesen():
    a = db.get_settings()
    return jsonify({"regeln": regeln(a), "bundesland": land(a), "laender": list(LAENDER.items()),
                    "wochentage": WOCHENTAGE, "vorschlaege": VORSCHLAEGE})


@bp.put("/api/zuschlaege")
def speichern():
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        return jsonify({"error": "Ungültige Anfrage"}), 400
    try:
        liste = regeln_pruefen(d.get("regeln") or [])
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    bl = d.get("bundesland") or ""
    if bl not in LAENDER:
        return jsonify({"error": "Unbekanntes Bundesland"}), 400
    db.save_settings({"zuschlag_regeln": json.dumps(liste, ensure_ascii=False), "bundesland": bl})
    return lesen()


@bp.get("/api/zuschlag")
def fuer_tag():
    """Zuschlag für den Tag der Feier – fürs Angebots- und Rechnungsformular."""
    return jsonify({"zuschlag": passend(request.args.get("datum") or "")})
