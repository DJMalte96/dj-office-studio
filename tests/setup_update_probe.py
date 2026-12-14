"""Seit 1.27.7: Selbst-Update unter Windows mit der echten Setup.exe – so, wie die App es macht.

    python tests/setup_update_probe.py <Setup.exe> <App-Ordner> <Version>

Startet das Hilfsskript aus selbstupdate.py (wartet auf die „alte App“, führt das Setup still in den App-Ordner aus,
schreibt ins Protokoll, startet die App) und prüft danach:
- Setup lief durch (Code 0), Programm und Deinstallationsprogramm liegen im App-Ordner
- Reste der alten Version in _internal sind weg (das Setup ersetzt den Programmteil)
- im Protokoll steht „Update auf <Version> installiert“, die App wurde wieder gestartet, der Arbeitsordner ist weg
Funktioniert für eine installierte App ebenso wie für einen entpackten ZIP-Ordner (der dabei zur Installation wird).
Gestartet wird nichts Echtes: DJOS_UPDATE_START zeigt auf ein kleines Skript, das nur mitschreibt.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rechnungen" / "app"))
import selbstupdate  # noqa: E402


def main():
    setup, app, version = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
    assert (app / "DJ Office Studio.exe").is_file(), f"keine App in {app}"
    rest = app / "_internal" / "rest-der-alten-version.txt"
    rest.write_text("alt", encoding="utf-8")

    hilfe = Path(tempfile.mkdtemp(prefix="djos-setup-probe-"))
    gestartet = hilfe / "gestartet.txt"
    starter = hilfe / "starter.cmd"
    starter.write_text(f'@echo %~1>>"{gestartet}"\r\n', encoding="ascii")
    os.environ["DJOS_UPDATE_START"] = str(starter)
    protokoll = hilfe / "protokoll.txt"
    protokoll.write_text("", encoding="utf-8")

    arbeit = Path(tempfile.mkdtemp(prefix=".djos-update-", dir=app.parent))   # wie in der App: neben dem App-Ordner
    kopie = arbeit / setup.name
    shutil.copy2(setup, kopie)
    alt = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2)"])   # steht für die alte App
    p = selbstupdate.hilfsskript_starten("win", app, kopie, arbeit, pid=alt.pid, version=version, protokoll=protokoll)
    code = p.wait(timeout=600)
    alt.wait()
    for _ in range(20):
        if gestartet.exists():
            break
        time.sleep(0.5)
    notiz = protokoll.read_text(encoding="utf-8-sig", errors="replace")
    print(f"Code {code} · Protokoll: {notiz.strip()!r}")
    assert code == 0, f"Setup fehlgeschlagen: {notiz}"
    assert (app / "DJ Office Studio.exe").is_file()
    assert (app / "unins000.exe").is_file(), "nach dem Update fehlt das Deinstallationsprogramm"
    assert not rest.exists(), "Reste der alten Version sollten weg sein"
    assert f"Update auf {version} installiert" in notiz
    assert str(app / "DJ Office Studio.exe") in gestartet.read_text(encoding="utf-8", errors="replace"), "App sollte starten"
    assert not arbeit.exists(), "Arbeitsordner sollte weg sein"
    print(f"Update per Setup in {app} in Ordnung")


if __name__ == "__main__":
    main()
