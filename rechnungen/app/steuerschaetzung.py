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
    ruecklage_ = round(max(0, e["gewinn"]) * (prozent or 0) / 100, 2)
    return {"jahr": jahr, "tarif_jahr": tarif_jahr(jahr), "gewinn_bisher": e["gewinn"], "hochrechnung": h,
            "gewinn_eigen": eigen, "gewinn_jahr": gewinn_jahr, "iab": i, "gewinn_steuer": dj,
            "einstellungen": ein, "zve": mit, "est_gesamt": est_mit, "teile": teile, "summe": summe,
            "satz": round(summe / dj * 100, 1) if dj > 0 else None,
            "vorauszahlung": {"quartal": vz_quartal, "jahr": round(vz_quartal * 4, 2), "bisher": round(vz_bisher, 2)},
            "ruecklage": {"prozent": prozent, "betrag": ruecklage_},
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


# ---------- Rücklage fürs Finanzamt nach der Schätzung (seit 1.27) ----------
# Statt eines festen Anteils vom Gewinn: Steuer auf den bisherigen Gewinn laut Schätzung, abzüglich der schon fälligen
# Vorauszahlungen und dem, was schon zurückgelegt ist. Einmal im Monat erinnert die App an den Rest.

ZURUECKGELEGT = "ruecklage_zurueckgelegt"     # {jahr: betrag}
MONAT_ERLEDIGT = "_ruecklage_monat_erledigt"  # ["2026-12", …]
RUECKLAGE_ARTEN = ("schaetzung", "prozent")


def _aufrunden(x, auf=10):
    return float(math.ceil(round(x, 2) / auf) * auf) if x > 0 else 0.0


def schaetzung_heute(heute=None, s=None):
    """Seit 1.30: Schätzung des laufenden Jahres einmal rechnen, für Rücklage und Jahresend-Hinweis zusammen.
    None bei einem Fehler – dann rechnen beide wie früher selbst (und fangen ihn dort ab)."""
    try:
        return schaetzen((heute or date.today()).year, heute, s)
    except Exception:   # noqa: BLE001 – Hinweise dürfen nie etwas anderes verhindern
        return None


def ruecklage(jahr=None, heute=None, s=None, d=None):
    """→ {art, prozent, soll, vorauszahlungen, zurueckgelegt, offen, monat, monat_erledigt, zeigen}"""
    heute = heute or date.today()
    s = s if s is not None else db.get_settings()
    jahr = int(jahr or heute.year)
    art = s.get("ruecklage_art") if s.get("ruecklage_art") in RUECKLAGE_ARTEN else "schaetzung"
    prozent = s.get("ruecklage_prozent", 25)
    d = d or schaetzen(jahr, heute, s)
    gewinn = max(0.0, d["gewinn_bisher"])
    if art == "prozent":
        soll = round(gewinn * (prozent or 0) / 100, 2)
    else:
        anteil = 1.0 if d["hochrechnung"]["wie"] in ("fertig", "bisher", "zu_frueh") or d["gewinn_jahr"] <= 0 \
            else min(1.0, gewinn / d["gewinn_jahr"])
        soll = round(max(0.0, d["summe"]) * anteil, 2)
    zur = s.get(ZURUECKGELEGT) if isinstance(s.get(ZURUECKGELEGT), dict) else {}
    bereit = float(zur.get(str(jahr)) or 0)
    vz = d["vorauszahlung"]["bisher"]
    offen = _aufrunden(soll - vz - bereit)
    monat = heute.strftime("%Y-%m")
    return {"jahr": jahr, "art": art, "prozent": prozent, "soll": soll, "vorauszahlungen": vz, "zurueckgelegt": round(bereit, 2),
            "offen": offen, "monat": monat, "monat_erledigt": monat in (s.get(MONAT_ERLEDIGT) or []),
            "zeigen": art == "schaetzung" or bool(prozent)}


def ruecklage_erinnern(heute=None, s=None, d=None):
    """Für Startseite und Benachrichtigung: diesen Monat noch zurücklegen? → dict oder None (ab 10 €, laufendes Jahr).
    `d`: Schätzung des laufenden Jahres, falls schon gerechnet (die EÜR ist mit vielen Rechnungen der teure Teil)."""
    heute = heute or date.today()
    r = ruecklage(heute.year, heute, s, d)
    if not r["zeigen"] or r["monat_erledigt"] or r["offen"] < 10:
        return None
    return r


@bp.get("/api/ruecklage")
def api_ruecklage():
    jahr = request.args.get("jahr") or str(date.today().year)
    if not jahr.isdigit() or not 2000 <= int(jahr) <= 2100:
        return jsonify({"error": "Ungültiges Jahr"}), 400
    return jsonify(ruecklage(jahr))


@bp.post("/api/ruecklage")
def api_ruecklage_buchen():
    """{betrag} → so viel zusätzlich zurückgelegt (Monat erledigt); {gesamt} → Stand von Hand korrigieren; {jahr} optional."""
    d = request.get_json(silent=True) or {}
    heute = date.today()
    jahr = str(d.get("jahr") or heute.year)
    if not jahr.isdigit() or not 2000 <= int(jahr) <= heute.year:
        return jsonify({"error": "Ungültiges Jahr"}), 400
    s = db.get_settings()
    zur = dict(s.get(ZURUECKGELEGT) or {})
    try:
        if "gesamt" in d:
            zur[jahr] = _zahl(d["gesamt"], "Zurückgelegt")
        else:
            betrag_ = _zahl(d.get("betrag"), "Betrag")
            if not betrag_:
                raise ValueError("Betrag: bitte mehr als 0 €")
            zur[jahr] = round(float(zur.get(jahr) or 0) + betrag_, 2)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    werte = {ZURUECKGELEGT: {k: v for k, v in zur.items() if int(k) >= heute.year - 3}}
    if "gesamt" not in d and int(jahr) == heute.year:
        erledigt = [m for m in (s.get(MONAT_ERLEDIGT) or []) if isinstance(m, str) and m >= f"{heute.year - 1}"]
        werte[MONAT_ERLEDIGT] = sorted(set(erledigt) | {heute.strftime("%Y-%m")})
    db.save_settings(werte)
    return jsonify(ruecklage(jahr))


# ---------- Jahresend-Check (seit 1.27) ----------
# Ab November: Was kostet jeder weitere Euro Gewinn, was spart eine Anschaffung noch in diesem Jahr, welche offenen
# Rechnungen fallen erst ins nächste Jahr (Zuflussprinzip, § 11 EStG)?

GWG_GRENZE = 800          # § 6 Abs. 2 EStG – netto, als Kleinunternehmer mit Umsatzsteuer (kein Vorsteuerabzug)
JAHRESENDE_AB = 11        # Monat, ab dem die Karte erscheint


def grenzsteuer(d, jahr, plus=100):
    """Steuer (ESt + Soli + KiSt) auf `plus` Euro mehr Gewinn – bei der aktuellen Schätzung."""
    ein = d["einstellungen"]
    z = ein["zusammen"]
    zve = d["zve"]
    a, b = est(zve, jahr, z), est(zve + plus, jahr, z)
    mehr = (b - a) + (soli(b, jahr, z) - soli(a, jahr, z)) + (b - a) * ein["kist"] / 100
    return round(mehr, 2)


def jahresende(jahr=None, heute=None):
    import finanzen
    import iab
    heute = heute or date.today()
    jahr = int(jahr or heute.year)
    d = schaetzen(jahr, heute)
    je_100 = grenzsteuer(d, jahr)
    ku = bool(finanzen.einstellungen_im_jahr(str(jahr)).get("kleinunternehmer"))
    offen = [r for r in db.list_invoices() if (r.get("offen_betrag") or 0) > 0 and not r.get("storniert_durch")]
    offen_summe = round(sum(r["offen_betrag"] for r in offen), 2)
    geplant = [x for x in iab.liste() if x["stand"] == "geplant"]
    return {"jahr": jahr, "zeigen": jahr == heute.year and heute.month >= JAHRESENDE_AB, "tage_bis_ende": (date(jahr, 12, 31) - heute).days,
            "gewinn_jahr": d["gewinn_jahr"], "satz": d["satz"], "je_100": je_100,
            "gwg": {"grenze": GWG_GRENZE, "mit_ust": ku, "ersparnis": round(je_100 * GWG_GRENZE / 100)},
            "offen": {"anzahl": len(offen), "summe": offen_summe, "steuer": round(je_100 * offen_summe / 100)},
            "iab": {"geplant": len(geplant), "abzug_jahr": d["iab"]["abzug"]},
            "vorauszahlung_dezember": d["vorauszahlung"]["quartal"]}


@bp.get("/api/jahresende")
def api_jahresende():
    jahr = request.args.get("jahr") or str(date.today().year)
    if not jahr.isdigit() or not 2000 <= int(jahr) <= 2100:
        return jsonify({"error": "Ungültiges Jahr"}), 400
    return jsonify(jahresende(jahr))


GESEHEN = "_jahresende_gesehen"   # Jahr, in dem der Jahresend-Check schon angesehen wurde


def jahresende_hinweisen(heute=None, d=None):
    """Ab November auf den Jahresend-Check hinweisen – nur, wenn es im Jahr schon Gewinn gibt (sonst spart nichts).
    `d`: Schätzung des laufenden Jahres, falls schon gerechnet."""
    heute = heute or date.today()
    if heute.month < JAHRESENDE_AB:
        return False
    try:
        return ((d or schaetzen(heute.year, heute))["gewinn_jahr"] or 0) > 0
    except Exception:   # noqa: BLE001 – ein Hinweis darf nie etwas anderes verhindern
        return False


@bp.get("/api/steuer/start")
def api_start():
    """Seit 1.27: was die Startseite zur Steuer zeigt – Rücklage diesen Monat, Steuerbescheid, Jahresend-Check."""
    import steuerbescheid
    heute = date.today()
    s = db.get_settings()
    d = schaetzung_heute(heute, s)
    try:
        stand = ruecklage(heute.year, heute, s, d)
        r = stand if stand["zeigen"] and not stand["monat_erledigt"] and stand["offen"] >= 10 else None
    except Exception:   # noqa: BLE001 – die Startseite darf daran nie scheitern
        stand = r = None
    return jsonify({"ruecklage": r, "stand": stand, "bescheide": steuerbescheid.erinnerungen(heute),
                    "jahresende": s.get(GESEHEN) != heute.year and jahresende_hinweisen(heute, d)})


@bp.post("/api/jahresende/gesehen")
def api_jahresende_gesehen():
    db.save_settings({GESEHEN: date.today().year})
    return jsonify({"ok": True})
