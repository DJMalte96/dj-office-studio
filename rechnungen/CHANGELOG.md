# Changelog

Alle Änderungen an DJ Office Studio. Neueste Version oben.

## 1.30.0 – 2026-12-22

Neues Aussehen, Datenschutz-Vorlagen und eine Pflege-Runde: schneller, aufgeräumt, aktuelle Bibliotheken.

### Neues Aussehen
- **Ruhiger und klarer:** dunkle Seitenleiste, feine Linien statt Schatten, neue Schriften (Host Grotesk für Text, Atkinson Hyperlegible Mono für Beträge und Daten – beide in der App enthalten, nichts wird aus dem Internet geladen). Hell- und Dunkel-Modus und deine Akzentfarbe bleiben.
- **Startseite:** „Heute wichtig“ steht als Liste über die ganze Breite – jede Zeile ein Klick zur passenden Stelle. Neu darunter **Deine Feiern:** je kommende oder gerade gelaufene Feier eine Zeile mit den vier Schritten Angebot → Vertrag → Rechnung → Bezahlt; was fehlt oder zu spät ist, ist markiert. Am Handy zeigt jede Zeile nur den nächsten Schritt.
- **Logo und Name** oben links größer. Die Suche ist nicht mehr dauerhaft oben eingeblendet – sie öffnet sich über die Lupe in der Seitenleiste oder mit ⌘K / Strg + K.
- **Seitenleiste** auf Bildschirmen ab 1180 Pixel Breite ausgeklappt (vorher ab 1440).
- **Feinschliff:** Farben und Schriften zentral an einer Stelle, Beschriftungen in normaler Schreibweise statt gesperrter Großbuchstaben, Strich-Symbole statt Emojis in den Knöpfen, deutlicher Fokus-Rahmen bei Tastaturbedienung, beschriftete Unterschriftsfelder.

### Datenschutz
- **Datenschutzhinweis (Art. 13 DSGVO):** unter ⚙ Einstellungen → Datenschutz ein fertiger Text für deine Kunden – er nennt nur, was du wirklich nutzt (E-Mail-Versand, Steuerberater, Kartendienst, verschlüsselte Sicherung) und die Aufbewahrungsfristen der App. Als PDF zum Herunterladen; auf Wunsch hängt die App ihn automatisch an Angebote und Verträge an.
- **Verarbeitungsverzeichnis (Art. 30 DSGVO):** die Übersicht, was mit welchen Daten passiert, samt technischer Schutzmaßnahmen – mit eigenem Feld für Ergänzungen, als PDF oder direkt unter Unterlagen ablegen (frühere Fassungen bleiben dort).
- **Vertragsvorlage:** Die Datenschutz-Klausel verweist auf den Datenschutzhinweis.

### Pflege

### Schneller
- **Startseite und Benachrichtigungen:** Rücklage und Jahresend-Hinweis teilen sich jetzt eine Steuer-Schätzung, statt sie je für sich zu rechnen. Mit vielen Rechnungen lädt die Steuer-Karte der Startseite etwa doppelt so schnell (gemessen mit 750 Rechnungen und 2.000 Ausgaben: 116 → 53 ms), die Benachrichtigungen 161 → 97 ms.

### Behoben
- **Buchungsprotokoll:** Während das Protokoll im Hintergrund fortgeschrieben wurde, konnte eine gleichzeitige Änderung in der Oberfläche unbemerkt bleiben, bis zur nächsten Änderung – im ungünstigsten Fall erschien sie nach einem Neustart als „außerhalb der App geändert“. Ursache war eine gleichnamige Hilfsfunktion, die den Schalter „gerade nicht protokollieren“ für alle Threads statt nur für den eigenen gelten ließ (seit 1.25).
- **Vertrag:** Nach dem Unterschreiben auf dem Gerät stand oben „Unterschrieben am … ()“ – jetzt „(auf diesem Gerät)“.
- **Handy:** Einstellungen → Finanzen & Fahrten war breiter als der Bildschirm (lange Auswahlliste bei den Steuer-Fristen, Felder für Zeitaufwand und DATEV nebeneinander). Im Preiskalkulator stehen das Anfahrt-Beispiel und die Knöpfe neben „Zuschläge für besondere Termine“ jetzt darunter statt zusammengequetscht daneben; die Jahre-Tabelle beim Absender lässt sich seitlich schieben.

### Neu
- **Video-Tutorial mit Sprecher:** das ganze Programm in 15 Kapiteln (Einrichtung bis Datensicherung) auf der Video-Seite – unter dem Video lässt sich jedes Kapitel direkt anspringen. Der Sprecher ist eine Computerstimme, die lokal erzeugt wird; alle Daten im Video sind erfunden. Verlinkt in README, Handbuch und Release-Text; das Schnelleinstieg-Video bleibt.

### Geändert
- **Bibliotheken aktualisiert:** fpdf2 2.9.0 (alle PDFs vorher/nachher Bild für Bild verglichen – unverändert), pypdf 7.4.0, lxml 6.2.1, RapidOCR 3.10.1; extract-msg und pillow-heif jetzt auf feste Versionen. onnxruntime, OpenCV und cryptography bleiben bewusst stehen (neuere Versionen laufen nicht mehr auf Intel-Macs bzw. macOS 13).
- **Aufgeräumt:** ungenutzte Funktionen, CSS-Regeln der alten Zuschläge-Karte und die Schnittstelle der Aufgaben-Liste (Startseite bis 0.5) entfernt – alte Einträge bleiben in der Datenbank.

## 1.29.0 – 2026-12-17

### Neu
- **Preiskalkulator: neue Preise ab einem Monat deiner Wahl.** Oben neben den Jahren: „Neue Preise gelten ab [Monat]“. Bei März gilt die Liste 2027 vom 1. März 2027 bis 29. Februar 2028 – eine Feier im Februar 2028 bekommt noch die Preise 2027. Das gilt für Preisvorschläge, Extras, Anfahrt, Überstunden, Zuschläge, das Schnell-Angebot (zeigt jetzt „Nach deiner Preisliste …“) und den Hinweis auf veraltete Preise. Das Preisblatt zeigt dann „Gültig 01.03.2027 – 29.02.2028“. Standard bleibt Januar (wie bisher).
- **Stundenlohn: Zeitaufwand je Rechnungsposten.** Bei jedem Rechnungsposten lassen sich Vorbereitung, Aufbau und Abbau eintragen – z. B. Kofferjob mit kurzem Aufbau, Hochzeit mit langem. Leer = Standard aus den Einstellungen; was du bei einem Auftritt unter ⏱ Zeiten einträgst, geht weiter vor. Das Fenster ⏱ Zeiten sagt, woher die Vorschläge kommen.
- **Links in Hinweisen:** Wo ein Hinweis auf eine andere Stelle verweist („unter ⚙ Einstellungen → …“, „unter Finanzen → …“), lässt sich die Stelle jetzt anklicken – die App springt hin (und schließt ein offenes Fenster), z. B. vom Stundenlohn zu den Rechnungsposten, von EÜR & Export zu DATEV oder aus dem WhatsApp-Fenster zu den Vorlagen.

## 1.28.0 – 2026-12-16

### Neu
- **Benachrichtigung am Morgen nach der Feier:** Am Tag nach einer Feier aus einem Vertrag oder angenommenen Angebot meldet die App einmal „Feier … war gestern – Rechnung schreiben (oder Bar bezahlt vermerken)?“ – in Home Assistant an der Glocke, am Desktop als Mitteilung. Gibt es schon eine Rechnung oder einen Barzahlungs-Vermerk, bleibt sie still; war die App aus, kommt sie bis zu 7 Tage danach. Wer die Benachrichtigungen selbst ausgewählt hat, bekommt die neue Art einmal dazugeschaltet.
- **Kleinunternehmer-Grenze mit Vorschau:** Die gebuchten Feiern des laufenden Jahres (Verträge und angenommene Angebote ohne Rechnung, nach einer Anzahlung nur der Rest) zählen in die Vorschau. Der Balken zeigt den erwarteten Umsatz heller, die Startseite z. B. „82 % → ~101 %“; kommt man mit den Feiern über 25.000 €, warnt die App früh.
- **Umstieg auf Umsatzsteuer:** Unter Finanzen → Übersicht lässt sich der Umstieg zum 1.1. des nächsten (oder übernächsten) Jahres vormerken. Die App zeigt, was zu tun ist, listet Angebote und Verträge für Feiern danach, die noch ohne Umsatzsteuer geschrieben sind, und schaltet die Kleinunternehmerregelung am 1.1. selbst aus – frühere Jahre bleiben, wie sie waren.
- **Umsatzsteuer-Voranmeldung:** Ohne Kleinunternehmerregelung zeigt dieselbe Karte je Monat oder Quartal Kennzahl 81 (bzw. 86), Umsatzsteuer, Vorsteuer (Kz 66) und Zahllast (Kz 83) zum Abtippen in ELSTER, mit Abgabetermin – nach Zahlungseingang wie die EÜR.

### Behoben
- **Windows: „Jetzt aktualisieren“ startete wieder die alte Version.** Das Hilfsskript des Updates lief im Ordner der App (übernommen von der App, die über Verknüpfung oder Doppelklick dort gestartet wird) – solange es dort „stand“, ließ Windows den Ordner nicht austauschen, und nach einer Minute startete die bisherige Version wieder. Jetzt läuft es im Ordner daneben. Weil der Fehler in der installierten Version steckt, bitte **einmal von Hand** aktualisieren: `…-Windows-Setup.exe` von der Download-Seite herunterladen und ausführen – die Daten bleiben.
- **EÜR ohne Kleinunternehmerregelung:** Bei Anschaffungen über 800 € fehlte die Vorsteuer (die Anschaffung wird netto abgeschrieben, die Vorsteuer zählt sofort).
- **Windows-Update:** Den Arbeitsordner mit der Setup-Datei räumt die App jetzt bis zu 30 Sekunden lang weg (Virenscanner halten die Datei manchmal noch kurz fest) und notiert es im Protokoll, falls er bleibt. Der Schreibtest vor dem Update bricht nicht mehr ab, nur weil sich die Testdatei kurz nicht löschen lässt, und läuft vor dem Herunterladen.

### Geändert
- **Windows:** Seit dieser Version gibt es nur noch die Setup-Datei (keine ZIP mehr). Versionen 1.21–1.27.6 zeigen statt „Jetzt aktualisieren“ nur „Herunterladen ↗“ – dann die Setup-Datei einmal von Hand ausführen.

## 1.27.7 – 2026-12-14

### Geändert
- **Windows: nur noch eine Datei zum Herunterladen.** „Jetzt aktualisieren“ lädt jetzt die Setup-Datei (statt der ZIP), prüft sie mit der Prüfsumme und installiert sie unsichtbar in den Ordner der App; danach startet die App neu. Das Ergebnis (auch ein Fehler des Setups) steht im Protokoll. Läuft die App noch als entpackte ZIP (z. B. in „Downloads“), wird daraus dabei an Ort und Stelle eine richtige Installation mit Startmenü und Deinstallation. Weil nichts mehr ausgepackt wird, kann auch der Fehler mit zu langen Pfaden nicht mehr auftreten.
- Die Windows-ZIP erscheint mit 1.27.7 **ein letztes Mal** – nur damit sich 1.27.6 und älter noch per Knopf auf 1.27.7 aktualisieren können. Ab 1.27.8 gibt es für Windows nur noch `…-Windows-Setup.exe`; ältere Versionen zeigen dann „Herunterladen ↗“, und die Setup-Datei wird einmal von Hand ausgeführt. Am Mac ändert sich nichts.

## 1.27.6 – 2026-12-14

### Neu
- **Windows-Installer:** Neben der ZIP-Datei gibt es jetzt `DJ-Office-Studio-…-Windows-Setup.exe`. Sie installiert die App wie jedes andere Programm – ohne Administratorrechte nach `%LOCALAPPDATA%\Programs\DJ Office Studio`, mit Eintrag im Startmenü, Desktop-Verknüpfung (abwählbar) und Deinstallation unter *Einstellungen → Apps*. Die Daten im Dokumente-Ordner fasst weder Installation noch Deinstallation an. Bisher musste der ganze entpackte Ordner zusammenbleiben – wer nur die `.exe` auf den Desktop zog, konnte die App nicht mehr starten.
- **Selbst-Update mit Installer:** Das Aktualisieren in der App funktioniert auch bei installierten Versionen; das Deinstallationsprogramm bleibt erhalten und die Version unter *Apps* wird nachgezogen.
- **Protokoll herunterladen:** ⚙ Einstellungen → Über die App → **Protokoll herunterladen** lädt die letzten Meldungen und Fehler der App als Textdatei (mit Version und System oben; E-Mail-Adressen und IBANs unkenntlich gemacht). Dafür schreibt die App jetzt auch in Home Assistant `protokoll.txt` in den Datenordner, jede Zeile mit Uhrzeit; ab 5 MB wird die Datei beim Start beiseitegelegt (`protokoll.1.txt`) – auch am Desktop, wo sie bisher unbegrenzt wuchs.
- **Flyer für DJ-Kollegen:** `DJ-Office-Studio-Flyer.pdf` im Hauptordner (2 Seiten A4, mit Download-QR-Code und E-Rechnung). `docs/screenshots.py` erzeugt ihn mit den aktuellen Bildern neu (`docs/flyer/`).

### Behoben
- **Windows: „Jetzt aktualisieren“ scheiterte mit „Auspacken nicht möglich ([Errno 2] No such file or directory …)“.** Eine Datei für die E-Rechnung hat einen sehr langen Namen; im Arbeitsordner des Updates wurden die Pfade dadurch länger als die 260 Zeichen, die Windows normalerweise erlaubt (je nach Ordner, z. B. in „Downloads“). Die App packt jetzt in der Schreibweise für lange Pfade aus und räumt auch so auf. Weil der Fehler in der installierten (alten) Version steckt, muss **einmal von Hand** auf 1.27.6 aktualisiert werden – am einfachsten mit der neuen Setup-Datei; danach klappt das Aktualisieren in der App wieder.

## 1.27.5 – 2026-12-14

### Behoben
- **Steuerbescheid: Vorauszahlungen und Nachzahlung werden erkannt.** Bei eingescannten Bescheiden, deren Text im PDF spaltenweise abgelegt ist (Beschriftung links, Beträge rechts), standen die Beträge bisher nicht neben ihrer Zeile – erkannt wurden nur Jahr, Datum und Gewinn. Die App liest das PDF jetzt nach Lage auf der Seite und findet so Steuer, Soli und Kirchensteuer, die Nachzahlung („Den Gesamtbetrag von … zahlen Sie bitte“ bzw. „noch zu zahlen“), die Zahlungsfrist und die vierteljährlichen **Vorauszahlungen** aus der Tabelle (Einkommensteuer, Soli, Kirchensteuer – das nächste Jahr). Auch verlesene Wörter wie „Festgesstzt“ oder „nooh zu zahlen“ stören nicht mehr.

## 1.27.4 – 2026-12-13

### Behoben
- **Gescannte Steuerbescheide werden ausgelesen:** Bei echten Bescheiden vom Finanzamt (eingescannt, Text per Texterkennung) wurden bisher nur Jahr und Datum gefunden. Jetzt liest die App auch die festgesetzte Einkommensteuer, den Solidaritätszuschlag und die Kirchensteuer aus der Tabelle (trotz Punkte-Zeilen und Lesefehlern), die Einkünfte aus Gewerbebetrieb aus der Folgezeile (auch einen Verlust mit Minus) und die Erstattung aus „Das Guthaben von … wird erstattet“ bzw. die Summe aus „zu viel entrichtet“ oder „noch zu entrichten“. Eine verlesene Jahreszahl in der Überschrift (z. B. „203232“) führt nicht mehr zu einem falschen Jahr.

## 1.27.3 – 2026-12-13

### Neu
- **Steuerbescheid aus den Unterlagen:** Lädst du unter Dokumente → Unterlagen einen Einkommensteuerbescheid hoch, erkennt die App ihn (am Dateinamen, am Titel oder am Text im PDF) und öffnet gleich „Steuerbescheid erfassen“ mit den vorgelesenen Zahlen. Schon abgelegte Bescheide (Bereich „Finanzamt & Steuer“ oder „Bescheid“ im Namen) haben den Knopf **§ Als Steuerbescheid erfassen**. Die Datei bleibt dabei nur einmal unter Unterlagen und wird mit dem Bescheid verknüpft; dort steht dann „✓ Steuerbescheid erfasst“.
- **Bescheid neben den Feldern:** Im Dialog „Steuerbescheid erfassen“ steht das Dokument links (PDF oder Foto, auch HEIC), rechts die Felder zum Vergleichen und Ergänzen – auch beim Bearbeiten.

### Behoben
- „Steuerbescheid erfassen“ ließ sich in 1.27.0–1.27.2 nicht speichern („Datum des Bescheids: kein gültiges Datum“): Das Formular schickte das angezeigte Datum (TT.MM.JJJJ) statt des internen Werts. Die App versteht jetzt beides.

## 1.27.2 – 2026-12-13

### Behoben
- Angebote: Bei vielen Knöpfen in einer Zeile – etwa bei einem abgelehnten Angebot mit „→ Rechnung“ und „Bar bezahlt“ – ragte die Zeile rechts aus der Karte. Die Knöpfe brechen jetzt in eine zweite Zeile um. Angebotsnummer und Datum bleiben in einer Zeile.

## 1.27.1 – 2026-12-13

### Geändert
- **Preiskalkulator: „Pauschal“ ohne Stunden** – ein Betrag, egal wie lange (bisher „Festpreis“). Die doppelte Preisart fällt weg. Bestehende Pauschalen werden umgestellt, ohne dass sich ein Preis ändert: ohne Preis je weitere Stunde zu „Pauschal“, mit Stunden und Preis je weitere Stunde zu „Grundpreis + Überstunden“ (rechnete schon bisher genauso).

### Behoben
- Nach einem Update konnte der Browser (z. B. in Home Assistant) noch alte Fassungen neuerer Programmteile nutzen – etwa den Preiskalkulator ohne „Festpreis“. Jetzt bekommt jede Datei eine Versionskennung und wird nach jedem Update neu geladen.

## 1.27.0 – 2026-12-13

### Neu
- **Eigenbeleg**: Bei einer Ausgabe ohne Beleg (Parkautomat ohne Quittung, Kassenbon verloren) erstellt „✍ Eigenbeleg erstellen“ einen Ersatzbeleg als PDF – mit Zahlungsempfänger, Tag, Betrag, Zahlungsart, Zweck, Grund für den fehlenden Originalbeleg, Aussteller, Ort und Datum und der Unterschrift mit Finger, Stift oder Maus. Er wird als Beleg an die Ausgabe gehängt; Betrag und Kategorie bleiben. Ohne Kleinunternehmerregelung erinnert die App daran, dass aus einem Eigenbeleg keine Vorsteuer abgezogen werden darf.
- **Steuerbescheide** (Finanzen → Übersicht): Einkommensteuerbescheid erfassen – von Hand oder als PDF/Foto, aus dem die App die Zahlen vorschlägt (festgesetzte Steuer, Einkünfte aus Gewerbebetrieb, Nachzahlung oder Erstattung, Zahltag, neue Vorauszahlungen). Die Datei kommt unter Unterlagen („Finanzamt & Steuer“). Vergleich mit der EÜR (Gewinn mit Investitionsabzug) und der Steuer-Schätzung; die neuen Vorauszahlungen lassen sich in die Steuer-Fristen übernehmen. Die Einspruchsfrist (ein Monat ab Bekanntgabe, vorsichtig gerechnet, Wochenende und Feiertage berücksichtigt) und eine Nachzahlung erscheinen auf der Startseite und als Benachrichtigung, bis „Passt“, „Einspruch eingelegt“ bzw. „Bezahlt“.
- **Jahresend-Check** (ab November unter Finanzen → Übersicht, einmal als Hinweis auf der Startseite und als Benachrichtigung): was jeder weitere 100 € Gewinn an Steuer kostet, was ein Kleingerät bis 800 € noch in diesem Jahr spart, warum sich teurere Geräte im Dezember kaum lohnen (Investitionsabzug), welche offenen Rechnungen erst im neuen Jahr zählen, die 10-Tage-Regel für regelmäßige Zahlungen und die Vorauszahlung am 10.12.
- **XRechnung für Behörden**: Mit Haken bei E-Rechnung gibt es im Editor das Feld „Leitweg-ID“ (Prüfziffer wird geprüft, gespeichert beim Kunden, auch in den Stammdaten). Dann entsteht zusätzlich eine XRechnung 3.0 (CII) – beim Versand per Mail hängt sie als XML an, im Editor gibt es „⇩ XRechnung (XML) herunterladen“. Die Leitweg-ID steht auch in der ZUGFeRD-Rechnung im PDF. Für die XRechnung braucht es Telefon und E-Mail im Absender. Geprüft mit den offiziellen Prüfregeln (KoSIT XRechnung 3.0.2, EN 16931).
- **Rücklage nach der Steuer-Schätzung** (neue Einstellung, Standard): statt eines festen Anteils so viel, wie ungefähr an Steuer auf den bisherigen Gewinn entfällt – abzüglich schon fälliger Vorauszahlungen und dem, was schon zurückgelegt ist. Unter der Steuer-Schätzung mit „✓ … zurückgelegt“, „Anderen Betrag …“ und „ändern“; einmal im Monat erinnert die Startseite und eine Benachrichtigung an den Rest. Der feste Anteil vom Gewinn bleibt wählbar.
- Neue Benachrichtigungen „Rücklage“, „Steuerbescheid“ und „Jahresend-Check“ (bei eigener Auswahl einmalig dazugeschaltet). Schnellsuche findet alle neuen Funktionen.

## 1.26.0 – 2026-12-13

### Neu
- **Anzahlung vor der Feier**: Ist eine Anzahlungsrechnung 14 Tage vor der Feier noch nicht bezahlt, steht oben auf der Startseite „💶 Anzahlung … offen – Feier in … Tagen“ (ab 3 Tagen rot). Die Karte unter „Geld kommt rein“ rückt nach vorn und hat die Knöpfe Zahlungserinnerung und WhatsApp. Dazu eine neue Benachrichtigung „Anzahlung vor der Feier noch offen“ (bei eigener Auswahl einmalig dazugeschaltet).
- **Steuer-Schätzung** (Finanzen → Übersicht): wie viel Einkommensteuer, Solidaritätszuschlag und Kirchensteuer ungefähr auf den DJ-Gewinn entfallen – nach dem Tarif des Jahres (§ 32a EStG 2024–2026, spätere Jahre mit dem neuesten bekannten), Soli mit Freigrenze und Milderungszone, Splitting bei Zusammenveranlagung. Unter „Deine Angaben“: übrige Einkünfte (z. B. Gehalt), Abzüge, Kirchensteuer 8/9 %, auf Wunsch der erwartete Gewinn. Für das laufende Jahr wird nach dem Verlauf des Vorjahres hochgerechnet, sonst gleichmäßig. Vergleich mit Vorauszahlungen (aus den Steuer-Fristen) und Rücklage: voraussichtliche Nachzahlung oder Erstattung.
- **Investitionsabzug nach § 7g** (Finanzen → Anschaffungen): geplante Anschaffung mit Abzugsjahr, voraussichtlichen Kosten und bis zu 50 % Abzug, mit grober Steuerersparnis und Frist (Ende des dritten Folgejahres). Gekauft: mit dem Anlagenverzeichnis verknüpfen oder von Hand eintragen – die App rechnet die Hinzurechnung (höchstens 50 % der echten Kosten) und zeigt, was zu viel abgezogen war. Nicht gekauft: „rückgängig gemacht“. Prüft die Grenzen (50 %, 200.000 €, Abzug vor dem Kaufjahr), sperrt abgeschlossene Jahre und steht im Buchungsprotokoll. Die EÜR zeigt Abzug und Hinzurechnung unterhalb der Gewinnermittlung; die Steuer-Schätzung rechnet sie mit. Benachrichtigung 120 Tage vor Fristende.
- **Belegfoto-Prüfung**: Beim Hochladen von Fotos prüft die App Schärfe, Helligkeit und Größe und sagt sofort, wenn ein Foto unscharf, zu dunkel, überbelichtet oder zu klein ist – mit „Neues Foto hochladen …“. Auch beim Nachreichen eines Belegs. Gespeichert wird das Foto trotzdem.
- **Preisblatt für Kunden** (Preiskalkulator → „📄 Preisblatt für Kunden …“): PDF im Aussehen der Rechnungen (beim Stil „bisher“: klassisch) mit den angehakten Leistungen, Extras, Zuschlägen und der Anfahrt – als lesbarer Text wie „ab 890 € – inklusive 6 Stunden, jede weitere Stunde 90 €“, mit eigener Überschrift und Hinweis. Der Preiskalkulator selbst bleibt privat.
- Schnellsuche findet Steuer-Schätzung, Investitionsabzug und Preisblatt.

## 1.25.0 – 2026-12-13

### Neu
- **Buchungsprotokoll mit Prüfsummenkette (GoBD)**: Jede Änderung an Rechnungen, Zahlungen, Mahnungen, Ausgaben, sonstigen Einnahmen, Fahrten, Anschaffungen und Barzahlungen bekommt einen Eintrag mit Zeitpunkt, Art und SHA-256-Prüfsumme des Datensatzes; jeder Eintrag enthält die Prüfsumme des vorigen. Die Datenbank lehnt Änderungen und Löschungen im Protokoll ab. Gespeichert werden nur Prüfsummen und Nummern, keine Namen oder Beträge.
- Beim Start erkennt die App Änderungen, die außerhalb der App an der Datenbank vorgenommen wurden („außerhalb der App geändert“) – Hinweis bei der Prüfung und auf der Startseite. Die wöchentliche Prüfung rechnet die Kette nach und meldet veränderte oder fehlende Einträge.
- Prüfung & Speicher zeigt den Stand der Kette (Einträge, letzte Prüfsumme) und bietet das Protokoll als CSV an.
- Export für die Betriebsprüfung mit `Buchungsprotokoll.csv` und Stand der Kette im LIESMICH; der Jahresabschluss hält den Stand der Kette fest.
- Die Verfahrensdokumentation beschreibt das Buchungsprotokoll.
- **Checkliste vor der Steuererklärung** (Finanzen → EÜR & Export, ersetzt die Prüfliste vor dem Export): je Jahr mit Fortschritt „5 von 9 erledigt“. Von selbst geprüft: ungeprüfte Belege, fehlende Bezahlt-Daten, Fahrten ohne Kilometer, Bewirtung und Geschenke, nicht bestätigte Abo-Abbuchungen, doppelt bezahlte Ausgaben, Datencheck und eine geprüfte Sicherung der letzten 14 Tage. Von Hand abzuhaken (je Jahr gemerkt): Kontoauszüge durchgesehen, Bargeld ohne Rechnung erfasst, privat bezahlte Ausgaben nachgetragen. Darunter „Jahr abschließen …“ und „An den Steuerberater senden …“.
- **Doppelt bezahlt?**: Übernommene Ausgaben mit gleichem Lieferanten (Schreibweise egal) und Betrag, höchstens 7 Tage auseinander, aus verschiedenen Belegen erscheinen oben auf der Ausgaben-Seite – mit Links zu beiden und „Beides richtig“ (wird gemerkt). Teile eines aufgeteilten Belegs und dieselbe Datei zählen nicht.
- **Schnell-Angebot** (Angebote und Preiskalkulator): Tag der Feier, Leistung, Uhrzeiten und Extras wählen – mit Vorschau von Preis, Zuschlag und Summe; „Angebot erstellen“ öffnet das fertige Angebot im Editor, nur Kunde und Ort fehlen noch.
- **Preisart „Festpreis (ohne Stunden)“** im Preiskalkulator – z. B. Trauung 400 €, egal wie lange.
- **Hinweis auf veraltete Preise**: Wird ein offenes Angebot zur Rechnung oder zum Vertrag und gilt für die Feier inzwischen eine neuere Preisliste als im Jahr des Angebots, zeigt die App deutliche Abweichungen (ab 5 % und 20 €). Übernommen werden weiter die Angebotspreise.
- Schnellsuche findet Schnell-Angebot, Checkliste und „Doppelt bezahlt?“.

## 1.24.0 – 2026-12-11

### Neu
- **Preiskalkulator** (Angebote → Preiskalkulator, nur für dich): eine Preisliste je Jahr – es gilt das Jahr der Feier, fehlt es, das letzte Jahr davor. Leistungen mit Preisart **Grundpreis + Überstunden** (z. B. 900 € inkl. 6 Std., weitere 90 €), **stundenweise** (je Std., mit Mindeststunden) oder **pauschal** (z. B. Kofferjob bis 5 Std., darüber je Stunde). Je Zeile ein Beispiel („8 Std. = 1.080 €“), der Preis des Vorjahres und der Schnitt aus deinen bisherigen Rechnungen. Dazu **Extras** (pauschal oder je Stunde, im Angebot normal oder als Wahl-Position). Gespeichert wird beim Tippen.
- **Neues Jahr mit Preiserhöhung**: „＋ 2028“ übernimmt das Vorjahr, auf Wunsch um z. B. 5 % erhöht und auf volle 1, 5 oder 10 € gerundet. Zuschläge und Anfahrt bleiben, wie sie sind.
- **Preis-Vorschlag im Editor**: Rechnungsposten und Uhrzeiten gewählt → der Preis aus der Liste des Jahres der Feier wird eingesetzt (ein selbst eingetragener Preis bleibt); der Preis-Spickzettel zeigt die Liste zusätzlich zum Übernehmen.
- **＋ Extra** im Angebot und in der Rechnung: Extra aus der Liste übernehmen – je Stunde mit der Dauer der Feier gerechnet, im Angebot auf Wunsch als Wahl-Position.
- **＋ Überstunden** in der Rechnung aus einem Angebot oder Vertrag: tatsächliches Ende eintragen, die App fügt z. B. „Überstunden – 1,5 weitere Stunden (bis 2:15 Uhr) à 90,00 €“ hinzu (angefangene halbe Stunden zählen voll, Satz aus der Preisliste). Ersetzt „＋ Verlängerung“.
- Schnellsuche und Handy-Menü finden den Preiskalkulator.

### Geändert
- **Zuschläge für besondere Termine** und **Anfahrt** (Preis je km, Freikilometer, hin und zurück) stehen jetzt im Preiskalkulator je Jahr statt in den Einstellungen. Bisherige Einstellungen gelten weiter, bis die erste Preisliste gespeichert ist, und werden in sie übernommen.
- Bereits geschriebene Angebote, Verträge und Rechnungen ändern sich nie durch die Preisliste.
- **Steuer-Fristen einzeln wählen**: Die Steuererklärung hat einen eigenen Haken (von Anfang an an), die Vorauszahlungen bleiben aus, bis man sie anhakt – wer nichts vorauszahlen muss, wird trotzdem an die Steuererklärung erinnert. Der Hauptschalter „An Steuer-Fristen erinnern“ entfällt; ganz ohne Erinnerung: alle Haken entfernen. Umsatzsteuer-Voranmeldung zusätzlich mit „keine (nur Jahreserklärung)“. Wer den Hauptschalter in 1.23.0 ausgeschaltet hatte, behält alles aus.
- **Kirchensteuer und Solidaritätszuschlag** bei den Einkommensteuer-Vorauszahlungen: eigene Betragsfelder (laut Vorauszahlungsbescheid, je Termin). Liste, Startseite, Dialog und Benachrichtigung zeigen die Teile einzeln und die Summe, z. B. „Einkommensteuer 400,00 € + Kirchensteuer 36,00 € = 436,00 €“. Die Betragsfelder erscheinen nur, wenn die Vorauszahlung angehakt ist (auch bei der Gewerbesteuer).
- Benachrichtigung „Steuer-Frist naht“ sagt, wo man auswählt, woran erinnert wird.

### Behoben
- Die Auswahl „Umsatzsteuer-Voranmeldung“ war bei Kleinunternehmern sichtbar (Erinnerungen kamen trotzdem keine).
- Tippte man in den Betragsfeldern schnell weiter, konnte das Nachladen nach dem Speichern die gerade getippte Eingabe überschreiben.

## 1.23.0 – 2026-12-10

### Neu
- **Steuer-Fristen** (⚙ Einstellungen → Finanzen & Fahrten): Erinnerung an die Einkommensteuer-Vorauszahlungen (10.3., 10.6., 10.9., 10.12.), auf Wunsch Gewerbesteuer-Vorauszahlungen (15.2., 15.5., 15.8., 15.11.), Umsatzsteuer-Voranmeldung (nur ohne Kleinunternehmerregelung) und die Steuererklärung (31.07. des Folgejahres, mit Steuerberater Ende Februar des übernächsten Jahres; Sonderfristen 2023/2024 berücksichtigt). Fällt ein Termin auf ein Wochenende oder einen Feiertag, gilt der nächste Werktag. Betrag der Vorauszahlung laut Bescheid optional. Hinweis auf der Startseite unter „Heute wichtig“ und als Benachrichtigung „Steuer-Frist naht“ (abschaltbar); im Dialog „Erledigt“, „Später“ und der Weg zum Export.
- **Angebot mit Auswahl**: Positionen im Angebot lassen sich als „optional“ markieren (z. B. Lichtpaket, Verlängerungsstunde). Im PDF stehen sie unter „Auf Wunsch zusätzlich buchbar (nicht im Gesamtbetrag enthalten)“, im Editor unter der Summe. Beim Übernehmen in eine Rechnung oder einen Vertrag fragt die App, was gebucht wurde – nur das Gewählte kommt mit (im Vertrag in der Gage). Nachlass und Zuschläge rechnen nur mit den festen Positionen.
- **Änderungsverlauf für Ausgaben**: Der Knopf „Verlauf“ im Beleg zeigt, wann eine Ausgabe angelegt, geändert (mit „vorher → nachher“), übernommen, in den Papierkorb gelegt, zurückgeholt oder endgültig gelöscht wurde und wann der Beleg kam. Erfasst wird jede Änderung, egal woher (Formular, Paperless, IMAP, Abo …). Auch im Export für die Betriebsprüfung (`verlauf_ausgaben.csv`).
- **Bewirtung** (neue Kategorie „Bewirtung (Geschäftsessen)“): Anlass und bewirtete Personen sind Pflicht; in der EÜR zählen 70 % des Nettobetrags, die Vorsteuer voll. **Bewirtungsblatt (PDF)** zum Ausdrucken und Unterschreiben. DATEV bucht 70/30 auf 4650/4654 (SKR 03) bzw. 6640/6644 (SKR 04).
- **Geschenke an Kunden** (neue Kategorie „Geschenke an Geschäftspartner“): mit Empfänger (Vorschläge aus den bisherigen Empfängern). Die App zählt je Empfänger und Jahr mit und warnt schon beim Eintragen, wenn die 50-€-Grenze überschritten wird – dann zählt das Geschenk nicht als Ausgabe (EÜR, DATEV-Konto 4635/6620). Die Datenprüfung meldet Bewirtungen ohne Angaben, Geschenke ohne Empfänger und Überschreitungen.
- **Verfahrensdokumentation** (Finanzen → EÜR & Export): Die App beschreibt aus deinen Einstellungen, wie du Rechnungen schreibst, Belege erfasst, aufbewahrst und sicherst – inklusive ersetzendem Scannen (Papierbelege dürfen nach dem Scannen weg). Eigene Ergänzungen möglich; als PDF herunterladen oder mit Datum in den Unterlagen ablegen. Liegt auch im Export für die Betriebsprüfung.
- Schnellsuche findet Steuer-Fristen, Verfahrensdokumentation und Bewirtung.

### Schneller & aufgeräumt
- Startseite lädt alles gleichzeitig statt nacheinander.
- Kundenakte, Stammkunden-Erinnerung und Kundenliste rechnen mit einem Verzeichnis statt jeden Kunden mit jeder Rechnung zu vergleichen – spürbar bei vielen Kunden.
- Suchen, Sortieren und Markieren im Archiv zeichnen die offenen Rechnungen nicht mehr jedes Mal neu.
- Die Suche nach doppelten Kunden rechnet den Tippfehler-Vergleich nur noch bei gleicher Anschrift.
- Zahlen-Formate werden einmal angelegt statt bei jedem Betrag.

## 1.22.0 – 2026-12-08

### Neu
- **Sicherung wird geprüft**: Jede Sicherung wird gleich nach dem Anlegen geöffnet und geprüft – Tagessicherung der Desktop-Version, Kopie in den Cloud-Ordner und jede heruntergeladene Sicherung (eine fehlerhafte wird nicht herausgegeben). Geprüft werden Datenbank (lesbar, `integrity_check`), alle Dateien (Prüfsummen im ZIP) und die Zahl der Belege. Verschlüsselte Sicherungen: Inhalt vor dem Verschlüsseln, danach vollständiger Aufbau der Datei und genaue Größe; **Mit Passwort vollständig prüfen …** entschlüsselt die neueste zur Probe. Einmal pro Woche zusätzlich eine Probe-Sicherung (auch im Add-on).
- **Datencheck im Hintergrund** (wöchentlich und nach jedem Update): fehlende Belegdateien, Fotos von Barzahlungen, unterschriebene Verträge, Anlagen, Unterlagen und Abschluss-Pakete; Gesamtbetrag passt nicht zu den Positionen; mehr Zahlungen als der Betrag; Datenbank beschädigt oder mit verwaisten Verweisen. Ändert nichts.
- **Speicher im Blick** (⚙ Einstellungen → Datensicherung → Prüfung & Speicher): Platzbedarf von Datenbank, Belegen, Verträgen, Unterlagen, automatischen Sicherungen und PDF-Kopien, freier Platz (knapp unter 1 GB bzw. 5 %). Sicherungen „vor dem Einspielen“ werden aufgeräumt – die neuesten 5 und alles aus den letzten 30 Tagen bleiben.
- Probleme melden sich nur, wenn es welche gibt: roter Hinweis auf der Startseite und Benachrichtigung „Problem bei Sicherung, Daten oder Speicher“ (abschaltbar).
- **Zuschläge für besondere Termine** (⚙ Einstellungen → Rechnungen & Angebote): an einem Tag (Silvester, Heiligabend …), an gesetzlichen Feiertagen (bundesweit oder je Bundesland) oder an einem Wochentag, je mit Prozentsatz. Mit dem Tag der Feier kommt der Zuschlag im Angebot bzw. in der Rechnung als eigene Zeile dazu (löschbar, passt sich beim Ändern des Tages an); den Betrag rechnet der Server, ein Nachlass gilt auch auf den Zuschlag; bei mehreren Treffern gilt der höchste.
- **Export für die Betriebsprüfung** (Finanzen → EÜR & Export): ZIP je Jahr mit Rechnungen, Positionen, Zahlungseingängen, sonstigen Einnahmen, Ausgaben, Fahrten und Änderungsverlauf als CSV, `index.xml` nach dem GDPdU-Beschreibungsstandard samt `gdpdu-01-09-2004.dtd`, Rechnungs-PDFs, Belegen und LIESMICH.txt.
- **„Was ist neu?“**: Nach einem Update zeigt die App einmal kurz die Neuerungen in Alltagssprache (nicht bei neuer Installation); jederzeit unter ⚙ Einstellungen → Über die App.
- Schnellsuche findet Zuschläge, Prüfung & Speicher, Betriebsprüfung und „Was ist neu?“.

### Intern
- Veröffentlichen geht schneller: Der Desktop-Build für einen Release-Tag überspringt die Tests, wenn genau dieser Stand schon vollständig grün getestet wurde.

## 1.21.0 – 2026-12-06

### Neu
- **Per WhatsApp erinnern – direkt von der Startseite**: Überfällige Rechnungen haben auf der Startseite einen Knopf **WhatsApp**. Gibt es noch keine Zahlungserinnerung, bietet die App an, zuerst eine zu erstellen; dann öffnet sich der Versand auf WhatsApp mit der letzten Erinnerung bzw. Mahnung und passendem Text. Die gewohnte Wahl E-Mail/WhatsApp bleibt dabei unverändert.
- **Desktop-App aktualisiert sich selbst**: Im Update-Hinweis lädt **Jetzt aktualisieren** das passende Paket (Windows, Mac Apple-Chip, Mac Intel), prüft die SHA-256-Prüfsumme aus dem Release, sichert die Daten (`Daten/Sicherungen/vor-update_…`), beendet sich, tauscht das Programm und startet neu. Klappt etwas nicht, bleibt die bisherige Version und der Link zum Herunterladen. Wirkt ab dem Update auf die nächste Version; die Releases enthalten dafür jetzt `SHA256SUMS.txt`.
- **Aufbewahrungsfristen** (Finanzen → EÜR & Export): je Jahr, bis wann Rechnungen und Belege (8 Jahre) und EÜR samt Abschluss (10 Jahre, ab dem Jahr ihrer Erstellung) aufzuheben sind. Sind alle Fristen eines Jahres abgelaufen, räumt **Jahr aufräumen …** es nach einer heruntergeladenen Sicherung auf (Belege in den Papierkorb). Unterlagen, Paperless, PDF-Dateien im Rechnungsordner und Belege zu Anlagegütern bleiben unberührt. Auch in der Schnellsuche.
- **Fällig nach der Feier**: neue Zahlungsbedingung „7 Tage nach der Feier“ (auch bestehende Installationen bekommen sie einmal dazu). Steht „… Tage nach der Veranstaltung“ in der Zahlungsbedingung, zählt die Frist ab dem Tag der Feier – oder ab dem Rechnungsdatum, wenn das später ist. Restzeit, Startseite, Benachrichtigungen, Zahlungserinnerung, Mahnungen, E-Rechnung und `{faellig}` rechnen damit; im PDF steht das Datum dahinter („(bis 27.06.2027)“), auf Englisch „within 7 days after the event (by …)“.
- **Änderungsverlauf je Rechnung**: Der Uhr-Knopf an jeder Rechnung zeigt, wann sie angelegt, geändert (mit „vorher → nachher“, z. B. Preis oder Datum), festgeschrieben, per E-Mail oder WhatsApp verschickt, gemahnt, (teil)bezahlt, wieder geöffnet, an Paperless gesendet oder storniert wurde. Nur zum Lesen, in der Datensicherung enthalten. Für ältere Rechnungen setzt die App den Verlauf aus den gespeicherten Daten zusammen („nachträglich ermittelt“).
- **Alte Kundendaten löschen (DSGVO)**: Unter den Aufbewahrungsfristen schlägt die App Kunden ohne Rechnung vor, die seit über 10 Jahren kein Angebot, keinen Vertrag und keine Barzahlung hatten. Ausgewählte Kunden werden nach einer Sicherung samt Notizen, Erinnerungen und ihren alten Angeboten, Verträgen und Barzahlungs-Vermerken gelöscht. Wer noch eine Rechnung hat, wird nie vorgeschlagen.

## 1.20.0 – 2026-12-04

### Neu
- **Unterlagen** (Dokumente → Unterlagen): Gewerbeanmeldung, Steuernummer und Bescheide vom Finanzamt, Versicherungen, GEMA & KSK, Verträge, Ausweise und Nachweise als PDF oder Foto ablegen – sortiert nach Bereichen, mit Filter, Suche (auch in der Schnellsuche), Vorschau, Papierkorb und in der Datensicherung. Datei auswählen oder einfach auf die Seite ziehen; am Handy geht auch die Kamera.
- **Fristen bei Unterlagen**: Mit „gültig bis / Frist“ erinnert die App 30 Tage vorher – auf der Seite (⏰ Fristen mit „Erledigt“ und „Neue Frist“), auf der Startseite unter „Heute wichtig“ und per Benachrichtigung (einzeln abschaltbar).
- **Per WhatsApp senden**: Im Versand-Dialog von E-Mail auf WhatsApp umschalten – kurzer fertiger Text mit Vornamen, Handynummer aus der Kundenakte (neue Nummer auf Wunsch speichern). Am Computer öffnet sich WhatsApp mit dem Text und das PDF wird heruntergeladen, am Handy gehen PDF und Text über „Teilen“ zusammen. Nach „Ja, verschickt“ steht der Versand im Protokoll und eine Rechnung wird wie beim Mailversand festgeschrieben. Auch bei der Nachfrage zum Angebot.
- **Textvorlagen für WhatsApp** unter ⚙ Einstellungen → E-Mail-Versand (Rechnung, Angebot, Mahnung, Vertrag, Nachfrage), mit dem neuen Platzhalter `{vorname}`.

## 1.19.13 – 2026-12-04

### Sicherheit
- **Belege-Ordner liest und verschiebt nichts Fremdes mehr**: War der Belege-Ordner zu weit gefasst (z. B. `/share` statt `/share/belege`), holte die App auch die PDF-Kopien der eigenen Rechnungen, den Paperless-Eingang und sogar die Ablage von Paperless heraus und verschob sie. Jetzt werden PDF-Ordner und Paperless-Eingang nie eingelesen, die Ablage von Paperless nur im Nur-Lesen; `/share`, `/media` und der Benutzerordner werden als Belege-Ordner abgelehnt – schon beim Speichern der Einstellungen.
- **Sicherung einspielen**: Die Ordner-Einstellungen dieses Geräts bleiben erhalten – eine (womöglich fremde) Sicherung bestimmt nicht mehr, wo die App liest, schreibt und verschiebt. Was die App aus Original-PDFs gelesen hat, wird neu gelesen statt aus der Sicherung übernommen.
- **Original hochladen und „Datum übernehmen“** nimmt der Server nur noch bei importierten bzw. nachgetragenen Rechnungen an (wie in der Oberfläche); bei Rechnungen aus der App ist deren PDF das Original. Ein Datum aus dem Original wird vor der Übernahme geprüft.
- Ein unlesbares Logo verhindert keine PDFs mehr (sie entstehen dann ohne Logo). „Rückgängig“ bei neu ausgelesenen Belegen schreibt nur bekannte Kategorien zurück.

### Behoben
- Der Einrichtungs-Assistent zeigt Hinweise beim Speichern an (z. B. dass Kleinunternehmer ab diesem Jahr gilt).
- Die Import-Vorschau räumt nicht übernommene Original-PDFs früherer Vorschauen auf, statt sie in der Datenbank (und jeder Sicherung) liegen zu lassen.

## 1.19.12 – 2026-12-04

### Neu
- **Einrichtungs-Assistent beim ersten Öffnen**: Nach der Installation fragt die App Schritt für Schritt alles Wesentliche ab – Absender, Steuer (Kleinunternehmer oder mit Umsatzsteuer), Bankverbindung mit IBAN-Prüfung, nächste Rechnungs- und Angebotsnummer mit Vorschau, Aussehen der PDFs, Fahrten und Ablage – und trägt es direkt in die Einstellungen ein. Jeder Schritt lässt sich überspringen, am Ende zeigt eine Zusammenfassung, was noch fehlt, danach geht es auf Wunsch in den Rundgang. Der Hinweis „ohne Gewähr“ ist der erste Schritt (kein eigenes Fenster mehr davor). Bestehende Installationen sehen den Assistenten nicht; wiederholen unter ⚙ Einstellungen → Über die App → „Einrichtung wiederholen“ oder über die Suche.

## 1.19.11 – 2026-12-04

### Behoben
- **Import alter Angebote und Rechnungen, deren Empfänger nur mit Namen dasteht** (ohne Straße und Ort, z. B. Angebot per Mail): Bisher wurde die Datei mit „Empfänger oder Positionen nicht erkannt“ abgelehnt. Jetzt übernimmt der Import den Namen; die Anschrift lässt sich später in der Kundenakte ergänzen.
- Aufzählungen in einer Position („- Abspieltechnik“, „- DJ Tisch“) behalten beim Import ihre Zeilenumbrüche, statt zu einer langen Zeile zusammengezogen zu werden.

## 1.19.10 – 2026-12-04

### Neu
- **Doppelt vergebene Rechnungsnummer beim Import**: Gibt es die Nummer schon für eine andere Rechnung, zeigt der Import „Nr. doppelt → 028-2“ mit der vorhandenen Rechnung zum Vergleich (nicht vorab angehakt). Angehakt wird sie als **028-2** übernommen – Original-PDF unverändert, im Archiv „Original-Nr. 028“, Einnahme im richtigen Jahr. Bisher wurde sie stillschweigend übersprungen und fehlte in der EÜR.

## 1.19.9 – 2026-12-04

### Behoben
- **Archiv zu breit**: Der Knopf „Original“ machte die Zeilen breiter als die Karte („Stornieren“ abgeschnitten). Jetzt steht unter der Nummer ein Schildchen wie bei „Paperless ✓“: **Original hochladen** bei alten Rechnungen ohne Original, **Original ✓** mit Original – ein Klick darauf entfernt es wieder (z. B. falsche Datei).
- Erneuter Import hängt kein Original mehr an Rechnungen, die die App selbst ausgestellt hat – nur noch an importierte und solche aus der Zeit vor 1.7.2.
- **Datum aus dem Original übernehmen**: Steht im hochgeladenen Original ein anderes Rechnungsdatum als in der App (z. B. falsches Jahr aus einem alten Import), erscheint unter der Nummer gelb „Original: TT.MM.JJ“. Ein Klick übernimmt das Datum – Bezahlt- und Lieferdatum werden mit angepasst (ein echtes Zahldatum bleibt). Beim Hochladen fragt die App gleich nach. Abgeschlossene Jahre bleiben gesperrt.
- **Dollar-Betrag eintippen füllt das Euro-Feld jetzt sofort**: Ist der Kurs schon bekannt, rechnet das Formular direkt im Browser um, statt auf den Kursabruf des Servers zu warten – auch wenn dieser hängt oder scheitert. Ein leeres Euro-Feld blockiert das Speichern nicht mehr („Feld ausfüllen“); die App rechnet den Betrag dann selbst aus. Ein selbst eingetragener Betrag vom Kontoauszug wird nie überschrieben.

## 1.19.8 – 2026-12-04

### Neu
- **Original-PDF direkt an der Rechnung hinterlegen**: Im Archiv haben importierte Rechnungen und solche aus der Zeit vor 1.7.2 den Knopf **Original**. Die gewählte PDF zeigt die App danach beim PDF-Knopf, beim Senden und im Export – unverändert. Eine PDF mit anderer Rechnungsnummer wird abgelehnt.

### Behoben
- „Original ergänzen“ beim erneuten Import erkannte Rechnungen nicht, die vor Version 1.7.2 importiert wurden (damals nicht als Import gekennzeichnet). Jetzt reicht es, wenn Nummer, Betrag und Empfänger übereinstimmen.

## 1.19.7 – 2026-12-04

### Behoben
- **Importierte Rechnungen bleiben das Original**: Die App bewahrt das hochgeladene PDF jetzt unverändert auf und liefert es beim Anzeigen, Herunterladen, Senden an Paperless, per E-Mail und im Export aus. Bisher baute sie aus dem ausgelesenen Text ein neues PDF – bei Vorlagen ohne „Gesamt“-Zeile sogar mit Bankverbindung und Gruß in der Beschreibung.
- Früher importierte Rechnungen ohne Original werden nicht mehr an Paperless gesendet. Dieselben PDFs noch einmal importieren ergänzt das Original („Original ergänzen“), ohne etwas doppelt anzulegen.
- Import: Rechnungen ohne „Gesamt“-Zeile werden richtig gelesen – die Tabelle endet bei der Zahlungsbedingung bzw. beim Gruß, Fußzeilen mit Bank und Steuernummer landen nicht mehr in der Beschreibung.

## 1.19.6 – 2026-12-04

### Neu
- **Aussehen der PDFs wählbar** (⚙ Einstellungen → Rechnungen & Angebote): neben dem bisherigen Layout die Stile **Klassisch** (Serifenschrift, feine Linien), **Kräftig** (dunkler Balken oben) und **Farbig** (Farbstreifen am Rand) – für Rechnungen, Angebote und Mahnungen, mit allen Belegarten, Englisch, GiroCode, E-Rechnung und mehreren Seiten.
- **Akzentfarbe per Farbwähler** und **Logo** (freiwillig) für die neuen Stile; zu helle Farben werden für Schrift automatisch abgedunkelt.
- **Vorschau als PDF** mit dem eigenen Absender und einem ausgedachten Kunden – schon vor dem Speichern.
- Ausgestellte Rechnungen und Mahnungen behalten ihr Aussehen; das bisherige Layout bleibt Standard.

### Behoben
- **Kein QR-Code mehr auf alten Rechnungen, die nie einen hatten**: Importierte Rechnungen und Rechnungen, die vor dem QR-Code zum Bezahlen (Version 0.15.0) angelegt wurden, bekamen beim erneuten Herunterladen einen QR-Code – jetzt sehen sie wieder aus wie damals.
- **An Paperless senden** mit gemischter Auswahl (z. B. alle markiert): schon übertragene Rechnungen und Angebote werden übersprungen, statt sie als zweites Dokument erneut anzulegen. Erneut senden geht weiterhin, wenn nur schon übertragene markiert sind.
- Belege in Dollar, Pfund oder Franken: Fehlt der Euro-Betrag, obwohl Betrag und Kurs bekannt sind, rechnet die App ihn beim Öffnen bzw. Speichern aus; der Hinweis „Gesamtbetrag nicht gefunden“ verschwindet dann.

## 1.19.5 – 2026-12-03

### Neu
- **Die Belegerkennung lernt mit**: Korrigierte Schreibweisen von Lieferanten gelten beim nächsten Beleg; die Kategorie lernt die App auch aus den gekauften Artikeln – hilfreich bei Läden mit gemischtem Sortiment. Offene Belege unter „Neu – bitte prüfen“ werden nach einer Korrektur gleich angepasst.
- **Gleiche Ausgaben auf einmal umstellen**: Nach dem Ändern einer Kategorie fragt die App, ob die übrigen Ausgaben desselben Lieferanten mit der alten Kategorie mitgehen sollen (abgeschlossene Jahre bleiben).
- **Gelerntes ansehen und vergessen** unter ⚙ Einstellungen → Ablage & Paperless.
- **Menüleiste ein- und ausklappen** per Knopf neben dem Logo – die Wahl bleibt auf diesem Gerät gespeichert.

### Verbessert
- Bei mittleren Fensterbreiten (z. B. in Home Assistant) zeigt die Menüleiste nur Symbole – Tabellen wie die Ausgaben passen wieder ganz in die Karte; der Name erscheint beim Darüberfahren.
- Technische Angaben unter einem Artikel („Material: …, Abmessungen: …“) werden nicht mehr als eigener Artikel gelesen; unplausible Mengen werden verworfen, bei Tabellen mit Positionsnummer stimmt die Menge.

## 1.19.4 – 2026-12-03

### Neues Aussehen
- **Seitenleiste links**: Auf breiten Bildschirmen stehen alle Bereiche in einer dunklen Leiste – nach Gruppen sortiert, mit einheitlichen Symbolen; Suche, Einstellungen und Hell/Dunkel unten. Schmale Fenster und das Handy behalten ihr Menü.
- **Kopfzeile je Seite** mit Brotkrumen („Finanzen › Ausgaben“), Suchfeld (⌘ K / Strg K) und bei den Rechnungen „＋ Neue Rechnung“; große Seitenüberschriften.
- **Eigene Schrift (Inter)** – überall gleich, auch unter Windows; Beträge stehen sauber untereinander.
- **Avatare** mit Initialen bei Kunden (offene Rechnungen, Archiv, Angebote, Kundenliste, Startseite) und Etikett „Bezahlt“ im Archiv.
- **Leere Listen** mit kleiner Zeichnung und einem Satz, was hierher gehört.
- **Bewegung**: weiche Seitenwechsel, Karten heben sich beim Darüberfahren, Zahlen bei „Dein Jahr“ zählen hoch, Platzhalter beim Laden – aus bei „Bewegung reduzieren“ im System.
- **Akzentfarbe wählbar**: Neon-Grün, Gold, Violett oder Blau unter ⚙ Einstellungen → Über die App → Aussehen.
- Ruhigere Flächen, feinere Linien und Schatten, Knöpfe mit Verlauf, Dialoge mit unscharfem Hintergrund, abgestimmter Dunkelmodus.

## 1.19.3 – 2026-12-03

### Neu
- **Belege besser auslesen**: Der Lieferant kommt aus Firmenname mit Rechtsform, Absenderzeile, Fußzeile oder Webseite des Belegs – nie mehr Straße, Bank, Zahlungsdienst oder der eigene Name. Bei Mails werden „Kundenservice“, „noreply“ & Co. durch den Namen aus Rechnung bzw. Domain ersetzt, bei weitergeleiteten Mails zählt der Händler. Bekannte Lieferanten behalten deine Schreibweise.
- **Was gekauft wurde**: Die Beschreibung enthält die Artikel aus der Rechnung, der Bestellmail oder dem Kassenbon („2 × XLR-Kabel 10 m, Mikrofonstativ u. a.“) statt des Mail-Betreffs.
- **Kategorie nach Inhalt**: Vorschlag nach Lieferant (Mobilfunk, Hosting, Druckerei, Parkhaus, Versicherung, Musikpool …) und nach den Artikeln; über 800 € netto je Teil „Anschaffung“, bei Amazon & Co. zählen die Artikel. Tankbelege mit Privatauto bekommen einen Hinweis zur Kilometerpauschale.
- **Vorhandene Belege neu auslesen**: einmal automatisch nach dem Update und jederzeit unter ⚙ Einstellungen → Ablage & Paperless. Geändert wird nur, was noch so dasteht, wie es erkannt wurde (bzw. „Sonstiges“) – nie Beträge oder Daten. Unter Ausgaben stehen alle Änderungen vorher → nachher, jede lässt sich rückgängig machen.

### Behoben
- Steht „Summe“ als Spaltenüberschrift über den Positionen, wurde der erste Preis darunter als Gesamtbetrag erkannt.

## 1.19.2 – 2026-12-02

### Intern
- Code aufgeräumt: nicht mehr benutzte Funktionen und Stilregeln (u. a. von der alten Startseite) entfernt.
- Datum, Euro-Beträge und Beträge mit Komma werden an einer Stelle formatiert (neues Modul `formate.py`) statt in sechs Dateien; ein ungültiges Datum ergibt überall einheitlich einen leeren Text.

## 1.19.1 – 2026-12-02

### Sicherheit
- **Sicherung einspielen**: Das gespeicherte E-Mail-Passwort und der Paperless-Token bleiben nur erhalten, wenn die Sicherung auf denselben Mailserver und Benutzer bzw. dieselbe Paperless-Adresse zeigt. Vorher hätte eine untergeschobene Sicherung sie an einen fremden Server schicken können.
- **Sicherung einspielen**: Fremde Datenbank-Trigger und -Ansichten werden verworfen; Text in Zahlen- oder Datumsfeldern und unbekannte Kategorien bzw. Status werden zurückgesetzt. Die betroffenen Stellen der Oberfläche maskieren zusätzlich.
- **Dateinamen**: Eine Belegnummer kann nicht mehr aus dem PDF-Ordner bzw. aus einem ZIP-Archiv herausführen („2026/038“ → `Rechnung_2026-038_….pdf`).
- **Exporte**: Auch die Rechnungstabelle im Export und der DATEV-Buchungsstapel schützen vor Excel-Formeln (z. B. aus Lieferantennamen fremder Mails).
- **Fremde Webseiten** können keine Daten der App mehr abrufen (z. B. keinen Download einer Sicherung anstoßen).

## 1.19.0 – 2026-12-02

### Neu
- **Beleg nachreichen**: Bei Ausgaben ohne Beleg „📎 nachreichen“ – Datei wählen, Betrag und Kategorie bleiben. Kommt der Beleg per Mail, Postfach oder Upload herein, schlägt die App die passende Ausgabe ohne Beleg vor (gleicher Betrag, höchstens 14 Tage auseinander) und hängt ihn dort an, statt doppelt zu buchen – auch in abgeschlossenen Jahren. Filter „📎 Ohne Beleg“ in der Liste.
- **Belege fehlen**: Häkchen „Beleg kommt noch – bis dahin erinnern“ bei Ausgaben ohne Beleg (Abo-Abbuchungen automatisch). Erinnerung auf der Startseite, per Benachrichtigung und beim Jahresabschluss.
- **DATEV-Export**: Buchungsstapel für den Steuerberater (EXTF, SKR 03/04, Konten anpassbar) mit Vorschau jeder Buchung und auf Wunsch als ZIP mit allen Belegen; Berater- und Mandantennummer unter ⚙ Einstellungen → Finanzen & Fahrten. Liegt auch im Export (Ordner „DATEV“).
- **An den Steuerberater senden**: Export oder DATEV-Stapel mit einem Klick über das eigene Postfach; über 20 MB fragt die App, ob sie ohne die Belege senden soll.
- **Dein Stundenlohn**: je Auftritt Gage minus Fahrtkosten geteilt durch Spielzeit, Fahrzeit (laut Route), Vorbereitung, Auf- und Abbau; eigene Zeiten je Auftritt, Standardwerte in den Einstellungen, Stundenlohn auch in der Kundenakte.
- **Abo-Kündigungsfrist**: Mindestlaufzeit und Kündigungsfrist je Abo; 30 Tage vor dem letzten Kündigungstag erinnern Startseite und Benachrichtigung, „Ich habe gekündigt“ oder „Behalten“.
- **Garantie**: „Garantie bis“ bei Technik und Anschaffungen (auch in abgeschlossenen Jahren änderbar), Liste unter Anschaffungen, Erinnerung 30 Tage vorher.
- **Suche im Belegtext**: Die Schnellsuche findet auch, was auf den Belegen steht (PDF, Mail, E-Rechnung, Foto nach der Texterkennung); ältere Belege werden einmal im Hintergrund gelesen.

### Sicherheit
- Datumsangaben werden in der Oberfläche nur noch als Ziffern ausgegeben – auch ein präpariertes Datum aus einer fremden Sicherung kann keinen Code mehr einschleusen.
- Ungültige Werte aus einer fremden Sicherung (Datum, Kündigungsfrist) halten Benachrichtigungen und Abo-Liste nicht mehr an.

### Intern
- Neue Tabelle `aufwand`, neue Spalten bei Ausgaben (`beleg_erwartet`, `beleg_text`, `garantie_bis`) und Abos (Laufzeit, Frist).
- Routen speichern die Fahrzeit mit; Strecken von vor 1.19 holen sie bei eingeschaltetem Kartendienst nach.
- Browser-Tests um 1.19 erweitert; XSS-Test deckt die neuen Ansichten ab.

## 1.18.0 – 2026-11-29

### Neu
- **Belege in Dollar, Pfund und Franken**: Die App erkennt US-Dollar, Britische Pfund und Schweizer Franken in PDFs, Kauf-Mails und E-Rechnungen, rechnet zum Referenzkurs der Europäischen Zentralbank vom Zahltag in Euro um (am Wochenende der Kurs davor) und trägt den Betrag ins Feld ein. Der Betrag vom Kontoauszug lässt sich jederzeit eintragen und wird nicht überschrieben. An die EZB gehen nur Währung und Datum; Kurse werden zwischengespeichert. Hinweis auf § 13b UStG bei Firmen außerhalb der EU; Originalbetrag, Währung und Kurs in Liste und Export.
- **Beleg aufteilen**: Eine Rechnung auf mehrere Kategorien verteilen (z. B. Mischpult als Anschaffung, Kabel als Technik, Kopfhörer privat). Jeder Teil wird eine eigene Ausgabe mit demselben Beleg; gespeichert wird nur, wenn die Teile den Belegbetrag ergeben.
- **Rücklage fürs Finanzamt**: Unter dem Gewinn (Finanzen und Startseite) steht, wie viel man ungefähr zurücklegen sollte – Anteil vom Gewinn einstellbar unter ⚙ Einstellungen → Finanzen & Fahrten (Standard 25 %, 0 = aus).

### Geändert
- Das Einstellungs-Thema „Fahrten“ heißt jetzt „Finanzen & Fahrten“.

### Intern
- Neue Tabelle `wechselkurse`, neue Spalten bei den Ausgaben (Währung, Originalbetrag, Kurs, Kursdatum, Teil von).
- Browser-Tests um 1.18 erweitert (nachgestellte EZB im Testserver); XSS-Test deckt die neuen Felder ab, auch aus einer präparierten Sicherung.

## 1.17.0 – 2026-11-29

### Neu
- **Benachrichtigungen** (⚙ Einstellungen → Benachrichtigungen): einmal am Tag zur gewählten Uhrzeit eine Meldung mit dem, was neu ansteht – Rechnung überfällig, Vertrag seit einer Woche nicht unterschrieben zurück, Angebot nachfragen, Sicherung fällig; neue Belege aus dem Postfach sofort. In Home Assistant an der Glocke in der Seitenleiste (bewusst nicht aufs Handy), in der Desktop-App als Mitteilung von Windows bzw. macOS. Jeder Punkt kommt nur einmal; Probemeldung zum Testen.
- **„i“-Infos**: Kleine „i“ neben vielen Funktionen erklären kurz, was sie tun – mit „Mehr im Handbuch →“ an die passende Stelle.
- **Termin schon belegt?** Beim Schreiben eines Angebots, einer Rechnung oder eines Vertrags warnt die App, wenn du an dem Tag schon bei einem anderen Kunden gebucht bist (verschickter/unterschriebener Vertrag, angenommenes Angebot, Rechnung).
- **Teilzahlungen**: Bei offenen Rechnungen Zahlungen eintragen (€) – die Rechnung zeigt „noch … offen“, ist alles da, wird sie von selbst abgehakt. In EÜR, Kleinunternehmer-Grenze und Export zählt jede Zahlung im Jahr ihres Eingangs; Mahnung, Verzugszinsen und QR-Code nennen nur den Rest.
- **Verzugszinsen** in der Mahnung auf Wunsch (ab der 1. Mahnung): Basiszinssatz + 5 bzw. bei Unternehmen + 9 Prozentpunkte und 40 € Pauschale nach § 288 BGB, gerechnet ab der Frist der Zahlungserinnerung.
- **Belege auf Englisch**: Rechnung, Angebot, Storno, Mahnung und E-Mail auf Englisch – pro Beleg unter „Sprache des Belegs“.
- **Anfahrt** als Position: „＋ Anfahrt“ rechnet Kilometer (aus OpenStreetMap oder von Hand) × Preis je km, mit Freikilometern – einstellbar unter Rechnungen & Angebote.
- **Papierkorb** für Angebote und Verträge: Gelöschtes lässt sich wiederherstellen oder endgültig löschen.
- **Nummernformat** in den Einstellungen: Präfix (z. B. „RE-“), Jahr davor und auf Wunsch jedes Jahr wieder ab 1 – getrennt für Rechnungen und Angebote.
- **Kunden**: Telefonnummer (in der Kundenakte zum Antippen) und Export als Excel-Tabelle (CSV) bzw. für die Kontakte-App (vCard).

### Behoben
- Beim Speichern einer Rechnung oder eines Angebots wurde die gespeicherte E-Mail-Adresse des Kunden geleert – E-Mail und Telefon bleiben jetzt erhalten.
- Die Liste „Offene Rechnungen“ ragte bei vielen Knöpfen über ihre Karte hinaus.

### Intern
- Home-Assistant-Add-on: neu `homeassistant_api` (nur für die Meldung an der Glocke).
- Browser-Tests um 1.17 erweitert (nachgestelltes Home Assistant im Testserver).

## 1.16.0 – 2026-11-26

### Neu
- **Nachlass** im Editor (＋ Nachlass unter den Positionen): Prozent oder fester Betrag mit eigener Bezeichnung, als eigene Zeile auf Angebot und Rechnung. Der Betrag wird vom Server berechnet; aus dem Angebot kommt er in die Rechnung mit. Auch in E-Rechnungen gültig.
- **Vertrag vor Ort unterschreiben**: „Jetzt hier unterschreiben“ – Veranstalter und DJ unterschreiben mit Finger, Stift oder Maus auf Handy, Tablet oder Computer; beide Unterschriften stehen danach im Vertrag und im PDF.
- **Doppelte Kunden zusammenführen** (Stammdaten → Kunden): Die App erkennt doppelte Einträge (Tippfehler im Namen, anderer Ortsname bei gleicher Anschrift) und führt sie auf Wunsch zusammen. Keine Rechnung geht verloren oder ändert sich – alles gehört danach zum verbleibenden Kunden, die Kundenakte zeigt es zusammen. „Kein Duplikat“ merkt sich das Paar.
- **Belege aus dem Postfach**: Rechnungsmails per IMAP nach eigenen Regeln abholen – Ordner wie im Mailprogramm (auch Unterordner), optional Absender und Betreff; „Regeln prüfen“ zeigt, ob es den Ordner gibt und wie viele Mails passen. Beim Start, alle 30 Minuten und auf Knopfdruck; danach als gelesen markiert, nichts kommt doppelt.
- **Einstellungen nach Themen**: links Absender & Bank, Rechnungen & Angebote, E-Mail, Belege & Ablage, Fahrten, Datensicherung, Über die App – rechts nur das gewählte Thema, Speichern immer sichtbar; auf dem Handy als Leiste oben.
- **Handbuch in der App** (⚙ Einstellungen → Über die App, auch in der Schnellsuche): die Anleitung mit Bildern, Abschnitten und Suche – ohne Internet.

### Intern
- Browser-Tests um 1.16 erweitert (nachgestelltes Postfach im Testserver); neue Bibliothek markdown 3.11.4 fürs Handbuch.

## 1.15.0 – 2026-11-26

### Neu
- **Sicherungs-Passwort**: Unter ⚙ Einstellungen → Datensicherung einmal festlegen – danach ist jede Sicherung verschlüsselt (`.djos`).
  - Herunterladen und Einspielen fragen jedes Mal nach dem Passwort; eine Sicherung öffnet sich auch auf einem neuen Rechner allein mit dem Passwort.
  - Die automatische Tagessicherung am Desktop wird ebenfalls verschlüsselt – ohne Eingabe (öffentlicher Schlüssel zum Verschlüsseln, Passwort nur zum Öffnen).
  - Das Passwort wird nirgends gespeichert; vergessen heißt: Sicherungen lassen sich nicht mehr öffnen. Ältere Sicherungen ohne Passwort gehen weiter.
- **Kopie in die Cloud (Desktop)**: Ordner wählen (Nextcloud, iCloud Drive, OneDrive, NAS) – einmal am Tag eine verschlüsselte Komplettsicherung mit allen Belegen, die letzten 7 bleiben.
- **E-Rechnung (ZUGFeRD)** für Firmen und Vereine: Haken im Editor (bei Firmen und Vereinen schon gesetzt) – das PDF enthält zusätzlich die maschinenlesbare Rechnung nach EN 16931 (Factur-X). Geprüft gegen das offizielle Schema und die EN-16931-Regeln; Anzahlungs-, Schluss- und Stornorechnung, Kleinunternehmer und Umsatzsteuer. In den Listen mit **E** gekennzeichnet.
- **Notizen zum Kunden** in der Kundenakte – erscheinen beim Schreiben eines Angebots oder einer Rechnung, nie auf dem Beleg.
- **Handy: Menüleiste unten** (Start, Rechnungen, Angebote, Finanzen, Mehr) statt des großen Menüs oben; die Speichern-Leiste im Editor sitzt kompakt darüber.

### Intern
- **Browser-Tests im Projekt** (`tests/browser`): alle Klick-Abläufe seit 1.11 in Chrome und WebKit, mit CSP-Prüfung und einem Durchlauf mit Schadcode in jedem Textfeld – laufen in GitHub Actions bei jedem Push.
- Neue Bibliotheken: cryptography 48.0.1 (letzte Version mit fertigem Paket für Intel-Macs), factur-x 7.10, lxml.

## 1.14.1 – 2026-11-26

### Neu
- **Angenommene Angebote ohne Vertrag**: Nach der Feier erinnert die Startseite jetzt auch hier an „✎ Rechnung schreiben: Feier … war am …“ – mit derselben Frage „Wie hat … bezahlt?“ (Rechnung schreiben oder Bar bezahlt). Die Erinnerung verschwindet, sobald es eine Rechnung oder eine Barzahlung gibt, und gilt bis 60 Tage nach der Feier – ältere oder importierte Angebote melden sich nicht.

- **Abgelehnt** direkt bei den offenen Angeboten (neben „Bar bezahlt“): Hat der Kunde abgesagt, verschwindet das Angebot mit einem Klick aus den offenen und aus den Erinnerungen ans Nachfragen. Rückgängig über den Status in der Liste darunter.

### Geändert
- Der bisherige Hinweis „Schlussrechnung …“ geht in dieser Erinnerung auf; eine offene Anzahlung wird beim Rechnung schreiben weiterhin abgezogen.

## 1.14.0 – 2026-11-25

### Neu
- **Vom Vertrag zur Rechnung**: Vor der Feier erinnert die Startseite an die vereinbarte Anzahlung (sobald der Vertrag unterschrieben ist), nach der Feier an die Rechnung. Ein Klick fragt „Wie wurde bezahlt?“:
  - **Rechnung schreiben** übernimmt Kunde, Termin, Spielzeit, Ort und Gage aus dem Vertrag – mit Anzahlung als Schlussrechnung. **＋ Verlängerung** und **＋ weitere Position** ergänzen vor dem Speichern, was dazugekommen ist. Die Rechnung gehört danach zum Vertrag (auch, wenn sie über das Angebot geschrieben wird).
  - **Bar bezahlt**: Die Quittung schreibst du weiter von Hand auf den Quittungsblock – die App vermerkt nur Betrag (Rest nach einer Anzahlung vorausgefüllt), Tag, optional die Nummer vom Block und ein Foto vom Durchschlag. Der Vermerk steht in der Kundenakte, erledigt die Erinnerung „Rechnung schreiben“ und markiert das Angebot als angenommen; in EÜR, Export und Kleinunternehmer-Grenze zählt er nicht. Hinweis bei Firmen und Vereinen, die meist eine richtige Rechnung brauchen. Mit in der Datensicherung.
  - Knöpfe auch in **Dokumente → Verträge** (mit Stand „Anzahlung 025 ✓ bezahlt · Rechnung 026 offen“), im Vertragsfenster (**→ Rechnung**) und bei den Angeboten – oben bei den offenen, in der Liste und auf der Startseite (**Bar bezahlt** neben **→ Rechnung**).
- **Kundenakte** unter **Stammdaten → Kunden**: Liste mit Feiern, Umsatz, letzter/nächster Feier und Stammkunden-Kennzeichen; die Akte zeigt Umsatz, Feiern, üblichen Preis, Umsatz je Jahr und alle Angebote, Verträge, Rechnungen und Barzahlungen. Kundennamen im Archiv, bei Angeboten, Verträgen und in der Schnellsuche öffnen sie.
- **Jahres-Erinnerung für Stammkunden**: Knapp ein Jahr nach der letzten Feier „↻ Stammkunde …: letztes Jahr am … – Angebot schicken?“ – mit **Angebot wie letztes Jahr**, **Diesmal nicht** (✕ auf der Startseite) und **Nicht mehr erinnern** (in der Akte wieder einschaltbar).

### Geändert
- Der Hinweis „Schlussrechnung …“ zu einem Angebot entfällt, wenn es dazu einen Vertrag gibt – dann erinnert der Vertrag.

## 1.13.1 – 2026-11-25

### Sicherheit
- **Content-Security-Policy**: Der Browser führt nur noch die Skripte der App selbst aus – kein eingeschleuster Code, kein Inline-Code. Eine zweite Verteidigungslinie: Bei der Prüfung wurde kein Weg gefunden, Code über Textfelder, Dateinamen oder Mails einzuschleusen.
- **Kein Einbetten in fremde Seiten** (Clickjacking): Eine präparierte Webseite konnte die laufende Desktop-App unsichtbar einbinden und zu Klicks verleiten. Home Assistant bettet die App weiterhin ein.
- **Dateityp streng**: Jede Antwort trägt „nosniff“ – auch Vertragsanlagen und statische Dateien.
- **Unterschriebene Verträge**: Der Inhalt muss zur Endung passen; eine HTML-Datei namens „vertrag.pdf“ wird abgelehnt.
- **Flask 3.0.3 → 3.1.3 und fpdf2 2.8.1 → 2.8.9**: schließen die bekannten Lücken der Bibliotheken (betrafen die App nicht direkt).
- **Stammdaten**: Kunden, Rechnungsposten und Zahlungsbedingungen haben jetzt Längengrenzen.
- Entwicklung: GitHub-Workflows mit festen Action-Versionen und nur Leserechten für die Tests, `.gitignore` gegen versehentlich eingecheckte `.env`- und Datenbankdateien.

## 1.13.0 – 2026-11-25

### Neu
- **Booking-Verträge** im neuen Menü **Dokumente**:
  - **Neuer Vertrag** zu einem Angebot (Kunde, Termin, Ort, Spielzeit und Gage werden übernommen) oder **ohne Angebot** mit eigenen Angaben – bekannte Kunden werden mit Anschrift vorgeschlagen.
  - Im Vertragsfenster links Aufbauzeit, Ansprechpartner vor Ort, Anzahlung (Rest per Rechnung oder bar), Verpflegung, GEMA und die Abschnitte – rechts der Vertrag genau so, wie er als PDF herauskommt.
  - **Senden** per Mail mit PDF und Anlagen, oder **Als verschickt vermerken**. Ab dann steht der Text fest; **Wieder bearbeiten** öffnet ihn noch einmal.
  - **Unterschrieben** vermerken – als Datei (PDF/Foto, wird abgelegt und gesichert), per Mail bestätigt oder vor Ort; auf Wunsch wird das Angebot angenommen. Die Startseite erinnert an Verträge, die noch nicht zurück sind.
- **Vertragsvorlage**: Verpflegung, Ersatz-DJ, GEMA und Schäden durch Gäste sind eingeschaltet, 16 weitere übliche Bausteine zuschaltbar. Texte änderbar, Reihenfolge mit ↑ ↓, **eigene Abschnitte** mit Platzhaltern ({veranstalter}, {datum}, {ort}, {spielzeit}, {gage} …).
- **Eigenen Vertrag hochladen** (PDF, Word .docx, Text): Die App erkennt die Abschnitte und übernimmt die ausgewählten in die Vorlage. Ein PDF (z. B. AGB) kann unverändert an jeden Vertrag angehängt werden.
- Verträge stehen in der **Schnellsuche**, der **Rundgang** zeigt das Menü Dokumente.
- Die mitgelieferten Vertragstexte sind ein Vorschlag und keine Rechtsberatung.

### Geändert
- README: übersichtliches Inhaltsverzeichnis – sechs Themenblöcke mit kurzen Listen.

## 1.12.0 – 2026-11-25

### Neu
- **Rundgang durch die App**: Bei einer neuen Installation fragt die App nach dem ersten Hinweis „Kurzer Rundgang?“. In zwölf Schritten zeigt sie Menü, Einstellungen, Startseite, Rechnung schreiben, Rechnungen, Angebote, Ausgaben, EÜR, Schnellsuche und Datensicherung – der jeweilige Bereich wird hervorgehoben, die App wechselt selbst auf die passende Seite. Weiter/Zurück auch mit den Pfeiltasten, Esc beendet.
  - Jederzeit wiederholbar unter ⚙ Einstellungen → **Rundgang starten**.
  - Bestehende Installationen bekommen den Rundgang nach dem Update nicht angeboten.
- **Schnellsuche**: Lupe oben rechts oder **Strg + K** (Mac: **⌘ + K**). Sucht in Rechnungen, Angeboten, Kunden, Belegen und Seiten – nach Name, Ort, Nummer, Text, Datum oder Betrag, mehrere Wörter grenzen ein (z. B. „eva hochzeit“). Mit ↑ ↓ und Enter direkt öffnen: Rechnung oder Angebot im Editor, Kunde mit seinen Rechnungen, Beleg im Prüfen-Dialog oder die Seite.

### Behoben
- **„database is locked“ auf langsamen Geräten**: Lief im Hintergrund gerade die Texterkennung, konnte z. B. die Ausgabenliste auf einem Raspberry Pi mit einem Fehler abbrechen. Die App wartet jetzt bis zu 30 statt 5 Sekunden, bis der Schreibvorgang fertig ist.

## 1.11.0 – 2026-11-25

### Neu
- **Angebote nachfassen**: Hat ein Kunde nach einigen Tagen nicht geantwortet, steht unter „Heute wichtig“ z. B. „✉ 2 Angebote nachfragen“, und an der Karte bzw. in der Angebotsliste steht „keine Antwort seit 10 Tagen“.
  - **Nachfragen** öffnet eine fertige Mail; das Angebot hängt auf Wunsch noch einmal an. Ohne eingerichteten Mailversand: Text kopieren (z. B. für WhatsApp).
  - „Als nachgefragt vermerken“, „Angenommen → Rechnung“ oder „Abgelehnt“ direkt im Dialog.
  - Erinnert wird einmal pro Angebot, solange es gültig ist. Die Tage (Standard 7, 0 = nie) stehen unter ⚙ Einstellungen → Nummern & Fristen, die Vorlage bei den Textvorlagen.
- **Preis-Spickzettel**: Im Editor zeigt die App unter jeder Position, was du für diesen Rechnungsposten bisher genommen hast – zuletzt, im Schnitt, von–bis und pro Stunde (mit Vorschlag für die eingetragene Dauer), dazu was der Kunde zuletzt gezahlt hat. Ein Klick auf einen Betrag übernimmt ihn. Liegt der Preis deutlich unter oder über dem Schnitt, steht das dabei. Auch bei Angeboten.
- **Anzahlungen**: Unter den Positionen steht „Art der Rechnung“ – **Normale Rechnung** (wie bisher), **Anzahlungsrechnung** oder **Schlussrechnung**. Wer keine Anzahlungen nutzt, muss nichts tun.
  - **Anzahlungsrechnung**: Leistung mit Gesamtpreis eintragen, dann „Anzahlungsrechnung“ – daraus wird eine Anzahlung über z. B. 30 % oder einen festen Betrag. Die App merkt sich den letzten Wert. Die Fahrt wird erst mit der Schlussrechnung erfasst.
  - **Schlussrechnung**: Die Anzahlungsrechnungen des Kunden stehen zum Anhaken da und werden als eigene Minus-Zeile abgezogen; der Betrag kommt immer aus der Anzahlungsrechnung (bei Umsatzsteuer netto). Das PDF heißt „Anzahlungsrechnung“ bzw. „Schlussrechnung“ mit „Restbetrag“.
  - Kommt die Anzahlung aus einem Angebot, macht „→ Rechnung“ daraus später automatisch die Schlussrechnung; die Startseite erinnert nach der Feier („✎ Schlussrechnung …“).
  - In der EÜR zählt jede Zahlung in ihrem Jahr. Eine abgezogene Anzahlung lässt sich nicht mehr ändern, löschen oder stornieren, bis die Schlussrechnung storniert ist. Der Export für den Steuerberater nennt Anzahlungs- und Schlussrechnungen.

## 1.10.0 – 2026-11-23

### Neu
- **Neue Startseite**: oben „Heute wichtig“ mit allem, was ansteht (überfällige Rechnungen, fällige Abos, ungeprüfte Belege, ablaufende Angebote, fällige Sicherung) und die Schnellknöpfe Neue Rechnung, Neues Angebot, Beleg hochladen. Darunter „Demnächst“ mit den nächsten Terminen – bei viel Betrieb als Leiste der nächsten 14 Tage –, eine Pinnwand „Geld kommt rein / Geld geht raus / Angebote“ mit Knöpfen direkt am Eintrag (Zahlungserinnerung, QR-Code, ✓ Bezahlt, → Rechnung …), „Dein Jahr“ und eine Statuszeile (Sicherung, Kleinunternehmer-Grenze, Jahr abschließen).
- In ruhigen Zeiten wirkt die Seite aufgeräumt statt leer: leere Spalten fallen weg, „Dein Jahr“ ist immer gefüllt.
- Die acht Kacheln, „Umsatz“ und „Letzte Rechnungen“ sind weggefallen – alles ist weiter über das Menü erreichbar.

### Behoben
- Abos: Ein unmögliches Datum für eine Preisänderung (z. B. 30. Februar) wurde angenommen.

## 1.9.0 – 2026-11-23

### Neu
- **Abos – wiederkehrende Ausgaben** (Finanzen → Ausgaben → ↻ Abos): Musikpool, DJ-Software & Co. einmal anlegen. Rhythmus wöchentlich, alle 4 Wochen, monatlich, alle 2 Monate, vierteljährlich, halbjährlich, jährlich, alle 2 Jahre oder eigener Rhythmus („alle 18 Monate“). Liste mit Kosten im Monat und im Jahr.
- **Fällige Abbuchungen bestätigen**: Am Tag der Abbuchung steht das Abo unter „Neu – bitte prüfen“ – bestätigen, Betrag ändern (nur diesmal oder ab jetzt) oder aussetzen. Erst Bestätigtes zählt in der EÜR. Die Startseite erinnert daran.
- **Nichts doppelt**: Eine passende Rechnungs-Mail bzw. ein PDF (auch aus Paperless oder dem Belege-Ordner) oder eine schon erfasste Ausgabe erkennt die App und verknüpft sie mit der Abbuchung.
- **10-Tage-Regel für Abos automatisch**: Abbuchungen ab dem 22.12. zählen zum neuen Jahr (nicht bei wöchentlichen Abos).
- **Jahresabschluss**: Nicht bestätigte Abo-Abbuchungen des Jahres sind ein roter Punkt; in ein abgeschlossenes Jahr wird nichts gebucht.

## 1.8.1 – 2026-11-23

### Behoben
- **10-Tage-Regel**: Wurde eine Zahlung dem anderen Jahr zugeordnet und danach ihr Datum geändert, zählte sie weiter zum falschen Jahr. Jetzt zählt sie nach einer Datumsänderung wieder nach dem Datum.
- **Jahr abschließen von zwei Geräten gleichzeitig**: Ein zweiter, abgewiesener Versuch konnte die Paketdatei überschreiben, sodass die Prüfsumme nicht mehr passte. Jetzt läuft immer nur ein Abschluss; die Paketdatei kommt erst nach Erfolg an ihren Platz.
- **Abschluss sperrt zuerst**: Erst wird das Jahr gesperrt, dann gerechnet und gepackt. Eine Änderung in diesen Sekunden auf einem anderen Gerät wird abgewiesen, statt zu fehlen. Geht beim Packen etwas schief, wird die Sperre wieder aufgehoben.

### Verbessert
- **Weniger Arbeitsspeicher**: Jahresabschluss, Export und Datensicherung werden über eine Datei erstellt und gesendet, statt komplett im Arbeitsspeicher. Bei 200 MB Belegen braucht der Abschluss rund 90 statt 700 MB – wichtig z. B. auf einem Raspberry Pi mit Home Assistant.

## 1.8.0 – 2026-11-23

### Neu
- **Jahr abschließen** (Finanzen → EÜR & Export): ein fertiges Jahr in drei Schritten prüfen, kontrollieren und abschließen – ab dem 11. Januar des Folgejahres. Ein Jahr wird nie von selbst gesperrt. Die Startseite erinnert dezent daran (ausblendbar).
  - **Prüfen**: Rot markierte Punkte müssen erledigt sein; „ansehen“ führt hin und unten rechts wieder zurück. Gelb: noch offene Rechnungen (auch gleich mit Datum als bezahlt eintragen) und regelmäßige Zahlungen in den 10 Tagen um Silvester (10-Tage-Regel, einem Jahr zuordnen).
  - **Kontrollieren**: Einnahmen, Ausgaben und Gewinn im Vergleich zum Vorjahr, dazu die Kleinunternehmer-Grenze.
  - **Abschließen**: Paket mit Abschlussblatt (PDF), EÜR, allen Tabellen, Rechnungen und Belegen sowie SHA-256-Prüfsummen. Paket und Blatt liegen unter EÜR & Export und sind in der Datensicherung enthalten.
- **Gesperrtes Jahr**: Einträge tragen ein 🔒 und öffnen sich nur zum Ansehen. Die Sperre sitzt in der Datenbank und gilt auf allen Wegen – Oberfläche, Import, Hintergrundaufgaben. Erneut verschicken, herunterladen, exportieren, eine offene Rechnung später bezahlen und ein Gerät später verkaufen gehen weiter.
- **Wieder öffnen** mit Grund – Vorschläge zum Antippen, eigene Gründe merkt sich die App. Das alte Paket bleibt; das Abschlussblatt der nächsten Fassung zeigt Grund und Änderung beim Gewinn.
- **Kleinunternehmer und Fahrzeug je Jahr**: Die Einstellungen gelten fürs laufende Jahr, frühere Jahre behalten ihre Werte (⚙ Einstellungen → Steuer → Frühere Jahre).

### Behoben
- Eine Änderung von Kleinunternehmer oder Fahrzeug in den Einstellungen änderte rückwirkend die EÜR aller früheren Jahre. Beim Update werden die vergangenen Jahre mit den heutigen Einstellungen festgehalten.

## 1.7.3 – 2026-11-23

### Sicherheit
- **Fremde Webseiten können die App nicht mehr fernsteuern**: Bisher konnte eine präparierte Webseite, die man öffnete, während die Desktop-App lief, eine Sicherung einspielen (und damit z. B. die IBAN ändern) oder Belege unterschieben. Über einen umgeleiteten Domainnamen konnte sie sogar alle Daten auslesen. Jetzt nimmt die App Änderungen nur noch von ihrer eigenen Oberfläche an, und die Desktop-App antwortet nur noch unter 127.0.0.1 bzw. localhost.
- **Home Assistant**: Die App nimmt nur noch Anfragen über den Home-Assistant-Eingang an, nicht mehr von anderen Add-ons im internen Netz.
- **Mail-Passwort und Paperless-Token gehen nur noch an den gespeicherten Server**: Beim Mail-Test oder bei „Verbindung prüfen“ mit einem neuen Server bzw. einer neuen Adresse muss man Passwort bzw. Anmeldung neu eingeben. Wird der Postausgangsserver, der Benutzer oder die Paperless-Adresse geändert und gespeichert, verwirft die App das alte Passwort bzw. den alten Token und sagt das dazu.
- **Sicherungen einspielen**: Eine Sicherung darf entpackt nicht mehr beliebig groß werden (Zip-Bombe), und vorher prüft die App den freien Speicherplatz.
- **Paperless**: Leitet Paperless auf einen anderen Rechner um, geht der Token nicht mit. Antworten und Seitenzahl sind begrenzt.

## 1.7.2 – 2026-11-22

### Behoben
- **Festgeschriebene Rechnungen behalten ihren Absender**: Anschrift, Bankverbindung, Steuerangaben und GiroCode werden beim Festschreiben festgehalten. Bisher trug eine alte Rechnung nach einem Umzug oder Kontowechsel die neuen Angaben, wenn man sie erneut öffnete, verschickte oder exportierte. Mahnungen halten ihren eigenen Absender fest.
- **Rückfrage beim Ändern des Absenders**: Gibt es noch nicht festgeschriebene Rechnungen, fragt die App, welche schon verschickt sind. Die werden mit dem bisherigen Absender festgeschrieben, die übrigen bekommen den neuen.
- **Beim Update**: Schon festgeschriebene Rechnungen und Mahnungen bekommen den **heutigen** Absender festgehalten, den früheren kennt die App nicht. Wer seitdem umgezogen ist oder das Konto gewechselt hat, findet das Original in der abgelegten PDF-Kopie, in Paperless oder in der gesendeten Mail. Das 🔒 zeigt den festgehaltenen Absender.

### Sicherheit
- **Outlook-Mails (.msg) und die Vorschau von HEIC-Fotos** laufen jetzt wie PDFs in einem eigenen Prozess mit Grenzen für Arbeitsspeicher und Zeit.
- **Fotos** werden nur noch in üblichen Bildformaten geöffnet. Eine als Foto benannte EPS-Datei kann kein Fremdprogramm mehr starten.

## 1.7.1 – 2026-11-22

### Sicherheit
- **Präparierte PDFs können die App nicht mehr lahmlegen**: Jedes fremde PDF wird in einem eigenen Prozess mit Grenzen für Arbeitsspeicher und Zeit gelesen, ohne Netz. Wird eine Grenze erreicht, bleibt der Beleg erhalten und bekommt einen Hinweis. Das gilt für Belege, PDF-Anhänge in Mails, den Import alter Rechnungen und die Texterkennung.
- **Präparierte Texte und Mails**: Riesige Ziffernfolgen, Zeilen, Kopfzeilen und kaputtes HTML halten die Auswertung nicht mehr an.
- **pypdf 5.1.0 → 7.1.1**: schließt die bekannten Lücken der PDF-Bibliothek.
- **waitress 3.0.0 → 3.0.2**: schließt die bekannten Lücken des Webservers.

### Behoben
- **Betragserkennung in PDFs**: „Gesamtbetrag der Abschläge“ und andere Teilsummen gelten nicht mehr als Gesamtbetrag, „Bruttosumme“ und „Zahlbetrag“ werden auch ohne €-Zeichen erkannt. Außerdem liest die neue PDF-Bibliothek Text aus PDFs, die bisher leer blieben.

### Geändert
- Von PDFs über 100 Seiten liest die App die ersten 90 und die letzten 10 Seiten und sagt das dazu. Beim Import alter Rechnungen werden solche PDFs abgelehnt.

## 1.7.0 – 2026-11-22

### Neu
- **E-Rechnungen empfangen**: XRechnung (UBL und CII) und ZUGFeRD/Factur-X – als XML, im PDF eingebettet oder als Anhang einer Mail, per Hochladen und über den Belege-Ordner.
  - Verkäufer, Rechnungsnummer, Datum, Bruttobetrag und Umsatzsteuer kommen aus den Rechnungsdaten statt aus dem Text. Bestätigt wird wie bisher.
  - **Lesefassung** mit Positionen und Summen. Das Original bleibt unverändert und kommt in Export und Sicherung.
  - **Warnungen**: eigene Rechnung, Gutschrift (wird negativ vorgeschlagen), Fremdwährung, Anzahlung, Steuerschuld des Empfängers, abweichender Betrag im sichtbaren PDF und dieselbe Rechnung schon in anderer Form vorhanden.
  - Gelesen wird lokal. Die App prüft die Dateien nicht amtlich auf Gültigkeit.
- **Belege-Ordner meldet, was liegen bleibt**: andere Dateitypen, XML ohne Rechnung, beschädigte Dateien.
- **Beim Update**: Bisher übersprungene XML-Rechnungen im Belege-Ordner werden eingelesen, ungeprüfte Belege mit E-Rechnung einmalig nachgelesen. Übernommene und von Hand geänderte Werte bleiben, wie sie sind.

### Geändert
- **Aus Paperless abholen** lädt PDFs, XML und Mails als Original, damit die E-Rechnung erhalten bleibt. Reine Scans kommen weiter als Archivfassung mit Texterkennung. Schon Abgeholtes bleibt unverändert.

### Behoben
- **Belege-Ordner im Nur-lesen-Modus**: Eine Datei, deren Einlesen scheitert, wird noch einmal versucht statt als gesehen gemerkt.
- **Handy**: Ein langer Pfad des Belege-Ordners schiebt die Seite nicht mehr breiter.

### Sicherheit
- CSV-Export: Texte aus Belegen können in Excel nicht mehr als Formel ausgeführt werden.
- Desktop-App: Als PDF erkannte Belege werden nur noch mit der Endung .pdf geöffnet.

## 1.6.1 – 2026-11-22

### Behoben
- **Ältere Jahre fehlten in den Jahresmenüs**: Ausgaben, Fahrten, Anschaffungen, Übersicht, EÜR und der Export in den Einstellungen bieten jetzt alle Jahre seit dem ältesten Eintrag an. Die Daten waren immer da, nur nicht auswählbar. Bei Ausgaben verschwand ein Jahr, sobald dessen letzter Beleg übernommen war.
- **Eigener Name als Lieferant**: Name, Kontoinhaber und Anschrift aus den Einstellungen sowie die eigene Mailadresse (weitergeleitete Mails) werden nicht mehr als Lieferant vorgeschlagen. Das Feld bleibt dann leer und ein Hinweis erinnert daran, dass eigene Rechnungen keine Ausgaben sind. Schon erfasste Ausgaben bleiben unverändert.
- **Beleg prüfen**: Fehlt der Lieferant, steht der Cursor gleich in diesem Feld, statt zum Knopf „Übernehmen“ nach unten zu springen.

## 1.6.0 – 2026-11-22

### Neu
- **Papierkorb für Ausgaben**: „Verwerfen“ und „Löschen“ sind nicht mehr endgültig. Unter Finanzen → Ausgaben → **Papierkorb** lassen sich Belege ansehen, wiederherstellen oder endgültig löschen.
  - Was im Papierkorb liegt, zählt nicht in EÜR, Übersicht, Abschreibung und Export; Anschaffungen kommen samt Nutzungsdauer zurück.
  - Derselbe Beleg noch einmal hochgeladen oder in den Belege-Ordner gelegt: Die App bietet das Wiederherstellen an.
  - Geleert wird nur von Hand.
- **Einmalig beim Update**: Was früher aus dem Belege-Ordner (auch der Ablage von Paperless) verworfen wurde und dort noch liegt, kommt in den Papierkorb. Früher verworfene Uploads lassen sich nur aus älteren Sicherungen holen.

### Behoben
- „Aus Paperless abholen“ holte verworfene Belege bei jedem Abholen erneut herein.

## 1.5.0 – 2026-11-22

### Neu
- **Texterkennung für Fotos und Scans**: Die App liest Lieferant, Datum, Betrag und Umsatzsteuer aus fotografierten Bons und eingescannten PDFs – auch schief, quer oder auf dem Kopf, auch iPhone-Fotos (HEIC).
  - Vollständig lokal und ohne Netzwerk; kein Beleg verlässt das Gerät.
  - Läuft im Hintergrund. Eigene Eingaben und übernommene Belege werden nie überschrieben.
  - Bereits vorhandene, noch ungeprüfte Fotos und Scans ohne Betrag werden nach dem Update automatisch nachgelesen.
  - Kassenbons: Summen ohne €-Zeichen und Datum mit zweistelligem Jahr werden erkannt; gegebenes Bargeld wird nicht als Betrag genommen.

### Sicherheit
- Eine **manipulierte Sicherungsdatei** konnte (seit 1.1.0) nach dem Einspielen dazu führen, dass beim Verwerfen eines Belegs fremde Dateien gelöscht oder in den Steuerberater-Export aufgenommen werden. Belegpfade gelten jetzt nur noch innerhalb der Belegablage. Selbst erstellte Sicherungen waren nicht betroffen.

### Behoben
- **Desktop-App für Intel-Macs**: Das Paket enthielt versehentlich Programmteile, die macOS 15 verlangen (betrifft auch 1.4.3). Sie sind entfernt; jeder Build wird jetzt auf macOS 13 als Mindestversion geprüft.

### Hinweise
- Das Update und die Downloads der Desktop-App sind deutlich größer (Modelle und Bibliotheken der Texterkennung); das erste Update in Home Assistant dauert länger.
- Die Texterkennung braucht kurzzeitig etwa 300–600 MB freien Arbeitsspeicher und am Mac mindestens macOS 13.

## 1.4.3 – 2026-11-21

### Behoben
- Rechnungen und Angebote: Ein ungültiges Datum (z. B. 31.02.) wird jetzt auch vom Server abgelehnt – mit verständlicher Meldung – statt gespeichert zu werden.
- Angebote: Ein Tippfehler im Angebotsdatum führte beim automatischen Nachrechnen von „Gültig bis“ zu einem Fehler im Hintergrund; „Gültig bis“ bleibt jetzt einfach stehen, bis das Datum vollständig ist.
- Belege-Ordner: Der Hintergrund-Wächter startet nur noch beim Programmstart (Home Assistant und Desktop-App) und nicht mehr beim ersten Seitenaufruf.

## 1.4.2 – 2026-11-21

### Geändert
- Kleine Textkorrektur beim Extra in den Einstellungen.

## 1.4.1 – 2026-11-21

### Neu
- Ein kleines Extra ganz unten in den Einstellungen.

## 1.4.0 – 2026-11-21

### Neu
- **Kleinunternehmer-Grenzen im Blick**: Die Finanzen-Übersicht zeigt für Kleinunternehmer eine Karte mit dem Umsatz des Jahres gegenüber den Grenzen nach § 19 UStG (seit 2025):
  - **25.000 €** – wer sie im Jahr überschreitet, ist im **nächsten** Jahr kein Kleinunternehmer mehr; ebenso, wenn der Vorjahresumsatz darüber lag.
  - **100.000 €** – darüber besteht **sofort** Umsatzsteuerpflicht; die App nennt den Tag, an dem die Grenze überschritten wurde.
  - Gezählt wird wie im Gesetz das tatsächlich eingenommene Geld (bezahlte Rechnungen nach Zahlungseingang, Stornos abgezogen). Offene Rechnungen und eine grobe Hochrechnung fürs Jahr zeigen, ob es knapp wird.
  - Warnungen erscheinen auf der Übersicht, der Startseite und in der Prüfliste der EÜR. Hinweis fürs Gründungsjahr (dort gilt schon 25.000 €).

## 1.3.1 – 2026-11-21

### Behoben
- **Datum eintippen in Safari und der Desktop-App am Mac**: Das Jahr ließ sich nicht eingeben („2019“ wurde zu „0019“). Alle Datumsfelder nehmen das Datum jetzt als Text im deutschen Format an – `7.10.2019`, `07.10.19` oder `07102019`, ohne Jahr gilt das aktuelle. Ein Kalender-Symbol im Feld öffnet weiterhin den Kalender. Ungültige Daten (z. B. 31.02.) werden abgelehnt.
- **Beleg-Erkennung bei Händler-Rechnungen**: Beträge ohne €-Zeichen, bei denen „EUR“ nur in der Beschriftung steht (z. B. „Total EUR inkl. MwSt. 788,48“), werden jetzt erkannt. Zeilen mit „inkl. MwSt.“ bzw. „brutto“ haben Vorrang – vorher konnte die App aus der Steuertabelle den Nettobetrag nehmen. Auch die Umsatzsteuer aus Tabellen wie „19 % 662,59 125,89“ wird erkannt.
- Belege aus Paperless: Das Datum im Beleg hat Vorrang vor dem Datum aus Paperless (dort steht oft der Tag des Imports).

## 1.3.0 – 2026-11-20

### Neu
- **Belege-Ordner**: Alles, was in einem Ordner landet (PDFs, Fotos, Mails, Postfach-Exporte), liest die App automatisch ein – jede Minute und beim Öffnen der Ausgaben. In Home Assistant ist das `/share/belege` (wird angelegt), in der Desktop-Version ein frei wählbarer Ordner. Eingelesene Dateien wandern in den Unterordner „übernommen“. Praktisch mit Scanner-Apps, Cloud-Ordnern oder Mail-Regeln – ganz ohne Paperless.
- **Ablage von Paperless direkt lesen**: Legt Paperless die Ausgaben per Speicherpfad in einen eigenen Ordner, findet **Ausgaben-Ordner von Paperless suchen** ihn selbst (z. B. `…/originals/DJ/*/Ausgaben` für alle Jahre). Keine Anmeldung nötig; die Dateien bleiben unverändert liegen (nur lesen), neue kommen automatisch dazu.

### Geändert
- Der Paperless-Teil in den Einstellungen und der Knopf „Aus Paperless abholen“ erscheinen nur noch, wenn „Paperless-ngx ist installiert“ angehakt ist. Die Anmeldung über die Paperless-Schnittstelle gibt es weiterhin als Alternative.

### Behoben
- Paperless-Schnittstelle: „Paperless meldet Fehler 403“ – die App hatte den Ingress-Eingang des Add-ons statt Paperless selbst erwischt. Gezählt wird jetzt nur eine echte Antwort von Paperless; eine falsch gefundene Adresse wird nicht mehr gespeichert und blockiert die weitere Suche nicht.

## 1.2.1 – 2026-11-20

### Verbessert
- **Paperless einfacher verbinden**: Statt Adresse und API-Token reicht jetzt die normale Paperless-Anmeldung (Benutzername und Passwort). Die App holt sich damit einen Zugangsschlüssel – das Passwort wird nicht gespeichert.
- **Paperless-Add-on wird automatisch gefunden**: Die App fragt Home Assistant, welche Add-ons installiert sind, und nimmt Adresse und Port vom Paperless-Add-on. Läuft das Add-on nicht, sagt die Meldung das. Dafür braucht das Add-on die Berechtigung, die Liste der Add-ons zu lesen (`hassio_api`).
- Der Tag der Ausgaben-Belege wird sofort gespeichert; heißt er z. B. „Ausgaben“ oder „Belege“, ist er schon vorausgewählt. Adresse und Token von Hand gibt es weiterhin unter „Erweitert“ (z. B. für die Desktop-Version).

## 1.2.0 – 2026-11-20

### Neu
- **Ausgaben-Belege aus Paperless-ngx abholen**: Unter Finanzen → Ausgaben holt **⇩ Aus Paperless abholen** alle Dokumente mit einem bestimmten Tag (z. B. „Ausgaben“), die noch nicht übernommen sind – auch aus früheren Jahren.
  - Einrichten unter ⚙ Einstellungen → Ablage & Paperless: Adresse (oder automatisch suchen lassen), API-Token aus Paperless, Tag auswählen.
  - Lieferant und Datum kommen aus Paperless (Korrespondent, Ausstellungsdatum), der Betrag wird gelesen – bei Fotos und Scans aus der Texterkennung von Paperless.
  - Die App speichert eine Kopie der PDF, Export und Sicherung funktionieren also auch ohne laufendes Paperless. Schon von Hand hochgeladene Belege werden erkannt und nur verknüpft.
  - In Paperless wird nichts verändert. Der API-Token wird nur lokal gespeichert und ist – wie das E-Mail-Passwort – nicht in der Sicherung enthalten.

## 1.1.4 – 2026-11-20

### Neu
- **Ganze Mail-Ordner importieren**: In Apple Mail einen Ordner per *Postfach → Postfach exportieren …* sichern und den Ordner „….mbox“ in die Ausgaben ziehen – jede Mail wird ein eigener Beleg. Thunderbird-Ordner (mbox) gehen genauso. Doppelte Mails werden erkannt, ein Ordner kann also später einfach noch einmal importiert werden.
- **Ordner aus dem Finder** lassen sich hineinziehen – alle Belege darin (auch in Unterordnern) werden übernommen.

### Behoben
- Mails direkt aus Apple Mail auf das Feld gezogen: Bisher passierte stumm nichts. Jetzt erscheint eine kurze Anleitung, wie es klappt (Apple Mail gibt Mails beim Ziehen nicht an den Browser weiter).

## 1.1.3 – 2026-11-20

### Behoben
- **Fahrten blieben bei „wird berechnet …“ stehen**, wenn die automatische Kilometer-Berechnung erst nachträglich eingeschaltet wurde oder die App während der Berechnung neu gestartet ist (z. B. durch ein Update). Beim Öffnen der Fahrtenliste werden offene Fahrten jetzt automatisch berechnet.
- Geht bei der Berechnung etwas Unerwartetes schief, zeigt die Fahrt „km fehlen“ mit dem Grund, statt dauerhaft „wird berechnet …“.

## 1.1.2 – 2026-11-20

### Verbessert
- **Bezahlt-Datum mit einem Klick**: Bei bezahlten Rechnungen ohne Zahlungsdatum (z. B. alte Importe) übernimmt „Bei allen das Rechnungsdatum übernehmen“ das Rechnungsdatum für alle auf einmal. Einzeln nachtragen ist nur noch nötig, wenn das Geld erst im neuen Jahr kam.
- Beim Import alter Rechnungen als „bezahlt“ wird das Rechnungsdatum jetzt automatisch als Bezahlt-Datum eingetragen.

## 1.1.1 – 2026-11-20

### Verbessert
- **Belege in großen Mengen hochladen**: Beliebig viele Belege und Kauf-Mails auf einmal hineinziehen – bisher war bei 1000 Dateien bzw. 100 MB Schluss. Die App lädt sie jetzt in Paketen hoch und zeigt den Fortschritt („120 von 800 Belegen gelesen …“). Bei vielen doppelten Belegen nennt die Meldung nur noch die Anzahl statt aller Dateinamen.
- Bricht das Hochladen ab (z. B. Verbindung weg), sagt die Meldung, wie viele Dateien schon übernommen wurden. Einfach noch einmal hineinziehen – bereits vorhandene werden erkannt.
- Zu große Uploads (auch beim Einspielen einer Sicherung) bekommen eine verständliche Fehlermeldung statt eines unklaren Fehlers.

## 1.1.0 – 2026-11-20

**Neu: Finanzen.** Ein neuer Menüpunkt mit allem, was für die Steuererklärung gebraucht wird – Ausgaben, Fahrten, Abschreibungen und die Einnahmen-Überschuss-Rechnung (EÜR) samt Export für den Steuerberater.

### Neu
- **Ausgaben mit Belegen**: PDF-Rechnungen, Fotos (JPG, PNG, HEIC) und Kauf-Mails (.eml, .msg) per Drag & Drop hochladen – auch mehrere auf einmal.
  - Die App erkennt Lieferant, Datum, Betrag und Umsatzsteuer und zeigt, wo sie den Betrag gefunden hat.
  - Shops wie Beatport, iTunes/Apple, Amazon, Qobuz und Bandcamp werden am Absender erkannt; die Kategorie wird vorgeschlagen und je Lieferant gelernt.
  - **Prüfen-Ansicht**: links der Beleg (Mails als sichere Vorschau), rechts die erkannten Angaben – „Alle nacheinander prüfen“.
  - Originale bleiben unverändert gespeichert, doppelte Belege werden erkannt.
  - Ausgaben ohne Beleg mit Notiz, Privatanteil in Prozent, Musikkäufe je Monat zusammengefasst.
- **Fahrten**: Zu jeder Rechnung automatisch die Hin- und Rückfahrt zum Veranstaltungsort.
  - Neue Karte „Veranstaltung & Fahrt“ im Editor: abweichender Veranstaltungsort (steht auch auf dem PDF) und „Fahrt erfassen“ pro Rechnung abwählbar.
  - Kilometer optional über OpenStreetMap (ausschaltbar; dann von Hand), korrigierbar, eigene Fahrten ergänzbar.
  - Privatfahrzeug mit Kilometerpauschale (Satz einstellbar) oder Betriebsfahrzeug.
- **Anschaffungen & Abschreibung**: Geräte über 800 € netto werden linear und monatsgenau abgeschrieben (Computer im Kaufjahr voll). Anlagenverzeichnis, Geräte aus Vorjahren mit Restwert übernehmen, Verkauf/Ausscheiden. Hinweis beim Erfassen, wenn ein Betrag über bzw. unter der 800-€-Grenze liegt.
- **Übersicht**: Einnahmen, Ausgaben und Gewinn des Jahres, Diagramm je Monat (auch als Tabelle), Ausgaben nach Kategorie.
- **EÜR & Export**: EÜR nach Zahlungseingang und -ausgang mit Vorschlag für die Zeilen der Anlage EÜR (Kleinunternehmer brutto, sonst netto mit Umsatzsteuer und Vorsteuer). Prüfliste vor dem Export, Bezahlt-Datum für alte Importe nachtragen, sonstige Einnahmen ohne Rechnung.
- **Export für den Steuerberater** enthält jetzt zusätzlich EÜR, Einnahmen, Ausgaben, Fahrten und Anlagenverzeichnis als Excel-Tabellen sowie alle Belege (Dateiname `Export_<Jahr>.zip`).
- **Startseite**: neue Karte „Finanzen“ mit dem Gewinn des laufenden Jahres und einem Hinweis auf ungeprüfte Belege.
- **Einstellungen → Fahrten**: Fahrzeug, Kilometersatz, Startadresse, Kartendienst, „Fahrt erfassen“ als Standard.

### Geändert
- Die **Sicherung** enthält jetzt auch alle Ausgaben-Belege; beim Einspielen werden sie wiederhergestellt.

## 1.0.2 – 2026-11-20

### Behoben
- **Windows: App öffnete sich trotz 1.0.1 im Browser statt im eigenen Fenster.** Ursache: Wird die App als ZIP heruntergeladen und mit Windows entpackt, markiert Windows alle Dateien als „aus dem Internet geladen“; der Baustein für das Edge-Fenster wurde dann nicht geladen (im Protokoll: „Failed to resolve Python.Runtime.Loader.Initialize“). Die App entfernt diese Markierung jetzt beim Start von ihren eigenen Programmdateien – wie „Eigenschaften → Zulassen“, nur automatisch. Ein automatischer Test stellt diesen Fall bei jedem Windows-Build nach.

## 1.0.1 – 2026-11-20

### Geändert
- **Desktop-Version (Windows/macOS) im eigenen Fenster**: DJ Office Studio öffnet sich jetzt in einem eigenen Programmfenster statt im Browser – ohne Adresszeile und Tabs. Fenster schließen beendet die App; das kleine Statusfenster entfällt.
  - PDFs (Vorschau, Rechnungen, Mahnungen, Stornos) öffnen sich im PDF-Programm des Computers.
  - Sicherung, Export und ZIP-Downloads werden über „Speichern unter“ abgelegt.
  - Links (Changelog, Update, Lizenz) öffnen sich im Standardbrowser.
  - Neu unter ⚙ Einstellungen: **Daten- und PDF-Ordner öffnen**.
  - Texte lassen sich markieren und kopieren, Zoomen mit ⌘/Strg + und −.
  - Unter Windows nutzt das Fenster Microsoft Edge WebView2 (bei Windows 10/11 vorhanden). Ist kein eigenes Fenster möglich, öffnet sich die App wie bisher im Browser.
- Für die Home-Assistant-App ändert sich nichts.

## 1.0.0 – 2026-11-17

**Erste stabile Version.** DJ Office Studio deckt jetzt alles ab, was für Rechnungen und Angebote im DJ-Alltag gebraucht wird: Rechnungen und Angebote mit Pflichtangaben-Prüfung, Kleinunternehmerregelung oder Umsatzsteuer, QR-Code zum Bezahlen, E-Mail-Versand, Zahlungserinnerungen und Mahnungen, Festschreiben und Storno, Kopieren, Paperless-Anbindung, Import alter PDFs, Datensicherung mit Erinnerung und Export für den Steuerberater – in Home Assistant und als Desktop-App für Windows und macOS. Ab jetzt gilt: Updates ändern nichts an bestehenden Daten, ohne dass die App sie automatisch anpasst; 1.0.x enthält nur Fehlerbehebungen, neue Funktionen kommen mit 1.1, 1.2 …

### Behoben
- **E-Mail zu Stornorechnungen**: Der vorausgefüllte Text lautete bisher „Vielen Dank für Ihren Auftrag! Im Anhang finden Sie die Rechnung … über -500,- Euro“. Jetzt: „Stornorechnung 042 zur Rechnung 038“ mit passendem Text.
- **Startseite am Handy**: Die Seite war breiter als der Bildschirm (lange Angebotszeilen); Betrag und Frist stehen jetzt unter dem Namen.
- Unvollständige oder ungültige Anfragen an die App führen zu einer verständlichen Fehlermeldung statt zu einem Serverfehler.
- README an den aktuellen Funktionsumfang angepasst.

## 0.18.0 – 2026-11-17

### Neu
- **Umsatzsteuer für Nutzer ohne Kleinunternehmerregelung**: Ist unter ⚙ Einstellungen → Steuer „Kleinunternehmer“ ausgeschaltet, sind die Positionspreise Nettopreise. Rechnungen, Angebote und Stornorechnungen weisen dann Nettobetrag, Umsatzsteuer (19 % oder 7 %) und Gesamtbetrag aus; Gesamtbetrag, Mahnungen, GiroCode und E-Mail-Vorlagen verwenden den Bruttobetrag. Der Editor zeigt die Aufstellung schon beim Schreiben. Optional lässt sich eine USt-IdNr. eintragen (erscheint in der Fußzeile). Der Export für den Steuerberater enthält neue Spalten für Netto, Steuersatz und Steuer.
- Steuersatz und Kleinunternehmer-Status werden **je Beleg gespeichert** – ein späterer Wechsel in den Einstellungen ändert bereits geschriebene Rechnungen nicht. Bestehende Belege verhalten sich wie bisher.
- **Rechnung oder Angebot kopieren**: Das neue Kopieren-Symbol bei offenen Rechnungen, im Archiv und in der Angebotsliste übernimmt Kunde, Texte, Preise und Zahlungsbedingung in einen neuen Beleg mit neuer Nummer und heutigem Datum – das Datum der Veranstaltung trägt man neu ein.
- **Hinweis auf fehlende Angaben** nennt jetzt genau, was für vollständige Rechnungen fehlt: Name, Straße, PLZ und Ort, IBAN und – ohne Kleinunternehmerregelung – Steuernummer oder USt-IdNr.

### Behoben
- Bei mittleren Fensterbreiten (z. B. in Home Assistant mit eingeblendeter Seitenleiste) und am Handy ragten die Tabellen „Offene Rechnungen“ und „Alle Angebote“ über den Kartenrand hinaus. Die Buttons brechen jetzt bei Bedarf in eine zweite Zeile um; unter 900 Pixel Breite werden die Tabellen untereinander dargestellt.

## 0.17.0 – 2026-11-17

### Neu
- **Hinweis beim ersten Start**: DJ Office Studio ist ein Hilfsmittel – für den Inhalt der Rechnungen ist jeder Nutzer selbst verantwortlich, die Nutzung erfolgt ohne Gewähr. Der Hinweis erscheint einmal pro Installation und lässt sich danach unter ⚙ Einstellungen → „Hinweise & Lizenz“ jederzeit nachlesen. In der Desktop-Version erinnert er zusätzlich daran, regelmäßig eine Sicherung anzulegen.
- **MIT-Lizenz**: DJ Office Studio steht jetzt unter der MIT-Lizenz – Nutzen, Weitergeben und Verändern sind ausdrücklich erlaubt.

## 0.16.0 – 2026-11-17

### Neu
- **Pflichtangaben auf Rechnungen**: Eine Rechnung lässt sich nur noch mit vollständiger Anschrift des Kunden (Straße, PLZ, Ort) und mit einem Lieferdatum bei jeder Position speichern – beides gehört auf eine ordnungsgemäße Rechnung. Das Formular markiert fehlende Felder schon vor dem Speichern. Die PDF-Vorschau funktioniert weiterhin auch unvollständig; für Angebote bleiben die Felder freiwillig. Bereits gespeicherte und importierte Rechnungen bleiben unverändert.

### Geändert
- **Kleinunternehmer-Hinweis** in der Fußzeile: Seit der Reform 2025 ist die Kleinunternehmerregelung eine Steuerbefreiung. Rechnungen, Angebote und Mahnungen mit Datum ab dem 18.11.2026 tragen deshalb „Steuerbefreiung nach § 19 UStG (Kleinunternehmerregelung)“. Ältere Belege behalten beim erneuten Öffnen ihren ursprünglichen Text („Gem. §19 UStG als Kleinunternehmer nicht umsatzsteuerpflichtig“), damit sich bereits ausgestellte Rechnungen nicht nachträglich ändern.

## 0.15.1 – 2026-11-17

### Behoben
- Der QR-Code auf Rechnungen und Mahnungen wurde in manchen PDF-Programmen als unlesbares Streifenmuster angezeigt. Er wird jetzt direkt als Vektorgrafik gezeichnet statt als eingebettetes Bild – das sieht in jedem Programm gleich aus und ist beim Drucken gestochen scharf. Ein automatischer Test liest den Code jetzt bei jeder Änderung mit einem echten QR-Decoder aus dem fertigen PDF.

## 0.15.0 – 2026-11-17

### Neu
- **QR-Code zum Bezahlen (GiroCode)** auf Rechnungen, Zahlungserinnerungen und Mahnungen, rechts neben der Zahlungsbedingung. Der Kunde scannt ihn mit seiner Banking-App, und Empfänger, IBAN, BIC, Betrag und Verwendungszweck („Rechnung 037“) sind schon ausgefüllt. Kein QR-Code auf Angeboten, Stornorechnungen und bei Zahlungsbedingungen wie „Bar erhalten“ oder „Bereits bezahlt“. Abschaltbar unter ⚙ Einstellungen → Bankverbindung.
- **QR-Code anzeigen**: Das neue QR-Symbol bei offenen Rechnungen zeigt den Code groß auf dem Bildschirm, zusammen mit Empfänger, IBAN, Betrag und Verwendungszweck – praktisch, wenn der Kunde direkt nach der Feier bezahlt. Mit „Als bezahlt markieren“ geht die Rechnung danach direkt ins Archiv.

## 0.14.1 – 2026-11-17

### Behoben
- Angebotsliste: Seit dem neuen Senden-Button ragte die Zeile über den Rand der Karte hinaus („Löschen“ stand außerhalb). „Bearbeiten“ und „Löschen“ sind jetzt kompakte Symbol-Buttons (✎ und ✕, mit Tooltip), Kundennamen haben wieder mehr Platz.

## 0.14.0 – 2026-11-17

### Neu
- **Erinnerung an Datensicherungen** auf der Startseite: Die Karte „Datensicherung“ zeigt, wie lange die letzte heruntergeladene Sicherung her ist („vor 24 Tagen“), mit Fortschrittsbalken bis zur nächsten Erinnerung und Button **Jetzt sichern**. Ist die eingestellte Zeit überschritten (oder wurde noch nie gesichert), wird die Karte rot. Das Intervall lässt sich unter ⚙ Einstellungen → Datensicherung & Export ändern (Standard 30 Tage, 0 = keine Erinnerung).
- Die Desktop-Version zeigt dort zusätzlich, wann die letzte automatische Tageskopie angelegt wurde.

## 0.13.0 – 2026-11-17

### Neu
- **E-Mail-Versand**: Rechnungen, Angebote, Zahlungserinnerungen und Mahnungen direkt aus der App verschicken – über das eigene Postfach (SMTP), mit jedem Anbieter oder eigenem Mailserver. Unter ⚙ Einstellungen → E-Mail-Versand gibt es Vorlagen für gängige Anbieter (WEB.DE, GMX, Gmail, Outlook.com, iCloud, T-Online, Yahoo, freenet, IONOS, STRATO, Posteo, mailbox.org) samt Hinweisen zu Freischaltung bzw. App-Passwort; Server, Port und Verschlüsselung bleiben frei änderbar. Mit „Testmail an mich senden“ lässt sich die Einrichtung prüfen.
- **Versand-Dialog** (Briefumschlag an jeder Rechnung und jedem Angebot, im Editor „Senden“): Empfänger aus den Kundendaten, Betreff und Text aus anpassbaren Vorlagen mit Platzhaltern, PDF als Anhang (bei Mahnungen Mahnung + Rechnung), optional Kopie an mich (BCC). Eine neue E-Mail-Adresse kann direkt beim Kunden gespeichert werden.
- Verschickte Belege zeigen „✉ Datum“, gesendete Mahnungen ein ✉ am Mahnungs-Chip. Rechnungen werden beim Versenden festgeschrieben.
- Herunterladen bleibt wie bisher möglich – zusätzlich direkt im Versand-Dialog („PDF herunterladen“, auf Geräten mit Teilen-Funktion auch „Teilen …“, z. B. für WhatsApp).

### Sicherheit
- Das E-Mail-Passwort wird nie an die Oberfläche zurückgegeben und ist nicht in der herunterladbaren Sicherung enthalten; beim Einspielen einer Sicherung bleibt das gespeicherte Passwort erhalten.

## 0.12.1 – 2026-11-17

### Behoben
- Die Option „Beim Start nach neuen Versionen suchen“ wurde unter ⚙ Einstellungen auch in der Home-Assistant-App angezeigt – sie gilt nur für die Desktop-Version und ist dort jetzt wieder ausgeblendet.
- Kleinere Darstellungsfehler: Hinweistexte bei „Datensicherung & Export“ brachen mitten im Satz um, „nächste Frist“ in der Summenzeile der offenen Rechnungen ebenfalls.

## 0.12.0 – 2026-11-17

### Neu
- **Festschreiben & Storno**: Rechnungen lassen sich nur noch ändern oder löschen, solange sie nicht festgeschrieben sind. Festgeschrieben wird automatisch beim Bezahlt-Markieren, bei einer Mahnung oder beim Senden an Paperless – oder per 🔒 von Hand (z. B. nach dem Versenden). Korrigiert wird dann per **Stornorechnung** mit eigener Nummer und negativen Beträgen; beide Rechnungen landen im Archiv („Storno zu 038“ / „storniert → 040“). Beim Löschen einer nicht festgeschriebenen Rechnung warnt die App, wenn dadurch eine Lücke im Nummernkreis entsteht.
- **Zahlungserinnerung und Mahnungen**: In „Offene Rechnungen“ erzeugt ein Klick die nächste Stufe – Zahlungserinnerung, 1. Mahnung, 2. Mahnung – als PDF mit Bezug auf die Rechnung, Fälligkeitsdatum und neuer Frist (einstellbar, Standard 7 Tage). Erstellte Mahnungen stehen als Link an der Rechnung; eine Kopie landet im PDF-Ordner. Auf der Startseite steht bei überfälligen Rechnungen die letzte Mahnung dabei.
- **Datensicherung**: Unter ⚙ Einstellungen alle Daten als eine Datei herunterladen und wieder einspielen (der bisherige Stand wird vorher automatisch gesichert). Die Desktop-Version sichert außerdem einmal pro Tag automatisch (die letzten 14 Tage).
- **Export für den Steuerberater**: alle Rechnungen eines Jahres als Excel-Tabelle (CSV) – mit Status, Bezahlt-Datum und Stornos – plus alle PDFs in einer ZIP-Datei.
- Beim Bezahlt-Markieren merkt sich die App jetzt das **Datum der Zahlung** (für den Export).
- **Automatische Tests** im Repository, die bei jedem Push und vor jedem Bau der Desktop-Version laufen.

### Geändert
- Bestehende bezahlte oder an Paperless gesendete Rechnungen werden beim Update automatisch festgeschrieben, ebenso importierte alte Rechnungen. Ein Klick auf eine festgeschriebene Rechnung öffnet das PDF statt den Editor.
- Das Archiv zeigt jetzt bezahlte **und** stornierte Rechnungen.

## 0.11.1 – 2026-11-16

### Behoben
- Desktop-Version (Mac): Die Update-Prüfung meldete „nicht möglich“, weil die gebündelte App die Zertifikate für die sichere Verbindung zu GitHub nicht fand. Die Zertifikate werden jetzt mitgeliefert.

## 0.11.0 – 2026-11-16

### Neu
- **Desktop-Version: Update-Hinweis** – beim Start fragt die App bei GitHub nach der neuesten Version. Ist eine neuere verfügbar, erscheint oben ein Hinweis mit Link zum Download (lässt sich je Version ausblenden). Unter **⚙ Einstellungen** steht neben der Version „aktuell“ bzw. „Update verfügbar“; dort lässt sich die Prüfung auch abschalten. Es werden keine persönlichen Daten übertragen.
- In der Home-Assistant-App ändert sich nichts – dort kommen Updates wie gewohnt über Home Assistant.

## 0.10.1 – 2026-11-16

### Geändert
- Das GitHub-Repository heißt jetzt **dj-office-studio** (vorher ha-rechnungen). Links in der App (Changelog unter ⚙ Einstellungen) und in der README zeigen auf die neue Adresse. In Home Assistant muss nichts geändert werden – die alte Adresse wird weitergeleitet.

## 0.10.0 – 2026-11-16

### Neu
- **Desktop-Version für Windows und macOS** (ohne Home Assistant): eigenständige App zum Herunterladen, gleiche Funktionen und Oberfläche. Daten und PDFs liegen im Dokumente-Ordner unter „DJ Office Studio“. Details in der README, Abschnitt „Ohne Home Assistant (Windows / Mac)“.
- PDFs nutzen am Desktop – falls vorhanden – Calibri (Schrift der Word-Vorlage), sonst Arial.

### Geändert
- In der Home-Assistant-App ändert sich nichts; Hinweise wie „unter /share oder /media“ erscheinen nur noch dort.

## 0.9.2 – 2026-11-16

### Neu
- Unter **⚙ Einstellungen** steht jetzt die installierte **Version** der App, mit Link zum Changelog („Was ist neu?“).

## 0.9.1 – 2026-11-16

### Entfernt
- Die alten Felder in der Home-Assistant-Konfiguration (*Einstellungen → Apps → DJ Office Studio → Konfiguration*) sind weg – alle Einstellungen werden nur noch in der App unter **⚙** gemacht. Die Werte wurden mit 0.9.0 bereits in die App übernommen.

## 0.9.0 – 2026-11-16

### Neu
- **Einstellungen direkt in der App**: Oben rechts gibt es jetzt **⚙ Einstellungen** – Absender (Name, Adresse, Telefon, Ort vor dem Datum), Bankverbindung, Steuernummer und Kleinunternehmer-Hinweis, Startnummern für Rechnungen und Angebote, Gültigkeit neuer Angebote, PDF-Ordner sowie Paperless werden dort eingetragen und sofort wirksam (kein Neustart der App nötig).
- Der Hinweis „Absenderdaten fehlen“ verlinkt direkt auf die Einstellungen.

### Geändert
- **Umstieg**: Beim ersten Start übernimmt die App die bisherigen Werte aus der Home-Assistant-Konfiguration automatisch einmalig. Danach gelten nur noch die Einstellungen in der App – Änderungen in der Home-Assistant-Konfiguration haben keine Wirkung mehr. Die alten Felder dort werden in einer späteren Version entfernt.

## 0.8.6 – 2026-11-16

### Geändert
- Angebotsliste: Bei angenommenen Angeboten steht der Link zur Rechnung jetzt kurz als „→ Rechnung 040“ (voller Name im Tooltip) – vorher konnte der lange Name die Tabelle über den Rand hinausschieben.
- README: neue Screenshots (Rechnungseditor, Startseite mit offenen Angeboten, Angebotsansicht) und aktualisierte Bedienungshinweise.

## 0.8.5 – 2026-11-16

### Neu
- **Offene Angebote** oben in der Angebotsansicht: alle Angebote mit Status „offen“ mit Angebotsdatum, Betrag und Restlaufzeit („noch 12 Tage“, „endet heute“, „seit 3 Tagen abgelaufen“) – bald ablaufende zuerst, abgelaufene am Ende. Summenzeile mit Anzahl, Gesamtbetrag der noch gültigen Angebote und nächstem Ablauf; direkt **→ Rechnung** möglich.
- **Startseite**: neue Karte „Offene Angebote“ mit Summe und den nächsten vier Angeboten, außerdem ein Hinweis, wenn ein Angebot in den nächsten 3 Tagen abläuft.

### Geändert
- Die bisherige Angebotsliste heißt jetzt „Alle Angebote“.

## 0.8.4 – 2026-11-16

### Neu
- **Angebote an Paperless senden**: In der Angebotsliste lassen sich Angebote jetzt markieren (einzeln oder „alle“) und mit **⇪ An Paperless senden** in den Paperless-Eingang legen – genau wie Rechnungen im Archiv (sichtbar bei eingeschaltetem `paperless_installiert`).
- Übertragene Angebote sind mit **„Paperless ✓“** markiert; ein Klick setzt die Markierung zurück.
- Markierte Angebote lassen sich außerdem **herunterladen** (mehrere als ZIP, eines direkt als PDF).

## 0.8.3 – 2026-11-16

### Neu
- Neue Option **`angebot_startnummer`** (Standard: 1): Ab dieser Nummer zählen die Angebote. Wie bei Rechnungen gilt: Gibt es schon höhere Angebotsnummern, wird ab der höchsten weitergezählt.

## 0.8.2 – 2026-11-16

### Geändert
- **Neues Menü** in der Kopfzeile – jetzt auch auf der Startseite: **Rechnungen** (Neue Rechnung, Rechnungen), **Angebote** (Neues Angebot, Angebote) und **Stammdaten** (Kunden, Rechnungsposten, Zahlungsbedingungen) als aufklappbare Untermenüs.
- Hinweis zu fehlenden Absenderdaten nennt jetzt den richtigen App-Namen („Apps → DJ Office Studio → Konfiguration“).

## 0.8.1 – 2026-11-16

### Neu
- **Alte Angebote importieren**: Der Import nimmt jetzt auch Angebots-PDFs an – gemischt mit Rechnungen, die App erkennt selbst, was was ist. Erkannt werden Angebotsnummer, Datum, Empfänger, Positionen, **gültig bis** (als Datum oder z. B. „14 Tage gültig“) und die **Hinweise**. Angebote ohne Nummer bekommen beim Übernehmen die nächste freie Nummer.
- Beim Übernehmen lässt sich der Status der importierten Angebote wählen (offen / angenommen / abgelehnt).
- In der Angebotsliste gibt es dafür den Button **⇪ Alte Angebote importieren**; die Startseiten-Kachel „Importieren“ gilt für beides.

## 0.8.0 – 2026-11-16

### Neu
- **Angebote schreiben**: Neuer Bereich **Angebote** (Menü und Startseite: „Neues Angebot“, „Angebote“). Angebote entstehen im gewohnten Editor – mit Kunden-Autovervollständigung, Rechnungsposten und von/bis-Zeiten.
- Inhalt eines Angebots: Angebotsnummer (eigener Nummernkreis ab 001), Angebotsdatum, **Gültig bis** (Bindefrist), Positionen mit Datum der Veranstaltung und Preis, Gesamtsumme, optionale Zahlungsbedingung und freie **Hinweise** (z. B. Preis je Verlängerungsstunde, Leistungsumfang, GEMA-Anmeldung). Absender, Bankverbindung, Steuernummer und Kleinunternehmer-Hinweis stehen wie bei der Rechnung in der Fußzeile.
- PDF im Layout der Rechnung, Dateiname z. B. `Angebot_001_120627.pdf`; eine Kopie landet wie gewohnt im PDF-Ordner.
- **Angebotsliste** mit Suche, Status (offen / angenommen / abgelehnt) und Restlaufzeit bzw. „abgelaufen“.
- **→ Rechnung**: Übernimmt Kunde, Positionen und ggf. Zahlungsbedingung in eine neue Rechnung; beim Speichern wird das Angebot automatisch als „angenommen“ markiert und mit der Rechnung verknüpft.
- Neue Option `angebot_gueltigkeit_tage` (Standard 30) für die vorgeschlagene Bindefrist.

### Geändert
- Startseite: Kacheln jetzt in zwei Reihen à vier (mit „Neues Angebot“ und „Angebote“).

## 0.7.2 – 2026-11-16

### Neu
- Die Markierung **„Paperless ✓“** im Archiv lässt sich per Klick (mit Rückfrage) **zurücksetzen** – z. B. wenn das Dokument in Paperless gelöscht wurde. Die Rechnung kann danach ohne Dubletten-Nachfrage erneut gesendet werden.

## 0.7.1 – 2026-11-16

### Neu
- Neue Option **`paperless_installiert`** (Standard: aus). Nur wenn sie eingeschaltet ist, erscheint im Archiv der Button **⇪ An Paperless senden** – wer Paperless nicht nutzt, sieht ihn nicht.

## 0.7.0 – 2026-11-16

### Geändert
- **Paperless über den Eingangsordner**: „An Paperless senden“ legt die PDFs jetzt einfach in den Eingangsordner (consume) von Paperless – keine Adresse, kein API-Token und keine Port-Freigabe mehr nötig. Paperless liest sie von dort automatisch ein.
- Neue Option `paperless_eingangsordner` (Standard: `/share/paperless/consume`); `paperless_url` und `paperless_token` entfallen.

## 0.6.2 – 2026-11-16

### Geändert
- Der Button **⇪ An Paperless senden** ist bei markierten Rechnungen jetzt immer sichtbar. Ist Paperless noch nicht eingerichtet, erklärt ein Hinweis, was in der Konfiguration einzutragen ist (vorher war der Button dann einfach ausgeblendet).

## 0.6.1 – 2026-11-16

### Geändert
- **Paperless**: Es wird nur noch die komplette PDF-Datei übertragen – ohne Titel, Datum, Korrespondent, Dokumenttyp oder Tags. Die weitere Verarbeitung übernimmt Paperless selbst.
- Die Optionen `paperless_dokumenttyp`, `paperless_tags` und `paperless_kunde_als_korrespondent` entfallen; es bleiben `paperless_url` und `paperless_token`.

## 0.6.0 – 2026-11-16

### Neu
- **An Paperless-ngx senden**: Markierte Rechnungen im Archiv lassen sich mit **⇪ An Paperless senden** direkt an Paperless übertragen – mit Titel, Rechnungsdatum, Kunde als Korrespondent, Dokumenttyp und Tags (fehlende werden in Paperless automatisch angelegt).
- Bereits übertragene Rechnungen sind im Archiv mit **„Paperless ✓“** markiert; vor einem erneuten Senden fragt die App nach, damit keine Dubletten entstehen.
- Neue Optionen in der Konfiguration: `paperless_url`, `paperless_token`, `paperless_dokumenttyp`, `paperless_tags`, `paperless_kunde_als_korrespondent`. Ohne URL und Token bleibt der Button ausgeblendet.

## 0.5.7 – 2026-11-16

### Neu
- **Mehrere Rechnungen herunterladen**: Im Archiv gibt es vorne in jeder Zeile ein Kästchen zum Markieren, in der Kopfzeile eins für „alle angezeigten auswählen“ (berücksichtigt Suche/Filter). Sobald etwas markiert ist, erscheint eine Leiste mit **⇩ Herunterladen** – mehrere Rechnungen kommen als ZIP-Datei mit allen PDFs, eine einzelne direkt als PDF.

## 0.5.6 – 2026-11-16

### Neu
- **Hell/Dunkel-Umschalter** oben rechts in der Kopfzeile (Mond-/Sonnen-Symbol). Ohne eigene Wahl folgt die App weiterhin der Systemeinstellung; die gewählte Darstellung wird im Browser gespeichert.

## 0.5.5 – 2026-11-16

### Behoben
- PDF: Bei längeren Rechnungen landete „Mit freundlichen Grüßen“ unten auf Seite 1 und der Name allein auf Seite 2. Gruß und Name bleiben jetzt immer zusammen – passt der Block nicht mehr auf die Seite, kommen beide gemeinsam auf die nächste.

## 0.5.4 – 2026-11-15

### Neu
- **Offene Rechnungen direkt löschen**: Jede Zeile in „Offene Rechnungen“ hat jetzt ein ✕ zum Löschen (mit Sicherheitsabfrage). Vorher musste die Rechnung erst als bezahlt markiert und dann im Archiv gelöscht werden.

## 0.5.3 – 2026-11-15

### Geändert
- **„Anlässe“ heißt jetzt „Rechnungsposten“** – im Menü, auf der Startseite, im Editor („Rechnungsposten wählen …“) und beim Import. Bestehende Einträge bleiben unverändert erhalten.

## 0.5.2 – 2026-11-15

### Geändert
- Auf der **Startseite** wird die Navigationsleiste ausgeblendet – die Kacheln übernehmen die Navigation. Auf allen anderen Seiten bleibt sie wie gewohnt sichtbar.
- Ein Klick auf das **Logo** oben links führt jederzeit zurück zur Startseite.

## 0.5.1 – 2026-11-15

### Geändert
- **Startseite** neu aufgebaut: Statt der Aufgabenliste gibt es jetzt **Aktions-Kacheln** für alle Bereiche der App (Neue Rechnung, Rechnungen, Importieren, Kunden, Anlässe, Zahlungsbedingungen).
- Darunter nur noch der **Status der Rechnungen**: offene Rechnungen mit Restzeit (Warnung bei überfälligen oder heute fälligen Rechnungen), Umsatz und die letzten Rechnungen.

### Entfernt
- Aufgabenliste (To-dos) auf der Startseite.

## 0.5.0 – 2026-11-15

### Neu
- **Startseite** als neuer erster Menüpunkt (öffnet sich beim Aufruf der App):
  - Begrüßung mit Datum und Schnellaktionen (Neue Rechnung, Kunde anlegen, Rechnungen importieren)
  - **Aufgaben**: eigene To-do-Liste mit optionalem Fälligkeitsdatum („heute“, „morgen“, „2 Tage überfällig“), abhaken, erledigte ein-/ausklappen und löschen
  - **Hinweise**: überfällige oder heute fällige Rechnungen, überfällige Aufgaben, fehlende Absenderdaten
  - Kurzübersicht offene Rechnungen, Umsatz (aktueller Monat, aktuelles Jahr, Vorjahr) und die letzten Rechnungen
- Die übrigen Seiten bleiben unverändert.

## 0.4.3 – 2026-11-14

### Neu
- App-Symbol (`icon.png`) und Logo (`logo.png`) für die App-Übersicht in Home Assistant.

## 0.4.2 – 2026-11-14

### Geändert
- Offene Rechnungen: Die drei Kacheln (offen gesamt, überfällig, fällig in 7 Tagen) wurden durch **eine Summenzeile** ersetzt – Anzahl offener Rechnungen, Gesamtbetrag und die nächste Frist.

## 0.4.1 – 2026-11-14

### Geändert
- **Offene Rechnungen** kompakter: pro Zeile nur noch Rechnungsname, Betrag, verbleibende Zeit und ein Haken „Bezahlt“. Haken setzen verschiebt die Rechnung ins Archiv. Ein Klick auf den Rechnungsnamen öffnet sie im Editor.
- **Archiv** wieder im bisherigen Aussehen (Spalte „Nr.“ statt Rechnungsname) – enthält weiterhin nur bezahlte Rechnungen.

## 0.4.0 – 2026-11-14

### Neu
- **Archiv**: Bezahlte Rechnungen stehen jetzt im Archiv. Wird eine Rechnung auf „bezahlt“ gesetzt, wandert sie aus den offenen Rechnungen ins Archiv; Haken im Archiv entfernen holt sie zurück.
- Changelog (diese Datei) – wird in Home Assistant beim Update angezeigt.

### Geändert
- Offene Rechnungen zeigen zuerst den **Rechnungsnamen** (z. B. `Rechnung_037_311026`, wie die PDF-Datei) und direkt dahinter Status bzw. Restzeit; darunter Kunde, Rechnungsdatum und Fälligkeit.
- Offene Rechnungen haben eigene Buttons für PDF, Bearbeiten und Löschen.
- Die Liste „Alle Rechnungen“ heißt jetzt „Archiv“ und zeigt den Rechnungsnamen statt nur der Nummer. Filter „offen/bezahlt“ und Sortierung nach Status entfallen.

## 0.3.3 – 2026-11-14

### Neu
- Übersicht **Offene Rechnungen**: Summen für offen, überfällig und in 7 Tagen fällig; je Rechnung Fälligkeitsdatum und Restzeit („noch 5 Tage“, „3 Tage überfällig“). Das Zahlungsziel wird aus der Zahlungsbedingung gelesen und ab Rechnungsdatum gerechnet.

## 0.3.2 – 2026-11-14

### Neu
- Rechnungsliste sortierbar nach Nummer, Datum, Kunde, Betrag und Status – per Klick auf die Spaltenköpfe oder über ein Auswahlfeld. Die Sortierung wird gemerkt.
- Filter alle/offen/bezahlt.

## 0.3.1 – 2026-11-14

### Geändert
- Neuer Name **DJ Office Studio** (Seitenleiste, App-Store, Titel).
- Neues Logo (Schallplatte mit Tonarm) und Favicon.
- Ruhigeres Grün (`#4ade80`) statt Leucht-Neon.

## 0.3.0 – 2026-11-14

### Neu
- Positionen mit **Anlass** (Hochzeit, Geburtstag, Firmenfeier, …) und von/bis-Zeiten; der Rechnungstext wird daraus erzeugt.
- Freitext-Option für Positionen ohne Anlass.

### Geändert
- Tab „Textbausteine“ heißt jetzt „Anlässe“. Ohne eigene Vorlage wird „DJ – Tätigkeit <Anlass> – {von} Uhr bis {bis} Uhr“ verwendet.
- Unveränderte alte Standard-Bausteine werden automatisch zu Anlässen umbenannt (Preisangaben entfernt).
- Import schlägt Anlässe ohne Preisangaben vor.

## 0.2.1 – 2026-11-14

### Behoben
- Import erkannte mit Word erzeugte Rechnungs-PDFs nicht („Empfänger oder Positionen nicht erkannt“).

## 0.2.0 – 2026-11-14

### Neu
- **Import alter Rechnungen** (PDF): Empfänger, Positionen, Nummer, Datum und Zahlungsbedingung werden erkannt; Empfänger, Textbaustein-Vorschläge und Rechnungen können ausgewählt und übernommen werden.

## 0.1.5 – 2026-11-14

### Geändert
- Farbschema Schwarz/Weiß/Grün.

## 0.1.4 – 2026-11-14

### Behoben
- Nach Updates wurde teilweise noch das alte Design angezeigt (Browser-Cache).

## 0.1.3 – 2026-11-14

### Geändert
- Modernes Design: Kartenlayout, nummerierte Positionen, feste Aktionsleiste, Bezahlt-Schalter, Dark Mode.

## 0.1.2 – 2026-11-14

### Geändert
- Preise werden nicht mehr automatisch berechnet, sondern pro Position individuell eingetragen.

## 0.1.1 – 2026-11-14

### Behoben
- Installation schlug in Home Assistant fehl (`apt-get: not found`).

## 0.1.0 – 2026-11-14

### Neu
- Erste Version: Rechnungseditor mit Kundenverwaltung, Textbausteinen, Zahlungsbedingungen, PDF im Layout der Vorlage, Rechnungsliste, fortlaufende Nummer ab 037.
