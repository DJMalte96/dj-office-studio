"""Seit 1.21: Probe des Tausch-Skripts aus selbstupdate.py auf dem echten System (Windows: PowerShell, macOS: bash).

    python tests/selbstupdate_probe.py

Baut eine Schein-App (alt) und eine Schein-App (neu), startet das Hilfsskript wie die App es tut und prüft:
1. Tauschen klappt → neue Version an der alten Stelle, alte entfernt, neue gestartet.
2. Neue Version fehlt → alte Version bleibt bzw. kommt zurück und wird wieder gestartet.
Gestartet wird nichts Echtes: DJOS_UPDATE_START zeigt auf ein kleines Skript, das nur mitschreibt.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rechnungen" / "app"))
import selbstupdate  # noqa: E402

WIN = sys.platform == "win32"
ART = "win" if WIN else "mac"


def app_bauen(ordner, inhalt):
    if ART == "mac":
        app = ordner / "DJ Office Studio.app"
        exe = app / "Contents" / "MacOS" / "DJ Office Studio"
    else:
        app = ordner / "DJ Office Studio"
        exe = app / "DJ Office Studio.exe"
    exe.parent.mkdir(parents=True)
    exe.write_text(inhalt, encoding="utf-8")
    (app / "Unterordner").mkdir()
    (app / "Unterordner" / "teil.txt").write_text(inhalt, encoding="utf-8")
    return app, exe


def starter(ordner):
    protokoll = ordner / "gestartet.txt"
    if WIN:
        s = ordner / "starter.cmd"
        s.write_text(f'@echo %~1>>"{protokoll}"\r\n', encoding="ascii")
    else:
        s = ordner / "starter.sh"
        s.write_text(f'#!/bin/bash\necho "$1" >> "{protokoll}"\n', encoding="utf-8")
        s.chmod(0o755)
    return s, protokoll


def kurzer_prozess():
    """Ein Prozess, der gleich endet – steht für die alte App, auf die das Skript wartet."""
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2)"])


def lauf(fall):
    basis = Path(tempfile.mkdtemp(prefix="djos-probe-"))
    app, exe = app_bauen(basis, "alt")
    arbeit = Path(tempfile.mkdtemp(prefix=".djos-update-", dir=basis))
    if fall == "ok":
        neu, _ = app_bauen(arbeit / "neu", "neu")
    else:
        neu = arbeit / "neu" / app.name      # fehlt absichtlich
    s, protokoll = starter(basis)
    os.environ["DJOS_UPDATE_START"] = str(s)
    alt = kurzer_prozess()
    p = selbstupdate.hilfsskript_starten(ART, app, neu, arbeit, pid=alt.pid)
    code = p.wait(timeout=240)
    alt.wait()
    for _ in range(20):   # Windows: Ausgabe des Starters kommt evtl. einen Moment später
        if protokoll.exists():
            break
        time.sleep(0.5)
    inhalt = exe.read_text(encoding="utf-8") if exe.exists() else None
    gestartet = protokoll.read_text(encoding="utf-8", errors="replace") if protokoll.exists() else ""
    rest = sorted(x.name for x in basis.iterdir())
    print(f"[{fall}] Code {code} · Programm: {inhalt!r} · gestartet: {gestartet.strip()!r} · Ordner: {rest}")
    return code, inhalt, gestartet, basis, app


def main():
    code, inhalt, gestartet, basis, app = lauf("ok")
    assert code == 0, "Tauschen sollte klappen"
    assert inhalt == "neu", "neue Version gehört an die alte Stelle"
    assert (app / "Unterordner" / "teil.txt").read_text(encoding="utf-8") == "neu"
    assert not (basis / (app.name + ".alt-update")).exists(), "alte Version sollte weg sein"
    assert not any(x.name.startswith(".djos-update-") for x in basis.iterdir()), "Arbeitsordner sollte weg sein"
    assert app.name in gestartet, "neue Version sollte gestartet werden"

    code, inhalt, gestartet, basis, app = lauf("fehlt")
    assert code == 1, "ohne neue Version muss das Skript scheitern"
    assert inhalt == "alt", "alte Version muss bleiben"
    assert not (basis / (app.name + ".alt-update")).exists()
    assert app.name in gestartet, "alte Version sollte wieder gestartet werden"
    print("Selbst-Update-Probe in Ordnung")


if __name__ == "__main__":
    main()
