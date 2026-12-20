"""The desktops from before each change, for the History page. Every snapshot is one of them."""
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import engine
from .looks import BY_ID, Choice


@dataclass(frozen=True)
class Past:
    folder: Path
    until: datetime        # when it was replaced
    state: dict | None     # None: not made by Switcheroo
    first: bool = False    # the desktop from before Switcheroo

    @property
    def choice(self):
        return Choice(**self.state["desktops"][0]) if self.state else None

    @property
    def name(self):
        if self.first:
            return "Original desktop"
        if not self.state:
            return "Your own desktop"
        names = [BY_ID[d["look"]].name for d in self.state["desktops"] if d]
        return " and ".join(names) if len(names) < 3 else f"{names[0]} and {len(names) - 1} more"


def _made_here(folder):
    """Whether the colors were Switcheroo's. Someone can pick others in System Settings after applying a look."""
    try:
        text = (folder / "config/kdeglobals").read_text(errors="ignore")
    except OSError:
        return False
    general = re.search(r"^\[General\]\n((?:(?!\[).*\n?)*)", text, re.M)
    return bool(general and re.search(r"^ColorScheme=switcheroo-", general[1], re.M))


def load():
    """Newest first, so the original desktop is last."""
    found = []
    for n, folder in enumerate(engine.snapshots()):
        try:
            until = datetime.strptime(folder.name[:15], "%Y%m%d-%H%M%S")
            json.loads((folder / "snapshot.json").read_text())["files"]
        except (OSError, ValueError, KeyError, TypeError):   # damaged: there is nothing to go back to
            continue
        state = engine.read_state(folder / "config/switcheroo/state.json") if n and _made_here(folder) else None
        found.append(Past(folder, until, state, n == 0))
    return found[::-1]


def go_back(past, say=lambda s: None):
    """Put a past desktop back. The current one is kept first, so this can be undone."""
    return engine.go_back(past.folder, say)
