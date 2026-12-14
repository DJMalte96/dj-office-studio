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
    if WIN:   # seit 1.27.6: mit dem Installer eingerichtet – Deinstallationsprogramm liegt im App-Ordner
        (app / "unins000.exe").write_text("deinstaller", encoding="utf-8")
        (app / "unins000.dat").write_text("liste", encoding="utf-8")
    arbeit = Path(tempfile.mkdtemp(prefix=".djos-update-", dir=basis))
    if fall == "ok":
        neu, _ = app_bauen(arbeit / "neu", "neu")
    else:
        neu = arbeit / "neu" / app.name      # fehlt absichtlich
    s, protokoll = starter(basis)
    os.environ["DJOS_UPDATE_START"] = str(s)
    alt = kurzer_prozess()
    p = selbstupdate.hilfsskript_starten(ART, app, neu, arbeit, pid=alt.pid, version="9.9.9")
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


def eintrag(version=None):
    """Windows: Eintrag des Installers unter „Apps“ anlegen (version) bzw. lesen (None)."""
    import winreg
    if version is not None:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, selbstupdate.UNINSTALL_SCHLUESSEL) as k:
            winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, version)
        return version
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, selbstupdate.UNINSTALL_SCHLUESSEL) as k:
        return winreg.QueryValueEx(k, "DisplayVersion")[0]


def main():
    if WIN:
        eintrag("1.0.0")
    code, inhalt, gestartet, basis, app = lauf("ok")
    assert code == 0, "Tauschen sollte klappen"
    assert inhalt == "neu", "neue Version gehört an die alte Stelle"
    assert (app / "Unterordner" / "teil.txt").read_text(encoding="utf-8") == "neu"
    assert not (basis / (app.name + ".alt-update")).exists(), "alte Version sollte weg sein"
    assert not any(x.name.startswith(".djos-update-") for x in basis.iterdir()), "Arbeitsordner sollte weg sein"
    assert app.name in gestartet, "neue Version sollte gestartet werden"
    if WIN:
        assert (app / "unins000.exe").read_text(encoding="utf-8") == "deinstaller", "Deinstaller muss das Update überstehen"
        assert (app / "unins000.dat").exists()
        assert eintrag() == "9.9.9", "Version unter „Apps“ sollte nachgezogen sein"
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, selbstupdate.UNINSTALL_SCHLUESSEL)

    code, inhalt, gestartet, basis, app = lauf("fehlt")
    assert code == 1, "ohne neue Version muss das Skript scheitern"
    assert inhalt == "alt", "alte Version muss bleiben"
    assert not (basis / (app.name + ".alt-update")).exists()
    assert app.name in gestartet, "alte Version sollte wieder gestartet werden"
    lange_pfade()
    print("Selbst-Update-Probe in Ordnung")


def lange_pfade():
    """Seit 1.27.6: Auspacken/Löschen klappt auch, wenn die Pfade im Arbeitsordner über 260 Zeichen lang werden
    (unter Windows scheiterte das Update von 1.27.4 an einer Datei von factur-x mit sehr langem Namen)."""
    import zipfile
    basis = Path(tempfile.mkdtemp(prefix="djos-lang-")) / ("Ordner-mit-langem-Namen-" * 3).rstrip("-")
    basis.mkdir()
    lang_name = "DJ Office Studio/_internal/facturx/xsd_and_schematron/facturx-en16931/" + \
        "Factur-X_1.09_EN16931_urn_un_unece_uncefact_data_standard_ReusableAggregateBusinessInformationEntity_100.xsd"
    zip_pfad = basis / "paket.zip"
    with zipfile.ZipFile(zip_pfad, "w") as z:
        z.writestr("DJ Office Studio/DJ Office Studio.exe", "neu")
        z.writestr(lang_name, "<xsd/>")
    arbeit = basis / ".djos-update-abcdefgh"
    ziel = arbeit / "neu"
    gesamt = len(str(ziel / lang_name))
    print(f"[lang] längster Pfad beim Auspacken: {gesamt} Zeichen")
    assert gesamt > 260 or not WIN, "Probe muss über die Windows-Grenze gehen"
    neu = selbstupdate._auspacken(zip_pfad, ziel, "win")
    assert (neu / "DJ Office Studio.exe").is_file()
    assert (selbstupdate.lang(ziel) / lang_name).read_text(encoding="utf-8") == "<xsd/>"
    selbstupdate.entfernen(arbeit)
    assert not arbeit.exists(), "Arbeitsordner mit langen Pfaden muss sich löschen lassen"


if __name__ == "__main__":
    main()
