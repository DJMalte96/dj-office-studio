"""Seit 1.27.3: Steuerbescheid von Hand erfassen (Datumsfelder TT.MM.JJJJ) und aus den Unterlagen – Datei wird erkannt,
die Zahlen vorgelesen, das Dokument steht neben den Feldern, gespeichert wird ohne zweite Kopie. Erfundene Daten."""
import os
import tempfile

SZENARIO = "basis"
H = {"X-DJOS": "1"}


def _bescheid_pdf(jahr):
    from fpdf import FPDF
    p = FPDF()
    p.add_page()
    p.set_font("Helvetica", size=10)
    for zeile in (f"Finanzamt Musterstadt                         Datum 24.05.{jahr + 1}",
                  f"Bescheid für {jahr} über Einkommensteuer, Solidaritätszuschlag und Kirchensteuer",
                  "Einkünfte aus Gewerbebetrieb  7.100",
                  "Festgesetzt werden       1.912       0,00       152,96",
                  f"Nachzahlung  245,40 EUR   Bitte zahlen Sie spätestens bis 29.06.{jahr + 1}",
                  "Vierteljahresbeträge  400  0,00  32"):
        p.cell(0, 6, zeile, new_x="LMARGIN", new_y="NEXT")
    pfad = os.path.join(tempfile.mkdtemp(), "scan_0815.pdf")
    p.output(pfad)
    return pfad


def lauf(pg, URL, ok, ENGINE, B, DATEIEN):
    pg.goto(URL); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    J = pg.evaluate("new Date().getFullYear()")
    bescheide = lambda: pg.request.get(URL + "api/steuerbescheide").json()["liste"]
    unterlagen = lambda: pg.request.get(URL + "api/unterlagen").json()["unterlagen"]

    # ---------- von Hand, Datum getippt ----------
    pg.evaluate("showTab('finanzen')"); pg.wait_for_timeout(1500)
    pg.click("#bescheid-neu"); pg.wait_for_timeout(300)
    f = "#bescheid-form "
    ok("Dialog ohne Dokument", pg.locator("#bescheid-dialog").is_visible() and pg.locator("#bescheid-doku").is_hidden())
    pg.fill(f + "[name=jahr]", str(J - 2))
    pg.fill(f + "[name=datum]", f"12.05.{J - 1}")
    pg.fill(f + "[name=est]", "1.234,00")
    pg.click(f + "button[type=submit]"); pg.wait_for_timeout(1500)
    b = bescheide()
    ok(f"von Hand gespeichert: {[(x['jahr'], x['datum']) for x in b]}", pg.locator("#bescheid-dialog").is_hidden()
       and [(x["jahr"], x["datum"], x["est"]) for x in b] == [(J - 2, f"{J - 1}-05-12", 1234)])

    # ---------- aus den Unterlagen ----------
    pg.evaluate("showTab('unterlagen')"); pg.wait_for_timeout(1500)
    pg.click("#ul-neu"); pg.wait_for_timeout(300)
    pg.set_input_files("#ul-datei", _bescheid_pdf(J - 1))
    pg.fill("#ul-name", "Post vom Finanzamt")
    pg.click("#ul-speichern"); pg.wait_for_timeout(3500)
    ok("erkannt: Bescheid-Dialog offen", pg.locator("#bescheid-dialog").is_visible())
    ok("Dokument links (PDF)", pg.locator("#bescheid-doku iframe").count() == 1
       and "api/unterlagen/" in (pg.locator("#bescheid-doku iframe").get_attribute("src") or "")
       and pg.locator("#bescheid-dialog").evaluate("d => d.classList.contains('mit-doku')"))
    ok("Datei nicht noch einmal wählbar", pg.locator(".bescheid-datei").is_hidden() and "Post vom Finanzamt" in pg.inner_text("#bescheid-aus-ul"))
    ok(f"Zahlen vorgelesen: {pg.inner_text('#bescheid-lese-stand')[:60]!r}", "übernommen" in pg.inner_text("#bescheid-lese-stand")
       and pg.input_value(f + "[name=est]") == "1.912,00" and pg.input_value(f + "[name=jahr]") == str(J - 1))
    pg.click(f + "button[type=submit]"); pg.wait_for_timeout(2000)
    b = bescheide()
    neu = [x for x in b if x["jahr"] == J - 1]
    u = unterlagen()
    ok(f"gespeichert und verknüpft: {[(x['jahr'], x['datum'], x['unterlage_id']) for x in b]}",
       len(neu) == 1 and neu[0]["datum"] == f"{J}-05-24" and neu[0]["unterlage_id"] == u[0]["id"])
    ok(f"keine zweite Datei: {len(u)}", len(u) == 1 and u[0]["bescheid_id"] == neu[0]["id"])
    pg.wait_for_timeout(800)
    ok("Unterlage zeigt „Steuerbescheid erfasst“", pg.locator(f"#ul-ablage [data-ul='{u[0]['id']}'] [data-ul-act=bescheid-zeigen]").count() == 1)

    # ---------- Bearbeiten zeigt das Dokument ----------
    pg.evaluate("showTab('finanzen')"); pg.wait_for_timeout(1500)
    pg.locator(f"#bescheid-liste tr[data-id='{neu[0]['id']}'] [data-bd=bearbeiten]").click(); pg.wait_for_timeout(500)
    ok("Bearbeiten: Dokument daneben", pg.locator("#bescheid-doku iframe").count() == 1)
    pg.click("#bescheid-form [data-bd=zu]")
