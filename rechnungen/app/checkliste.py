"""Seit 1.25: Jahres-Checkliste vor der Steuererklärung (Finanzen → EÜR & Export).

Was für ein Jahr noch fehlt, bevor die Zahlen an den Steuerberater bzw. in die Steuererklärung gehen:
- von selbst geprüft: die Prüfliste der EÜR (Belege, Bezahlt-Datum, Fahrten, Bewirtung …), nicht bestätigte
  Abo-Abbuchungen, „Doppelt bezahlt?“, der Datencheck und die letzte geprüfte Sicherung
- von Hand abzuhaken: was die App nicht wissen kann (Kontoauszüge durchgesehen, Bargeld erfasst …)
Am Ende stehen „Jahr abschließen“ und „An den Steuerberater senden“. Die Checkliste ändert nichts an den Zahlen.
"""
from datetime import datetime

from flask import Blueprint, jsonify, request

import db
import finanzen

bp = Blueprint("checkliste", __name__)

HAKEN = (
    ("konto", "Kontoauszüge durchgesehen – jede Zahlung fürs Geschäft ist als Rechnung, Ausgabe oder Einnahme erfasst"),
    ("bar", "Bar erhaltenes Geld ohne Rechnung (z. B. mit Quittung) als sonstige Einnahme erfasst"),
    ("privat", "Mit privatem Geld bezahlte Ausgaben fürs Geschäft nachgetragen"),
)
SICHERUNG_TAGE = 14
_EINSTELLUNG = "checkliste_haken"


def _haken_alle():
    h = db.get_settings().get(_EINSTELLUNG)
    return h if isinstance(h, dict) else {}


def haken(jahr):
    return {k for k in _haken_alle().get(str(jahr), []) if k in dict(HAKEN)}


def _punkt(stufe, text, aktion=None, klein=None, schluessel=None):
    return {"stufe": stufe, "text": text, "aktion": aktion, "klein": klein, "schluessel": schluessel}


def punkte(jahr, e=None, a=None):
    """→ {punkte, erledigt, gesamt}. stufe: ok | warn (noch zu tun) | info (nur Hinweis) | haken (von Hand)."""
    jahr = str(jahr)
    a = a if a is not None else finanzen._einstellungen()
    e = e if e is not None else finanzen.euer(jahr)
    liste = [_punkt(p["stufe"], p["text"], p.get("aktion")) for p in e["pruefliste"]]

    import abos   # zur Laufzeit (abos bindet finanzen ein)
    offen = abos.offene_im_jahr(int(jahr))
    liste.append(_punkt("warn", f"{len(offen)} Abo-Abbuchung{'' if len(offen) == 1 else 'en'} nicht bestätigt", "ausgaben",
                        " · ".join(f"{f['lieferant']} {finanzen._de_datum(f['datum'])}" for f in offen[:4]) + (" …" if len(offen) > 4 else ""))
                 if offen else _punkt("ok", "Alle Abo-Abbuchungen bestätigt"))

    doppelt = finanzen.doppelt_bezahlt(jahr)
    liste.append(_punkt("warn", f"{len(doppelt)} Ausgabe{'' if len(doppelt) == 1 else 'n'} vielleicht doppelt bezahlt", "ausgaben",
                        " · ".join(f"{p['a']['lieferant']} {finanzen._euro(p['a']['betrag'])}" for p in doppelt[:4]))
                 if doppelt else _punkt("ok", "Keine doppelt erfassten Ausgaben gefunden"))

    import pruefung   # zur Laufzeit (pruefung bindet viel ein)
    s = pruefung.stand()
    da, si = s.get("daten") or {}, s.get("sicherung") or {}
    if not da:
        liste.append(_punkt("info", "Datencheck noch nicht gelaufen", "pruefung"))
    elif da.get("ok"):
        liste.append(_punkt("ok", f"Datencheck ohne Probleme ({finanzen._de_datum(da.get('am', '')[:10])})"))
    else:
        n = da.get("anzahl") or len(da.get("funde") or [])
        liste.append(_punkt("warn", f"Datencheck: {n} Problem{'' if n == 1 else 'e'} gefunden", "pruefung"))
    try:
        alter = (datetime.now() - datetime.fromisoformat(si.get("am", ""))).days if si else None
    except ValueError:
        alter = None
    if si and si.get("ok") and alter is not None and alter <= SICHERUNG_TAGE:
        liste.append(_punkt("ok", f"Sicherung geprüft ({finanzen._de_datum(si['am'][:10])})"))
    else:
        liste.append(_punkt("warn", "Sicherung fehlerhaft" if si and not si.get("ok") else
                            f"Keine geprüfte Sicherung in den letzten {SICHERUNG_TAGE} Tagen", "pruefung",
                            "Vor dem Abschluss eine Sicherung herunterladen – die App prüft sie dabei."))

    an = haken(jahr)
    liste += [_punkt("haken", text, schluessel=k) | {"an": k in an} for k, text in HAKEN]
    gesamt = [p for p in liste if p["stufe"] != "info"]
    erledigt = sum(p["stufe"] == "ok" or (p["stufe"] == "haken" and p["an"]) for p in gesamt)
    return {"jahr": int(jahr), "punkte": liste, "erledigt": erledigt, "gesamt": len(gesamt)}


@bp.put("/api/checkliste/<int:jahr>/haken")
def haken_setzen(jahr):
    d = request.get_json(silent=True) or {}
    if d.get("schluessel") not in dict(HAKEN) or not 2000 <= jahr <= 2100:
        return jsonify({"error": "Ungültige Anfrage"}), 400
    alle = _haken_alle()
    neu = haken(jahr) | {d["schluessel"]} if d.get("an") else haken(jahr) - {d["schluessel"]}
    alle[str(jahr)] = sorted(neu)
    db.save_settings({_EINSTELLUNG: alle})
    return jsonify(punkte(jahr))
