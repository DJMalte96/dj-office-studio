"""Gemeinsame Schreibweisen für Texte, Meldungen und Tabellen (seit 1.19.2 an einer Stelle statt in jedem Modul).

Bewusst nicht hier: das PDF schreibt Beträge anders („960,- Euro“, pdf.fmt_euro), die E-Rechnung mit Punkt (zugferd),
DATEV ohne Vorzeichen (datev._betrag).
"""
import re
from datetime import date, timedelta

_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def datum(iso):
    """„2026-11-30“ (auch mit Uhrzeit dahinter) → „30.11.2026“; alles andere → „“."""
    m = _ISO.match(str(iso or ""))
    return f"{m[3]}.{m[2]}.{m[1]}" if m else ""


def euro(v):
    """1234.5 → „1.234,50 €“."""
    return f"{float(v or 0):,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def komma(v):
    """1234.5 → „1234,50“ (für Tabellen); None → „“."""
    return "" if v is None else f"{v:.2f}".replace(".", ",")


# ---------- Zahlungsziel (seit 1.21 an einer Stelle; vorher in main, meldungen und app.js je für sich) ----------

_TAGE = re.compile(r"(\d+)\s*Tage?n?\b", re.I)
NACH_FEIER = re.compile(r"nach\s+(der|dem|ihrer|eurer|deiner|unserer)?\s*(Veranstaltung|Feier|Hochzeit|Event|Auftritt)", re.I)


def leistungsdatum(inv):
    """Letzter Leistungstag aus den Positionen (bei mehrtägigen Feiern das Ende) oder „“."""
    tage = [str(p.get("lieferdatum") or "")[:10] for p in inv.get("positionen") or []]
    return max((t for t in tage if _ISO.fullmatch(t)), default="")


def faellig(inv):
    """Fälligkeitsdatum (date) aus der Zahlungsbedingung oder None.

    „… innerhalb der nächsten 8 Tage …“ zählt ab dem Rechnungsdatum. Seit 1.21: „… 7 Tage nach der Veranstaltung …“
    zählt ab dem Leistungsdatum – oder ab dem Rechnungsdatum, wenn die Rechnung erst nach der Feier geschrieben wurde."""
    text = inv.get("zahlungsbedingung") or ""
    m = _TAGE.search(text)
    if not m or not inv.get("datum"):
        return None
    try:
        start = date.fromisoformat(str(inv["datum"])[:10])
        if NACH_FEIER.search(text) and leistungsdatum(inv):
            start = max(start, date.fromisoformat(leistungsdatum(inv)))
        return start + timedelta(days=int(m.group(1)))
    except (ValueError, OverflowError):
        return None    # kaputtes Datum (z. B. aus einer fremden Sicherung)


def nach_feier(inv):
    """Zählt die Frist ab der Feier? (Dann steht im PDF das ausgerechnete Datum dahinter.)"""
    text = inv.get("zahlungsbedingung") or ""
    return bool(_TAGE.search(text) and NACH_FEIER.search(text))
