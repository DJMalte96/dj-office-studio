"""Seit 1.27: Steuerbescheide erfassen – Einkommensteuerbescheid mit festgesetzter Steuer, Nachzahlung bzw. Erstattung und
den neuen Vorauszahlungen.

- Die Datei (PDF oder Foto) landet unter Unterlagen (Bereich „Finanzamt & Steuer“). Die App versucht, die Zahlen daraus
  zu lesen (PDF-Text, sonst Texterkennung) – nur als Vorschlag, jeder Wert wird im Formular geprüft.
- Vorauszahlungen laut Bescheid lassen sich in die Steuer-Fristen übernehmen (Betrag je Quartal).
- Vergleich mit der App: Einkünfte aus Gewerbebetrieb laut Bescheid ↔ Gewinn laut EÜR (mit Investitionsabzug) und die
  festgesetzte Einkommensteuer ↔ Steuer-Schätzung.
- Einspruchsfrist: ein Monat nach Bekanntgabe (§ 355 AO). Bekanntgabe gilt am vierten Tag nach dem Datum des
  Bescheids (§ 122 Abs. 2 AO, seit 2025; davor am dritten). Endet die Frist an einem Wochenende oder Feiertag, gilt der
  nächste Werktag (§ 108 Abs. 3 AO). Gerechnet wird vorsichtig: Fällt schon die Bekanntgabe auf ein Wochenende, kann
  die Frist in Wahrheit etwas später enden – nie früher.
- Seit 1.27.3 auch aus den Unterlagen: Beim Hochladen erkennt die App einen Einkommensteuerbescheid (Dateiname, Titel
  oder PDF-Text) und bietet „Steuerbescheid erfassen“ an; der Bescheid wird dann mit dieser Unterlage verknüpft – die
  Datei liegt nur einmal da.
- Erinnert wird 14 Tage vor Ende der Einspruchsfrist (bis „Passt“ oder „Einspruch eingelegt“) und 7 Tage vor der
  Zahlung einer Nachzahlung (bis „Bezahlt“). Keine Steuerberatung.
"""
import calendar
import os
import re
from collections import Counter
import tempfile
from datetime import date, timedelta

from flask import Blueprint, abort, jsonify, request

import db
import formate

bp = Blueprint("steuerbescheid", __name__)

EINSPRUCH_VORLAUF = 14
ZAHLEN_VORLAUF = 7
MAX_BETRAG = 10_000_000
EINSPRUCH = ("", "passt", "eingelegt")
FELDER = ("est", "soli", "kist", "gewinn", "nachzahlung", "vz_est", "vz_soli", "vz_kist")


def _monat_spaeter(d):
    """Gleicher Tag im Folgemonat – gibt es ihn nicht, der letzte Tag des Monats (§ 188 Abs. 3 BGB)."""
    j, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return date(j, m, min(d.day, calendar.monthrange(j, m)[1]))


def bekanntgabe(datum):
    return datum + timedelta(days=4 if datum.year >= 2025 else 3)


def einspruch_bis(datum, land=""):
    import steuerfristen
    return steuerfristen._werktag(_monat_spaeter(bekanntgabe(datum)), land)


# ---------- Werte aus dem Bescheid lesen (nur Vorschlag) ----------

_ZAHL = r"-?\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|-?\d+(?:,\d{1,2})?"
_DATUM = r"(\d{1,2})\.(\d{1,2})\.(\d{4})"


def _zahl(t):
    t = t.strip()
    return round(float(t.replace(".", "").replace(",", ".")), 2)


def _iso(m):
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def _zahlen_am_ende(zeile, hoechstens=3):
    """Die Beträge am Ende einer Tabellenzeile („… 10.184,00 0,00 916,56“) – von hinten, bis etwas
    kommt, das kein Betrag ist (Punkte, Lesefehler, Text)."""
    zahlen = []
    for wort in reversed(zeile.replace("€", " ").replace("EUR", " ").split()):
        if len(zahlen) == hoechstens or not re.fullmatch(_ZAHL, wort):
            break
        zahlen.insert(0, _zahl(wort))
    return zahlen


def lesen(text):
    """Text eines Einkommensteuerbescheids → {feld: wert} mit dem, was sich sicher genug finden ließ.

    Seit 1.27.4/1.27.5 auf echte, eingescannte Bescheide ausgelegt: Tabellenzeilen mit Punkten und
    Lesefehlern („Festgesstzt. werden. 2... 13.679,00 0,00 1.231,11“), die Beträge stehen am Zeilenende."""
    t = re.sub(r"[ \t ]+", " ", text or "")
    zeilen = t.splitlines()
    aus = {}
    # Die Überschrift steht oft mehrmals da, die Texterkennung verliest sich mal („Bescheid für
    # 203232“) – also nur glatte Jahreszahlen nehmen, die häufigste gewinnt.
    jahre = re.findall(r"(?:Bescheid|Einkommensteuer\w*)\s+(?:für|f\.)\s+(?:das\s+Jahr\s+|den\s+Veranlagungszeitraum\s+)?(20\d\d)(?!\d)", t, re.I)
    if jahre:
        aus["jahr"] = int(Counter(jahre).most_common(1)[0][0])
    m = re.search(r"Datum\s*:?\s*" + _DATUM, t) or re.search(r"\bvom\s+" + _DATUM, t)
    if m and _iso(m):
        aus["datum"] = _iso(m)

    # Festsetzung: Einkommensteuer, Soli, Kirchensteuer
    for z in zeilen:
        if re.search(r"\bFest\w{4,9}\W*\s*werden\b", z, re.I) and not re.search(r"Vorauszahlung", z, re.I):
            zahlen = _zahlen_am_ende(z)
            if zahlen:
                for k, v in zip(("est", "soli", "kist"), zahlen):
                    aus[k] = v
                break
    if "est" not in aus:
        m = re.search(r"[Ff]estgesetzt\s+werden\s*:?\s*((?:(?:" + _ZAHL + r")\s*(?:€|EUR)?\s*){1,3})", t)
        if m:
            zahlen = [_zahl(x) for x in re.findall(_ZAHL, m.group(1))]
            for k, v in zip(("est", "soli", "kist"), zahlen):
                aus[k] = v

    # „Einkünfte aus Gewerbebetrieb“ – der Betrag steht am Ende derselben oder einer der nächsten
    # Zeilen („als Einzelunternehmer ...... -549“) und darf negativ sein.
    for i, z in enumerate(zeilen):
        if re.search(r"Einkünfte\s+aus\s+Gewerbebetrieb", z, re.I):
            for k in zeilen[i:i + 3]:
                zahl = _zahlen_am_ende(k, 1)
                if zahl:
                    aus["gewinn"] = zahl[0]
                    break
            break

    aus.update(_abrechnung(t, zeilen))
    m = re.search(r"(?:spätestens|bis\s+zum|bis)\s+(?:am\s+)?" + _DATUM, t)
    if m and _iso(m) and aus.get("nachzahlung", 0) > 0:
        aus["zahlen_bis"] = _iso(m)
    aus.update(_vorauszahlungen(t, zeilen))
    return aus


def _abrechnung(t, zeilen):
    """Nachzahlung (+) oder Erstattung (−) laut Abrechnung."""
    # 1. Der Satz mit der Summe ist am sichersten.
    m = re.search(r"Guthaben\s+von\s+(" + _ZAHL + ")", t, re.I)
    if m:
        return {"nachzahlung": -abs(_zahl(m.group(1)))}
    m = re.search(r"(?:Gesamtbetrag|Betrag)\s+von\s+(" + _ZAHL + r")\s*(?:€|EUR)?\s+(zahlen|wird|werden)\s*(\w*)", t, re.I)
    if m:
        erstattet = m.group(2).lower() != "zahlen" and "erstatt" in m.group(3).lower()
        if m.group(2).lower() == "zahlen" or erstattet:
            return {"nachzahlung": -abs(_zahl(m.group(1))) if erstattet else abs(_zahl(m.group(1)))}
    # 2. Die Zeilen der Abrechnung zusammenzählen – die letzte Stufe zuerst („noch zu zahlen“ kommt
    #    nach „zu wenig/zu viel entrichtet“ und Verrechnungen).
    def zeile(muster):
        for z in zeilen:
            if re.search(muster, z, re.I):
                zahlen = [abs(x) for x in _zahlen_am_ende(z)]
                if zahlen:
                    return round(sum(zahlen), 2)
        return None
    for muster, vorzeichen in ((r"\bn\w{2,3}\W*\s*zu\W*\s*zahlen\b", 1), (r"zu\s+erstatten|wird\s+erstattet", -1),
                               (r"noch\s+zu\s+entrichten|nachzuzahlen", 1)):
        summe = zeile(muster)
        if summe is not None:
            return {"nachzahlung": vorzeichen * summe}
    wenig, viel = zeile(r"zu\s+wenig\s+entrichtet"), zeile(r"zu\s+viel\s+entrichtet")
    if (wenig is None) != (viel is None):
        return {"nachzahlung": wenig if wenig is not None else -viel}
    # 3. Alte, einfache Formulierungen
    m = re.search(r"(Nachzahlung|Bitte\s+zahlen\s+Sie|Erstattung|wird\s+erstattet|zu\s+erstatten)[^\d\n]{0,60}(" + _ZAHL + r")(?![.\d])", t, re.I)
    if m:
        betrag = abs(_zahl(m.group(2)))
        return {"nachzahlung": -betrag if re.match(r"erstatt|zu\s+erstatten|wird\s+erstattet", m.group(1), re.I) else betrag}
    return {}


def _vorauszahlungen(t, zeilen):
    """Vierteljährliche Vorauszahlungen. Die Tabelle im Bescheid:
         Einkommensteuer:      2026  144,00 144,00 144,00 144,00
                               2027 und weitere Jahre  174,00 …
         Solidaritätszuschlag: 2026  0,00 …
         Kirchensteuer …:      2026  12,00 …
    Genommen wird je Steuer die erste Jahreszeile (das nächste Jahr)."""
    m = re.search(r"Vierteljahresbetr\w*\s*:?\s*((?:(?:" + _ZAHL + r")\s*(?:€|EUR)?\s*){1,3})", t)
    if m:
        zahlen = [_zahl(x) for x in re.findall(_ZAHL, m.group(1))]
        return dict(zip(("vz_est", "vz_soli", "vz_kist"), zahlen))
    start = next((i for i, z in enumerate(zeilen) if re.search(r"Vorauszahlungen\s+werden\s+festgesetzt", z, re.I)), None)
    if start is None:
        return {}
    aus, reihe, art = {}, ["vz_est", "vz_soli", "vz_kist"], None
    for z in zeilen[start + 1:start + 30]:
        if re.search(r"Besteuerungsgrundlagen|Erläuterungen|Rechtsbehelf", z, re.I):
            break
        for muster, k in ((r"Einkommensteuer", "vz_est"), (r"Solidar", "vz_soli"), (r"Kirchen", "vz_kist")):
            if re.search(muster, z, re.I):
                art = k
        jahrzeile = re.match(r"\W*20\d\d\b(?!\s*und)", z)
        zahlen = _zahlen_am_ende(z, 4) if jahrzeile else []
        if zahlen:
            k = art if art in reihe else (reihe[0] if reihe else None)
            if k:
                aus[k] = zahlen[0]
                reihe.remove(k)
            art = None
    return aus


_NAME_BESCHEID = re.compile(r"steuerbescheid|einkommensteuer\w*[\s_-]*bescheid|bescheid\w*[\s_-]*(?:über|ueber|zur)?[\s_-]*einkommensteuer|est[\s_-]?bescheid", re.I)


def ist_bescheid(text):
    """Sieht der Text nach einem Einkommensteuerbescheid aus (nicht nur ein Brief vom Finanzamt)?"""
    t = re.sub(r"\s+", " ", text or "")
    return bool(re.search(r"Bescheid\b.{0,120}Einkommensteuer|Einkommensteuer\w*bescheid", t, re.I)
                and re.search(r"festgesetzt|Vorauszahlung|Abrechnung", t, re.I))


def erkennen(name, daten, titel=""):
    """Schnell (ohne Texterkennung): ist diese Datei ein Einkommensteuerbescheid? – nach Name/Titel oder PDF-Text."""
    if _NAME_BESCHEID.search(f"{name} {titel}"):
        return True
    if os.path.splitext(name)[1].lower() != ".pdf":
        return False
    try:
        import belege
        return ist_bescheid(belege.pdf_text(daten) or "")
    except Exception:   # noqa: BLE001 – ein Hinweis darf das Ablegen nie stören
        return False


def text_aus_datei(name, daten):
    """PDF-Text, bei Scans und Fotos die Texterkennung (kann dauern). Nie ein Fehler – dann eben leer."""
    import grenzen
    import pdflesen
    endung = os.path.splitext(name)[1].lower()
    text = ""
    if endung == ".pdf":
        try:
            # Layout-Modus: bei Scans mit Textebene stehen Beschriftung und Beträge sonst in
            # getrennten Blöcken – so bleibt „Festgesetzt werden … 13.679,00 0,00 1.231,11“ eine Zeile.
            text = grenzen.text_begrenzen(pdflesen.text(daten, layout=True)[0]) or ""
        except Exception:   # noqa: BLE001
            text = ""
    if len(text.strip()) >= 40:
        return text
    try:
        import texterkennung
        with tempfile.TemporaryDirectory(prefix="djos-bescheid-") as tmp:
            pfad = os.path.join(tmp, "bescheid" + endung)
            with open(pfad, "wb") as f:
                f.write(daten)
            return texterkennung.lesen(pfad, zeitlimit=120) or text
    except Exception:   # noqa: BLE001 – Texterkennung nicht verfügbar oder fehlgeschlagen
        return text


# ---------- Speichern und Anzeigen ----------

def _aus_zeile(r, heute=None, land=""):
    heute = heute or date.today()
    x = dict(r)
    x["einspruch_bis"] = None
    x["einspruch_tage"] = None
    if x.get("datum"):
        bis = einspruch_bis(date.fromisoformat(x["datum"]), land)
        x["einspruch_bis"] = bis.isoformat()
        x["einspruch_tage"] = (bis - heute).days
    x["zahlen_tage"] = (date.fromisoformat(x["zahlen_bis"]) - heute).days if x.get("zahlen_bis") else None
    return x


def _vergleich(x):
    """Bescheid ↔ App: Gewinn laut EÜR (mit § 7g) und geschätzte Einkommensteuer."""
    import finanzen
    import iab
    import steuerschaetzung
    try:
        e = finanzen.euer(str(x["jahr"]))
    except Exception:   # noqa: BLE001 – Jahr ohne Daten
        return {}
    i = iab.im_jahr(x["jahr"])
    gewinn_app = round(e["gewinn"] - i["abzug"] + i["hinzurechnung"], 2)
    v = {"gewinn_app": gewinn_app}
    if x.get("gewinn") is not None:
        v["gewinn_diff"] = round(x["gewinn"] - gewinn_app, 2)
    if x["jahr"] < date.today().year:
        s = steuerschaetzung.schaetzen(x["jahr"], e=e)
        v["est_geschaetzt"] = s["est_gesamt"]
        v["est_diff"] = round((x.get("est") or 0) - s["est_gesamt"], 2) if x.get("est") is not None else None
        v["angaben"] = bool(s["einstellungen"]["andere"] or s["einstellungen"]["abzuege"])
    return v


def liste(heute=None):
    land = db.get_settings().get("bundesland") or ""
    with db.connect() as con:
        rows = con.execute("SELECT * FROM steuerbescheide ORDER BY jahr DESC, datum DESC, id DESC").fetchall()
    return [_aus_zeile(r, heute, land) for r in rows]


def holen(bid):
    with db.connect() as con:
        r = con.execute("SELECT * FROM steuerbescheide WHERE id = ?", (bid,)).fetchone()
    return _aus_zeile(r, land=db.get_settings().get("bundesland") or "") if r else None


def erinnerungen(heute=None):
    """Für Startseite und Benachrichtigungen → [{schluessel, art, text, tage, id}]."""
    heute = heute or date.today()
    aus = []
    for x in liste(heute):
        if not x["einspruch"] and x["einspruch_tage"] is not None and 0 <= x["einspruch_tage"] <= EINSPRUCH_VORLAUF:
            wann = "heute" if x["einspruch_tage"] == 0 else f"am {formate.datum(x['einspruch_bis'])}"
            aus.append({"schluessel": f"bescheid|{x['id']}|einspruch", "art": "einspruch", "id": x["id"], "tage": x["einspruch_tage"],
                        "jahr": x["jahr"], "datum": x["einspruch_bis"],
                        "text": f"Steuerbescheid {x['jahr']}: Die Einspruchsfrist endet {wann} – kurz prüfen, ob alles stimmt"})
        if (x.get("nachzahlung") or 0) > 0 and not x["nachzahlung_bezahlt"] and x["zahlen_tage"] is not None \
                and x["zahlen_tage"] <= ZAHLEN_VORLAUF:
            wann = "heute" if x["zahlen_tage"] == 0 else ("seit " if x["zahlen_tage"] < 0 else "bis ") + formate.datum(x["zahlen_bis"])
            aus.append({"schluessel": f"bescheid|{x['id']}|zahlen", "art": "zahlen", "id": x["id"], "tage": x["zahlen_tage"],
                        "jahr": x["jahr"], "datum": x["zahlen_bis"], "betrag": x["nachzahlung"],
                        "text": f"Steuer-Nachzahlung {x['jahr']}: {formate.euro(x['nachzahlung'])} {wann} fällig"})
    return aus


def _werte(d, alt=None):
    import steuerschaetzung
    alt = alt or {}
    w = {}
    jahr = d.get("jahr", alt.get("jahr"))
    try:
        jahr = int(jahr)
    except (TypeError, ValueError):
        raise ValueError("Bitte das Jahr des Bescheids eintragen.") from None
    if not 2000 <= jahr <= date.today().year:
        raise ValueError("Das Jahr des Bescheids liegt in der Zukunft.")
    w["jahr"] = jahr
    for k, name in (("datum", "Datum des Bescheids"), ("zahlen_bis", "Zahlen bis")):
        v = str(d.get(k, alt.get(k)) or "").strip()
        if v:
            m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", v)   # seit 1.27.3 auch TT.MM.JJJJ
            try:
                tag = date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else date.fromisoformat(v)
            except ValueError:
                raise ValueError(f"{name}: kein gültiges Datum") from None
            v = tag.isoformat()
            if k == "datum" and (tag > date.today() or tag.year <= jahr):
                raise ValueError("Das Datum des Bescheids passt nicht – es liegt nach dem Jahr, für das er gilt, und nicht in der Zukunft.")
        w[k] = v or None
    if not w["datum"]:
        raise ValueError("Bitte das Datum des Bescheids eintragen (steht oben rechts) – daraus ergibt sich die Einspruchsfrist.")
    for k in FELDER:
        v = d.get(k, alt.get(k))
        if v in (None, ""):
            w[k] = None
            continue
        try:
            z = steuerschaetzung.betrag(v)
        except (TypeError, ValueError):
            raise ValueError("Beträge bitte als Zahl, z. B. 1.234,00") from None
        grenze = (-MAX_BETRAG if k in ("gewinn", "nachzahlung") else 0)
        if not grenze <= z < MAX_BETRAG:
            raise ValueError("Beträge bitte als Zahl ab 0" if grenze == 0 else "Betrag unplausibel")
        w[k] = z
    w["einspruch"] = d.get("einspruch", alt.get("einspruch") or "")
    if w["einspruch"] not in EINSPRUCH:
        raise ValueError("Ungültiger Stand")
    w["nachzahlung_bezahlt"] = 1 if d.get("nachzahlung_bezahlt", alt.get("nachzahlung_bezahlt")) in (True, 1, "1", "true", "on") else 0
    w["notiz"] = str(d.get("notiz", alt.get("notiz")) or "").strip()[:1000]
    return w


def vorauszahlungen_uebernehmen(w):
    """Beträge je Quartal in die Steuer-Fristen – alle 0/leer: Vorauszahlungen aus."""
    teile = {"steuer_est_betrag": w.get("vz_est"), "steuer_soli_betrag": w.get("vz_soli"), "steuer_kist_betrag": w.get("vz_kist")}
    an = any((v or 0) > 0 for v in teile.values())
    db.save_settings({"steuer_est_vz": an, **{k: (v if v else None) for k, v in teile.items()}})
    return an


def _unterlage(uid):
    """Datei des Bescheids unter Unterlagen (für die Vorschau) – None, wenn es sie nicht (mehr) gibt."""
    if not uid:
        return None
    with db.connect() as con:
        r = con.execute("SELECT id, titel, datei_name FROM unterlagen WHERE id = ?", (uid,)).fetchone()
    return dict(r) if r else None


def _antwort(x):
    return x | {"vergleich": _vergleich(x), "unterlage": _unterlage(x.get("unterlage_id"))}


@bp.get("/api/steuerbescheide")
def liste_api():
    return jsonify({"liste": [_antwort(x) for x in liste()]})


@bp.post("/api/steuerbescheide/lesen")
def lesen_api():
    """Datei hochladen (oder seit 1.27.3 eine Unterlage nennen: unterlage_id) → Vorschläge (nichts wird gespeichert)."""
    import unterlagen
    uid = request.form.get("unterlage_id") or (request.get_json(silent=True) or {}).get("unterlage_id")
    if uid:
        try:
            name, daten = unterlagen.datei_holen(int(uid))
        except (TypeError, ValueError):
            return jsonify({"error": "Diese Unterlage gibt es nicht"}), 404
    else:
        f = request.files.get("datei")
        if not f or not f.filename:
            return jsonify({"error": "Bitte eine Datei auswählen"}), 400
        name, daten = f.filename, f.read(unterlagen.MAX_DATEI + 1)
        try:
            unterlagen.datei_pruefen(name, daten)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
    werte = lesen(text_aus_datei(name, daten))
    return jsonify({"werte": werte, "gefunden": len(werte)})


def _speichern(d, datei, bid=None):
    import unterlagen
    alt = holen(bid) if bid else None
    if bid and not alt:
        abort(404)
    w = _werte(d, alt)
    unterlage_id = alt.get("unterlage_id") if alt else None
    if datei is not None and datei.filename:
        daten = datei.read(unterlagen.MAX_DATEI + 1)
        name = os.path.basename(datei.filename.replace("\\", "/"))[:200]
        unterlagen.datei_pruefen(name, daten)
        neu = unterlagen.ablegen(name, daten, {"titel": f"Einkommensteuerbescheid {w['jahr']}", "bereich": "finanzamt",
                                              "datum": w["datum"], "gueltig_bis": None, "notiz": "aus „Steuerbescheid erfassen“"})
        unterlage_id = neu["id"]
    elif d.get("unterlage_id") not in (None, ""):   # seit 1.27.3: vorhandene Unterlage verknüpfen statt neu ablegen
        try:
            uid = int(d["unterlage_id"])
        except (TypeError, ValueError):
            raise ValueError("Diese Unterlage gibt es nicht")
        if not _unterlage(uid):
            raise ValueError("Diese Unterlage gibt es nicht")
        with db.connect() as con:
            andere = con.execute("SELECT jahr FROM steuerbescheide WHERE unterlage_id = ? AND id IS NOT ?", (uid, bid)).fetchone()
        if andere:
            raise ValueError(f"Diese Unterlage gehört schon zum Steuerbescheid {andere['jahr']}")
        unterlage_id = uid
    w["unterlage_id"] = unterlage_id
    spalten = list(w)
    with db.connect() as con:
        if bid:
            con.execute(f"UPDATE steuerbescheide SET {', '.join(f'{k} = ?' for k in spalten)} WHERE id = ?", [w[k] for k in spalten] + [bid])
        else:
            bid = con.execute(f"INSERT INTO steuerbescheide ({', '.join(spalten)}) VALUES ({', '.join('?' * len(spalten))})",
                              [w[k] for k in spalten]).lastrowid
    uebernommen = None
    if str(d.get("vz_uebernehmen") or "") in ("1", "true", "on", "True"):
        uebernommen = vorauszahlungen_uebernehmen(w)
    return _antwort(holen(bid)) | {"vz_uebernommen": uebernommen}


def _eingabe():
    if request.files or request.form:
        return dict(request.form), request.files.get("datei")
    return (request.get_json(silent=True) or {}), None


@bp.post("/api/steuerbescheide")
def anlegen_api():
    d, datei = _eingabe()
    try:
        return jsonify(_speichern(d, datei)), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.put("/api/steuerbescheide/<int:bid>")
def aendern_api(bid):
    d, datei = _eingabe()
    try:
        return jsonify(_speichern(d, datei, bid))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.delete("/api/steuerbescheide/<int:bid>")
def loeschen_api(bid):
    """Nur der Eintrag – die Datei bleibt unter Unterlagen (dort lässt sie sich selbst löschen)."""
    with db.connect() as con:
        if not con.execute("DELETE FROM steuerbescheide WHERE id = ?", (bid,)).rowcount:
            abort(404)
    return "", 204
