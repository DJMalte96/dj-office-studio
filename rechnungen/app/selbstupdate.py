"""Seit 1.21: Die Desktop-App aktualisiert sich selbst („Jetzt aktualisieren“ im Update-Hinweis).

Ablauf (im Hintergrund, Fortschritt über /api/update/stand):
  1. passendes Paket des neuesten Releases wählen (Windows, Mac Apple-Chip, Mac Intel)
  2. herunterladen und die SHA-256-Prüfsumme mit SHA256SUMS.txt des Releases vergleichen
  3. Mac: neben der installierten App auspacken und prüfen, ob das Programm darin steckt
  4. Daten sichern (Daten/Sicherungen/vor-update_…; verschlüsselt, wenn ein Sicherungs-Passwort festgelegt ist)
  5. kleines Hilfsskript starten, App beenden. Das Skript wartet, bis die App zu ist, und
     - Mac: legt die alte Version beiseite, setzt die neue an ihre Stelle, startet sie und entfernt danach die alte.
       Klappt das Tauschen nicht, kommt die alte Version zurück und startet wieder.
     - Windows (seit 1.27.7): führt die Setup.exe still aus – in den Ordner der laufenden App, auch wenn sie bisher
       als entpackte ZIP lief (dann wird daraus eine Installation mit Startmenü und Deinstallation) –, schreibt das
       Ergebnis ins Protokoll der App und startet sie wieder. Bis 1.27.6 kam unter Windows die ZIP, die deshalb
       mit 1.27.7 ein letztes Mal erscheint.
Die Daten (Dokumente/DJ Office Studio) werden dabei nicht angefasst. Bei jedem Fehler vor Schritt 5 bleibt alles,
wie es war – dann hilft der Link zum Herunterladen.
"""
import hashlib
import json
import os
import platform
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
from datetime import date
from pathlib import Path, PurePosixPath

import applog
import db

APP_NAME = "DJ Office Studio"
RELEASE_PREFIX = "https://github.com/DJMalte96/dj-office-studio/releases/download/"
PRUEFSUMMEN = "SHA256SUMS.txt"
VOR_UPDATE_BEHALTEN = 3

stand = {"schritt": None, "prozent": 0, "fehler": None, "version": None}
_release = {"daten": None}
_sperre = threading.Lock()


class UpdateFehler(Exception):
    pass


def _ssl():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def paket_endung(system=None, maschine=None):
    """Welches Paket passt zu diesem Rechner? → „-Windows-Setup.exe“ (seit 1.27.7, vorher die ZIP),
    „-macOS-AppleSilicon.zip“, „-macOS-Intel.zip“ oder None."""
    system = system or sys.platform
    maschine = (maschine or platform.machine() or "").lower()
    if system == "win32":
        return "-Windows-Setup.exe"
    if system == "darwin":
        return "-macOS-AppleSilicon.zip" if maschine in ("arm64", "aarch64") else "-macOS-Intel.zip"
    return None


def merken(release):
    """Antwort von GitHub (releases/latest) für das Installieren aufheben."""
    _release["daten"] = release if isinstance(release, dict) else None


def _erlaubt(url):
    praefix = os.environ.get("DJOS_UPDATE_ERLAUBT") or RELEASE_PREFIX   # nur für Tests mit einem lokalen Server
    return isinstance(url, str) and url.startswith(praefix)


def _asset(release, name_endet):
    for a in release.get("assets") or []:
        if str(a.get("name", "")).endswith(name_endet) and _erlaubt(a.get("browser_download_url")):
            return a
    return None


def installiert():
    """Wo liegt die installierte App? → (Pfad, art) mit art „mac“ (…/DJ Office Studio.app) bzw. „win“ (Ordner)
    oder (None, Grund), wenn sie sich nicht selbst ersetzen kann."""
    if os.environ.get("DJOS_UPDATE_ZIEL"):          # nur für Tests
        p = Path(os.environ["DJOS_UPDATE_ZIEL"])
        return p, "mac" if p.suffix == ".app" else "win"
    if not getattr(sys, "frozen", False):
        return None, "Nur in der installierten Desktop-App möglich."
    exe = Path(sys.executable).resolve()
    if sys.platform == "darwin":
        bundle = exe.parents[2]
        if bundle.suffix != ".app":
            return None, "Die App liegt nicht als „DJ Office Studio.app“ vor."
        if "AppTranslocation" in str(bundle):
            return None, "Bitte die App zuerst in den Programme-Ordner ziehen und von dort starten – dann klappt das Aktualisieren."
        return bundle, "mac"
    if sys.platform == "win32":
        return exe.parent, "win"
    return None, "Auf diesem System nicht möglich."


def moeglich(release=None):
    """Kann diese App sich auf das gemerkte Release aktualisieren? → (True, None) oder (False, Grund)."""
    release = release or _release["daten"]
    ziel, art = installiert()
    if not ziel:
        return False, art
    endung = paket_endung()
    if not release or not endung or not _asset(release, endung):
        return False, "Für diesen Rechner gibt es kein passendes Paket."
    return True, None


def _setzen(**w):
    stand.update(w)


def _laden(url, ziel, fortschritt=True):
    req = urllib.request.Request(url, headers={"User-Agent": "DJ-Office-Studio-Desktop"})
    with urllib.request.urlopen(req, timeout=60, context=_ssl()) as r, open(ziel, "wb") as f:
        gesamt = int(r.headers.get("Content-Length") or 0)
        geladen = 0
        while True:
            block = r.read(1 << 16)
            if not block:
                break
            f.write(block)
            geladen += len(block)
            if fortschritt and gesamt:
                _setzen(prozent=min(99, int(geladen * 100 / gesamt)))


def _sha256(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _soll_pruefsumme(release, name, arbeit):
    """Prüfsumme aus SHA256SUMS.txt des Releases (sonst aus dem „digest“, den GitHub selbst angibt)."""
    summen = _asset(release, PRUEFSUMMEN)
    if summen:
        datei = arbeit / PRUEFSUMMEN
        _laden(summen["browser_download_url"], datei, fortschritt=False)
        for zeile in datei.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(.+)", zeile.strip())
            if m and m.group(2).strip() == name:
                return m.group(1).lower()
    a = _asset(release, name) or {}
    m = re.fullmatch(r"sha256:([0-9a-f]{64})", str(a.get("digest") or ""))
    if m:
        return m.group(1)
    raise UpdateFehler("Für das Paket fehlt die Prüfsumme – bitte von Hand herunterladen.")


def lang(pfad):
    """Windows: Pfad in der Schreibweise für lange Pfade (\\\\?\\…) – sonst ist bei 260 Zeichen Schluss, und das Paket
    enthält Dateien mit sehr langen Namen (E-Rechnung, factur-x). Seit 1.27.6; anderswo unverändert."""
    if sys.platform != "win32":
        return Path(pfad)
    s = os.path.abspath(str(pfad))
    if s.startswith("\\\\?\\"):
        return Path(s)
    if s.startswith("\\\\"):                       # Netzlaufwerk \\server\freigabe
        return Path("\\\\?\\UNC\\" + s[2:])
    return Path("\\\\?\\" + s)


def entfernen(pfad):
    """Ordner samt Inhalt löschen – auch mit langen Pfaden. Nie ein Fehler."""
    shutil.rmtree(lang(pfad), ignore_errors=True)


def _sicherer_eintrag(name):
    """Zip-Eintrag bleibt im Zielordner? (rein am Namen geprüft – geht auch bei überlangen Pfaden)"""
    teile = PurePosixPath(name.replace("\\", "/")).parts
    return bool(teile) and not name.startswith(("/", "\\")) and ".." not in teile and ":" not in teile[0]


def _auspacken(paket_pfad, ziel_ordner):
    """macOS-Paket auspacken → Pfad der neuen App (…/DJ Office Studio.app). Windows nutzt seit 1.27.7 die Setup.exe."""
    ziel_ordner.mkdir(parents=True)
    if sys.platform == "darwin":
        # ditto behält Rechte, symbolische Links und Zusatzattribute des App-Bundles (zipfile kann das nicht)
        subprocess.run(["ditto", "-x", "-k", str(paket_pfad), str(ziel_ordner)], check=True, capture_output=True, timeout=600)
    else:   # nur in Tests auf anderen Systemen
        with zipfile.ZipFile(paket_pfad) as z:
            for n in z.namelist():   # nichts außerhalb des Zielordners
                if not _sicherer_eintrag(n):
                    raise UpdateFehler("Das Paket enthält ungültige Pfade.")
            z.extractall(ziel_ordner)
    neu = ziel_ordner / f"{APP_NAME}.app"
    if not (neu / "Contents" / "MacOS" / APP_NAME).is_file():
        raise UpdateFehler("Im Paket fehlt das Programm.")
    return neu


def _schreibbar(ordner, probe):
    """`probe(ordner)` schreibt etwas in den Ordner (→ Ergebnis). Geht das nicht: UpdateFehler."""
    try:
        return probe(ordner)
    except OSError:
        raise UpdateFehler(f"In den Ordner „{ordner}“ darf die App nicht schreiben – bitte von Hand aktualisieren.") from None


def _schreibtest(ordner):
    datei = ordner / ".djos-schreibtest"
    datei.write_bytes(b"")   # nur das Schreiben zählt – hält ein Virenscanner die Datei kurz fest, ist das kein Hindernis
    try:
        datei.unlink()
    except OSError:
        pass


def daten_sichern(version):
    """Sicherung der Datenbank vor dem Update (die letzten 3 bleiben). → Pfad."""
    ordner = Path(db.DATA_DIR) / "Sicherungen"
    ordner.mkdir(parents=True, exist_ok=True)
    name = f"vor-update_{re.sub(r'[^0-9.]', '', version or '') or 'alt'}_{date.today():%Y-%m-%d}"
    einst = db.get_settings()
    pub, priv = einst.get("_sicherung_pub"), einst.get("_sicherung_priv")
    if pub:
        import verschluesselung
        tmp, ziel = ordner / f".{name}.tmp", ordner / f"{name}.db.djos"
        db.sichern(str(tmp))
        try:
            with open(tmp, "rb") as q, open(ziel, "wb") as z:
                verschluesselung.verschluesseln(q, z, pub, priv)
        finally:
            tmp.unlink(missing_ok=True)
    else:
        ziel = ordner / f"{name}.db"
        db.sichern(str(ziel))
    alte = sorted(p for p in ordner.glob("vor-update_*") if p.is_file())
    alte.sort(key=lambda p: p.stat().st_mtime)
    for p in alte[:-VOR_UPDATE_BEHALTEN]:
        p.unlink(missing_ok=True)
    return ziel


# ---------- Hilfsskripte: warten, tauschen, starten (Pfade kommen als Argumente, nie in den Skripttext) ----------

SKRIPT_MAC = r'''#!/bin/bash
# DJ Office Studio – Update einspielen. $1 PID der alten App, $2 App, $3 neue App, $4 Arbeitsordner
PID="$1"; APP="$2"; NEU="$3"; ARBEIT="$4"; ALT="$APP.alt-update"
START="${DJOS_UPDATE_START:-open}"
for i in $(seq 1 240); do kill -0 "$PID" 2>/dev/null || break; sleep 0.5; done
sleep 1
rm -rf "$ALT"
if mv "$APP" "$ALT"; then
  if mv "$NEU" "$APP"; then
    xattr -dr com.apple.quarantine "$APP" 2>/dev/null
    "$START" "$APP"
    sleep 5
    rm -rf "$ALT" "$ARBEIT"
    exit 0
  fi
  mv "$ALT" "$APP"
fi
"$START" "$APP"
exit 1
'''

SKRIPT_WIN = r'''# DJ Office Studio – Update einspielen (seit 1.27.7 mit dem Installer).
# Argumente: PID der alten App, App-Ordner, Setup.exe, Arbeitsordner, neue Version, Protokolldatei der App
param([int]$AltPid, [string]$App, [string]$Neu, [string]$Arbeit, [string]$Version = "", [string]$Protokoll = "")
$ErrorActionPreference = "Continue"
$Exe = Join-Path $App "DJ Office Studio.exe"
function Starten { if ($env:DJOS_UPDATE_START) { & $env:DJOS_UPDATE_START $Exe } else { Start-Process -FilePath $Exe } }
function Notiz([string]$Text) {
  if ($Protokoll) { try { Add-Content -LiteralPath $Protokoll -Value ((Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " " + $Text) -Encoding UTF8 } catch {} }
}
try { Wait-Process -Id $AltPid -Timeout 120 -ErrorAction SilentlyContinue } catch {}
Start-Sleep -Seconds 1
# Still über die bisherige Version installieren – in genau diesen Ordner (auch wenn die App bisher als
# entpackte ZIP lief: dann wird daraus eine richtige Installation mit Startmenü und Deinstallation)
$Log = Join-Path $Arbeit "setup.log"
$Code = 1
try {
  $p = Start-Process -FilePath $Neu -Wait -PassThru -ArgumentList @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOCANCEL", "/CURRENTUSER", "/DIR=`"$App`"", "/LOG=`"$Log`"")
  $Code = $p.ExitCode
} catch { Notiz "Update: Setup ließ sich nicht starten – $($_.Exception.Message)" }
if ($Code -eq 0) { Notiz "Update auf $Version installiert" }
else {
  Notiz "Update auf $Version fehlgeschlagen (Setup-Code $Code) – die bisherige Version bleibt"
  if (Test-Path -LiteralPath $Log) { Get-Content -LiteralPath $Log -Tail 40 | ForEach-Object { Notiz "  setup: $_" } }
}
Starten
# Arbeitsordner (Setup.exe, Log) wegräumen – Virenscanner oder Setup halten die Datei evtl. noch einen Moment fest
for ($i = 0; $i -lt 30 -and (Test-Path -LiteralPath $Arbeit); $i++) {
  Start-Sleep -Seconds 1
  Remove-Item -LiteralPath $Arbeit -Recurse -Force -ErrorAction SilentlyContinue
}
if (Test-Path -LiteralPath $Arbeit) { Notiz "Update: Arbeitsordner $Arbeit ließ sich nicht löschen – wird beim nächsten Update entfernt" }
exit $Code
'''


def hilfsskript_starten(art, app, neu, arbeit, pid=None, version="", protokoll=""):
    """Startet das Skript losgelöst von der App (es muss sie überleben). → Popen
    Arbeitsordner des Skripts ist der Ordner neben der App (seit 1.28): Sonst erbt es den der App – gestartet über die
    Verknüpfung oder per Doppelklick ist das der App-Ordner selbst, und den lässt Windows dann nicht umbenennen oder
    leeren (bis 1.27.6 scheiterte so das Update, die alte Version startete wieder)."""
    pid = str(pid or os.getpid())
    neben = str(Path(arbeit).parent)
    if art == "mac":
        skript = arbeit / "einspielen.sh"
        skript.write_text(SKRIPT_MAC, encoding="utf-8")
        return subprocess.Popen(["/bin/bash", str(skript), pid, str(app), str(neu), str(arbeit)], cwd=neben,
                                start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    skript = arbeit / "einspielen.ps1"
    skript.write_text(SKRIPT_WIN, encoding="utf-8-sig")
    flags = 0
    if sys.platform == "win32":
        # ohne DETACHED_PROCESS: damit beendet sich PowerShell sofort, ohne das Skript auszuführen (in CI geprüft);
        # CREATE_NO_WINDOW gibt eine unsichtbare Konsole, der Prozess überlebt das Beenden der App trotzdem
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    return subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(skript),
                             "-AltPid", pid, "-App", str(app), "-Neu", str(neu), "-Arbeit", str(arbeit)]
                            + (["-Version", version] if version else []) + (["-Protokoll", str(protokoll)] if protokoll else []),
                            creationflags=flags, cwd=neben, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _beenden():
    """Die App beenden, damit das Skript tauschen kann (Fenster und Server laufen im selben Prozess)."""
    if os.environ.get("DJOS_UPDATE_NICHT_BEENDEN") == "1":   # nur für Tests
        return
    time.sleep(1.5)     # die Oberfläche bekommt noch „startet neu“ mit
    os._exit(0)


def _ablauf(release, installiert_version):
    arbeit = None
    try:
        ziel, art = installiert()
        if not ziel:
            raise UpdateFehler(art)
        endung = paket_endung()
        paket = _asset(release, endung) if endung else None
        if not paket:
            raise UpdateFehler("Für diesen Rechner gibt es kein passendes Paket.")
        for rest in ziel.parent.glob(".djos-update-*"):   # Reste eines abgebrochenen Versuchs (älter als ein Tag)
            try:
                if rest.is_dir() and time.time() - rest.stat().st_mtime > 86400:
                    entfernen(rest)
            except OSError:
                pass
        # Arbeitsordner neben der App: dasselbe Laufwerk, damit das Tauschen ein schnelles Umbenennen ist
        arbeit = _schreibbar(ziel.parent, lambda o: Path(tempfile.mkdtemp(prefix=".djos-update-", dir=o)))
        if art == "win":   # das Setup schreibt in den App-Ordner selbst – vor dem Herunterladen prüfen
            _schreibbar(ziel, _schreibtest)
        _setzen(schritt="laden", prozent=0)
        paket_pfad = arbeit / paket["name"]
        try:
            _laden(paket["browser_download_url"], paket_pfad)
        except OSError as e:
            raise UpdateFehler(f"Herunterladen nicht möglich ({e}).") from None
        _setzen(schritt="pruefen", prozent=100)
        if _sha256(paket_pfad) != _soll_pruefsumme(release, paket["name"], arbeit):
            raise UpdateFehler("Die Prüfsumme des Pakets stimmt nicht – es wurde nichts verändert.")
        if art == "win":
            neu = paket_pfad   # seit 1.27.7: die Setup.exe – das Hilfsskript installiert sie still in den App-Ordner
        else:
            _setzen(schritt="auspacken")
            try:
                neu = _auspacken(paket_pfad, arbeit / "neu")
            except (OSError, zipfile.BadZipFile, subprocess.SubprocessError) as e:
                raise UpdateFehler(f"Auspacken nicht möglich ({e}).") from None
            paket_pfad.unlink(missing_ok=True)
        _setzen(schritt="sichern")
        daten_sichern(installiert_version)
        _setzen(schritt="neustart")
        hilfsskript_starten(art, ziel, neu, arbeit, version=str(release.get("tag_name") or "").removeprefix("desktop-v"),
                            protokoll=Path(db.DATA_DIR) / applog.NAME)
        threading.Thread(target=_beenden, daemon=True).start()
    except Exception as e:   # noqa: BLE001 – jeder Fehler: alte Version bleibt, Link zum Herunterladen hilft
        if arbeit:
            entfernen(arbeit)
        _setzen(schritt="fehler", fehler=str(e) if isinstance(e, UpdateFehler) else f"Aktualisieren nicht möglich: {e}")


def starten(installiert_version):
    """→ (True, None) oder (False, Grund). Läuft im Hintergrund weiter; Stand über `stand`."""
    with _sperre:
        if stand["schritt"] in ("laden", "pruefen", "auspacken", "sichern", "neustart"):
            return True, None
        ok, grund = moeglich()
        if not ok:
            return False, grund
        release = _release["daten"]
        _setzen(schritt="laden", prozent=0, fehler=None, version=re.sub(r"^[^\d]*", "", release.get("tag_name", "")))
        threading.Thread(target=_ablauf, args=(release, installiert_version), daemon=True).start()
        return True, None


def stand_json():
    return json.loads(json.dumps(stand))
