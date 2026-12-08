"""Seit 1.22: „Was ist neu?“ – nach einem Update einmal kurz zeigen, was sich geändert hat (Texte in neuigkeiten.md,
in Alltagssprache; das ausführliche CHANGELOG bleibt auf GitHub).

Einstellung _neu_gesehen: zuletzt gezeigte Version; "*" = neue Installation (dann nichts zeigen, nur merken).
Fehlt sie (Update von einer Version vor 1.22), wird nur die aktuelle Version gezeigt.
"""
import os
import re

from flask import Blueprint, jsonify

import db

bp = Blueprint("neuigkeiten", __name__)
DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "neuigkeiten.md")
MAX_VERSIONEN = 3


def _v(text):
    return tuple(int(x) for x in re.findall(r"\d+", text)[:3])


def eintraege():
    """[{version, punkte}] – neueste zuerst."""
    try:
        with open(DATEI, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    liste = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        kopf, _, rest = block.partition("\n")
        punkte = [z[2:].strip() for z in rest.splitlines() if z.startswith("- ")]
        if re.fullmatch(r"\d+\.\d+\.\d+", kopf.strip()) and punkte:
            liste.append({"version": kopf.strip(), "punkte": punkte})
    return liste


def _version():
    import main
    return main.APP_VERSION


def offen(version=None):
    """Was noch nicht gezeigt wurde (leer: nichts zeigen)."""
    version = version or _version()
    gesehen = db.get_settings().get("_neu_gesehen")
    if gesehen == "*":
        db.save_settings({"_neu_gesehen": version})
        return []
    if gesehen and _v(gesehen) >= _v(version):
        return []
    alle = [e for e in eintraege() if _v(e["version"]) <= _v(version)]
    if gesehen:
        alle = [e for e in alle if _v(e["version"]) > _v(gesehen)]
    else:
        alle = [e for e in alle if e["version"] == version]
    return alle[:MAX_VERSIONEN]


@bp.get("/api/neuigkeiten")
def lesen():
    return jsonify({"version": _version(), "neu": offen()})


@bp.post("/api/neuigkeiten/gesehen")
def gesehen():
    db.save_settings({"_neu_gesehen": _version()})
    return jsonify({"ok": True})


@bp.get("/api/neuigkeiten/alle")
def alle():
    """Für „Was ist neu?“ in den Einstellungen: die letzten Versionen, egal ob schon gesehen."""
    v = _version()
    return jsonify({"version": v, "neu": [e for e in eintraege() if _v(e["version"]) <= _v(v)][:5]})
