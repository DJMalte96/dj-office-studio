"""Seit 1.19.5: Die Belegerkennung lernt aus deinen Korrekturen – alles lokal in der eigenen Datenbank.

- Schreibweise des Lieferanten: erkannt „MUSIC STORE professional GmbH“, gespeichert „Music Store“ → künftig gleich „Music Store“.
- Kategorie nach Wörtern aus Artikeln und Beschreibung: „Decksaver“, „Plattenspieler“ … → die Kategorie, die du dafür gewählt hast.
  Das hilft vor allem bei Läden, in denen man Verschiedenes kauft (Amazon, Thomann, Baumarkt).
Die Kategorie je Lieferant lernt die App schon seit 1.19.3 aus den übernommenen Ausgaben (finanzen._kategorie_fuer).
"""
import json
import re
from collections import Counter
from datetime import datetime

import beleginhalt
import db

# Wörter, die nichts über die Art des Kaufs sagen
FUELL = set("""
und oder mit ohne für fuer von vom zum zur der die das den dem des ein eine einer einen eines im in an auf aus bei bis pro per
inkl inklusive zzgl versand versandkosten lieferung porto rabatt gutschein artikel menge stück stueck stk preis summe gesamt netto
brutto mwst ust steuer rechnung bestellung bestellnummer kunde kundennummer position pos farbe größe groesse grösse material
gewicht abmessungen länge laenge breite höhe hoehe schwarz weiss weiß black white silber grau blau rot neu new set pack
""".split())
MIN_STIMMEN = 2         # ein Wort muss mindestens zweimal für dieselbe Kategorie stehen …
ANTEIL = 0.75           # … und meistens für sie


def _jetzt():
    return datetime.now().isoformat(timespec="seconds")


def _name_schluessel(name):
    return beleginhalt._schluessel(name)[:120]


def woerter(texte):
    """Aussagekräftige Wörter aus Artikelnamen und Beschreibung (klein, ab 4 Zeichen, ohne Zahlen und Füllwörter)."""
    aus = []
    for t in texte:
        for w in re.findall(r"[^\W\d_][^\W_]*", (t or "").casefold()):
            if len(w) >= 4 and w not in FUELL and not any(c.isdigit() for c in w) and w not in aus:
                aus.append(w)
    return aus[:40]


def texte_von(ausgabe, erkannt=None):
    """Artikelnamen (falls erkannt) und Beschreibung einer Ausgabe."""
    e = erkannt if erkannt is not None else _erkannt(ausgabe)
    return namen(e.get("artikel")) + [ausgabe.get("beschreibung") or ""]


def namen(artikel):
    """Artikelnamen – erkannt_json speichert sie als Text, die Erkennung liefert {name, menge, preis}."""
    return [(p if isinstance(p, str) else (p or {}).get("name")) or "" for p in artikel or []]


def _erkannt(ausgabe):
    if isinstance(ausgabe.get("erkannt"), dict):        # schon gelesen (finanzen.holen)
        return ausgabe["erkannt"]
    try:
        return json.loads(ausgabe.get("erkannt_json") or "{}") or {}
    except (TypeError, ValueError):
        return {}


# ---------- Lieferant ----------

def lieferant(name):
    """Gelernte Schreibweise für einen erkannten Lieferanten – oder None."""
    if not name:
        return None
    with db.connect() as con:
        r = con.execute("SELECT wert FROM gelernt WHERE art = 'name' AND schluessel = ? ORDER BY anzahl DESC, am DESC LIMIT 1",
                        (_name_schluessel(name),)).fetchone()
    return r["wert"] if r else None


# ---------- Kategorie nach Wörtern ----------

def kategorie_aus_woertern(texte):
    """→ (kategorie, wort) wenn die gelernten Wörter klar für eine Kategorie sprechen, sonst (None, None)."""
    ws = woerter(texte)
    if not ws:
        return None, None
    with db.connect() as con:
        zeilen = con.execute(f"SELECT schluessel, wert, anzahl FROM gelernt WHERE art = 'wort' AND schluessel IN ({','.join('?' * len(ws))})",
                             ws).fetchall()
    je_wort = {}
    for z in zeilen:
        je_wort.setdefault(z["schluessel"], Counter())[z["wert"]] += z["anzahl"]
    stimmen, beleg = Counter(), {}
    for w, c in je_wort.items():
        k, n = c.most_common(1)[0]
        if n >= MIN_STIMMEN and n / sum(c.values()) >= ANTEIL:
            stimmen[k] += n
            beleg.setdefault(k, w)
    if not stimmen:
        return None, None
    (k, n), *rest = stimmen.most_common(2) + [(None, 0)]
    if rest and rest[0][1] * 2 > n:      # Wörter widersprechen sich → lieber nichts sagen
        return None, None
    return k, beleg[k]


# ---------- Lernen beim Speichern ----------

def merken(vorher, nachher):
    """Nach dem Speichern einer übernommenen Ausgabe: Schreibweise und Kategorie merken.
    vorher/nachher: Zeilen aus ausgaben (dict). Gibt zurück, was gelernt wurde (für die Meldung)."""
    e = _erkannt(nachher)
    gelernt = {}
    with db.connect() as con:
        erkannt_name, name = (e.get("lieferant") or "").strip(), (nachher.get("lieferant") or "").strip()
        if erkannt_name and name and erkannt_name != name and _name_schluessel(erkannt_name):
            _zaehlen(con, "name", _name_schluessel(erkannt_name), name)
            gelernt["lieferant"] = name
        k = nachher.get("kategorie")
        if k and k not in ("sonstiges", "anschaffung", "ust"):     # Anschaffung hängt am Preis, nicht an Wörtern
            ws = woerter(texte_von(nachher, e))
            # nur neu zählen, wenn sich etwas geändert hat oder die Ausgabe gerade übernommen wird
            if ws and (vorher.get("status") != "ok" or vorher.get("kategorie") != k):
                if vorher.get("status") == "ok" and vorher.get("kategorie") and vorher["kategorie"] != k:
                    con.execute(f"UPDATE gelernt SET anzahl = MAX(anzahl - 1, 0) WHERE art = 'wort' AND wert = ?"
                                f" AND schluessel IN ({','.join('?' * len(ws))})", [vorher["kategorie"], *ws])
                for w in ws:
                    _zaehlen(con, "wort", w, k)
                if vorher.get("kategorie") != k:
                    gelernt["kategorie"] = k
        con.execute("DELETE FROM gelernt WHERE anzahl <= 0")
    return gelernt


def _zaehlen(con, art, schluessel, wert):
    con.execute("INSERT INTO gelernt (art, schluessel, wert, anzahl, am) VALUES (?, ?, ?, 1, ?)"
                " ON CONFLICT(art, schluessel, wert) DO UPDATE SET anzahl = anzahl + 1, am = excluded.am",
                (art, schluessel, wert, _jetzt()))


def anzahl():
    with db.connect() as con:
        r = {z["art"]: z["n"] for z in con.execute("SELECT art, COUNT(DISTINCT schluessel) AS n FROM gelernt GROUP BY art")}
    return {"lieferanten": r.get("name", 0), "woerter": r.get("wort", 0)}


def vergessen():
    with db.connect() as con:
        con.execute("DELETE FROM gelernt")
