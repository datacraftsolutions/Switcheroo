"""Shared by the window tests and shot.py: a throwaway home, and made-up past desktops."""
import json
import os
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if not os.environ.get("XDG_DATA_HOME", "").startswith(tempfile.gettempdir()):   # never the real home
    TMP = tempfile.TemporaryDirectory()
    os.environ["XDG_CONFIG_HOME"], os.environ["XDG_DATA_HOME"] = TMP.name + "/config", TMP.name + "/data"

from switcheroo import engine   # noqa: E402
from switcheroo.looks import Choice   # noqa: E402


def past(stamp, *choices, scheme="switcheroo-x", **options):
    """Make a snapshot folder. Without choices it is a desktop Switcheroo did not make."""
    folder = engine.SNAPSHOTS / stamp
    (folder / "config/switcheroo").mkdir(parents=True, exist_ok=True)
    (folder / "snapshot.json").write_text(json.dumps(
        {"reason": "Test", "files": [], "present": [], "gsettings": [], "keys": {}, "panels": []}))
    if choices:
        (folder / "config/kdeglobals").write_text(f"[General]\nColorScheme={scheme}\nfont=x\n\n[KDE]\nA=1\n")
        desktops = [asdict(c) if c else None for c in choices]
        (folder / "config/switcheroo/state.json").write_text(json.dumps(
            {"desktops": desktops + [None] * (2 - len(desktops)), "options": dict(engine.DEFAULT_OPTIONS, **options)}))
    return folder


def some_history():
    past("20261201-090000")
    past("20261217-183300", Choice("winxp"))
    past("20261218-081500", Choice("macos", "dark"), Choice("ubuntu"))
    past("20261218-201000", Choice("win11"), scheme="BreezeDark")   # colors picked elsewhere since
    past("20261219-120500", Choice("popos", "dark", "#cf4a8b"))
    past("20261219-221900", Choice("pixel"), dock=70)


def photo(name="lake.jpg", colors=("#f3a25a", "#c2545c", "#1d4e5f", "#0f2c3a"), size=(1600, 1000)):
    """A made-up landscape picture."""
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPolygonF
    w, h = size
    img = QImage(w, h, QImage.Format.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    sky = QLinearGradient(0, 0, 0, h)
    sky.setColorAt(0, QColor(colors[1]))
    sky.setColorAt(.6, QColor(colors[0]))
    p.fillRect(img.rect(), sky)
    p.setPen(Qt.PenStyle.NoPen)
    for color, base, tops in ((colors[2], .62, (.5, .34, .52, .4, .55)), (colors[3], .78, (.7, .62, .56, .68, .6))):
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(0, h), *(QPointF(w * i / 4, h * t) for i, t in enumerate(tops)), QPointF(w, h)]))
    p.end()
    path = Path(tempfile.gettempdir()) / Path(os.environ["XDG_DATA_HOME"]).parent.name / name
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path))
    return path
