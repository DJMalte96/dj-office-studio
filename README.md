<img src="rechnungen/logo.png" alt="DJ Office Studio" width="250">

# DJ Office Studio

DJ Office Studio ist eine App zum Schreiben von DJ-Rechnungen, -Angeboten und Booking-Verträgen – als App für Home Assistant oder eigenständig unter Windows und macOS. Kunden auswählen, Rechnungsposten und Uhrzeiten eintragen, Preis festlegen – fertig ist das PDF. Dazu kommen die **Finanzen**: Ausgaben mit Belegen, gefahrene Kilometer, Abschreibungen und eine Einnahmen-Überschuss-Rechnung (EÜR) mit Export für den Steuerberater.

![Screenshot: Rechnung erstellen](docs/bilder/rechnungseditor.png)

**▶ Neu hier? Das [Schnelleinstieg-Video](https://djmalte96.github.io/dj-office-studio/) zeigt in zweieinhalb Minuten Einrichtung, Angebot, Rechnung und Finanzen – das [komplette Tutorial](https://djmalte96.github.io/dj-office-studio/#tutorial) erklärt mit Sprecher das ganze Programm in Kapiteln.**

## Inhalt

<table>
<tr>
<td valign="top" width="33%">

<b>Einstieg</b>

- [Was die App kann](#funktionen)
- [Installation: Home Assistant](#in-home-assistant)
- [Installation: Windows / Mac](#ohne-home-assistant-windows--mac)
- [Desktop-App aktualisieren](#desktop-app-aktualisieren)
- [Schnelleinstieg-Video](#schnelleinstieg-video)
- [Video-Tutorial](#video-tutorial)
- [Einrichtung beim ersten Start](#einrichtung-beim-ersten-start)
- [Rundgang](#rundgang)
- [Startseite](#start)
- [Schnellsuche](#schnellsuche)

</td>
<td valign="top" width="33%">

<b>Rechnungen</b>

- [Rechnung schreiben](#neue-rechnung)
- [Preis-Spickzettel](#preis-spickzettel)
- [Nachlass](#nachlass)
- [Zuschläge für besondere Termine](#zuschläge-für-besondere-termine)
- [Anzahlung & Schlussrechnung](#anzahlung)
- [Offene Rechnungen & Archiv](#rechnungen)
- [Fällig nach der Feier](#fällig-nach-der-feier)
- [Änderungsverlauf](#änderungsverlauf)
- [Per Mail versenden](#versenden)
- [Per WhatsApp senden](#per-whatsapp-senden)
- [QR-Code zum Bezahlen](#qr-code-zum-bezahlen)
- [E-Rechnung (ZUGFeRD)](#e-rechnung-schreiben)
- [XRechnung für Behörden](#xrechnung-für-behörden)
- [Absender ändern](#absender-ändern-umzug-neues-konto)

</td>
<td valign="top" width="33%">

<b>Angebote & Verträge</b>

- [Angebote](#angebote)
- [Angebot mit Auswahl](#angebot-mit-auswahl)
- [Preiskalkulator](#preiskalkulator)
- [Schnell-Angebot](#schnell-angebot)
- [Preisblatt für Kunden](#preisblatt-für-kunden)
- [Bei Angeboten nachfragen](#nachfragen)
- [Booking-Verträge](#verträge)
- [Vertragsvorlage](#vertragsvorlage)
- [Vom Vertrag zur Rechnung, bar bezahlt](#vom-vertrag-zur-rechnung)
- [Kundenakte & Stammkunden](#kundenakte)
- [Kunden zusammenführen](#doppelte-kunden-zusammenführen)
- [Alte PDFs importieren](#alte-rechnungen-und-angebote-importieren)
- [Unterlagen (Gewerbeanmeldung …)](#unterlagen)

</td>
</tr>
<tr>
<td valign="top" width="33%">

<b>Finanzen</b>

- [Überblick](#finanzen)
- [Ausgaben & Belege](#ausgaben)
- [Bewirtung & Geschenke](#bewirtung-und-geschenke)
- [Doppelt bezahlt?](#doppelt-bezahlt)
- [Belegfoto-Prüfung](#belegfoto-prüfung)
- [Verlauf einer Ausgabe](#verlauf-einer-ausgabe)
- [Belege in Dollar, Pfund, Franken](#belege-in-dollar-pfund-und-franken)
- [Eigenbeleg](#eigenbeleg)
- [Beleg aufteilen](#beleg-aufteilen)
- [Belege aus dem Postfach](#belege-aus-dem-postfach)
- [Abos](#abos-wiederkehrende-ausgaben)
- [Fahrten](#fahrten)
- [Anschaffungen & Abschreibung](#anschaffungen)
- [Investitionsabzug (§ 7g)](#investitionsabzug--7g)
- [Steuer-Schätzung](#steuer-schätzung)
- [Rücklage fürs Finanzamt](#rücklage-fürs-finanzamt)
- [Jahresend-Check](#jahresend-check)
- [Steuerbescheide](#steuerbescheide)
- [EÜR & Export](#eür--export)
- [Checkliste vor der Steuererklärung](#checkliste-vor-der-steuererklärung)
- [Jahr abschließen](#jahr-abschließen)
- [Aufbewahrungsfristen](#aufbewahrungsfristen)
- [Alte Kundendaten löschen (DSGVO)](#alte-kundendaten-löschen-dsgvo)
- [Datenschutzhinweis und Verarbeitungsverzeichnis](#datenschutzhinweis-und-verarbeitungsverzeichnis)
- [Export für die Betriebsprüfung](#export-für-die-betriebsprüfung)
- [Verfahrensdokumentation](#verfahrensdokumentation)
- [Steuer-Fristen](#steuer-fristen)

</td>
<td valign="top" width="33%">

<b>Einstellungen & Daten</b>

- [Einstellungen](#einstellungen)
- [Aussehen der PDFs](#aussehen-der-pdfs)
- [Handbuch in der App](#handbuch-in-der-app)
- [E-Mail-Versand](#e-mail-versand)
- [Paperless-ngx](#paperless-ngx)
- [Datensicherung](#daten--backup)
- [Sicherungs-Passwort & Cloud-Kopie](#sicherungs-passwort)
- [Prüfung & Speicher](#prüfung--speicher)
- [Buchungsprotokoll (GoBD)](#buchungsprotokoll)
- [Was ist neu?](#was-ist-neu)
- [Sicherheit](#schutz-vor-fremden-webseiten)

</td>
<td valign="top" width="33%">

<b>Über das Projekt</b>

- [Changelog](#changelog)
- [Hinweis & Lizenz](#hinweis-und-lizenz)
- [Lokale Entwicklung](#lokale-entwicklung)
- [Tests](#tests)
- [Neue Version veröffentlichen](#neue-version-veröffentlichen)

</td>
</tr>
</table>

<sub>Alle Abschnitte auch über das Gliederungs-Symbol ☰ oben rechts auf GitHub.</sub>

## Funktionen

- **Startseite** mit allem, was ansteht: „Heute wichtig“ (überfällige Rechnungen, fällige Abos, ungeprüfte Belege, ablaufende Angebote, fällige Sicherung), die nächsten Termine, eine Pinnwand mit „Geld kommt rein / Geld geht raus / Angebote“ und Knöpfen direkt an jedem Eintrag, dazu „Dein Jahr“ mit den wichtigsten Zahlen. **Deine Feiern** zeigt für jede anstehende Feier den Weg Angebot → Vertrag → Rechnung → bezahlt und was als Nächstes dran ist. In ruhigen Zeiten bleibt sie aufgeräumt statt leer.
- **Rechnungseditor**
  - Kunde mit Autovervollständigung aus bisherigen Kunden; neue Kunden werden beim Speichern automatisch angelegt
  - Positionen per **Rechnungsposten** (Hochzeit, Geburtstag, Firmenfeier, …) mit **von/bis-Zeiten** – der Rechnungstext wird daraus erzeugt, z. B. „DJ – Tätigkeit Hochzeit – 17:00 Uhr bis 2:00 Uhr“
  - Freitext-Positionen für alles andere (z. B. Fahrtkosten)
  - Preis wird pro Position individuell eingetragen
  - Auswählbare Zahlungsbedingungen (Überweisung 8/14 Tage, 7 Tage nach der Feier, bar erhalten, …)
  - Fortlaufende Rechnungsnummer (dreistellig, Startwert einstellbar)
  - Prüft die Pflichtangaben einer Rechnung (vollständige Anschrift des Kunden, Lieferdatum je Position)
  - **Preis-Spickzettel**: unter jeder Position, was du für diesen Rechnungsposten bisher genommen hast (zuletzt, Schnitt, pro Stunde) und was der Kunde zuletzt gezahlt hat – ein Klick übernimmt den Betrag
  - **Anzahlungs- und Schlussrechnung**: bei Bedarf erst eine Anzahlung (z. B. 30 %) abrechnen, nach der Feier zieht die Schlussrechnung sie ab
  - **Nachlass** als eigene Zeile – Prozent oder fester Betrag, z. B. Stammkunden- oder Freitagsrabatt
  - **Zuschläge für besondere Termine**: z. B. Silvester +50 %, gesetzliche Feiertage (bundesweit oder je Bundesland) oder Sonntag – kommt automatisch als eigene Zeile dazu, sobald der Tag der Feier passt
  - **Preiskalkulator**: deine Preisliste je Jahr (Grundpreis + Überstunden, stundenweise, pauschal), Extras, Zuschläge und Anfahrt – der Editor schlägt den Preis für die Dauer der Feier vor, **＋ Extra** fügt Lichtpaket & Co. hinzu, **＋ Überstunden** rechnet längeres Spielen nach
  - **E-Rechnung (ZUGFeRD)** für Firmen und Vereine: das PDF enthält zusätzlich die maschinenlesbare Rechnung (EN 16931) für deren Buchhaltung – bei Firmen und Vereinen schon vorausgewählt; für Behörden mit **Leitweg-ID** zusätzlich als **XRechnung** (XML)
- **PDF** im A4-Layout mit Absenderzeile, Adressfeld, Positionstabelle, QR-Code zum Bezahlen und Fußzeile (Bankverbindung, Steuernummer, Kleinunternehmer-Hinweis nach § 19 UStG bzw. Umsatzsteuer). Vorschau vor dem Speichern; beim Speichern wird eine Kopie im PDF-Ordner abgelegt (Home Assistant: `/share/rechnungen`, Desktop: `Dokumente/DJ Office Studio/PDFs`).
- **Offene Rechnungen** auf einen Blick: eine Summenzeile mit Anzahl, Gesamtbetrag und nächster Frist; darunter je Rechnung Rechnungsname (z. B. `Rechnung_037_311026`), Betrag, verbleibende Zeit („noch 5 Tage“, „3 Tage überfällig“), ein Haken zum Abhaken, wenn bezahlt wurde, und Buttons für **Zahlungserinnerung / Mahnung**, QR-Code zum Bezahlen, Senden per E-Mail, Kopieren, Festschreiben (🔒) und Löschen bzw. Stornieren (✕). Das Zahlungsziel wird aus der Zahlungsbedingung gelesen (z. B. „innerhalb der nächsten 8 Tage“) und ab dem Rechnungsdatum gerechnet – bei „… 7 Tage nach der Veranstaltung“ ab dem Tag der Feier.
- **Archiv** für bezahlte und stornierte Rechnungen: Wird eine offene Rechnung abgehakt, wandert sie ins Archiv – mit Suche und Sortierung nach Nummer, Datum, Betrag oder Kunde. Bezahlte Rechnungen lassen sich wieder auf „offen“ setzen. Mehrere Rechnungen markieren und **als ZIP herunterladen** oder **an Paperless-ngx senden**.
- **Festschreiben & Storno**: Eine Rechnung lässt sich nur ändern oder löschen, solange sie nicht festgeschrieben ist. Festgeschrieben wird sie automatisch, sobald sie bezahlt, gemahnt oder an Paperless gesendet wird – oder per 🔒 von Hand (z. B. nach dem Versenden). Danach wird korrigiert, wie es steuerlich sein soll: per **Stornorechnung** mit eigener Nummer und negativen Beträgen. Beim Festschreiben wird auch der **Absender** festgehalten (Anschrift, Bank, Steuerangaben) – die Rechnung bleibt nach einem Umzug, wie sie war.
- **Zahlungserinnerung und Mahnungen**: Zu offenen Rechnungen per Klick eine Zahlungserinnerung, dann 1. und 2. Mahnung als PDF – mit Bezug auf die Rechnung, Fälligkeitsdatum und neuer Zahlungsfrist (Standard 7 Tage). Überfällige Rechnungen erinnert man auch direkt von der Startseite **per WhatsApp**.
- **Änderungsverlauf je Rechnung**: wann sie angelegt, geändert (z. B. „Preis 900 → 950 €“), festgeschrieben, verschickt, gemahnt, bezahlt oder storniert wurde – zum Nachlesen, nicht änderbar.
- **E-Mail-Versand**: Rechnungen, Angebote, Zahlungserinnerungen und Mahnungen direkt aus der App per E-Mail verschicken – über das eigene Postfach, egal bei welchem Anbieter (Vorlagen für WEB.DE, GMX, Gmail, iCloud, T-Online & Co., aber auch jeder andere Anbieter oder eigene Mailserver). Empfänger kommt aus den Kundendaten, Betreff und Text aus anpassbaren Vorlagen, das PDF hängt automatisch an. Verschickte Belege tragen einen Vermerk „✉ Datum“, Rechnungen werden dabei festgeschrieben. **Per WhatsApp**: im selben Dialog umschalten – kurzer fertiger Text mit Vornamen, WhatsApp öffnet sich mit dem Text (am Handy samt PDF über „Teilen“), danach vermerkt die App den Versand.
- **Umsatzsteuer**: Für Kleinunternehmer ohne Umsatzsteuer mit Hinweis nach § 19 UStG. Ohne Kleinunternehmerregelung sind die Positionspreise Nettopreise; Rechnung und Angebot weisen Nettobetrag, Umsatzsteuer (19 % oder 7 %) und Gesamtbetrag aus, der Export enthält Netto, Steuersatz und Steuer. Die Steuer wird je Beleg gespeichert – ein späterer Wechsel in den Einstellungen ändert bereits geschriebene Rechnungen nicht.
- **Kopieren**: Eine Rechnung oder ein Angebot mit einem Klick als neuen Beleg übernehmen (Kunde, Texte, Preise, Zahlungsbedingung) – praktisch für Stammkunden und jährlich wiederkehrende Feiern. Neue Nummer, heutiges Datum, das Datum der Veranstaltung trägt man neu ein.
- **QR-Code zum Bezahlen (GiroCode)**: Auf Rechnungen, Zahlungserinnerungen und Mahnungen steht neben der Zahlungsbedingung ein QR-Code. Der Kunde scannt ihn mit seiner Banking-App, und Empfänger, IBAN, Betrag und Verwendungszweck („Rechnung 037“) sind schon ausgefüllt. Bei offenen Rechnungen zeigt die App den Code auch groß auf dem Bildschirm an, z. B. wenn direkt nach der Feier bezahlt wird. Nicht auf Angeboten, Stornorechnungen und bei „Bar erhalten“ / „Bereits bezahlt“; abschaltbar unter ⚙ Einstellungen.
- **Datensicherung & Export**: Unter ⚙ Einstellungen alle Daten samt Ausgaben-Belegen als eine Sicherungsdatei herunterladen bzw. wieder einspielen. Die Startseite zeigt, wie lange die letzte Sicherung her ist, und erinnert nach einstellbarer Zeit (Standard 30 Tage) an eine neue. Dazu ein **Export für den Steuerberater**: alle Rechnungen eines Jahres als Excel-Tabelle (CSV, mit Bezahlt-Datum, Stornos und ggf. Umsatzsteuer) plus PDFs, dazu EÜR, Ausgaben, Fahrten, Anlagenverzeichnis und alle Belege – als ein ZIP. Die Desktop-Version sichert zusätzlich automatisch einmal pro Tag.
- **Booking-Verträge** (Menü Dokumente): aus einem Angebot oder ohne Angebot, mit deiner Vorlage (Verpflegung, Ersatz-DJ, GEMA, Schäden durch Gäste und 16 weitere Bausteine, eigene Abschnitte, eigener Vertrag zum Hochladen), PDF, Versand per Mail und Unterschrift (Datei, Mail-Bestätigung oder vor Ort – auch direkt auf dem Handy oder Tablet mit dem Finger, beide Unterschriften landen im PDF).
- **Vom Vertrag zur Rechnung**: Vor der Feier erinnert die Startseite an die vereinbarte Anzahlung, danach an die Rechnung – ein Klick übernimmt Kunde, Termin, Ort und Gage (mit Anzahlung als Schlussrechnung), Überstunden (nach dem Satz aus dem Preiskalkulator) oder weitere Posten lassen sich vor dem Speichern ergänzen. **Bar bezahlt** (Quittung von Hand auf dem Quittungsblock) wird nur für die Kundenakte vermerkt – Betrag, Tag, Nummer vom Block, auf Wunsch ein Foto vom Durchschlag; in EÜR, Export und Kleinunternehmer-Grenze zählt es nicht.
- **Anfahrt** als Position mit einem Klick (Kilometer aus OpenStreetMap oder von Hand, Preis je km und Freikilometer je Jahr im Preiskalkulator).
- **Belege auf Englisch**: Rechnung, Angebot, Mahnung und E-Mail auf Englisch – pro Beleg wählbar.
- **Teilzahlungen**: Raten und Anzahlungen ohne eigene Rechnung eintragen – die Rechnung zeigt den Rest, die EÜR zählt jede Zahlung an ihrem Tag.
- **Verzugszinsen** in der Mahnung auf Wunsch (§ 288 BGB, bei Unternehmen mit 40-€-Pauschale) und ein **Papierkorb** für gelöschte Angebote und Verträge.
- **Termin schon belegt?** Beim Schreiben eines Angebots, einer Rechnung oder eines Vertrags warnt die App, wenn du an diesem Tag schon bei einem anderen Kunden gebucht bist.
- **Kundenakte** (Stammdaten → Kunden): je Kunde Umsatz, Feiern, üblicher Preis, letzte und nächste Feier und alle Angebote, Verträge, Rechnungen und Barzahlungen, dazu eigene **Notizen** (erscheinen beim Schreiben eines Angebots oder einer Rechnung, nie auf dem Beleg). Doppelt angelegte Kunden erkennt die App und führt sie auf Wunsch zusammen – ohne dass eine Rechnung verloren geht. Alle Kunden lassen sich als Excel-Tabelle (CSV) oder für die Kontakte-App (vCard) herunterladen. Stammkunden bekommen knapp ein Jahr nach ihrer letzten Feier eine Erinnerung auf der Startseite – „Diesmal nicht“ oder „Nicht mehr erinnern“ blenden sie aus.
- **Angebote**: Im selben Editor wie Rechnungen (Kunde, Rechnungsposten mit von/bis-Zeiten, Preise) – mit eigenem Nummernkreis, Angebotsdatum, **Gültig bis** (Bindefrist, Standard 30 Tage), optionaler Zahlungsbedingung und freien **Hinweisen** (z. B. Verlängerungsstunde, Leistungsumfang, GEMA). Das PDF hat dasselbe Layout wie die Rechnung (`Angebot_001_120627.pdf`). Oben in der Angebotsansicht und auf der Startseite: **Offene Angebote** mit Angebotsdatum und Restlaufzeit („noch 12 Tage“, „seit 3 Tagen abgelaufen“), auf der Startseite zusätzlich ein Hinweis, wenn ein Angebot in den nächsten 3 Tagen abläuft. In der Angebotsliste: mehrere markieren und als ZIP herunterladen oder an Paperless senden, Status (offen / angenommen / abgelehnt), Restlaufzeit bzw. „abgelaufen“ und **→ Rechnung**, das Kunde und Positionen in eine neue Rechnung übernimmt und das Angebot als angenommen markiert. Bleibt ein Angebot ein paar Tage ohne Antwort, erinnert die Startseite ans **Nachfragen** – mit fertiger Mail. **Angebot mit Auswahl**: Extras wie Lichtpaket oder Verlängerungsstunde als „optional“ anbieten – sie stehen extra im PDF und zählen nicht zum Gesamtbetrag; beim Übernehmen in Rechnung oder Vertrag kreuzt man an, was gebucht wurde.
- **Import alter Rechnungen und Angebote**: Bisherige PDFs hochladen (gemischt möglich – die App erkennt Rechnung oder Angebot selbst). Empfänger, Positionen und Vorschläge für Rechnungsposten werden erkannt und können übernommen werden, optional auch die Rechnungen selbst als Archiv und die Angebote (mit „gültig bis“ und Hinweisen) in die Angebotsliste.
- **Finanzen**
  - **Belege aus dem Postfach**: Rechnungsmails nach eigenen Regeln (Ordner wie im Mailprogramm, optional Absender und Betreff) automatisch abholen und als Ausgabe übernehmen; danach als gelesen markiert, nichts kommt doppelt.
  - **Ausgaben mit Belegen**: PDF-Rechnungen, Fotos (JPG, PNG, HEIC) und Kauf-Mails (.eml, .msg – z. B. von Beatport, iTunes/Apple, Amazon, Qobuz, Bandcamp) per Drag & Drop hochladen – auch ganze Mail-Ordner (Postfach-Export .mbox) oder Finder-Ordner mit Hunderten Mails auf einmal. Die App liest Lieferant, Datum, Betrag, Umsatzsteuer und die **gekauften Artikel** aus – bei **Fotos und Scans mit Texterkennung, vollständig lokal** – und schlägt anhand von Lieferant und Artikeln eine Kategorie vor; man prüft nur noch und übernimmt. Ein **Belege-Ordner** wird automatisch eingelesen (Home Assistant: `/share/belege`) – praktisch mit Scanner-Apps, Cloud-Ordnern oder Mail-Regeln. Wer **Paperless-ngx** nutzt, lässt die App einfach den Ordner lesen, in dem Paperless die Ausgaben ablegt. Die Originale bleiben unverändert gespeichert, doppelte Belege werden erkannt, Gelöschtes landet im **Papierkorb** und lässt sich wiederherstellen. Ausgaben ohne Beleg (z. B. Parkautomat) gehen mit Notiz. Privatanteil in Prozent (z. B. Handyvertrag).
  - **Belege in Dollar, Pfund und Franken**: Die App erkennt die Währung, rechnet zum Kurs der Europäischen Zentralbank vom Zahltag in Euro um und trägt den Betrag ins Feld ein – den Betrag vom Kontoauszug kann man jederzeit eintragen. Originalbetrag, Währung und Kurs stehen im Export.
  - **Beleg aufteilen**: Eine Rechnung mit Mischpult, Kabeln und etwas Privatem auf mehrere Kategorien verteilen – jeder Teil wird eine eigene Ausgabe mit demselben Beleg, eine Anschaffung kommt ins Anlagenverzeichnis.
  - **Beleg nachreichen**: Taucht der Beleg zu einer Ausgabe ohne Beleg doch noch auf, hängt man ihn an – kommt er per Mail oder Upload herein, schlägt die App die passende Ausgabe von selbst vor. Ausgaben mit „Beleg kommt noch“ (und Abo-Abbuchungen) erinnern auf der Startseite, per Benachrichtigung und beim Jahresabschluss.
  - **Bewirtung**: Geschäftsessen mit Anlass und bewirteten Personen – in der EÜR zählen 70 %, dazu ein Bewirtungsblatt als PDF zum Unterschreiben.
  - **Geschenke an Kunden**: mit Empfänger; die App zählt je Empfänger und Jahr mit und warnt beim Eintragen, wenn die 50-€-Grenze überschritten wird.
  - **Änderungsverlauf je Ausgabe**: wann sie angelegt, geändert, übernommen, gelöscht wurde und wann der Beleg kam.
  - **Garantie**: Bei Technik und Anschaffungen „Garantie bis“ eintragen – die App erinnert 30 Tage vorher und hat den Kaufbeleg mit einem Klick parat.
  - **Dein Stundenlohn**: Was je Auftritt nach Fahrtkosten pro Stunde übrig bleibt – mit Spielzeit aus der Rechnung, Fahrzeit aus der Route und Vorbereitung, Auf- und Abbau.
  - **Fahrten**: Zu jeder Rechnung wird automatisch die Hin- und Rückfahrt zum Veranstaltungsort erfasst – auf Wunsch mit Kilometern von OpenStreetMap, sonst von Hand. Pro Rechnung abwählbar, eigene Fahrten (z. B. zum Musikladen) lassen sich ergänzen. Mit Privatfahrzeug zählt die Kilometerpauschale (Standard 0,30 €/km).
  - **Anschaffungen & Abschreibung**: Geräte über 800 € netto werden über die Nutzungsdauer abgeschrieben (linear, monatsgenau; Computer im Kaufjahr voll). Anlagenverzeichnis mit Restwerten, Übernahme von Geräten aus Vorjahren und Verkauf/Ausscheiden.
  - **Übersicht** mit Einnahmen, Ausgaben und Gewinn des Jahres samt **Rücklage fürs Finanzamt** (nach der Steuer-Schätzung oder als fester Anteil vom Gewinn, mit monatlicher Erinnerung), Diagramm je Monat (auch als Tabelle) und Ausgaben nach Kategorie.
  - **Kleinunternehmer-Grenzen**: Die Übersicht zeigt, wie viel Umsatz im Jahr schon zusammengekommen ist – gemessen an den 25.000 € (entscheidet, ob man im nächsten Jahr noch Kleinunternehmer ist) und den 100.000 € (darüber sofort umsatzsteuerpflichtig), dazu den Vorjahresumsatz. Wird es knapp – auch mit offenen Rechnungen und den gebuchten Feiern aus Verträgen und angenommenen Angeboten –, warnen Übersicht, Startseite und Checkliste.
  - **Umsatzsteuer**: Den Umstieg von der Kleinunternehmerregelung zum 1.1. vormerken (die App stellt dann selbst um) und ohne Kleinunternehmerregelung die Zahlen für die **Umsatzsteuer-Voranmeldung** je Monat oder Quartal zum Abtippen in ELSTER.
  - **E-Rechnungen empfangen**: XRechnung und ZUGFeRD/Factur-X aus XML, PDF oder Mail lesen – mit Lesefassung, Original und Warnungen (eigene Rechnung, Gutschrift, Fremdwährung, doppelt).
  - **EÜR & Export**: Einnahmen-Überschuss-Rechnung nach Zahlungseingang und -ausgang mit Vorschlag für die Zeilen der Anlage EÜR, Checkliste vor der Steuererklärung (ungeprüfte Belege, fehlende Bezahlt-Daten, fehlende Kilometer, doppelt bezahlte Ausgaben, Sicherung …) und ein ZIP für den Steuerberater mit allen Tabellen, Rechnungen und Belegen. Sonstige Einnahmen ohne Rechnung (z. B. Verkauf eines alten Geräts) lassen sich ergänzen.
  - **Export für die Betriebsprüfung**: alle Daten eines Jahres als Tabellen mit Beschreibung (index.xml nach dem Beschreibungsstandard für die Datenträgerüberlassung), dazu Rechnungen und Belege – so, wie das Finanzamt sie bei einer Prüfung anfordert.
  - **Verfahrensdokumentation** (GoBD): Die App beschreibt aus deinen Einstellungen, wie du Belege erfasst, aufbewahrst und sicherst – als PDF und in den Unterlagen; erlaubt das Wegwerfen von Papierbelegen nach dem Scannen.
  - **Steuer-Fristen**: Erinnerung an die Steuererklärung und – nur wenn gewählt – an Vorauszahlungen (Einkommensteuer, Gewerbesteuer) und die Umsatzsteuer-Voranmeldung, auf der Startseite und als Benachrichtigung.
  - **Steuerbescheide**: Einkommensteuerbescheid eintragen oder hochladen, Vergleich mit EÜR und Schätzung, neue Vorauszahlungen übernehmen, Erinnerung an Einspruchsfrist und Nachzahlung.
  - **Jahresend-Check** ab November: was eine Anschaffung noch in diesem Jahr spart und was erst im neuen Jahr zählt.
  - **Eigenbeleg**: Ersatzbeleg mit Unterschrift für Ausgaben ohne Quittung.
  - **DATEV-Export**: Buchungsstapel (SKR 03 oder 04), den der Steuerberater direkt in DATEV einliest – mit Vorschau jeder Buchung und auf Wunsch mit allen Belegen.
  - **An den Steuerberater senden**: Export oder DATEV-Stapel mit einem Klick über das eigene Postfach – ist der Anhang zu groß, fragt die App, ob sie ohne die Belege senden soll.
  - **Abos**: Musikpool, DJ-Software & Co. einmal anlegen – wöchentlich bis alle paar Jahre oder im eigenen Rhythmus. Fällige Abbuchungen erscheinen zum Bestätigen; kommt die Rechnung als Mail oder PDF, hängt die App sie an, statt doppelt zu buchen. Preisänderungen ab einem Datum, Kündigung mit Enddatum, 10-Tage-Regel automatisch. Mit Mindestlaufzeit und Kündigungsfrist erinnert die App rechtzeitig, bevor sich ein Abo verlängert.
  - **Aufbewahrungsfristen**: Je Jahr, bis wann Rechnungen und Belege (8 Jahre) und EÜR samt Abschluss (10 Jahre) aufzuheben sind. Sind alle Fristen eines Jahres abgelaufen, räumt **Jahr aufräumen** es nach einer Sicherung auf. Dazu **alte Kundendaten löschen (DSGVO)**: Kunden ohne Rechnung und ohne Auftrag seit über 10 Jahren.
  - **Datenschutz-Vorlagen** (Einstellungen → Datenschutz): Datenschutzhinweis für Kunden (Art. 13, auf Wunsch als Anhang an Angebote und Verträge) und Verzeichnis der Verarbeitungstätigkeiten (Art. 30) – beide aus den Einstellungen geschrieben.
  - **Jahr abschließen**: Ein fertiges Jahr in drei Schritten prüfen, kontrollieren und abschließen. Die App legt ein Paket mit Abschlussblatt und Prüfsumme ab und sperrt das Jahr gegen Änderungen – ansehen, herunterladen und erneut verschicken geht weiter. Ein Jahr wird nie von selbst gesperrt; wieder öffnen geht mit Begründung. Kleinunternehmer und Fahrzeug gelten je Jahr.
- **Unterlagen** (Menü Dokumente): Gewerbeanmeldung, Bescheide vom Finanzamt, Versicherungen, GEMA & KSK, Ausweise und Nachweise als PDF oder Foto ablegen – nach Bereichen, mit Suche, Papierkorb und Datensicherung. Mit „gültig bis / Frist“ erinnert die App 30 Tage vorher.
- **Stammdaten** für Kunden, Rechnungsposten und Zahlungsbedingungen.
- **Handbuch in der App** (⚙ Einstellungen → Über die App): diese Anleitung mit Bildern und Suche – auch ohne Internet. Kleine **„i“** neben vielen Funktionen erklären kurz, was sie tun, und springen auf Wunsch an die passende Stelle im Handbuch.
- **Benachrichtigungen**: einmal am Tag eine kurze Meldung mit dem, was neu ansteht – überfällige Rechnungen, Verträge, die nicht unterschrieben zurück sind, Angebote zum Nachfragen, fehlende Belege, Kündigungsfristen von Abos, ablaufende Garantien, Fristen von Unterlagen, fällige Sicherung; neue Belege aus dem Postfach sofort. In Home Assistant an der Glocke in der Seitenleiste, in der Desktop-Version als Mitteilung von Windows bzw. macOS – bewusst nicht aufs Handy.
- **Schnellsuche** (Lupe oder Strg/⌘ + K) über Rechnungen, Angebote, Kunden, Belege, Unterlagen und Seiten – auch über den Text auf den Belegen (z. B. eine Seriennummer) – – für den Einstieg ein **Einrichtungs-Assistent**, der beim ersten Öffnen Absender, Steuer, Bank, Nummern und Aussehen abfragt, und ein **Rundgang** durch die App (beides jederzeit wiederholbar).
- **Prüfung im Hintergrund**: Jede Sicherung wird gleich nach dem Anlegen geprüft, einmal pro Woche und nach jedem Update auch die Daten (fehlende Belege, Beträge, Datenbank) und der Speicher. Alte automatische Sicherungen räumt die App selbst auf; gemeldet wird nur, wenn etwas nicht stimmt. Nach einem Update zeigt **Was ist neu?** einmal kurz die Neuerungen.
- **Verschlüsselte Sicherungen**: Mit einem Sicherungs-Passwort sind alle Sicherungen verschlüsselt – auch die automatische Tagessicherung der Desktop-Version, ohne dass man dafür etwas eingibt. Auf Wunsch landet jeden Tag eine verschlüsselte Komplettsicherung in einem Cloud-Ordner (Nextcloud, iCloud Drive, OneDrive, NAS).
- Helles und dunkles Design (folgt der Geräteeinstellung, umschaltbar unten in der Seitenleiste bzw. oben rechts) mit wählbarer Akzentfarbe (Neon-Grün, Gold, Violett, Blau unter ⚙ Einstellungen → Über die App); die Menüleiste links lässt sich mit dem Knopf neben dem Logo ein- und ausklappen (sonst je nach Fensterbreite), nutzbar am Computer, Tablet und Handy – auf dem Handy mit Menüleiste unten in Daumenreichweite.

## Bedienung

Oben in der Kopfzeile gibt es auf jeder Seite das Menü: **Start**, **Rechnungen** (Neue Rechnung, Rechnungen), **Angebote** (Neues Angebot, Angebote), **Dokumente** (Neuer Vertrag, Verträge, Vertragsvorlage), **Finanzen** (Übersicht, Ausgaben, Fahrten, Anschaffungen, EÜR & Export) und **Stammdaten** (Kunden, Rechnungsposten, Zahlungsbedingungen).

Auf dem **Handy** wandert das Menü nach unten in Daumenreichweite: **Start, Rechnungen, Angebote, Finanzen, Mehr** – ein Tipp öffnet die Unterpunkte (unter „Mehr“ Dokumente, Stammdaten und Hell/Dunkel). Oben bleiben Suche und ⚙ Einstellungen.

<p><img src="docs/bilder/handy-start.png" alt="Screenshot: Startseite auf dem Handy" width="260"> <img src="docs/bilder/handy-menue.png" alt="Screenshot: Menü auf dem Handy" width="260"></p>


### Schnelleinstieg-Video

In zweieinhalb Minuten von der Einrichtung bis zur EÜR: Einrichtung beim ersten Start, Preiskalkulator und Schnell-Angebot, Rechnung mit Preis-Spickzettel, Ausgaben, Finanzen und Export für den Steuerberater – mit Untertiteln, ohne Ton, alle Daten erfunden.

[![Schnelleinstieg-Video: DJ Office Studio in zweieinhalb Minuten](docs/bilder/schnelleinstieg-video.png)](https://djmalte96.github.io/dj-office-studio/)

**[▶ Video ansehen](https://djmalte96.github.io/dj-office-studio/)** (2½ Minuten, läuft im Browser)

### Video-Tutorial

Das ganze Programm Kapitel für Kapitel – mit Sprecher und Untertiteln: Einrichtung, Rundgang, Kunden und Rechnungsposten, Preiskalkulator, Angebote, Verträge mit Unterschrift, Rechnungen, Zahlungen und Mahnungen, Ausgaben und Belege, Anschaffungen und Fahrten, Finanzen und Steuer, EÜR und Export, Unterlagen, Einstellungen und Sicherung, Handy und Hilfe. Unter dem Video lässt sich jedes Kapitel direkt anspringen. Alle Daten sind erfunden.

[![Video-Tutorial: das ganze Programm in Kapiteln](docs/bilder/tutorial-video.png)](https://djmalte96.github.io/dj-office-studio/#tutorial)

**[▶ Tutorial ansehen](https://djmalte96.github.io/dj-office-studio/#tutorial)** (mit Kapiteln, läuft im Browser)

### Einrichtung beim ersten Start

Nach der Installation führt beim ersten Öffnen ein kurzer Assistent durch die wichtigsten Einstellungen – ein Schritt nach dem anderen, gespeichert wird jeweils beim **Weiter**:

1. **Willkommen** mit dem Hinweis „Nutzung ohne Gewähr“ zum Bestätigen
2. **Absender**: Name, Anschrift, Telefon, Ort vor dem Datum (wird aus PLZ und Ort vorgeschlagen)
3. **Steuer**: Kleinunternehmer oder mit Umsatzsteuer, Steuernummer bzw. USt-IdNr.
4. **Bank**: IBAN (wird sofort geprüft), BIC, GiroCode
5. **Nummern**: nächste Rechnungs- und Angebotsnummer – wer schon Rechnungen geschrieben hat, zählt einfach weiter –, Präfix und Jahr mit Vorschau, Gültigkeit von Angeboten
6. **Aussehen** der PDFs mit Vorschau
7. **Fahrten**: Fahrzeug, Kilometersatz, Startadresse
8. **Ablage**: Ordner für PDF-Kopien, Paperless
9. **Zusammenfassung** – danach auf Wunsch gleich der Rundgang

Jeder Schritt lässt sich überspringen, ✕ oder Esc schließt den Assistenten; was bis dahin eingetragen ist, bleibt gespeichert. Fehlt noch etwas für vollständige Rechnungen, sagt es die Zusammenfassung (und weiter der Hinweis oben auf der Startseite). Bestehende Installationen sehen den Assistenten nach einem Update nicht. Wiederholen: ⚙ Einstellungen → Über die App → **Einrichtung wiederholen** – die gespeicherten Werte sind dann schon eingetragen. E-Mail-Versand, Postfach und Cloud-Sicherung richtet man bei Bedarf direkt in den Einstellungen ein.

![Screenshot: Einrichtungs-Assistent](docs/bilder/einrichtung.png)

### Rundgang

Beim allerersten Start (nach der Einrichtung) bietet die App einen kurzen Rundgang an (ca. zwei Minuten, 13 Schritte). Der jeweilige Bereich wird hervorgehoben, die App wechselt selbst auf die passende Seite; Weiter/Zurück per Knopf oder Pfeiltasten, Esc beendet. Wiederholen: ⚙ Einstellungen → ganz unten **Rundgang starten**.

![Screenshot: Rundgang](docs/bilder/rundgang.png)

### Schnellsuche

Die Lupe unten in der Menüleiste (am Handy oben rechts) oder **Strg + K** (Mac: **⌘ + K**) öffnet die Suche über Rechnungen, Angebote, Kunden, Belege, Unterlagen und Seiten. Gesucht wird in Namen, Orten, Nummern, Texten, Daten und Beträgen; mehrere Wörter grenzen ein („eva hochzeit“). Mit ↑ ↓ auswählen, Enter öffnet den Treffer direkt.

Ab drei Zeichen sucht die App auch im **Text auf den Belegen** – in PDFs, Mails samt PDF-Anhang, E-Rechnungen und (nach der Texterkennung) Fotos. So findet „kopfhörer“ die Rechnung, auf der der Kopfhörer steht, oder eine Seriennummer den Kaufbeleg. Diese Treffer stehen unter **Steht auf dem Beleg**, mit der Fundstelle. Belege von vor 1.19 liest die App beim ersten Suchen einmal im Hintergrund nach.

![Screenshot: Schnellsuche](docs/bilder/suche.png)

### Start

Die Startseite öffnet sich beim Aufruf; ein Klick auf das Logo führt zurück.

- **Oben:** Begrüßung, die Schnellknöpfe **Neue Rechnung**, **Neues Angebot**, **Beleg hochladen** und darunter **Heute wichtig** – eine Zeile je Punkt (z. B. „2 Rechnungen überfällig“, „1 Abo fällig“, „1 Beleg zu prüfen“), ein Klick führt hin. Rot steht, was drängt. Ist nichts zu tun: „Alles erledigt“ mit dem nächsten Termin.
- **Deine Feiern** (seit 1.30): jede Feier der nächsten sechs Wochen – und vergangene, bei denen noch etwas offen ist – als eine Zeile mit ihrem Weg: **Angebot → Vertrag → Rechnung → Bezahlt**. Ein Haken heißt erledigt, **grün** ist der nächste Schritt (z. B. „Wartet auf Unterschrift“, „Jetzt schreiben“), **rot** ist zu spät (z. B. „Keine Antwort seit 12 Tagen“, „8 Tage überfällig“). Ein Klick auf die Feier öffnet die Kundenakte. Ist bei einer Feier alles erledigt, verschwindet sie; gibt es keine Feier, fällt der Abschnitt weg. Am Handy zeigt jede Zeile nur den nächsten Schritt.
- **Demnächst:** die nächsten Termine ab morgen – fällige Rechnungen, Abo-Abbuchungen, ablaufende Angebote, Sicherung. Ist viel los, als Leiste der nächsten 14 Tage (ein Klick auf einen Tag zeigt die Einzelheiten).
- **Pinnwand:** **Geld kommt rein** (offene Rechnungen mit Zahlungserinnerung/Mahnung, QR-Code, ✓ Bezahlt; eine Anzahlung, die 14 Tage vor der Feier noch offen ist, rückt nach vorn – mit „Feier in … Tagen“, Zahlungserinnerung und WhatsApp, oben steht dazu „Anzahlung … offen“), **Geld geht raus** (fällige Abos, ungeprüfte Belege, nächste Abbuchungen), **Angebote** (→ Rechnung, Ansehen, Abgelehnt). Leere Spalten fallen weg.
- **Dein Jahr:** Rechnungen geschrieben, Schnitt je Rechnung, stärkster Monat, Kunden, Gewinn bisher.
- **Statuszeile:** Datensicherung (mit **Jetzt sichern**), Kleinunternehmer-Grenze, ggf. „Jahr abschließen“. Alle Bereiche der App erreicht man über das Menü.

![Screenshot: Startseite](docs/bilder/startseite.png)

### Nachfragen

Bleibt ein Angebot ohne Antwort (Standard 7 Tage nach dem Versand, einstellbar unter ⚙ Einstellungen → Nummern & Fristen, 0 = nie), steht unter „Heute wichtig“ „✉ Angebote nachfragen“ und an der Karte **Nachfragen**. Der Dialog hat eine fertige Mail (Vorlage unter den Textvorlagen), auf Wunsch mit dem Angebot im Anhang. Wer lieber anruft oder per WhatsApp schreibt, kopiert den Text oder vermerkt die Nachfrage von Hand. Erinnert wird einmal pro Angebot.

![Screenshot: Nachfrage zum Angebot](docs/bilder/nachfrage.png)

### Neue Rechnung

Kundennamen eintippen und einen Vorschlag übernehmen (oder neue Adresse eingeben). Pro Position einen Rechnungsposten wählen, von/bis eintragen, Lieferdatum und Preis ergänzen. Zahlungsbedingung wählen, dann **PDF-Vorschau** oder **Rechnung speichern & PDF öffnen**. Gespeichert wird eine Rechnung nur mit den Pflichtangaben: vollständige Anschrift des Kunden (Straße, PLZ, Ort) und ein Lieferdatum bei jeder Position. Die PDF-Vorschau geht auch ohne, Angebote sind davon ausgenommen. Mit dem Kopieren-Symbol bei einer Rechnung oder einem Angebot startet man einen neuen Beleg mit denselben Angaben.

### Anfahrt

**＋ Anfahrt** neben „Position hinzufügen“ rechnet die Anfahrt zum Veranstaltungsort als eigene Position, z. B. **Anfahrt Eichdorf – 2 × 38 km à 0,50 €**. Die Entfernung kommt aus OpenStreetMap, wenn das unter ⚙ Einstellungen → Fahrten eingeschaltet ist – sonst trägst du sie im Fenster selbst ein. Preis je Kilometer (Standard 0,50 €), **Freikilometer** (z. B. die ersten 20 km frei) und ob Hin- und Rückfahrt zählen, stellst du im **Preiskalkulator** ein (Angebote → Preiskalkulator, je Jahr – es gilt das Jahr der Feier). Das ist der Preis für den Kunden – die Kilometerpauschale für deine EÜR bleibt davon unberührt.

### Belege auf Englisch

Für Kunden aus dem Ausland oder internationale Firmen gibt es im Editor unter **Sprache des Belegs** „English“. Dann sind PDF und E-Mail auf Englisch: Invoice / Quotation, Datum wie „22 November 2026“, Beträge wie „EUR 1,200.00“, der Kleinunternehmer-Hinweis und die Zahlungsbedingung („Please transfer the amount within 8 days …“). Aus den Rechnungsposten wird z. B. „DJ – Wedding – 17:00 to 2:00“; eigene Texte und Hinweise schreibst du selbst auf Englisch. Rechnung aus einem englischen Angebot, Stornorechnung, Zahlungserinnerung und Mahnungen bleiben englisch.

### Termin schon belegt?

Sobald bei einer Position das Datum der Feier steht, schaut die App nach, ob du an diesem Tag schon gebucht bist – durch einen verschickten oder unterschriebenen Vertrag, ein angenommenes Angebot oder eine Rechnung eines **anderen** Kunden. Dann steht über den Positionen ein gelber Hinweis, z. B. **⚠ Am Sa., 12.06.2027 bist du schon gebucht: Hochzeit – Anna Muster (Vertrag V003, unterschrieben)**. Dasselbe gilt im Vertrag beim Datum. Es ist nur ein Hinweis – zwei Auftritte an einem Tag (nachmittags und abends) gehen weiterhin. Angebot, Vertrag und Rechnung desselben Kunden sind dieselbe Feier und lösen keine Warnung aus; offene Angebote und Vertragsentwürfe zählen noch nicht als gebucht.

### Nachlass

Unter den Positionen fügt **＋ Nachlass** eine Zeile hinzu: Wert eintragen, **%** oder **€** wählen und eine Bezeichnung (z. B. „Stammkundenrabatt“ oder „Freitagsrabatt“). Der Betrag wird von den übrigen Positionen abgezogen und erscheint auf Angebot und Rechnung als eigene Zeile, z. B. „Stammkundenrabatt 10 %  −120,00 €“. Mit Umsatzsteuer wird vom Nettobetrag abgezogen; eine Anzahlung wird bei der Schlussrechnung weiterhin extra abgezogen. Wird aus dem Angebot eine Rechnung, kommt der Nachlass mit.

![Screenshot: Nachlass](docs/bilder/nachlass.png)

### Zuschläge für besondere Termine

Im **Preiskalkulator** (Angebote → Preiskalkulator) legst du je Jahr fest, wann ein Aufschlag fällig ist – es gilt das Jahr der Feier:

- **an einem Tag** – z. B. Silvester (31.12.) +50 % oder Heiligabend (24.12.) +30 %,
- **an gesetzlichen Feiertagen** – bundesweit oder mit den Feiertagen deines Bundeslands (z. B. Fronleichnam in Bayern),
- **jeden …** Wochentag – z. B. Sonntag +15 %.

**Beispiele einfügen** schlägt Silvester, Heiligabend und Feiertage vor; Namen und Prozente sind frei änderbar. Trägst du danach im Angebot oder in der Rechnung den **Tag der Feier** ein, kommt der passende Zuschlag als eigene Zeile dazu, z. B. „Zuschlag Silvester (31.12.) 50 %  +450,00 €“. Der Betrag richtet sich nach den übrigen Positionen und rechnet beim Ändern der Preise mit; ein **Nachlass** gilt auch auf den Zuschlag. Passen mehrere Regeln, gilt die mit dem höchsten Zuschlag – addiert wird nichts. Mit **✕** entfernst du den Zuschlag; für diesen Tag schlägt die App ihn dann nicht wieder vor. Änderst du den Tag, passt sich der Zuschlag an oder verschwindet. Bereits geschriebene Angebote und Rechnungen ändern sich nicht; wird aus dem Angebot eine Rechnung, kommt der Zuschlag mit.

![Screenshot: Zuschläge im Preiskalkulator](docs/bilder/zuschlaege.png)

![Screenshot: Angebot mit Zuschlag für Silvester](docs/bilder/zuschlag-angebot.png)

### Preiskalkulator

Unter **Angebote → Preiskalkulator** steht deine Preisliste – nur für dich, Kunden sehen sie nicht. Oben wählst du das **Jahr**; es gilt immer das **Jahr der Feier**: Eine Hochzeit im Juni 2027 bekommt die Preise 2027, auch wenn du das Angebot schon 2026 schreibst. Gibt es für ein Jahr keine eigene Liste, gilt die des letzten Jahres davor. Gespeichert wird beim Tippen.

**Neue Preise ab einem Monat deiner Wahl:** Neben den Jahren stellst du ein, ab wann die neuen Preise gelten (Standard: Januar). Bei **März** gilt die Liste 2027 vom 1. März 2027 bis 29. Februar 2028 – eine Feier im Februar 2028 bekommt noch die Preise 2027. Danach richten sich Preisvorschlag, Extras, Anfahrt, Überstunden, Zuschläge und das Schnell-Angebot; das Preisblatt zeigt dann „Gültig 01.03.2027 – 29.02.2028“.

- **Leistungen** mit Preisart:
  - **Grundpreis + Überstunden** – z. B. Hochzeit 900 € inkl. 6 Std., jede weitere Stunde 90 €,
  - **Stundenweise** – z. B. 85 € je Std., mindestens 3 Std.,
  - **Pauschal (egal wie lange)** – z. B. Kofferjob 350 € oder Trauung 400 €, ohne Stunden.

  Daneben stehen ein Beispiel („8 Std. = 1.080 €“), der Preis aus dem Vorjahr und was du laut deinen Rechnungen **bisher im Schnitt** genommen hast. Eine Leistung gehört zum gleichnamigen Rechnungsposten – heißt er anders, wählst du ihn unter dem Namen aus.
- **Extras** – z. B. Lichtpaket, zweites Funkmikrofon oder Nebelmaschine, pauschal oder je Stunde. „Als Wahl-Position“ stehen sie im Angebot zum Ankreuzen.
- **Zuschläge für besondere Termine** und **Anfahrt** (Preis je km, Freikilometer, hin und zurück) – siehe [Zuschläge](#zuschläge-für-besondere-termine) und [Anfahrt](#anfahrt).

**＋ 2028** legt das nächste Jahr als Kopie an – auf Wunsch mit Preiserhöhung, z. B. „alle Preise um 5 % erhöhen und auf volle 5 € runden“. Zuschläge und Anfahrt werden übernommen, wie sie sind; danach änderst du jeden Preis einzeln.

**Im Angebot und in der Rechnung:** Wählst du einen Rechnungsposten und trägst die Uhrzeiten ein, setzt die App den Preis aus der Liste des Jahres der Feier ein, z. B. Hochzeit 17:00–1:00 Uhr = 8 Std. → 1.080 €. Einen selbst eingetragenen Preis überschreibt sie nicht; der Preis-Spickzettel zeigt die Liste trotzdem zum Übernehmen an. **＋ Extra** neben „＋ Anfahrt“ fügt ein Extra hinzu (je Stunde gerechnet mit der Dauer der Feier). In einer Rechnung aus einem Angebot oder Vertrag trägst du bei **Länger gespielt? bis …** das tatsächliche Ende ein; **＋ Überstunden** fügt dann z. B. „Überstunden – 1,5 weitere Stunden (bis 2:15 Uhr) à 90,00 €“ hinzu – angefangene halbe Stunden zählen voll, die Zeile lässt sich ändern oder mit ✕ entfernen.

Bereits geschriebene Angebote, Verträge und Rechnungen ändern sich nie, wenn du Preise anpasst – die Liste macht nur Vorschläge.

**Veraltete Preise:** Machst du aus einem offenen Angebot eine Rechnung oder einen Vertrag und gilt für die Feier inzwischen eine neuere Preisliste als im Jahr des Angebots, weist die App kurz darauf hin, wenn der Preis deutlich abweicht (ab 5 % und 20 €) – z. B. „Hochzeit: im Angebot 900,00 €, laut Preisliste 2027 1.000,00 €“. Übernommen werden trotzdem die Preise aus dem Angebot, so wie der Kunde es bekommen hat; ändern kannst du sie danach noch.

![Screenshot: Preiskalkulator](docs/bilder/preiskalkulator.png)

### Schnell-Angebot

**⚡ Schnell-Angebot** (unter Angebote und im Preiskalkulator, sobald die Preisliste Leistungen hat) macht ein Angebot in wenigen Klicks: **Tag der Feier** eintragen, **Leistung** wählen, Uhrzeiten angeben (das Ende schlägt die App aus den Stunden der Liste vor; bei Pauschal entfällt es) und **Extras** ankreuzen. Darunter steht sofort die Rechnung: Leistung, Extras, ein passender Zuschlag (z. B. Silvester 50 %) und die Summe; Extras „als Wahl-Position“ stehen zur Wahl daneben. **Angebot erstellen** öffnet das fertige Angebot im Editor – du trägst nur noch Kunde und Ort ein (dann auch **＋ Anfahrt**) und speicherst.

![Screenshot: Schnell-Angebot](docs/bilder/schnell-angebot.png)

### Preisblatt für Kunden

**📄 Preisblatt für Kunden …** im Preiskalkulator macht aus der Preisliste des gewählten Jahres ein PDF zum Verschicken – im Aussehen deiner Rechnungen (beim Stil „Bisher“ im Stil „Klassisch“). Du hakst an, welche Leistungen und Extras draufkommen und ob Zuschläge und Anfahrt dabei sind, und kannst Überschrift und einen Hinweis unten (z. B. Frühbucher-Rabatt) ändern. Die Preise stehen als lesbarer Text da: „ab 890 € – inklusive 6 Stunden, jede weitere Stunde 90 €“, „95 € / Std. – mindestens 4 Stunden“, „250 € – pauschal – unabhängig von der Dauer“. Als Kleinunternehmer steht darunter, dass es Endpreise sind, sonst „zzgl. 19 % Umsatzsteuer“. Der Preiskalkulator selbst – mit Vorjahrespreisen und Schnitt – bleibt privat.

![Screenshot: Preisblatt – Auswahl](docs/bilder/preisblatt-auswahl.png)

![Screenshot: Preisblatt als PDF](docs/bilder/preisblatt.png)

### Preis-Spickzettel

Sobald eine Position einen Rechnungsposten hat, steht darunter, was du dafür bisher genommen hast – wie oft, zuletzt, im Schnitt, von–bis und pro Stunde (mit Uhrzeiten auch ein Vorschlag für die eingetragene Dauer). Ist der Kunde schon bekannt, steht dabei, was er zuletzt gezahlt hat. Ein Klick auf einen Betrag übernimmt ihn als Preis.

![Screenshot: Preis-Spickzettel](docs/bilder/spickzettel.png)

### Anzahlung

Unter den Positionen steht **Art der Rechnung**. Normalerweise bleibt es bei **Normale Rechnung**. Für eine Anzahlung erst die Leistung mit dem vereinbarten Gesamtpreis eintragen und dann **Anzahlungsrechnung** wählen – daraus wird eine Position „Anzahlung 30 % für …“; Prozent oder festen Betrag daneben anpassen (der letzte Wert wird gemerkt). **Normale Rechnung** holt die Positionen zurück. Nach der Feier **Schlussrechnung** wählen: Die Anzahlungsrechnungen des Kunden stehen zum Anhaken da und werden als Minus-Zeile abgezogen, der Gesamtbetrag ist der Rest. Kam die Anzahlung aus einem Angebot, macht **→ Schlussrechnung** in der Angebotsliste bzw. der Hinweis auf der Startseite das von selbst.

Ist eine Anzahlungsrechnung **14 Tage vor der Feier** (Leistungsdatum) noch nicht bezahlt, erinnert die Startseite daran – drei Tage vorher in Rot – und auf Wunsch eine Benachrichtigung. Auf der Karte erstellt **Zahlungserinnerung** eine freundliche Erinnerung, **WhatsApp** schickt sie gleich per WhatsApp.

![Screenshot: Anzahlungsrechnung](docs/bilder/anzahlung.png)

### Datum eingeben

Alle Datumsfelder nehmen das Datum einfach getippt an – `7.10.2019`, `07.10.19` oder `07102019`; ohne Jahr (`7.10.`) gilt das aktuelle Jahr. Das Kalender-Symbol im Feld öffnet einen Kalender.

### Rechnungen

Oben die offenen Rechnungen mit Restzeit. Ist eine Rechnung bezahlt, Haken setzen – sie wandert ins Archiv. Bei überfälligen Rechnungen erzeugt der grüne Button die nächste Stufe (Zahlungserinnerung → 1. Mahnung → 2. Mahnung) als PDF. Ab der 1. Mahnung lassen sich auf Wunsch **Verzugszinsen** dazurechnen (§ 288 BGB): Basiszinssatz (ändert sich zum 1. Januar und 1. Juli – bei der Bundesbank nachsehen; die App merkt sich den zuletzt verwendeten) plus 5 Prozentpunkte, bei Unternehmen plus 9 Prozentpunkte und 40 € Pauschale. Gezählt wird ab dem Tag nach der Frist aus der Zahlungserinnerung; die Mahnung zeigt Zinsen, Pauschale und den neuen Gesamtbetrag (auch im QR-Code). Zahlt der Kunde Zinsen oder Pauschale, trägst du sie unter Finanzen → EÜR als sonstige Einnahme ein.

**Teilzahlungen:** Zahlt ein Kunde in Raten oder erst einen Teil, trägt **€** bei der offenen Rechnung (bzw. **€ Teilzahlung** auf der Startseite) Betrag, Datum und eine Notiz ein. Die Rechnung zeigt dann „noch … offen“ mit Balken; ist alles da, wird sie von selbst abgehakt (Bezahlt-Datum = letzte Zahlung). In der EÜR, bei der Kleinunternehmer-Grenze und im Export zählt jede Zahlung im Jahr ihres Eingangs. Zahlungserinnerung, Mahnung, Verzugszinsen und QR-Code beziehen sich nur noch auf den offenen Rest. Eine falsch eingetragene Zahlung lässt sich im selben Fenster wieder entfernen – außer in einem abgeschlossenen Jahr. Wird eine angezahlte Rechnung storniert, gilt nur das Gezahlte als erstattet. 🔒 schreibt eine Rechnung fest, ✕ löscht sie bzw. storniert sie, wenn sie schon festgeschrieben ist. Im Archiv stehen bezahlte und stornierte Rechnungen; dort lassen sich Rechnungen auch stornieren.

![Screenshot: Rechnungen](docs/bilder/rechnungen.png)

### Fällig nach der Feier

Viele zahlen erst nach der Feier. Dafür gibt es die Zahlungsbedingung **„7 Tage nach der Feier“** („Bitte den Betrag bis spätestens 7 Tage nach der Veranstaltung … überweisen.“) – bei neuen Installationen und nach dem Update auf 1.21 unter Stammdaten → Zahlungsbedingungen. Steht in einer Zahlungsbedingung „… Tage nach der Veranstaltung“ (oder „nach der Feier“, „nach der Hochzeit“), zählt die Frist ab dem **Tag der Feier** (bei mehreren Tagen ab dem letzten) – oder ab dem Rechnungsdatum, wenn die Rechnung erst danach geschrieben wird. So kannst du die Rechnung schon Wochen vorher schicken, und nichts wird zu früh überfällig: Restzeit, Startseite, Benachrichtigungen, Zahlungserinnerung, Mahnungen, E-Rechnung und der Platzhalter `{faellig}` rechnen alle damit. Im PDF steht das ausgerechnete Datum dahinter, z. B. „… nach der Veranstaltung … überweisen. (bis 27.06.2027)“. Die Zahl der Tage lässt sich in der Zahlungsbedingung ändern.

### Änderungsverlauf

Der Uhr-Knopf an jeder Rechnung (offen und im Archiv) zeigt den **Verlauf**: angelegt (auch „aus einem Angebot“ oder „aus einer PDF importiert“), geändert – mit dem, was sich geändert hat, z. B. „„DJ – Hochzeit“: Preis 900,00 € → 950,00 €“ –, festgeschrieben, per E-Mail oder WhatsApp verschickt (an wen), Zahlungserinnerung und Mahnungen, Teilzahlungen, bezahlt bzw. wieder offen, an Paperless übertragen, storniert. Der Verlauf lässt sich nicht bearbeiten und ist in der Datensicherung enthalten.

Für Rechnungen aus der Zeit vor Version 1.21 setzt die App den Verlauf aus dem zusammen, was sie schon weiß (Anlegen, Versand, Mahnungen, Zahlungen, Paperless, Storno); diese Einträge sind als **nachträglich ermittelt** markiert. Seit 1.21 schreibt sie jede Änderung direkt mit.

![Screenshot: Änderungsverlauf](docs/bilder/verlauf.png)

### E-Rechnung schreiben

Firmen und Vereine brauchen für ihre Buchhaltung zunehmend **E-Rechnungen**. Mit dem Haken **E-Rechnung (ZUGFeRD)** im Editor bekommt das Rechnungs-PDF zusätzlich die maschinenlesbare Rechnung (Factur-X/ZUGFeRD, Profil EN 16931) eingebettet – das PDF sieht aus wie immer, Buchhaltungsprogramme lesen die Daten direkt ein. Bei Kunden, deren Name nach Firma oder Verein aussieht (GmbH, e. V., Verein, Schule …), ist der Haken schon gesetzt; für Privatkunden ist er nicht nötig. Anzahlungs-, Schluss- und Stornorechnungen werden passend gekennzeichnet; als Kleinunternehmer steht der Hinweis auf § 19 UStG auch in den Daten.

Für eine E-Rechnung braucht es die **Steuernummer** (oder USt-IdNr.) unter ⚙ Einstellungen – fehlt etwas, sagt die App beim Speichern, was. In den Listen sind E-Rechnungen mit einem kleinen **E** gekennzeichnet.

![Screenshot: E-Rechnung im Editor](docs/bilder/erechnung.png)

### XRechnung für Behörden

Spielst du für eine **Stadt, Gemeinde, Schule oder ein Amt**, verlangen die meist eine **XRechnung** – eine reine XML-Datei – und die **Leitweg-ID**, unter der sie Rechnungen annehmen (steht im Auftrag oder in der Bestellung, z. B. `04011000-1234512345-06`). Mit Haken bei **E-Rechnung** erscheint im Editor das Feld **Leitweg-ID**:

- Die App prüft das Format und die **Prüfziffer** und merkt sich die Leitweg-ID **beim Kunden** (auch unter Stammdaten → Kunden). Bei Kunden, deren Name nach Behörde aussieht (Stadt, Gemeinde, Landkreis, Amt …), ist der E-Rechnungs-Haken schon gesetzt.
- Mit Leitweg-ID entsteht zusätzlich eine **XRechnung 3.0** (Syntax CII). Beim **Versand per Mail** hängt sie neben dem PDF als `…_XRechnung.xml` an; im Editor lädt **⇩ XRechnung (XML) herunterladen** sie herunter, z. B. für ein Rechnungsportal. Die Leitweg-ID steht auch in der ZUGFeRD-Rechnung im PDF.
- Für die XRechnung braucht es **Telefon und E-Mail** im Absender, die IBAN und die PLZ des Kunden – fehlt etwas, sagt die App beim Speichern, was.

Die XRechnungen der App sind mit den offiziellen Prüfregeln (KoSIT XRechnung 3.0.2 und EN 16931) getestet. Ob eine Behörde die Rechnung per Mail annimmt oder nur über ihr Portal (z. B. ZRE, OZG-RE), steht im Auftrag.

![Screenshot: XRechnung im Editor](docs/bilder/xrechnung.png)

### Versenden

Der Briefumschlag an jeder Rechnung und jedem Angebot (auch im Editor nach dem Speichern: **Senden**) öffnet den Versand-Dialog. Empfänger, Betreff und Text sind vorausgefüllt und lassen sich ändern; bei einer Rechnung mit Mahnung wird standardmäßig die letzte Mahnung samt Rechnung verschickt. Fehlt beim Kunden noch die E-Mail-Adresse, kann sie direkt mitgespeichert werden. Wer lieber über einen anderen Messenger schickt, lädt das PDF unten im Dialog herunter (auf dem Handy bzw. über HTTPS gibt es zusätzlich **Teilen …**).

![Screenshot: Versand per E-Mail](docs/bilder/versand.png)

### Per WhatsApp senden

Oben im Versand-Dialog von **✉ E-Mail** auf **WhatsApp** umschalten – die App merkt sich, was du zuletzt genommen hast. Die Handynummer kommt aus der Kundenakte (leer lassen = Kontakt in WhatsApp auswählen; eine neue Nummer kann direkt beim Kunden gespeichert werden), der Text ist kurz und mit Vornamen vorausgefüllt, z. B. „Hallo Anna, hier kommt die Rechnung 041 über 950,- Euro 🎶“.

- **Am Computer:** **WhatsApp öffnen** öffnet den Chat (WhatsApp Web oder die App) mit dem fertigen Text und lädt das PDF herunter – einfach in den Chat ziehen. Ein PDF von außen anhängen lässt WhatsApp nicht zu.
- **Am Handy:** **PDF + Text teilen …** schickt beides in einem Rutsch – im Teilen-Menü WhatsApp und den Kontakt wählen.
- Danach fragt die App **„Abgeschickt?“** – mit **✓ Ja, verschickt** steht der Versand im Protokoll („WhatsApp +49…“), eine Rechnung wird wie beim Mailversand festgeschrieben, ein Vertrag gilt als verschickt.

**Von der Startseite erinnern:** Bei überfälligen Rechnungen steht auf der Startseite **WhatsApp**. Gibt es noch keine Zahlungserinnerung, bietet die App an, zuerst eine zu erstellen; danach öffnet sich der Versand gleich auf WhatsApp mit der letzten Erinnerung bzw. Mahnung (samt Rechnung) und dem Mahn-Text. Deine gewohnte Wahl (E-Mail oder WhatsApp) bleibt dabei, wie sie war.

Auch bei der **Nachfrage zum Angebot** gibt es **WhatsApp öffnen**. Die Texte stehen unter ⚙ Einstellungen → E-Mail-Versand → **Textvorlagen für WhatsApp** (Rechnung, Angebot, Mahnung, Vertrag, Nachfrage; Platzhalter wie bei den Mails, dazu `{vorname}`).

![Screenshot: Versand per WhatsApp](docs/bilder/versand-whatsapp.png)

### QR-Code zum Bezahlen

Das QR-Symbol bei einer offenen Rechnung zeigt den GiroCode groß an – der Kunde scannt ihn mit seiner Banking-App („Fotoüberweisung“ bzw. „QR-Code scannen“). Mit **Als bezahlt markieren** wandert die Rechnung danach direkt ins Archiv. Derselbe Code ist auch auf dem Rechnungs-PDF gedruckt.

![Screenshot: QR-Code zum Bezahlen](docs/bilder/girocode.png)

### Angebote

Über **Angebote → Neues Angebot** im selben Editor schreiben – zusätzlich mit **Gültig bis** und freien **Hinweisen** (z. B. Verlängerungsstunde, GEMA). In **Angebote → Angebote** stehen oben die offenen Angebote mit Restlaufzeit, darunter alle Angebote mit Status (offen / angenommen / abgelehnt). **→ Rechnung** macht aus einem Angebot eine neue Rechnung und markiert es als angenommen; **Abgelehnt** nimmt ein abgesagtes Angebot aus den offenen (rückgängig über den Status in der Liste). Gelöschte Angebote und Verträge landen im **🗑 Papierkorb** unter der jeweiligen Liste – dort lassen sie sich wiederherstellen oder endgültig löschen (erst dann ist auch die Angebotsnummer wieder frei). Unterschriebene Verträge lassen sich nicht löschen.

![Screenshot: Angebote](docs/bilder/angebote.png)

### Angebot mit Auswahl

Manche Kunden wollen erst sehen, was es zusätzlich gibt. Setze im Angebot bei einer Position den Haken **Wahl-Position (optional)** – z. B. „Lichtpaket“ oder „Verlängerungsstunde“. Die Position zählt dann nicht zum Gesamtbetrag; unter der Summe steht z. B. „Dazu 1 Wahl-Position über zusammen 150,00 € – nicht in der Summe“. Im PDF erscheinen solche Positionen nach der Summe unter **Auf Wunsch zusätzlich buchbar (nicht im Gesamtbetrag enthalten)**. Nachlass und Zuschläge rechnen nur mit den festen Positionen.

Wird aus dem Angebot eine Rechnung (**→ Rechnung**) oder ein Vertrag, fragt die App: **Was wurde gebucht?** Angekreuzte Extras kommen als normale Positionen mit, die übrigen fallen weg; im Vertrag stecken sie in der Gage. In Rechnungen gibt es keine optionalen Positionen.

![Screenshot: Angebot mit Auswahl](docs/bilder/angebot-auswahl.png)

### Verträge

Unter **Dokumente → Neuer Vertrag** ein Angebot wählen – Kunde, Termin, Ort, Spielzeit und Gage übernimmt die App daraus – oder **Ohne Angebot** und die Angaben im Vertrag selbst eintragen (bekannte Kunden werden mit Anschrift vorgeschlagen). Links stellst du ein, was in diesen Vertrag gehört: Aufbauzeit, Ansprechpartner vor Ort, Anzahlung (Prozent, Rest per Rechnung oder bar), Verpflegung, wer die GEMA anmeldet, und welche Abschnitte drinstehen. Rechts steht der Vertrag so, wie er als PDF herauskommt.

**✉ Senden** verschickt den Vertrag wie ein Angebot per Mail (mit PDF und den Anlagen der Vorlage); wer ihn ausdruckt oder per WhatsApp schickt, wählt in der Liste **Als verschickt vermerken**. Ab dann steht der Text fest – **Wieder bearbeiten** öffnet ihn noch einmal. Kommt er zurück, vermerkt **✓ Unterschrieben**, wie: als Datei (PDF oder Foto, wird beim Vertrag abgelegt und gesichert), per Mail bestätigt oder vor Ort unterschrieben – auf Wunsch wird das Angebot dabei angenommen.

**Jetzt hier unterschreiben:** Beim Kunden vor Ort unterschreibt ihr beide direkt auf dem Handy oder Tablet – mit Finger, Stift oder Maus, je ein Feld für Veranstalter und DJ, „Löschen“ fängt neu an. Ort und Datum sind vorausgefüllt. Die Unterschriften stehen danach im Vertrag und im PDF über den Unterschriftslinien.

![Screenshot: Vor Ort unterschreiben](docs/bilder/unterschrift.png) Die Startseite erinnert an Verträge, die noch nicht unterschrieben zurück sind.

![Screenshot: Vertrag](docs/bilder/vertrag.png)

![Screenshot: Verträge](docs/bilder/vertraege.png)

### Vertragsvorlage

Unter **Dokumente → Vertragsvorlage** stehen die Abschnitte für neue Verträge. Fest eingeschaltet sind Verpflegung, Ausfall des DJs/Ersatz-DJ, GEMA und Schäden durch Gäste; 16 weitere übliche Bausteine (z. B. Stornierung, Verlängerung, Strom und Zufahrt, Musikwünsche, Lautstärke und Sperrstunde, Nebel und Rauchmelder, Wetter, Höhere Gewalt, Datenschutz) lassen sich zuschalten. Jeder Text ist änderbar, die Reihenfolge mit ↑ ↓ einstellbar. **＋ Eigenen Abschnitt** legt neue Punkte an – Platzhalter wie `{veranstalter}`, `{datum}`, `{ort}`, `{spielzeit}` oder `{gage}` füllt die App im Vertrag aus.

**Eigenen Vertrag hochladen:** Einen vorhandenen Vertrag als PDF, Word (.docx) oder Text hineinziehen – die App erkennt die Abschnitte (§ 1, § 2 … oder 1., 2. …) und übernimmt die ausgewählten in die Vorlage; Teile, die sie selbst ausfüllt (Vertragspartner, Gage …), sind nicht vorausgewählt. Ein PDF (z. B. AGB) kann auch unverändert als Anlage an jeden Vertrag gehen.

Die mitgelieferten Texte sind ein Vorschlag und keine Rechtsberatung – bitte einmal prüfen lassen (z. B. Anwalt oder DJ-Verband).

![Screenshot: Vertragsvorlage](docs/bilder/vertragsvorlage.png)

### Unterlagen

Unter **Dokumente → Unterlagen** liegt alles, was man fürs Gewerbe aufheben muss: Gewerbeanmeldung, Steuernummer und Bescheide vom Finanzamt, Versicherungen, GEMA- und KSK-Unterlagen, Verträge (Miete, Leasing, Handy), Ausweise und Nachweise.

- **＋ Unterlage hinzufügen** oder eine Datei einfach auf die Seite ziehen – PDF oder Foto (JPG, PNG, HEIC, bis 30 MB; am Handy geht auch die Kamera). Dazu Name, Bereich, Datum des Dokuments und eine Notiz (z. B. Vertragsnummer). Ist die Seite noch leer, schlagen Knöpfe typische Unterlagen vor.
- **Gültig bis / Frist**: 30 Tage vorher erinnern die Karte **⏰ Fristen**, die Startseite („Heute wichtig“) und die Benachrichtigungen. **✓ Erledigt** beendet die Erinnerung, **Neue Frist** trägt z. B. nach einer Verlängerung das neue Datum ein.
- Oben filtern nach Bereich, daneben suchen; die **Schnellsuche** findet Unterlagen ebenfalls. **Ansehen** zeigt PDF bzw. Foto, ⇩ lädt die Datei herunter.
- **Einkommensteuerbescheid:** erkennt die App beim Hochladen und öffnet [Steuerbescheid erfassen](#steuerbescheide) mit den vorgelesenen Zahlen – bei schon abgelegten Bescheiden über **§ Als Steuerbescheid erfassen**.
- Gelöschtes landet im **🗑 Papierkorb** unter der Liste. Alle Unterlagen sind in der Datensicherung enthalten.

![Screenshot: Unterlagen](docs/bilder/unterlagen.png)

### Vom Vertrag zur Rechnung

Ist bei einem unterschriebenen Vertrag eine Anzahlung vereinbart, zeigt die Startseite **€ Anzahlung anfordern** – ein Klick bereitet die Anzahlungsrechnung vor. Nach dem Tag der Feier erscheint **✎ Rechnung schreiben: Feier … war am …**. Die App fragt dann, wie bezahlt wurde:

- **Rechnung schreiben** – Kunde, Termin, Spielzeit, Ort und Gage kommen aus dem Vertrag; gibt es eine Anzahlung, wird es die Schlussrechnung und zieht sie ab. **＋ Überstunden** (mit dem tatsächlichen Ende, Satz aus dem Preiskalkulator) und **＋ weitere Position** ergänzen, was dazugekommen ist. Gespeichert gehört die Rechnung zum Vertrag.
- **Bar bezahlt** – die Quittung schreibst du wie gewohnt von Hand auf den Quittungsblock, die App erzeugt keine. Sie vermerkt nur Betrag (nach einer bezahlten Anzahlung ist der Rest vorausgefüllt), Tag, auf Wunsch die Nummer vom Block und ein Foto vom Durchschlag. Der Vermerk steht in der Kundenakte, erledigt die Erinnerung und markiert das Angebot als angenommen – in EÜR, Export und Kleinunternehmer-Grenze zählt er nicht. Bei Firmen und Vereinen weist die App darauf hin, dass sie meist eine richtige Rechnung brauchen.

Dasselbe gilt für ein **angenommenes Angebot ohne Vertrag**: Nach der Feier (bis 60 Tage danach) erinnert die Startseite, bis es eine Rechnung oder eine Barzahlung dazu gibt.

Dieselben Knöpfe gibt es in **Dokumente → Verträge** (mit dem Stand: „Anzahlung 025 ✓ bezahlt · Rechnung 026 offen“), im Vertragsfenster (**→ Rechnung**) und bei den Angeboten (**Bar bezahlt** neben **→ Rechnung**).

![Screenshot: Wie wurde bezahlt?](docs/bilder/zahlweg.png)

![Screenshot: Bar bezahlt](docs/bilder/bar-bezahlt.png)

### Kundenakte

Unter **Stammdaten → Kunden** stehen alle Kunden mit Feiern, Umsatz und letzter bzw. nächster Feier, nach Umsatz sortiert. Wer in mindestens zwei Jahren gebucht hat, ist **Stammkunde**. Ein Klick auf den Namen – auch im Archiv, bei den Angeboten und Verträgen oder in der Schnellsuche – öffnet die **Kundenakte**: Anschrift, E-Mail und Telefon (am Handy antippen zum Anrufen), ＋ Angebot / Vertrag / Rechnung, Umsatz, Feiern, üblicher Preis, Umsatz je Jahr und alle Angebote, Verträge, Rechnungen und Barzahlungen (ein Klick öffnet sie; eine versehentlich vermerkte Barzahlung lässt sich dort löschen).

Steht bei einem Stammkunden der Jahrestag der letzten Feier in den nächsten sechs Wochen an und gibt es noch nichts Neues, erinnert die Startseite: **↻ Stammkunde …: letztes Jahr am … – Angebot schicken?** In der Akte macht **Angebot wie letztes Jahr** daraus ein neues Angebot. **Diesmal nicht** (oder ✕ auf der Startseite) blendet die Erinnerung bis zum nächsten Jahr aus, **Nicht mehr erinnern** für diesen Kunden ganz – **Wieder einschalten** steht dann in der Akte.

**Kunden herunterladen:** Über der Liste lädt **⇩ Excel-Tabelle (CSV)** alle Kunden mit Anschrift, E-Mail, Anzahl Rechnungen, Umsatz, letzter Feier und Notiz herunter (öffnet sich in Excel oder Numbers). **⇩ Kontakte (vCard)** enthält Name, Anschrift und E-Mail für die Kontakte-App (Mac, iPhone, Outlook, Google) – Vereine und Firmen als Firma, alle in der Gruppe „DJ-Kunden“; die Notizen bleiben in der App.

![Screenshot: Kunden](docs/bilder/kunden.png)

![Screenshot: Kundenakte](docs/bilder/kundenakte.png)

### Doppelte Kunden zusammenführen

Ist ein Kunde doppelt angelegt – ein Tippfehler im Namen oder ein anderer Ortsname bei gleicher Anschrift –, zeigt **Stammdaten → Kunden** einen Hinweis. **Prüfen und zusammenführen** zeigt je Paar beide Einträge mit Anzahl der Rechnungen und Angebote; vorausgewählt ist der Eintrag mit mehr Belegen.

- **Zusammenführen:** Es geht **keine Rechnung verloren**. Alle Rechnungen, Angebote, Verträge, Barzahlungen und Notizen gehören danach zum verbleibenden Kunden; jede Rechnung bleibt genau so, wie sie verschickt wurde – mit Name und Anschrift von damals. Entfernt wird nur der doppelte Eintrag in den Stammdaten. Die Kundenakte zeigt danach alles zusammen.
- **Kein Duplikat:** Das Paar wird nicht mehr vorgeschlagen.

![Screenshot: Kunden zusammenführen](docs/bilder/zusammenfuehren.png)

### Rechnungsposten

Unter **Stammdaten → Rechnungsposten** neue Rechnungsposten (z. B. Hochzeit) anlegen. Ohne eigene Text-Vorlage wird `DJ – Tätigkeit <Bezeichnung> – {von} Uhr bis {bis} Uhr` verwendet; `{von}` und `{bis}` werden durch die Uhrzeiten ersetzt.

Unter **Zeitaufwand für deinen Stundenlohn** trägst du je Rechnungsposten Vorbereitung, Aufbau und Abbau in Stunden ein – ein Kofferjob braucht weniger als eine Hochzeit. Leer = Standard aus den Einstellungen. Der Stundenlohn erkennt den Rechnungsposten am Text der Position (Vorlage oder Bezeichnung).

### Alte Rechnungen und Angebote importieren

Unter **Rechnungen** (Archiv) auf **Alte Rechnungen importieren** bzw. unter **Angebote** auf **Alte Angebote importieren** klicken und PDFs hineinziehen – gemischt möglich. Danach auswählen, welche Empfänger, Rechnungsposten, Rechnungen und Angebote übernommen werden. Erkannt werden PDFs mit echtem Text, die so aufgebaut sind wie die PDFs der App (Absenderzeile mit „|“, Adresse, „Rechnung Nr.“ bzw. „Angebot“, Tabelle, „Gesamt“ – die Zeile „Gesamt“ darf auch fehlen, und beim Empfänger reicht der Name ohne Anschrift). Aufzählungen in einer Position („- DJ Tisch“) behalten ihre Zeilenumbrüche. Eingescannte Dokumente werden nicht unterstützt.

- **Das Original bleibt das Original:** Die App bewahrt jedes importierte PDF unverändert auf. Anzeigen, Herunterladen, „An Paperless“, E-Mail und Export liefern genau diese Datei – nie einen Nachbau.
- **Vor 1.19.7 importiert?** Damals hat die App nur den Text übernommen und zeigt beim PDF-Knopf einen Nachbau. Das Original hinterlegst du auf zwei Wegen:
  - **Einzeln:** Im Archiv unter der Nummer auf **Original hochladen** klicken (steht nur bei importierten Rechnungen und solchen aus der Zeit vor 1.7.2) und die PDF auswählen. Danach steht dort „Original ✓“, und der PDF-Knopf zeigt genau diese Datei. Passt die Rechnungsnummer in der PDF nicht, lehnt die App die Datei ab. Ein Klick auf „Original ✓“ entfernt das Original wieder (z. B. bei einer falschen Datei). Steht im Original ein anderes Rechnungsdatum als in der App, erscheint darunter gelb **„Original: TT.MM.JJ“** – ein Klick übernimmt das Datum aus dem Original (Bezahlt- und Lieferdatum werden mit angepasst, ein echtes Zahldatum bleibt; die Einnahme zählt dann im richtigen Jahr). Beim Hochladen fragt die App gleich nach.
  - **Viele auf einmal:** Die alten PDFs noch einmal importieren. Bei vorhandenen Nummern steht dann „Original ergänzen“ (bei Rechnungen aus der Zeit vor 1.7.2 nur, wenn auch Betrag und Empfänger übereinstimmen; Rechnungen, die die App selbst ausgestellt hat, bekommen nie ein fremdes Original), und die App hängt das Original an die bestehende Rechnung – nichts wird doppelt angelegt.
- **Rechnungsnummer früher doppelt vergeben?** Gibt es die Nummer schon für eine andere Rechnung (anderes Datum, anderer Betrag oder Kunde), zeigt der Import gelb „Nr. doppelt → 028-2“ und darunter die vorhandene Rechnung zum Vergleich. Nicht vorab angehakt – anhaken übernimmt sie als **028-2**. Ihr Original-PDF bleibt unverändert (mit „028“), im Archiv steht „Original-Nr. 028“, und die Einnahme zählt im richtigen Jahr. Steuerlich bleiben beide Rechnungen, wie sie verschickt wurden; den Fehler am besten kurz notieren und im Zweifel den Steuerberater fragen.
- Ein importiertes Angebot, das du danach änderst, passt nicht mehr zum Original – dann erzeugt die App das PDF wieder selbst.

### Absender ändern (Umzug, neues Konto)

- **Festgeschriebene Rechnungen und Mahnungen** behalten den Absender, mit dem sie ausgestellt wurden. Das 🔒 zeigt ihn (Maus darüber).
- **Nicht festgeschriebene Rechnungen:** Beim Speichern fragt die App, welche schon verschickt sind. Angehakte werden mit dem bisherigen Absender festgeschrieben, die anderen bekommen den neuen.
- **Angebote** folgen immer den aktuellen Einstellungen.
- **Neues Konto:** Neue Mahnungen und der QR-Code am Bildschirm nehmen das neue Konto, die alte Rechnung zeigt weiter das bisherige.
- **Aus der Zeit vor 1.7.2 und importiert:** Den damaligen Absender kennt die App nicht, festgehalten ist der vom Tag des Updates bzw. Imports. Maßgeblich ist dann das verschickte Original.

![Screenshot: Absender ändern](docs/bilder/absender.png)

### Finanzen

#### Jahr wählen

Die Jahresmenüs reichen vom ältesten Eintrag bis heute.

#### Übersicht

Einnahmen, Ausgaben und Gewinn des gewählten Jahres – so gerechnet wie in der EÜR: Einnahmen zählen am Tag des Zahlungseingangs, Ausgaben am Tag der Bezahlung. Für Kleinunternehmer folgt die Karte **Kleinunternehmer-Grenzen** (Umsatz nach Zahlungseingang gegenüber 25.000 € und 100.000 €, Vorjahresumsatz, offene Rechnungen, grobe Hochrechnung) mit Warnungen, wenn es eng wird. Seit 1.28 zählen auch die **gebuchten Feiern** des Jahres mit – Verträge und angenommene Angebote, zu denen es noch keine Rechnung gibt (bei einer Anzahlung nur der Rest): Der hellere Teil des Balkens zeigt den erwarteten Umsatz, die Startseite z. B. „Kleinunternehmer-Grenze 82 % → ~101 %“. Darunter folgt die Karte [Umsatzsteuer](#umsatzsteuer). Wie viel man ungefähr **fürs Finanzamt zurücklegen** sollte, steht unter der Steuer-Schätzung (siehe [Rücklage fürs Finanzamt](#rücklage-fürs-finanzamt); auch auf der Startseite unter „Dein Jahr“). Darunter Hinweise auf offene Punkte, das Diagramm je Monat (Maus darüber zeigt die Werte, **Als Tabelle** zeigt alle Zahlen) und die Ausgaben nach Kategorie. Die Abschreibung steht als Jahresbetrag im Dezember.

![Screenshot: Finanzen – Übersicht](docs/bilder/finanzen.png)

#### Dein Stundenlohn

Unter der Übersicht steht die Karte **Dein Stundenlohn**: je Auftritt die Gage (ohne Umsatzsteuer und ohne verrechnete Anzahlungen) minus Fahrtkosten, geteilt durch alle Stunden – und darüber der Schnitt des Jahres. Die Stunden setzen sich zusammen aus

- **Spielzeit** – aus den Uhrzeiten der Rechnung („19:00 Uhr bis 1:00 Uhr“); Rechnungen ohne Uhrzeit (z. B. Technikverleih) zählen nicht,
- **Fahrt** – aus der Strecke: mit der Fahrzeit laut Kartendienst, sonst mit 60 km/h geschätzt,
- **Vorbereitung, Aufbau, Abbau** – vom passenden **Rechnungsposten**, wenn dort Zeiten stehen (z. B. Kofferjob mit 0,25 Std. Aufbau), sonst aus ⚙ Einstellungen → Finanzen & Fahrten → **Zeitaufwand je Auftritt** (Standard 2 / 1,5 / 1 Stunde). Beide Stellen sind im Hinweis der Karte verlinkt.

Mit **⏱ Zeiten** trägt man für einen Auftritt die echten Stunden ein (leer = Vorschlag); die Vorschau rechnet sofort mit. In der Kundenakte steht der Stundenlohn hinter jeder Rechnung. Der Stundenlohn ist nur zur eigenen Orientierung und zählt nirgends in EÜR oder Export.

![Screenshot: Dein Stundenlohn](docs/bilder/stundenlohn.png)

#### Texterkennung für Fotos und Scans

Fotos (auch HEIC, schief, quer oder auf dem Kopf) und PDFs ohne Text liest die App im Hintergrund, einen nach dem anderen – in der Liste steht solange „Text wird gelesen …“. Man kann den Beleg währenddessen schon öffnen und ausfüllen; eigene Eingaben werden nie überschrieben. Danach sind Lieferant, Datum, Betrag und – wenn er rechnerisch passt – der Umsatzsteuersatz vorgeschlagen. Gibt es keine Summenzeile, weist die App darauf hin. **Immer mit dem Beleg vergleichen:** Texterkennung kann sich verlesen, Handschrift und stark verblasste Bons liest sie oft nicht. Bei PDFs werden die ersten drei Seiten gelesen. Mit **Text erkennen** lässt sich ein Beleg ohne Betrag erneut lesen.

Die Erkennung läuft vollständig auf dem eigenen Gerät und ohne Netzwerk. Sie braucht kurzzeitig etwa 300–600 MB freien Arbeitsspeicher und auf einem Mac mindestens macOS 13; wo sie nicht läuft, trägt man die Werte von Hand ein.

#### Ausgaben

Belege in das Feld ziehen – PDFs, Fotos oder Kauf-Mails als .eml/.msg. **Apple Mail** gibt Mails beim Ziehen nicht direkt an den Browser weiter – entweder die Mails erst auf den Schreibtisch bzw. in einen Finder-Ordner ziehen und von dort in die App, oder einen ganzen Mail-Ordner auf einmal: Ordner anklicken → **Postfach → Postfach exportieren …** → den entstandenen Ordner „….mbox“ in die App ziehen. Thunderbird-Ordner (mbox-Dateien) gehen genauso; doppelte Mails werden erkannt. Neue Belege stehen unter **Neu – bitte prüfen**. **Alle nacheinander prüfen** öffnet sie der Reihe nach: links der Beleg, rechts die erkannten Angaben. Wo der Betrag gefunden wurde, steht darunter („erkannt: Gesamt … 3,63 €“). Kurz vergleichen, ggf. korrigieren, **Übernehmen**. Erst übernommene Ausgaben zählen in der EÜR. Viele kleine Musikkäufe lassen sich in der Liste je Monat und Shop **zusammengefasst** anzeigen.

![Screenshot: Ausgaben](docs/bilder/ausgaben.png)

![Screenshot: Beleg prüfen](docs/bilder/beleg-pruefen.png)

#### Bewirtung und Geschenke

**Bewirtung (Geschäftsessen)**: Lädst du z. B. ein Brautpaar zum Vorgespräch ins Restaurant ein, wähle die Kategorie **Bewirtung**. Dann fragt das Formular nach dem **Anlass** und den **bewirteten Personen** (auch dich selbst) – ohne diese Angaben erkennt das Finanzamt die Ausgabe nicht an, darum sind sie Pflicht. In der EÜR zählen **70 %** des Nettobetrags, die Umsatzsteuer voll; der Rest steht als „nicht abziehbar“ dabei. **Bewirtungsblatt zum Unterschreiben (PDF)** erstellt den Vordruck mit allen Angaben zum Ausdrucken und Unterschreiben – zum Beleg legen.

**Geschenke an Geschäftspartner**: Mit der Kategorie **Geschenke** gibst du den **Empfänger** an (Vorschläge aus bisherigen Empfängern). Je Empfänger und Jahr sind Geschenke bis **50 €** abziehbar – die App zählt mit und zeigt schon beim Eintragen, wie viel dieser Empfänger im Jahr bekommen hat. Wird die Grenze überschritten, zählt kein Geschenk an ihn in diesem Jahr als Ausgabe (so will es das Steuerrecht). Bei Kleinunternehmern gilt der Bruttobetrag, sonst netto.

Die Checkliste unter EÜR & Export meldet Bewirtungen ohne Angaben, Geschenke ohne Empfänger und Überschreitungen. Im DATEV-Export landen beide auf den passenden Konten (abziehbar und nicht abziehbar getrennt).

![Screenshot: Bewirtung](docs/bilder/bewirtung.png)

#### Belegfoto-Prüfung

Lädst du ein Foto hoch, prüft die App gleich **Schärfe, Helligkeit und Größe**. Ist es verwackelt, zu dunkel, überbelichtet oder hat es zu wenige Pixel (unter 1000 × 600), erscheint sofort **Foto schlecht lesbar?** mit dem Grund – solange du den Zettel noch hast. **Neues Foto hochladen …** öffnet die Dateiauswahl, ein Klick auf den Namen öffnet den Beleg (das alte Foto kannst du dort in den Papierkorb legen). Gespeichert ist das Foto in jedem Fall. Leicht weiche, aber lesbare Fotos werden nicht gemeldet. Belege aus Paperless, dem Postfach und dem Belege-Ordner prüft die App nicht.

#### Doppelt bezahlt?

Kommt dieselbe Rechnung auf zwei Wegen herein – einmal per Mail, einmal als Foto vom Papier –, steht sie leicht zweimal in den Ausgaben. Gleiche Dateien erkennt die App schon beim Hochladen; **Doppelt bezahlt?** findet zusätzlich übernommene Ausgaben mit **gleichem Lieferanten und Betrag, höchstens 7 Tage auseinander**, aus verschiedenen Belegen. Die Karte oben auf der Ausgaben-Seite zeigt beide mit Datum und Beleg; ein Klick öffnet sie. Ist eine doppelt, legst du sie in den Papierkorb. Waren es wirklich zwei Käufe, merkt sich **Beides richtig** das Paar, und es wird nicht mehr gemeldet. Teile eines aufgeteilten Belegs zählen nicht. Die Checkliste vor der Steuererklärung zeigt dasselbe.

#### Verlauf einer Ausgabe

Im geöffneten Beleg zeigt **Verlauf**, wann die Ausgabe angelegt (mit oder ohne Beleg), geändert – z. B. „Betrag: 84,50 € → 90,00 €“ –, übernommen, in den Papierkorb gelegt, zurückgeholt oder endgültig gelöscht wurde und wann der Beleg dazukam. Erfasst wird jede Änderung, egal ob im Formular, durch Paperless, das Postfach oder ein Abo. Für Ausgaben aus der Zeit vor 1.23 beginnt der Verlauf mit „angelegt (nachträglich ermittelt)“. Der Verlauf ist auch im Export für die Betriebsprüfung.

#### Was die App aus einem Beleg liest

- **Lieferant** – der Firmenname mit Rechtsform (GmbH, KG, e.K. …) aus Briefkopf, Absenderzeile über dem Adressfeld oder Fußzeile; bei kleinen Firmen ohne Rechtsform die Absenderzeile, sonst die Webseite im Beleg. Dein eigener Name, deine Anschrift, die Rechnungsadresse und Banken bzw. Zahlungsdienste (PayPal, Klarna …) zählen nie. Bei Mails ersetzt die App nichtssagende Absender wie „Kundenservice“ oder „noreply“ durch den Namen aus der Rechnung bzw. der Absender-Domain; bei selbst weitergeleiteten Mails nimmt sie den Händler aus der Rechnung. Steht der Lieferant schon in deinen Ausgaben, übernimmt sie deine Schreibweise („KLANGWERK GMBH“ → „Klangwerk“).
- **Beschreibung** – die gekauften Artikel aus der Positionstabelle, z. B. „2 × XLR-Kabel 10 m, Mikrofonstativ u. a.“, statt eines Betreffs wie „Ihre Bestellung 302-…“.
- **Kategorie** – zuerst die, die du beim selben Lieferanten zuletzt gewählt hast; sonst nach Lieferant (z. B. Mobilfunkanbieter → Telefon & Internet, Druckerei → Werbung, Parkhaus → Reisekosten) und nach den Artikeln (Kabel, Lautsprecher, Controller → Technik; Flyer → Werbung; Porto → Bürobedarf). Kostet ein einzelnes Teil mehr als 800 € netto, schlägt sie **Anschaffung** vor. Bei Marktplätzen wie Amazon oder eBay zählt immer, was gekauft wurde. Tankbelege bekommen mit dem Privatauto keine Kategorie, sondern einen Hinweis: Für Fahrten zu Auftritten zählt dann die Kilometerpauschale.
- **Technische Angaben** unter einem Artikel („Material: …, Abmessungen: …, Gewicht: …“) zählen nicht als eigener Artikel.

**Die Erkennung lernt mit:** Korrigierst du beim Prüfen den Lieferanten („MUSIC STORE professional GmbH“ → „Music Store“), steht er beim nächsten Beleg gleich so da. Bei der Kategorie merkt sich die App außerdem die Wörter aus Artikeln und Beschreibung – stehen sie mindestens zweimal für dieselbe Kategorie, gilt das auch für andere Läden und für Läden mit gemischtem Sortiment (Amazon, Thomann, Baumarkt). Belege unter „Neu – bitte prüfen“ werden nach einer Korrektur gleich angepasst. Änderst du die Kategorie einer Ausgabe, fragt die App, ob die übrigen Ausgaben desselben Lieferanten mit der alten Kategorie mit umgestellt werden sollen (abgeschlossene Jahre bleiben). Was gelernt wurde, steht unter ⚙ Einstellungen → Ablage & Paperless; **Gelerntes vergessen** setzt es zurück, deine Ausgaben bleiben dabei unverändert.

Alles läuft auf dem eigenen Gerät, es geht nichts an fremde Dienste. Ist sich die App nicht sicher, lässt sie ein Feld lieber leer.

**Vorhandene Belege neu auslesen:** Nach dem Update auf 1.19.3 liest die App alle vorhandenen Belege einmal im Hintergrund neu. Sie ändert dabei nur, was noch so dasteht, wie die App es damals erkannt hat – bzw. „Sonstiges“ als Kategorie –, nie Beträge oder Daten. Bei geprüften Ausgaben schlägt sie nicht von selbst „Anschaffung“ vor (das zöge das Anlagenverzeichnis nach), in abgeschlossenen Jahren bleibt die Kategorie. Unter Ausgaben steht danach, wie viele Belege sich verbessert haben; **Änderungen ansehen** zeigt vorher → nachher, **Rückgängig** nimmt eine Änderung zurück. Mit ⚙ Einstellungen → Ablage & Paperless → **Alle Belege neu auslesen** lässt sich das jederzeit wiederholen; Zurückgenommenes bleibt dabei, wie es ist.

![Screenshot: Neu ausgelesene Belege](docs/bilder/belege-nachgelesen.png)

#### Beleg nachreichen und „Belege fehlen“

Eine Ausgabe ohne Beleg (z. B. Parkautomat, Abo-Abbuchung) bekommt ihren Beleg später:

- In der Liste steht statt 📎 **nachreichen** – ein Klick öffnet die Dateiauswahl (PDF, Foto oder Mail). Betrag, Kategorie und Datum bleiben, wie sie sind; nur der Beleg kommt dazu. Das geht auch in abgeschlossenen Jahren.
- Kommt der Beleg per Mail, Postfach oder Upload unter **Neu – bitte prüfen** herein, erkennt die App die passende Ausgabe ohne Beleg (gleicher Betrag, höchstens 14 Tage auseinander) und bietet **📎 Dort anhängen** an – so wird nichts doppelt gebucht.
- **📎 Ohne Beleg** über der Liste zeigt nur die Ausgaben, bei denen der Beleg fehlt.
- **Beleg kommt noch – bis dahin erinnern:** Häkchen bei einer Ausgabe ohne Beleg (dann ist die Notiz kein Pflichtfeld). Diese Ausgaben – und Abo-Abbuchungen ohne Beleg – stehen gelb als **fehlt noch** in der Liste, auf der Startseite („📎 2 Belege fehlen noch“), nach einer Woche in den Benachrichtigungen und als gelber Punkt beim Jahresabschluss. Eigenbelege ohne Häkchen (Parkautomat mit Notiz) erinnern nicht.

![Screenshot: Ausgaben ohne Beleg](docs/bilder/ohne-beleg.png)

#### Eigenbeleg

Gibt es keinen Beleg und wird auch keiner mehr kommen (Parkautomat ohne Quittung, Kassenbon verloren, Trinkgeld), erstellt **✍ Eigenbeleg erstellen** im Kasten „Ohne Beleg“ einer Ausgabe einen **Ersatzbeleg** als PDF:

- **Ausgefüllt aus der Ausgabe:** Zahlungsempfänger, Tag der Zahlung, Betrag und Zweck – änderbar. Dazu die **Zahlungsart** (bar, Karte, Überweisung …) und **warum** es keinen Originalbeleg gibt (Vorschläge zum Antippen oder eigener Grund).
- **Unterschrift** mit Finger, Stift oder Maus, dazu Ort und Datum. Als Aussteller steht dein Name aus dem Absender.
- Das PDF wird als **Beleg an die Ausgabe gehängt** – Betrag, Kategorie und Datum bleiben, wie sie sind. Hat die Ausgabe schon einen Beleg, geht es nicht.

Ein Eigenbeleg ist für **kleine Beträge** gedacht und ersetzt keine Rechnung, die man sich noch besorgen kann. Ohne Kleinunternehmerregelung erinnert die App: **Vorsteuer** darf aus einem Eigenbeleg nicht abgezogen werden.

![Screenshot: Eigenbeleg erstellen](docs/bilder/eigenbeleg.png)

#### Garantie

Bei Ausgaben der Kategorien Technik und Anschaffung gibt es das Feld **Garantie bis** – mit **1 Jahr / 2 Jahre / 3 Jahre** ab Kaufdatum. Es lässt sich auch in abgeschlossenen Jahren ändern (es zählt nicht in der EÜR). Unter **Anschaffungen** steht die Liste **Garantien** mit dem Kaufbeleg; 30 Tage vor dem Ende erinnern Startseite und Benachrichtigung.

#### Belege in Dollar, Pfund und Franken

Steht auf einem Beleg ein Betrag in **US-Dollar** ($, USD), **Britischen Pfund** (£, GBP) oder **Schweizer Franken** (CHF) und kein Euro, erkennt die App die Währung – bei PDFs, Kauf-Mails und E-Rechnungen. Unter dem Betrag steht dann die Zeile **Währung** mit dem Betrag auf dem Beleg; daraus rechnet die App den Euro-Betrag zum **Referenzkurs der Europäischen Zentralbank** vom Zahltag aus (am Wochenende oder Feiertag der letzte Kurs davor) und trägt ihn bei **Betrag brutto** ein. Ändert man Betrag, Währung oder Datum, rechnet sie neu.

- In der EÜR zählt, was tatsächlich abgebucht wurde. Steht auf dem Kontoauszug ein anderer Euro-Betrag (z. B. mit Auslandsgebühr), trägt man ihn bei **Betrag brutto** ein – die App überschreibt ihn danach nicht mehr.
- Den Euro-Betrag trägt die App auch nach, wenn er bei einem Beleg in Fremdwährung noch fehlt – beim Öffnen des Belegs bzw. beim Speichern mit leerem Euro-Feld (zum gespeicherten Kurs). Beim Eintippen des Betrags auf dem Beleg rechnet sie sofort mit dem bekannten Kurs und holt danach den Kurs vom Zahltag.
- Für den Kurs schickt die App nur Währung und Datum an die EZB (data-api.ecb.europa.eu), sonst nichts; abgerufene Kurse merkt sie sich. Ohne Internet bleibt das Feld leer und man trägt den Euro-Betrag selbst ein.
- Ausländische Steuer ist keine deutsche Umsatzsteuer – der Steuersatz bleibt leer. Bei Firmen außerhalb der EU (z. B. Software, Musikpool) weist die App auf § 13b UStG hin.
- In der Liste steht der Originalbetrag klein unter dem Euro-Betrag; der Export für den Steuerberater enthält Originalbetrag, Währung und Kurs.

![Screenshot: Beleg in US-Dollar](docs/bilder/beleg-dollar.png)

#### Beleg aufteilen

Gehören auf einer Rechnung Dinge in verschiedene Kategorien – etwa ein Mischpult (Anschaffung), Kabel (Technik) und ein Kopfhörer für zu Hause –, klickt man beim Prüfen auf **⤷ Auf mehrere Kategorien aufteilen**. Jeder Teil bekommt Beschreibung, Kategorie, Betrag und Privatanteil; **＋ Teil** fügt einen weiteren mit dem noch offenen Rest hinzu. Ändert man den Betrag eines späteren Teils, passt die App den ersten an; darunter steht „✓ ergibt …“ oder „noch … zu verteilen“. Speichern geht erst, wenn die Teile genau den Belegbetrag ergeben.

Danach steht jeder Teil als eigene Ausgabe in der Liste (markiert mit **TEIL**), alle mit demselben Beleg. Eine Anschaffung über 800 € kommt ins Anlagenverzeichnis, ein privater Teil zählt nicht in der EÜR. Bei Belegen in Fremdwährung wird der Originalbetrag anteilig verteilt. Löscht man einen Teil, bleibt der Beleg für die anderen erhalten. In einem abgeschlossenen Jahr lässt sich nichts mehr aufteilen.

![Screenshot: Beleg aufteilen](docs/bilder/beleg-aufteilen.png)

#### Belege aus dem Postfach

Statt Mails herauszuziehen, holt die App Rechnungsmails selbst ab – über dasselbe Postfach wie der E-Mail-Versand. Einrichten unter **⚙ Einstellungen → E-Mail → Belege aus dem Postfach**:

- **Regeln:** Je Regel ein Ordner aus deinem Mailprogramm – so eintragen, wie er dort heißt, Unterordner mit „/“ (z. B. `Geschäftlich/Belege/Musik`). Optional **Absender enthält** (z. B. `beatport.com`) und **Betreff enthält** (z. B. `Rechnung`). Regeln lassen sich einzeln aus- und einschalten.
- **Ordner aus dem Postfach laden** schlägt beim Eintippen deine Ordner vor; **Regeln prüfen** zeigt je Regel, ob es den Ordner gibt und wie viele Mails passen.
- **Mails ab:** ältere Mails bleiben unberührt. Den IMAP-Server kennt die App für die üblichen Anbieter (WEB.DE, GMX, Gmail, iCloud, Outlook, T-Online …), sonst selbst eintragen.

Abgeholt wird beim Start und alle 30 Minuten, solange die App läuft – oder sofort mit **⇩ Aus dem Postfach** bei den Ausgaben. Die Mails landen unter **Neu – bitte prüfen** wie hochgeladene Kauf-Mails (Anhänge, E-Rechnungen und Shop-Mails werden erkannt) und werden im Postfach als **gelesen** markiert. Jede abgeholte Mail merkt sich die App – auch schon gelesene Mails werden geholt, aber keine doppelt.

![Screenshot: Belege aus dem Postfach](docs/bilder/postfach.png)

#### E-Rechnungen

XRechnung (XML, UBL und CII) und ZUGFeRD/Factur-X (PDF mit eingebetteter XML) kommen wie andere Belege herein – hochladen, als Anhang einer Mail oder über den Belege-Ordner.

- Die Werte stammen aus den Rechnungsdaten. Bei XML und Mails zeigt die App eine Lesefassung, bei PDFs schaltet **Rechnungsdaten anzeigen** um.
- Maßgeblich und aufzubewahren ist die XML bzw. das PDF im Original – die App speichert sie unverändert, der Export legt sie unter `Belege/` ab.
- Gutschriften werden negativ vorgeschlagen. Bei Dollar, Pfund und Franken rechnet die App zum EZB-Kurs um ([Belege in Dollar, Pfund und Franken](#belege-in-dollar-pfund-und-franken)); andere Währungen trägt man in Euro ein. Bei mehreren Steuersätzen bleibt der Satz leer.
- Die App prüft nicht amtlich, ob eine empfangene E-Rechnung gültig ist. XML-Dateien über 20 MB liest sie nicht.

![Screenshot: E-Rechnung prüfen](docs/bilder/e-rechnung.png)

#### Abos (wiederkehrende Ausgaben)

Unter **Ausgaben → ↻ Abos** legt man Musikpool, DJ-Software & Co. einmal an: Lieferant, Kategorie, Betrag, Rhythmus (wöchentlich, alle 4 Wochen, monatlich, alle 2 Monate, vierteljährlich, halbjährlich, jährlich, alle 2 Jahre oder eigener Rhythmus wie „alle 18 Monate“), Tag der Abbuchung, Beginn und ggf. Privatanteil. Frühere Abbuchungen trägt die App nur auf Wunsch nach – meist sind sie schon erfasst.

- Am Tag der Abbuchung steht das Abo unter **Neu – bitte prüfen**: **✓ Bestätigen** bucht die Ausgabe (mit Notiz „Beleg fehlt“), **Betrag ändern** nur für diesmal oder „ab jetzt immer“, **Diesen Monat nicht** z. B. bei einer Pause. Erst Bestätigtes zählt in der EÜR.
- **Nichts doppelt:** Kommt die Rechnung als Mail oder PDF herein (auch aus Paperless oder dem Belege-Ordner) oder ist die Zahlung schon als Ausgabe erfasst, erkennt die App sie am Lieferanten, am Betrag und an einem Datum bis 10 Tage daneben – **Mit Beleg bestätigen** bzw. **Damit verknüpfen**.
- **10-Tage-Regel:** Abbuchungen ab dem 22.12. für den nächsten Zeitraum zählen automatisch zum neuen Jahr (nicht bei wöchentlichen Abos).
- **Preis ändern** gilt ab heute, frühere Buchungen bleiben. **Kündigen** = Ende eintragen. Löschen entfernt nur das Abo, gebuchte Ausgaben bleiben.
- **Kündigungsfrist:** Mit **Mindestlaufzeit** (z. B. 1 Jahr – verlängert sich jeweils darum, gerechnet ab Beginn) und **Kündigungsfrist** (Tage, Wochen oder Monate) zeigt die Liste „kündbar bis …“. 30 Tage vor dem letzten Kündigungstag erinnern Startseite und Benachrichtigung. Im Abo: **Ich habe gekündigt** setzt das Ende auf den Tag vor der Verlängerung, **Behalten** schweigt bis zur nächsten Verlängerung.
- Im **Jahresabschluss** sind noch nicht bestätigte Abbuchungen des Jahres ein roter Punkt. In ein abgeschlossenes Jahr wird nichts gebucht.

![Screenshot: Fällige Abos](docs/bilder/abos-faellig.png)

![Screenshot: Abos](docs/bilder/abos.png)

#### Schutz vor fremden Webseiten

Die App hat keine eigene Anmeldung. Änderungen nimmt sie deshalb nur von ihrer eigenen Oberfläche an. Die Desktop-App antwortet nur unter 127.0.0.1 bzw. localhost, das Add-on nur über Home Assistant. Mail-Passwort und Paperless-Token gehen nur an den gespeicherten Server; wer Server oder Adresse ändert, gibt sie neu ein. Seit 1.13.1 schickt die App außerdem Sicherheits-Header mit: Eine Content-Security-Policy erlaubt nur ihre eigenen Skripte (eingeschleuster Code würde vom Browser nicht ausgeführt), fremde Seiten dürfen sie nicht einbetten (Schutz vor „Clickjacking“), und der Browser hält sich streng an den angegebenen Dateityp.

#### Schutz vor präparierten Dateien

Fremde PDFs und Outlook-Mails liest die App (HEIC-Fotos mit eigenen, höheren Grenzen) in einem eigenen Prozess mit Grenzen für Arbeitsspeicher (400 MB) und Zeit (20 Sekunden), ohne Netz. Wird eine Grenze erreicht, steht am Beleg „PDF aus Sicherheitsgründen nicht ausgewertet“ – das Original bleibt gespeichert, die Werte trägt man von Hand ein. Von PDFs über 100 Seiten werden die ersten 90 und die letzten 10 gelesen.

#### Papierkorb

**Verwerfen** (ungeprüfter Beleg) und **Löschen** (übernommene Ausgabe) legen den Eintrag samt Beleg in den Papierkorb (Finanzen → Ausgaben → **Papierkorb**). Was dort liegt, zählt nicht in EÜR, Übersicht, Abschreibung und Export.

- **Wiederherstellen** bringt den Eintrag so zurück, wie er war – eine Anschaffung samt eingestellter Nutzungsdauer. Gibt es schon eine Ausgabe mit gleichem Betrag und Datum, fragt die App vorher nach.
- Wird derselbe Beleg noch einmal hochgeladen oder in den Belege-Ordner gelegt, bietet die App das Wiederherstellen an.
- Aus Paperless kommt Verworfenes nicht von selbst zurück, auch nicht nach dem endgültigen Löschen. Von Hand hochladen geht immer.
- Geleert wird nur von Hand. **Endgültig löschen** entfernt die Belegdatei aus der App – Buchungsbelege muss man in der Regel 8 Jahre aufbewahren. Dateien in Paperless bleiben immer unberührt.
- Beim Update auf 1.6 legt die App einmalig in den Papierkorb, was früher aus dem Belege-Ordner verworfen wurde und dort noch liegt. Früher verworfene Uploads gibt es nur noch in älteren Sicherungen.

![Screenshot: Papierkorb](docs/bilder/papierkorb.png)

#### Fahrten

Im Rechnungseditor gibt es die Karte **Veranstaltung & Fahrt** (Veranstaltungsort, Standard: Adresse des Kunden) und den Schalter **Fahrt erfassen**. Beim Speichern der Rechnung legt die App die Fahrt an; ist unter ⚙ Einstellungen → Fahrten der Kartendienst eingeschaltet, berechnet sie die Strecke über OpenStreetMap. Dafür werden Startadresse und Veranstaltungsort an die öffentlichen Dienste von OpenStreetMap (Nominatim, OSRM) geschickt – sonst nichts; ausgeschaltet trägt man die Kilometer selbst ein. Kilometer lassen sich in der Liste korrigieren („korrigiert“), Fahrten ohne Rechnung über **Fahrt ergänzen** hinzufügen. Mit Betriebsfahrzeug zählen statt der Pauschale die echten Kosten (Tanken, Werkstatt …) als Ausgaben.

![Screenshot: Fahrten](docs/bilder/fahrten.png)

#### Anschaffungen

Wird eine Ausgabe als „Anschaffung über 800 €“ eingeordnet, landet das Gerät automatisch im Anlagenverzeichnis und wird abgeschrieben (Nutzungsdauer vorgeschlagen, änderbar). Geräte aus früheren Jahren übernimmt man mit **Gerät aus Vorjahren übernehmen** und dem Restwert zum 1.1. Wird ein Gerät verkauft oder entsorgt, trägt man das Datum und ggf. den Erlös ein.

#### Investitionsabzug (§ 7g)

Planst du in den nächsten drei Jahren eine größere Anschaffung (Anlage, Licht, Auto …), darfst du bis zu **50 % der voraussichtlichen Kosten schon vorher vom Gewinn abziehen** – das senkt die Steuer im Abzugsjahr. Unter Finanzen → Anschaffungen → **＋ Anschaffung planen**: was, Abzugsjahr, voraussichtliche Kosten, Prozent. Die Liste zeigt den Abzug, ungefähr gesparte Steuer (mit den Angaben der Steuer-Schätzung) und **kaufen bis** – das Ende des dritten Jahres nach dem Abzugsjahr. 120 Tage vorher erinnert die App (Startseite über die Benachrichtigung „Frist für einen Investitionsabzug endet“).

- **Gekauft:** im Dialog die Anschaffung aus dem Anlagenverzeichnis wählen (oder Datum und Kosten von Hand). Im Kaufjahr wird der Abzug **hinzugerechnet** – höchstens 50 % der echten Kosten. War der Kauf billiger als geplant, zeigt die App, wie viel zu viel abgezogen war: Das wird im Abzugsjahr rückgängig gemacht.
- **Nicht gekauft:** „Abzug rückgängig gemacht“ anhaken – dann gibt es für das Abzugsjahr einen geänderten Bescheid mit Nachzahlung und Zinsen.
- **Grenzen:** Gewinn im Abzugsjahr höchstens 200.000 €, alle offenen Abzüge zusammen höchstens 200.000 €, das Gerät wird (fast) nur betrieblich genutzt; der Abzug muss vor dem Jahr des Kaufs liegen. Abgeschlossene Jahre sind gesperrt, jede Änderung steht im Buchungsprotokoll.
- **EÜR:** Unter dem Gewinn stehen Abzug und Hinzurechnung „unterhalb der Gewinnermittlung“ und der Gewinn nach § 7g – so wie in der Anlage EÜR. Im Kaufjahr dürfen die Anschaffungskosten um den Abzug herabgesetzt werden (gleicht die Hinzurechnung aus, mindert aber die Abschreibung); die App rechnet ohne. Bitte mit dem Steuerberater abstimmen.

![Screenshot: Investitionsabzug](docs/bilder/investitionsabzug.png)

#### Steuer-Schätzung

Unter Finanzen → Übersicht steht, wie viel **Einkommensteuer, Solidaritätszuschlag und Kirchensteuer ungefähr auf deinen DJ-Gewinn** entfallen. Gerechnet wird nach dem Tarif des Jahres (§ 32a EStG 2024, 2025, 2026 – für spätere Jahre mit dem neuesten bekannten, das steht dann dabei), der Soli mit Freigrenze und Milderungszone, bei Zusammenveranlagung im Splittingverfahren.

- **Deine Angaben:** Veranlagung (einzeln/zusammen), **übrige Einkünfte** (z. B. Gehalt nach Werbungskosten, bei „zusammen“ von beiden), **Abzüge** (Vorsorge, Versicherungen, Spenden …), Kirchensteuer 8 oder 9 %, auf Wunsch der **erwartete Gewinn** des Jahres. Gespeichert nur in der App.
- **DJ-Anteil:** Steuer auf alles minus Steuer ohne den DJ-Gewinn – so zählt der Grundfreibetrag nur einmal, und der höhere Satz durch ein Gehalt kommt mit hinein.
- **Laufendes Jahr:** Der bisherige Gewinn wird hochgerechnet – nach dem Verlauf des Vorjahres (die meisten Feiern sind im Sommer und im Dezember), sonst gleichmäßig. Ganz am Anfang des Jahres zählt der bisherige Gewinn.
- **Vergleich:** Vorauszahlungen aus den [Steuer-Fristen](#steuer-fristen) (voraussichtliche Nachzahlung oder Erstattung) und deine Rücklage. Investitionsabzüge rechnet die Schätzung mit.

Nur eine Schätzung – ohne Kinderfreibeträge und Gewerbesteuer, keine Steuerberatung.

![Screenshot: Steuer-Schätzung](docs/bilder/steuer-schaetzung.png)

#### Rücklage fürs Finanzamt

Unter der Steuer-Schätzung steht, wie viel du **fürs Finanzamt zurücklegen** solltest. Standard seit 1.27 ist **nach der Steuer-Schätzung**: der Teil der geschätzten Jahressteuer, der auf den bisherigen Gewinn entfällt – abzüglich der Vorauszahlungen, die schon fällig waren, und dem, was du schon zurückgelegt hast. Gerundet wird auf volle 10 € nach oben.

- **✓ … zurückgelegt** trägt den Betrag als zurückgelegt ein, **Anderen Betrag …** einen anderen, **ändern** korrigiert die Summe des Jahres.
- Einmal im Monat erinnert die Startseite („🏦 Rücklage …“) und eine Benachrichtigung an den offenen Rest – bis du ihn für den Monat eingetragen hast.
- Unter **⚙ Einstellungen → Finanzen & Fahrten** lässt sich stattdessen ein **fester Anteil vom Gewinn** wählen (0 % blendet die Rücklage aus).

Das Geld selbst bewegt die App nicht – sie merkt sich nur, was du zurückgelegt hast.

![Screenshot: Rücklage](docs/bilder/ruecklage.png)

#### Jahresend-Check

Ab **November** steht unter Finanzen → Übersicht der **Jahresend-Check** (einmal im Jahr auch auf der Startseite und als Benachrichtigung):

- **Was 100 € mehr Gewinn kosten** – nach der Steuer-Schätzung, bzw. was 100 € Ausgaben sparen.
- **Kleingeräte bis 800 €** (netto; als Kleinunternehmer brutto) noch im Dezember bezahlt, zählen ganz in diesem Jahr – mit der ungefähren Ersparnis.
- **Teurere Anschaffungen** werden über Jahre abgeschrieben, im Dezember zählt nur ein Monat – hier hilft der [Investitionsabzug](#investitionsabzug--7g).
- **Offene Rechnungen** zählen erst, wenn das Geld da ist – was im Januar eingeht, gehört ins neue Jahr.
- **Regelmäßige Zahlungen** (Abos, Miete) zwischen 22.12. und 10.1. zählen nach der 10-Tage-Regel ins Jahr, zu dem sie gehören.
- Die **Vorauszahlung am 10.12.**, wenn sie in den Steuer-Fristen eingetragen ist.

Keine Steuerberatung – im Zweifel den Steuerberater fragen.

![Screenshot: Jahresend-Check](docs/bilder/jahresende.png)

#### Steuerbescheide

Kommt der **Einkommensteuerbescheid**, trägst du ihn unter Finanzen → Übersicht → **Steuerbescheide → ＋ Bescheid erfassen** ein:

- **Aus den Unterlagen:** Lädst du den Bescheid unter [Unterlagen](#unterlagen) hoch, erkennt die App ihn (am Dateinamen, am Titel oder am Text im PDF) und öffnet gleich dieses Fenster. Schon abgelegte Bescheide haben dort den Knopf **§ Als Steuerbescheid erfassen**. Die Datei liegt nur einmal da und ist mit dem Bescheid verknüpft („✓ Steuerbescheid erfasst“).
- **Dokument daneben:** Links steht der Bescheid (PDF oder Foto), rechts die Felder – so vergleichst du jede Zahl direkt.
- **Datei wählen** (PDF oder Foto): Die App liest die Zahlen vor (Jahr, Datum, festgesetzte Einkommensteuer, Soli und Kirchensteuer, Einkünfte aus Gewerbebetrieb, Nachzahlung oder Erstattung, Zahltag, neue Vierteljahres-Vorauszahlungen) – bitte prüfen. Die Datei kommt unter [Unterlagen](#unterlagen) („Finanzamt & Steuer“). Ohne Datei einfach von Hand eintragen.
- **Vergleich:** Gewinn laut Bescheid gegenüber dem Gewinn aus der EÜR (mit Investitionsabzug) und – für vergangene Jahre – die festgesetzte Steuer gegenüber der Steuer-Schätzung.
- **Neue Vorauszahlungen übernehmen** trägt die Beträge in die [Steuer-Fristen](#steuer-fristen) ein.
- **Einspruchsfrist:** ein Monat ab Bekanntgabe (Bescheiddatum + 4 Tage, vorsichtig gerechnet; Wochenende und Feiertag verschieben das Ende). Zwei Wochen vorher erscheint sie auf der Startseite und als Benachrichtigung – bis du **Passt** oder **Einspruch eingelegt** wählst.
- **Nachzahlung:** eine Woche vor dem Zahltag erinnert die App, bis **bezahlt** angehakt ist.

Keine Steuerberatung – maßgeblich ist der Bescheid.

![Screenshot: Steuerbescheide](docs/bilder/steuerbescheide.png)

#### EÜR & Export

Die EÜR des Jahres mit allen Einnahmen- und Ausgabenposten und dem Gewinn. Daneben steht die [Checkliste vor der Steuererklärung](#checkliste-vor-der-steuererklärung). **Export herunterladen** erzeugt das ZIP für den Steuerberater. Die Zuordnung zu den Zeilen der Anlage EÜR ist ein Vorschlag – bitte mit dem Steuerberater abgleichen.

![Screenshot: EÜR & Export](docs/bilder/euer.png)

#### Checkliste vor der Steuererklärung

Neben der EÜR steht die **Checkliste** des gewählten Jahres mit einem Balken „5 von 9 erledigt“. Von selbst geprüft werden:

- ungeprüfte Belege, bezahlte Rechnungen ohne Bezahlt-Datum (unter **nachtragen** mit einem Klick das Rechnungsdatum übernehmen oder einzeln eintragen), Fahrten ohne Kilometer, Tankbelege beim Privatauto, Bewirtungen ohne Angaben, Geschenke ohne Empfänger,
- nicht bestätigte Abo-Abbuchungen und [doppelt bezahlte Ausgaben](#doppelt-bezahlt),
- ob der Datencheck ohne Probleme war und ob es in den letzten 14 Tagen eine geprüfte Sicherung gibt.

Hinweise wie noch offene Rechnungen oder fehlende Belege stehen dabei, zählen aber nicht mit. Was die App nicht wissen kann, hakst du selbst ab (je Jahr gemerkt): **Kontoauszüge durchgesehen**, **bar erhaltenes Geld ohne Rechnung erfasst**, **privat bezahlte Ausgaben fürs Geschäft nachgetragen**. **ansehen** führt jeweils an die richtige Stelle. Unten geht es weiter mit **🔒 Jahr abschließen …** (ab dem 11. Januar des Folgejahres) und **✉ An den Steuerberater senden …**. Ist alles erledigt, steht da „Alles erledigt – bereit für die Steuererklärung“.

#### DATEV-Export

Arbeitet dein Steuerberater mit DATEV, liest er einen **Buchungsstapel** direkt ein, statt abzutippen. Unter ⚙ Einstellungen → Finanzen & Fahrten → **Steuerberater & DATEV** trägt man **Beraternummer** und **Mandantennummer** ein (beides vom Steuerberater) und wählt **SKR 03 oder SKR 04**. Danach öffnet **DATEV-Export …** unter EÜR & Export zuerst eine Vorschau:

- jede Buchung mit Datum, Belegnummer, Text, Soll- und Habenkonto (mit Namen) und Betrag; 📎 = es gibt eine Belegdatei,
- Hinweise, z. B. auf Ausgaben unter „Sonstige“ (gelb markiert – passt eine Kategorie besser?) oder ohne Beleg,
- **⇩ Nur Buchungsstapel** (`EXTF_Buchungsstapel_2026.csv`) oder **⇩ Mit Belegen (ZIP)** – jede Datei beginnt mit der Belegnummer ihrer Buchung (Rechnungsnummer, `A12` für Ausgaben).

Enthalten sind Zahlungseingänge (auch Teilzahlungen und Erstattungen), sonstige Einnahmen, Ausgaben (Privatanteil auf Privatentnahme), die Kilometerpauschale und die Abschreibung. Die Konten sind übliche Vorschläge – unter **Konten anpassen** lässt sich jedes ändern. **Bitte die Konten mit dem Steuerberater abstimmen.** Ist DATEV eingerichtet, liegt der Stapel auch im Export (Ordner `DATEV`).

![Screenshot: DATEV-Vorschau](docs/bilder/datev.png)

#### An den Steuerberater senden

Mit der Mailadresse des Steuerberaters (⚙ Einstellungen → Finanzen & Fahrten → Steuerberater & DATEV) und eingerichtetem E-Mail-Versand schickt **✉ An Steuerberater senden …** die Unterlagen des Jahres über dein Postfach: den **Export**, den **DATEV-Buchungsstapel** oder den **DATEV-Buchungsstapel mit Belegen**. Betreff und Text sind vorausgefüllt und änderbar, auf Wunsch geht eine Kopie an dich; darunter steht, was zuletzt verschickt wurde. Mails über 20 MB nehmen viele Postfächer nicht an – dann fragt die App, ob sie **ohne die Belege** senden soll; den Export mit Belegen lädt man herunter und gibt ihn anders weiter (z. B. per Cloud-Link).

![Screenshot: An den Steuerberater senden](docs/bilder/steuerberater.png)

#### Jahr abschließen

Ist ein Jahr fertig, schließt man es unter **EÜR & Export** ab – ab dem 11. Januar des Folgejahres, nach den 10 Tagen um den Jahreswechsel. **Ein Jahr wird nie von selbst gesperrt**: Bis man es abschließt, lässt sich alles ändern. Die Startseite erinnert dezent daran (ausblendbar). **Jahr abschließen …** führt in drei Schritten durch:

1. **Prüfen** – rot markierte Punkte müssen erledigt sein (ungeprüfte Belege, Fahrten ohne Kilometer, Tankbelege beim Privatauto …); **ansehen** öffnet die Stelle, unten rechts geht es zurück. Gelb markierte bestätigt man mit einem Klick: noch offene Rechnungen (oder mit Datum als bezahlt eintragen) und regelmäßige Zahlungen in den 10 Tagen um Silvester (**10-Tage-Regel**, z. B. Handyvertrag oder Versicherung: zu welchem Jahr gehört sie?).
2. **Kontrollieren** – Einnahmen, Ausgaben und Gewinn im Vergleich zum Vorjahr, dazu die Kleinunternehmer-Grenze.
3. **Abschließen** – die App legt ein Paket an (`Jahresabschluss_2025_Fassung_1.zip`): Abschlussblatt als PDF, EÜR und alle Tabellen, alle Rechnungen und Belege im Original, eine Liste mit Prüfsummen (SHA-256). Ändert sich eine Datei, stimmt die Prüfsumme nicht mehr.

![Screenshot: Jahr abschließen – Prüfen](docs/bilder/jahresabschluss.png)

Danach ist das Jahr **gesperrt**: Einträge tragen ein 🔒 und lassen sich **ansehen**, aber nicht ändern, löschen oder mit Datum im Jahr neu anlegen. Die Sperre gilt auf allen Wegen – auch für Hintergrundaufgaben wie die Kilometerberechnung. Weiter geht: Rechnungen erneut verschicken, herunterladen, exportieren, eine offene Rechnung des Jahres später als bezahlt markieren (zählt dann im Zahlungsjahr), ein Gerät aus dem Jahr später verkaufen. Paket und Abschlussblatt liegen unter EÜR & Export und sind in der Datensicherung enthalten.

![Screenshot: Jahr abgeschlossen](docs/bilder/jahr-abgeschlossen.png)

**Wieder öffnen** geht jederzeit, mit einem kurzen Grund – Vorschläge zum Antippen (z. B. „Beleg nachgereicht“, „Korrektur vom Steuerberater“), eigene Gründe merkt sich die App. Das alte Paket bleibt. Beim nächsten Abschluss entsteht Fassung 2; das Abschlussblatt zeigt alle Fassungen, den Grund und die Änderung beim Gewinn.

![Screenshot: Jahr wieder öffnen](docs/bilder/jahr-oeffnen.png)

#### Umsatzsteuer

Die Karte **Umsatzsteuer** unter **Finanzen → Übersicht** hat zwei Seiten:

- **Als Kleinunternehmer – Umstieg vormerken:** Liegt der Umsatz eines Jahres über 25.000 €, gilt die Kleinunternehmerregelung ab dem nächsten Jahr nicht mehr. Unter **Umsatzsteuer ab 1.1. …** → **Umstieg vormerken** merkt sich die App das Jahr. Bis dahin zeigt die Karte, was zu tun ist (Preise sind danach Nettopreise, Ist-Versteuerung beantragen, Voranmeldung, Vorsteuer bei Ausgaben, Steuerberater), und listet Angebote und Verträge für Feiern ab dem Umstieg, die noch ohne Umsatzsteuer geschrieben sind – dort mit dem Kunden klären, ob der Preis die Umsatzsteuer schon enthält. Am 1.1. schaltet die App die Kleinunternehmerregelung selbst aus (auch wenn sie über Neujahr läuft); das Vorjahr und frühere Jahre bleiben Kleinunternehmer-Jahre. **Vormerkung aufheben** nimmt es zurück. Ein Wechsel mitten im Jahr (z. B. über 100.000 €) geht wie bisher unter ⚙ Einstellungen → Steuer – am besten mit dem Steuerberater.
- **Ohne Kleinunternehmerregelung – Voranmeldung:** Je Monat oder Quartal (Auswahl wie bei den [Steuer-Fristen](#steuer-fristen)) stehen die Werte zum Abtippen in ELSTER: **Umsätze 19 %** (Kennzahl 81, volle Euro), bei 7 % Kennzahl 86, die Umsatzsteuer, die **Vorsteuer** aus den Ausgaben (Kennzahl 66, auch aus Anschaffungen) und die **Zahllast** (Kennzahl 83; negativ = Erstattung), dazu der Abgabetermin. Gerechnet wie die EÜR: Umsätze nach Zahlungseingang (Ist-Versteuerung nach § 20 UStG – beim Finanzamt beantragen), Vorsteuer nach Bezahlt-Datum. Nicht berücksichtigt: Dauerfristverlängerung und § 13b (Leistungen ausländischer Anbieter). Keine Steuerberatung, die App übermittelt nichts an ELSTER.

![Screenshot: Umstieg auf Umsatzsteuer vormerken](docs/bilder/umsatzsteuer.png)

#### Kleinunternehmer und Fahrzeug je Jahr

Die Einstellungen unter ⚙ gelten für das laufende Jahr. Frühere Jahre behalten ihre Werte – wer z. B. ab Januar umsatzsteuerpflichtig wird, ändert damit nicht die EÜR des Vorjahres. Unter ⚙ Einstellungen → Steuer → **Frühere Jahre** lassen sich offene Jahre gezielt anpassen.

Die App ersetzt keinen Steuerberater und übermittelt nichts an ELSTER. Das Paket mit Prüfsumme macht Änderungen sichtbar, ist aber keine zertifizierte, revisionssichere Archivierung.

#### Aufbewahrungsfristen

Unten unter **EÜR & Export** zeigt die Karte **Aufbewahrungsfristen** je vergangenem Jahr, was gespeichert ist (Rechnungen, Belege, Angebote, Verträge, Fahrten, Jahresabschluss) und bis wann es aufzuheben ist:

| Was | Frist | Beispiel 2017 |
|---|---|---|
| Rechnungen und Belege (Buchungsbelege) | 8 Jahre ab Ende des Jahres | bis 31.12.2025 |
| EÜR, Jahresabschluss, Aufzeichnungen | 10 Jahre ab Ende des Jahres, in dem sie entstehen – die EÜR 2017 entsteht 2018 | bis 31.12.2028 |

Etwas gehört zum spätesten Jahr, in dem es eine Rolle spielt – eine Rechnung von Dezember 2017, die im Januar 2018 bezahlt wurde, zählt zu 2018. **Jahr aufräumen …** gibt es erst, wenn alle Fristen des Jahres abgelaufen sind (für 2017 ab dem 01.01.2029). Vorher lädt die App eine **Sicherung** herunter; erst wenn du bestätigst, dass sie gespeichert ist, wird gelöscht. Belege kommen in den Papierkorb, Rechnungen, Angebote, Verträge, Fahrten, sonstige Einnahmen und der Jahresabschluss des Jahres werden gelöscht. Kunden bleiben.

Nie angefasst werden deine **Unterlagen**, alles in **Paperless**, die PDF-Dateien im Rechnungsordner und Belege zu **Anlagegütern** (die Abschreibung läuft über Jahre). Keine Rechtsberatung: Läuft noch etwas beim Finanzamt (Außenprüfung, Einspruch, vorläufiger Bescheid), endet die Frist nicht.

#### Alte Kundendaten löschen (DSGVO)

In derselben Karte schlägt die App Kunden vor, die **keine Rechnung** mehr in der App haben und seit über **10 Jahren** kein Angebot, keinen Vertrag und keine Barzahlung hatten (nach „Jahr aufräumen“ merkt sie sich den letzten Auftrag). Wer noch eine Rechnung hat, steht dort nie – die muss aufbewahrt werden. Kunden anhaken, Sicherung speichern, bestätigen: Gelöscht werden Stammdaten, Notizen und Erinnerungen und die alten Angebote, Verträge und Barzahlungs-Vermerke dieser Kunden. Kunden aus der Zeit vor 1.21 gelten ab dem Update als angelegt – sie erscheinen frühestens nach 10 Jahren ohne Auftrag.

![Screenshot: Aufbewahrungsfristen](docs/bilder/aufbewahrung.png)

#### Datenschutzhinweis und Verarbeitungsverzeichnis

Seit 1.30 schreibt die App unter **⚙ Einstellungen → Datenschutz** zwei Texte, die die DSGVO von dir verlangt – aus deinen Einstellungen, ohne dass du etwas ausfüllen musst. Genannt wird nur, was du wirklich nutzt: Mail-Versand, Steuerberater, Kartendienst (OpenStreetMap), Postfach, Paperless, verschlüsselte Sicherung. Ändert sich etwas, passt sich der Text von selbst an. Beides ist ein Vorschlag, keine Rechtsberatung.

- **Datenschutzhinweis für Kunden** (Art. 13): wer verantwortlich ist, welche Daten du wozu speicherst, wer sie bekommt, wie lange du sie aufhebst und welche Rechte deine Kunden haben – in der Sie-Form. **PDF ansehen** zeigt ihn; mit dem Haken **an Angebote und Verträge hängen** geht er beim Mailversand automatisch als `Datenschutzhinweis.pdf` mit. Der Vertragsabschnitt „Datenschutz“ verweist darauf.
- **Verzeichnis der Verarbeitungstätigkeiten** (Art. 30): deine eigene Übersicht – Kunden und Rechnungen, Erinnerung an Stammkunden, Buchhaltung und Belege, Fahrten, Mail-Versand, Datensicherung, dazu die **Maßnahmen** zum Schutz der Daten. Was du selbst noch erledigen musst (z. B. Sicherungs-Passwort, Festplattenverschlüsselung), steht dort ausdrücklich. Eigene Ergänzungen kommen ins Feld darunter. **In Unterlagen ablegen** speichert die aktuelle Fassung als PDF unter **Unterlagen → Gewerbe**; frühere Fassungen bleiben liegen.

Mit deinem Mail-Anbieter brauchst du außerdem einen Vertrag zur Auftragsverarbeitung – den bieten die großen Anbieter meist direkt im Kundenkonto an.

#### Export für die Betriebsprüfung

Kommt eine Betriebsprüfung, darf das Finanzamt die Daten als Datei verlangen („Datenträgerüberlassung“ nach den GoBD). Unter **Finanzen → EÜR & Export → ⇩ Für die Betriebsprüfung** entsteht dafür eine ZIP-Datei für das gewählte Jahr:

- **Tabellen** (CSV, UTF-8): Rechnungen, Rechnungspositionen, Zahlungseingänge, sonstige Einnahmen, Ausgaben, Fahrten und der Änderungsverlauf der Rechnungen,
- **index.xml** mit der Beschreibung jeder Tabelle und Spalte nach dem Beschreibungsstandard des Finanzamts, dazu die passende `gdpdu-01-09-2004.dtd` – Prüfprogramme wie IDEA lesen damit alles auf einmal ein,
- die **Rechnungen als PDF** und die **Belege** der Ausgaben (Dateiname beginnt mit der Nummer der Ausgabe aus der Tabelle),
- die **Verfahrensdokumentation** als PDF und der Änderungsverlauf der Ausgaben,
- eine **LIESMICH.txt** mit Inhalt und Zeilenzahlen.

Die Daten sind dieselben wie in der App; es wird nichts verändert. Keine Steuerberatung – bei einer Prüfung am besten zusammen mit dem Steuerberater herausgeben.

#### Verfahrensdokumentation

Die GoBD verlangen eine Beschreibung, wie du deine Buchführung machst: wie Rechnungen entstehen, wie Belege hereinkommen und geprüft werden, wo alles liegt, wie es gesichert wird. Unter **Finanzen → EÜR & Export → Verfahrensdokumentation** schreibt die App diese Beschreibung aus deinen Einstellungen (Nummernkreis, Paperless, Postfach, Sicherung, Kleinunternehmer …). Unter **Eigene Ergänzungen** trägst du ein, was die App nicht wissen kann, z. B. wer dir hilft. Abschnitt „Ersetzendes Scannen“ beschreibt, wie Papierbelege erfasst werden – damit darfst du das Papier nach dem Scannen und Prüfen wegwerfen (außer Belegen, die im Original aufbewahrt werden müssen).

**PDF ansehen** zeigt die aktuelle Fassung, **In Unterlagen ablegen** speichert sie mit Datum unter Dokumente → Unterlagen – so ist belegt, welche Fassung wann galt. Nach größeren Änderungen (neuer Scanner, Paperless, Steuerberater) einfach neu ablegen.

![Screenshot: Verfahrensdokumentation](docs/bilder/verfahrensdoku.png)

#### Steuer-Fristen

Unter **⚙ Einstellungen → Finanzen & Fahrten → Steuer-Fristen** hakst du an, woran die App erinnern soll – jede Frist einzeln:

- **Steuererklärung abgeben** – von Anfang an angehakt: 31.07. des Folgejahres, mit Steuerberater Ende Februar des übernächsten Jahres (automatisch mit Steuerberatung, wenn eine Steuerberater-Mail eingetragen ist; umschaltbar),
- **Einkommensteuer-Vorauszahlung** am 10.3., 10.6., 10.9. und 10.12. – wenn das Finanzamt sie festgesetzt hat. Beträge laut Vorauszahlungsbescheid auf Wunsch einzeln für **Einkommensteuer, Kirchensteuer und Solidaritätszuschlag** (am selben Tag fällig); die Erinnerung zeigt z. B. „Einkommensteuer 400,00 € + Kirchensteuer 36,00 € = 436,00 €“,
- **Gewerbesteuer-Vorauszahlung** am 15.2., 15.5., 15.8. und 15.11. (nur, wenn die Gemeinde welche festgesetzt hat),
- **Umsatzsteuer-Voranmeldung** am 10. des Folgemonats bzw. -quartals – nur ohne Kleinunternehmerregelung; „keine“, wenn du nur die Jahreserklärung abgibst.

Vorauszahlungen sind aus, bis du sie anhakst – musst du nichts vorauszahlen, erinnert die App trotzdem an die Steuererklärung. Ganz ohne Erinnerung: alle Haken entfernen.

Fällt ein Termin auf ein Wochenende oder einen Feiertag, gilt der nächste Werktag. Kurz vorher erscheint die Frist auf der Startseite unter „Heute wichtig“ und als Benachrichtigung „Steuer-Frist naht“. Ein Klick zeigt Datum und Betrag, **✓ Erledigt** blendet sie aus, **Zum Export** führt zu EÜR & Export. Keine Steuerberatung – maßgeblich sind deine Bescheide.

![Screenshot: Steuer-Fristen](docs/bilder/steuerfristen.png)

## Einstellungen

Alle Einstellungen werden **in der App** gemacht: oben rechts auf **⚙** klicken. Links stehen die Themen – **Absender & Bank, Rechnungen & Angebote, E-Mail, Belege & Ablage, Finanzen & Fahrten, Datensicherung, Benachrichtigungen, Über die App** –, rechts die Einstellungen dazu; **Einstellungen speichern** bleibt unten immer sichtbar. Fehlen Angaben für Rechnungen, zeigt ein roter Punkt am Thema, wo. Auf dem Handy stehen die Themen als Leiste oben.

![Screenshot: Einstellungen](docs/bilder/einstellungen.png)

| Bereich | Felder |
|---|---|
| Absender | Name (Absender, Gruß, Kontoinhaber), Straße, PLZ und Ort, Telefon, Ort vor dem Datum („Musterstadt, den …“) |
| Bankverbindung | Bank, abweichender Kontoinhaber, IBAN, BIC, QR-Code zum Bezahlen (GiroCode) drucken |
| Steuer | Steuernummer, Kleinunternehmer (§ 19 UStG) – Hinweis auf die Steuerbefreiung (ab Belegdatum 18.11.2026: „Steuerbefreiung nach § 19 UStG (Kleinunternehmerregelung)“, ältere Belege behalten ihre ursprüngliche Formulierung); ohne Kleinunternehmerregelung: Umsatzsteuersatz (19 % / 7 %) und optional USt-IdNr. |
| Aussehen der PDFs | Stil der Rechnungen, Angebote und Mahnungen (Bisher, Klassisch, Kräftig, Farbig), Akzentfarbe per Farbwähler, Logo (freiwillig), Vorschau als PDF – siehe [Aussehen der PDFs](#aussehen-der-pdfs) |
| Nummern & Fristen | Rechnungen ab Nr., Angebote ab Nr. (danach wird automatisch hochgezählt), Gültigkeit neuer Angebote in Tagen; **Nummernformat** je Rechnungen und Angebote: Präfix (z. B. „RE-“), Jahr davor („RE-2026-038“) und auf Wunsch jedes Jahr wieder ab 1 – ohne Neubeginn wird einfach weitergezählt, schon geschriebene Nummern bleiben |
| Ablage & Paperless | Ordner für PDF-Kopien (Standard `/share/rechnungen`), **Belege-Ordner** (Standard `/share/belege`, wird automatisch eingelesen) mit „Eingelesene Dateien verschieben“, „Paperless-ngx ist installiert“, Paperless-Eingangsordner; **Belege aus Paperless** |
| Finanzen & Fahrten | Fahrzeug (Privatfahrzeug mit Kilometerpauschale / Betriebsfahrzeug), Kilometersatz, Startadresse (Standard: eigene Adresse), Kartendienst OpenStreetMap ein/aus, „Fahrt erfassen“ bei neuen Rechnungen; **Rücklage fürs Finanzamt** nach der Steuer-Schätzung (Standard) oder in % vom Gewinn (0 = aus); **Zeitaufwand je Auftritt** (Vorbereitung, Aufbau, Abbau – für den Stundenlohn); **Steuerberater & DATEV**: Mailadresse des Steuerberaters, Berater- und Mandantennummer, Kontenrahmen (SKR 03/04), eigene Konten |
| E-Mail-Versand | eigene E-Mail-Adresse, Anbieter-Vorlage, Postausgangsserver (SMTP), Port, Verschlüsselung, Benutzername, Passwort, „Antworten an“, Kopie an mich, Textvorlagen für Rechnung / Angebot / Mahnung |

Unten auf der Seite steht außerdem die installierte Version mit **Was ist neu?**.

**Protokoll herunterladen** (⚙ Einstellungen → Über die App, seit 1.27.6): Die App schreibt ihre Meldungen, Warnungen und Fehler mit Uhrzeit in `protokoll.txt` im Datenordner (Home Assistant: `/data`, zusätzlich wie bisher im Add-on-Protokoll; Desktop: `Dokumente/DJ Office Studio/Daten`). Der Knopf lädt davon die letzten Einträge als Textdatei herunter – oben stehen Version und System. **E-Mail-Adressen und IBANs sind darin unkenntlich gemacht**, damit man das Protokoll weitergeben kann, wenn etwas nicht klappt; Kunden- oder Dateinamen können trotzdem vorkommen. Wird die Datei größer als 5 MB, legt die App sie beim Start als `protokoll.1.txt` beiseite.

Die Angaben erscheinen in Absenderzeile, Gruß und Fußzeile jeder Rechnung und jedes Angebots. Fehlen Angaben für vollständige Rechnungen – Name, Straße, PLZ und Ort, IBAN und ohne Kleinunternehmerregelung die Steuernummer oder USt-IdNr. –, zeigt die App oben einen Hinweis, was fehlt, mit Link zu den Einstellungen.

> **Umstieg von älteren Versionen:** Bis Version 0.8 wurden diese Werte in Home Assistant unter *Einstellungen → Apps → DJ Office Studio → Konfiguration* eingetragen. Version 0.9.0 übernimmt sie beim ersten Öffnen der App automatisch in die eigenen Einstellungen; ab 0.9.1 gibt es die Felder in Home Assistant nicht mehr. Wer direkt von 0.8 oder älter auf 0.9.1 oder neuer aktualisiert, trägt die Werte einmal unter ⚙ neu ein.


### Aussehen der PDFs

Unter **⚙ Einstellungen → Rechnungen & Angebote → Aussehen der PDFs** wählst du, wie Rechnungen, Angebote und Mahnungen aussehen:

- **Bisher** – das gewohnte Layout mit Tabelle (Standard, ändert sich nicht).
- **Klassisch** – Serifenschrift, feine Doppellinie, doppelt unterstrichener Gesamtbetrag.
- **Kräftig** – dunkler Balken oben mit Titel und Nummer, Gesamtbetrag in einem dunklen Block.
- **Farbig** – Farbstreifen am Rand, Titel und Betrag in der Akzentfarbe, Eckdaten in Kacheln.

Für die drei neuen Stile gibt es eine **Akzentfarbe** (Farbwähler; „Farbe des Stils“ setzt sie zurück) und ein **Logo** (PNG, JPG oder WebP – freiwillig, ohne Logo sieht der Kopf genauso fertig aus). Sehr helle Farben dunkelt die App für Schrift automatisch ab, damit alles lesbar bleibt. **Vorschau als PDF** zeigt eine Beispielrechnung mit deinem Absender und einem ausgedachten Kunden – auch vor dem Speichern.

- Der Stil gilt für neue Belege und Entwürfe. **Schon ausgestellte Rechnungen und Mahnungen behalten ihr Aussehen** (Stil, Farbe und Logo werden beim Ausstellen mit festgehalten) – auch beim erneuten Herunterladen.
- Alle Stile können alles, was das bisherige Layout kann: Anzahlungs-, Schluss- und Stornorechnungen, Umsatzsteuer, Englisch, Veranstaltungsort, GiroCode, E-Rechnung und mehrere Seiten (dann mit Seitenzahlen).
- Das Logo liegt in der Datenbank und ist damit in jeder Sicherung enthalten.

![Beispiel: die Stile Klassisch, Kräftig und Farbig](docs/bilder/pdf-stile.png)

### Handbuch in der App

Diese Anleitung gibt es auch in der App: **⚙ Einstellungen → Über die App → 📖 Handbuch** (oder „Handbuch“ in der Schnellsuche). Links stehen alle Abschnitte, rechts der Text mit Bildern; die Suche oben markiert die Fundstellen und zeigt links nur noch die passenden Abschnitte. Das Handbuch ist in die App eingebaut und geht auch ohne Internet.

![Screenshot: Handbuch](docs/bilder/handbuch.png)

### Benachrichtigungen

Unter **⚙ Einstellungen → Benachrichtigungen** schaltest du ein, dass die App sich von selbst meldet:

- **Wann:** einmal am Tag zur eingestellten Uhrzeit (Standard 9:00 Uhr) eine Meldung mit allem, was **neu** ansteht. Jeder Punkt kommt nur einmal – eine überfällige Rechnung nach einer Woche noch einmal, falls sie dann immer noch offen ist. Neue Belege aus dem Postfach melden sich gleich nach dem Abholen.
- **Was:** Rechnung überfällig, Vertrag seit einer Woche nicht unterschrieben zurück, Angebot nachfragen, neue Belege aus dem Postfach, Sicherung fällig, Belege fehlen noch (seit einer Woche, dann wöchentlich), Abo-Kündigungsfrist naht, Garantie läuft ab, Frist einer Unterlage naht, Problem bei Sicherung, Daten oder Speicher (seit 1.22, siehe [Prüfung & Speicher](#prüfung--speicher)), Anzahlung vor der Feier noch offen, Frist für einen Investitionsabzug endet (beide seit 1.26), Rücklage für diesen Monat, Einspruchsfrist oder Nachzahlung eines Steuerbescheids, Jahresend-Check (alle drei seit 1.27), **Rechnung schreiben am Morgen nach der Feier** (seit 1.28: einmal am Tag nach einer Feier aus einem Vertrag oder angenommenen Angebot, zu der es noch keine Rechnung und keinen Barzahlungs-Vermerk gibt – bis zu 7 Tage danach) – jedes einzeln abschaltbar. Darunter zeigt die App, was gerade anstehen würde.
- **Wohin – Home Assistant:** an der **Glocke** in der Seitenleiste von Home Assistant, nicht aufs Handy. Eine neue Meldung ersetzt die vorige. Dafür darf das Add-on seit 1.17 die Home-Assistant-Schnittstelle nutzen – nur für diese Meldung.
- **Wohin – Desktop-Version:** als Mitteilung von Windows bzw. macOS. Gemeldet wird, solange die App geöffnet ist. Auf dem Mac erscheint sie als Mitteilung von „Skripteditor“; falls nichts kommt, unter Systemeinstellungen → Mitteilungen erlauben.
- **Probemeldung senden** prüft die Einrichtung.

### E-Mail-Versand

Die App verschickt über den **Postausgangsserver (SMTP) deines eigenen Postfachs** – das funktioniert mit jedem Anbieter. Unter ⚙ Einstellungen → E-Mail-Versand die eigene Adresse eintragen: Bei bekannten Anbietern werden Server, Port und Verschlüsselung automatisch vorgeschlagen, alles andere (eigene Domain, Webhoster, eigener Server) wird von Hand eingetragen. Mit **Testmail an mich senden** lässt sich die Einrichtung vor dem Speichern prüfen.

- **Freischalten / App-Passwort:** Bei WEB.DE, GMX und freenet muss der Zugriff über externe Programme (POP3/IMAP/SMTP) erst im Postfach erlaubt werden. Gmail, iCloud und Yahoo brauchen ein eigenes **App-Passwort** statt des normalen Passworts, T-Online das separate E-Mail-Passwort. Die App zeigt den passenden Hinweis beim gewählten Anbieter an.
- **Gesendet-Ordner:** Per SMTP verschickte Mails landen nicht automatisch im „Gesendet“-Ordner des Postfachs. Deshalb gibt es die Option **Kopie an mich** (BCC) – dann liegt jede verschickte Mail auch im Posteingang.
- **Passwort:** Es wird nur lokal in der Datenbank der App gespeichert, nie an die Oberfläche zurückgegeben und ist **nicht** in der herunterladbaren Sicherung enthalten. Nach dem Einspielen einer Sicherung auf einem anderen Gerät einmal neu eintragen.
- **Textvorlagen:** Betreff und Text für Rechnung, Angebot und Mahnung sind frei änderbar, mit Platzhaltern wie `{kunde}`, `{nummer}`, `{betrag}`, `{faellig}`, `{gueltig_bis}`, `{stufe}`, `{frist}`. Eine Zeile, deren Platzhalter leer bleibt (z. B. Rechnung ohne Zahlungsfrist), entfällt automatisch. Darunter stehen die kurzen **Textvorlagen für WhatsApp**.

### Paperless-ngx

Ist unter ⚙ Einstellungen „Paperless-ngx ist installiert“ eingeschaltet, gibt es im Archiv bei markierten Rechnungen und in der Angebotsliste bei markierten Angeboten den Button **⇪ An Paperless senden** (sonst ist er ausgeblendet). Jede Rechnung wird als komplette PDF-Datei (z. B. `Rechnung_037_311026.pdf`) in den Eingangsordner von Paperless gelegt – Titel, Korrespondent, Dokumenttyp, Tags usw. vergibt Paperless anschließend selbst (z. B. über Zuweisungsregeln oder die automatische Zuordnung). Übertragene Rechnungen sind im Archiv mit „Paperless ✓“ gekennzeichnet; ein Klick darauf setzt die Markierung zurück (z. B. wenn das Dokument in Paperless gelöscht wurde).

- Der Paperless-Eingangsordner muss auf den Eingangsordner (consume) der Paperless-App zeigen – welcher das ist, steht in der Konfiguration der Paperless-App. In Home Assistant muss der Ordner unter `/share` oder `/media` liegen, damit DJ Office Studio darauf zugreifen kann; in der Desktop-Version geht jeder erreichbare Ordner (z. B. ein Netzlaufwerk).
- Existiert der Ordner nicht, meldet die App einen Fehler, statt ihn anzulegen – so landen keine PDFs unbemerkt im falschen Ordner.

**Ausgaben-Belege aus Paperless** (Finanzen → Ausgaben) – erscheint nur, wenn „Paperless-ngx ist installiert“ angehakt ist:

- **Am einfachsten – Ablage lesen:** Legt Paperless die Ausgaben per Speicherpfad in einem eigenen Ordner ab (z. B. `DJ/{{ created_year }}/Ausgaben/…`), klickt man auf **Ausgaben-Ordner von Paperless suchen**. Die App sucht in `/share` und `/media` nach dem Ordner „Ausgaben“ in der Ablage von Paperless (`…/documents/originals/…`), trägt ihn als Belege-Ordner ein – mit `*` für alle Jahre, z. B. `…/originals/DJ/*/Ausgaben` – und liest ihn ab dann automatisch. Die Dateien bleiben unverändert liegen (nur lesen), neue Belege kommen von selbst dazu. Voraussetzung: Die Ablage von Paperless liegt unter `/share` oder `/media` (Einstellung des Paperless-Add-ons).
- **Alternativ – über die Schnittstelle:** Liegen die Belege nicht in einem eigenen Ordner, holt **⇩ Aus Paperless abholen** alle Dokumente mit einem Tag. Einrichten:

1. **Paperless-Benutzername und -Passwort** eintragen (dieselbe Anmeldung wie in Paperless) und **Mit Paperless verbinden** klicken. Die App findet das Paperless-Add-on in Home Assistant selbst, holt sich einen Zugangsschlüssel (API-Token) und speichert das Passwort nicht.
2. Den **Tag der Ausgaben-Belege** wählen – heißt ein Tag z. B. „Ausgaben“ oder „Belege“, ist er schon vorausgewählt. Die Auswahl wird sofort gespeichert.

Unter *Erweitert* lassen sich Adresse und API-Token auch von Hand eintragen – nötig für die **Desktop-Version** (Adresse im Heimnetz, z. B. `http://homeassistant.local:8000`; dafür muss das Add-on seinen Port freigeben) oder wenn Paperless nicht als Add-on läuft. In Home Assistant fragt die App dafür den Supervisor nach den installierten Add-ons (Berechtigung `hassio_api`, nur lesend).

**Belege-Ordner allgemein:** Was im Belege-Ordner landet, liest die App jede Minute und beim Öffnen der Ausgaben ein; erkannte Belege erscheinen unter „Neu – bitte prüfen“. Ist „Eingelesene Dateien verschieben“ an (Standard), wandern sie danach in den Unterordner `übernommen` (unlesbare nach `nicht lesbar`); aus = nur lesen, die App merkt sich, was sie schon kennt. Dateien, die gerade noch geschrieben werden, wartet sie kurz ab. Doppelte Belege werden erkannt.

**Was nie eingelesen wird:** der Ordner für PDF-Kopien und der Paperless-Eingangsordner der App (sonst kämen die eigenen Rechnungen als Ausgaben zurück) und – solange „verschieben“ an ist – die Ablage von Paperless (`…/documents/originals`, `…/archive`). Ein zu allgemeiner Belege-Ordner wie `/share`, `/media` oder der Benutzerordner wird abgelehnt, ebenso die Ablage von Paperless mit „verschieben“ – dafür gibt es das Nur-Lesen.

Beim Abholen über die Schnittstelle kommen alle Dokumente mit dem Tag – auch aus früheren Jahren –, die noch nicht übernommen sind. Die App speichert eine Kopie (PDFs, XML und Mails im Original, damit E-Rechnungen vollständig bleiben; Scans und Fotos als PDF mit Texterkennung aus Paperless), damit Export und Sicherung auch ohne laufendes Paperless funktionieren. Lieferant (Korrespondent) und Datum kommen aus Paperless, der Betrag wird aus dem Text gelesen; die Belege stehen dann unter **Neu – bitte prüfen**. Wurde ein Beleg schon von Hand hochgeladen, wird er nur verknüpft und nicht doppelt angelegt. In Paperless wird nichts verändert. Der API-Token wird wie das E-Mail-Passwort nur lokal gespeichert und ist nicht in der Sicherung enthalten.

## Installation

DJ Office Studio läuft entweder als App in Home Assistant oder eigenständig unter Windows und macOS – Funktionen und Oberfläche sind gleich.

### In Home Assistant

1. In Home Assistant **Einstellungen → Apps → App-Store** öffnen.
2. Oben rechts **⋮ → Repositories** wählen und diese URL hinzufügen:
   ```
   https://github.com/DJMalte96/dj-office-studio
   ```
3. **DJ Office Studio** im App-Store auswählen und **Installieren**. Beim ersten Mal wird das Image gebaut – das dauert ein paar Minuten.
4. **Starten** und „In Seitenleiste anzeigen“ aktivieren.
5. Beim ersten Öffnen führt der [Einrichtungs-Assistent](#einrichtung-beim-ersten-start) durch Absender, Steuer, Bankverbindung und Nummern; alles Weitere unter **⚙** (siehe [Einstellungen](#einstellungen)).

> Das Repository hieß früher `ha-rechnungen`. Wer es unter der alten Adresse schon in Home Assistant eingetragen hat, lässt es einfach so – GitHub leitet weiter, Updates kommen weiterhin an. Bitte **nicht** entfernen und neu hinzufügen: Home Assistant würde die App sonst als neue App behandeln.

### Ohne Home Assistant (Windows / Mac)

DJ Office Studio gibt es auch als eigenständige App für **Windows** und **macOS** – ohne Home Assistant, ohne Python, ohne Docker. Funktionen und Oberfläche sind dieselben.

**Herunterladen:** Auf der GitHub-Seite unter **[Releases](https://github.com/DJMalte96/dj-office-studio/releases/latest)** die passende Datei laden:

| System | Datei |
|---|---|
| Windows 10/11 | `DJ-Office-Studio-…-Windows-Setup.exe` |
| Mac mit Apple-Chip (M1 und neuer) | `DJ-Office-Studio-…-macOS-AppleSilicon.zip` |
| Mac mit Intel-Prozessor | `DJ-Office-Studio-…-macOS-Intel.zip` |

**Windows:** `…-Windows-Setup.exe` doppelklicken und durchklicken – wie bei jedem anderen Programm. Warnt Windows („Der Computer wurde durch Windows geschützt“), auf **Weitere Informationen → Trotzdem ausführen** klicken; die App ist nicht kostenpflichtig signiert, daher die Warnung. Der Installer braucht **keine Administratorrechte**, legt die App unter `%LOCALAPPDATA%\Programs\DJ Office Studio` ab und richtet einen Eintrag im **Startmenü** und (abwählbar) eine **Desktop-Verknüpfung** ein. Entfernen lässt sie sich wie jedes Programm unter *Einstellungen → Apps* – deine Daten im Dokumente-Ordner bleiben dabei erhalten.

*Bisher als ZIP entpackt?* Bis 1.27.6 gab es die Windows-Version als ZIP (Ordner mit `DJ Office Studio.exe` und `_internal` – die `.exe` läuft nur zusammen mit diesem Ordner). Solche Ordner macht **Jetzt aktualisieren** ab 1.27.7 an Ort und Stelle zu einer richtigen Installation. Oder einfach die Setup-Datei ausführen: Die App startet mit denselben Daten, den alten Ordner danach löschen. Die ZIP gab es mit 1.27.7 ein letztes Mal. Versionen von 1.21 bis 1.27.6 zeigen deshalb bei neueren Versionen kein **Jetzt aktualisieren** mehr, sondern nur **Herunterladen** – dann die Setup-Datei einmal von Hand ausführen, danach geht es wieder per Knopf.

**Mac:** ZIP per Doppelklick entpacken und **DJ Office Studio** in den Ordner *Programme* ziehen. Beim ersten Öffnen meldet macOS „*DJ Office Studio* nicht geöffnet – Apple konnte nicht überprüfen, ob … frei von Schadsoftware ist“. Das liegt nur daran, dass die App nicht bei Apple notarisiert ist (kostenpflichtiger Entwickler-Account). So geht es einmalig trotzdem:

1. **Fertig** klicken – *nicht* „In den Papierkorb legen“.
2. *Systemeinstellungen → Datenschutz & Sicherheit* öffnen und ganz nach unten scrollen.
3. Bei „DJ Office Studio wurde blockiert …“ auf **Dennoch öffnen** klicken und mit Passwort/Touch ID bestätigen.

Alternativ im Terminal: `xattr -dr com.apple.quarantine "/Applications/DJ Office Studio.app"` – danach startet die App normal.

**Benutzung:** DJ Office Studio öffnet sich in einem **eigenen Programmfenster** – ohne Browser. Fenster schließen beendet die App. PDFs (Vorschau, Rechnungen, Mahnungen) öffnen sich im PDF-Programm des Computers, Sicherungen und Exporte werden über „Speichern unter“ abgelegt, und unter ⚙ Einstellungen öffnet **Daten- und PDF-Ordner öffnen** den Speicherort. Alles Weitere – Absender, Bankverbindung usw. – unter **⚙ Einstellungen**. Unter Windows nutzt das Fenster Microsoft Edge WebView2 (bei Windows 10/11 vorhanden); fehlt es, öffnet sich die App wie früher im Browser mit einem kleinen Statusfenster.

**Daten:** Alles liegt im Dokumente-Ordner unter `DJ Office Studio` – `Daten` (Datenbank mit Kunden, Rechnungen, Angeboten, Einstellungen) und `PDFs` (Kopien aller Rechnungen und Angebote). Für ein Backup einfach diesen Ordner sichern. Die App ist nur auf dem eigenen Rechner erreichbar.

#### Desktop-App aktualisieren

Die App prüft beim Start, ob es eine neue Version gibt, und zeigt dann oben einen Hinweis (abschaltbar unter ⚙ Einstellungen). Seit 1.21 genügt **Jetzt aktualisieren**:

1. Die App lädt das passende Paket (Windows: die Setup-Datei; Mac mit Apple-Chip oder Intel: die ZIP) von GitHub und prüft es mit der **Prüfsumme** (SHA-256) aus dem Release.
2. Sie sichert deine Daten (`Daten/Sicherungen/vor-update_…`, verschlüsselt, wenn ein Sicherungs-Passwort festgelegt ist – die letzten 3 bleiben).
3. Sie beendet sich, spielt die neue Version ein und startet neu. **Windows** (seit 1.27.7): Das Setup läuft unsichtbar und installiert in den Ordner der App; das Ergebnis steht im Protokoll (⚙ Einstellungen → Über die App → Protokoll herunterladen). Scheitert es, bleibt die bisherige Version. **Mac:** Die neue App kommt an die Stelle der alten; klappt das Tauschen nicht, kommt die alte zurück.

Deine Daten im Dokumente-Ordner werden dabei nicht angefasst. Unter Windows bleiben Startmenü, Desktop-Verknüpfung und Deinstallation nach dem Update gültig; die Version unter *Einstellungen → Apps* stimmt. Geht etwas schief (offline, Prüfsumme stimmt nicht, kein Schreibrecht), bleibt alles, wie es war, und **Herunterladen ↗** führt zur Download-Seite: unter Windows die Setup-Datei ausführen, am Mac die ZIP laden und die alte App ersetzen. Am Mac muss die App dafür im Ordner *Programme* liegen (nicht direkt aus „Downloads“ gestartet). Versionen vor 1.21 haben den Knopf noch nicht – dann einmal von Hand aktualisieren (Windows: Setup-Datei ausführen). Unter Windows scheiterte das Aktualisieren in 1.21–1.27.5 je nach Ordner an zu langen Dateipfaden („Auspacken nicht möglich“), und Versionen bis 1.27.6 finden ab 1.27.8 kein passendes Paket mehr – in beiden Fällen einmal die Setup-Datei von Hand ausführen; danach geht es wieder per Knopf.

## Daten & Backup

| Was | Wo |
|---|---|
| Kunden, Rechnungsposten, Zahlungsbedingungen, Rechnungen, Angebote, Einstellungen | SQLite-Datenbank `rechnungen.db` im App-Datenordner (`/data`) |
| Ausgaben-Belege (Originale) | Ordner `belege/` im App-Datenordner, sortiert nach Jahr |
| Jahresabschlüsse (Pakete) | Ordner `abschluesse/` im App-Datenordner, auch in der Sicherung enthalten |
| Unterlagen (Gewerbeanmeldung, Bescheide …) | Ordner `unterlagen/` im App-Datenordner, auch in der Sicherung enthalten |
| PDF-Kopien | Ordner aus den Einstellungen, standardmäßig `/share/rechnungen` (z. B. per Samba erreichbar) |

Alles ist in den normalen Home-Assistant-Backups enthalten. Die Startseite zeigt in der Karte **Datensicherung**, wann zuletzt eine Sicherung heruntergeladen wurde, und färbt sich rot, sobald die eingestellte Zeit (⚙ Einstellungen → Datensicherung & Export, Standard 30 Tage, 0 = keine Erinnerung) überschritten ist – mit **Jetzt sichern** direkt daneben. Zusätzlich gibt es unter **⚙ Einstellungen → Datensicherung & Export** eine Sicherung zum Herunterladen und Einspielen – mit Datenbank und allen Belegen (vor dem Einspielen sichert die App den bisherigen Stand automatisch unter `sicherungen/`).

Eine eingespielte Sicherung behandelt die App wie Daten von außen: Sie verwirft darin fremde Datenbank-Trigger und -Ansichten und setzt ungültige Werte (Text in Zahlen- oder Datumsfeldern, unbekannte Kategorien oder Status) zurück. Das gespeicherte E-Mail-Passwort und der Paperless-Token bleiben nur erhalten, wenn die Sicherung auf denselben Mailserver und Benutzer bzw. dieselbe Paperless-Adresse zeigt – sonst gibt man sie neu ein. So kann eine untergeschobene Sicherung sie nicht an einen fremden Server schicken.

In der **Desktop-Version** liegt alles im Dokumente-Ordner unter `DJ Office Studio`; die App legt dort in `Daten/Sicherungen` einmal pro Tag automatisch eine Kopie der Datenbank ab (die letzten 14 bleiben erhalten), dazu vor jedem Selbst-Update eine (`vor-update_…`, die letzten 3).

### Sicherungs-Passwort

Unter **⚙ Einstellungen → Datensicherung & Export → Passwort festlegen** wird ein Sicherungs-Passwort vergeben (mindestens 10 Zeichen). Danach ist **jede Sicherung verschlüsselt** (Datei `…Sicherung_JJJJ-MM-TT.djos`) – wer sie in der Cloud, auf einem USB-Stick oder per Mail in die Hände bekommt, sieht ohne Passwort nichts:

- **Herunterladen** und **Einspielen** fragen jedes Mal nach dem Passwort. Eine verschlüsselte Sicherung lässt sich auch auf einem neuen Rechner einspielen – dafür genügt das Passwort.
- Die **automatische Tagessicherung** der Desktop-Version wird ebenfalls verschlüsselt, ohne dass man etwas eingeben muss: Zum Verschlüsseln braucht die App nur einen öffentlichen Schlüssel, öffnen lässt sich die Sicherung nur mit dem Passwort.
- Das Passwort wird **nirgends gespeichert**. Ist es vergessen, lässt sich keine verschlüsselte Sicherung mehr öffnen – am besten im Passwort-Manager notieren. Nach **Passwort ändern** nutzen neue Sicherungen das neue Passwort; ältere öffnen sich weiter mit dem bisherigen.
- Ältere Sicherungen ohne Passwort (`.zip`, `.db`) lassen sich wie bisher einspielen.
- Die **Ordner** (PDF-Kopien, Belege-Ordner mit „verschieben“, Paperless-Eingang, Cloud-Kopie) gehören zum Gerät: Beim Einspielen bleiben die Ordner dieses Geräts eingestellt, die Sicherung bringt keine eigenen mit.

**Kopie in die Cloud (Desktop):** Unter demselben Punkt einen Ordner wählen, z. B. den Nextcloud-, iCloud-Drive- oder OneDrive-Ordner oder ein NAS. Die App legt dort einmal am Tag beim Start eine verschlüsselte **Komplettsicherung** mit allen Belegen ab; die letzten 7 bleiben liegen. **Jetzt kopieren** probiert es sofort aus.

![Screenshot: Sicherungs-Passwort festlegen](docs/bilder/sicherung-passwort.png)

![Screenshot: Datensicherung mit Passwort](docs/bilder/sicherung.png)

### Prüfung & Speicher

Die App prüft sich selbst im Hintergrund – du musst nicht daran denken. Unter **⚙ Einstellungen → Datensicherung → Prüfung & Speicher** steht, wann zuletzt geprüft wurde und mit welchem Ergebnis:

- **Sicherung:** Jede Sicherung wird gleich nach dem Anlegen geöffnet und geprüft – die automatische Tagessicherung der Desktop-Version, die Kopie in den Cloud-Ordner und jede heruntergeladene Sicherung (eine fehlerhafte wird gar nicht erst herausgegeben). Geprüft wird, ob die Datenbank lesbar und unbeschädigt ist und alle Belege vollständig drin sind. Einmal pro Woche legt die App außerdem eine **Probe-Sicherung** an, prüft sie und löscht sie wieder – so auch im Home-Assistant-Add-on, das selbst keine Sicherungen ablegt.
- **Verschlüsselte Sicherungen** prüft die App vor dem Verschlüsseln auf ihren Inhalt und danach darauf, dass die Datei vollständig geschrieben ist. Öffnen lässt sie sich nur mit deinem Passwort: **Mit Passwort vollständig prüfen …** entschlüsselt die neueste Sicherung zur Probe (am Computer die letzte Tagessicherung, sonst eine frisch angelegte) – danach weißt du sicher, dass Sicherung und Passwort zusammenpassen.
- **Daten:** einmal pro Woche und nach jedem Update – fehlen Belegdateien, Fotos von Barzahlungen, unterschriebene Verträge, Unterlagen oder Pakete von Jahresabschlüssen? Passt der Gesamtbetrag jeder Rechnung zu ihren Positionen, sind nicht mehr Zahlungen eingetragen als der Betrag? Ist die Datenbank in Ordnung? Funde stehen als Liste da, meist mit **ansehen →** zur Stelle. Geändert wird dabei nichts.
- **Speicher:** wie viel Platz Datenbank, Belege, Verträge, Unterlagen, automatische Sicherungen und PDF-Kopien brauchen und wie viel auf dem Laufwerk noch frei ist. Unter 1 GB bzw. 5 % frei gilt als knapp.
- **Aufräumen:** Sicherungen „vor dem Einspielen“ sammeln sich sonst an – die App löscht ältere selbst, die **neuesten 5 und alles aus den letzten 30 Tagen bleiben**. Tagessicherungen (14) und Sicherungen vor Updates (3) räumt sie wie bisher auf.

Ist alles in Ordnung, merkst du davon nichts. Stimmt etwas nicht, erscheint auf der Startseite unter „Heute wichtig“ ein roter Hinweis (ein Klick führt zur Karte) und – falls eingeschaltet – eine **Benachrichtigung** („Problem bei Sicherung, Daten oder Speicher“). **Jetzt prüfen** startet alles sofort.

![Screenshot: Prüfung & Speicher](docs/bilder/pruefung.png)

### Buchungsprotokoll

Die GoBD verlangen, dass Buchungen nicht unbemerkt verändert werden können. Dafür führt die App seit 1.25 ein **Buchungsprotokoll**: Jede Änderung an Rechnungen, Zahlungen, Mahnungen, Ausgaben, sonstigen Einnahmen, Fahrten, Anschaffungen und Barzahlungen bekommt einen Eintrag – mit Zeitpunkt, Art („angelegt“, „geändert“, „gelöscht“) und einer **Prüfsumme** (SHA-256) des Datensatzes. Jeder Eintrag enthält außerdem die Prüfsumme des Eintrags davor; so entsteht eine **Kette**. Wird ein alter Eintrag verändert oder entfernt, passt sie ab dort nicht mehr. Die Datenbank selbst lehnt Änderungen und Löschungen im Protokoll ab.

- **Beim Start** vergleicht die App ihre Daten mit dem Protokoll. Hat jemand die Datenbank geändert, während die App nicht lief (z. B. mit einem anderen Programm), steht das als „außerhalb der App geändert“ im Protokoll und als roter Hinweis bei der Prüfung und auf der Startseite.
- **Unter Prüfung & Speicher** steht der Stand: ob die Kette vollständig ist, wie viele Einträge es gibt, die letzte Prüfsumme und **Protokoll herunterladen (CSV)**. Die wöchentliche Prüfung rechnet die Kette nach.
- **Im Export für die Betriebsprüfung** liegt das Protokoll als `Buchungsprotokoll.csv`, im **Jahresabschluss** steht der Stand der Kette (Nummer und Prüfsumme). Was dort einmal steht, muss später in der Kette wiederzufinden sein.
- Gespeichert werden nur Prüfsummen und Nummern – keine Namen, Beträge oder Texte.
- Texterkennung und andere Arbeiten im Hintergrund, die an der Buchung nichts ändern, erzeugen keine Einträge.

Eine Grenze bleibt: Wer die Datenbankdatei selbst in der Hand hat, könnte die ganze Kette neu berechnen. Darum ist der Stand, der im Jahresabschluss und im Export steht, der Anker – und die Verfahrensdokumentation beschreibt das Protokoll.

### Was ist neu?

Nach einem Update zeigt die App beim ersten Öffnen einmal kurz, was neu ist – in ein paar Sätzen, ohne Technik. Bei einer neuen Installation kommt das Fenster nicht. Unter **⚙ Einstellungen → Über die App → Was ist neu?** lässt es sich jederzeit wieder öffnen; die Einzelheiten stehen im [Changelog](rechnungen/CHANGELOG.md).

![Screenshot: Was ist neu?](docs/bilder/neuigkeiten.png)

## Changelog

Alle Änderungen je Version stehen in [rechnungen/CHANGELOG.md](rechnungen/CHANGELOG.md) – Home Assistant zeigt sie auch beim Update an.

## Hinweis und Lizenz

DJ Office Studio ist ein kostenloses Hilfsmittel zum Schreiben von Rechnungen und Angeboten. Die App prüft wichtige Pflichtangaben, garantiert aber nicht, dass jede Rechnung allen steuerlichen und rechtlichen Anforderungen entspricht – das hängt auch von der eigenen Situation ab (z. B. Kleinunternehmer oder umsatzsteuerpflichtig). **Für den Inhalt der Rechnungen ist jeder Nutzer selbst verantwortlich**; im Zweifel bitte den Steuerberater fragen. Die Nutzung erfolgt ohne Gewähr.

Die App zeigt diesen Hinweis beim ersten Start einmal an; danach steht er unter **⚙ Einstellungen → Hinweise & Lizenz**.

DJ Office Studio steht unter der [MIT-Lizenz](LICENSE): Nutzen, Weitergeben und Verändern sind ausdrücklich erlaubt.

Die Texterkennung verwendet [RapidOCR](https://github.com/RapidAI/RapidOCR) (© RapidOCR Authors) mit Modellen aus [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) (© Baidu bzw. PaddleOCR Authors), beides unter der Apache-Lizenz 2.0, dazu ONNX Runtime (MIT), OpenCV (Apache 2.0) und PDFium über pypdfium2 (BSD-3-Clause/Apache 2.0). Die Schrift ist [Inter](https://github.com/rsms/inter) (© The Inter Project Authors, SIL Open Font License 1.1, Lizenztext in `static/fonts/`); der PDF-Stil „Klassisch“ nutzt zusätzlich [Libre Baskerville](https://github.com/impallari/Libre-Baskerville) (© The Libre Baskerville Project Authors, SIL Open Font License 1.1, Lizenztext in `static/fonts/`).

## Lokale Entwicklung

Voraussetzung: Python 3.10 bis 3.12 (im Container läuft 3.12; die Pakete der Texterkennung gibt es nicht für 3.9).

```bash
cd rechnungen
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

mkdir -p /tmp/djos
DATA_DIR=/tmp/djos OPTIONS_PATH=/tmp/djos/options.json python app/main.py
```

Die Oberfläche läuft dann unter <http://localhost:8099>; Absenderdaten usw. unter ⚙ eintragen.

Desktop-Version lokal starten bzw. bauen (Ergebnis in `dist/`):

```bash
pip install -r desktop/requirements.txt       # eigenes App-Fenster (pywebview)
python desktop/start.py                       # aus dem Quellcode starten
pip install pyinstaller pillow && python desktop/build.py   # App bauen (auf dem jeweiligen System)
```

Die fertigen Windows- und Mac-Versionen baut GitHub Actions (`.github/workflows/desktop.yml`); ein Tag `desktop-v…` erzeugt daraus ein Release. Für die PDFs wird eine TTF-Schrift gesucht (im Container Carlito, lokal z. B. Arial); mit `FONT_REGULAR` und `FONT_BOLD` lässt sich ein eigener Pfad setzen.

### Screenshots für die README

Nach jeder sichtbaren Änderung die Bilder in `docs/bilder/` neu erzeugen (nur mit erfundenen Beispieldaten):

```bash
pip install playwright && python -m playwright install chromium
python docs/screenshots.py
```

### Tests

```bash
pip install -r rechnungen/requirements.txt pytest
pytest tests
```

Die Tests laufen auch automatisch bei jedem Push (GitHub Actions, `.github/workflows/tests.yml`) und vor jedem Bau der Desktop-Version.

**Browser-Tests** (`tests/browser`): Klick-Abläufe in Chrome und Safari (WebKit) – Anzahlungen, Rundgang und Suche, Verträge, Kundenakte, Sicherungs-Passwort, E-Rechnung, Handy-Menü – mit Prüfung der Sicherheitsregeln (CSP) und einem Durchlauf, bei dem jedes Textfeld Schadcode enthält. Sie laufen in GitHub Actions bei jedem Push; lokal:

```bash
pip install playwright && python -m playwright install chromium webkit
DJOS_BROWSERTESTS=1 pytest tests/browser          # nur einen Browser: DJOS_BROWSER=chromium
```

### Aufbau

```
repository.yaml          Home-Assistant-Repository
LICENSE                  MIT-Lizenz
DJ-Office-Studio-Flyer.pdf  Flyer zum Weitergeben an DJ-Kollegen (2 Seiten A4, mit Download-QR-Code)
rechnungen/
  config.yaml            App-Definition (Name, Version)
  icon.png, logo.png     Symbol und Logo für den App-Store in Home Assistant
  CHANGELOG.md           Änderungen je Version
  Dockerfile             Python 3.12 (Debian) + Carlito-Schrift
  app/
    main.py              Flask-App: REST-API und Auslieferung der Oberfläche
    db.py                SQLite-Datenhaltung
    pdf.py               PDF-Erzeugung (fpdf2) inkl. QR-Code zum Bezahlen (segno)
    importer.py          Auslesen alter Rechnungs- und Angebots-PDFs (pypdf)
    mail.py              E-Mail-Versand per SMTP, Textvorlagen
    finanzen.py          Finanzen: Ausgaben, Fahrten, Anschaffungen/Abschreibung, EÜR, Export
    abschluss.py         Jahresabschluss: prüfen, Paket mit Prüfsumme, wieder öffnen; Kleinunternehmer/Fahrzeug je Jahr
    abos.py              Abos: wiederkehrende Ausgaben, fällige Abbuchungen, Belege erkennen
    vertraege.py         Booking-Verträge: Vorlage mit Bausteinen, eigener Vertrag hochladen, Vertragstext, Unterschrift
    kundenakte.py        Bar bezahlt (Quittung von Hand, Foto vom Durchschlag), Notizen und Jahres-Erinnerung für Stammkunden
    sicherung.py         Sicherungs-Passwort, verschlüsselte Sicherung herunterladen, Tageskopie in einen Cloud-Ordner
    verschluesselung.py  Verschlüsselung der Sicherungen (X25519 + AES-256-GCM, Passwort über scrypt)
    zugferd.py           E-Rechnung schreiben (Factur-X/ZUGFeRD, EN 16931) und ins PDF einbetten
    postfach.py          Belege aus dem Postfach (IMAP) nach eigenen Regeln abholen
    handbuch.py          Handbuch in der App (README aus handbuch/, erzeugt von docs/handbuch.py)
    belege.py            Auslesen von Belegen (PDF, Fotos, Kauf-Mails .eml/.msg/.mbox)
    beleginhalt.py       Lieferant, gekaufte Artikel und Kategorie aus dem Belegtext
    lernen.py            Die Belegerkennung lernt aus Korrekturen (Schreibweise des Lieferanten, Kategorie nach Wörtern)
    texterkennung.py     Texterkennung für Fotos und Scans (lokal, im eigenen Prozess)
    pdflesen.py          Lesen fremder PDFs im eigenen Prozess
    dateilesen.py        Outlook-Mails und HEIC-Vorschau im eigenen Prozess
    grenzen.py           Grenzen für Speicher, Zeit und Textlänge
    erechnung.py         Lesen von E-Rechnungen (XRechnung, ZUGFeRD/Factur-X) samt Lesefassung
    paperless.py         Abholen von Ausgaben-Belegen aus Paperless-ngx (REST-Schnittstelle, nur lesend)
    strecken.py          Entfernungen über OpenStreetMap (Nominatim, OSRM) mit Zwischenspeicher
    waehrung.py          Fremdwährung: Dollar/Pfund/Franken erkennen, EZB-Kurs abrufen und zwischenspeichern
    datev.py             DATEV-Export: Buchungsstapel (EXTF 700, SKR 03/04), Vorschau, ZIP mit Belegen
    stundenlohn.py       Echter Stundenlohn je Auftritt (Spielzeit, Fahrzeit, Zeitaufwand)
    formate.py           Gemeinsame Schreibweisen: Datum, Euro, Betrag mit Komma; Zahlungsziel (auch „nach der Feier“)
    unterlagen.py        Unterlagen: Gewerbeanmeldung, Bescheide, Versicherungen … mit Fristen
    applog.py            Protokoll mit Uhrzeit (protokoll.txt) und Download in den Einstellungen
    aufbewahrung.py      Aufbewahrungsfristen je Jahr, „Jahr aufräumen“, alte Kundendaten löschen (DSGVO)
    selbstupdate.py      Selbst-Update der Desktop-App: Paket laden, Prüfsumme, Sicherung, Tausch-Skript
    zuschlaege.py        Zuschläge für besondere Termine, gesetzliche Feiertage je Bundesland
    kette.py             Buchungsprotokoll mit Prüfsummenkette (GoBD), Prüfung, CSV
    checkliste.py        Jahres-Checkliste vor der Steuererklärung (seit 1.25)
    steuerschaetzung.py  Steuer-Schätzung: Tarif § 32a EStG, Soli, Kirchensteuer, Hochrechnung (seit 1.26); Rücklage, Jahresend-Check (seit 1.27)
    steuerbescheid.py    Steuerbescheide: erfassen, aus PDF/Foto lesen, Vergleich, Einspruchsfrist, Nachzahlung (seit 1.27)
    iab.py               Investitionsabzugsbetrag § 7g: planen, Frist, Hinzurechnung (seit 1.26)
    fotopruefung.py      Belegfoto-Prüfung beim Hochladen: Schärfe, Helligkeit, Größe (seit 1.26)
    preisliste.py        Preiskalkulator: Preisliste je Jahr (Leistungen, Extras, Zuschläge, Anfahrt), neues Jahr mit Erhöhung
    pruefung.py          Prüfung im Hintergrund: Sicherungen, Datencheck, Speicher, alte Sicherungen aufräumen
    betriebspruefung.py  Export für die Betriebsprüfung (CSV + index.xml nach GDPdU-Beschreibungsstandard)
    neuigkeiten.py       „Was ist neu?“ nach einem Update (Texte in neuigkeiten.md)
    steuerfristen.py     Steuer-Fristen: Vorauszahlungen, Umsatzsteuer-Voranmeldung, Steuererklärung (Werktag, Feiertage)
    nachweise.py         Verlauf je Ausgabe, Geschenke je Empfänger, Bewirtungsblatt und Eigenbeleg (PDF)
    verfahren.py         Verfahrensdokumentation (GoBD) aus den Einstellungen, PDF, Ablage in den Unterlagen
    pdf_stile.py         PDF-Stile Klassisch, Kräftig, Farbig (Akzentfarbe, Logo) für Rechnungen, Angebote, Mahnungen
    static/              Oberfläche (HTML, CSS, JavaScript; vertraege.js = Dokumente, kundenakte.js = Kundenakte und Vertrag → Rechnung,
                         rundgang.js = Rundgang und Schnellsuche, einrichtung.js = Einrichtungs-Assistent, sicherung.js = Sicherungs-Passwort, handy.js = Menüleiste unten,
                         einstellungen.js = Einstellungen nach Themen, Postfach, Handbuch, stundenlohn.js = Stundenlohn und DATEV,
                         steuerberater.js = An den Steuerberater senden und Garantien, design.js = Seitenkopf, Akzentfarbe,
                         unterlagen.js = Unterlagen, aufbewahrung.js = Aufbewahrungsfristen und alte Kundendaten, zuschlaege.js = Zuschläge, preisliste.js = Preiskalkulator, Extras und Überstunden, pruefung.js = Prüfung & Speicher und Betriebsprüfung, neuigkeiten.js = Was ist neu?,
                         wahl.js = Angebot mit Auswahl, nachweise.js = Bewirtung, Geschenke, Verlauf je Ausgabe, steuerfristen.js = Steuer-Fristen und Verfahrensdokumentation,
                         steuerschaetzung.js = Steuer-Schätzung, Rücklage, Jahresend-Check, Steuerbescheide, eigenbeleg.js = Eigenbeleg mit Unterschrift,
                         design.css = Aussehen seit 1.19.4, fonts/ = Schriften Inter und Libre Baskerville,
                         pdfstile/ = Vorschaubilder der PDF-Stile, erzeugt von docs/pdfstil_bilder.py)
desktop/
  start.py               Starter der Desktop-Version (Server + eigenes App-Fenster mit pywebview, Daten im Dokumente-Ordner)
  requirements.txt       Zusätzliche Pakete nur für die Desktop-Version (pywebview)
  build.py               Baut die Desktop-App mit PyInstaller
  installer.iss, installer.py  Windows-Installer (Inno Setup): Startmenü, Desktop-Verknüpfung, Deinstallation
.github/workflows/
  desktop.yml            Baut Windows- und Mac-Version, bei Tag „desktop-v…“ als Release
  tests.yml              Führt bei jedem Push die Tests aus
docs/
  screenshots.py         Erzeugt die README-Screenshots (docs/bilder/) mit Beispieldaten und danach Handbuch und Flyer
  flyer/                 Vorlage und Skript für DJ-Office-Studio-Flyer.pdf
  handbuch.py            Kopiert README und verkleinerte Bilder als Handbuch in die App (rechnungen/app/handbuch)
tests/                   Automatische Tests (pytest): API, PDFs, Pflichtangaben, Umsatzsteuer, QR-Code, Festschreiben/Storno,
                         Mahnungen, E-Mail-Versand, Sicherung, Import, Belege, Fahrten, Abschreibung, EÜR, Jahresabschluss, Abos, Verträge, Kundenakte, Verschlüsselung, E-Rechnung …
  browser/               Browser-Tests (Playwright, Chrome + WebKit) mit eigenem Testserver und erfundenen Daten
```

### Neue Version veröffentlichen

`version` in `rechnungen/config.yaml` erhöhen, einen Eintrag in `rechnungen/CHANGELOG.md` und ein paar Sätze in Alltagssprache in `rechnungen/app/neuigkeiten.md` (für „Was ist neu?“) ergänzen, committen und pushen. Home Assistant bietet das Update dann unter **Apps → App-Store → ⋮ → Nach Updates suchen** an. Für die Desktop-Version zusätzlich einen Tag `desktop-v<Version>` pushen – GitHub Actions baut dann die Windows- und Mac-Pakete und veröffentlicht sie als Release, zusammen mit `SHA256SUMS.txt` (Prüfsummen für das Selbst-Update).

> Hinweis: Das Basis-Image ist im `Dockerfile` fest vorgegeben. Eine `build.yaml` wird vom Supervisor nicht beachtet – er würde sonst sein Alpine-Image verwenden, in dem `apt-get` fehlt.
