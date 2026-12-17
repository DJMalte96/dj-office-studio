"""Seit 1.24: Preiskalkulator – eine Preisliste je Jahr (nur für dich, nicht für Kunden).

Je Jahr (Tabelle preislisten, Spalte daten als JSON):
- leistungen: {name, art, preis, stunden, weitere, baustein}
    art "grund":    Grundpreis `preis` inkl. `stunden` Std., jede weitere Stunde `weitere`
    art "stunde":   `preis` je Stunde, mindestens `stunden` Std.
    art "fest":     Pauschal `preis` – egal wie lange (seit 1.25, bis 1.27.0 „Festpreis“)
    art "pauschal": bis 1.27.0 Pauschale bis `stunden` Std., darüber je Stunde `weitere` – wird beim Lesen zu
                    „grund“ (mit Stunden und Preis je weitere Stunde, rechnet genauso) oder „fest“ (sonst)
    baustein:       Rechnungsposten (textbausteine.id), zu dem die Leistung gehört – sonst passt der Name
- extras:     {name, preis, je ("pauschal" | "stunde"), wahl (im Angebot als Wahl-Position)}
- zuschlaege: Regeln wie in zuschlaege.py (Silvester, Feiertag …)
- anfahrt:    {satz (€ je km), frei_km, hin_rueck}

Es gilt die Liste des Jahres der Feier. Seit 1.29 lässt sich das Preisjahr verschieben (Einstellung preise_ab_monat): bei
„ab März“ gilt die Liste 2027 vom 1. März 2027 bis Ende Februar 2028. Fehlt das Jahr, gilt die des letzten Jahres davor (sonst die nächste danach,
sonst die alten Einstellungen). Bereits geschriebene Angebote und Rechnungen ändern sich nie – die Liste macht nur Vorschläge.
"""
import json
import math
from datetime import date, datetime

from flask import Blueprint, Response, jsonify, request

import db
import zuschlaege

bp = Blueprint("preisliste", __name__)

ARTEN = ("grund", "stunde", "pauschal", "fest")
MAX_ZEILEN = 50
JAHR_MIN, JAHR_MAX = 2000, 2100


def _zahl(x, hoechstens=100000.0, nachkomma=2):
    try:
        v = round(float(str(x).replace(",", ".")), nachkomma)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and 0 <= v <= hoechstens else None


def _name(x, laenge=60):
    return " ".join(str(x or "").split())[:laenge]


def _leistung(l, streng):
    if not isinstance(l, dict):
        raise ValueError("Leistung ungültig")
    name = _name(l.get("name"))
    art = l.get("art") if l.get("art") in ARTEN else ("grund" if not streng else None)
    preis, stunden = _zahl(l.get("preis")), _zahl(l.get("stunden"), 48, 1)
    weitere = _zahl(l.get("weitere")) if l.get("weitere") not in (None, "") else None
    if streng:
        if not name:
            raise ValueError("Bitte jeder Leistung einen Namen geben")
        if art is None:
            raise ValueError(f"Leistung „{name}“: unbekannte Preisart")
        if preis is None:
            raise ValueError(f"Leistung „{name}“: bitte einen Preis eintragen")
        if l.get("stunden") not in (None, "") and stunden is None:
            raise ValueError(f"Leistung „{name}“: bitte Stunden zwischen 0 und 48")
        if l.get("weitere") not in (None, "") and weitere is None:
            raise ValueError(f"Leistung „{name}“: bitte einen gültigen Preis je weitere Stunde")
    try:
        baustein = int(l.get("baustein")) if l.get("baustein") not in (None, "") else None
    except (TypeError, ValueError):
        baustein = None
    if art == "pauschal":   # seit 1.27.1: Pauschal heißt „egal wie lange“ – ohne Stunden
        art = "grund" if stunden and weitere else "fest"
    if art == "fest":
        stunden, weitere = 0.0, None
    return {"name": name, "art": art, "preis": preis or 0.0, "stunden": stunden or 0.0,
            "weitere": None if art == "stunde" else weitere, "baustein": baustein}


def _extra(e, streng):
    if not isinstance(e, dict):
        raise ValueError("Extra ungültig")
    name, preis = _name(e.get("name")), _zahl(e.get("preis"))
    if streng and not name:
        raise ValueError("Bitte jedem Extra einen Namen geben")
    if streng and preis is None:
        raise ValueError(f"Extra „{name}“: bitte einen Preis eintragen")
    return {"name": name, "preis": preis or 0.0, "je": "stunde" if e.get("je") == "stunde" else "pauschal",
            "wahl": e.get("wahl") in (True, 1, "1", "true", "on")}


def _anfahrt(a, streng):
    a = a if isinstance(a, dict) else {}
    satz, frei = _zahl(a.get("satz"), 10), _zahl(a.get("frei_km"), 1000, 0)
    if streng and satz is None:
        raise ValueError("Anfahrt: bitte einen Preis je km zwischen 0 und 10 €")
    if streng and a.get("frei_km") not in (None, "") and frei is None:
        raise ValueError("Anfahrt: Freikilometer bitte zwischen 0 und 1000")
    return {"satz": 0.5 if satz is None else satz, "frei_km": int(frei or 0), "hin_rueck": a.get("hin_rueck") is not False}


def pruefen(d, streng=True):
    """Preisliste prüfen. streng=False (beim Lesen, z. B. aus einer fremden Sicherung): Kaputtes still weglassen."""
    if isinstance(d, str):
        try:
            d = json.loads(d)
        except ValueError:
            d = {}
    if not isinstance(d, dict):
        if streng:
            raise ValueError("Preisliste ungültig")
        d = {}
    aus = {}
    for feld, f in (("leistungen", _leistung), ("extras", _extra)):
        liste = d.get(feld) or []
        if not isinstance(liste, list) or len(liste) > MAX_ZEILEN:
            if streng:
                raise ValueError("Zu viele Einträge – höchstens 50")
            liste = liste[:MAX_ZEILEN] if isinstance(liste, list) else []
        aus[feld] = []
        for x in liste:
            try:
                aus[feld].append(f(x, streng))
            except ValueError:
                if streng:
                    raise
    if streng:
        aus["zuschlaege"] = zuschlaege.regeln_pruefen(d.get("zuschlaege") or [])
    else:
        try:
            aus["zuschlaege"] = zuschlaege.regeln_pruefen(d.get("zuschlaege") or [])
        except (ValueError, TypeError):
            aus["zuschlaege"] = []
    aus["anfahrt"] = _anfahrt(d.get("anfahrt"), streng)
    return aus


def standard(a=None):
    """Ohne gespeicherte Liste: Zuschläge und Anfahrt aus den bisherigen Einstellungen (bis 1.23)."""
    a = a if a is not None else db.get_settings()
    return {"leistungen": [], "extras": [], "zuschlaege": zuschlaege.regeln(a),
            "anfahrt": _anfahrt({"satz": a.get("anfahrt_satz"), "frei_km": a.get("anfahrt_frei_km"),
                                 "hin_rueck": a.get("anfahrt_hin_rueck") is not False}, False)}


def ab_monat(a=None):
    """Seit 1.29: Ab welchem Monat gelten die neuen Preise? 1 = Januar (wie bis 1.28)."""
    a = a if a is not None else db.get_settings()
    try:
        m = int(a.get("preise_ab_monat") or 1)
    except (TypeError, ValueError):
        return 1
    return m if 1 <= m <= 12 else 1


def preisjahr(tag, a=None):
    """Zu welchem Preisjahr gehört dieser Tag (date oder „JJJJ-MM-TT“)? Bei „ab März“ gehört der 10.02.2028 zu 2027."""
    if isinstance(tag, str):
        tag = date.fromisoformat(tag[:10])
    return tag.year if tag.month >= ab_monat(a) else tag.year - 1


def alle():
    with db.connect() as con:
        return {r["jahr"]: pruefen(r["daten"], streng=False)
                for r in con.execute("SELECT jahr, daten FROM preislisten ORDER BY jahr")
                if isinstance(r["jahr"], int) and JAHR_MIN <= r["jahr"] <= JAHR_MAX}


def jahr_fuer(jahr, jahre):
    """Welches gespeicherte Jahr gilt für dieses Jahr? Gleiches Jahr, sonst das letzte davor, sonst das nächste danach."""
    if jahr in jahre:
        return jahr
    davor = [j for j in jahre if j < jahr]
    if davor:
        return max(davor)
    danach = [j for j in jahre if j > jahr]
    return min(danach) if danach else None


def zeitraum(jahr, a=None):
    """(erster, letzter Tag) des Preisjahres."""
    m = ab_monat(a)
    ende = date(jahr + 1, m, 1) if m > 1 else date(jahr + 1, 1, 1)
    return date(jahr, m, 1), date.fromordinal(ende.toordinal() - 1)


def liste_am(tag, a=None):
    """Preisliste, die für eine Feier an diesem Tag gilt."""
    return liste_fuer(preisjahr(tag, a), a)


def liste_fuer(jahr, a=None):
    listen = alle()
    j = jahr_fuer(int(jahr), listen)
    return listen[j] if j is not None else standard(a)


def preis_fuer(leistung, stunden):
    """Preis einer Leistung für diese Dauer – angefangene halbe Stunden zählen voll."""
    if leistung["art"] == "fest":
        return round(leistung["preis"], 2)
    h = math.ceil(max(float(stunden or 0), 0) * 2) / 2
    if leistung["art"] == "stunde":
        return round(max(h, leistung["stunden"]) * leistung["preis"], 2)
    mehr = max(h - leistung["stunden"], 0) if leistung["stunden"] else 0
    return round(leistung["preis"] + mehr * (leistung["weitere"] or 0), 2)


def _runden(v, schritt):
    if not schritt:
        return round(v, 2)
    return float(math.floor(v / schritt + 0.5) * schritt)


def erhoeht(d, prozent, schritt):
    """Neues Jahr aus dem Vorjahr: Leistungen und Extras um `prozent` erhöht und gerundet. Zuschläge (Prozent) und
    Anfahrt bleiben, wie sie sind."""
    f = 1 + prozent / 100
    neu = json.loads(json.dumps(d))
    for l in neu["leistungen"]:
        l["preis"] = _runden(l["preis"] * f, schritt)
        if l["weitere"]:
            l["weitere"] = _runden(l["weitere"] * f, schritt)
    for e in neu["extras"]:
        e["preis"] = _runden(e["preis"] * f, schritt)
    return neu


# ---------- API ----------

def _antwort():
    a = db.get_settings()
    return jsonify({"listen": {str(j): d for j, d in alle().items()}, "standard": standard(a),
                    "bundesland": zuschlaege.land(a), "laender": list(zuschlaege.LAENDER.items()),
                    "wochentage": zuschlaege.WOCHENTAGE, "vorschlaege": zuschlaege.VORSCHLAEGE,
                    "heute": date.today().isoformat(), "ab_monat": ab_monat(a)})


def _jahr_ok(jahr):
    return JAHR_MIN <= jahr <= JAHR_MAX


@bp.get("/api/preislisten")
def lesen():
    return _antwort()


@bp.put("/api/preislisten/<int:jahr>")
def speichern(jahr):
    d = request.get_json(silent=True)
    if not isinstance(d, dict) or not _jahr_ok(jahr):
        return jsonify({"error": "Ungültige Anfrage"}), 400
    try:
        liste = pruefen(d.get("liste"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if "bundesland" in d:
        if d["bundesland"] not in zuschlaege.LAENDER:
            return jsonify({"error": "Unbekanntes Bundesland"}), 400
        db.save_settings({"bundesland": d["bundesland"]})
    with db.connect() as con:
        con.execute("INSERT INTO preislisten (jahr, daten, geaendert) VALUES (?, ?, ?) ON CONFLICT(jahr) DO UPDATE"
                    " SET daten = excluded.daten, geaendert = excluded.geaendert",
                    (jahr, json.dumps(liste, ensure_ascii=False), datetime.now().isoformat(timespec="seconds")))
    return _antwort()


@bp.put("/api/preislisten/ab-monat")
def ab_monat_speichern():
    """Seit 1.29: Monat, ab dem die neuen Preise gelten (Preisjahr = Geschäftsjahr)."""
    d = request.get_json(silent=True)
    m = d.get("ab_monat") if isinstance(d, dict) else None
    if not isinstance(m, int) or isinstance(m, bool) or not 1 <= m <= 12:
        return jsonify({"error": "Bitte einen Monat zwischen Januar und Dezember wählen"}), 400
    db.save_settings({"preise_ab_monat": m})
    return _antwort()


@bp.post("/api/preislisten/<int:jahr>/neu")
def neues_jahr(jahr):
    """Neues Jahr anlegen – als Kopie des Vorjahres (bzw. des letzten Jahres davor), auf Wunsch mit Preiserhöhung."""
    d = request.get_json(silent=True) or {}
    if not isinstance(d, dict) or not _jahr_ok(jahr):
        return jsonify({"error": "Ungültige Anfrage"}), 400
    prozent = _zahl(d.get("prozent") or 0, 100)
    try:
        schritt = int(d.get("runden") or 0)
    except (TypeError, ValueError):
        schritt = -1
    if prozent is None or schritt not in (0, 1, 5, 10):
        return jsonify({"error": "Bitte eine Erhöhung zwischen 0 und 100 % und eine gültige Rundung wählen"}), 400
    listen = alle()
    if jahr in listen:
        return jsonify({"error": f"Für {jahr} gibt es schon eine Preisliste"}), 400
    vorlage = listen[jahr_fuer(jahr, listen)] if listen else standard()
    with db.connect() as con:
        con.execute("INSERT INTO preislisten (jahr, daten, geaendert) VALUES (?, ?, ?)",
                    (jahr, json.dumps(erhoeht(vorlage, prozent, schritt), ensure_ascii=False),
                     datetime.now().isoformat(timespec="seconds")))
    return _antwort()


@bp.delete("/api/preislisten/<int:jahr>")
def loeschen(jahr):
    with db.connect() as con:
        con.execute("DELETE FROM preislisten WHERE jahr = ?", (jahr,))
    return _antwort()


# ---------- Preisblatt für Kunden (seit 1.26) ----------
# Der Preiskalkulator bleibt privat – aufs Blatt kommt nur, was man auswählt, als lesbarer Text ohne interne Angaben.

def _euro(x):
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".").replace(",00 €", " €")


def _std(h):
    h = float(h or 0)
    return (f"{h:g}".replace(".", ",")) + (" Stunde" if h == 1 else " Stunden")


def leistung_text(l):
    """(Preis, Erklärung) für das Blatt."""
    if l["art"] == "fest":
        return _euro(l["preis"]), "pauschal – unabhängig von der Dauer"
    if l["art"] == "stunde":
        return f"{_euro(l['preis'])} / Std.", (f"mindestens {_std(l['stunden'])}" if l["stunden"] else "")
    weitere = f", jede weitere Stunde {_euro(l['weitere'])}" if l.get("weitere") else ""
    return f"ab {_euro(l['preis'])}" if l.get("weitere") else _euro(l["preis"]), (
        f"inklusive {_std(l['stunden'])}{weitere}" if l["stunden"] else weitere.lstrip(", ").capitalize())


def zuschlag_text(r):
    if r["art"] == "datum":
        monat, tag = (int(x) for x in r["wert"].split("-"))
        wann = f"am {tag:02d}.{monat:02d}."
    elif r["art"] == "feiertag":
        wann = "an gesetzlichen Feiertagen"
    else:
        wann = f"am {zuschlaege.WOCHENTAGE[int(r['wert'])]}"
    return f"{r['prozent']:g} %".replace(".", ","), wann


def blatt_abschnitte(liste, wahl):
    """wahl: {leistungen: [Index], extras: [Index], zuschlaege: bool, anfahrt: bool} → [{titel, zeilen}]."""
    def indizes(feld, n):
        w = wahl.get(feld)
        return [i for i in range(n) if w is None or i in w]
    aus = []
    zeilen = []
    for i in indizes("leistungen", len(liste["leistungen"])):
        l = liste["leistungen"][i]
        preis, unter = leistung_text(l)
        zeilen.append({"titel": l["name"], "unter": unter, "betrag": preis})
    if zeilen:
        aus.append({"titel": "Leistungen", "zeilen": zeilen})
    zeilen = []
    for i in indizes("extras", len(liste["extras"])):
        x = liste["extras"][i]
        zeilen.append({"titel": x["name"], "unter": "", "betrag": _euro(x["preis"]) + (" / Std." if x.get("je") == "stunde" else "")})
    if zeilen:
        aus.append({"titel": "Extras auf Wunsch", "zeilen": zeilen})
    if wahl.get("zuschlaege", True) and liste["zuschlaege"]:
        aus.append({"titel": "Zuschläge", "zeilen": [{"titel": f"{r['name']} ({zuschlag_text(r)[1]})", "unter": "",
                                                       "betrag": "+ " + zuschlag_text(r)[0]} for r in liste["zuschlaege"]]})
    an = liste["anfahrt"]
    if wahl.get("anfahrt", True) and an["satz"]:
        unter = (f"die ersten {an['frei_km']} km frei" if an["frei_km"] else "ab dem ersten Kilometer") + \
                (", gerechnet hin und zurück" if an["hin_rueck"] else ", gerechnet für die einfache Strecke")
        aus.append({"titel": "Anfahrt", "zeilen": [{"titel": "Anfahrt", "unter": unter,
                                                     "betrag": f"{_euro(an['satz'])} / km"}]})
    return aus


@bp.post("/api/preislisten/<int:jahr>/blatt")
def preisblatt(jahr):
    d = request.get_json(silent=True)
    if not isinstance(d, dict) or not _jahr_ok(jahr):
        return jsonify({"error": "Ungültige Anfrage"}), 400
    wahl = {}
    for feld in ("leistungen", "extras"):
        if feld in d:
            if not isinstance(d[feld], list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in d[feld]):
                return jsonify({"error": "Ungültige Auswahl"}), 400
            wahl[feld] = d[feld]
    for feld in ("zuschlaege", "anfahrt"):
        wahl[feld] = d.get(feld, True) is not False
    a = db.get_settings()
    liste = liste_fuer(jahr, a)
    abschnitte = blatt_abschnitte(liste, wahl)
    if not abschnitte:
        return jsonify({"error": "Bitte mindestens eine Leistung, ein Extra, die Zuschläge oder die Anfahrt auswählen"}), 400
    titel = " ".join(str(d.get("titel") or "").split())[:60] or f"Preise {jahr}"
    hinweis = str(d.get("hinweis") or "").strip()[:1500]
    import main   # zur Laufzeit (main bindet dieses Modul ein)
    import pdf_stile
    from pdf import _logo
    absender = main.absender()
    von, bis = zeitraum(jahr, a)
    gueltig = f"{von:%d.%m.%Y} – {bis:%d.%m.%Y}" if ab_monat(a) > 1 else None   # seit 1.29: verschobenes Preisjahr
    inhalt = pdf_stile.preisblatt(titel, jahr, abschnitte, hinweis, absender, _logo(absender), gueltig)
    name = f"Preisblatt_{jahr}.pdf"
    return Response(inhalt, mimetype="application/pdf", headers={"Content-Disposition": f'inline; filename="{name}"'})
