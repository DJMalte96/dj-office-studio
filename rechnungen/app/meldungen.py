"""Seit 1.17: Benachrichtigungen – in Home Assistant an der Glocke in der Seitenleiste, in der Desktop-App als Mitteilung
von Windows bzw. macOS. Bewusst nicht aufs Handy.

Einmal am Tag (Uhrzeit einstellbar) kommt eine Sammelmeldung mit dem, was neu ansteht:
Rechnungen überfällig, Rechnung nach der Feier schreiben, Verträge nicht unterschrieben zurück, Angebote nachfragen,
Sicherung fällig.
Neue Belege aus dem Postfach melden sich sofort nach dem Abholen.
Jeder Punkt wird nur einmal gemeldet (überfällige Rechnungen und die Sicherung eine Woche später noch einmal) – Tabelle meldungen_gesendet.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import date, datetime

from flask import Blueprint, jsonify

import db
import formate

bp = Blueprint("meldungen", __name__)

ARTEN = {   # Schlüssel → Beschriftung in den Einstellungen
    "ueberfaellig": "Rechnung überfällig",
    "vertrag": "Vertrag nicht unterschrieben zurück",
    "nachfragen": "Angebot nachfragen",
    "postfach": "Neue Belege aus dem Postfach",
    "sicherung": "Sicherung fällig",
    "belege": "Belege fehlen noch",   # seit 1.19
    "kuendigung": "Abo-Kündigungsfrist naht",
    "garantie": "Garantie läuft ab",
    "unterlagen": "Frist einer Unterlage naht",   # seit 1.20
    "pruefung": "Problem bei Sicherung, Daten oder Speicher",   # seit 1.22
    "steuer": "Steuer-Frist naht (welche, wählst du unter Finanzen & Fahrten → Steuer-Fristen)",   # seit 1.23
    "anzahlung": "Anzahlung vor der Feier noch offen",   # seit 1.26
    "iab": "Frist für einen Investitionsabzug endet",    # seit 1.26
    "ruecklage": "Rücklage fürs Finanzamt: diesen Monat zurücklegen",   # seit 1.27
    "bescheid": "Steuerbescheid: Einspruchsfrist und Nachzahlung",      # seit 1.27
    "jahresende": "Jahresend-Check (einmal im November)",              # seit 1.27
    "feier": "Rechnung schreiben am Morgen nach der Feier",           # seit 1.28
}
NEU_AN = {"anzahlung": "_meldung_neu_126", "iab": "_meldung_neu_126",
          "ruecklage": "_meldung_neu_127", "bescheid": "_meldung_neu_127", "jahresende": "_meldung_neu_127",
          "feier": "_meldung_neu_128"}   # neue Arten: bei vorhandener Auswahl einmalig dazuschalten
ANZAHLUNG_TAGE = 14       # so lange vor der Feier meldet sich eine unbezahlte Anzahlungsrechnung
FEIER_TAGE = 7            # so lange nach der Feier meldet sich „Rechnung schreiben“ noch (z. B. nach dem Urlaub)
VERTRAG_TAGE = 7          # so lange nach dem Verschicken darf ein Vertrag unterwegs sein
TAKT = 300                # Hintergrund prüft alle 5 Minuten, ob die Uhrzeit erreicht ist
DESKTOP_ZUSTELLER = None  # setzt desktop/start.py: Funktion(titel, text)
_waechter = []


# ---------- Einstellungen ----------

def arten(a):
    try:
        liste = json.loads(a.get("meldung_arten") or "null")
    except ValueError:
        liste = None
    return [k for k in ARTEN if k in liste] if isinstance(liste, list) else list(ARTEN)


def neue_arten_einschalten():
    """Seit 1.26: wer schon eine eigene Auswahl gespeichert hat, bekommt neue Arten einmal dazugeschaltet."""
    a = db.get_settings()
    neu = {k: f for k, f in NEU_AN.items() if not a.get(f)}
    if not neu:
        return
    werte = {f: True for f in neu.values()}   # mehrere Arten können sich eine Marke teilen
    if a.get("meldung_arten"):
        try:
            liste = json.loads(a["meldung_arten"])
        except ValueError:
            liste = None
        if isinstance(liste, list):
            werte["meldung_arten"] = json.dumps(liste + [k for k in neu if k not in liste])
    db.save_settings(werte)


def anzahlungen_vor_feier(heute=None):
    """Seit 1.26: Anzahlungsrechnungen, die noch offen sind, obwohl die Feier in höchstens 14 Tagen ist."""
    heute = heute or date.today()
    liste = []
    for r in db.list_invoices():
        if (r.get("rechnungsart") != "anzahlung" or r.get("bezahlt") or r.get("storno_von")
                or r.get("storniert_durch")):
            continue
        try:
            feier = date.fromisoformat(formate.leistungsdatum(r))
        except ValueError:
            continue
        tage = (feier - heute).days
        if 0 <= tage <= ANZAHLUNG_TAGE:
            liste.append({"id": r["id"], "nummer": r["nummer"], "name": r["kunde"].get("name") or "",
                          "feier": feier.isoformat(), "tage": tage})
    return sorted(liste, key=lambda x: x["feier"])


def arten_pruefen(wert):
    """Für settings_put: JSON-Liste bekannter Arten, sonst ValueError."""
    liste = json.loads(wert) if isinstance(wert, str) else wert
    if not isinstance(liste, list) or any(k not in ARTEN for k in liste):
        raise ValueError("Unbekannte Benachrichtigung")
    return json.dumps([k for k in ARTEN if k in liste])


def zeit_pruefen(wert):
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(wert or "")):
        raise ValueError("Uhrzeit für Benachrichtigungen bitte als HH:MM")
    return wert


def weg():
    """Wie wird gemeldet? 'ha' (Add-on), 'desktop' oder None (z. B. lokal im Browser)."""
    if os.environ.get("SUPERVISOR_TOKEN"):
        return "ha"
    if DESKTOP_ZUSTELLER:
        return "desktop"
    return None


# ---------- Was steht an? ----------

def _tage_ziel(r):
    return formate.faellig(r)


def _tage_seit(iso, heute):
    try:
        return (heute - date.fromisoformat(str(iso)[:10])).days
    except ValueError:
        return -1     # kaputtes Datum (z. B. aus einer fremden Sicherung): nicht melden statt alle Meldungen anzuhalten


_de = formate.datum


def _vorname(name):
    return (name or "").split(" ")[0]


def anstehend(heute=None, a=None):
    """Liste von Punkten {art, schluessel, text} – unabhängig davon, ob schon gemeldet."""
    heute = heute or date.today()
    a = a if a is not None else db.get_settings()
    punkte = []
    for r in db.list_invoices():
        if r.get("bezahlt") or r.get("storno_von") or r.get("storniert_durch"):
            continue
        faellig = _tage_ziel(r)
        if faellig and faellig < heute:
            tage = (heute - faellig).days
            punkte.append({"art": "ueberfaellig", "schluessel": f"ueberfaellig|{r['id']}", "wieder": 7,
                           "text": f"Rechnung {r['nummer']} ({r['kunde']['name']}) seit {tage} {'Tag' if tage == 1 else 'Tagen'} überfällig"})
    for x in anzahlungen_vor_feier(heute):   # seit 1.26
        wann = "heute" if x["tage"] == 0 else "morgen" if x["tage"] == 1 else f"in {x['tage']} Tagen"
        punkte.append({"art": "anzahlung", "schluessel": f"anzahlung|{x['id']}", "wieder": 7,
                       "text": f"Anzahlung {x['nummer']} ({x['name']}) noch nicht bezahlt – die Feier ist {wann} ({_de(x['feier'])})"})
    import iab   # seit 1.26: Investitionsabzug – Frist zum Anschaffen endet
    for x in iab.fristen(heute):
        wann = ("ist abgelaufen" if x["stand"] == "abgelaufen" else f"endet am {_de(x['frist'])}")
        punkte.append({"art": "iab", "schluessel": f"iab|{x['id']}|{x['stand']}", "wieder": 30,
                       "text": f"Investitionsabzug „{x['beschreibung'][:60]}“ ({x['jahr']}): die Frist zum Anschaffen {wann}"})
    import kundenakte   # seit 1.28: am Morgen nach der Feier an die Rechnung erinnern (einmal)
    for f in kundenakte.gebuchte_feiern():
        tage = _tage_seit(f["feier"], heute)
        if 1 <= tage <= FEIER_TAGE:
            wann = "gestern" if tage == 1 else f"am {_de(f['feier'])}"
            punkte.append({"art": "feier", "schluessel": f"feier|{f['art']}|{f['id']}",
                           "text": f"Feier {_vorname(f['name']) or f['nummer']} war {wann} – Rechnung schreiben (oder Bar bezahlt vermerken)?"})
    import vertraege
    for v in vertraege.liste():
        am = v.get("verschickt_am")
        if v.get("status") == "verschickt" and am and (heute - date.fromisoformat(am[:10])).days >= VERTRAG_TAGE:
            punkte.append({"art": "vertrag", "schluessel": f"vertrag|{v['id']}",
                           "text": f"Vertrag {v['nummer']} ({v['kunde'].get('name') or 'ohne Namen'}) seit {(heute - date.fromisoformat(am[:10])).days} Tagen nicht unterschrieben zurück"})
    nf = int(a.get("nachfassen_tage", 7) or 0)
    for o in db.list_offers():
        if nf <= 0 or o.get("status") != "offen" or o.get("nachgefragt_am") or (o.get("gueltig_bis") and o["gueltig_bis"] < heute.isoformat()):
            continue
        gesendet = ((o.get("versand") or [{}])[-1].get("zeitpunkt") or o["datum"])[:10]
        tage = (heute - date.fromisoformat(gesendet)).days
        if tage >= nf:
            punkte.append({"art": "nachfragen", "schluessel": f"nachfragen|{o['id']}",
                           "text": f"Angebot {o['nummer']} an {_vorname(o['kunde']['name'])}: keine Antwort seit {tage} Tagen – nachfragen?"})
    import finanzen   # seit 1.19: Belege, die noch kommen sollen – nach einer Woche, dann wöchentlich
    fehlend = [x for x in finanzen.fehlende_belege() if _tage_seit(x["datum"], heute) >= 7]
    if fehlend:
        namen = ", ".join(dict.fromkeys(x["lieferant"] or "Ausgabe" for x in fehlend))
        punkte.append({"art": "belege", "schluessel": f"belege|{max(x['id'] for x in fehlend)}", "wieder": 7,
                       "text": f"{len(fehlend)} Beleg{'' if len(fehlend) == 1 else 'e'} fehl{'t' if len(fehlend) == 1 else 'en'} noch ({namen[:80]})"})
    import abos   # seit 1.19: Kündigungsfrist von Abos, Garantie
    for k in abos.kuendigungen(heute):
        punkte.append({"art": "kuendigung", "schluessel": f"kuendigung|{k['id']}|{k['verlaengert_am']}", "wieder": 7,
                       "text": f"Abo {k['lieferant']} verlängert sich am {_de(k['verlaengert_am'])} – kündigen bis {_de(k['kuendigen_bis'])}"})
    for g in finanzen.garantien(heute):
        if g["bald"]:
            was = " ".join(x for x in (g["lieferant"], g["beschreibung"]) if x) or "Gerät"
            punkte.append({"art": "garantie", "schluessel": f"garantie|{g['id']}|{g['garantie_bis']}",
                           "text": f"Garantie {was[:60]} endet am {_de(g['garantie_bis'])}"})
    import unterlagen   # seit 1.20: Unterlagen mit „gültig bis / Frist“
    for u in unterlagen.fristen(heute):
        wann = (f"seit {_de(u['gueltig_bis'])} abgelaufen" if u["frist_stand"] == "abgelaufen"
                else f"gültig bis {_de(u['gueltig_bis'])} (noch {u['frist_tage']} {'Tag' if u['frist_tage'] == 1 else 'Tage'})")
        punkte.append({"art": "unterlagen", "schluessel": f"unterlage|{u['id']}|{u['gueltig_bis']}",
                       "text": f"Unterlage „{u['titel'][:60]}“: {wann}"})
    import steuerfristen   # seit 1.23: Vorauszahlungen, Steuererklärung
    for f in steuerfristen.fristen(heute):
        punkte.append({"art": "steuer", "schluessel": f"steuer|{f['schluessel']}", "wieder": 3, "text": steuerfristen.text(f)})
    import steuerbescheid   # seit 1.27: Einspruchsfrist, Nachzahlung
    for b in steuerbescheid.erinnerungen(heute):
        punkte.append({"art": "bescheid", "schluessel": b["schluessel"], "wieder": 5, "text": b["text"]})
    import steuerschaetzung   # seit 1.27: Rücklage einmal im Monat, Jahresend-Check einmal im November
    d = steuerschaetzung.schaetzung_heute(heute, a)
    try:
        r = steuerschaetzung.ruecklage_erinnern(heute, a, d)
    except Exception:   # noqa: BLE001 – eine Schätzung darf die übrigen Meldungen nie verhindern
        r = None
    if r:
        punkte.append({"art": "ruecklage", "schluessel": f"ruecklage|{r['monat']}", "text": ruecklage_text(r)})
    if steuerschaetzung.jahresende_hinweisen(heute, d):
        punkte.append({"art": "jahresende", "schluessel": f"jahresende|{heute.year}",
                       "text": f"Jahresend-Check {heute.year}: Was eine Anschaffung noch in diesem Jahr spart – unter Finanzen → Übersicht"})
    import pruefung   # seit 1.22: Ergebnis der Prüfung im Hintergrund – nur wenn etwas nicht stimmt
    for p in pruefung.probleme():
        punkte.append({"art": "pruefung", "schluessel": p["schluessel"], "wieder": 7, "text": p["text"]})
    intervall = int(a.get("sicherung_erinnerung_tage", 30) or 0)
    letzte = a.get("_letzte_sicherung")
    if intervall:
        seit = (heute - date.fromisoformat(letzte[:10])).days if letzte else None
        if (seit is None and punkte) or (seit is not None and seit >= intervall):
            punkte.append({"art": "sicherung", "schluessel": f"sicherung|{(letzte or '')[:10]}", "wieder": 7,
                           "text": "Datensicherung fällig" + (f" – letzte vor {seit} Tagen" if seit else "")})
    return punkte


def ruecklage_text(r):
    return f"Rücklage fürs Finanzamt: diesen Monat {formate.euro(r['offen'])} zurücklegen"


def _schon(punkt, heute):
    """Schon gemeldet? Mit „wieder“ (Tage) kommt der Punkt nach so vielen Tagen erneut."""
    with db.connect() as con:
        r = con.execute("SELECT am FROM meldungen_gesendet WHERE schluessel = ?", (punkt["schluessel"],)).fetchone()
    if not r:
        return False
    return not punkt.get("wieder") or (heute - date.fromisoformat(r["am"][:10])).days < punkt["wieder"]


def _merken(schluessel, heute):
    with db.connect() as con:
        con.execute("INSERT OR REPLACE INTO meldungen_gesendet (schluessel, am) VALUES (?, ?)", (schluessel, heute.isoformat()))


def neu(heute=None, a=None):
    """Was noch nicht gemeldet wurde – nur die eingeschalteten Arten."""
    heute = heute or date.today()
    a = a if a is not None else db.get_settings()
    an = set(arten(a))
    return [p for p in anstehend(heute, a) if p["art"] in an and not _schon(p, heute)]


def zusammenfassen(punkte):
    """Titel und Text einer Sammelmeldung."""
    if len(punkte) == 1:
        return "DJ Office Studio", punkte[0]["text"]
    zeilen = [p["text"] for p in punkte[:6]] + ([f"… und {len(punkte) - 6} weitere"] if len(punkte) > 6 else [])
    return f"DJ Office Studio: {len(punkte)} Punkte stehen an", "\n".join(zeilen)


# ---------- Zustellen ----------

class MeldungFehler(Exception):
    pass


def _ha(pfad, daten=None):
    token = os.environ.get("SUPERVISOR_TOKEN")
    req = urllib.request.Request("http://supervisor/core/api" + pfad, method="POST" if daten is not None else "GET",
                                 data=None if daten is None else json.dumps(daten).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise MeldungFehler(f"Home Assistant lehnt ab ({e.code})") from e
    except (OSError, ValueError) as e:
        raise MeldungFehler("Home Assistant nicht erreichbar") from e


def zustellen(titel, text, a=None):
    a = a if a is not None else db.get_settings()
    w = weg()
    if w == "ha":   # Glocke in der Seitenleiste; gleiche ID → eine neue Meldung ersetzt die alte
        _ha("/services/persistent_notification/create", {"title": titel, "message": text, "notification_id": "dj_office_studio"})
    elif w == "desktop":
        DESKTOP_ZUSTELLER(titel, text)
    else:
        raise MeldungFehler("Benachrichtigungen gibt es im Home-Assistant-Add-on und in der Desktop-App")


def tagesmeldung(heute=None):
    """Sammelmeldung senden und die Punkte merken. Rückgabe: Anzahl gemeldeter Punkte."""
    heute, a = heute or date.today(), db.get_settings()
    punkte = [p for p in neu(heute, a) if p["art"] != "postfach"]
    if punkte:
        zustellen(*zusammenfassen(punkte), a=a)
        for p in punkte:
            _merken(p["schluessel"], heute)
    return len(punkte)


def postfach_gemeldet(anzahl, ordner=()):
    """Vom Postfach nach dem Abholen: sofort melden (falls eingeschaltet)."""
    a = db.get_settings()
    if not anzahl or not a.get("meldung_an") or "postfach" not in arten(a) or not weg():
        return False
    text = f"{anzahl} neue{'r' if anzahl == 1 else ''} Beleg{'' if anzahl == 1 else 'e'} aus dem Postfach – bitte unter Finanzen → Ausgaben prüfen"
    try:
        zustellen("DJ Office Studio", text, a=a)
        return True
    except Exception:   # noqa: BLE001 – Abholen darf daran nicht scheitern
        return False


# ---------- Hintergrund ----------

def _faellig_jetzt(a, jetzt):
    return a.get("meldung_an") and jetzt.strftime("%H:%M") >= (a.get("meldung_zeit") or "09:00") \
        and a.get("_meldung_tag") != jetzt.date().isoformat()


def _schleife():
    time.sleep(60)
    while True:
        try:
            import umsatzsteuer   # seit 1.28: vorgemerkter Umstieg auf Umsatzsteuer – auch wenn die App über Neujahr läuft
            umsatzsteuer.umstieg_faellig()
        except Exception as e:   # noqa: BLE001
            print("Umstieg auf Umsatzsteuer nicht möglich:", e)
        try:
            a, jetzt = db.get_settings(), datetime.now()
            if weg() and _faellig_jetzt(a, jetzt):
                db.save_settings({"_meldung_tag": jetzt.date().isoformat()})
                tagesmeldung()
        except Exception:   # noqa: BLE001 – der Wächter darf nie sterben
            pass
        time.sleep(TAKT)


def waechter_starten():
    import finanzen
    try:
        neue_arten_einschalten()
    except Exception as e:   # nie den Start aufhalten
        print("Neue Benachrichtigungen nicht eingeschaltet:", e)
    if finanzen.HINTERGRUND and not _waechter:
        t = threading.Thread(target=_schleife, daemon=True, name="meldungen")
        _waechter.append(t)
        t.start()


# ---------- Desktop: Meldung des Betriebssystems ----------

def desktop_melden(titel, text):
    """macOS: Mitteilungszentrale, Windows: Infobereich – ohne Zusatzpakete, Texte nie im Befehl selbst."""
    if sys.platform == "darwin":
        subprocess.run(["osascript", "-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
                        "-e", "end run", titel, text], check=False, timeout=15, capture_output=True)
    elif sys.platform == "win32":
        skript = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
            "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
            "$t = $x.GetElementsByTagName('text'); $t.Item(0).AppendChild($x.CreateTextNode($env:DJOS_TITEL)) > $null;"
            "$t.Item(1).AppendChild($x.CreateTextNode($env:DJOS_TEXT)) > $null;"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("
            "'{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe').Show("
            "[Windows.UI.Notifications.ToastNotification]::new($x))")
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", skript], check=False, timeout=30,
                       capture_output=True, env=os.environ | {"DJOS_TITEL": titel, "DJOS_TEXT": text},
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        subprocess.run(["notify-send", titel, text], check=False, timeout=15, capture_output=True)


# ---------- API ----------

@bp.get("/api/meldungen")
def stand():
    a = db.get_settings()
    return jsonify({"weg": weg(), "arten": list(ARTEN.items()),   # Liste: Reihenfolge bleibt
                    "anstehend": [p for p in anstehend(a=a) if p["art"] in arten(a)], "letzter_tag": a.get("_meldung_tag"),
                    "zeit": a.get("meldung_zeit") or "09:00"})


@bp.post("/api/meldungen/probe")
def probe():
    try:
        zustellen("DJ Office Studio", "Probemeldung – so sehen Benachrichtigungen aus.")
    except MeldungFehler as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:   # noqa: BLE001
        return jsonify({"error": f"Meldung nicht zugestellt ({e.__class__.__name__})"}), 400
    return jsonify({"ok": True})
