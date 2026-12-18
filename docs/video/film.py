"""Werkzeug für die Tutorial-Aufnahme (seit 1.30): Untertitel, Kapitelkarten, Mauszeiger, Hervorhebung, PDF-Bilder.

Das Schnelleinstieg-Video (aufnahme.py) bringt seine eigene, ältere Fassung mit und bleibt unverändert.
"""
import base64
import hashlib
import re
import time
import urllib.request
import wave
from pathlib import Path

W, H = 1280, 800

OVERLAY = """
(() => {
  const st = document.createElement('style');
  st.textContent = `
  #vid-cap { position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%); z-index: 2147483647; max-width: 1040px; width: max-content;
    background: rgba(17,17,17,.93); color: #fff; font: 600 21px/1.35 Inter, system-ui, sans-serif; padding: 13px 24px;
    border-radius: 14px; box-shadow: 0 8px 30px rgba(0,0,0,.35); text-align: center; transition: opacity .35s; pointer-events: none; }
  #vid-cap small { display: block; font-weight: 500; font-size: 16px; color: #b9f5cf; margin-top: 4px; }
  #vid-cap.weg { opacity: 0; }
  #vid-kap { position: fixed; top: 14px; right: 16px; z-index: 2147483647; background: rgba(17,17,17,.82); color: #b9f5cf;
    font: 600 13px/1 Inter, system-ui, sans-serif; padding: 8px 12px; border-radius: 999px; pointer-events: none; letter-spacing: .02em; }
  #vid-kap:empty { display: none; }
  #vid-titel { position: fixed; inset: 0; z-index: 2147483646; background: #0d0f0e; color: #fff; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 14px; font-family: Inter, system-ui, sans-serif; transition: opacity .5s; pointer-events: none; }
  #vid-titel h1 { font-size: 54px; margin: 0; letter-spacing: -.02em; } #vid-titel h1 span { color: #3ddc84; }
  #vid-titel .nr { font-size: 18px; color: #3ddc84; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
  #vid-titel p { font-size: 23px; color: #cfd8d3; margin: 0; max-width: 900px; text-align: center; line-height: 1.4; } #vid-titel.weg { opacity: 0; }
  #vid-titel ol { columns: 2; column-gap: 64px; font-size: 19px; color: #e6ece9; margin: 10px 0 0; padding-left: 28px; line-height: 1.75; }
  #vid-titel ol li::marker { color: #3ddc84; font-weight: 700; }
  #vid-maus { position: fixed; z-index: 2147483647; width: 22px; height: 22px; margin: -11px 0 0 -11px; border-radius: 50%;
    background: rgba(61,220,132,.35); border: 2px solid #1f9d58; pointer-events: none; transition: transform .12s; left: -50px; top: -50px; }
  #vid-maus.klick { transform: scale(.65); background: rgba(61,220,132,.75); }
  #vid-rahmen { position: fixed; z-index: 2147483644; border: 3px solid #3ddc84; border-radius: 16px; pointer-events: none;
    box-shadow: 0 0 0 4000px rgba(13,15,14,.28), 0 0 24px rgba(61,220,132,.55); transition: all .45s ease; opacity: 0; }
  #vid-rahmen.an { opacity: 1; }
  #vid-bild { position: fixed; inset: 0; z-index: 2147483645; background: rgba(13,15,14,.9); display: flex; align-items: center; justify-content: center;
    gap: 40px; transition: opacity .4s; pointer-events: none; } #vid-bild img { max-height: 90vh; max-width: 46vw; box-shadow: 0 10px 50px rgba(0,0,0,.6); border-radius: 8px; }
  #vid-bild img:only-child { max-width: 92vw; }
  #vid-bild.weg { opacity: 0; }`;
  const setup = () => {
    if (document.getElementById('vid-maus')) return;
    document.head.append(st);
    const m = document.createElement('div'); m.id = 'vid-maus'; document.body.append(m);
    const k = document.createElement('div'); k.id = 'vid-kap'; try { k.textContent = sessionStorage.vidKap || ''; } catch (e) { /* about:blank */ } document.body.append(k);
    addEventListener('mousemove', e => { m.style.left = e.clientX + 'px'; m.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => m.classList.add('klick'), true);
    addEventListener('mouseup', () => setTimeout(() => m.classList.remove('klick'), 120), true);
  };
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', setup) : setup();
})();
"""


# ---------- Sprecher (seit 1.30): Piper, läuft lokal – kein Text verlässt den Rechner ----------

AUSSPRACHE = [   # Schreibweisen, die die Stimme richtig ausspricht (mit Spracherkennung gegengeprüft)
    (r"z\. ?B\.", "zum Beispiel"), (r"d\. ?h\.", "das heißt"), (r"u\. ?a\.", "unter anderem"), (r"ca\.", "circa"),
    (r"WhatsApp", "Wotts-Äpp"), (r"Home Assistant", "Hohm Assistent"), (r"Home-Assistant", "Hohm-Assistent"), (r"Paperless", "Pejperless"),
    (r"E-Rechnung", "elektronische Rechnung"), (r" ?\(ZUGFeRD\)", ""), (r" ?\(GoBD\)", ""), (r"EÜR", "Einnahmen-Überschuss-Rechnung"),
    (r"DATEV", "Daatef"), (r"ZUGFeRD", "Zugferd"), (r"GoBD", "Ge-Oh-Be-Deh"), (r"\bZIP\b", "Zipp-Datei"), (r"/", " oder "),
    (r"§ ?7g", "Paragraf sieben g"), (r"§ ?19", "Paragraf neunzehn"), (r"\b0,(\d\d) ?€", r"\1 Cent"), (r"(\d+),00 ?€", r"\1 Euro"), (r"(\d+),(\d\d) ?€", r"\1 Euro \2"), (r"(\d) ?€", r"\1 Euro"), (r"€", "Euro"),
    (r"(\d) ?%", r"\1 Prozent"), (r"\bkm\b", "Kilometer"), (r"\bStd\.", "Stunden"), (r"\bNr\.", "Nummer"),
    (r"ⓘ", "i"), (r"⚙", ""), (r" ?→ ?", ", "), (r"[↗⇩⇪＋✓✕]", " "), (r" – ", ", "), (r"…", "."), (r"„|“|\"", ""), (r"<[^>]+>", ""), (r"\s+", " "),
]


def sprechtext(text):
    for alt, neu in AUSSPRACHE:
        text = re.sub(alt, neu, text)
    return text.strip()


class Stimme:
    """Text → int16-Samples (22050 Hz). Merkt sich jeden Satz in `cache` – ein Probelauf füllt ihn, die Aufnahme stockt dann nicht."""
    def __init__(self, modell, cache):
        try:
            from piper_tts import PiperVoice
        except ImportError:
            from piper import PiperVoice
        self.voice = PiperVoice.load(str(modell))
        self.rate = self.voice.config.sample_rate
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)

    def __call__(self, text):
        import numpy as np
        datei = self.cache / (hashlib.sha1(text.encode()).hexdigest()[:16] + ".raw")
        if not datei.exists():
            datei.write_bytes(b"".join(c.audio_int16_bytes for c in self.voice.synthesize(text)))
        return np.frombuffer(datei.read_bytes(), dtype=np.int16)


def tonspur(stuecke, rate, laenge_s, ziel):
    """Sätze an ihren Startzeiten zu einer WAV-Datei zusammenlegen."""
    import numpy as np
    spur = np.zeros(int((laenge_s + 2) * rate), dtype=np.int32)
    for sek, a in stuecke:
        i = int(sek * rate)
        spur[i:i + len(a)] += a[:max(0, len(spur) - i)]
    spur = np.clip(spur, -32768, 32767).astype(np.int16)
    with wave.open(str(ziel), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(spur.tobytes())
    return ziel


class Film:
    def __init__(self, pg, hier, start=None, stimme=None):
        self.pg = pg
        self.hier = Path(hier)
        self.start = start or time.monotonic()
        self.kapitel_liste = []          # (Sekunde, Titel) – für die Kapitel auf der Webseite
        self.stimme = stimme
        self.probe = False               # Probelauf: Sätze nur erzeugen (füllt den Cache), nicht auf sie warten
        self.ton = []                    # (Sekunde, Samples) – wird am Ende zur Tonspur
        self.sprech_ende = 0.0

    # ---------- Stimme ----------
    def sprich(self, text):
        """Satz sprechen: erst den vorigen ausreden lassen, dann starten. Gibt das Ende (Sekunde) zurück."""
        if not self.stimme or not text:
            return self.jetzt()
        a = self.stimme(sprechtext(text))
        if self.probe:
            return self.jetzt()
        self.ausreden()
        self.ton.append((self.jetzt(), a))
        self.sprech_ende = self.jetzt() + len(a) / self.stimme.rate + 0.45
        return self.sprech_ende

    def ausreden(self):
        rest = self.sprech_ende - self.jetzt()
        if rest > 0:
            self.pg.wait_for_timeout(int(rest * 1000))

    def halte(self, dauer, seit):
        """Mindestens `dauer` Sekunden seit `seit` – und bis der Satz zu Ende gesprochen ist."""
        rest = max(seit + dauer, self.sprech_ende if self.stimme else 0) - self.jetzt()
        if rest > 0:
            self.pg.wait_for_timeout(int(rest * 1000))

    # ---------- Zeit ----------
    def warte(self, s):
        self.pg.wait_for_timeout(int(s * 1000))

    def jetzt(self):
        return time.monotonic() - self.start

    # ---------- Einblendungen ----------
    def text(self, titel, unter="", dauer=None, sprich=None):
        """Untertitel zeigen und vorlesen (sprich=… ersetzt den gesprochenen Text). dauer=None → weiter, während er spricht."""
        if sprich is not False:
            self.sprich(sprich or (titel.rstrip(".!?:") + ". " + unter if unter else titel))
        seit = self.jetzt()
        self.pg.evaluate("""([t, u]) => { let c = document.getElementById('vid-cap');
          if (!c) { c = document.createElement('div'); c.id = 'vid-cap'; }
          const o = [...document.querySelectorAll('dialog[open]')].pop() || document.body; o.append(c);
          c.innerHTML = t + (u ? '<small>' + u + '</small>' : ''); c.classList.remove('weg'); }""", [titel, unter])
        if dauer:
            self.halte(dauer, seit)

    def text_weg(self):
        self.pg.evaluate("document.getElementById('vid-cap')?.classList.add('weg')")

    def titel(self, gross, klein="", dauer=3.5, nr="", liste=None, sprich=None):
        if sprich:
            self.sprich(sprich)
        seit = self.jetzt()
        html = (f'<div class="nr">{nr}</div>' if nr else "") + f"<h1>{gross}</h1>" + (f"<p>{klein}</p>" if klein else "")
        if liste:
            html += "<ol>" + "".join(f"<li>{x}</li>" for x in liste) + "</ol>"
        self.pg.evaluate("""h => { let t = document.getElementById('vid-titel'); if (!t) { t = document.createElement('div'); t.id = 'vid-titel'; }
          ([...document.querySelectorAll('dialog[open]')].pop() || document.body).append(t); t.innerHTML = h; t.classList.remove('weg');
          document.getElementById('vid-cap')?.classList.add('weg'); }""", html)
        self.halte(dauer, seit)
        self.pg.evaluate("document.getElementById('vid-titel').classList.add('weg')")
        self.warte(0.6)

    def kapitel(self, nr, name, worum, dauer=3.2):
        self.ausreden()
        self.kapitel_liste.append((round(self.jetzt(), 1), name))
        self.pg.evaluate("""k => { sessionStorage.vidKap = k; const e = document.getElementById('vid-kap'); if (e) e.textContent = k; }""",
                         f"{nr} · {name}")
        self.rahmen_weg()
        self.titel(name, worum, dauer, nr=f"Kapitel {nr}", sprich=f"Kapitel {nr}: {name.replace('&', 'und')}. {worum}")

    def bild(self, pngs, dauer):
        if isinstance(pngs, (str, Path)):
            pngs = [pngs]
        quellen = ["data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode() for p in pngs]
        self.pg.evaluate("""qs => { let t = document.getElementById('vid-bild'); if (!t) { t = document.createElement('div'); t.id = 'vid-bild'; }
          ([...document.querySelectorAll('dialog[open]')].pop() || document.body).append(t);
          t.innerHTML = qs.map(q => '<img src=\"' + q + '\">').join(''); t.classList.remove('weg');
          const c = document.getElementById('vid-cap'); if (c) t.after(c); }""", quellen)
        self.halte(dauer, self.jetzt())
        self.pg.evaluate("document.getElementById('vid-bild').classList.add('weg')")
        self.warte(0.5)

    # ---------- Hervorhebung ----------
    def zeige(self, sel, titel=None, unter="", dauer=3.5, block="center"):
        """Element ruhig in den Blick scrollen, grün umrahmen und erklären (Text zuerst, damit er nie hinterherhinkt)."""
        self.rahmen_weg()
        if titel:
            self.text(titel, unter)
        loc = self.pg.locator(sel).first
        loc.evaluate(f"e => e.scrollIntoView({{behavior: 'smooth', block: '{block}'}})")
        # warten, bis das Scrollen fertig ist – sonst sitzt der Rahmen daneben
        self.pg.wait_for_function("""el => { const y = Math.round(el.getBoundingClientRect().top);
          if (el._vidY === y) { el._vidN = (el._vidN || 0) + 1; } else { el._vidY = y; el._vidN = 0; } return el._vidN >= 4; }""",
                                  arg=loc.element_handle(), polling=60, timeout=5000)
        self.pg.evaluate("""el => { let r = document.getElementById('vid-rahmen'); if (!r) { r = document.createElement('div'); r.id = 'vid-rahmen'; }
          ([...document.querySelectorAll('dialog[open]')].pop() || document.body).append(r);
          const b = el.getBoundingClientRect(), p = 8;
          const top = Math.max(6, b.top - p), bottom = Math.min(innerHeight - 6, b.bottom + p);
          Object.assign(r.style, { left: (b.left - p) + 'px', top: top + 'px', width: (b.width + 2 * p) + 'px', height: (bottom - top) + 'px' });
          requestAnimationFrame(() => r.classList.add('an')); }""", loc.element_handle())
        self.halte(dauer, self.jetzt())

    def rahmen_weg(self):
        self.pg.evaluate("document.getElementById('vid-rahmen')?.classList.remove('an')")

    # ---------- Maus ----------
    def hin(self, sel, schritte=22):
        loc = self.pg.locator(sel).first
        try:
            loc.scroll_into_view_if_needed(timeout=6000)
        except Exception:
            self.pg.screenshot(path=str(self.hier / "fehler.png"))
            raise
        bb = loc.bounding_box()
        x, y = bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
        self.pg.mouse.move(x, y, steps=schritte)
        return loc

    def klick(self, sel, nach=0.6):
        self.rahmen_weg()
        self.hin(sel)
        self.warte(0.25)
        self.pg.mouse.down(); self.pg.mouse.up()
        self.warte(nach)

    def tippe(self, sel, text, nach=0.3, tempo=45):
        self.klick(sel, 0.15)
        self.pg.locator(sel).first.fill("")
        self.pg.locator(sel).first.press_sequentially(text, delay=tempo)
        self.warte(nach)

    def setze(self, sel, wert, nach=0.4):
        self.klick(sel, 0.2)
        loc = self.pg.locator(sel).first
        loc.fill(wert); loc.dispatch_event("input"); loc.dispatch_event("change")
        self.warte(nach)

    def waehle(self, sel, label, nach=0.5):
        self.hin(sel)
        self.pg.locator(sel).first.select_option(label=label)
        self.warte(nach)

    def zeichne(self, sel, punkte, nach=0.4):
        """Unterschrift mit dem „Finger“: Linienzug in Anteilen (0..1) der Zeichenfläche."""
        bb = self.pg.locator(sel).first.bounding_box()
        pt = [(bb["x"] + x * bb["width"], bb["y"] + y * bb["height"]) for x, y in punkte]
        self.pg.mouse.move(*pt[0], steps=10)
        self.pg.mouse.down()
        for p in pt[1:]:
            self.pg.mouse.move(*p, steps=6)
        self.pg.mouse.up()
        self.warte(nach)

    def tab(self, name, nach=1.2):
        """Seite über das Menü öffnen (mit Mausweg, wenn der Menüpunkt sichtbar ist)."""
        self.rahmen_weg()
        knopf = self.pg.locator(f"nav [data-tab={name}]").first
        if knopf.count() and knopf.is_visible():
            self.klick(f"nav [data-tab={name}]", nach)
        else:
            self.pg.evaluate(f"showTab('{name}')")
            self.warte(nach)
        self.pg.evaluate("scrollTo({top: 0})")

    def nach_oben(self, nach=0.6):
        self.rahmen_weg()
        self.pg.evaluate("scrollTo({top: 0, behavior: 'smooth'})")
        self.warte(nach)

    def schliesse_dialoge(self):
        self.rahmen_weg()
        self.pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
        self.warte(0.4)


def pdf_bild(port, pfad_api, ziel, seite=0, methode="GET", daten=None):
    import json
    import pypdfium2 as pdfium
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/{pfad_api}", method=methode, headers={"X-DJOS": "1", "Content-Type": "application/json"},
                                 data=json.dumps(daten).encode() if daten is not None else None)
    doc = pdfium.PdfDocument(urllib.request.urlopen(req).read())
    doc[seite].render(scale=1.6).to_pil().save(ziel)
    return ziel
