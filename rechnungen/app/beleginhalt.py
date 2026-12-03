"""Seit 1.19.3: Wer hat den Beleg ausgestellt, was wurde gekauft und welche Kategorie passt – nur aus dem Belegtext,
ohne fremde Dienste. Grundsatz wie überall beim Auslesen: lieber kein Vorschlag als ein falscher."""
import re

# ---------- Lieferant ----------

RECHTSFORM = re.compile(
    r"(?<![\w-])(?:GmbH\s*&\s*Co\.?\s*KG(?:aA)?|AG\s*&\s*Co\.?\s*KG|gGmbH|GmbH|mbH|KGaA|AG|UG\s*\(haftungsbeschränkt\)|UG"
    r"|e\.\s?K(?:fm|fr)?\.|OHG|KG|GbR|PartG(?:mbB)?|e\.\s?V\.|SE|Ltd\.?|Limited|Inc\.?|LLC|Corp\.?|S\.?\s?à\s?r\.?\s?l\.?"
    r"|S\.?a\.?r\.?l\.?|SAS|S\.A\.|SA|B\.V\.|N\.V\.|S\.r\.l\.|S\.L\.U?\.|plc|PLC|Pty\.? Ltd\.?)(?![\w-])")
# Wörter vor der Rechtsform, die nicht mehr zum Namen gehören („Vielen Dank für Ihren Einkauf bei der …“)
NAME_ENDE = {"der", "die", "das", "den", "dem", "des", "bei", "von", "vom", "an", "mit", "durch", "ist", "sind", "wird", "über",
             "unter", "für", "und", "the", "by", "from", "at", "with", "sold", "verkauft", "betrieben", "operated", "powered",
             "marken", "marke", "copyright", "©", "ein", "eine", "einer", "handelsname", "sowie", "oder", "or", "and"}
KOPF_ZEILEN = 15
FUSS = re.compile(r"(?i)geschäftsführ|amtsgericht|registergericht|handelsregister|\bHR[AB]\b|ust\.?-?\s?id|steuer-?\s?nr|sitz der|"
                  r"vorstand|inhaber|\binh\.|vat\s?id|registered|impressum")
BANK = re.compile(r"(?i)\biban\b|\bbic\b|bankverbindung|kreditinstitut|sparkasse|volksbank|raiffeisenbank|\bbank\b|"
                  r"\bkonto\b|zahlungsempfänger")
# Kommen auf vielen Belegen vor, ohne sie ausgestellt zu haben (Zahlung, Versand)
DIENSTLEISTER = re.compile(r"(?i)paypal|klarna|stripe|adyen|mollie|unzer|sofort\b|giropay|amazon payments|apple pay|"
                           r"google pay|\bdhl\b|\bdpd\b|hermes|\bgls\b|\bups\b|mastercard|visa\b")
KUNDE = re.compile(r"(?i)^(?:rechnungs?adresse|rechnungsanschrift|lieferadresse|lieferanschrift|rechnung an|liefern an|"
                   r"rechnungsempfänger|empfänger|kunde|kundin|bill(?:ed)? to|ship(?:ped)? to|sold to|invoice to|käufer)\b")
PLZ = re.compile(r"(?<!\d)(?:D-?\s?)?\d{5}(?!\d)\s+\S")
TRENNER = re.compile(r"\s+[·•|–—]\s+|\s+-\s+|\s*[·•|]\s*")
# Mail-Anzeigenamen ohne Firmennamen
ALLGEMEIN = {"service", "kundenservice", "customer", "kunden", "info", "information", "noreply", "no-reply", "no_reply", "reply",
             "donotreply", "do-not-reply", "rechnung", "rechnungen", "rechnungsversand", "invoice", "invoices", "billing", "bestellung",
             "bestellungen", "bestellbestätigung", "order", "orders", "shop", "onlineshop", "online-shop", "team", "support", "newsletter",
             "mail", "e-mail", "email", "buchhaltung", "versand", "auftrag", "kontakt", "contact", "hello", "hallo", "hi", "receipts",
             "receipt", "payments", "payment", "zahlung", "accounting", "abrechnung", "kundenkonto", "account", "notification",
             "notifications", "benachrichtigung", "ihr", "ihre", "dein", "deine", "your", "vom", "von", "from", "the", "de", "com",
             "sales", "verkauf", "store", "webshop", "kundendienst", "services"}
FREEMAIL = {"gmail", "googlemail", "web", "gmx", "t-online", "outlook", "hotmail", "live", "icloud", "me", "mac", "yahoo", "aol",
            "posteo", "mailbox", "freenet", "arcor", "online", "example", "invalid", "paypal", "ebay-kleinanzeigen", "kleinanzeigen"}
DOMAIN = re.compile(r"(?i)(?:\bwww\.|@|https?://)((?:[a-z0-9-]+\.)+[a-z]{2,})\b")


def _sauber(name):
    name = re.sub(r"^[\s©,.;:|·•\-–(]+|[\s,;:|·•\-–(]+$", "", name)
    name = re.sub(r"^(?:copyright\s*)?©?\s*(?:\d{4}\s*(?:[-–]\s*\d{4})?\s*)?", "", name, flags=re.I)
    return " ".join(name.split())[:80]


def _name_mit_rechtsform(stueck):
    """„Vielen Dank für Ihren Einkauf bei der Musterhaus GmbH.“ → „Musterhaus GmbH“."""
    m = RECHTSFORM.search(stueck)
    if not m:
        return None
    vorne = stueck[:m.start()]
    if ":" in vorne:
        vorne = vorne.rsplit(":", 1)[1]
    woerter = []
    for w in reversed(vorne.split()):
        if w.casefold().strip(",.") in NAME_ENDE or w.endswith((".", ",", ";")) and len(w) > 4 and not w[:-1].isupper():
            break
        woerter.insert(0, w)
        if len(woerter) == 6:
            break
    while woerter and woerter[0].casefold() in ("firma", "fa.", "&", "-", "und"):
        woerter.pop(0)
    if not woerter or not re.search(r"[A-Za-zÄÖÜäöü]{2}", " ".join(woerter)) or not re.match(r"[\w&\"'„(]", woerter[0]):
        return None
    if not any(w[:1].isupper() or w[:1].isdigit() for w in woerter):
        return None
    return _sauber(" ".join(woerter) + " " + m.group(0))


def _schluessel(name):
    """Vergleichsform: ohne Rechtsform, Satzzeichen und Groß/klein."""
    t = RECHTSFORM.sub(" ", name or "")
    return " ".join(re.findall(r"[^\W_]+", t.casefold().replace("&", " ")))


def domain_name(domain):
    """„mail.music-shop.de“ → „Music Shop“; Freemailer und Zahlungsdienste → None."""
    teile = (domain or "").lower().strip(".").split(".")
    if len(teile) < 2:
        return None
    if len(teile) >= 3 and teile[-2] in ("co", "com", "org", "net", "ac", "gv") and len(teile[-1]) == 2:
        teile = teile[:-1]
    label = teile[-2]
    if label in FREEMAIL or len(label) < 2:
        return None
    if label.startswith("xn--"):
        return None
    return " ".join(w[:1].upper() + w[1:] for w in label.split("-") if w) or None


def domains(text):
    """Webseiten und Mail-Domains im Text → Firmennamen daraus (häufigste zuerst)."""
    zaehler = {}
    for m in DOMAIN.finditer(text or ""):
        n = domain_name(m.group(1))
        if n:
            zaehler[n] = zaehler.get(n, 0) + 1
    return sorted(zaehler, key=lambda n: -zaehler[n])


def lieferanten(zeilen, eigen=lambda t: False):
    """Mögliche Aussteller eines Belegs, der wahrscheinlichste zuerst.
    eigen(text) → True, wenn der Text den Nutzer selbst bezeichnet (dann ist er nie Lieferant)."""
    kunde_bis = -1
    punkte, reihenfolge = {}, []
    web = domains("\n".join(zeilen))
    web_schl = {_schluessel(w).replace(" ", "") for w in web}

    def dazu(name, wert, i):
        if not name or eigen(name) or DIENSTLEISTER.search(name) and wert < 6:
            return
        s = _schluessel(name)
        if not s or len(s) < 2:
            return
        if s not in punkte:
            punkte[s] = [0, name, i]
            reihenfolge.append(s)
        p = punkte[s]
        p[0] += wert
        if RECHTSFORM.search(name) and not RECHTSFORM.search(p[1]):
            p[1] = name          # vollständiger Name mit Rechtsform

    for i, z in enumerate(zeilen[:400]):
        if KUNDE.match(z):
            kunde_bis = i + 5
            continue
        if i <= kunde_bis or eigen(z):
            continue
        bank = bool(BANK.search(z))
        fuss = bool(FUSS.search(" ".join(zeilen[max(0, i - 2):i + 3])))
        stuecke = TRENNER.split(z)
        # Absenderzeile über dem Adressfeld: „Firma · Straße 1 · 12345 Ort“ – das erste Stück ist der Name
        if len(stuecke) >= 3 and PLZ.search(z) and i < KOPF_ZEILEN + 10 and not bank:
            erstes = _sauber(stuecke[0])
            if re.search(r"[A-Za-zÄÖÜäöü]{3}", erstes) and not re.search(r"\d", erstes) and len(erstes) <= 60:
                dazu(erstes, 6, i)
        for st in ([] if bank else stuecke):
            name = _name_mit_rechtsform(st)
            if not name:
                continue
            wert = 4 + (3 if i < KOPF_ZEILEN else 0) + (2 if fuss else 0)
            if _schluessel(name).replace(" ", "") in web_schl or any(w and w in _schluessel(name).replace(" ", "") for w in web_schl):
                wert += 3
            dazu(name, wert, i)
    # Webseite im Beleg stützt passende Namen – und ist sonst selbst ein Vorschlag
    for n in web:
        dazu(n, 2, 999)
    # Kassenbon, kleiner Laden: der Name steht oben, ohne Rechtsform
    if not punkte:
        for i, z in enumerate(zeilen[:6]):
            if i <= kunde_bis or eigen(z) or KUNDE.match(z):
                continue
            if (re.search(r"[A-Za-zÄÖÜäöü]{3}", z) and not PLZ.search(z) and not re.search(r"\d", z) and len(z) <= 50
                    and not re.search(r"(?i)rechnung|invoice|quittung|beleg|kassenbon|seite|datum|straße|str\.|weg\b|platz\b|"
                                      r"\bherrn?\b|\bfrau\b|\btel\b|\bfax\b|www|@|willkommen|welcome", z)):
                name = _sauber(z)
                dazu(name.title() if name.isupper() and " " in name else name, 1, i)
                break
    besten = sorted(reihenfolge, key=lambda s: (-punkte[s][0], punkte[s][2]))
    return [punkte[s][1] for s in besten if punkte[s][0] > 0]


def _label(adresse):
    m = re.search(r"@([\w.-]+)", adresse or "")
    n = domain_name(m.group(1)) if m else None
    return _schluessel(n).replace(" ", "") if n else ""


def anzeigename(anzeige, adresse=""):
    """Anzeigename einer Mail, wenn er einen Namen enthält: „Kundenservice“ → None; „Thomann Service“ von thomann.de →
    „Thomann“; „Plugin Shop“ bleibt „Plugin Shop“ (Allgemeines fällt nur weg, wenn der Rest zur Absender-Domain passt)."""
    if "@" in (anzeige or ""):
        return None
    woerter = [w for w in re.split(r"\s+", (anzeige or "").strip(" \"'")) if w]
    rest = [w for w in woerter if w.casefold().strip(".:-–,|") not in ALLGEMEIN and not re.fullmatch(r"[-–|:·,]+", w)]
    fuell = ("-", "–", "von", "bei", "der", "die", "das", "&", "und", "|", ":")
    while rest and rest[-1].casefold() in fuell:
        rest.pop()
    while rest and rest[0].casefold() in fuell:
        rest.pop(0)
    if not re.search(r"[A-Za-zÄÖÜäöü]{2}", " ".join(rest)):
        return None
    if len(rest) < len(woerter):
        kurz, label = _schluessel(" ".join(rest)).replace(" ", ""), _label(adresse)
        if label and kurz and (kurz in label or label in kurz):
            return " ".join(rest).strip(" -–|:,")[:80]
    return " ".join(woerter).strip(" -–|:,")[:80]


def mail_name(anzeige, adresse):
    """Anzeigename, sonst Name aus der Domain („noreply@mail.music-shop.de“ → „Music Shop“)."""
    m = re.search(r"@([\w.-]+)", adresse or "")
    return anzeigename(anzeige, adresse) or (domain_name(m.group(1)) if m else None)


# Allein zu allgemein, um zwei Namen gleichzusetzen („Music“ ≠ „Music Store“)
GEMEIN = {"music", "musik", "store", "shop", "technik", "media", "sound", "audio", "licht", "event", "events", "druck", "online",
          "service", "services", "deutschland", "germany", "europe", "international", "digital", "group", "gruppe", "handel",
          "versand", "markt", "haus", "studio", "records", "beispiel", "muster"}


def gleicher_name(a, b):
    """Derselbe Lieferant? „Thomann GmbH“ = „THOMANN“ = „Musikhaus Thomann e.K.“ (unterscheidendes Wort ab 5 Zeichen)."""
    x, y = _schluessel(a).split(), _schluessel(b).split()
    if not x or not y:
        return False
    if x == y or "".join(x) == "".join(y):
        return True
    kurz, lang = (x, y) if len(x) <= len(y) else (y, x)
    return len(kurz) == 1 and len(kurz[0]) >= 5 and kurz[0] not in GEMEIN and kurz[0] in lang


# ---------- Gekaufte Artikel ----------

_BETRAG = re.compile(r"(?:[-–]?\s?(?:€|EUR|USD|\$|£|CHF)\s?)?(?<![\w.,])\d{1,3}(?:[.,  ]\d{3})*(?:[.,]\d{2})(?![\d])\s?(?:€|EUR|Euro|USD|\$|£|CHF)?"
                     r"|(?<![\w.,])\d+,-\s?(?:€|EUR|Euro)?")
NAME_SPALTE = re.compile(r"(?i)artikel|bezeichnung|beschreibung|leistung|produkt|description|\bitem|\bproduct|\btitel\b|\bware\b")
ZAHL_SPALTE = re.compile(r"(?i)menge|anzahl|\banz\b|stück|\bstk\b|\bqty\b|quantity|preis|price|betrag|amount|summe|gesamt|total|"
                         r"\bust\b|mwst|\bpos\b|einheit")
STOPP = re.compile(r"(?i)^(?:zwischen-?\s?summe|summe|gesamt|netto|nettobetrag|warenwert|rechnungsbetrag|endbetrag|sub-?\s?total|"
                   r"total|zu zahlen|mwst|mehrwertsteuer|ust\b|umsatzsteuer|zzgl|inkl|enthalten|enthaltene|übertrag|bezahlt|"
                   r"zahlungsart|zahlung|bar\b|ec\b|karte|gegeben|rückgeld|vielen dank|steuer|brutto|betrag)")
NEBEN = re.compile(r"(?i)^(?:art(?:ikel)?\.?-?\s?nr|sku|ean|gtin|serien|s/?n\b|lieferdatum|leistungsdatum|lieferzeit|hersteller|"
                   r"farbe|größe|zustand|garantie|rabatt|nachlass|gutschein|coupon|versand|shipping|lieferung|fracht|porto und|"
                   r"zahlungs|pfand|anzahl|menge|preis|summe|gesamt|datum|seite|page|rechnung|bestell|kunden|steuer|ust|mwst|"
                   r"liefer|kasse|bon\b|beleg|tel\b|telefon|fax|uhrzeit|filiale|markt|terminal|trace|tse|signatur)")
MENGE = re.compile(r"(?i)^\s*(\d{1,4})\s*(?:x|×|stk\.?|st\.?|stück|pcs?\.?)\s+|(?:menge|anzahl|qty|anz\.?)\s*:?\s*(\d{1,4})\b|"
                   r"\s(\d{1,4})\s*(?:x|×)\s")
DATUM = re.compile(r"\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b")
# Seit 1.19.5: technische Angaben unter einem Artikel („Material: Stahl, Abmessungen: 44 x 11 mm, Gewicht: 0,272 kg“) – kein eigener Artikel
SPEZ_WORT = re.compile(r"(?i)\b(?:material|abmessungen|maße|masse|gewicht|farbe|größe|länge|breite|höhe|tiefe|inhalt|leistung|durchmesser|ausführung|modell|typ|version|anschluss|anschlüsse|kapazität|spannung|frequenz)\s*:")


def ist_spezifikation(z):
    t = z.strip(" |")
    return bool(SPEZ_WORT.match(t)) or len(SPEZ_WORT.findall(t)) >= 2


def _betraege(z):
    aus = []
    for m in _BETRAG.finditer(z):
        t = re.sub(r"[^\d.,-]", "", m.group(0).replace(",-", ",00"))
        neg = t.startswith("-")
        t = t.lstrip("-")
        if re.search(r",\d{2}$", t):
            t = t.replace(".", "").replace(" ", "").replace(",", ".")
        else:
            t = t.replace(",", "")
        try:
            aus.append(-float(t) if neg else float(t))
        except ValueError:
            pass
    return aus


def _artikeltext(z):
    t = _BETRAG.sub(" ", z)
    t = DATUM.sub(" ", t)
    t = re.sub(r"(?i)(?<![\w,])\d+(?:[.,]\d+)?\s*%", " ", t)
    t = re.sub(r"(?i)^\s*\d{1,4}\s*(?:x|×|stk\.?|st\.?|stück|pcs?\.?)\s+", " ", t)
    t = re.sub(r"(?i)(?:menge|anzahl|qty|anz\.?|art(?:ikel)?\.?-?\s?nr\.?|sku|ean)\s*:?\s*[\w-]*", " ", t)
    t = re.sub(r"(?i)\s(\d{1,4})\s*(?:x|×)\s", " ", " " + t)
    t = re.sub(r"^\s*(?:pos\.?\s*)?\d{1,3}[.)]?\s+(?=\D)", " ", t)
    t = re.sub(r"(?<![\w-])\d{5,}(?![\w-])", " ", t)
    t = re.sub(r"(?i)(?:eur|€)\s*/\s*\w+|(?<![\d.,])\d+,\d{3}(?![\d.,])", " ", t)     # Literpreis „1,799 EUR/l“
    t = re.sub(r"(?i)\s(?:eur|euro|€|x)(?=\s|$)", " ", " " + t)
    t = re.sub(r"\s[A-D]\s*\*?$", " ", t)         # Steuerkennzeichen auf Kassenbons
    t = re.sub(r"[|]+", " ", t)
    t = " ".join(t.split()).strip(" -–:;,.*/")
    return t if re.search(r"[A-Za-zÄÖÜäöüß]{3}", t) else ""


def _menge(z):
    m = MENGE.search(z)
    if m:
        n = int(next(g for g in m.groups() if g))
        return n if 0 < n < 100 else 1     # 272 Stück DJ-Zubehör? Eher eine Artikelnummer oder ein Gewicht
    return 1


TEILDATUM = re.compile(r"(?<![\d.,])\d{1,2}\.\d{1,2}\.(?:\d{2,4})?(?![\d,])")


def _posten(z):
    z = TEILDATUM.sub(" ", z)       # „01.10.-31.10.“ ist kein Betrag
    b = [x for x in _betraege(z) if x > 0]
    if "|" in z:                    # Tabellenzeile aus einer HTML-Mail: Zellen einzeln ansehen
        zellen = [c.strip() for c in z.split("|") if c.strip()]
        ganz = [int(c) for c in zellen if re.fullmatch(r"\d{1,4}", c)]
        text = next((t for t in map(_artikeltext, zellen) if t), "")
        passt = [n for n in ganz if 1 < n < 100 and len(b) >= 2 and abs(n * min(b) - max(b)) < 0.05]   # Pos. und Menge: Menge × Preis geht auf
        menge = passt[0] if passt else ganz[0] if len(ganz) == 1 and 0 < ganz[0] < 100 else _menge(z)
        return {"name": text[:70], "menge": menge, "betraege": b}
    menge, name = _menge(z), _artikeltext(z)
    # Menge als eigene Spalte vor den Preisen: „XLR-Kabel 10 m  2  23,02  46,04“ – nur, wenn Menge × Preis aufgeht
    m = re.search(r"\s(\d{1,3})$", name)
    if m and len(b) >= 2 and menge == 1:
        n = int(m.group(1))
        if n > 0 and abs(n * min(b) - max(b)) < 0.05:
            menge, name = n, name[:m.start()].rstrip(" -–:;,")
    return {"name": name[:70], "menge": menge, "betraege": b}


def ist_tabellenkopf(z):
    """„Pos. Bezeichnung Anzahl Preis Summe“ – Spaltenüberschriften, kein Betrag."""
    kopf = z.replace("|", " ")
    return len(kopf) <= 140 and bool(NAME_SPALTE.search(kopf) and ZAHL_SPALTE.search(kopf)) and not _betraege(kopf)


def artikel(zeilen):
    """Gekaufte Artikel aus der Positionstabelle → [{name, menge, preis}] (preis: Einzelpreis, wenn erkennbar)."""
    zeilen = zeilen[:600]
    aus = []
    for i, z in enumerate(zeilen):
        if ist_tabellenkopf(z):
            aus = _tabelle(zeilen[i + 1:i + 60])
            if aus:
                break
    if not aus:
        aus = _ohne_kopf(zeilen)
    for p in aus:
        b = p.pop("betraege")
        p["preis"] = (min(b) if p["menge"] > 1 and len(b) >= 2 else max(b)) if b else None
    return aus[:20]


def _tabelle(zeilen):
    aus = []
    for z in zeilen:
        if STOPP.match(z.strip(" |")):
            break
        if NEBEN.match(z.strip(" |")) or ist_spezifikation(z):
            continue
        p = _posten(z)
        if not p["name"]:
            if aus and p["betraege"]:           # Spalten untereinander: Menge und Preise in eigenen Zeilen
                aus[-1]["betraege"] += p["betraege"]
                if re.fullmatch(r"\s*\d{1,3}\s*", z) and aus[-1]["menge"] == 1 and int(z) > 0:
                    aus[-1]["menge"] = int(z)
            elif aus and re.fullmatch(r"\s*\d{1,3}\s*", z) and not aus[-1]["betraege"] and int(z) > 0:
                aus[-1]["menge"] = int(z)
            continue
        if aus and not aus[-1]["betraege"] and not p["betraege"]:
            continue                            # z. B. Künstler unter dem Titel, Variante
        aus.append(p)
        if len(aus) > 30:
            break
    return [p for p in aus if p["betraege"]] or [p for p in aus[:5]]


def _ohne_kopf(zeilen):
    """Ohne Tabellenkopf: Zeilen mit Menge oder Text und genau einem Preis am Ende – bis zur ersten Summenzeile."""
    aus = []
    for z in zeilen:
        if STOPP.match(z):
            if aus:
                break
            continue
        if NEBEN.match(z) or ist_spezifikation(z) or DATUM.search(z) or KUNDE.match(z) or BANK.search(z) or FUSS.search(z) or PLZ.search(z):
            continue
        b = _betraege(z)
        if not b or len(b) > 3:
            continue
        mit_menge = bool(MENGE.search(z))
        am_ende = bool(re.search(r"(?:\d,\d{2}|\d\.\d{2}|,-)\s*(?:€|EUR|Euro)?\s*[A-D12]?\s*\*?$", z))
        if not (mit_menge or am_ende):
            continue
        p = _posten(z)
        if p["name"] and len(p["name"]) >= 3 and p["betraege"]:
            aus.append(p)
        if len(aus) > 30:
            break
    return aus


def beschreibung(posten, laenge=110):
    """[{name, menge}] → „2 × XLR-Kabel 10 m, Mikrofonstativ u. a.“"""
    namen, gesehen = [], set()
    for p in posten:
        k = p["name"].casefold()
        if k in gesehen:
            continue
        gesehen.add(k)
        namen.append((f"{p['menge']} × " if p.get("menge", 1) > 1 else "") + p["name"])
    if not namen:
        return None
    text, n = namen[0], 1
    while n < len(namen) and n < 3 and len(text) + 2 + len(namen[n]) <= laenge:
        text += ", " + namen[n]
        n += 1
    if len(text) > laenge:
        text = text[:laenge - 1].rstrip() + "…"
    return text + (" u. a." if n < len(namen) else "")


NICHTSSAGEND = re.compile(r"(?i)^(?:(?:ihre?|deine?|your|zusammenfassung ihrer|bestätigung ihrer)\s+)?(?:[\w.-]+\s+)?"
                          r"(?:bestellung|bestellbestätigung|auftragsbestätigung|rechnung|order|invoice|receipt|quittung|beleg|"
                          r"einkauf|kauf|zahlung|payment|kaufbeleg|versandbestätigung|lieferung)\b|^(?:scan|img|dokument|document|"
                          r"rechnung|invoice)[\s_-]*[\d_-]*$|^re:|^fwd?:|^wg:|^aw:")


def nichtssagend(text):
    """Betreff oder Titel ohne Inhalt („Ihre Bestellung 302-…“, „Deine Rechnung von …“, „Scan_2026_03“)."""
    t = (text or "").strip()
    return not t or bool(NICHTSSAGEND.search(t))


# ---------- Kategorie ----------

# Lieferanten, die klar einer Kategorie angehören (Teil des Namens oder der Domain, klein geschrieben)
LIEFERANT_KATEGORIE = {
    "telefon": ("telekom", "vodafone", "telefonica", "o2", "1&1", "1und1", "congstar", "freenet", "mobilcom", "klarmobil",
                "drillisch", "aldi talk", "lidl connect", "fraenk", "sipgate", "netcologne", "m-net", "ewe tel", "pyur", "ionos",
                "strato", "all-inkl", "hetzner", "netcup", "host europe", "united-domains", "united domains", "inwx", "easyname"),
    "musik": ("beatport", "beatsource", "traxsource", "juno", "bandcamp", "qobuz", "7digital", "itunes", "digital dj pool",
              "bpm supreme", "zipdj", "djcity", "dj city", "club killers", "heavy hits", "late night record pool", "franchise record",
              "mixed in key", "algoriddim", "serato", "rekordbox", "gema", "gvl", "hhv", "decks.de", "deejay.de", "recordsale",
              "soundcloud", "tidal", "musicbrainz", "dj tools"),
    "versicherung": ("versicherung", "allianz", "huk", "axa", "ergo", "generali", "signal iduna", "hiscox", "haftpflicht", "gothaer",
                     "provinzial", "devk", "lvm", "debeka", "barmenia", "zurich", "württembergische", "baloise", "die bayerische",
                     "berufsgenossenschaft", "ihk", "handwerkskammer", "berufsverband", "bvd", "künstlersozialkasse"),
    "reise": ("deutsche bahn", "db fernverkehr", "db vertrieb", "bahn.de", "hotel", "booking.com", "parkhaus", "apcoa", "contipark",
              "q-park", "easypark", "parkster", "paybyphone", "park and joy", "asfinag", "flixbus", "airbnb", "hrs", "lufthansa",
              "eurowings", "ryanair", "easyjet", "free now", "taxi", "motel one", "ibis", "b&b hotels", "a&o", "pension",
              "gasthof", "parken"),
    "werbung": ("flyeralarm", "saxoprint", "vistaprint", "wir-machen-druck", "wirmachendruck", "online-druck", "onlineprinters",
                "druckerei", "print24", "diedruckerei", "meta platforms", "facebook", "weddyplace", "hochzeits-location", "eventpeppers",
                "dj-buchen", "djbuchen", "fiverr"),
    "buero": ("deutsche post", "post ag", "staples", "otto office", "viking", "lexoffice", "lexware", "sevdesk", "fastbill",
              "microsoft", "adobe", "dropbox", "zoom", "tonerdumping"),
    "fortbildung": ("akademie", "academy", "seminar", "schulung", "udemy", "skillshare", "masterclass", "dj school", "djschool",
                    "dj-schule", "workshop"),
    "miete": ("verleih", "vermietung", "rental", "mietservice"),
    "technik": ("thomann", "music store", "musicstore", "musik produktiv", "just music", "justmusic", "session", "conrad", "reichelt",
                "pollin", "media markt", "mediamarkt", "saturn", "cyberport", "alternate", "notebooksbilliger", "mindfactory",
                "huss licht", "lightmaxx", "kirstein", "bax-shop", "bax music", "kabelwerk", "kabelscheune", "steinigke",
                "audio-pro", "jbl", "pioneer dj", "alphatheta", "denon dj", "native instruments", "allen & heath", "behringer",
                "the t.box", "lichtfuchs", "session music"),
}
# Verkaufen alles – hier zählt, was gekauft wurde, nicht der zuletzt gewählte Lieferant
MARKTPLATZ = ("amazon", "ebay", "otto", "kaufland", "temu", "aliexpress", "galaxus", "idealo", "real.de", "check24")
TANKSTELLE = re.compile(r"(?i)\b(?:aral|shell|esso|jet|totalenergies|total|avia|omv|agip|eni|hem|star|orlen|westfalen|tankstelle|"
                        r"tankcenter|q1|bft)\b")
KRAFTSTOFF = re.compile(r"(?i)\b(?:super(?:\s?e\s?(?:5|10))?|diesel|benzin|kraftstoff|adblue|e10|e5|ultimate|v-power|liter|ltr)\b")

# Wörter in den Artikeln. Lange Stämme dürfen mitten im Wort stehen („Mikrofonkabel“), kurze nur als ganzes Wort.
ARTIKEL_KATEGORIE = {
    "technik": ("kabel", "mikrofon", "lautsprecher", "subwoofer", "controller", "mischpult", "kopfhörer", "headphone", "stativ",
                "ständer", "flightcase", "netzteil", "adapter", "verlängerung", "steckdose", "nebelmaschine", "nebelfluid", "hazer",
                "scheinwerfer", "moving head", "leuchtmittel", "traverse", "stroboskop", "festplatte", "speicherkarte",
                "usb-stick", "notebook", "laptop", "interface", "plattenspieler", "tonabnehmer", "gaffa", "panzertape",
                "kabelbinder", "batterie", "akku", "funkstrecke", "taschenlampe", "ladegerät", "lichteffekt", "lichtsteuer",
                "verstärker", "endstufe", "monitor", "boxen", "mixer", "speaker", "cable", "microphone", "case", "bag",
                "tasche", "rucksack", "trolley", "schutzhülle", "decksaver", "spotlight", "uplight", "ladekabel"),
    "technik_kurz": ("xlr", "dmx", "led", "par", "box", "ssd", "usb", "hdmi", "sd", "stand", "klinke", "cinch", "speakon", "powercon"),
    "musik": ("schallplatte", "vinyl", "remix", "album", "track", "song", "mp3", "aiff", "flac", "wav", "musikpool", "record pool",
              "lizenz", "license", "software", "plugin", "abo musik", "edit"),
    "werbung": ("flyer", "visitenkarte", "plakat", "poster", "banner", "roll-up", "rollup", "aufkleber", "sticker", "anzeige",
                "werbung", "inserat", "website", "homepage", "folder", "broschüre", "anzeigen", "eintrag premium", "premium-eintrag"),
    "buero": ("druckerpapier", "kopierpapier", "druckerpatrone", "toner", "aktenordner", "ordner", "porto", "briefmarke",
              "kontoführung", "kontofuehrung", "kuvert", "briefumschlag", "kugelschreiber", "drucker", "büro", "papier",
              "einschreiben", "paketmarke", "kontogebühr"),
    "telefon": ("mobilfunk", "handyvertrag", "tarif", "dsl", "internet", "glasfaser", "domain", "hosting", "webspace", "postfach",
                "festnetz", "datenvolumen", "sim-karte", "simkarte"),
    "reise": ("parken", "parkticket", "parkgebühr", "parkschein", "parkhaus", "maut", "übernachtung", "hotel", "fahrkarte",
              "bahnticket", "zimmer", "fahrschein", "bahncard", "taxifahrt", "flug", "vignette"),
    "versicherung": ("versicherung", "haftpflicht", "mitgliedsbeitrag", "jahresbeitrag", "police", "beitrag"),
    "fortbildung": ("seminar", "workshop", "kurs", "schulung", "fortbildung", "coaching", "masterclass", "webinar", "lehrgang"),
    "miete": ("miete", "mietgebühr", "leihgebühr", "mietgerät", "vermietung"),
}
GWG_NETTO = 800.0       # Grenze für geringwertige Wirtschaftsgüter (immer netto)

TANK_HINWEIS = ("Tankbeleg – mit dem Privatauto zählt für Fahrten zu Auftritten die Kilometerpauschale (Fahrten), "
                "Tankquittungen kommen dann nicht zusätzlich in die Ausgaben.")


def _kommt_vor(text, woerter, ganz=False, kurz=4):
    """Erstes Wort aus woerter im Text – ab kurz+1 Zeichen auch mitten im Wort, sonst nur als ganzes Wort."""
    for w in woerter:
        if ganz or len(w) <= kurz:
            if re.search(rf"(?<![a-zäöüß0-9]){re.escape(w)}(?![a-zäöüß0-9])", text):
                return w
        elif w in text:
            return w
    return None


def kategorie(lieferant=None, posten=(), mail_domain=None, ust_satz=None, fahrzeug="privat", text=""):
    """Vorschlag → (kategorie | None, hinweis | None). Der Lieferant zählt vor den Artikeln, außer bei Marktplätzen.
    text: Anfang des Belegs – nur für Tankbelege (dort stehen Liter und Sorte selten in einer Artikelzeile)."""
    name = f" {(lieferant or '').casefold()} {(mail_domain or '').casefold()} "
    namen = " ".join(p["name"] for p in posten).casefold()
    kopf = (text or "")[:3000]
    if TANKSTELLE.search(f"{name} {namen} {kopf[:300]}") and KRAFTSTOFF.search(f"{namen} {kopf}"):
        if fahrzeug == "betrieb":
            return "fahrzeug", None
        return None, TANK_HINWEIS
    marktplatz = any(m in name for m in MARKTPLATZ)
    vom_lieferant = None
    if not marktplatz:
        for k, woerter in LIEFERANT_KATEGORIE.items():
            if _kommt_vor(name, woerter, kurz=5):
                vom_lieferant = k
                break
    zaehler = {}
    for p in posten:
        t = p["name"].casefold()
        for k, woerter in ARTIKEL_KATEGORIE.items():
            if _kommt_vor(t, woerter, ganz=k == "technik_kurz"):
                k = "technik" if k == "technik_kurz" else k
                zaehler[k] = zaehler.get(k, 0) + 1
                break
    vom_artikel = None
    if zaehler:
        oben = sorted(zaehler.items(), key=lambda x: -x[1])
        if len(oben) == 1 or oben[0][1] > oben[1][1]:
            vom_artikel = oben[0][0]
    k = vom_lieferant or vom_artikel
    if k in ("technik", None) and (vom_artikel == "technik" or vom_lieferant == "technik") and _ueber_gwg(posten, ust_satz):
        return "anschaffung", None
    return k, None


def _ueber_gwg(posten, ust_satz):
    """Ein einzelnes Teil über 800 € netto? Einzelpreise auf Belegen an Privatkunden sind brutto."""
    satz = ust_satz if ust_satz is not None else 19.0
    return any(p.get("preis") and p["preis"] / (1 + satz / 100) > GWG_NETTO + 0.005 for p in posten)

