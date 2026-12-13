"""Seit 1.25: Buchungsprotokoll mit Prüfsummenkette (GoBD: Unveränderbarkeit und Nachvollziehbarkeit).

Jede Änderung an einem buchungsrelevanten Datensatz (Rechnung, Zahlung, Mahnung, Ausgabe, sonstige Einnahme, Fahrt,
Anschaffung, Barzahlung) bekommt einen Eintrag in der Tabelle buchungsprotokoll:
    nr, zeit, tabelle, ref_id, bezeichnung, aktion, datensatz (SHA-256 des Datensatzes), vorher (hash des Vorgängers), hash
hash = SHA-256 über Vorgänger-hash, nr, zeit, tabelle, ref_id, aktion und datensatz. Wird ein alter Eintrag verändert
oder gelöscht, passt die Kette ab dort nicht mehr. Die Datenbank selbst lehnt UPDATE und DELETE auf der Tabelle ab.

Gespeichert werden nur Prüfsummen und Nummern – keine Namen, Beträge oder Texte (Datenschutz).

Fortgeschrieben wird nach jeder ändernden Anfrage und – für Arbeiten im Hintergrund (Paperless, Postfach …) – alle
paar Sekunden. Beim Start vergleicht die App den Datenbestand mit dem Protokoll: Was sich geändert hat, während die App
nicht lief (Datei von außen bearbeitet, Sicherung eines anderen Programms …), wird als „außerhalb der App“ eingetragen und
bei der Prüfung gemeldet.

Grenze: Wer die Datenbankdatei hat, könnte die ganze Kette neu berechnen. Darum steht der aktuelle Stand (Nummer und
Prüfsumme) im Export für die Betriebsprüfung und im Jahresabschluss – was dort einmal stand, muss in der Kette bleiben.
"""
import csv
import hashlib
import io
import json
import threading
import time
from datetime import datetime, timedelta

from flask import Blueprint, Response, jsonify

import db

db.NACH_SCHREIBEN = lambda: _offen.set()
bp = Blueprint("kette", __name__)

# Tabelle → (Bezeichnung, Spalte für die Bezeichnung oder None)
TABELLEN = {
    "rechnungen": ("Rechnung", "nummer"),
    "teilzahlungen": ("Zahlung", None),
    "mahnungen": ("Mahnung", None),
    "ausgaben": ("Ausgabe", None),
    "einnahmen_sonstige": ("Sonstige Einnahme", None),
    "fahrten": ("Fahrt", None),
    "anlagen": ("Anschaffung", None),
    "barzahlungen": ("Barzahlung", "quittung_nr"),
    "investitionsabzug": ("Investitionsabzug", None),   # seit 1.26
}
# Spalten, die die App im Hintergrund nachträgt und die nichts an der Buchung ändern (Texterkennung, Fehlertexte)
_REIHE = {t: i for i, t in enumerate(TABELLEN)}
OHNE = {"ocr", "ocr_versuche", "erkannt_json", "fehler"}
EXTERN = "außerhalb der App geändert"
EXTERN_NEU = "außerhalb der App angelegt"
EXTERN_WEG = "außerhalb der App gelöscht"
MELDEN_TAGE = 60          # so lange erscheinen Änderungen von außen bei der Prüfung
ANFANG = "0" * 64

_sperre = threading.Lock()
_offen = threading.Event()   # es wurde geschrieben, das Protokoll ist noch nicht nachgezogen
_ticker = []


def _hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def eintrag_hash(vorher, nr, zeit, tabelle, ref_id, aktion, datensatz):
    return _hash(f"{vorher}|{nr}|{zeit}|{tabelle}|{ref_id}|{aktion}|{datensatz}")


def _spalten(con, tabelle):
    alle = [r[1] for r in con.execute(f"PRAGMA table_info({tabelle})")]
    if tabelle == "ausgaben":   # wie im Änderungsverlauf der Ausgabe – ohne Texterkennung, Suchtext, erkannte Werte
        return [s for s in alle if s in ("id", "beleg_pruefsumme", "anlage_id", "abo_id", "paperless_id") + db.AUSGABE_VERLAUF]
    return [s for s in alle if s not in OHNE]


def bestand(con):
    """{(tabelle, id): (prüfsumme, bezeichnung)} für alle buchungsrelevanten Datensätze."""
    vorhanden = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    aus = {}
    for t, (wort, feld) in TABELLEN.items():
        if t not in vorhanden:
            continue
        sp = _spalten(con, t)
        if "id" not in sp:
            continue
        for r in con.execute(f"SELECT {', '.join(sp)} FROM {t}"):
            d = dict(zip(sp, tuple(r)))
            text = json.dumps(d, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
            nr = d.get(feld) if feld else None
            aus[(t, d["id"])] = (_hash(f"{t}|{text}"), f"{wort} {nr}" if nr not in (None, "") else f"{wort} #{d['id']}")
    return aus


def _letzte(con):
    """Stand laut Protokoll: {(tabelle, id): (prüfsumme oder None wenn gelöscht)}."""
    aus = {}
    for r in con.execute("SELECT tabelle, ref_id, datensatz FROM buchungsprotokoll ORDER BY nr"):
        aus[(r[0], r[1])] = r[2]
    return {k: v for k, v in aus.items() if v}


def fortschreiben(extern=False, jetzt=None):
    """Änderungen seit dem letzten Eintrag ins Protokoll schreiben. extern=True: beim Start – was sich geändert hat,
    während die App nicht lief. Rückgabe: Anzahl neuer Einträge."""
    with _sperre:
        _offen.clear()
        db.ohne_protokoll(True)
        try:
            with db.connect() as con:
                ist, war = bestand(con), _letzte(con)
                kopf = con.execute("SELECT nr, hash FROM buchungsprotokoll ORDER BY nr DESC LIMIT 1").fetchone()
                anfang = kopf is None
                nr, vorher = (kopf[0], kopf[1]) if kopf else (0, ANFANG)
                zeit = (jetzt or datetime.now()).isoformat(timespec="seconds")
                neu = []
                for k in sorted(set(ist) | set(war), key=lambda k: (_REIHE.get(k[0], 99), k[0], k[1])):
                    h, name = ist.get(k, (None, None))
                    if h == war.get(k):
                        continue
                    if anfang:
                        aktion = "Ausgangsstand"
                    elif k not in war:
                        aktion = EXTERN_NEU if extern else "angelegt"
                    elif h is None:
                        aktion = EXTERN_WEG if extern else "gelöscht"
                    else:
                        aktion = EXTERN if extern else "geändert"
                    nr += 1
                    name = name or _alte_bezeichnung(con, k)
                    e = eintrag_hash(vorher, nr, zeit, k[0], k[1], aktion, h or "")
                    neu.append((nr, zeit, k[0], k[1], name, aktion, h, vorher, e))
                    vorher = e
                con.executemany("INSERT INTO buchungsprotokoll (nr, zeit, tabelle, ref_id, bezeichnung, aktion, datensatz, vorher, hash)"
                                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", neu)
            return len(neu)
        finally:
            db.ohne_protokoll(False)


def _alte_bezeichnung(con, k):
    r = con.execute("SELECT bezeichnung FROM buchungsprotokoll WHERE tabelle = ? AND ref_id = ? ORDER BY nr DESC LIMIT 1", k).fetchone()
    return r[0] if r else f"{TABELLEN.get(k[0], (k[0],))[0]} #{k[1]}"


def pruefen():
    """Kette nachrechnen. → {ok, anzahl, kopf: {nr, hash, zeit}, fehler: [text], extern: [eintrag], offen: anzahl}"""
    fehler = []
    with db.connect() as con:
        zeilen = con.execute("SELECT nr, zeit, tabelle, ref_id, bezeichnung, aktion, datensatz, vorher, hash"
                             " FROM buchungsprotokoll ORDER BY nr").fetchall()
        offen = 0
        ist = bestand(con)
        war = {}
        vorher, erwartet = ANFANG, 1
        for r in zeilen:
            if not isinstance(r["nr"], int) or r["nr"] != erwartet:
                fehler.append(f"Eintrag {erwartet} fehlt – die Kette ist unterbrochen.")
                erwartet = r["nr"] if isinstance(r["nr"], int) else erwartet
            if r["vorher"] != vorher:
                fehler.append(f"Eintrag {r['nr']}: passt nicht zum Eintrag davor.")
            if r["hash"] != eintrag_hash(r["vorher"], r["nr"], r["zeit"], r["tabelle"], r["ref_id"], r["aktion"], r["datensatz"] or ""):
                fehler.append(f"Eintrag {r['nr']} ({r['bezeichnung']}) wurde nachträglich verändert.")
            vorher, erwartet = r["hash"], erwartet + 1
            war[(r["tabelle"], r["ref_id"])] = r["datensatz"]
            if len(fehler) >= 20:
                break
        war = {k: v for k, v in war.items() if v}
        for k in set(ist) | set(war):
            if ist.get(k, (None,))[0] != war.get(k):
                offen += 1
    grenze = (datetime.now() - timedelta(days=MELDEN_TAGE)).isoformat(timespec="seconds")
    extern = [dict(r) for r in zeilen if str(r["aktion"]).startswith("außerhalb") and str(r["zeit"]) >= grenze]
    kopf = dict(zeilen[-1]) if zeilen else None
    return {"ok": not fehler, "anzahl": len(zeilen), "fehler": fehler, "offen": offen, "extern": extern[-50:],
            "kopf": {"nr": kopf["nr"], "hash": kopf["hash"], "zeit": kopf["zeit"]} if kopf else None}


def kopf_text():
    """Für Export und Jahresabschluss: der aktuelle Stand der Kette in einer Zeile."""
    with db.connect() as con:
        r = con.execute("SELECT nr, zeit, hash FROM buchungsprotokoll ORDER BY nr DESC LIMIT 1").fetchone()
    return f"Buchungsprotokoll: Eintrag {r[0]} vom {r[1]}, Prüfsumme {r[2]}" if r else "Buchungsprotokoll: noch keine Einträge"


def csv_text():
    aus = io.StringIO()
    w = csv.writer(aus, delimiter=";", lineterminator="\r\n")
    w.writerow(["Nr", "Zeit", "Tabelle", "Datensatz-ID", "Bezeichnung", "Aktion", "Pruefsumme_Datensatz", "Pruefsumme_vorher", "Pruefsumme"])
    with db.connect() as con:
        for r in con.execute("SELECT nr, zeit, tabelle, ref_id, bezeichnung, aktion, datensatz, vorher, hash FROM buchungsprotokoll ORDER BY nr"):
            w.writerow(["'" + str(x) if isinstance(x, str) and x[:1] in "=+-@\t\r" else ("" if x is None else x) for x in tuple(r)])
    return aus.getvalue()


# ---------- Im Hintergrund ----------

def _takt():
    while True:
        try:
            if _offen.wait(30):
                time.sleep(3)          # mehrere Schreibvorgänge zusammenfassen
                fortschreiben()
        except Exception as e:   # noqa: BLE001 – darf nie sterben
            print(f"Buchungsprotokoll: {e}", flush=True)
            time.sleep(30)


def start():
    """Beim Start der App – direkt nach db.init(), bevor die App selbst etwas ändert."""
    try:
        with db.connect() as con:
            leer = not con.execute("SELECT 1 FROM buchungsprotokoll LIMIT 1").fetchone()
        n = fortschreiben(extern=True)
        if n:
            print(f"Buchungsprotokoll: {n} Einträge {'angelegt (Ausgangsstand)' if leer else 'außerhalb der App geändert'}", flush=True)
            if not leer:   # gleich prüfen, damit es auf der Startseite steht – nicht erst in einer Woche
                import pruefung
                threading.Thread(target=pruefung.daten_jetzt, args=("protokoll",), daemon=True).start()
    except Exception as e:   # noqa: BLE001 – die App muss trotzdem starten
        print(f"Buchungsprotokoll beim Start nicht möglich: {e}", flush=True)
    import finanzen
    if finanzen.HINTERGRUND and not _ticker:
        t = threading.Thread(target=_takt, daemon=True, name="buchungsprotokoll")
        _ticker.append(t)
        t.start()


def geschrieben():
    """Es wurde etwas geändert (db.connect meldet das von selbst; z. B. nach dem Einspielen einer Sicherung ausdrücklich)."""
    _offen.set()


def offen():
    return _offen.is_set()


# ---------- API ----------

@bp.get("/api/buchungsprotokoll")
def lesen():
    return jsonify(pruefen())


@bp.get("/api/buchungsprotokoll.csv")
def herunterladen():
    return Response("﻿" + csv_text(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=Buchungsprotokoll_{datetime.now():%Y-%m-%d}.csv"})
