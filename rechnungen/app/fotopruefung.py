"""Seit 1.26: Belegfoto-Prüfung – beim Hochladen sagen, wenn ein Foto unscharf, zu dunkel oder zu klein ist.

Belege müssen lesbar aufbewahrt werden (GoBD). Ein verwackeltes Foto fällt oft erst Monate später auf, wenn der Zettel
längst weg ist. Darum gleich beim Hochladen ein Hinweis – das Foto wird trotzdem gespeichert.

Gemessen wird am verkleinerten Graustufenbild (lange Seite 1000 Pixel):
- Schärfe: wie viel Kantenschärfe beim Weichzeichnen verloren geht (Crete u. a. 2007) – leere Flächen zählen nicht
- Helligkeit: Mittelwert (zu dunkel) bzw. fast alles weiß ohne Kontrast (überbelichtet)
- Größe: Pixel des Originals
"""
GRENZE_SCHAERFE = 0.45    # Schärfemaß (1 − Unschärfe) darunter: unscharf
GRENZE_DUNKEL = 70        # mittlere Helligkeit (0–255) darunter: zu dunkel
GRENZE_HELL = 245         # darüber und kaum Kontrast: überbelichtet
MIN_LANG, MIN_KURZ = 1000, 600
MESSEN = 1000


def messen(pfad):
    """→ {breite, hoehe, schaerfe, helligkeit, kontrast} oder None, wenn es kein lesbares Bild ist."""
    import numpy as np
    from PIL import ImageOps

    import grenzen
    try:
        with grenzen.bild_oeffnen(pfad) as roh:
            breite, hoehe = roh.size
            roh.draft("L", (MESSEN, MESSEN))
            bild = ImageOps.exif_transpose(roh)
            if bild.mode in ("RGBA", "LA", "P"):
                bild = bild.convert("RGBA")
                from PIL import Image
                weiss = Image.new("RGBA", bild.size, "white")
                weiss.alpha_composite(bild)
                bild = weiss
            bild = bild.convert("L")
            bild.thumbnail((MESSEN, MESSEN))
    except Exception:
        return None
    g = np.asarray(bild, dtype=np.float32)
    kontrast = float(np.percentile(g, 99.5) - np.percentile(g, 0.5)) if g.size else 0.0
    schaerfe = _unschaerfe(g) if min(g.shape) >= 12 else 1.0
    return {"breite": breite, "hoehe": hoehe, "schaerfe": round(1 - schaerfe, 3), "helligkeit": round(float(g.mean()), 1),
            "kontrast": round(kontrast, 1)}


def _unschaerfe(g):
    """Unschärfe-Maß nach Crete u. a. (2007): wie viel Kantenschärfe bleibt übrig, wenn man das Bild weichzeichnet?
    0 = scharf, 1 = ganz unscharf. Flächen ohne Inhalt zählen nicht mit."""
    import numpy as np
    k = 9
    werte = []
    for achse in (0, 1):
        kum = np.cumsum(np.pad(g, [(k // 2, k // 2) if a == achse else (0, 0) for a in (0, 1)], mode="edge"), axis=achse)
        kum = np.concatenate([np.zeros_like(np.take(kum, [0], axis=achse)), kum], axis=achse)
        weich = (np.take(kum, range(k, kum.shape[achse]), axis=achse) - np.take(kum, range(0, kum.shape[achse] - k), axis=achse)) / k
        d_f = np.abs(np.diff(g, axis=achse))
        d_b = np.abs(np.diff(weich, axis=achse))
        s_f = float(d_f.sum())
        if s_f <= 0:
            werte.append(1.0)
            continue
        werte.append((s_f - float(np.maximum(0, d_f - d_b).sum())) / s_f)
    return max(werte)


def probleme(m):
    """Messwerte → [{art, text}] (leer: alles gut)."""
    if not m:
        return []
    p = []
    lang, kurz = max(m["breite"], m["hoehe"]), min(m["breite"], m["hoehe"])
    if lang < MIN_LANG or kurz < MIN_KURZ:
        p.append({"art": "klein", "text": f"nur {m['breite']} × {m['hoehe']} Pixel – Kleingedrucktes ist dann oft nicht lesbar"})
    if m["helligkeit"] < GRENZE_DUNKEL:
        p.append({"art": "dunkel", "text": "sehr dunkel"})
    elif m["helligkeit"] > GRENZE_HELL and m["kontrast"] < 40:
        p.append({"art": "hell", "text": "überbelichtet – kaum Schrift zu erkennen"})
    if m["kontrast"] >= 20 and m["schaerfe"] < GRENZE_SCHAERFE:
        p.append({"art": "unscharf", "text": "wirkt unscharf oder verwackelt"})
    elif m["kontrast"] < 20 and not any(x["art"] in ("dunkel", "hell") for x in p):
        p.append({"art": "leer", "text": "kaum Kontrast – ist der Beleg überhaupt drauf?"})
    return p


def pruefen(pfad):
    return probleme(messen(pfad))
