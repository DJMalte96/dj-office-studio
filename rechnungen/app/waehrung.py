"""Seit 1.18: Ausgaben in Fremdwährung (Dollar, Pfund, Franken) – erkennen und in Euro umrechnen.

In der EÜR zählt der Euro-Betrag, der tatsächlich abgebucht wurde. Die App schlägt ihn vor: Originalbetrag geteilt
durch den Referenzkurs der Europäischen Zentralbank vom Zahltag (am Wochenende/Feiertag der letzte Kurs davor).
Übertragen werden nur Währung und Datum. Kurse werden in der Datenbank zwischengespeichert (Tabelle wechselkurse).
"""
import csv
import io
import math
import re
import urllib.request
from datetime import date, timedelta

import db

# Kürzel → Erkennungsmuster im Beleg. „$“ allein gilt als US-Dollar.
WAEHRUNGEN = {
    "USD": r"US\$|USD|\$",
    "GBP": r"GBP|£",
    "CHF": r"CHF",
}
NAMEN = {"USD": "US-Dollar", "GBP": "Britisches Pfund", "CHF": "Schweizer Franken"}
EZB = ("https://data-api.ecb.europa.eu/service/data/EXR/D.{w}.EUR.SP00.A"
       "?startPeriod={von}&endPeriod={bis}&format=csvdata")
NETZ = True   # Tests: False → nie ins Internet


class KursFehler(Exception):
    pass


def erkennen(text):
    """Fremdwährung des Belegs oder None. Nennt der Beleg auch Euro (€/EUR), gilt er als Euro-Beleg."""
    if re.search(r"€|(?<![A-Z])EUR(?![A-Z])", text or ""):
        return None
    for kuerzel, muster in WAEHRUNGEN.items():
        if re.search(rf"(?<![A-Za-z]){muster}", text or ""):
            return kuerzel
    return None


def als_euro_zeilen(zeilen, kuerzel):
    """Zeilen so umschreiben, dass die vorhandene Betragssuche (sucht € / EUR) die Fremdwährung findet."""
    muster = re.compile(rf"(?<![A-Za-z])(?:{WAEHRUNGEN[kuerzel]})")
    return [muster.sub(" EUR ", z) for z in zeilen]


def _abrufen(kuerzel, von, bis):
    """Kurse von der EZB → {datum: kurs} (Einheiten Fremdwährung je 1 Euro)."""
    if not NETZ:
        raise KursFehler("Kein Internet (Testbetrieb)")
    from main import _ssl_kontext
    from strecken import KENNUNG
    url = EZB.format(w=kuerzel, von=von.isoformat(), bis=bis.isoformat())
    req = urllib.request.Request(url, headers={"User-Agent": KENNUNG, "Accept": "text/csv"})
    try:
        with urllib.request.urlopen(req, timeout=10, context=_ssl_kontext()) as r:
            text = r.read(200_000).decode("utf-8", "replace")
    except Exception as e:
        raise KursFehler(f"Wechselkurs nicht abrufbar ({type(e).__name__})") from e
    kurse = {}
    for zeile in csv.DictReader(io.StringIO(text)):
        try:
            k = float(zeile["OBS_VALUE"])
            date.fromisoformat(zeile["TIME_PERIOD"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(k) and k > 0:
            kurse[zeile["TIME_PERIOD"]] = k
    return kurse


def _nur_wochenende(von, bis):
    """Liegen zwischen von (ausschließlich) und bis (einschließlich) nur Samstage und Sonntage?"""
    return all((von + timedelta(days=i)).weekday() >= 5 for i in range(1, (bis - von).days + 1))


def kurs(kuerzel, tag):
    """(Kurs, Kursdatum) für den Tag oder den letzten Handelstag davor. KursFehler, wenn nichts zu bekommen ist."""
    if kuerzel not in WAEHRUNGEN:
        raise KursFehler(f"Unbekannte Währung {kuerzel}")
    tag = min(date.fromisoformat(str(tag)[:10]), date.today())
    von = tag - timedelta(days=10)
    with db.connect() as con:
        r = con.execute("SELECT datum, kurs FROM wechselkurse WHERE waehrung = ? AND datum BETWEEN ? AND ? ORDER BY datum DESC LIMIT 1",
                        (kuerzel, von.isoformat(), tag.isoformat())).fetchone()
        # Zwischenspeicher reicht, wenn zwischen gespeichertem Kurs und dem Tag nur Wochenende liegt (Samstag/Sonntag:
        # die EZB veröffentlicht nichts). Sonst neu abrufen – ein früherer Abruf kann vor dem Tag geendet haben.
        if r and _nur_wochenende(date.fromisoformat(r["datum"]), tag):
            return r["kurs"], r["datum"]
    kurse = _abrufen(kuerzel, von, tag)
    with db.connect() as con:
        con.executemany("INSERT OR REPLACE INTO wechselkurse (waehrung, datum, kurs) VALUES (?, ?, ?)",
                        [(kuerzel, d, k) for d, k in kurse.items()])
    passend = sorted(d for d in kurse if d <= tag.isoformat())
    if not passend:
        raise KursFehler(f"Kein Wechselkurs für {NAMEN.get(kuerzel, kuerzel)} um den {tag:%d.%m.%Y}")
    return kurse[passend[-1]], passend[-1]


def umrechnen(betrag, kuerzel, tag):
    """→ {"euro", "kurs", "kurs_datum"} – Euro-Betrag gerundet auf Cent."""
    if not math.isfinite(float(betrag)):
        raise ValueError("Betrag ungültig")
    k, k_datum = kurs(kuerzel, tag)
    return {"euro": round(float(betrag) / k, 2), "kurs": k, "kurs_datum": k_datum}


def geld(betrag, kuerzel):
    t = f"{float(betrag):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{t} {kuerzel}"
