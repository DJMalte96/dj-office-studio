"""Seit 1.27.6: Protokoll der App zum Herunterladen (⚙ Einstellungen → Über die App → Protokoll herunterladen).

Alles, was die App ausgibt (Meldungen, Warnungen, Fehler mit Ablauf), landet mit Uhrzeit in
<Datenordner>/protokoll.txt – in Home Assistant zusätzlich wie bisher im Add-on-Protokoll, in der Desktop-App
(ohne Konsole) nur in der Datei. Wird die Datei größer als MAX_GROESSE, wird sie beim Start zu protokoll.1.txt
(die vorige .1 fällt weg) – so bleibt es klein.

Beim Herunterladen stehen oben Version und System; E-Mail-Adressen und IBANs sind unkenntlich gemacht, damit
man das Protokoll bedenkenlos weitergeben kann (Namen von Kunden oder Dateien können trotzdem vorkommen)."""
import os
import platform
import re
import sys
import threading
from datetime import datetime
from pathlib import Path

from flask import Blueprint, Response

bp = Blueprint("applog", __name__)

NAME = "protokoll.txt"
ALT = "protokoll.1.txt"
MAX_GROESSE = 5 * 1024 * 1024        # danach beim Start umbenennen
MAX_DOWNLOAD = 3 * 1024 * 1024       # so viel vom Ende kommt in den Download


def ordner():
    return Path(os.environ.get("DATA_DIR", "/data"))


def drehen(pfad):
    """Zu große Protokolldatei beiseitelegen (beim Start)."""
    try:
        if pfad.exists() and pfad.stat().st_size > MAX_GROESSE:
            os.replace(pfad, pfad.with_name(ALT))
    except OSError:
        pass


class _Mitschrift:
    """Ersatz für sys.stdout/sys.stderr: schreibt jede Zeile mit Uhrzeit in die Datei (und ggf. weiter an die Konsole)."""

    def __init__(self, datei, weiter, sperre):
        self._datei, self._weiter, self._sperre = datei, weiter, sperre
        self._zeilenanfang = True

    def write(self, text):
        if not text:
            return 0
        if self._weiter is not None:
            try:
                self._weiter.write(text)
            except (OSError, ValueError):
                pass
        with self._sperre:
            try:
                teile = []
                for stueck in text.splitlines(keepends=True):
                    if self._zeilenanfang:
                        teile.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S "))
                    teile.append(stueck)
                    self._zeilenanfang = stueck.endswith("\n")
                self._datei.write("".join(teile))
            except (OSError, ValueError):
                pass
        return len(text)

    def flush(self):
        for f in (self._weiter, self._datei):
            try:
                if f is not None:
                    f.flush()
            except (OSError, ValueError):
                pass

    def isatty(self):
        return False

    @property
    def encoding(self):
        return "utf-8"

    def fileno(self):   # manche Bibliotheken fragen danach
        if self._weiter is not None:
            return self._weiter.fileno()
        return self._datei.fileno()


def einrichten(pfad=None, konsole=True):
    """Ausgaben mitschreiben. konsole=False: nur in die Datei (Desktop-App ohne Konsole)."""
    pfad = Path(pfad) if pfad else ordner() / NAME
    try:
        pfad.parent.mkdir(parents=True, exist_ok=True)
        drehen(pfad)
        datei = open(pfad, "a", encoding="utf-8", buffering=1, errors="replace")
    except OSError:
        return None
    sperre = threading.Lock()
    sys.stdout = _Mitschrift(datei, sys.__stdout__ if konsole else None, sperre)
    sys.stderr = _Mitschrift(datei, sys.__stderr__ if konsole else None, sperre)
    print(f"--- Start: DJ Office Studio {_version()} · {_system()} ---", flush=True)
    return pfad


def _version():
    """Version aus config.yaml – bewusst ohne „import main“: am Desktop läuft einrichten(), bevor die Datenordner
    eingestellt sind, und main/db dürfen erst danach geladen werden (sonst sucht die App ihre Daten unter /data)."""
    hier = os.path.dirname(os.path.abspath(__file__))
    for pfad in (os.path.join(hier, "config.yaml"), os.path.join(hier, "..", "config.yaml")):
        try:
            with open(pfad, encoding="utf-8") as f:
                for zeile in f:
                    if zeile.startswith("version:"):
                        return zeile.split(":", 1)[1].strip().strip('"\'')
        except OSError:
            continue
    return ""


def _system():
    art = "Desktop" if os.environ.get("DJOS_DESKTOP") == "1" else "Home Assistant"
    return f"{art} · {platform.system()} {platform.release()} ({platform.machine()}) · Python {platform.python_version()}"


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b")


def unkenntlich(text):
    text = _EMAIL.sub("‹E-Mail›", text)
    return _IBAN.sub(lambda m: m.group(0)[:2] + "…" + re.sub(r"\s", "", m.group(0))[-4:], text)


def _ende(pfad, groesse):
    try:
        with open(pfad, "rb") as f:
            f.seek(0, os.SEEK_END)
            laenge = f.tell()
            f.seek(max(0, laenge - groesse))
            daten = f.read()
        if laenge > groesse:   # angeschnittene erste Zeile weglassen
            daten = daten.split(b"\n", 1)[-1]
        return daten.decode("utf-8", errors="replace")
    except OSError:
        return ""


def inhalt():
    """Text für den Download: Kopf + das Ende von protokoll.1.txt und protokoll.txt (zusammen höchstens MAX_DOWNLOAD)."""
    sys.stdout.flush()
    sys.stderr.flush()
    o = ordner()
    jetzt = _ende(o / NAME, MAX_DOWNLOAD)
    rest = MAX_DOWNLOAD - len(jetzt.encode("utf-8"))
    vorher = _ende(o / ALT, rest) if rest > 64 * 1024 else ""
    kopf = [f"DJ Office Studio {_version()} – Protokoll", f"System: {_system()}",
            f"Erstellt: {datetime.now():%d.%m.%Y %H:%M:%S}",
            "E-Mail-Adressen und IBANs sind unkenntlich gemacht.", "=" * 60, ""]
    if not jetzt and not vorher:
        kopf.append("(Noch keine Einträge.)")
    teile = ["\n".join(kopf)]
    if vorher:
        teile.append("--- ältere Einträge (protokoll.1.txt) ---\n" + vorher)
    if jetzt:
        teile.append(jetzt)
    return unkenntlich("\n".join(teile))


@bp.get("/api/protokoll")
def herunterladen():
    name = f"DJ-Office-Studio-Protokoll-{datetime.now():%Y-%m-%d}.txt"
    return Response(inhalt().encode("utf-8"), mimetype="text/plain; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})
