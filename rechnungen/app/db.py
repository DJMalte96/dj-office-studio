"""SQLite-Datenhaltung für Kunden, Textbausteine, Zahlungsbedingungen und Rechnungen."""
import re
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

import formate

DATA_DIR = os.environ.get("DATA_DIR", "/data")
DB_PATH = os.path.join(DATA_DIR, "rechnungen.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS kunden (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    zusatz TEXT DEFAULT '',
    strasse TEXT DEFAULT '',
    plz TEXT DEFAULT '',
    ort TEXT DEFAULT '',
    email TEXT DEFAULT '',
    notiz TEXT DEFAULT '',                       -- seit 1.15: eigene Notizen (nur in der App, nie auf Belegen)
    weitere_namen TEXT DEFAULT '[]'              -- seit 1.16: Namen zusammengeführter Einträge (Rechnungen behalten ihren Namen)
);
-- seit 1.16: Paare, die laut Nutzer keine Duplikate sind
CREATE TABLE IF NOT EXISTS kunden_kein_duplikat (
    a INTEGER NOT NULL,
    b INTEGER NOT NULL,
    PRIMARY KEY (a, b)
);
-- seit 1.26: Investitionsabzugsbetrag (§ 7g EStG) – geplante Anschaffung, im Abzugsjahr bis 50 % vom Gewinn abziehen
CREATE TABLE IF NOT EXISTS investitionsabzug (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jahr INTEGER NOT NULL,                       -- Abzugsjahr
    beschreibung TEXT NOT NULL,
    kosten REAL NOT NULL,                        -- voraussichtliche Anschaffungskosten
    prozent REAL NOT NULL DEFAULT 50,
    anlage_id INTEGER,                           -- verknüpfte Anschaffung (Anlagenverzeichnis) …
    angeschafft_am TEXT,                         -- … oder von Hand: Kaufdatum
    ak_tatsaechlich REAL,                        -- … und tatsächliche Kosten
    rueckgaengig_am TEXT,                        -- nicht gekauft: Abzug rückgängig gemacht
    notiz TEXT NOT NULL DEFAULT '',
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- seit 1.27: Steuerbescheide (Einkommensteuer) – Datei unter Unterlagen, Einspruchsfrist, Vorauszahlungen
CREATE TABLE IF NOT EXISTS steuerbescheide (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jahr INTEGER NOT NULL,                       -- Jahr, für das der Bescheid gilt
    datum TEXT,                                  -- Datum des Bescheids (→ Einspruchsfrist)
    est REAL, soli REAL, kist REAL,              -- festgesetzt
    gewinn REAL,                                 -- Einkünfte aus Gewerbebetrieb laut Bescheid
    nachzahlung REAL,                            -- > 0 zahlen, < 0 Erstattung
    zahlen_bis TEXT,
    nachzahlung_bezahlt INTEGER NOT NULL DEFAULT 0,
    vz_est REAL, vz_soli REAL, vz_kist REAL,     -- neue Vorauszahlungen je Quartal
    einspruch TEXT NOT NULL DEFAULT '',          -- '' offen | passt | eingelegt
    unterlage_id INTEGER,                        -- Datei unter Unterlagen
    notiz TEXT NOT NULL DEFAULT '',
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- seit 1.25: Ausgaben-Paare, die laut Nutzer nicht doppelt bezahlt sind (gleicher Lieferant und Betrag, kurz nacheinander)
CREATE TABLE IF NOT EXISTS ausgaben_kein_doppel (
    a INTEGER NOT NULL,
    b INTEGER NOT NULL,
    PRIMARY KEY (a, b)
);
-- seit 1.16: schon aus dem Postfach abgeholte Mails (Message-ID bzw. Ordner/UIDVALIDITY/UID) – nichts kommt doppelt
CREATE TABLE IF NOT EXISTS postfach_abgeholt (
    schluessel TEXT PRIMARY KEY,
    ordner TEXT,
    abgeholt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- seit 1.19: eigener Zeitaufwand je Auftritt (Rechnung) für den Stundenlohn – NULL = Standard aus den Einstellungen
CREATE TABLE IF NOT EXISTS aufwand (
    rechnung_id INTEGER PRIMARY KEY REFERENCES rechnungen(id) ON DELETE CASCADE,
    spiel REAL, vorbereitung REAL, aufbau REAL, abbau REAL, fahrt REAL
);
-- seit 1.18: Wechselkurse der EZB (Zwischenspeicher für Ausgaben in Fremdwährung)
CREATE TABLE IF NOT EXISTS wechselkurse (
    waehrung TEXT NOT NULL,
    datum TEXT NOT NULL,
    kurs REAL NOT NULL,
    PRIMARY KEY (waehrung, datum)
);
-- seit 1.17: Teilzahlungen zu Rechnungen (jede zählt in der EÜR im Jahr ihres Eingangs)
CREATE TABLE IF NOT EXISTS teilzahlungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rechnung_id INTEGER NOT NULL REFERENCES rechnungen(id) ON DELETE CASCADE,
    datum TEXT NOT NULL,
    betrag REAL NOT NULL,
    notiz TEXT DEFAULT '',
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- seit 1.17: schon gemeldete Benachrichtigungen – jeder Punkt kommt nur einmal
CREATE TABLE IF NOT EXISTS meldungen_gesendet (
    schluessel TEXT PRIMARY KEY,
    am TEXT
);
CREATE TABLE IF NOT EXISTS textbausteine (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titel TEXT NOT NULL,
    text TEXT NOT NULL,
    preis REAL,
    grundpreis REAL,
    grundstunden REAL,
    stundensatz REAL
);
CREATE TABLE IF NOT EXISTS zahlungsbedingungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titel TEXT NOT NULL,
    text TEXT NOT NULL,
    sortierung INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS aufgaben (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titel TEXT NOT NULL,
    faellig TEXT DEFAULT '',
    erledigt INTEGER DEFAULT 0,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS rechnungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nummer TEXT NOT NULL UNIQUE,
    datum TEXT NOT NULL,
    kunde_id INTEGER REFERENCES kunden(id) ON DELETE SET NULL,
    kunde_json TEXT NOT NULL,
    positionen_json TEXT NOT NULL,
    zahlungsbedingung TEXT NOT NULL,
    gesamt REAL NOT NULL,
    bezahlt INTEGER DEFAULT 0,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS mahnungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rechnung_id INTEGER NOT NULL REFERENCES rechnungen(id) ON DELETE CASCADE,
    stufe INTEGER NOT NULL,                -- 1 Zahlungserinnerung, 2 = 1. Mahnung, 3 = 2. Mahnung
    datum TEXT NOT NULL,
    frist TEXT NOT NULL,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS versand (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    art TEXT NOT NULL,                     -- rechnung | angebot | mahnung
    beleg_id INTEGER NOT NULL,             -- ID der Rechnung bzw. des Angebots
    mahnung_id INTEGER,
    an TEXT NOT NULL,
    betreff TEXT DEFAULT '',
    zeitpunkt TEXT DEFAULT (datetime('now', 'localtime'))
);
-- seit 1.21: Änderungsverlauf je Rechnung (nur lesen). Einträge entstehen in den Schreib-Funktionen unten; „bezug“
-- (z. B. „versand:12“) verhindert, dass nachträglich ermittelte Einträge für ältere Rechnungen doppelt erscheinen.
CREATE TABLE IF NOT EXISTS rechnung_verlauf (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rechnung_id INTEGER NOT NULL REFERENCES rechnungen(id) ON DELETE CASCADE,
    zeitpunkt TEXT DEFAULT (datetime('now', 'localtime')),
    art TEXT NOT NULL,
    text TEXT NOT NULL,
    details_json TEXT,
    bezug TEXT
);
-- seit 1.23: Änderungsverlauf je Ausgabe – geschrieben von Triggern (_verlauf_trigger), damit jede Änderung erfasst
-- wird, egal von wo (Formular, Abo, Texterkennung, Nachlesen). Bewusst ohne Fremdschlüssel: endgültig Gelöschtes bleibt
-- nachvollziehbar. alt_json/neu_json: die verfolgten Spalten vor bzw. nach der Änderung.
CREATE TABLE IF NOT EXISTS ausgabe_verlauf (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ausgabe_id INTEGER NOT NULL,
    zeitpunkt TEXT DEFAULT (datetime('now', 'localtime')),
    art TEXT NOT NULL,                     -- angelegt | geaendert | geloescht
    alt_json TEXT,
    neu_json TEXT
);
CREATE INDEX IF NOT EXISTS ausgabe_verlauf_id ON ausgabe_verlauf(ausgabe_id);
CREATE TABLE IF NOT EXISTS einstellungen (
    schluessel TEXT PRIMARY KEY,
    wert TEXT                              -- JSON-Wert
);
-- Finanzen (seit 1.1): Ausgaben mit Belegen
CREATE TABLE IF NOT EXISTS ausgaben (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL DEFAULT 'neu',          -- neu (hochgeladen, noch nicht geprüft) | ok
    belegdatum TEXT,
    bezahlt_am TEXT,
    lieferant TEXT DEFAULT '',
    beschreibung TEXT DEFAULT '',
    kategorie TEXT DEFAULT 'sonstiges',
    betrag REAL,                                 -- brutto, wie auf dem Beleg
    ust_satz REAL,                               -- Umsatzsteuer auf dem Beleg (für Vorsteuer), NULL = keine/unbekannt
    privatanteil REAL DEFAULT 0,                 -- Prozent
    beleg_datei TEXT,                            -- relativ zum Datenordner
    beleg_name TEXT,
    beleg_typ TEXT,                              -- pdf | xml | mail | msg | bild | unbekannt
    beleg_pruefsumme TEXT,
    mail_message_id TEXT,
    erkannt_json TEXT,                           -- Vorschläge und Fundstellen der Auswertung
    notiz TEXT DEFAULT '',
    rechnung_id INTEGER REFERENCES rechnungen(id) ON DELETE SET NULL,
    anlage_id INTEGER,
    paperless_id INTEGER,                        -- für die spätere Paperless-Anbindung
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ausgaben_pruefsumme ON ausgaben(beleg_pruefsumme);
-- Fahrten zu Veranstaltungen (automatisch je Rechnung oder von Hand)
-- Endgültig aus dem Papierkorb gelöscht: damit Paperless bzw. der Nur-lesen-Ordner sie nicht wieder hereinholen
-- Seit 1.19.3: vorhandene Belege neu ausgelesen – was sich geändert hat, zum Ansehen und Rückgängigmachen
CREATE TABLE IF NOT EXISTS belege_nachgelesen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ausgabe_id INTEGER,
    alt_json TEXT,                               -- {lieferant, beschreibung, kategorie} vorher (nur geänderte Felder)
    neu_json TEXT,                               -- dieselben Felder nachher
    erkannt_vorher TEXT,                         -- erkannt_json vorher (für Rückgängig)
    am TEXT,
    erledigt INTEGER DEFAULT 0                   -- 1 = angesehen bzw. rückgängig gemacht
);
-- Seit 1.19.5: was die Belegerkennung aus Korrekturen gelernt hat (art: name = Schreibweise des Lieferanten, wort = Kategorie)
CREATE TABLE IF NOT EXISTS logos (
    sha TEXT PRIMARY KEY,
    png BLOB NOT NULL
);
-- Seit 1.19.7: Original-PDFs importierter Rechnungen und Angebote – werden unverändert ausgeliefert
CREATE TABLE IF NOT EXISTS originale (
    sha TEXT PRIMARY KEY,
    pdf BLOB NOT NULL,
    erstellt TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS gelernt (
    art TEXT,
    schluessel TEXT,
    wert TEXT,
    anzahl INTEGER DEFAULT 1,
    am TEXT,
    PRIMARY KEY (art, schluessel, wert)
);
CREATE TABLE IF NOT EXISTS ausgaben_geloescht (
    pruefsumme TEXT,
    paperless_id INTEGER,
    geloescht_am TEXT
);
-- Belege-Ordner im Nur-lesen-Modus (z. B. Ablage von Paperless): bereits gesehene Dateien
CREATE TABLE IF NOT EXISTS belege_ordner_dateien (
    pfad TEXT PRIMARY KEY,
    groesse INTEGER,
    geaendert REAL
);
CREATE TABLE IF NOT EXISTS fahrten (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rechnung_id INTEGER REFERENCES rechnungen(id) ON DELETE SET NULL,
    datum TEXT NOT NULL,
    anlass TEXT DEFAULT '',
    start TEXT DEFAULT '',
    ziel TEXT DEFAULT '',
    km_einfach REAL,                             -- NULL = noch nicht berechnet
    hin_zurueck INTEGER DEFAULT 1,
    km_satz REAL DEFAULT 0.30,
    quelle TEXT DEFAULT 'auto',                  -- auto | korrigiert | hand
    fehler TEXT,                                 -- letzte Meldung der automatischen Berechnung
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- Anschaffungen über 800 € (Anlagenverzeichnis mit Abschreibung)
CREATE TABLE IF NOT EXISTS anlagen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bezeichnung TEXT NOT NULL,
    anschaffung_am TEXT,                         -- Kaufdatum
    kosten REAL,                                 -- Abschreibungsbasis (Kleinunternehmer brutto, sonst netto)
    nutzungsdauer INTEGER,                       -- Jahre (1 = Computer/Software, voll im Kaufjahr)
    restwert_start REAL,                         -- übernommen: Restwert zu Beginn von start_jahr …
    start_jahr INTEGER,
    rest_nutzungsdauer INTEGER,                  -- … und verbleibende Nutzungsdauer ab dann (Jahre)
    abgang_am TEXT,                              -- Verkauf / Verschrottung
    abgang_erloes REAL,
    ausgabe_id INTEGER,                          -- aus einer Ausgabe (Kategorie „Anschaffung über 800 €“)
    notiz TEXT DEFAULT '',
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- Einnahmen ohne Rechnung (z. B. Verkauf eines alten Geräts)
CREATE TABLE IF NOT EXISTS einnahmen_sonstige (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    datum TEXT NOT NULL,
    beschreibung TEXT NOT NULL,
    betrag REAL NOT NULL,
    ust_satz REAL,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS strecken_cache (
    schluessel TEXT PRIMARY KEY,                 -- geo:<adresse> bzw. km:<start>→<ziel>
    wert TEXT
);
CREATE TABLE IF NOT EXISTS angebote (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nummer TEXT NOT NULL UNIQUE,
    datum TEXT NOT NULL,
    gueltig_bis TEXT DEFAULT '',
    kunde_id INTEGER REFERENCES kunden(id) ON DELETE SET NULL,
    kunde_json TEXT NOT NULL,
    positionen_json TEXT NOT NULL,
    zahlungsbedingung TEXT DEFAULT '',
    hinweise TEXT DEFAULT '',
    gesamt REAL NOT NULL,
    status TEXT DEFAULT 'offen',          -- offen | angenommen | abgelehnt
    rechnung_id INTEGER REFERENCES rechnungen(id) ON DELETE SET NULL,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- seit 1.8: Jahresabschluss. Eine Zeile je Fassung; das Jahr ist zu, solange die neueste Fassung nicht wieder geöffnet ist.
CREATE TABLE IF NOT EXISTS jahresabschluss (
    jahr INTEGER NOT NULL,
    fassung INTEGER NOT NULL,
    abgeschlossen_am TEXT NOT NULL,
    gewinn REAL NOT NULL,
    euer_json TEXT NOT NULL,                     -- EÜR zum Zeitpunkt des Abschlusses
    pruefsumme TEXT NOT NULL,                    -- SHA-256 über die Dateien des Pakets
    datei TEXT NOT NULL,                         -- Paket, relativ zum Datenordner
    version TEXT DEFAULT '',                     -- App-Version beim Abschluss
    geoeffnet_am TEXT,                           -- wieder geöffnet (NULL = gilt noch)
    grund TEXT,
    PRIMARY KEY (jahr, fassung)
);
-- seit 1.9: Abos (wiederkehrende Ausgaben). Fällige Abbuchungen bestätigt man; erst dann gibt es eine Ausgabe.
CREATE TABLE IF NOT EXISTS abos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lieferant TEXT NOT NULL,
    beschreibung TEXT DEFAULT '',
    kategorie TEXT NOT NULL DEFAULT 'musik',
    betrag REAL NOT NULL,                        -- brutto, bis zur ersten Preisänderung
    rhythmus TEXT NOT NULL DEFAULT 'monatlich',  -- woechentlich | vierwochen | monatlich | … | eigen
    anzahl INTEGER DEFAULT 1,                    -- nur „eigen“: alle <anzahl> <einheit>
    einheit TEXT DEFAULT 'monate',               -- wochen | monate | jahre
    tag INTEGER DEFAULT 1,                       -- Tag im Monat (nicht bei Wochen-Rhythmen)
    beginn TEXT NOT NULL,
    ende TEXT,
    privatanteil REAL DEFAULT 0,
    erfasst_bis TEXT,                            -- Abbuchungen bis hierhin gelten als schon erfasst (nicht nachtragen)
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS abo_preise (
    abo_id INTEGER NOT NULL REFERENCES abos(id) ON DELETE CASCADE,
    ab TEXT NOT NULL,
    betrag REAL NOT NULL,
    PRIMARY KEY (abo_id, ab)
);
CREATE TABLE IF NOT EXISTS abo_termine (
    abo_id INTEGER NOT NULL REFERENCES abos(id) ON DELETE CASCADE,
    datum TEXT NOT NULL,
    status TEXT NOT NULL,                        -- ok (gebucht) | aus (nicht abgebucht)
    ausgabe_id INTEGER,
    PRIMARY KEY (abo_id, datum)
);
-- seit 1.13: Booking-Verträge (aus einem Angebot oder frei), Vertragsvorlage und Anlagen
CREATE TABLE IF NOT EXISTS vertraege (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nummer TEXT NOT NULL UNIQUE,                 -- V001, V002 …
    angebot_id INTEGER,                          -- NULL = Vertrag ohne Angebot
    angebot_nummer TEXT,
    kunde_id INTEGER,
    kunde_json TEXT NOT NULL,
    ort_json TEXT,                               -- abweichender Veranstaltungsort
    anlass TEXT NOT NULL DEFAULT '',
    datum TEXT NOT NULL DEFAULT '',
    von TEXT NOT NULL DEFAULT '',
    bis TEXT NOT NULL DEFAULT '',
    gage REAL NOT NULL DEFAULT 0,                -- Gesamtbetrag (brutto)
    kleinunternehmer INTEGER,
    felder_json TEXT NOT NULL DEFAULT '{}',      -- Aufbau, Ansprechpartner, Zahlung, Anzahlung, GEMA, Verpflegung …
    abschnitte_json TEXT NOT NULL DEFAULT '[]',  -- IDs der eingeschalteten Vorlage-Abschnitte
    status TEXT NOT NULL DEFAULT 'entwurf',      -- entwurf | verschickt | unterschrieben
    inhalt_json TEXT,                            -- festgehaltener Text ab „verschickt“
    verschickt_am TEXT,
    unterschrieben_json TEXT,                    -- {weg, am, notiz, dateiname}
    unterschrift_datei TEXT,                     -- relativ zu vertraege/unterschrieben
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS vertrag_abschnitte (
    id TEXT PRIMARY KEY,
    titel TEXT NOT NULL,
    text TEXT NOT NULL,
    an INTEGER NOT NULL DEFAULT 0,               -- standardmäßig in neuen Verträgen
    sortierung INTEGER NOT NULL DEFAULT 0,
    herkunft TEXT NOT NULL DEFAULT 'standard'    -- standard | eigen | Dateiname eines hochgeladenen Vertrags
);
CREATE TABLE IF NOT EXISTS vertrag_anlagen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    datei TEXT NOT NULL                          -- relativ zu vertraege/anlagen
);
-- seit 1.14: bar bezahlt – Quittung von Hand auf dem Quittungsblock; nur ein Vermerk für die Kundenakte, zählt nicht in der EÜR
CREATE TABLE IF NOT EXISTS barzahlungen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    datum TEXT NOT NULL,                         -- Tag, an dem das Geld kam
    betrag REAL NOT NULL,                        -- erhaltener Betrag (nur für die Kundenakte, nicht in der EÜR)
    kunde_id INTEGER,
    kunde_json TEXT NOT NULL,
    angebot_id INTEGER,
    vertrag_id INTEGER,
    anlass TEXT NOT NULL DEFAULT '',
    feier_datum TEXT NOT NULL DEFAULT '',
    quittung_nr TEXT NOT NULL DEFAULT '',
    beleg_datei TEXT,                            -- Foto vom Durchschlag, relativ zu barzahlungen/
    beleg_name TEXT,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP
);
-- seit 1.14: Jahres-Erinnerung für Stammkunden ausgeblendet („Diesmal nicht“ bis zum Jahrestag, „Nicht mehr erinnern“)
CREATE TABLE IF NOT EXISTS kunden_erinnerung (
    kunde TEXT PRIMARY KEY,                      -- Kundenname, klein geschrieben
    ruhe TEXT NOT NULL                           -- 'nie' oder Datum (JJJJ-MM-TT), bis zu dem nicht erinnert wird
);
-- seit 1.20: Unterlagen (Gewerbeanmeldung, Bescheide, Versicherungen …) – Dateien unter unterlagen/
CREATE TABLE IF NOT EXISTS unterlagen (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titel TEXT NOT NULL DEFAULT '',
    bereich TEXT NOT NULL DEFAULT 'sonstiges',   -- gewerbe | finanzamt | versicherung | gema_ksk | vertraege | nachweise | sonstiges
    datum TEXT,                                  -- Datum des Dokuments
    gueltig_bis TEXT,                            -- gültig bis / Frist (optional) – 30 Tage vorher erinnert die App
    frist_erledigt INTEGER NOT NULL DEFAULT 0,   -- 1 = Erinnerung erledigt (bis eine neue Frist eingetragen wird)
    notiz TEXT NOT NULL DEFAULT '',
    datei TEXT,                                  -- relativ zu unterlagen/
    datei_name TEXT,
    groesse INTEGER,
    erstellt TEXT DEFAULT CURRENT_TIMESTAMP,
    geloescht_am TEXT                            -- gesetzt = im Papierkorb
);
-- seit 1.8: Kleinunternehmer und Fahrzeug je Jahr (fehlt ein Jahr: aktuelle Einstellungen)
CREATE TABLE IF NOT EXISTS jahr_einstellungen (
    jahr INTEGER PRIMARY KEY,
    kleinunternehmer INTEGER NOT NULL,
    fahrzeug TEXT NOT NULL
);
-- seit 1.25: Buchungsprotokoll mit Prüfsummenkette (kette.py) – nur anhängen, nie ändern oder löschen
CREATE TABLE IF NOT EXISTS buchungsprotokoll (
    nr INTEGER PRIMARY KEY,
    zeit TEXT NOT NULL,
    tabelle TEXT NOT NULL,
    ref_id INTEGER,
    bezeichnung TEXT,
    aktion TEXT NOT NULL,
    datensatz TEXT,                              -- SHA-256 des Datensatzes (leer = gelöscht)
    vorher TEXT NOT NULL,
    hash TEXT NOT NULL
);
-- seit 1.24: Preiskalkulator – eine Preisliste je Jahr (JSON, siehe preisliste.py)
CREATE TABLE IF NOT EXISTS preislisten (
    jahr INTEGER PRIMARY KEY,
    daten TEXT NOT NULL,
    geaendert TEXT
);
"""

# ---------- Sperre abgeschlossener Jahre (seit 1.8) ----------
# Die Datenbank selbst weist jede Änderung ab, die die EÜR eines abgeschlossenen Jahres verändern würde – egal über
# welchen Weg (Oberfläche, Hintergrundaufgabe, Import). Spalten ohne Einfluss auf Beträge (Notiz, Belegdatei …) bleiben frei.
GESPERRT = "DJOS_GESPERRT"
_ZU = "EXISTS (SELECT 1 FROM jahresabschluss WHERE geoeffnet_am IS NULL AND jahr = {})"
_ZU_AB = "EXISTS (SELECT 1 FROM jahresabschluss WHERE geoeffnet_am IS NULL AND jahr >= {})"
_J = "CAST(substr({}, 1, 4) AS INTEGER)"


def _ausgabe_zu(x):
    jahr = f"CAST(COALESCE({x}.euer_jahr, substr(COALESCE({x}.bezahlt_am, {x}.belegdatum), 1, 4)) AS INTEGER)"
    return f"({x}.status = 'ok' AND {_ZU.format(jahr)})"


def _rechnung_zu(x):
    jahr = (f"CASE WHEN {x}.storno_von IS NOT NULL THEN {_J.format(x + '.datum')}"
            f" WHEN {x}.bezahlt = 1 THEN {_J.format(x + '.bezahlt_am')} END")
    return _ZU.format(jahr)


def _anlage_plan_zu(x):
    return _ZU_AB.format(f"COALESCE({x}.start_jahr, {_J.format(x + '.anschaffung_am')})")


def _geaendert(spalten):
    return "(" + " OR ".join(f"OLD.{s} IS NOT NEW.{s}" for s in spalten) + ")"


def _sperr_trigger():
    """(name, tabelle, ereignis, bedingung) – Bedingung wahr → Änderung abweisen."""
    aus = ("status", "belegdatum", "bezahlt_am", "betrag", "kategorie", "privatanteil", "ust_satz", "euer_jahr")
    rech = ("datum", "positionen_json", "gesamt", "bezahlt", "bezahlt_am", "kleinunternehmer", "ust_satz", "storno_von")
    fahrt = ("datum", "km_einfach", "hin_zurueck", "km_satz")
    plan = ("kosten", "nutzungsdauer", "anschaffung_am", "restwert_start", "start_jahr", "rest_nutzungsdauer")
    abgang = ("abgang_am", "abgang_erloes")
    ein = ("datum", "betrag", "ust_satz")
    abg = lambda x: _ZU_AB.format(_J.format(x + ".abgang_am"))
    return [
        ("ausgaben_neu", "ausgaben", "INSERT", _ausgabe_zu("NEW")),
        ("ausgaben_aendern", "ausgaben", "UPDATE", f"{_geaendert(aus)} AND ({_ausgabe_zu('OLD')} OR {_ausgabe_zu('NEW')})"),
        ("ausgaben_loeschen", "ausgaben", "DELETE", _ausgabe_zu("OLD")),
        ("rechnungen_neu", "rechnungen", "INSERT", _rechnung_zu("NEW")),
        ("rechnungen_aendern", "rechnungen", "UPDATE", f"{_geaendert(rech)} AND ({_rechnung_zu('OLD')} OR {_rechnung_zu('NEW')})"),
        ("rechnungen_loeschen", "rechnungen", "DELETE", _rechnung_zu("OLD")),
        ("fahrten_neu", "fahrten", "INSERT", _ZU.format(_J.format("NEW.datum"))),
        ("fahrten_aendern", "fahrten", "UPDATE",
         f"{_geaendert(fahrt)} AND ({_ZU.format(_J.format('OLD.datum'))} OR {_ZU.format(_J.format('NEW.datum'))})"),
        ("fahrten_loeschen", "fahrten", "DELETE", _ZU.format(_J.format("OLD.datum"))),
        ("anlagen_neu", "anlagen", "INSERT", f"({_anlage_plan_zu('NEW')} OR {abg('NEW')})"),
        ("anlagen_plan", "anlagen", "UPDATE", f"{_geaendert(plan)} AND ({_anlage_plan_zu('OLD')} OR {_anlage_plan_zu('NEW')})"),
        ("anlagen_abgang", "anlagen", "UPDATE", f"{_geaendert(abgang)} AND ({abg('OLD')} OR {abg('NEW')})"),
        ("anlagen_loeschen", "anlagen", "DELETE", f"({_anlage_plan_zu('OLD')} OR {abg('OLD')})"),
        ("einnahmen_neu", "einnahmen_sonstige", "INSERT", _ZU.format(_J.format("NEW.datum"))),
        ("einnahmen_aendern", "einnahmen_sonstige", "UPDATE",
         f"{_geaendert(ein)} AND ({_ZU.format(_J.format('OLD.datum'))} OR {_ZU.format(_J.format('NEW.datum'))})"),
        ("einnahmen_loeschen", "einnahmen_sonstige", "DELETE", _ZU.format(_J.format("OLD.datum"))),
        ("teilzahlung_neu", "teilzahlungen", "INSERT", _ZU.format(_J.format("NEW.datum"))),
        ("teilzahlung_aendern", "teilzahlungen", "UPDATE", f"({_ZU.format(_J.format('OLD.datum'))} OR {_ZU.format(_J.format('NEW.datum'))})"),
        ("teilzahlung_loeschen", "teilzahlungen", "DELETE", _ZU.format(_J.format("OLD.datum"))),
        ("jahre_neu", "jahr_einstellungen", "INSERT", _ZU.format("NEW.jahr")),
        ("jahre_aendern", "jahr_einstellungen", "UPDATE", f"({_ZU.format('OLD.jahr')} OR {_ZU.format('NEW.jahr')})"),
        ("jahre_loeschen", "jahr_einstellungen", "DELETE", _ZU.format("OLD.jahr")),
    ]


def _trigger_anlegen(con):
    """Bei jedem Start neu – so passen die Trigger auch nach dem Einspielen einer älteren Sicherung."""
    for name, tabelle, ereignis, bedingung in _sperr_trigger():
        con.execute(f"DROP TRIGGER IF EXISTS sperre_{name}")
        con.execute(f"CREATE TRIGGER sperre_{name} BEFORE {ereignis} ON {tabelle} WHEN {bedingung}"
                    f" BEGIN SELECT RAISE(ABORT, '{GESPERRT}'); END")


# seit 1.23: diese Spalten einer Ausgabe landen im Änderungsverlauf (nicht: Texterkennung, Suchtext, erkannte Werte)
AUSGABE_VERLAUF = ("status", "belegdatum", "bezahlt_am", "lieferant", "beschreibung", "kategorie", "betrag", "ust_satz",
                   "privatanteil", "beleg_datei", "beleg_name", "notiz", "rechnung_id", "waehrung", "betrag_original", "kurs",
                   "euer_jahr", "beleg_erwartet", "garantie_bis", "bewirtung_anlass", "bewirtung_personen", "geschenk_empfaenger")


def _verlauf_trigger(con):
    """Bei jedem Start neu (wie die Sperr-Trigger) – passt so auch zu später dazugekommenen Spalten."""
    def obj(x):
        return "json_object(" + ", ".join(f"'{s}', {x}.{s}" for s in AUSGABE_VERLAUF) + ")"
    for name in ("ausgabe_verlauf_neu", "ausgabe_verlauf_aendern", "ausgabe_verlauf_weg"):
        con.execute(f"DROP TRIGGER IF EXISTS {name}")
    con.execute(f"CREATE TRIGGER ausgabe_verlauf_neu AFTER INSERT ON ausgaben BEGIN"
                f" INSERT INTO ausgabe_verlauf (ausgabe_id, art, neu_json) VALUES (NEW.id, 'angelegt', {obj('NEW')}); END")
    anders = " OR ".join(f"OLD.{s} IS NOT NEW.{s}" for s in AUSGABE_VERLAUF)
    con.execute(f"CREATE TRIGGER ausgabe_verlauf_aendern AFTER UPDATE ON ausgaben WHEN {anders} BEGIN"
                f" INSERT INTO ausgabe_verlauf (ausgabe_id, art, alt_json, neu_json) VALUES (NEW.id, 'geaendert', {obj('OLD')}, {obj('NEW')});"
                f" END")
    con.execute(f"CREATE TRIGGER ausgabe_verlauf_weg AFTER DELETE ON ausgaben BEGIN"
                f" INSERT INTO ausgabe_verlauf (ausgabe_id, art, alt_json) VALUES (OLD.id, 'geloescht', {obj('OLD')}); END")


PROTOKOLL_FEST = "DJOS_PROTOKOLL"


def _protokoll_trigger(con):
    """Seit 1.25: Einträge im Buchungsprotokoll lassen sich weder ändern noch löschen."""
    for art in ("UPDATE", "DELETE"):
        con.execute(f"DROP TRIGGER IF EXISTS protokoll_fest_{art.lower()}")
        con.execute(f"CREATE TRIGGER protokoll_fest_{art.lower()} BEFORE {art} ON buchungsprotokoll"
                    f" BEGIN SELECT RAISE(ABORT, '{PROTOKOLL_FEST}'); END")


def ist_gesperrt_fehler(e):
    return isinstance(e, sqlite3.IntegrityError) and GESPERRT in str(e)


def abgeschlossene_jahre():
    with connect() as con:
        return {r[0] for r in con.execute("SELECT DISTINCT jahr FROM jahresabschluss WHERE geoeffnet_am IS NULL")}

# seit 1.21: Frist zählt ab der Veranstaltung (formate.faellig) – bestehende Installationen bekommen sie einmal dazu
NACH_DER_FEIER = ("7 Tage nach der Feier",
                  "Bitte den Betrag bis spätestens 7 Tage nach der Veranstaltung auf das unten genannte Konto überweisen.")
DEFAULT_ZAHLUNGSBEDINGUNGEN = [
    ("Überweisung 8 Tage", "Bitte den Betrag innerhalb der nächsten 8 Tage auf das unten genannte Konto überweisen."),
    ("Überweisung 14 Tage", "Bitte den Betrag innerhalb der nächsten 14 Tage auf das unten genannte Konto überweisen."),
    NACH_DER_FEIER,
    ("Bar erhalten", "Den Rechnungsbetrag habe ich dankend in bar erhalten."),
    ("Bereits bezahlt", "Der Rechnungsbetrag wurde bereits vollständig beglichen."),
]

def anlass_text(anlass):
    """Standard-Textvorlage für einen Anlass (Tabelle textbausteine: titel = Anlass, text = Vorlage)."""
    return f"DJ – Tätigkeit {anlass} – {{von}} Uhr bis {{bis}} Uhr"


# Anlass → Textvorlage
DEFAULT_ANLAESSE = {
    "Hochzeit": anlass_text("Hochzeit"),
    "Geburtstag": anlass_text("Geburtstagsfeier"),
    "Firmenfeier": anlass_text("Firmenfeier"),
}

# Frühere Standard-Textbausteine (bis 0.2.1) → werden, falls unverändert, zu Anlässen umbenannt
LEGACY_TEXTBAUSTEINE = {
    ("DJ Hochzeit",
     "DJ – Tätigkeit Hochzeit (750€ für 6 Stunden, jede weitere Stunde 70€) – {von} Uhr bis {bis} Uhr"): "Hochzeit",
    ("DJ Geburtstag", "DJ – Tätigkeit Geburtstagsfeier – {von} Uhr bis {bis} Uhr"): "Geburtstag",
}


# seit 1.25: nach jedem Schreiben das Buchungsprotokoll anstoßen (kette.py setzt NACH_SCHREIBEN)
NACH_SCHREIBEN = None
_lokal = threading.local()


def ohne_protokoll(an):
    """Für kette.py: die eigenen Schreibvorgänge des Protokolls nicht wieder melden."""
    _lokal.ohne = an


class _Verbindung(sqlite3.Connection):
    def _melden(self):
        if self.total_changes and NACH_SCHREIBEN and not getattr(_lokal, "ohne", False):
            NACH_SCHREIBEN()

    def commit(self):
        super().commit()
        self._melden()

    def __exit__(self, art, wert, tb):
        r = super().__exit__(art, wert, tb)
        if art is None:
            self._melden()
        return r


def connect():
    os.makedirs(DATA_DIR, exist_ok=True)
    # 30 s statt 5 s warten, wenn gerade geschrieben wird – auf langsamen Geräten (Raspberry Pi, Texterkennung
    # im Hintergrund) dauert ein Schreibvorgang mal länger; sonst bricht eine Abfrage mit „database is locked“ ab
    con = sqlite3.connect(DB_PATH, timeout=30, factory=_Verbindung)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init():
    with connect() as con:
        neu = not con.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'rechnungen'").fetchone()
        con.executescript(SCHEMA)
        if neu:   # seit 1.12: nur bei einer neuen Installation einmal den Rundgang anbieten
            con.execute("INSERT OR IGNORE INTO einstellungen (schluessel, wert) VALUES ('_rundgang_anbieten', 'true')")
            # seit 1.19.12: Einrichtungs-Assistent beim ersten Öffnen (vor dem Rundgang)
            con.execute("INSERT OR IGNORE INTO einstellungen (schluessel, wert) VALUES ('_einrichtung_anbieten', 'true')")
            # seit 1.22: neue Installation – „Was ist neu?“ erst nach dem nächsten Update zeigen
            con.execute("INSERT OR IGNORE INTO einstellungen (schluessel, wert) VALUES ('_neu_gesehen', '\"*\"')")
        if con.execute("SELECT COUNT(*) FROM zahlungsbedingungen").fetchone()[0] == 0:
            con.executemany(
                "INSERT INTO zahlungsbedingungen (titel, text, sortierung) VALUES (?, ?, ?)",
                [(t, x, i) for i, (t, x) in enumerate(DEFAULT_ZAHLUNGSBEDINGUNGEN)],
            )
        elif not con.execute("SELECT 1 FROM einstellungen WHERE schluessel = '_zb_nach_feier'").fetchone():
            # Update auf 1.21: einmal dazulegen (nicht wieder, wenn sie später gelöscht wird)
            if not con.execute("SELECT 1 FROM zahlungsbedingungen WHERE text = ?", (NACH_DER_FEIER[1],)).fetchone():
                sort = con.execute("SELECT COALESCE(MAX(sortierung), 0) + 1 FROM zahlungsbedingungen").fetchone()[0]
                con.execute("INSERT INTO zahlungsbedingungen (titel, text, sortierung) VALUES (?, ?, ?)", (*NACH_DER_FEIER, sort))
        con.execute("INSERT OR IGNORE INTO einstellungen (schluessel, wert) VALUES ('_zb_nach_feier', 'true')")
        if con.execute("SELECT COUNT(*) FROM textbausteine").fetchone()[0] == 0:
            con.executemany("INSERT INTO textbausteine (titel, text) VALUES (?, ?)",
                            list(DEFAULT_ANLAESSE.items()))
        spalten = {r["name"] for r in con.execute("PRAGMA table_info(rechnungen)")}
        if "paperless_am" not in spalten:   # seit 0.6.0: Zeitpunkt der Übertragung an Paperless
            con.execute("ALTER TABLE rechnungen ADD COLUMN paperless_am TEXT")
        # seit 0.12.0: Festschreiben, Storno, Bezahlt-Datum
        if "festgeschrieben" not in spalten:
            con.execute("ALTER TABLE rechnungen ADD COLUMN festgeschrieben INTEGER DEFAULT 0")
            # Bestehende bezahlte bzw. an Paperless übertragene Rechnungen gelten als festgeschrieben
            con.execute("UPDATE rechnungen SET festgeschrieben = 1 WHERE bezahlt = 1 OR paperless_am IS NOT NULL")
        for spalte, typ in (("storno_von", "INTEGER"), ("storniert_durch", "INTEGER"), ("bezahlt_am", "TEXT")):
            if spalte not in spalten:
                con.execute(f"ALTER TABLE rechnungen ADD COLUMN {spalte} {typ}")
        if "paperless_am" not in {r["name"] for r in con.execute("PRAGMA table_info(angebote)")}:
            con.execute("ALTER TABLE angebote ADD COLUMN paperless_am TEXT")   # seit 0.8.4
        for tabelle in ("rechnungen", "angebote"):   # seit 1.19.7: Original-PDF beim Import
            if "original_sha" not in {r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")}:
                con.execute(f"ALTER TABLE {tabelle} ADD COLUMN original_sha TEXT")
        if "gelesen_json" not in {r["name"] for r in con.execute("PRAGMA table_info(originale)")}:
            con.execute("ALTER TABLE originale ADD COLUMN gelesen_json TEXT")   # seit 1.19.9: Datum usw. aus dem Original
        # seit 1.1: Veranstaltungsort (Rechnung/Angebot) und „Fahrt erfassen“ (Rechnung)
        # seit 1.11: Anzahlungs-/Schlussrechnung, Herkunft aus einem Angebot, Nachfrage zum Angebot
        for tabelle, felder in (("rechnungen", (("veranstaltungsort_json", "TEXT"), ("fahrt_erfassen", "INTEGER DEFAULT 1"),
                                                ("rechnungsart", "TEXT DEFAULT 'normal'"), ("angebot_id", "INTEGER"),
                                                ("vertrag_id", "INTEGER"),     # seit 1.14: Rechnung aus einem Vertrag
                                                ("erechnung", "INTEGER DEFAULT 0"))),   # seit 1.15: ZUGFeRD eingebettet
                                ("angebote", (("veranstaltungsort_json", "TEXT"), ("nachgefragt_am", "TEXT"), ("nachgefragt_wie", "TEXT")))):
            vorhanden = {r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")}
            for spalte, typ in felder:
                if spalte not in vorhanden:
                    con.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {typ}")
        # seit 0.18.0: Steuer je Beleg festhalten (NULL = älterer Beleg → wie bisher nach aktueller Einstellung, ohne USt.)
        for tabelle in ("rechnungen", "angebote"):
            vorhanden = {r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")}
            for spalte, typ in (("kleinunternehmer", "INTEGER"), ("ust_satz", "REAL")):
                if spalte not in vorhanden:
                    con.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {typ}")
        # seit 1.5: Texterkennung für Fotos und Scans (ocr: wartet | laeuft | fertig | fehler | nicht_verfuegbar)
        vorhanden = {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}
        if "ocr_versuche" not in vorhanden:
            con.execute("ALTER TABLE ausgaben ADD COLUMN ocr_versuche INTEGER DEFAULT 0")
        if "ocr" not in vorhanden:
            con.execute("ALTER TABLE ausgaben ADD COLUMN ocr TEXT")
            # einmalig: vorhandene, noch ungeprüfte Fotos und Scans ohne Betrag nachträglich lesen
            con.execute("UPDATE ausgaben SET ocr = 'wartet' WHERE status = 'neu' AND betrag IS NULL AND beleg_datei IS NOT NULL"
                        " AND (beleg_typ = 'bild' OR (beleg_typ = 'pdf' AND erkannt_json LIKE '%PDF ohne Text%'))")
        # seit 1.6: Papierkorb (status 'papierkorb'; status_vorher = 'neu' | 'ok' fürs Wiederherstellen)
        vorhanden = {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}
        for spalte in ("status_vorher", "geloescht_am"):
            if spalte not in vorhanden:
                con.execute(f"ALTER TABLE ausgaben ADD COLUMN {spalte} TEXT")
        # seit 1.7.2: Absender beim Festschreiben festhalten (NULL = nicht festgeschrieben → aktuelle Einstellungen)
        for tabelle in ("rechnungen", "mahnungen"):
            if "absender_json" not in {r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")}:
                con.execute(f"ALTER TABLE {tabelle} ADD COLUMN absender_json TEXT")
        # seit 1.18: Ausgaben in Fremdwährung – Originalbetrag, Währung, verwendeter Kurs
        for spalte, typ in (("waehrung", "TEXT"), ("betrag_original", "REAL"), ("kurs", "REAL"), ("kurs_datum", "TEXT"),
                            ("teil_von", "INTEGER")):   # teil_von: aufgeteilter Beleg (seit 1.18)
            if spalte not in {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}:
                con.execute(f"ALTER TABLE ausgaben ADD COLUMN {spalte} {typ}")
        # seit 1.17: Sprache des Belegs (de/en), Verzugszinsen in Mahnungen, Papierkorb für Angebote und Verträge
        for tabelle, spalte, typ in (("rechnungen", "sprache", "TEXT DEFAULT 'de'"), ("angebote", "sprache", "TEXT DEFAULT 'de'"),
                                     ("mahnungen", "zinsen", "REAL DEFAULT 0"), ("mahnungen", "pauschale", "REAL DEFAULT 0"),
                                     ("mahnungen", "zins_json", "TEXT"),
                                     ("angebote", "geloescht_am", "TEXT"), ("vertraege", "geloescht_am", "TEXT")):
            if spalte not in {r["name"] for r in con.execute(f"PRAGMA table_info({tabelle})")}:
                con.execute(f"ALTER TABLE {tabelle} ADD COLUMN {spalte} {typ}")
        # seit 1.8: Jahr der EÜR abweichend vom Bezahlt-Datum (10-Tage-Regel für regelmäßige Zahlungen um Silvester)
        if "euer_jahr" not in {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}:
            con.execute("ALTER TABLE ausgaben ADD COLUMN euer_jahr TEXT")
        # seit 1.15: Notizen zum Kunden (bewusst nicht in TABLES – Rechnungen speichern den Kunden mit, ohne Notiz)
        if "notiz" not in {r["name"] for r in con.execute("PRAGMA table_info(kunden)")}:
            con.execute("ALTER TABLE kunden ADD COLUMN notiz TEXT DEFAULT ''")
        if "telefon" not in {r["name"] for r in con.execute("PRAGMA table_info(kunden)")}:   # seit 1.17
            con.execute("ALTER TABLE kunden ADD COLUMN telefon TEXT DEFAULT ''")
        if "leitweg_id" not in {r["name"] for r in con.execute("PRAGMA table_info(kunden)")}:   # seit 1.27: XRechnung an Behörden
            con.execute("ALTER TABLE kunden ADD COLUMN leitweg_id TEXT DEFAULT ''")
        if "weitere_namen" not in {r["name"] for r in con.execute("PRAGMA table_info(kunden)")}:   # seit 1.16
            con.execute("ALTER TABLE kunden ADD COLUMN weitere_namen TEXT DEFAULT '[]'")
        # seit 1.21: für „Alte Kundendaten löschen“ (aufbewahrung.py) – angelegt bzw. letzter Auftrag vor dem Aufräumen
        for spalte in ("angelegt_am", "letzter_auftrag_am"):
            if spalte not in {r["name"] for r in con.execute("PRAGMA table_info(kunden)")}:
                con.execute(f"ALTER TABLE kunden ADD COLUMN {spalte} TEXT")
        # seit 1.9: Ausgabe aus einem Abo
        if "abo_id" not in {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}:
            con.execute("ALTER TABLE ausgaben ADD COLUMN abo_id INTEGER")
        # seit 1.19: Ausgabe ohne Beleg, deren Beleg noch kommt (erinnern) – Abo-Abbuchungen ohne Beleg von Anfang an
        if "beleg_erwartet" not in {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}:
            con.execute("ALTER TABLE ausgaben ADD COLUMN beleg_erwartet INTEGER DEFAULT 0")
            con.execute("UPDATE ausgaben SET beleg_erwartet = 1 WHERE abo_id IS NOT NULL AND beleg_datei IS NULL AND status = 'ok'")
        # seit 1.19: Text des Belegs für die Suche (NULL = noch nicht gelesen), Garantie bis
        for spalte in ("beleg_text", "garantie_bis"):
            if spalte not in {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}:
                con.execute(f"ALTER TABLE ausgaben ADD COLUMN {spalte} TEXT")
        # seit 1.19: Kündigungsfrist von Abos (Laufzeit in Monaten, Frist, „behalten“ bis zur Verlängerung am …)
        for spalte, typ in (("laufzeit_monate", "INTEGER"), ("frist_anzahl", "INTEGER"), ("frist_einheit", "TEXT"), ("behalten_bis", "TEXT")):
            if spalte not in {r["name"] for r in con.execute("PRAGMA table_info(abos)")}:
                con.execute(f"ALTER TABLE abos ADD COLUMN {spalte} {typ}")
        # seit 1.23: Bewirtung (Anlass, bewirtete Personen) und Geschenke (Empfänger)
        for spalte in ("bewirtung_anlass", "bewirtung_personen", "geschenk_empfaenger"):
            if spalte not in {r["name"] for r in con.execute("PRAGMA table_info(ausgaben)")}:
                con.execute(f"ALTER TABLE ausgaben ADD COLUMN {spalte} TEXT")
        # seit 1.29: Zeitaufwand je Rechnungsposten (Kofferjob braucht weniger Aufbau als Hochzeit) – NULL = Einstellungen
        for spalte in ("aufwand_vorbereitung", "aufwand_aufbau", "aufwand_abbau"):
            if spalte not in {r["name"] for r in con.execute("PRAGMA table_info(textbausteine)")}:
                con.execute(f"ALTER TABLE textbausteine ADD COLUMN {spalte} REAL")
        _trigger_anlegen(con)
        _verlauf_trigger(con)
        _protokoll_trigger(con)
        for (titel, text), anlass in LEGACY_TEXTBAUSTEINE.items():
            con.execute("UPDATE textbausteine SET titel = ?, text = ?, preis = NULL, grundpreis = NULL,"
                        " grundstunden = NULL, stundensatz = NULL WHERE titel = ? AND text = ?",
                        (anlass, DEFAULT_ANLAESSE[anlass], titel, text))


def rows(cur):
    return [dict(r) for r in cur.fetchall()]


# ---------- Generisches CRUD für einfache Tabellen ----------

TABLES = {
    "kunden": ["name", "zusatz", "strasse", "plz", "ort", "email", "telefon", "leitweg_id"],   # telefon seit 1.17, leitweg_id seit 1.27
    "textbausteine": ["titel", "text", "preis", "grundpreis", "grundstunden", "stundensatz",
                      "aufwand_vorbereitung", "aufwand_aufbau", "aufwand_abbau"],   # aufwand_* seit 1.29
    "zahlungsbedingungen": ["titel", "text", "sortierung"],
}   # die Tabelle „aufgaben“ (Startseite bis 0.5) bleibt in alten Datenbanken stehen, hat aber seit 1.30 keine Schnittstelle mehr
ORDER = {
    "kunden": "name COLLATE NOCASE",
    "textbausteine": "titel COLLATE NOCASE",
    "zahlungsbedingungen": "sortierung, id",
}


def list_items(table, q=None):
    with connect() as con:
        if table == "kunden" and q:
            like = f"%{q}%"
            return rows(con.execute(
                "SELECT * FROM kunden WHERE name LIKE ? OR ort LIKE ? OR strasse LIKE ?"
                f" ORDER BY {ORDER[table]} LIMIT 10", (like, like, like)))
        return rows(con.execute(f"SELECT * FROM {table} ORDER BY {ORDER[table]}"))


def save_item(table, data, item_id=None):
    cols = TABLES[table]
    values = [data.get(c) for c in cols]
    with connect() as con:
        if item_id:
            con.execute(
                f"UPDATE {table} SET {', '.join(c + ' = ?' for c in cols)} WHERE id = ?",
                values + [item_id])
            return item_id
        cur = con.execute(
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
            values)
        return cur.lastrowid


def delete_item(table, item_id):
    with connect() as con:
        con.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))


# ---------- Rechnungen ----------

def _invoice_from_row(r):
    d = dict(r)
    d["kunde"] = json.loads(d.pop("kunde_json"))
    d["positionen"] = json.loads(d.pop("positionen_json"))
    d["bezahlt"] = bool(d["bezahlt"])
    d["festgeschrieben"] = bool(d.get("festgeschrieben"))
    fest = _absender_lesen(d.pop("absender_json", None))
    d["absender"] = fest if d["festgeschrieben"] else None      # ein Entwurf folgt immer den Einstellungen
    d["veranstaltungsort"] = json.loads(d.pop("veranstaltungsort_json", None) or "null")
    d["fahrt_erfassen"] = d.get("fahrt_erfassen", 1) != 0
    return d


def _absender_lesen(text):
    try:
        d = json.loads(text or "null")
    except ValueError:              # kann aus einer fremden Sicherung stammen
        return None
    return {k: v for k, v in d.items() if isinstance(v, (str, bool))} if isinstance(d, dict) else None


def _absender_text(absender):
    return json.dumps(absender) if absender else None


def _mahnung_aus_zeile(r):
    d = dict(r)
    d["absender"] = _absender_lesen(d.pop("absender_json", None))
    try:
        d["zins"] = json.loads(d.pop("zins_json", None) or "null")
    except ValueError:
        d["zins"] = None
    return d


def _ergaenzen(con, rechnungen):
    """Mahnungen und Storno-Bezug (Nummer/Datum der stornierten Rechnung) anhängen."""
    if not rechnungen:
        return rechnungen
    mahnungen = {}
    for m in con.execute("SELECT * FROM mahnungen ORDER BY stufe"):
        mahnungen.setdefault(m["rechnung_id"], []).append(_mahnung_aus_zeile(m))
    kopf = {r["id"]: {"nummer": r["nummer"], "datum": r["datum"]}
            for r in con.execute("SELECT id, nummer, datum FROM rechnungen")}
    versand = _versand(con, "rechnung", "mahnung")
    tz = {}
    for z in con.execute("SELECT * FROM teilzahlungen ORDER BY datum, id"):
        tz.setdefault(z["rechnung_id"], []).append(dict(z))
    for inv in rechnungen:
        inv["teilzahlungen"] = tz.get(inv["id"], [])
        gezahlt = round(sum(z["betrag"] for z in inv["teilzahlungen"]), 2)
        inv["gezahlt"] = round(float(inv["gesamt"]), 2) if inv.get("bezahlt") else gezahlt
        inv["offen_betrag"] = 0.0 if inv.get("bezahlt") or inv.get("storno_von") else round(float(inv["gesamt"]) - gezahlt, 2)
        inv["mahnungen"] = mahnungen.get(inv["id"], [])
        inv["versand"] = versand.get(inv["id"], [])
        inv["storno_zu"] = kopf.get(inv["storno_von"]) if inv.get("storno_von") else None
        inv["storniert_durch_nummer"] = kopf.get(inv["storniert_durch"], {}).get("nummer") \
            if inv.get("storniert_durch") else None
    return rechnungen


def list_invoices():
    with connect() as con:
        return _ergaenzen(con, [_invoice_from_row(r) for r in con.execute(
            "SELECT * FROM rechnungen ORDER BY datum DESC, nummer DESC")])


def get_invoice(inv_id):
    with connect() as con:
        r = con.execute("SELECT * FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
        return _ergaenzen(con, [_invoice_from_row(r)])[0] if r else None


def next_number(start=1, table="rechnungen", praefix="", mit_jahr=False, jaehrlich=False, jahr=None):
    """Nächste Nummer. Ohne Format: höchste Nummer + 1 (mindestens `start`), dreistellig mit führenden Nullen.
    Seit 1.17 mit Format: Präfix (z. B. „RE-“), Jahr („2026-“) und auf Wunsch jedes Jahr wieder ab 1 – dann zählen nur
    Nummern dieses Jahres, sonst läuft die Zählung über alle Nummern weiter (auch nach einem Formatwechsel)."""
    import re
    from datetime import date as _date
    jahr = str(jahr or _date.today().year)
    with connect() as con:
        nums = [r[0] for r in con.execute(f"SELECT nummer FROM {table}")]
    if jaehrlich:
        muster = re.compile(rf"^{re.escape(praefix)}{jahr}-(\d+)$")
        treffer = [m.group(1) for n in nums if (m := muster.match(n or ""))]
        highest, start = max((int(x) for x in treffer), default=0), 1
    else:
        treffer = [m.group(1) for n in nums if (m := re.search(r"(\d+)$", n or ""))]
        highest = max((int(x) for x in treffer if len(x) <= 6), default=0)
    width = max([3] + [len(x) for x in treffer if len(x) <= 6])
    zahl = str(max(highest + 1, int(start or 1))).zfill(width)
    return f"{praefix}{jahr + '-' if mit_jahr or jaehrlich else ''}{zahl}"


def number_taken(nummer, exclude_id=None, table="rechnungen"):
    with connect() as con:
        r = con.execute(f"SELECT id FROM {table} WHERE nummer = ? AND id IS NOT ?",
                        (nummer, exclude_id)).fetchone()
        return r is not None


def upsert_customer(kunde):
    """Kunde speichern: vorhandene ID aktualisieren, sonst per Name+Ort suchen oder neu anlegen."""
    data = {c: (kunde.get(c) or "").strip() for c in TABLES["kunden"]}
    kid = kunde.get("id")
    with connect() as con:
        if not kid:
            r = con.execute(
                "SELECT id FROM kunden WHERE name = ? COLLATE NOCASE AND ort = ? COLLATE NOCASE",
                (data["name"], data["ort"])).fetchone()
            kid = r["id"] if r else None
        alt = con.execute("SELECT * FROM kunden WHERE id = ?", (kid,)).fetchone() if kid else None
    if alt:   # Der Editor kennt E-Mail und Telefon nicht – gespeicherte Werte bleiben (bis 1.16 wurden sie geleert)
        for c in ("email", "telefon", "leitweg_id"):   # Leitweg-ID (1.27): Angebote und Importe kennen sie nicht
            if not data[c]:
                data[c] = alt[c] or ""
    return save_item("kunden", data, kid)


# ---------- Änderungsverlauf (seit 1.21) ----------

MAHN_NAME = {1: "Zahlungserinnerung", 2: "1. Mahnung", 3: "2. Mahnung"}
_SPRACHE = {"de": "Deutsch", "en": "Englisch"}


def _log(con, inv_id, art, text, details=None, bezug=None):
    con.execute("INSERT INTO rechnung_verlauf (rechnung_id, art, text, details_json, bezug) VALUES (?, ?, ?, ?, ?)",
                (inv_id, art, text, json.dumps(details) if details else None, bezug))


def verlauf_eintragen(inv_id, art, text, details=None):
    """Für Änderungen außerhalb dieses Moduls (z. B. Zahlungsdatum in den Finanzen)."""
    with connect() as con:
        _log(con, inv_id, art, text, details)


def _war_fest(con, inv_id):
    r = con.execute("SELECT festgeschrieben FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
    return bool(r and r[0])


def _fest_log(con, inv_id, vorher):
    if not vorher and _war_fest(con, inv_id):
        _log(con, inv_id, "festgeschrieben", "Festgeschrieben – Änderungen nur noch per Storno")


def _kurz(text, n=40):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 1] + "…"


def _aenderungen(alt, neu):
    """Was hat sich beim Speichern geändert? → Liste lesbarer Zeilen („Preis 900,00 € → 950,00 €“)."""
    z = []
    if alt["nummer"] != neu["nummer"]:
        z.append(f"Nummer {alt['nummer']} → {neu['nummer']}")
    if alt["datum"] != neu["datum"]:
        z.append(f"Rechnungsdatum {formate.datum(alt['datum'])} → {formate.datum(neu['datum'])}")
    ka, kn = alt.get("kunde") or {}, neu.get("kunde") or {}
    if (ka.get("name") or "") != (kn.get("name") or ""):
        z.append(f"Kunde „{_kurz(ka.get('name'))}“ → „{_kurz(kn.get('name'))}“")
    elif any((ka.get(k) or "") != (kn.get(k) or "") for k in set(ka) | set(kn)):
        z.append("Anschrift des Kunden geändert")
    pa, pn = alt.get("positionen") or [], neu.get("positionen") or []
    for i in range(max(len(pa), len(pn))):
        a, n = (pa[i] if i < len(pa) else None), (pn[i] if i < len(pn) else None)
        if a is None:
            z.append(f"Position „{_kurz(n.get('beschreibung'))}“ ({formate.euro(n.get('preis'))}) hinzugefügt")
        elif n is None:
            z.append(f"Position „{_kurz(a.get('beschreibung'))}“ ({formate.euro(a.get('preis'))}) entfernt")
        else:
            name = _kurz(n.get("beschreibung"))
            if (a.get("beschreibung") or "") != (n.get("beschreibung") or ""):
                z.append(f"Text „{_kurz(a.get('beschreibung'))}“ → „{name}“")
            if round(float(a.get("preis") or 0), 2) != round(float(n.get("preis") or 0), 2):
                z.append(f"„{name}“: Preis {formate.euro(a.get('preis'))} → {formate.euro(n.get('preis'))}")
            if (a.get("lieferdatum") or "") != (n.get("lieferdatum") or ""):
                z.append(f"„{name}“: Leistungsdatum {formate.datum(a.get('lieferdatum')) or '–'} → "
                         f"{formate.datum(n.get('lieferdatum')) or '–'}")
    if round(float(alt.get("gesamt") or 0), 2) != round(float(neu.get("gesamt") or 0), 2):
        z.append(f"Gesamt {formate.euro(alt.get('gesamt'))} → {formate.euro(neu.get('gesamt'))}")
    if (alt.get("zahlungsbedingung") or "") != (neu.get("zahlungsbedingung") or ""):
        z.append("Zahlungsbedingung geändert")
    if (alt.get("sprache") or "de") != ("en" if neu.get("sprache") == "en" else "de"):
        z.append(f"Sprache {_SPRACHE.get(alt.get('sprache') or 'de')} → {_SPRACHE['en' if neu.get('sprache') == 'en' else 'de']}")
    if (alt.get("veranstaltungsort") or None) != (neu.get("veranstaltungsort") or None):
        z.append("Veranstaltungsort geändert")
    if _ku(alt.get("kleinunternehmer")) != _ku(neu.get("kleinunternehmer")) or alt.get("ust_satz") != neu.get("ust_satz"):
        z.append("Umsatzsteuer-Angabe geändert")
    if bool(alt.get("erechnung")) != bool(neu.get("erechnung")):
        z.append("E-Rechnung " + ("eingeschaltet" if neu.get("erechnung") else "ausgeschaltet"))
    return z


def _ortszeit(utc):
    """CURRENT_TIMESTAMP (UTC) → Ortszeit wie bei datetime('now', 'localtime')."""
    try:
        return datetime.strptime(str(utc)[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone() \
            .strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return str(utc or "")[:10]


def get_verlauf(inv_id):
    """Verlauf einer Rechnung (älteste zuerst). Für Rechnungen von vor 1.21 ergänzt die App, was sie aus den
    gespeicherten Daten weiß (Anlegen, Versand, Mahnungen, Zahlungen, Paperless, Storno) – „nachtraeglich“: True."""
    with connect() as con:
        r = con.execute("SELECT * FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
        if not r:
            return None
        inv = _invoice_from_row(r)
        liste = []
        for e in con.execute("SELECT * FROM rechnung_verlauf WHERE rechnung_id = ? ORDER BY id", (inv_id,)):
            try:
                details = json.loads(e["details_json"] or "null")
            except ValueError:
                details = None
            liste.append({"zeitpunkt": e["zeitpunkt"] or "", "art": e["art"], "text": e["text"], "bezug": e["bezug"],
                          "details": [str(x) for x in details] if isinstance(details, list) else [], "nachtraeglich": False})
        da = {e["bezug"] for e in liste if e["bezug"]}
        arten = {e["art"] for e in liste}
        nach = []

        def dazu(zeitpunkt, art, text):
            nach.append({"zeitpunkt": zeitpunkt or "", "art": art, "text": text, "details": [], "nachtraeglich": True})
        nummern = {x["id"]: x["nummer"] for x in con.execute("SELECT id, nummer FROM rechnungen")}
        if "angelegt" not in da:
            dazu(_ortszeit(inv.get("erstellt")), "angelegt", f"Stornorechnung zu Nr. {nummern.get(inv['storno_von'], '?')} angelegt"
                 if inv.get("storno_von") else "Rechnung angelegt")
        mahnungen = {}
        for m in con.execute("SELECT * FROM mahnungen WHERE rechnung_id = ? ORDER BY id", (inv_id,)):
            mahnungen[m["id"]] = m["stufe"]
            if f"mahnung:{m['id']}" not in da:
                dazu(_ortszeit(m["erstellt"]), "mahnung", f"{MAHN_NAME.get(m['stufe'], 'Mahnung')} erstellt (Frist bis {formate.datum(m['frist'])})")
        for v in con.execute("SELECT * FROM versand WHERE beleg_id = ? AND art IN ('rechnung', 'mahnung') ORDER BY id", (inv_id,)):
            if f"versand:{v['id']}" not in da:
                dazu(v["zeitpunkt"], "versand", _versand_text(v["an"], MAHN_NAME.get(mahnungen.get(v["mahnung_id"])) if v["mahnung_id"] else None))
        for t in con.execute("SELECT * FROM teilzahlungen WHERE rechnung_id = ? ORDER BY id", (inv_id,)):
            if f"teilzahlung:{t['id']}" not in da:
                dazu(_ortszeit(t["erstellt"]), "zahlung", f"Zahlung {formate.euro(t['betrag'])} vom {formate.datum(t['datum'])} eingetragen")
        if inv.get("bezahlt") and not arten & {"bezahlt", "offen"}:
            dazu(inv.get("bezahlt_am") or "", "bezahlt", "Bezahlt" + (f" am {formate.datum(inv['bezahlt_am'])}" if inv.get("bezahlt_am") else ""))
        if inv.get("paperless_am") and "paperless" not in arten:
            dazu(str(inv["paperless_am"]).replace("T", " "), "paperless", "An Paperless übertragen")
        if inv.get("storniert_durch") and "storno" not in arten:
            s = con.execute("SELECT nummer, erstellt FROM rechnungen WHERE id = ?", (inv["storniert_durch"],)).fetchone()
            dazu(_ortszeit(s["erstellt"]) if s else "", "storno", f"Storniert durch Stornorechnung Nr. {s['nummer'] if s else '?'}")
        if inv.get("festgeschrieben") and "festgeschrieben" not in arten:
            dazu("", "festgeschrieben", "Festgeschrieben (Zeitpunkt nicht bekannt)")
    for e in liste:
        e.pop("bezug", None)
    # ohne Zeitpunkt (z. B. Festschreiben unbekannt) ans Ende; sonst nach Zeit, bei Gleichstand in der Reihenfolge des Entstehens
    # nur ein Tag ohne Uhrzeit (z. B. Bezahlt-Datum) → ans Ende dieses Tages
    return sorted(liste + nach, key=lambda e: (not e["zeitpunkt"], e["zeitpunkt"] if len(e["zeitpunkt"]) > 10 else e["zeitpunkt"] + "~"))


def _versand_text(an, mahnung_name=None):
    was = f"{mahnung_name} " if mahnung_name else ""
    an = str(an or "")
    if an.startswith("WhatsApp"):
        nummer = an.removeprefix("WhatsApp").strip()
        return f"{was or 'Rechnung '}per WhatsApp verschickt" + (f" an {nummer}" if nummer else "")
    return f"{was or 'Rechnung '}per E-Mail an {an} verschickt"


def save_invoice(inv, inv_id=None):
    vals = (inv["nummer"], inv["datum"], inv.get("kunde_id"), json.dumps(inv["kunde"]),
            json.dumps(inv["positionen"]), inv["zahlungsbedingung"], inv["gesamt"],
            int(bool(inv.get("bezahlt"))))
    with connect() as con:
        steuer = (_ku(inv.get("kleinunternehmer")), inv.get("ust_satz"))
        ort = (json.dumps(inv["veranstaltungsort"]) if inv.get("veranstaltungsort") else None,
               int(inv.get("fahrt_erfassen", True) is not False))
        art = (inv.get("rechnungsart") or "normal", inv.get("angebot_id"), inv.get("vertrag_id"), int(bool(inv.get("erechnung"))),
               "en" if inv.get("sprache") == "en" else "de")
        if inv_id:
            alt = con.execute("SELECT * FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
            con.execute(
                "UPDATE rechnungen SET nummer=?, datum=?, kunde_id=?, kunde_json=?,"
                " positionen_json=?, zahlungsbedingung=?, gesamt=?, bezahlt=?, kleinunternehmer=?, ust_satz=?,"
                " veranstaltungsort_json=?, fahrt_erfassen=?, rechnungsart=?, angebot_id=COALESCE(?, angebot_id),"
                " vertrag_id=COALESCE(?, vertrag_id), erechnung=?, sprache=? WHERE id=?",
                vals + steuer + ort + art + (inv_id,))
            z = _aenderungen(_invoice_from_row(alt), inv) if alt else []
            if z:
                _log(con, inv_id, "geaendert", "Geändert: " + z[0] + (f" (und {len(z) - 1} weitere)" if len(z) > 1 else ""), z)
            return inv_id
        neu = con.execute(
            "INSERT INTO rechnungen (nummer, datum, kunde_id, kunde_json, positionen_json,"
            " zahlungsbedingung, gesamt, bezahlt, festgeschrieben, storno_von, bezahlt_am, kleinunternehmer, ust_satz,"
            " veranstaltungsort_json, fahrt_erfassen, absender_json, rechnungsart, angebot_id, vertrag_id, erechnung, sprache)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            vals + (int(bool(inv.get("festgeschrieben"))), inv.get("storno_von"), inv.get("bezahlt_am")) + steuer + ort
            + (_absender_text(inv.get("absender")) if inv.get("festgeschrieben") else None,) + art).lastrowid
        if inv.get("storno_von"):
            n = con.execute("SELECT nummer FROM rechnungen WHERE id = ?", (inv["storno_von"],)).fetchone()
            text = f"Stornorechnung zu Nr. {n[0] if n else '?'} angelegt"
        elif (inv.get("absender") or {}).get("quelle") == "import":
            text = "Aus einer PDF importiert"
        else:
            text = "Rechnung angelegt" + (" (aus einem Angebot)" if inv.get("angebot_id") else
                                          " (aus einem Vertrag)" if inv.get("vertrag_id") else "")
        _log(con, neu, "angelegt", f"{text} – {formate.euro(inv['gesamt'])}", bezug="angelegt")
        if inv.get("bezahlt"):
            _log(con, neu, "bezahlt", "Als bezahlt angelegt", bezug="bezahlt")
        if inv.get("festgeschrieben"):
            _log(con, neu, "festgeschrieben", "Festgeschrieben – Änderungen nur noch per Storno")
        return neu


def _ku(wert):
    return None if wert is None else int(bool(wert))


# Festschreiben und Absender festhalten gehören zusammen – deshalb ist „absender“ überall Pflicht.
# Ein einmal festgehaltener Absender wird nie überschrieben.
_FEST = " festgeschrieben = 1, absender_json = CASE WHEN festgeschrieben = 1 AND absender_json IS NOT NULL THEN absender_json ELSE ? END"


def set_paid(inv_id, paid, absender):
    """Bezahlt setzen (mit Datum) – eine bezahlte Rechnung wird damit auch festgeschrieben."""
    with connect() as con:
        vorher = con.execute("SELECT bezahlt, festgeschrieben FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
        if paid:
            con.execute("UPDATE rechnungen SET bezahlt = 1," + _FEST + ","
                        " bezahlt_am = COALESCE(bezahlt_am, date('now', 'localtime')) WHERE id = ?",
                        (_absender_text(absender), inv_id))
        else:
            con.execute("UPDATE rechnungen SET bezahlt = 0, bezahlt_am = NULL WHERE id = ?", (inv_id,))
        if vorher and bool(vorher["bezahlt"]) != bool(paid):
            _log(con, inv_id, "bezahlt" if paid else "offen", "Als bezahlt abgehakt" if paid else "Wieder als offen markiert",
                 bezug="bezahlt" if paid else None)
        if vorher:
            _fest_log(con, inv_id, vorher["festgeschrieben"])


def eingaenge(inv):
    """Zahlungseingänge einer Rechnung → [(datum, brutto)]: Teilzahlungen, beim Abhaken der Rest zum Bezahlt-Datum.
    Ohne Teilzahlungen wie bisher: der ganze Betrag zum Bezahlt-Datum."""
    tz = [(z["datum"], float(z["betrag"])) for z in inv.get("teilzahlungen") or []]
    if inv.get("bezahlt") and inv.get("bezahlt_am"):
        rest = round(float(inv["gesamt"]) - sum(b for _, b in tz), 2)
        if abs(rest) >= 0.01:
            tz.append((inv["bezahlt_am"], rest))
    return sorted(tz)


def add_teilzahlung(inv_id, datum, betrag, notiz, absender):
    """Teilzahlung vermerken; ist damit alles bezahlt, wird die Rechnung abgehakt (Bezahlt-Datum = letzte Zahlung).
    Wie beim Abhaken wird die Rechnung festgeschrieben. Rückgabe: True, wenn jetzt vollständig bezahlt."""
    with connect() as con:
        vorher = _war_fest(con, inv_id)
        tid = con.execute("INSERT INTO teilzahlungen (rechnung_id, datum, betrag, notiz) VALUES (?, ?, ?, ?)",
                          (inv_id, datum, betrag, notiz)).lastrowid
        _log(con, inv_id, "zahlung", f"Zahlung {formate.euro(betrag)} vom {formate.datum(datum)} eingetragen"
             + (f" ({_kurz(notiz)})" if notiz else ""), bezug=f"teilzahlung:{tid}")
        gesamt = con.execute("SELECT gesamt FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()["gesamt"]
        summe, letzte = con.execute("SELECT SUM(betrag), MAX(datum) FROM teilzahlungen WHERE rechnung_id = ?", (inv_id,)).fetchone()
        if summe >= float(gesamt) - 0.005:
            con.execute("UPDATE rechnungen SET bezahlt = 1, bezahlt_am = ?," + _FEST + " WHERE id = ?",
                        (letzte, _absender_text(absender), inv_id))
            _log(con, inv_id, "bezahlt", "Damit vollständig bezahlt", bezug="bezahlt")
            _fest_log(con, inv_id, vorher)
            return True
        con.execute("UPDATE rechnungen SET" + _FEST + " WHERE id = ?", (_absender_text(absender), inv_id))
        _fest_log(con, inv_id, vorher)
        return False


def delete_teilzahlung(inv_id, zid):
    """Teilzahlung entfernen (z. B. Tippfehler); war die Rechnung dadurch bezahlt, ist sie wieder offen."""
    with connect() as con:
        z = con.execute("SELECT * FROM teilzahlungen WHERE id = ? AND rechnung_id = ?", (zid, inv_id)).fetchone()
        if not z or not con.execute("DELETE FROM teilzahlungen WHERE id = ? AND rechnung_id = ?", (zid, inv_id)).rowcount:
            return False
        _log(con, inv_id, "zahlung", f"Zahlung {formate.euro(z['betrag'])} vom {formate.datum(z['datum'])} wieder entfernt")
        if con.execute("UPDATE rechnungen SET bezahlt = 0, bezahlt_am = NULL WHERE id = ? AND bezahlt = 1", (inv_id,)).rowcount:
            _log(con, inv_id, "offen", "Damit wieder offen")
        return True


def festschreiben(inv_id, absender):
    with connect() as con:
        vorher = _war_fest(con, inv_id)
        con.execute("UPDATE rechnungen SET" + _FEST + " WHERE id = ?", (_absender_text(absender), inv_id))
        _fest_log(con, inv_id, vorher)


def set_storniert(inv_id, storno_id, absender):
    with connect() as con:
        vorher = _war_fest(con, inv_id)
        con.execute("UPDATE rechnungen SET storniert_durch = ?," + _FEST + " WHERE id = ?",
                    (storno_id, _absender_text(absender), inv_id))
        _fest_log(con, inv_id, vorher)
        n = con.execute("SELECT nummer FROM rechnungen WHERE id = ?", (storno_id,)).fetchone()
        _log(con, inv_id, "storno", f"Storniert durch Stornorechnung Nr. {n[0] if n else '?'}", bezug="storno")


def absender_nachtragen(absender):
    """Festgeschriebenes ohne festgehaltenen Absender (Bestand von vor 1.7.2, ältere Sicherung) → Anzahl."""
    text = _absender_text(absender)
    if not text:
        return 0
    with connect() as con:
        return (con.execute("UPDATE rechnungen SET absender_json = ? WHERE festgeschrieben = 1 AND absender_json IS NULL", (text,)).rowcount
                + con.execute("UPDATE mahnungen SET absender_json = ? WHERE absender_json IS NULL", (text,)).rowcount)


# ---------- Mahnungen ----------

def add_mahnung(inv_id, stufe, datum, frist, absender, zinsen=None):
    """zinsen (seit 1.17): {"zinsen", "pauschale", ...Angaben zur Berechnung} oder None."""
    z = zinsen or {}
    with connect() as con:
        mid = con.execute("INSERT INTO mahnungen (rechnung_id, stufe, datum, frist, absender_json, zinsen, pauschale, zins_json)"
                          " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (inv_id, stufe, datum, frist, _absender_text(absender), z.get("zinsen") or 0, z.get("pauschale") or 0,
                           json.dumps(z) if z else None)).lastrowid
        extra = " + ".join(x for x in (f"{formate.euro(z['zinsen'])} Zinsen" if z.get("zinsen") else "",
                                        f"{formate.euro(z['pauschale'])} Pauschale" if z.get("pauschale") else "") if x)
        _log(con, inv_id, "mahnung", f"{MAHN_NAME.get(stufe, 'Mahnung')} erstellt (Frist bis {formate.datum(frist)})"
             + (f" mit {extra}" if extra else ""), bezug=f"mahnung:{mid}")
        return mid


def get_mahnung(mahnung_id):
    with connect() as con:
        r = con.execute("SELECT * FROM mahnungen WHERE id = ?", (mahnung_id,)).fetchone()
        return _mahnung_aus_zeile(r) if r else None


# ---------- E-Mail-Versand ----------

def _versand(con, *arten):
    """Versand-Protokoll je Beleg (älteste zuerst)."""
    out = {}
    for v in con.execute(f"SELECT * FROM versand WHERE art IN ({', '.join('?' * len(arten))}) ORDER BY id", arten):
        out.setdefault(v["beleg_id"], []).append(dict(v))
    return out


def add_versand(art, beleg_id, an, betreff, mahnung_id=None):
    with connect() as con:
        vid = con.execute("INSERT INTO versand (art, beleg_id, mahnung_id, an, betreff) VALUES (?, ?, ?, ?, ?)",
                          (art, beleg_id, mahnung_id, an, betreff)).lastrowid
        if art in ("rechnung", "mahnung"):
            stufe = con.execute("SELECT stufe FROM mahnungen WHERE id = ?", (mahnung_id,)).fetchone() if mahnung_id else None
            _log(con, beleg_id, "versand", _versand_text(an, MAHN_NAME.get(stufe[0]) if stufe else None), bezug=f"versand:{vid}")
        return vid


def get_customer(kunde_id):
    with connect() as con:
        r = con.execute("SELECT * FROM kunden WHERE id = ?", (kunde_id,)).fetchone()
        return dict(r) if r else None


def set_customer_email(kunde_id, email):
    with connect() as con:
        con.execute("UPDATE kunden SET email = ? WHERE id = ?", (email, kunde_id))


def set_customer_telefon(kunde_id, telefon):
    with connect() as con:
        con.execute("UPDATE kunden SET telefon = ? WHERE id = ?", (telefon, kunde_id))


# ---------- Datensicherung ----------

GEHEIM = ("smtp_passwort", "paperless_token")   # wird nicht in herunterladbare Sicherungen übernommen

def sichern(ziel_pfad):
    """Konsistente Kopie der Datenbank (auch während die App läuft)."""
    quelle = connect()
    ziel = sqlite3.connect(ziel_pfad)
    try:
        quelle.backup(ziel)
    finally:
        ziel.close()
        quelle.close()


def geheimnisse_entfernen(pfad):
    """Passwörter aus einer Sicherungskopie löschen (die Kopie kann weitergegeben oder in die Cloud gelegt werden)."""
    con = sqlite3.connect(pfad)
    try:
        con.execute(f"DELETE FROM einstellungen WHERE schluessel IN ({', '.join('?' * len(GEHEIM))})", GEHEIM)
        con.commit()
        con.execute("VACUUM")   # gelöschte Werte auch physisch aus der Datei entfernen
    finally:
        con.close()


def pruefe_sicherung(pfad):
    """Prüft, ob die Datei eine Datenbank von DJ Office Studio ist; gibt Anzahlen zurück."""
    # nur lesend öffnen; as_uri() ergibt auch unter Windows eine gültige file:-Adresse.
    # Die Verbindung wird in jedem Fall geschlossen – Windows kann die Datei sonst nicht löschen.
    con = sqlite3.connect(Path(pfad).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        tabellen = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        if not {"rechnungen", "kunden"} <= tabellen:
            raise ValueError("Die Datei enthält keine Daten von DJ Office Studio.")
        ohne = {"ausgaben": " WHERE status != 'papierkorb'"}    # Gelöschtes nicht mitzählen
        return {t: con.execute(f"SELECT COUNT(*) FROM {t}{ohne.get(t, '')}").fetchone()[0]
                for t in ("rechnungen", "kunden", "angebote", "ausgaben") if t in tabellen}
    except sqlite3.DatabaseError as e:
        raise ValueError("Die Datei ist keine gültige Sicherung.") from e
    finally:
        con.close()


def wiederherstellen(pfad):
    """Inhalt der aktuellen Datenbank durch die Sicherung ersetzen und Schema auf Stand bringen.
    Gespeicherte Passwörter bleiben erhalten, wenn die Sicherung keine enthält."""
    vorher = get_settings()
    geheim = {k: v for k, v in vorher.items() if k in GEHEIM and v}
    ordner = {k: vorher[k] for k in GERAET if k in vorher}
    quelle = sqlite3.connect(pfad)
    ziel = connect()
    try:
        quelle.backup(ziel)
        with ziel:
            _bereinigen(ziel)
    finally:
        quelle.close()
        ziel.close()
    init()
    vorhanden = get_settings()
    # Seit 1.19.1: Ein Passwort bleibt nur, wenn die Sicherung auf denselben Server (und Benutzer) zeigt. Sonst brächte
    # eine präparierte Sicherung mit fremdem Mailserver bzw. fremder Paperless-Adresse das eigene Passwort dorthin.
    save_settings({k: v for k, v in geheim.items() if not vorhanden.get(k) and _gleicher_server(k, vorher, vorhanden)})
    # Seit 1.19.13: Ordner bleiben, wie sie auf diesem Gerät eingestellt sind – eine Sicherung (womöglich von woanders)
    # soll nicht bestimmen, wo die App liest, schreibt und Dateien verschiebt
    save_settings({k: v for k, v in ordner.items() if vorhanden.get(k) != v})
    with connect() as con:   # vorher nicht gesetzt (Standardwert) → auch nach dem Einspielen der Standardwert
        con.executemany("DELETE FROM einstellungen WHERE schluessel = ?", [(k,) for k in GERAET if k not in ordner])


GERAET = ("pdf_ordner", "belege_ordner", "belege_ordner_verschieben", "paperless_eingangsordner", "sicherung_kopie_ordner")

_DATUM = "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*"


def _feste_werte():
    """(Tabelle, Spalte) → (erlaubte Werte, Ersatz). Zur Laufzeit – finanzen und abos binden db ein."""
    import abos
    import finanzen
    return {("ausgaben", "status"): (("neu", "ok", "papierkorb"), "neu"),
            ("ausgaben", "status_vorher"): (("neu", "ok", None), None),
            ("ausgaben", "kategorie"): (tuple(finanzen.KATEGORIEN), "sonstiges"),
            ("ausgaben", "beleg_typ"): (("pdf", "xml", "mail", "msg", "bild", "unbekannt", None), "unbekannt"),
            ("angebote", "status"): (STATUS, "offen"),
            ("vertraege", "status"): (("entwurf", "verschickt", "unterschrieben"), "entwurf"),
            ("abos", "rhythmus"): (tuple(abos.RHYTHMEN), "monatlich"),
            ("abos", "einheit"): (tuple(abos.EINHEITEN), "monate"),
            ("abos", "frist_einheit"): ((*abos.FRIST_EINHEITEN, None), None),
            ("abo_termine", "status"): (("ok", "aus"), "aus"),
            ("fahrten", "quelle"): (("auto", "korrigiert", "hand"), "hand"),
            ("rechnungen", "rechnungsart"): (("normal", "anzahlung", "schluss", None), "normal"),
            ("rechnungen", "sprache"): (("de", "en", None), "de"),
            ("angebote", "sprache"): (("de", "en", None), "de")}


def _bereinigen(con):
    """Seit 1.19.1: Eine eingespielte Sicherung ist nicht geprüft – sie kann von jemand anderem stammen. Danach gilt:
    keine fremden Trigger und Views (die App legt ihre Sperr-Trigger in init() neu an), in Zahlenspalten nur Zahlen,
    in Datumsspalten nur Daten, in Spalten mit festen Werten nur diese. So kommt nichts davon ungeprüft in die Oberfläche."""
    for art, name in con.execute("SELECT type, name FROM sqlite_master WHERE type IN ('trigger', 'view')").fetchall():
        con.execute(f'DROP {"TRIGGER" if art == "trigger" else "VIEW"} IF EXISTS "{name.replace(chr(34), chr(34) * 2)}"')
    vorhanden = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    for t in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", SCHEMA):
        if t not in vorhanden:
            continue
        for _cid, sp, typ, notnull, _std, pk in con.execute(f"PRAGMA table_info({t})").fetchall():
            typ = (typ or "").upper()
            if pk or not re.fullmatch(r"\w+", sp):
                continue
            if "INT" in typ or "REAL" in typ:
                con.execute(f"UPDATE {t} SET {sp} = {'0' if notnull else 'NULL'} WHERE typeof({sp}) NOT IN ('integer', 'real', 'null')")
            elif sp.endswith(("datum", "_am", "_bis")) or sp in ("beginn", "ende"):
                con.execute(f"UPDATE {t} SET {sp} = {'date()' if notnull else 'NULL'}"
                            f" WHERE {sp} IS NOT NULL AND {sp} != '' AND (typeof({sp}) != 'text' OR {sp} NOT GLOB ?)", (_DATUM,))
    if "originale" in vorhanden and "gelesen_json" in {r[1] for r in con.execute("PRAGMA table_info(originale)")}:
        con.execute("UPDATE originale SET gelesen_json = NULL")   # seit 1.19.13: wird aus dem PDF neu gelesen
    for (t, sp), (erlaubt, ersatz) in _feste_werte().items():
        if t in vorhanden and sp in {r[1] for r in con.execute(f"PRAGMA table_info({t})")}:
            werte = [w for w in erlaubt if w is not None]
            con.execute(f"UPDATE {t} SET {sp} = ? WHERE {sp} NOT IN ({', '.join('?' * len(werte))})"
                        + ("" if None in erlaubt else f" OR {sp} IS NULL"), (ersatz, *werte))


def _gleicher_server(geheimnis, alt, neu):
    def smtp(a):
        return [str(x or "").strip().lower() for x in (a.get("smtp_server"), a.get("smtp_benutzer") or a.get("absender_email"))]

    def paperless(a):
        url = re.sub(r"/api$", "", str(a.get("paperless_url") or "").strip().rstrip("/")).lower()
        return url if not url or re.match(r"https?://", url) else "http://" + url   # wie paperless.adresse
    if geheimnis == "smtp_passwort":
        return smtp(alt) == smtp(neu)
    if geheimnis == "paperless_token":
        return paperless(alt) == paperless(neu)
    return False


def set_paperless(inv_id, zeitpunkt, table="rechnungen"):
    with connect() as con:
        con.execute(f"UPDATE {table} SET paperless_am = ? WHERE id = ?", (zeitpunkt, inv_id))
        if table == "rechnungen":
            _log(con, inv_id, "paperless", "An Paperless übertragen" if zeitpunkt else "Paperless-Markierung zurückgesetzt")


def delete_invoice(inv_id):
    with connect() as con:
        con.execute("DELETE FROM rechnungen WHERE id = ?", (inv_id,))


# ---------- Angebote ----------

STATUS = ("offen", "angenommen", "abgelehnt")


def _offer_from_row(r):
    d = dict(r)
    d["kunde"] = json.loads(d.pop("kunde_json"))
    d["positionen"] = json.loads(d.pop("positionen_json"))
    d["veranstaltungsort"] = json.loads(d.pop("veranstaltungsort_json", None) or "null")
    d["art"] = "angebot"
    return d


def _mit_versand(con, angebote):
    versand = _versand(con, "angebot")
    for a in angebote:
        a["versand"] = versand.get(a["id"], [])
    return angebote


def list_offers():
    with connect() as con:
        return _mit_versand(con, [_offer_from_row(r) for r in con.execute(
            "SELECT * FROM angebote WHERE geloescht_am IS NULL ORDER BY datum DESC, nummer DESC")])


def get_offer(offer_id, papierkorb=False):
    """papierkorb=True: auch ein gelöschtes Angebot (seit 1.17 im Papierkorb) liefern."""
    with connect() as con:
        r = con.execute("SELECT * FROM angebote WHERE id = ?" + ("" if papierkorb else " AND geloescht_am IS NULL"),
                        (offer_id,)).fetchone()
        return _mit_versand(con, [_offer_from_row(r)])[0] if r else None


def save_offer(a, offer_id=None):
    vals = (a["nummer"], a["datum"], a["gueltig_bis"], a.get("kunde_id"), json.dumps(a["kunde"]),
            json.dumps(a["positionen"]), a["zahlungsbedingung"], a["hinweise"], a["gesamt"],
            _ku(a.get("kleinunternehmer")), a.get("ust_satz"),
            json.dumps(a["veranstaltungsort"]) if a.get("veranstaltungsort") else None,
            "en" if a.get("sprache") == "en" else "de")
    with connect() as con:
        if offer_id:
            con.execute(
                "UPDATE angebote SET nummer=?, datum=?, gueltig_bis=?, kunde_id=?, kunde_json=?,"
                " positionen_json=?, zahlungsbedingung=?, hinweise=?, gesamt=?, kleinunternehmer=?, ust_satz=?,"
                " veranstaltungsort_json=?, sprache=? WHERE id=?",
                vals + (offer_id,))
            return offer_id
        return con.execute(
            "INSERT INTO angebote (nummer, datum, gueltig_bis, kunde_id, kunde_json, positionen_json,"
            " zahlungsbedingung, hinweise, gesamt, kleinunternehmer, ust_satz, veranstaltungsort_json, sprache)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", vals).lastrowid


def set_offer_status(offer_id, status, rechnung_id=None):
    with connect() as con:
        if rechnung_id:
            con.execute("UPDATE angebote SET status = ?, rechnung_id = ? WHERE id = ?",
                        (status, rechnung_id, offer_id))
        else:
            con.execute("UPDATE angebote SET status = ? WHERE id = ?", (status, offer_id))


def set_offer_nachgefragt(offer_id, am, wie=""):
    """Nachfrage zum Angebot vermerken (am = None: Vermerk zurücknehmen)."""
    with connect() as con:
        con.execute("UPDATE angebote SET nachgefragt_am = ?, nachgefragt_wie = ? WHERE id = ?",
                    (am, (wie or "")[:200] if am else None, offer_id))


def anzahlung_verrechnet(anzahlung_id, ausser=None):
    """Gültige Rechnung (nicht storniert, keine Stornorechnung), die diese Anzahlung abzieht – sonst None."""
    with connect() as con:
        for r in con.execute("SELECT id, nummer, positionen_json FROM rechnungen WHERE storno_von IS NULL"
                             " AND storniert_durch IS NULL AND rechnungsart = 'schluss' AND id IS NOT ?", (ausser,)):
            if any(p.get("anzahlung_id") == anzahlung_id for p in json.loads(r["positionen_json"])):
                return {"id": r["id"], "nummer": r["nummer"]}
    return None


def delete_offer(offer_id):
    """Seit 1.17: in den Papierkorb (wiederherstellbar). Endgültig: purge_offer."""
    with connect() as con:
        con.execute("UPDATE angebote SET geloescht_am = ? WHERE id = ? AND geloescht_am IS NULL",
                    (datetime.now().isoformat(timespec="seconds"), offer_id))


def restore_offer(offer_id):
    with connect() as con:
        return con.execute("UPDATE angebote SET geloescht_am = NULL WHERE id = ? AND geloescht_am IS NOT NULL", (offer_id,)).rowcount


def purge_offer(offer_id):
    """Nur aus dem Papierkorb."""
    with connect() as con:
        return con.execute("DELETE FROM angebote WHERE id = ? AND geloescht_am IS NOT NULL", (offer_id,)).rowcount


def deleted_offers():
    with connect() as con:
        return [_offer_from_row(r) for r in con.execute(
            "SELECT * FROM angebote WHERE geloescht_am IS NOT NULL ORDER BY geloescht_am DESC")]


def nummer_im_papierkorb(nummer, table):
    with connect() as con:
        return con.execute(f"SELECT 1 FROM {table} WHERE nummer = ? AND geloescht_am IS NOT NULL", (nummer,)).fetchone() is not None


# ---------- Einstellungen (Absender, Bank, Nummern, Paperless …) ----------

def get_settings():
    with connect() as con:
        return {r["schluessel"]: json.loads(r["wert"]) for r in con.execute("SELECT * FROM einstellungen")}


def logo_speichern(png):
    """Seit 1.19.6: Logo für die PDFs (geprüftes PNG) → Prüfsumme. Alte Logos bleiben, ausgestellte Belege brauchen sie."""
    import hashlib
    sha = hashlib.sha256(png).hexdigest()[:32]
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO logos (sha, png) VALUES (?, ?)", (sha, png))
    return sha


def original_speichern(pdf):
    """Seit 1.19.7: Original-PDF eines Imports ablegen → Prüfsumme."""
    import hashlib
    sha = hashlib.sha256(pdf).hexdigest()[:32]
    with connect() as con:
        con.execute("INSERT OR IGNORE INTO originale (sha, pdf) VALUES (?, ?)", (sha, pdf))
    return sha


def original_lesen(sha):
    if not sha:
        return None
    with connect() as con:
        r = con.execute("SELECT pdf FROM originale WHERE sha = ?", (sha,)).fetchone()
    return bytes(r["pdf"]) if r else None


def original_gelesen(sha):
    """Seit 1.19.9: zwischengespeichert, was aus dem Original gelesen wurde (Datum, Lieferdaten) – oder None."""
    with connect() as con:
        r = con.execute("SELECT gelesen_json FROM originale WHERE sha = ?", (sha,)).fetchone()
    try:
        return json.loads(r["gelesen_json"]) if r and r["gelesen_json"] else None
    except ValueError:
        return None


def original_gelesen_setzen(sha, daten):
    with connect() as con:
        con.execute("UPDATE originale SET gelesen_json = ? WHERE sha = ?", (json.dumps(daten), sha))


def rechnung_datum_korrigieren(inv_id, datum, bezahlt_am, positionen):
    """Seit 1.19.9: Datum einer festgeschriebenen Rechnung an ihr Original angleichen (nur über die Übernahme aus dem Original)."""
    with connect() as con:
        alt = con.execute("SELECT datum FROM rechnungen WHERE id = ?", (inv_id,)).fetchone()
        con.execute("UPDATE rechnungen SET datum = ?, bezahlt_am = ?, positionen_json = ? WHERE id = ?",
                    (datum, bezahlt_am, json.dumps(positionen), inv_id))
        if alt and alt[0] != datum:
            _log(con, inv_id, "geaendert", f"Datum an das Original angeglichen: {formate.datum(alt[0])} → {formate.datum(datum)}")


def original_vorhanden(sha):
    with connect() as con:
        return bool(sha) and con.execute("SELECT 1 FROM originale WHERE sha = ?", (sha,)).fetchone() is not None


def original_setzen(table, beleg_id, sha):
    assert table in ("rechnungen", "angebote")
    with connect() as con:
        con.execute(f"UPDATE {table} SET original_sha = ? WHERE id = ?", (sha, beleg_id))


def originale_aufraeumen():
    """Originale aus nicht übernommenen Import-Vorschauen (älter als ein Tag) entfernen."""
    with connect() as con:
        con.execute("DELETE FROM originale WHERE erstellt < datetime('now', '-1 day')"
                    " AND sha NOT IN (SELECT original_sha FROM rechnungen WHERE original_sha IS NOT NULL)"
                    " AND sha NOT IN (SELECT original_sha FROM angebote WHERE original_sha IS NOT NULL)")


def logo_lesen(sha):
    if not sha:
        return None
    with connect() as con:
        r = con.execute("SELECT png FROM logos WHERE sha = ?", (sha,)).fetchone()
    return bytes(r["png"]) if r else None


def save_settings(werte):
    with connect() as con:
        con.executemany("INSERT INTO einstellungen (schluessel, wert) VALUES (?, ?)"
                        " ON CONFLICT(schluessel) DO UPDATE SET wert = excluded.wert",
                        [(k, json.dumps(v)) for k, v in werte.items()])
