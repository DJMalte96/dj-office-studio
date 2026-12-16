"""Seit 1.28: Umsatzsteuer – Umstieg von der Kleinunternehmerregelung planen und Zahlen für die Voranmeldung.

Umstieg planen: „Umsatzsteuer ab 1.1. <Jahr>“ wird vorgemerkt (Einstellung ust_ab_jahr). Am 1.1. dieses Jahres stellt die
App die Kleinunternehmerregelung selbst ab (beim Start und im Hintergrund – Home Assistant läuft über Neujahr durch);
frühere Jahre behalten ihren Stand (jahr_einstellungen). Bis dahin zeigt sie, was zu tun ist, und welche Angebote und
Verträge für Feiern ab dem Umstieg noch ohne Umsatzsteuer geschrieben sind.

Voranmeldung: je Monat bzw. Quartal (Einstellung steuer_ust_va der Steuer-Fristen) die Werte zum Abtippen in ELSTER –
Kz 81 (Umsätze 19 %, volle Euro), Kz 86 (7 %), Kz 66 (Vorsteuer), Kz 83 (Vorauszahlung). Gerechnet wie in der EÜR:
Umsätze nach Zahlungseingang (Ist-Versteuerung, § 20 UStG), Vorsteuer nach Bezahlt-Datum der Ausgabe. Keine Steuerberatung.
"""
import math
from datetime import date

from flask import Blueprint, jsonify, request

import db
import formate

bp = Blueprint("umsatzsteuer", __name__)

SCHLUESSEL = "ust_ab_jahr"
ZEITRAUM_STANDARD = "quartal"


# ---------- Umstieg ----------

def geplant(s=None):
    s = s if s is not None else db.get_settings()
    j = s.get(SCHLUESSEL)
    return j if isinstance(j, int) and s.get("kleinunternehmer", True) is not False else None


def umstieg_faellig(heute=None):
    """Ist das vorgemerkte Jahr erreicht: Kleinunternehmerregelung ausschalten (frühere Jahre behalten sie). → True, wenn
    gerade umgestellt wurde."""
    heute = heute or date.today()
    s = db.get_settings()
    j = geplant(s)
    if not j or heute.year < j:
        return False
    import abschluss
    abschluss.jahre_festhalten(None, heute.year)   # bis zum Vorjahr: Kleinunternehmer (Einstellungen mit Standardwerten)
    werte = {"kleinunternehmer": False, SCHLUESSEL: None}
    if s.get("steuer_ust_va") not in ("monat", "quartal", "keine"):
        werte["steuer_ust_va"] = ZEITRAUM_STANDARD
    db.save_settings(werte)
    print(f"Umsatzsteuer: Kleinunternehmerregelung ab {j} ausgeschaltet (vorgemerkt)")
    return True


def betroffene(jahr):
    """Angebote (offen/angenommen) und Verträge für Feiern ab dem 1.1. <jahr>, die noch ohne Umsatzsteuer geschrieben sind."""
    import kundenakte
    import vertraege
    ab = f"{jahr}-01-01"
    aus = []
    for o in db.list_offers():
        feier = formate.leistungsdatum(o)
        if o.get("status") in ("offen", "angenommen") and feier >= ab and o.get("kleinunternehmer") != 0:
            aus.append({"art": "angebot", "id": o["id"], "nummer": o["nummer"], "name": o["kunde"].get("name") or "",
                        "feier": feier, "betrag": o.get("gesamt")})
    offen = {(f["art"], f["id"]) for f in kundenakte.gebuchte_feiern()}
    for v in vertraege.liste():
        if (("vertrag", v["id"]) in offen and (v.get("datum") or "") >= ab and v.get("kleinunternehmer") != 0
                and v.get("status") != "entwurf"):
            aus.append({"art": "vertrag", "id": v["id"], "nummer": v["nummer"], "name": v["kunde"].get("name") or "",
                        "feier": v["datum"][:10], "betrag": v.get("gage")})
    return sorted(aus, key=lambda x: x["feier"])


# ---------- Voranmeldung ----------

def _ist_ku(jahr):
    import finanzen
    return bool(finanzen.einstellungen_im_jahr(jahr).get("kleinunternehmer"))


def buchungen(jahr):
    """Umsatzsteuer und Vorsteuer eines Jahres → [{datum, art: umsatz|vorsteuer, satz, netto, steuer}].
    Leer für Jahre mit Kleinunternehmerregelung."""
    import finanzen
    jahr = str(jahr)
    if _ist_ku(jahr):
        return []
    aus = []
    rechnungen = db.list_invoices()
    for r in rechnungen:
        satz = r.get("ust_satz")
        if not satz:
            continue                        # unter der Kleinunternehmerregelung geschrieben
        for datum, brutto, netto in finanzen.buchungen(r, rechnungen):
            if datum.startswith(jahr):
                aus.append({"datum": datum, "art": "umsatz", "satz": float(satz), "netto": netto, "steuer": brutto - netto})
    with db.connect() as con:
        sonstige = [dict(x) for x in con.execute("SELECT * FROM einnahmen_sonstige WHERE datum LIKE ?", (f"{jahr}%",))]
        ausgaben = [dict(x) for x in con.execute(f"SELECT * FROM ausgaben WHERE status = 'ok' AND {finanzen.AUS_JAHR} = ?", (jahr,))]
    for e in sonstige:
        if e.get("ust_satz"):
            netto = e["betrag"] / (1 + e["ust_satz"] / 100)
            aus.append({"datum": e["datum"], "art": "umsatz", "satz": float(e["ust_satz"]), "netto": netto, "steuer": e["betrag"] - netto})
    ohne = finanzen.geschenke_im_jahr(ausgaben, False)["je_ausgabe"]   # Geschenke über 50 €: keine Vorsteuer
    for x in ausgaben:
        if not x.get("ust_satz") or x["kategorie"] == "ust" or ohne.get(x["id"]):
            continue
        brutto = (x["betrag"] or 0) * (1 - (x.get("privatanteil") or 0) / 100)
        tag = x["bezahlt_am"] or x["belegdatum"] or f"{jahr}-01-01"
        if tag[:4] != jahr:                  # 10-Tage-Regel: gehört in dieses Jahr
            tag = f"{jahr}-12-31" if tag[:4] > jahr else f"{jahr}-01-01"
        aus.append({"datum": tag, "art": "vorsteuer", "satz": float(x["ust_satz"]), "netto": brutto / (1 + x["ust_satz"] / 100),
                    "steuer": brutto - brutto / (1 + x["ust_satz"] / 100)})
    return aus


def zeitraum(s=None):
    s = s if s is not None else db.get_settings()
    z = s.get("steuer_ust_va")
    return z if z in ("monat", "quartal", "keine") else ZEITRAUM_STANDARD


def perioden(jahr, art=None):
    """Voranmeldungen eines Jahres → [{name, von, bis, kz81, ust19, kz86, ust7, kz66, kz83, frist, leer}]."""
    import steuerfristen
    jahr = int(jahr)
    art = art or zeitraum()
    grenzen = ([(m, m) for m in range(1, 13)] if art == "monat" else [(m, m + 2) for m in (1, 4, 7, 10)] if art == "quartal"
               else [(1, 12)])
    alle = buchungen(jahr)
    land = db.get_settings().get("bundesland") or ""
    aus = []
    for m1, m2 in grenzen:
        von, bis = f"{jahr}-{m1:02d}-01", f"{jahr}-{m2:02d}-31"
        teil = [b for b in alle if von <= b["datum"] <= bis]
        n19 = sum(b["netto"] for b in teil if b["art"] == "umsatz" and b["satz"] == 19)
        n7 = sum(b["netto"] for b in teil if b["art"] == "umsatz" and b["satz"] == 7)
        kz81, kz86 = math.floor(n19 + 1e-9), math.floor(n7 + 1e-9)   # Bemessungsgrundlage in vollen Euro (abgerundet)
        ust19, ust7 = round(kz81 * 0.19, 2), round(kz86 * 0.07, 2)
        kz66 = round(sum(b["steuer"] for b in teil if b["art"] == "vorsteuer"), 2)
        name = (f"{('Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember')[m1 - 1]} {jahr}"
                if art == "monat" else f"{m2 // 3}. Quartal {jahr}" if art == "quartal" else f"Jahr {jahr}")
        frist = (steuerfristen._werktag(date(jahr + (m2 == 12), m2 % 12 + 1, 10), land).isoformat() if art != "keine"
                 else None)
        aus.append({"name": name, "von": von, "bis": f"{jahr}-{m2:02d}-{_monatsende(jahr, m2):02d}", "kz81": kz81, "ust19": ust19,
                    "kz86": kz86, "ust7": ust7, "kz66": kz66, "kz83": round(ust19 + ust7 - kz66, 2), "frist": frist,
                    "leer": not teil})
    return aus


def _monatsende(jahr, monat):
    return ((date(jahr + (monat == 12), monat % 12 + 1, 1)) - date(jahr, monat, 1)).days


# ---------- API ----------

@bp.get("/api/umsatzsteuer")
def stand_api():
    jahr = request.args.get("jahr", type=int) or date.today().year
    s = db.get_settings()
    ku = _ist_ku(jahr)
    aus = {"jahr": jahr, "kleinunternehmer": ku, "zeitraum": zeitraum(s), "ab_jahr": geplant(s),
           "heute_ku": s.get("kleinunternehmer", True) is not False, "perioden": [] if ku else perioden(jahr, zeitraum(s))}
    if aus["ab_jahr"]:
        aus["betroffen"] = betroffene(aus["ab_jahr"])
    return jsonify(aus)


@bp.put("/api/umsatzsteuer/umstieg")
def umstieg_api():
    d = request.get_json(silent=True) or {}
    j = d.get("ab_jahr") if isinstance(d, dict) else None
    heute = date.today()
    if j in (None, "", 0):
        db.save_settings({SCHLUESSEL: None})
        return jsonify({"ok": True, "ab_jahr": None})
    if not isinstance(j, int) or not heute.year < j <= heute.year + 2:
        return jsonify({"error": f"Bitte ein Jahr ab {heute.year + 1} wählen – fürs laufende Jahr unter ⚙ Einstellungen → "
                                 "Steuer den Haken bei Kleinunternehmer entfernen."}), 400
    if db.get_settings().get("kleinunternehmer", True) is False:
        return jsonify({"error": "Die Kleinunternehmerregelung ist schon ausgeschaltet."}), 409
    db.save_settings({SCHLUESSEL: j})
    return jsonify({"ok": True, "ab_jahr": j, "betroffen": betroffene(j)})
