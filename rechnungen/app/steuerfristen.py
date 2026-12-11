"""Seit 1.23: Steuer-Fristen – die App erinnert rechtzeitig an Vorauszahlungen und an die Abgabe der Steuererklärung.

Jede Art ist einzeln wählbar (seit 1.23.1): Steuererklärung von Anfang an an, Vorauszahlungen erst, wenn man sie einschaltet.
- Einkommensteuer-Vorauszahlungen: 10.03., 10.06., 10.09., 10.12. (nur wenn eingeschaltet – steht im Steuerbescheid);
  Kirchensteuer und Solidaritätszuschlag sind an denselben Tagen fällig und stehen einzeln dabei (seit 1.23.1)
- Gewerbesteuer-Vorauszahlungen: 15.02., 15.05., 15.08., 15.11. (nur wenn eingeschaltet)
- Umsatzsteuer-Voranmeldung (nur ohne Kleinunternehmerregelung): 10. nach Ablauf des Monats bzw. Quartals – oder „keine“
- Steuererklärung des Vorjahres: 31.07. – mit Steuerberatung Ende Februar des übernächsten Jahres
  (Sonderfristen: 2023 → 31.07.2025 mit Beratung, 2024 → 30.04.2026 mit Beratung)

Fällt eine Frist auf ein Wochenende oder einen bundesweiten Feiertag, gilt der nächste Werktag (§ 108 Abs. 3 AO).
Erinnert wird VORLAUF Tage vorher (Startseite und Benachrichtigungen), bis die Frist als erledigt markiert ist.
Keine Steuerberatung.
"""
from datetime import date, timedelta

from flask import Blueprint, jsonify, request

import db
import formate
import zuschlaege

bp = Blueprint("steuerfristen", __name__)

VORLAUF = {"est": 7, "gewst": 7, "ust": 5, "erklaerung": 30}
SONDER_MIT_BERATUNG = {2023: date(2025, 7, 31), 2024: date(2026, 4, 30)}   # Corona-Fristverlängerungen
ERLEDIGT = "_steuer_erledigt"     # Liste von Schlüsseln (art|datum)


def _werktag(d, land=""):
    feiertage = set(zuschlaege.feiertage(d.year, land)) | set(zuschlaege.feiertage(d.year + 1, land))
    while d.weekday() >= 5 or d in feiertage:
        d += timedelta(days=1)
    return d


def erklaerung_frist(jahr, mit_beratung):
    """Abgabefrist der Steuererklärung für das Jahr (vor Verschiebung auf den Werktag)."""
    if mit_beratung:
        if jahr in SONDER_MIT_BERATUNG:
            return SONDER_MIT_BERATUNG[jahr]
        return date(jahr + 2, 3, 1) - timedelta(days=1)          # letzter Tag im Februar
    return date(jahr + 1, 7, 31)


def einstellungen(s=None):
    s = s if s is not None else db.get_settings()
    beratung = s.get("steuer_beratung")
    if beratung not in (True, False):      # nicht gewählt: Steuerberater-Mail eingetragen → mit Beratung
        beratung = bool(s.get("steuerberater_email") or s.get("datev_berater"))
    wahl = {True: "ja", False: "nein"}.get(s.get("steuer_beratung"), "auto")
    an = s.get("steuer_fristen", True) is not False   # alter Hauptschalter (1.23.0): aus = alles aus
    ust = s.get("steuer_ust_va") if s.get("steuer_ust_va") in ("monat", "quartal", "keine") else "quartal"
    return {"an": an, "erklaerung": an and s.get("steuer_erklaerung", True) is not False,
            "est": an and bool(s.get("steuer_est_vz")), "beratung_wahl": wahl,
            "est_betrag": s.get("steuer_est_betrag") or None, "kist_betrag": s.get("steuer_kist_betrag") or None,
            "soli_betrag": s.get("steuer_soli_betrag") or None, "gewst": an and bool(s.get("steuer_gewst_vz")),
            "gewst_betrag": s.get("steuer_gewst_betrag") or None, "beratung": beratung,
            "ust": ust if an else "keine", "kleinunternehmer": s.get("kleinunternehmer", True) is not False}


def fristen(heute=None, s=None, alle=False):
    """Fristen ab heute − 60 Tage bis heute + 400 Tage → [{schluessel, art, titel, datum, betrag, erledigt, tage, bald}].
    alle=False: nur die, an die jetzt erinnert wird (im Vorlauf oder überfällig, nicht erledigt)."""
    heute = heute or date.today()
    s = s if s is not None else db.get_settings()
    e = einstellungen(s)
    land = s.get("bundesland") or ""
    erledigt = set(s.get(ERLEDIGT) or [])
    est_teile = [(n, e[k]) for n, k in (("Einkommensteuer", "est_betrag"), ("Kirchensteuer", "kist_betrag"),
                                         ("Solidaritätszuschlag", "soli_betrag")) if e[k]]
    est_summe = round(sum(b for _, b in est_teile), 2) or None
    roh = []
    for j in (heute.year - 1, heute.year, heute.year + 1):
        if e["est"]:
            for m in (3, 6, 9, 12):
                roh.append(("est", f"Einkommensteuer-Vorauszahlung {('I', 'II', 'III', 'IV')[m // 3 - 1]}/{j}", date(j, m, 10), est_summe))
        if e["gewst"]:
            for m in (2, 5, 8, 11):
                roh.append(("gewst", f"Gewerbesteuer-Vorauszahlung {('I', 'II', 'III', 'IV')[(m + 1) // 3 - 1]}/{j}", date(j, m, 15),
                            e["gewst_betrag"]))
        if not e["kleinunternehmer"] and e["ust"] != "keine":
            for m in range(1, 13):
                if e["ust"] == "quartal" and m % 3:
                    continue
                folge = date(j + (m == 12), m % 12 + 1, 10)
                zeitraum = f"{m:02d}/{j}" if e["ust"] == "monat" else f"Q{m // 3}/{j}"
                roh.append(("ust", f"Umsatzsteuer-Voranmeldung {zeitraum}", folge, None))
        if e["erklaerung"]:
            roh.append(("erklaerung", f"Steuererklärung {j - 1}" + (" (mit Steuerberatung)" if e["beratung"] else ""),
                        erklaerung_frist(j - 1, e["beratung"]), None))
    aus = []
    for art, titel, datum, betrag in roh:
        datum = _werktag(datum, land)
        if not (heute - timedelta(days=60) <= datum <= heute + timedelta(days=400)):
            continue
        schl = f"{art}|{datum.isoformat()}"
        tage = (datum - heute).days
        x = {"schluessel": schl, "art": art, "titel": titel, "datum": datum.isoformat(), "betrag": betrag,
             "teile": [list(t) for t in est_teile] if art == "est" and len(est_teile) > 1 else [],
             "erledigt": schl in erledigt, "tage": tage, "bald": tage <= VORLAUF[art]}
        if alle or (x["bald"] and not x["erledigt"]):
            aus.append(x)
    aus.sort(key=lambda x: x["datum"])
    return aus


def text(f):
    if f["tage"] < 0:
        wann = f"seit {formate.datum(f['datum'])} fällig"
    elif f["tage"] == 0:
        wann = "heute fällig"
    else:
        wann = f"fällig am {formate.datum(f['datum'])} (noch {f['tage']} {'Tag' if f['tage'] == 1 else 'Tage'})"
    betrag = f" – {formate.euro(f['betrag'])}" if f.get("betrag") else ""
    if f.get("teile"):   # Einkommensteuer 400,00 € + Kirchensteuer 36,00 € = 436,00 €
        betrag = " – " + " + ".join(f"{n} {formate.euro(b)}" for n, b in f["teile"]) + f" = {formate.euro(f['betrag'])}"
    return f"{f['titel']}{betrag}: {wann}"


@bp.get("/api/steuerfristen")
def liste_api():
    alle = request.args.get("alle") == "1"
    return jsonify({"fristen": fristen(alle=alle), "einstellungen": einstellungen()})


@bp.post("/api/steuerfristen/erledigt")
def erledigt_api():
    d = request.get_json(silent=True) or {}
    schl = d.get("schluessel") if isinstance(d, dict) else None
    if not isinstance(schl, str) or "|" not in schl or len(schl) > 40:
        return jsonify({"error": "Ungültige Frist"}), 400
    liste = [x for x in (db.get_settings().get(ERLEDIGT) or []) if isinstance(x, str)]
    if d.get("rueckgaengig"):
        liste = [x for x in liste if x != schl]
    elif schl not in liste:
        liste.append(schl)
    heute = date.today().isoformat()
    liste = [x for x in liste if x.split("|")[-1] >= str(int(heute[:4]) - 2)][-200:]   # alte Einträge vergessen
    db.save_settings({ERLEDIGT: liste})
    return jsonify({"ok": True})


@bp.put("/api/steuerfristen/einstellungen")
def einstellungen_api():
    d = request.get_json(silent=True) or {}
    if not isinstance(d, dict):
        return jsonify({"error": "Ungültige Angaben"}), 400
    werte = {}
    for k in ("steuer_fristen", "steuer_erklaerung", "steuer_est_vz", "steuer_gewst_vz"):
        if k in d:
            werte[k] = bool(d[k])
    if "steuer_beratung" in d:
        werte["steuer_beratung"] = None if d["steuer_beratung"] in (None, "", "auto") else bool(d["steuer_beratung"])
    if "steuer_ust_va" in d:
        if d["steuer_ust_va"] not in ("monat", "quartal", "keine"):
            return jsonify({"error": "Bitte monatlich, vierteljährlich oder keine wählen"}), 400
        werte["steuer_ust_va"] = d["steuer_ust_va"]
    for k in ("steuer_est_betrag", "steuer_kist_betrag", "steuer_soli_betrag", "steuer_gewst_betrag"):
        if k in d:
            try:
                v = None if d[k] in (None, "") else round(float(str(d[k]).replace(",", ".")), 2)
            except ValueError:
                return jsonify({"error": "Betrag bitte als Zahl"}), 400
            if v is not None and not 0 <= v < 10_000_000:
                return jsonify({"error": "Betrag bitte als Zahl"}), 400
            werte[k] = v
    db.save_settings(werte)
    return jsonify(einstellungen())
