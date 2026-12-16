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
import sys
import tempfile
from pathlib import Path

from selbstupdate_probe import kurzer_prozess, selbstupdate, starter   # liegt daneben (tests/)


def main():
    setup, app, version = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
    assert (app / "DJ Office Studio.exe").is_file(), f"keine App in {app}"
    rest = app / "_internal" / "rest-der-alten-version.txt"
    rest.write_text("alt", encoding="utf-8")

    hilfe = Path(tempfile.mkdtemp(prefix="djos-setup-probe-"))
    s, gestartet = starter(hilfe)
    os.environ["DJOS_UPDATE_START"] = str(s)
    protokoll = hilfe / "protokoll.txt"
    protokoll.write_text("", encoding="utf-8")

    arbeit = Path(tempfile.mkdtemp(prefix=".djos-update-", dir=app.parent))   # wie in der App: neben dem App-Ordner
    kopie = arbeit / setup.name
    shutil.copy2(setup, kopie)
    alt = kurzer_prozess()   # steht für die alte App
    os.chdir(app)            # wie die echte App (Verknüpfung/Doppelklick): ihr Arbeitsordner ist der App-Ordner (seit 1.28)
    p = selbstupdate.hilfsskript_starten("win", app, kopie, arbeit, pid=alt.pid, version=version, protokoll=protokoll)
    os.chdir(hilfe)
    code = p.wait(timeout=600)
    alt.wait()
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
