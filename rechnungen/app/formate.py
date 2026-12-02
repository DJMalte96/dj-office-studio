"""Gemeinsame Schreibweisen für Texte, Meldungen und Tabellen (seit 1.19.2 an einer Stelle statt in jedem Modul).

Bewusst nicht hier: das PDF schreibt Beträge anders („960,- Euro“, pdf.fmt_euro), die E-Rechnung mit Punkt (zugferd),
DATEV ohne Vorzeichen (datev._betrag).
"""
import re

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
