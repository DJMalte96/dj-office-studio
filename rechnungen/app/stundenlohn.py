"""Seit 1.19: Echter Stundenlohn je Auftritt – was nach Fahrtkosten pro Stunde Arbeit übrig bleibt.

Stunden = Spielzeit (aus den Uhrzeiten der Rechnung) + Vorbereitung + Aufbau + Abbau + Fahrzeit (aus den Kilometern der
Fahrt: Tempo der Route laut Kartendienst, sonst 60 km/h). Vorbereitung, Aufbau und Abbau kommen aus den Einstellungen, solange man für einen Auftritt nichts
eigenes einträgt – seit 1.29 zuerst vom passenden Rechnungsposten (Kofferjob: kurzer Aufbau), sonst aus den Einstellungen. Grundlage ist der Rechnungsbetrag ohne Umsatzsteuer und ohne verrechnete Anzahlungen (die Gage ganz),
abzüglich der Fahrtkosten (Kilometer × Satz). Nur zur eigenen Orientierung – zählt nirgends in EÜR oder Export.
"""
import re
import threading

from flask import Blueprint, abort, jsonify, request

import db
import strecken

bp = Blueprint("stundenlohn", __name__)

TEILE = ("spiel", "vorbereitung", "aufbau", "abbau", "fahrt")
KMH = 60
ZEIT = re.compile(r"(\d{1,2}):(\d{2})(?:\s*Uhr)?\s*(?:bis|to|–|-)\s*(\d{1,2}):(\d{2})")


def spielzeit(positionen):
    """Stunden aus „19:00 Uhr bis 1:00 Uhr“ (bzw. „19:00 to 1:00“) in den Positionen; None, wenn keine Uhrzeit dasteht."""
    summe, gefunden = 0.0, False
    for p in positionen or []:
        if p.get("anzahlung_id"):
            continue
        m = ZEIT.search(p.get("beschreibung") or "")
        if not m:
            continue
        h1, m1, h2, m2 = map(int, m.groups())
        if h1 > 23 or h2 > 24 or m1 > 59 or m2 > 59:
            continue
        minuten = (h2 * 60 + m2) - (h1 * 60 + m1)
        summe += (minuten if minuten > 0 else minuten + 24 * 60) / 60
        gefunden = True
    return round(summe, 2) if gefunden else None


def _viertel(x):
    return round(x * 4) / 4


def standard(a):
    return {"vorbereitung": float(a.get("aufwand_vorbereitung") or 0), "aufbau": float(a.get("aufwand_aufbau") or 0),
            "abbau": float(a.get("aufwand_abbau") or 0)}


def _muster(tb):
    """Text-Vorlage des Rechnungspostens als Muster – {von}/{bis} passen auf Uhrzeiten (wie tbMuster in app.js)."""
    teile = re.split(r"\{(?:von|bis)\}", tb.get("text") or "")
    return re.compile("^" + r"(\d{1,2}:\d{2})".join(re.escape(t) for t in teile) + "$")


def posten_zu(positionen, bausteine):
    """Rechnungsposten der ersten Leistungs-Position: Vorlage passt genau, sonst steht die Bezeichnung im Text."""
    for p in positionen:
        t = (p.get("beschreibung") or "").strip()
        if not t or p.get("anzahlung_id") or re.match(r"(Anzahlung|abzüglich Anzahlung)\b", t):
            continue
        return (next((tb for tb in bausteine if tb.get("text") and _muster(tb).match(t)), None)
                or next((tb for tb in bausteine if tb.get("titel") and tb["titel"].lower() in t.lower()), None))
    return None


def _auftritte(con, a, jahr=None, ids=None):
    std = standard(a)
    bausteine = [dict(r) for r in con.execute("SELECT * FROM textbausteine ORDER BY length(titel) DESC")]
    eingetragen = {r["rechnung_id"]: dict(r) for r in con.execute("SELECT * FROM aufwand")}
    fahrten, ohne_zeit = {}, []   # rechnung_id → (km, Kosten, Stunden, Route?)
    for f in con.execute("SELECT rechnung_id, start, ziel, km_einfach, hin_zurueck, km_satz FROM fahrten"
                         " WHERE rechnung_id IS NOT NULL AND km_einfach IS NOT NULL"):
        km = f["km_einfach"] * (2 if f["hin_zurueck"] else 1)
        kmh = strecken.fahrzeit_kmh(f["start"], f["ziel"])
        if not kmh and f["start"] and f["ziel"]:
            ohne_zeit.append((f["start"], f["ziel"]))
        alt = fahrten.get(f["rechnung_id"], (0.0, 0.0, 0.0, True))
        fahrten[f["rechnung_id"]] = (alt[0] + km, alt[1] + km * (f["km_satz"] or 0), alt[2] + km / (kmh or KMH), alt[3] and bool(kmh))
    out = []
    for r in db.list_invoices():
        if r.get("storno_von") or r.get("storniert_durch") or r.get("rechnungsart") == "anzahlung":
            continue
        if ids is not None and r["id"] not in ids:
            continue
        pos = [p for p in r["positionen"] if not p.get("anzahlung_id")]
        tag = max((p.get("lieferdatum") or "" for p in pos), default="") or r["datum"]
        if jahr and not tag.startswith(str(jahr)):
            continue
        gage = round(sum(float(p.get("preis") or 0) for p in pos), 2)
        if gage <= 0:
            continue
        km, fahrtkosten, fahrzeit, route = fahrten.get(r["id"], (0.0, 0.0, 0.0, False))
        e = eingetragen.get(r["id"], {})
        tb = posten_zu(pos, bausteine) or {}
        je_posten = {k: tb[f"aufwand_{k}"] for k in std if tb.get(f"aufwand_{k}") is not None}
        vorschlag = {"spiel": spielzeit(pos), **std, **je_posten, "fahrt": _viertel(fahrzeit) if km else 0.0}
        eigen = sorted(k for k in TEILE if e.get(k) is not None)
        geschaetzt = {k for k in TEILE if e.get(k) is None}
        werte = vorschlag | {k: e[k] for k in eigen}
        if werte["spiel"] is None:
            continue                          # ohne Spielzeit kein Auftritt (z. B. Technikverleih, Gutschein)
        stunden = round(sum(werte.values()), 2)
        rest = round(gage - fahrtkosten, 2)
        out.append({"rechnung_id": r["id"], "nummer": r["nummer"], "datum": tag, "kunde": (r.get("kunde") or {}).get("name", ""),
                    "anlass": _anlass(pos), "gage": gage, "fahrtkosten": round(fahrtkosten, 2), "km": round(km, 1), "fahrzeit_route": bool(km and route),
                    "stunden": werte, "summe_stunden": stunden, "geschaetzt": sorted(geschaetzt - {"spiel", "fahrt"}),
                    "eigen": eigen, "vorschlag": vorschlag, "posten": tb.get("titel") if je_posten else None,
                    "pro_stunde": round(rest / stunden, 2) if stunden else None})
    if ohne_zeit and a.get("kartendienst"):   # Strecken von vor 1.19: Fahrzeit im Hintergrund nachholen
        import finanzen
        if not _nachholen.locked():
            finanzen._im_hintergrund(_fahrzeiten_holen, ohne_zeit)
    return sorted(out, key=lambda x: x["datum"], reverse=True)


_nachholen = threading.Lock()


def _fahrzeiten_holen(paare):
    if not _nachholen.acquire(blocking=False):
        return
    try:
        import finanzen
        strecken.fahrzeit_nachholen(paare, finanzen._ssl())
    except Exception:   # noqa: BLE001 – nur Zusatz, im Hintergrund
        pass
    finally:
        _nachholen.release()


def _anlass(pos):
    t = (pos[0].get("beschreibung") or "") if pos else ""
    teile = [x.strip() for x in t.split("–")]
    return teile[1] if len(teile) >= 3 else ""


def _einstellungen():
    from main import absender
    return absender()


@bp.get("/api/stundenlohn")
def liste():
    """?jahr=2026 oder ?rechnungen=1,2,3 → {auftritte, schnitt, standard}. Schnitt = Summe Rest / Summe Stunden."""
    jahr = request.args.get("jahr")
    ids = request.args.get("rechnungen")
    if jahr and not re.fullmatch(r"\d{4}", jahr):
        return jsonify({"error": "Ungültiges Jahr"}), 400
    try:
        ids = {int(x) for x in ids.split(",") if x} if ids else None
    except ValueError:
        return jsonify({"error": "Ungültige Rechnungen"}), 400
    a = _einstellungen()
    with db.connect() as con:
        auftritte = _auftritte(con, a, jahr=jahr if not ids else None, ids=ids)
    stunden = sum(x["summe_stunden"] for x in auftritte)
    rest = sum(x["gage"] - x["fahrtkosten"] for x in auftritte)
    return jsonify({"auftritte": auftritte, "schnitt": round(rest / stunden, 2) if stunden else None,
                    "stunden": round(stunden, 2), "standard": standard(a)})


@bp.put("/api/stundenlohn/<int:rid>")
def speichern(rid):
    """{spiel, vorbereitung, aufbau, abbau, fahrt} in Stunden; leer/None = Standard bzw. aus der Rechnung."""
    if not db.get_invoice(rid):
        abort(404)
    d = request.get_json(silent=True) or {}
    werte = {}
    for k in TEILE:
        v = d.get(k)
        if v in (None, ""):
            werte[k] = None
            continue
        try:
            werte[k] = round(float(str(v).replace(",", ".")), 2)
        except ValueError:
            return jsonify({"error": f"„{k}“ muss eine Zahl sein"}), 400
        if not 0 <= werte[k] <= 48:
            return jsonify({"error": "Stunden zwischen 0 und 48"}), 400
    with db.connect() as con:
        if all(v is None for v in werte.values()):
            con.execute("DELETE FROM aufwand WHERE rechnung_id = ?", (rid,))
        else:
            con.execute(f"INSERT INTO aufwand (rechnung_id, {', '.join(TEILE)}) VALUES (?, ?, ?, ?, ?, ?)"
                        f" ON CONFLICT(rechnung_id) DO UPDATE SET {', '.join(f'{k} = excluded.{k}' for k in TEILE)}",
                        (rid, *[werte[k] for k in TEILE]))
        x = _auftritte(con, _einstellungen(), ids={rid})
    return jsonify(x[0] if x else None)

