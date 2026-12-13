"""Seit 1.22: Die App prüft sich selbst – im Hintergrund, ohne dass man daran denken muss.

- Sicherung prüfen: Jede Sicherung wird gleich nach dem Anlegen geöffnet und geprüft (Datenbank lesbar, alle Dateien
  vollständig). Verschlüsselte Sicherungen: der Inhalt vor dem Verschlüsseln, danach der vollständige Aufbau der Datei
  (öffnen lässt sie sich nur mit dem Passwort – das geht von Hand mit „Mit Passwort prüfen“).
  Einmal pro Woche zusätzlich eine Probe-Sicherung (wird gleich wieder gelöscht).
- Datencheck (wöchentlich und nach jedem Update): Datenbank in Ordnung? Fehlen Belege oder andere Dateien?
  Passen Rechnungsbeträge und Zahlungen zusammen?
- Speicher: Wie viel Platz brauchen Belege, PDFs, Sicherungen? Freier Platz knapp? Alte automatische Sicherungen
  (vor dem Einspielen/vor Updates) werden aufgeräumt – ein paar bleiben immer.

Ergebnisse liegen in der Einstellung _pruefung; Probleme melden sich über meldungen.py und auf der Startseite.
Die Prüfung ändert nie etwas an den Daten (nur das Aufräumen alter automatischer Sicherungen löscht Dateien).
"""
import json
import os
import re
import shutil
import sqlite3
import struct
import tempfile
import threading
import time
import zipfile
import zlib
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import Blueprint, jsonify, request

import db
import formate
import verschluesselung as vs

bp = Blueprint("pruefung", __name__)

WOCHE = 7                                    # Tage zwischen zwei vollen Prüfungen
TAKT = 600                                   # Hintergrund schaut alle 10 Minuten, ob etwas fällig ist
KNAPP_BYTES = 1024 ** 3                      # unter 1 GB frei: knapp
KNAPP_ANTEIL = 0.05                          # … oder unter 5 % des Laufwerks
BEHALTEN_ANZAHL = 5                          # von Sicherungen „vor dem Einspielen“ bleiben immer die neuesten 5 …
BEHALTEN_TAGE = 30                           # … und alles aus den letzten 30 Tagen
MAX_FUNDE = 50
_sperre = threading.Lock()
_waechter = []


def _main():
    import main
    return main


def _jetzt():
    return datetime.now().isoformat(timespec="seconds")


# ---------- Ergebnisse merken ----------

def stand():
    s = db.get_settings().get("_pruefung")
    return s if isinstance(s, dict) else {}


def _merken(teil, wert):
    with _sperre:
        s = stand()
        s[teil] = wert
        db.save_settings({"_pruefung": s})


def sicherung_merken(ok, text, quelle):
    _merken("sicherung", {"am": _jetzt(), "ok": bool(ok), "text": text, "quelle": quelle})


# ---------- Sicherungen prüfen ----------

class SicherungKaputt(Exception):
    pass


def db_datei_pruefen(pfad):
    """SQLite-Datei: lesbar, unbeschädigt, Daten von DJ Office Studio. → Anzahlen (dict)."""
    try:
        con = sqlite3.connect(Path(pfad).resolve().as_uri() + "?mode=ro", uri=True)
        try:
            ergebnis = con.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            con.close()
    except sqlite3.DatabaseError as e:
        raise SicherungKaputt(f"Die Datenbank in der Sicherung lässt sich nicht lesen ({e}).") from None
    if ergebnis != "ok":
        raise SicherungKaputt("Die Datenbank in der Sicherung ist beschädigt.")
    try:
        return db.pruefe_sicherung(pfad)
    except ValueError as e:
        raise SicherungKaputt(str(e)) from None


def zip_pruefen(datei):
    """Komplette Sicherung (ZIP, Pfad oder Datei-Objekt): jede Datei unbeschädigt (Prüfsummen), Datenbank lesbar,
    Zahl der Belege wie beim Anlegen notiert. → {"anzahl": {...}, "dateien": n}"""
    try:
        with zipfile.ZipFile(datei) as zf:
            namen = zf.namelist()
            if "rechnungen.db" not in namen:
                raise SicherungKaputt("In der Sicherung fehlt die Datenbank.")
            kaputt = zf.testzip()
            if kaputt:
                raise SicherungKaputt(f"Die Datei „{kaputt}“ in der Sicherung ist beschädigt.")
            try:
                info = json.loads(zf.read("info.json"))
            except (KeyError, ValueError):
                info = {}
            belege = sum(1 for n in namen if n.startswith("belege/") and not n.endswith("/"))
            if isinstance(info.get("belege"), int) and info["belege"] != belege:
                raise SicherungKaputt(f"In der Sicherung fehlen Belege ({belege} statt {info['belege']}).")
            with tempfile.TemporaryDirectory() as tmp:
                pfad = os.path.join(tmp, "rechnungen.db")
                with zf.open("rechnungen.db") as q, open(pfad, "wb") as z:
                    shutil.copyfileobj(q, z)
                anzahl = db_datei_pruefen(pfad)
    except (zipfile.BadZipFile, zlib.error, EOFError):
        raise SicherungKaputt("Die Sicherung ist beschädigt oder keine vollständige ZIP-Datei.") from None
    except OSError as e:
        raise SicherungKaputt(f"Die Sicherung lässt sich nicht lesen ({e.strerror or e}).") from None
    return {"anzahl": anzahl | {"belege": belege}, "dateien": len(namen)}


def verschluesselt_pruefen(pfad, groesse=None):
    """Verschlüsselte Sicherung ohne Passwort: Kopf lesbar, alle Blöcke vollständig, nichts angehängt; mit groesse
    (Bytes vor dem Verschlüsseln) auch, dass genau so viel darin steckt. Öffnen lässt sie sich nur mit dem Passwort."""
    try:
        with open(pfad, "rb") as f:
            if not vs.ist_verschluesselt(f.read(len(vs.MAGIC))):
                raise SicherungKaputt("Die Datei ist keine verschlüsselte Sicherung.")
            (n,) = struct.unpack(">I", f.read(4))
            kopf = json.loads(f.read(n)) if n <= 16384 else None
            if not isinstance(kopf, dict) or not {"eph", "nonce", "schluessel"} <= kopf.keys():
                raise SicherungKaputt("Der Kopf der verschlüsselten Sicherung ist beschädigt.")
            block = int(kopf.get("block") or vs.BLOCK)
            inhalt, voll, bloecke = 0, block + 16, 0
            while True:
                laenge = f.read(4)
                if not laenge and bloecke:   # Ende nach lauter vollen Blöcken: der letzte war voll
                    break
                if len(laenge) < 4:
                    raise SicherungKaputt("Die verschlüsselte Sicherung ist unvollständig.")
                (n,) = struct.unpack(">I", laenge)
                if n < 16 or n > voll or len(f.read(n)) != n:
                    raise SicherungKaputt("Die verschlüsselte Sicherung ist unvollständig.")
                inhalt, bloecke = inhalt + n - 16, bloecke + 1
                if n < voll:                 # kürzerer Block = letzter Block
                    if f.read(1):
                        raise SicherungKaputt("An die verschlüsselte Sicherung ist etwas angehängt.")
                    break
    except (OSError, ValueError, struct.error) as e:
        if isinstance(e, SicherungKaputt):
            raise
        raise SicherungKaputt("Die verschlüsselte Sicherung lässt sich nicht lesen.") from None
    if groesse is not None and inhalt != groesse:
        raise SicherungKaputt("Die verschlüsselte Sicherung ist nicht vollständig geschrieben.")
    return inhalt


def datei_pruefen(pfad, passwort=None):
    """Eine Sicherungsdatei beliebiger Art prüfen (.zip, .db, .djos, .db.djos). Mit Passwort wird eine verschlüsselte
    Sicherung vollständig geöffnet und ihr Inhalt geprüft. → Text für die Anzeige."""
    with open(pfad, "rb") as f:
        anfang = f.read(16)
    if vs.ist_verschluesselt(anfang):
        if not passwort:
            verschluesselt_pruefen(pfad)
            return "vollständig (verschlüsselt – Inhalt nur mit Passwort prüfbar)"
        with tempfile.TemporaryDirectory() as tmp:
            klar = os.path.join(tmp, "inhalt")
            try:
                with open(pfad, "rb") as q, open(klar, "wb") as z:
                    vs.entschluesseln(q, z, passwort)
            except vs.KeineSicherung as e:
                raise SicherungKaputt(str(e)) from None
            return datei_pruefen(klar)
    if anfang[:2] == b"PK":
        e = zip_pruefen(pfad)
        return _anzahl_text(e["anzahl"])
    return _anzahl_text(db_datei_pruefen(pfad))


def _anzahl_text(a):
    def zahl(n, eins, mehr):
        return f"{n} {eins if n == 1 else mehr}"
    teile = [zahl(a.get("rechnungen", 0), "Rechnung", "Rechnungen"), zahl(a.get("ausgaben", 0), "Ausgabe", "Ausgaben")]
    if "belege" in a:
        teile.append(zahl(a["belege"], "Belegdatei", "Belegdateien"))
    return "lässt sich einspielen – " + ", ".join(teile)


def probe_sicherung():
    """Eine komplette Sicherung zur Probe anlegen, prüfen und wieder löschen (so prüft auch das Add-on, das selbst
    keine Sicherungen ablegt, dass ein Herunterladen klappen würde)."""
    try:
        with tempfile.TemporaryFile() as tmp:
            _main().sicherung_schreiben(tmp)
            tmp.seek(0)
            e = zip_pruefen(tmp)
        sicherung_merken(True, _anzahl_text(e["anzahl"]), "probe")
    except SicherungKaputt as e:
        sicherung_merken(False, str(e), "probe")
    except OSError as e:
        sicherung_merken(False, f"Probe-Sicherung nicht möglich ({e.strerror or e})", "probe")


def automatische_sicherungen():
    """Desktop: Pfade der automatischen Tagessicherungen (Daten/Sicherungen/rechnungen_JJJJ-MM-TT.db[.djos]), neueste zuletzt."""
    ordner = Path(db.DATA_DIR) / "Sicherungen"
    try:
        return sorted((p for p in ordner.iterdir() if re.fullmatch(r"rechnungen_\d{4}-\d{2}-\d{2}\.db(\.djos)?", p.name)),
                      key=lambda p: p.name)
    except OSError:
        return []


# ---------- Datencheck ----------

def _fund(bereich, text, ziel=None, schwer=False):
    return {"bereich": bereich, "text": text, "ziel": ziel or {}, "schwer": schwer}


def _datei_fehlt(basis, rel):
    if not rel:
        return False
    try:
        pfad = os.path.realpath(os.path.join(db.DATA_DIR, basis, rel))
        return not (pfad.startswith(os.path.realpath(os.path.join(db.DATA_DIR, basis)) + os.sep) and os.path.isfile(pfad))
    except (ValueError, OSError):
        return True


def daten_pruefen():
    """→ Liste von Funden {bereich, text, ziel, schwer}. Ändert nichts."""
    funde = []
    with db.connect() as con:
        try:
            ergebnis = [r[0] for r in con.execute("PRAGMA integrity_check").fetchall()]
        except sqlite3.DatabaseError as e:
            ergebnis = [str(e)]
        if ergebnis != ["ok"]:
            funde.append(_fund("Datenbank", "Die Datenbank ist beschädigt – bitte eine Sicherung einspielen oder melden.",
                               {"tab": "einstellungen"}, schwer=True))
        fk = con.execute("PRAGMA foreign_key_check").fetchall()
        if fk:
            tabellen = sorted({r[0] for r in fk})
            funde.append(_fund("Datenbank", f"{len(fk)} Einträge verweisen auf etwas, das es nicht mehr gibt ({', '.join(tabellen)}).",
                               {"tab": "einstellungen"}))
        tabellen = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}

        def zeilen(sql):
            try:
                return con.execute(sql).fetchall()
            except sqlite3.OperationalError:   # Spalte/Tabelle fehlt (sehr alte Sicherung) – dann nichts prüfen
                return []

        for r in zeilen("SELECT id, beleg_datei, lieferant, betrag, status FROM ausgaben WHERE beleg_datei IS NOT NULL AND beleg_datei != ''"):
            if _datei_fehlt("", r["beleg_datei"]):
                wo = " (im Papierkorb)" if r["status"] == "papierkorb" else ""
                funde.append(_fund("Belege", f"Belegdatei fehlt: {r['lieferant'] or 'Ausgabe'}{wo}",
                                   {"tab": "ausgaben", "id": r["id"]}))
        if "vertraege" in tabellen:
            for r in zeilen("SELECT id, nummer, unterschrift_datei FROM vertraege WHERE unterschrift_datei IS NOT NULL AND unterschrift_datei != ''"):
                if _datei_fehlt(os.path.join("vertraege", "unterschrieben"), r["unterschrift_datei"]):
                    funde.append(_fund("Verträge", f"Unterschriebener Vertrag {r['nummer']}: Datei fehlt", {"tab": "vertraege", "id": r["id"]}))
            for r in zeilen("SELECT id, name, datei FROM vertrag_anlagen"):
                if _datei_fehlt(os.path.join("vertraege", "anlagen"), r["datei"]):
                    funde.append(_fund("Verträge", f"Anlage „{r['name']}“: Datei fehlt", {"tab": "vertraege"}))
        for r in zeilen("SELECT id, beleg_datei FROM barzahlungen WHERE beleg_datei IS NOT NULL AND beleg_datei != ''"):
            if _datei_fehlt("barzahlungen", r["beleg_datei"]):
                funde.append(_fund("Barzahlungen", "Foto einer Barzahlung fehlt", {"tab": "kunden"}))
        for r in zeilen("SELECT id, titel, datei FROM unterlagen WHERE datei IS NOT NULL AND datei != ''"):
            if _datei_fehlt("unterlagen", r["datei"]):
                funde.append(_fund("Unterlagen", f"Unterlage „{r['titel']}“: Datei fehlt", {"tab": "unterlagen", "id": r["id"]}))
        for r in zeilen("SELECT jahr, fassung, datei FROM jahresabschluss WHERE geoeffnet_am IS NULL"):
            if _datei_fehlt("", r["datei"]):
                funde.append(_fund("Jahresabschluss", f"Paket des Jahresabschlusses {r['jahr']} fehlt", {"tab": "jahresabschluss"}))
        zahlungen = {}
        for r in zeilen("SELECT rechnung_id, SUM(betrag) AS s FROM teilzahlungen GROUP BY rechnung_id"):
            zahlungen[r["rechnung_id"]] = r["s"] or 0
        spalten = {r["name"] for r in con.execute("PRAGMA table_info(rechnungen)")}
        extra = ", ".join(x for x in ("kleinunternehmer", "ust_satz", "original_sha") if x in spalten)
        for r in zeilen(f"SELECT id, nummer, positionen_json, gesamt{', ' + extra if extra else ''} FROM rechnungen"):
            try:
                netto = round(sum(float(p.get("preis") or 0) for p in json.loads(r["positionen_json"])), 2)
            except (ValueError, TypeError, AttributeError):
                funde.append(_fund("Rechnungen", f"Rechnung {r['nummer']}: Positionen nicht lesbar", {"tab": "liste", "id": r["id"]}, schwer=True))
                continue
            d = dict(r)
            if not d.get("original_sha"):   # importierte Rechnungen: das Original-PDF zählt, nicht die Positionen
                satz = d.get("ust_satz") if not d.get("kleinunternehmer") else None
                soll = round(netto + round(netto * float(satz) / 100, 2), 2) if satz else netto
                if abs(soll - float(r["gesamt"] or 0)) > 0.011:
                    funde.append(_fund("Rechnungen", f"Rechnung {r['nummer']}: Gesamtbetrag passt nicht zu den Positionen",
                                       {"tab": "liste", "id": r["id"]}))
            if r["id"] in zahlungen and zahlungen[r["id"]] - float(r["gesamt"] or 0) > 0.011:
                funde.append(_fund("Rechnungen", f"Rechnung {r['nummer']}: mehr Zahlungen eingetragen als der Betrag",
                                   {"tab": "liste", "id": r["id"]}))
    funde += kette_funde()
    return funde


def kette_funde():
    """Seit 1.25: Buchungsprotokoll – Kette nachrechnen, Änderungen von außerhalb der App melden."""
    import kette
    k = kette.pruefen()
    funde = [_fund("Buchungsprotokoll", f, {"tab": "einstellungen"}, schwer=True) for f in k["fehler"][:5]]
    if len(k["fehler"]) > 5:
        funde.append(_fund("Buchungsprotokoll", f"… und {len(k['fehler']) - 5} weitere Unstimmigkeiten in der Kette", schwer=True))
    ziele = {"rechnungen": "liste", "ausgaben": "ausgaben", "fahrten": "fahrten", "anlagen": "anschaffungen"}
    for e in k["extern"][-10:]:
        ziel = {"tab": ziele[e["tabelle"]]} if e["tabelle"] in ziele else None
        if ziel and e["tabelle"] in ("rechnungen", "ausgaben") and "gelöscht" not in e["aktion"]:
            ziel["id"] = e["ref_id"]
        funde.append(_fund("Buchungsprotokoll", f"{e['bezeichnung']}: {e['aktion']} (bemerkt am {formate.datum(e['zeit'][:10])}, "
                                                f"{e['zeit'][11:16]} Uhr)", ziel, schwer=True))
    return funde


# ---------- Speicher ----------

def _groesse(pfad):
    gesamt = 0
    if os.path.isfile(pfad):
        return os.path.getsize(pfad)
    for wurzel, _, dateien in os.walk(pfad):
        for n in dateien:
            try:
                gesamt += os.path.getsize(os.path.join(wurzel, n))
            except OSError:
                pass
    return gesamt


def _sicherungs_ordner():
    """Ordner mit automatischen Sicherungen – am Mac/Windows ist „Sicherungen“ und „sicherungen“ derselbe Ordner."""
    gesehen, liste = set(), []
    for n in ("Sicherungen", "sicherungen"):
        p = os.path.join(db.DATA_DIR, n)
        if os.path.isdir(p):
            echt = os.path.realpath(p)
            try:
                kennung = (os.stat(p).st_dev, os.stat(p).st_ino)
            except OSError:
                kennung = echt
            if kennung not in gesehen:
                gesehen.add(kennung)
                liste.append(p)
    return liste


def _platz(pfad):
    return shutil.disk_usage(pfad)


def speicher():
    m = _main()
    teile = [("Datenbank", sum(_groesse(db.DB_PATH + e) for e in ("", "-wal") if os.path.exists(db.DB_PATH + e))),
             ("Belege", _groesse(os.path.join(db.DATA_DIR, "belege"))),
             ("Verträge", _groesse(os.path.join(db.DATA_DIR, "vertraege"))),
             ("Jahresabschlüsse", _groesse(os.path.join(db.DATA_DIR, "abschluesse"))),
             ("Unterlagen", _groesse(os.path.join(db.DATA_DIR, "unterlagen"))),
             ("Barzahlungen", _groesse(os.path.join(db.DATA_DIR, "barzahlungen"))),
             ("Automatische Sicherungen", sum(_groesse(p) for p in _sicherungs_ordner()))]
    pdf = m.pdf_dir()
    if os.path.isdir(pdf):
        teile.append(("PDF-Ordner", _groesse(pdf)))
    try:
        du = _platz(db.DATA_DIR)
        frei, gesamt = du.free, du.total
    except OSError:
        frei = gesamt = None
    knapp = frei is not None and (frei < KNAPP_BYTES or (gesamt and frei < gesamt * KNAPP_ANTEIL))
    return {"teile": [{"name": n, "bytes": b} for n, b in teile], "summe": sum(b for _, b in teile),
            "frei": frei, "gesamt": gesamt, "knapp": bool(knapp)}


def alte_sicherungen_aufraeumen(jetzt=None):
    """Sicherungen „vor dem Einspielen“ (vor-wiederherstellung_*.db): die neuesten 5 und alles aus den letzten 30 Tagen
    bleibt. Liegengebliebene Download-Reste (sicherungen/bereit) älter als ein Tag. → (Anzahl, Bytes)"""
    jetzt = jetzt or time.time()
    weg, frei = 0, 0
    for ordner in _sicherungs_ordner():
        dateien = sorted(Path(ordner).glob("vor-wiederherstellung_*.db"), key=lambda p: p.name)
        for p in dateien[:-BEHALTEN_ANZAHL]:
            try:
                if jetzt - p.stat().st_mtime > BEHALTEN_TAGE * 86400:
                    groesse = p.stat().st_size
                    p.unlink()
                    weg, frei = weg + 1, frei + groesse
            except OSError:
                pass
        bereit = Path(ordner) / "bereit"
        if bereit.is_dir():
            for p in bereit.iterdir():
                try:
                    if p.is_file() and jetzt - p.stat().st_mtime > 86400:
                        groesse = p.stat().st_size
                        p.unlink()
                        weg, frei = weg + 1, frei + groesse
                except OSError:
                    pass
    return weg, frei


# ---------- Alles zusammen ----------

def daten_jetzt(grund):
    """Nur den Datencheck (z. B. beim Start, wenn das Buchungsprotokoll Änderungen von außen bemerkt hat)."""
    try:
        funde = daten_pruefen()
    except Exception as e:   # noqa: BLE001 – der Check selbst darf nie die App stören
        funde = [_fund("Datenbank", f"Datencheck nicht möglich ({e.__class__.__name__})", schwer=True)]
    _merken("daten", {"am": _jetzt(), "ok": not funde, "funde": funde[:MAX_FUNDE], "anzahl": len(funde), "grund": grund})


def alles_pruefen(grund="woche"):
    """Volle Prüfung: Probe-Sicherung, Datencheck, Speicher, Aufräumen. Rückgabe: stand()."""
    probe_sicherung()
    daten_jetzt(grund)
    speicher_pruefen()
    _merken("version", _main().APP_VERSION)
    return stand()


def speicher_pruefen():
    weg, frei = alte_sicherungen_aufraeumen()
    sp = speicher()
    alt = stand().get("speicher") or {}
    aufgeraeumt = {"am": _jetzt(), "dateien": weg, "bytes": frei} if weg else alt.get("aufgeraeumt")
    _merken("speicher", {"am": _jetzt(), "knapp": sp["knapp"], "frei": sp["frei"], "gesamt": sp["gesamt"],
                         "summe": sp["summe"], "aufgeraeumt": aufgeraeumt})
    return sp


def faellig(jetzt=None):
    """Volle Prüfung fällig? Nach einer Woche oder nach einem Update (andere Version)."""
    jetzt = jetzt or datetime.now()
    s = stand()
    if s.get("version") != _main().APP_VERSION:
        return "update"
    am = (s.get("daten") or {}).get("am")
    try:
        if not am or jetzt - datetime.fromisoformat(am) >= timedelta(days=WOCHE):
            return "woche"
    except ValueError:
        return "woche"
    return None


def probleme(s=None):
    """Kurzfassung für Startseite und Benachrichtigung: [{art, schluessel, text}]."""
    s = s if s is not None else stand()
    liste = []
    si = s.get("sicherung") or {}
    if si and not si.get("ok"):
        liste.append({"art": "sicherung", "schluessel": f"pruefung|sicherung|{si.get('am', '')[:10]}",
                      "text": f"Sicherung fehlerhaft: {si.get('text') or 'unbekannter Fehler'}"})
    da = s.get("daten") or {}
    if da and not da.get("ok"):
        n = da.get("anzahl") or len(da.get("funde") or [])
        liste.append({"art": "daten", "schluessel": f"pruefung|daten|{n}|{da.get('am', '')[:10]}",
                      "text": f"Datencheck: {n} Problem{'' if n == 1 else 'e'} gefunden"})
    sp = s.get("speicher") or {}
    if sp.get("knapp"):
        liste.append({"art": "speicher", "schluessel": f"pruefung|speicher|{sp.get('am', '')[:10]}",
                      "text": f"Speicherplatz knapp – nur noch {groesse_text(sp.get('frei'))} frei"})
    return liste


def groesse_text(b):
    if b is None:
        return "?"
    for einheit, f in (("GB", 1024 ** 3), ("MB", 1024 ** 2), ("KB", 1024)):
        if b >= f:
            return f"{b / f:.1f} {einheit}".replace(".", ",").replace(",0 ", " ")
    return f"{b} Byte"


# ---------- Hintergrund ----------

def _schleife():
    time.sleep(120)   # erst nach dem Start (Sicherung, Ordner einlesen …)
    tag = None
    while True:
        try:
            grund = faellig()
            if grund:
                alles_pruefen(grund)
            elif tag != date.today():   # Speicher täglich (schnell)
                speicher_pruefen()
            tag = date.today()
        except Exception as e:   # noqa: BLE001 – der Wächter darf nie sterben
            print(f"Prüfung im Hintergrund fehlgeschlagen: {e}", flush=True)
        time.sleep(TAKT)


def waechter_starten():
    import finanzen
    if finanzen.HINTERGRUND and not _waechter:
        t = threading.Thread(target=_schleife, daemon=True, name="pruefung")
        _waechter.append(t)
        t.start()


# ---------- API ----------

def _antwort():
    s = stand()
    import kette
    k = kette.pruefen()
    return {"stand": s, "probleme": probleme(s), "speicher": speicher(), "desktop": _main().DESKTOP,
            "kette": {"ok": k["ok"], "anzahl": k["anzahl"], "kopf": k["kopf"], "extern": len(k["extern"])},
            "passwort": bool(db.get_settings().get("_sicherung_pub")),
            "automatisch": [p.name for p in automatische_sicherungen()][-1:]}


@bp.get("/api/pruefung")
def lesen():
    return jsonify(_antwort())


@bp.get("/api/pruefung/kurz")
def kurz():
    """Für die Startseite: nur die Probleme (schnell, ohne Speicher zu zählen)."""
    return jsonify({"probleme": probleme()})


@bp.post("/api/pruefung/jetzt")
def jetzt():
    alles_pruefen("hand")
    return jsonify(_antwort())


@bp.post("/api/pruefung/passwort")
def mit_passwort():
    """Vollständige Prüfung mit dem Sicherungs-Passwort: die neueste automatische verschlüsselte Sicherung (Desktop)
    bzw. eine frisch verschlüsselte Probe öffnen und ihren Inhalt prüfen."""
    d = request.get_json(silent=True) or {}
    passwort = str(d.get("passwort") or "")
    import sicherung
    pub, priv = sicherung.schluessel()
    if not pub:
        return jsonify({"error": "Es ist kein Sicherungs-Passwort festgelegt."}), 400
    try:
        vs.privat_oeffnen(priv, passwort)
    except vs.FalschesPasswort:
        return jsonify({"error": "Das Passwort stimmt nicht.", "passwort": True}), 400
    auto = [p for p in automatische_sicherungen() if p.name.endswith(".djos")]
    try:
        if auto:
            text = f"{auto[-1].name}: " + datei_pruefen(auto[-1], passwort)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                pfad = os.path.join(tmp, "probe.djos")
                sicherung.verschluesselt_schreiben(pfad)
                text = "frisch verschlüsselte Probe " + datei_pruefen(pfad, passwort)
    except SicherungKaputt as e:
        sicherung_merken(False, str(e), "passwort")
        return jsonify(_antwort() | {"ergebnis": str(e), "ok": False})
    sicherung_merken(True, text, "passwort")
    return jsonify(_antwort() | {"ergebnis": text, "ok": True})
