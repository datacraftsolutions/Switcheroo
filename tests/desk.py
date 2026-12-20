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
