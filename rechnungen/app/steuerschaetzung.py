"""Seit 1.26: Steuer-Schätzung – wie viel Einkommensteuer (mit Soli und Kirchensteuer) ungefähr auf den DJ-Gewinn entfällt.

Gerechnet wird mit dem Tarif nach § 32a EStG (2024, 2025, 2026 – für spätere Jahre mit dem neuesten bekannten, das steht
dann dabei) und der Freigrenze beim Solidaritätszuschlag (§ 3 Abs. 3, § 4 SolZG: darüber 11,9 % des Mehrbetrags, höchstens
5,5 %). Zusammenveranlagung im Splittingverfahren.

Der DJ-Anteil ist der Unterschied: Steuer auf (übrige Einkünfte + DJ-Gewinn − Abzüge) minus Steuer auf (übrige Einkünfte −
Abzüge). So zählt der Grundfreibetrag nur einmal, und der höhere Steuersatz durch das Hauptgehalt kommt mit hinein.

Für das laufende Jahr wird der Gewinn aufs Jahr hochgerechnet – nach dem Verlauf des Vorjahres (DJs verdienen nicht
gleichmäßig), sonst gleichmäßig nach Tagen. Investitionsabzugsbeträge (iab.py) mindern bzw. erhöhen den Gewinn.

Nur eine Schätzung: keine Kinderfreibeträge, keine Gewerbesteuer, keine Steuerberatung.
"""
import math
import re
from datetime import date

from flask import Blueprint, jsonify, request

import db

bp = Blueprint("steuerschaetzung", __name__)

# Jahr: (Grundfreibetrag, Ende Zone 2, Ende Zone 3, Faktor Zone 2, Faktor Zone 3, Sockel Zone 3, Abzug 42 %, Abzug 45 %)
# Quelle: § 32a Abs. 1 EStG in der jeweiligen Fassung (2024: Existenzminimum-Gesetz, 2025/2026: Steuerfortentwicklungsgesetz)
TARIFE = {
    2024: (11784, 17005, 66760, 954.80, 181.19, 991.21, 10636.31, 18971.06),
    2025: (12096, 17443, 68480, 932.30, 176.64, 1015.13, 10911.92, 19246.67),
    2026: (12348, 17799, 69878, 914.51, 173.10, 1034.87, 11135.63, 19470.38),
}
SOLI_FREIGRENZE = {2024: 18130, 2025: 19950, 2026: 20350}   # Einzelveranlagung; zusammen das Doppelte
GRENZE_45 = 277825
KIST_SAETZE = (0, 8, 9)
EINSTELLUNG = "steuer_schaetzung"
FRUEH = 0.1        # weniger als 10 % des üblichen Jahresgewinns: zu früh zum Hochrechnen


def tarif_jahr(jahr):
    return min(max(int(jahr), min(TARIFE)), max(TARIFE))


def est_grund(zve, jahr):
    """Einkommensteuer nach Grundtarif für ein zu versteuerndes Einkommen (volle Euro, abgerundet)."""
    gfb, e2, e3, f2, f3, s3, a42, a45 = TARIFE[tarif_jahr(jahr)]
    x = math.floor(max(0, zve))
    if x <= gfb:
        st = 0
    elif x <= e2:
        y = (x - gfb) / 10000
        st = (f2 * y + 1400) * y
    elif x <= e3:
        z = (x - e2) / 10000
        st = (f3 * z + 2397) * z + s3
    elif x <= GRENZE_45:
        st = 0.42 * x - a42
    else:
        st = 0.45 * x - a45
    return math.floor(st)


def est(zve, jahr, zusammen=False):
    return 2 * est_grund(zve / 2, jahr) if zusammen else est_grund(zve, jahr)


def soli(steuer, jahr, zusammen=False):
    grenze = SOLI_FREIGRENZE[tarif_jahr(jahr)] * (2 if zusammen else 1)
    if steuer <= grenze:
        return 0.0
    return round(min(steuer * 0.055, (steuer - grenze) * 0.119), 2)


def einstellungen(s=None):
    s = s if s is not None else db.get_settings()
    e = s.get(EINSTELLUNG) if isinstance(s.get(EINSTELLUNG), dict) else {}
    return {"zusammen": bool(e.get("zusammen")), "andere": float(e.get("andere") or 0), "abzuege": float(e.get("abzuege") or 0),
            "kist": e.get("kist") if e.get("kist") in KIST_SAETZE else 0,
            "eigen": {k: float(v) for k, v in (e.get("eigen") or {}).items() if str(k).isdigit() and isinstance(v, (int, float))}}


def _verlauf(monate):
    return [(m.get("einnahmen") or 0) - (m.get("ausgaben") or 0) for m in monate]


def hochrechnung(jahr, gewinn, heute=None, vorjahr=None):
    """→ {gewinn (fürs ganze Jahr), anteil (so viel vom Jahr ist um), wie}"""
    heute = heute or date.today()
    jahr = int(jahr)
    if jahr != heute.year:
        return {"gewinn": gewinn, "anteil": 1.0 if jahr < heute.year else 0.0, "wie": "fertig" if jahr < heute.year else "zukunft"}
    tage = (date(jahr, 12, 31) - date(jahr, 1, 1)).days + 1
    monat_anteil = (heute.day - 1) / ((date(jahr + (heute.month == 12), heute.month % 12 + 1, 1) - date(jahr, heute.month, 1)).days)
    anteil, wie = (heute - date(jahr, 1, 1)).days / tage, "gleichmaessig"
    if vorjahr:
        v = _verlauf(vorjahr)
        summe = sum(v)
        if summe > 0 and len(v) == 12:
            bis = sum(v[:heute.month - 1]) + v[heute.month - 1] * monat_anteil
            if 0 < bis / summe <= 1:
                anteil, wie = bis / summe, "vorjahr"
    if anteil < FRUEH or gewinn <= 0:
        return {"gewinn": gewinn, "anteil": anteil, "wie": "zu_frueh" if anteil < FRUEH else "bisher"}
    return {"gewinn": round(gewinn / anteil, 2), "anteil": anteil, "wie": wie}


def schaetzen(jahr, heute=None, s=None, e=None):
    import finanzen
    import iab
    import steuerfristen
    heute = heute or date.today()
    s = s if s is not None else db.get_settings()
    jahr = int(jahr)
    e = e if e is not None else finanzen.euer(str(jahr), s)
    ein = einstellungen(s)
    vorjahr = finanzen.euer(str(jahr - 1), s)["monate"] if jahr == heute.year else None
    h = hochrechnung(jahr, e["gewinn"], heute, vorjahr)
    eigen = ein["eigen"].get(str(jahr))
    gewinn_jahr = eigen if eigen is not None else h["gewinn"]
    i = iab.im_jahr(jahr)
    dj = round(gewinn_jahr - i["abzug"] + i["hinzurechnung"], 2)
    z = ein["zusammen"]
    ohne = max(0.0, ein["andere"] - ein["abzuege"])
    mit = max(0.0, ein["andere"] + dj - ein["abzuege"])
    est_ohne, est_mit = est(ohne, jahr, z), est(mit, jahr, z)
    soli_ohne, soli_mit = soli(est_ohne, jahr, z), soli(est_mit, jahr, z)
    teile = {"est": est_mit - est_ohne, "soli": round(soli_mit - soli_ohne, 2),
             "kist": round((est_mit - est_ohne) * ein["kist"] / 100, 2)}
    summe = round(sum(teile.values()), 2)
    st = steuerfristen.einstellungen(s)
    vz_quartal = round(sum(st[k] or 0 for k in ("est_betrag", "kist_betrag", "soli_betrag")), 2) if st["est"] else 0
    vz_bisher = vz_quartal * sum(1 for m in (3, 6, 9, 12) if date(jahr, m, 10) <= heute)
    prozent = s.get("ruecklage_prozent", 25)
    ruecklage = round(max(0, e["gewinn"]) * (prozent or 0) / 100, 2)
    return {"jahr": jahr, "tarif_jahr": tarif_jahr(jahr), "gewinn_bisher": e["gewinn"], "hochrechnung": h,
            "gewinn_eigen": eigen, "gewinn_jahr": gewinn_jahr, "iab": i, "gewinn_steuer": dj,
            "einstellungen": ein, "zve": mit, "est_gesamt": est_mit, "teile": teile, "summe": summe,
            "satz": round(summe / dj * 100, 1) if dj > 0 else None,
            "vorauszahlung": {"quartal": vz_quartal, "jahr": round(vz_quartal * 4, 2), "bisher": round(vz_bisher, 2)},
            "ruecklage": {"prozent": prozent, "betrag": ruecklage},
            "nachzahlung": round(summe - vz_quartal * 4, 2)}


@bp.get("/api/steuer-schaetzung")
def api_schaetzung():
    jahr = request.args.get("jahr") or str(date.today().year)
    if not jahr.isdigit() or not 2000 <= int(jahr) <= 2100:
        return jsonify({"error": "Ungültiges Jahr"}), 400
    return jsonify(schaetzen(jahr))


def betrag(v):
    """„1.234,50“, „1234.5“, „12.000“ (Tausenderpunkt) oder Zahl → float; ValueError, wenn es keine Zahl ist."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return round(float(v), 2)
    t = str(v).strip().replace(" ", "").replace("€", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    z = float(t)
    if not math.isfinite(z):
        raise ValueError
    return round(z, 2)


def _zahl(v, name, bis=10_000_000):
    if v in (None, ""):
        return 0.0
    try:
        z = betrag(v)
    except (TypeError, ValueError):
        raise ValueError(f"{name}: bitte eine Zahl") from None
    if not 0 <= z < bis:
        raise ValueError(f"{name}: bitte eine Zahl ab 0")
    return z


@bp.put("/api/steuer-schaetzung")
def api_einstellen():
    d = request.get_json(silent=True) or {}
    alt = einstellungen()
    neu = {"zusammen": alt["zusammen"], "andere": alt["andere"], "abzuege": alt["abzuege"], "kist": alt["kist"],
           "eigen": {k: v for k, v in alt["eigen"].items()}}
    try:
        if "zusammen" in d:
            neu["zusammen"] = bool(d["zusammen"])
        if "andere" in d:
            neu["andere"] = _zahl(d["andere"], "Übrige Einkünfte")
        if "abzuege" in d:
            neu["abzuege"] = _zahl(d["abzuege"], "Abzüge")
        if "kist" in d:
            k = int(d["kist"] or 0)
            if k not in KIST_SAETZE:
                raise ValueError("Kirchensteuer: 0, 8 oder 9 %")
            neu["kist"] = k
        if "eigen" in d:   # {jahr: betrag | null} – selbst geschätzter Jahresgewinn
            for j, v in (d["eigen"] or {}).items():
                if not str(j).isdigit():
                    raise ValueError("Ungültiges Jahr")
                if v in (None, ""):
                    neu["eigen"].pop(str(j), None)
                else:
                    try:
                        neu["eigen"][str(j)] = betrag(v)
                    except (TypeError, ValueError):
                        raise ValueError("Erwarteter Gewinn: bitte eine Zahl") from None
                    if abs(neu["eigen"][str(j)]) >= 10_000_000:
                        raise ValueError("Erwarteter Gewinn: bitte eine Zahl")
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    db.save_settings({EINSTELLUNG: neu})
    return jsonify(einstellungen())
