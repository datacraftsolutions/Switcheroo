"""Looks the user has named and kept, and the files used to share them."""
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .engine import DATA, SwitcherooError, write
from .looks import BY_ID, DOCK_MAX, DOCK_MIN, Choice

SAVED = DATA / "switcheroo/looks.json"   # not part of the snapshots, so undo never removes a saved look
SUFFIX = ".switcheroo"
NAME_MAX = 40
BAD = (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError)


@dataclass
class Saved:
    name: str
    choice: Choice
    dock: int = 100

    def same_as(self, choice, dock=None):
        """Whether this is what is picked now. For Auto, the mode depends only on the time."""
        a, b = asdict(self.choice), asdict(choice)
        if a["auto"] and b["auto"]:
            a.pop("mode"), b.pop("mode")
        return a == b and dock in (None, self.dock)


def clean_name(text):
    name = " ".join("".join(c if c.isprintable() else " " for c in text).split())[:NAME_MAX].strip()
    if not name:
        raise SwitcherooError("Give the look a name")
    return name


def suggest(choice):
    return f"{BY_ID[choice.look].name} {'auto' if choice.auto else choice.mode}"


def _pack(item):
    """For the user's own list. A shared file leaves the picture out, see export_to."""
    return {"name": item.name, **asdict(item.choice), "dock": item.dock}


def _unpack(d, picture=None):
    """Files can come from anyone, so nothing is used without checking it."""
    choice = Choice(d["look"], d.get("mode", "light"), d.get("accent"), d.get("shade", 0), d.get("tint", 0),
                    d.get("auto") is True, picture)
    return Saved(clean_name(d["name"]), choice, max(DOCK_MIN, min(DOCK_MAX, int(d.get("dock", 100)))))


def load():
    try:
        rows = json.loads(SAVED.read_text())
        rows = rows if isinstance(rows, list) else []
    except (OSError, *BAD):
        return []
    items = []
    for row in rows:
        try:
            items.append(_unpack(row, row.get("picture")))
        except (SwitcherooError, *BAD):
            pass
    return items


def _store(items):
    if SAVED.exists():
        try:
            json.loads(SAVED.read_text())
        except (OSError, *BAD):   # unreadable: keep it aside instead of writing over it
            os.replace(SAVED, SAVED.with_name("looks-unreadable.json"))
    write(SAVED, json.dumps([_pack(i) for i in items], indent=2, ensure_ascii=False))


def find(name):
    return next((i for i in load() if i.name.casefold() == name.casefold()), None)


def save(name, choice, dock):
    """Keep a look. One with the same name is replaced and stays in its place."""
    new, items = Saved(clean_name(name), choice, dock), load()
    for n, item in enumerate(items):
        if item.name.casefold() == new.name.casefold():
            items[n] = new
            break
    else:
        items.append(new)
    _store(items)
    return new


def rename(old, new):
    new, items = clean_name(new), load()
    if any(i.name.casefold() == new.casefold() and i.name != old for i in items):
        raise SwitcherooError(f"You already have a look called {new}")
    for item in items:
        if item.name == old:
            item.name = new
    _store(items)
    return new


def delete(name):
    _store([i for i in load() if i.name != name])


def export_to(item, path):
    path = Path(path)
    if path.suffix != SUFFIX:
        path = path.with_name(path.name + SUFFIX)
    data = {k: v for k, v in _pack(item).items() if k != "picture"}
    try:
        write(path, json.dumps({"switcheroo_look": 1, **data}, indent=2, ensure_ascii=False))
    except OSError as e:
        raise SwitcherooError(f"Could not save the file: {e.strerror}") from e
    return path


def import_from(path):
    """Add a look from a file. Opening the same file twice does not add it twice."""
    path = Path(path)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read(65537)
    except OSError as e:
        raise SwitcherooError(f"Could not open {path.name}: {e.strerror}") from e
    except ValueError:
        text = ""
    try:
        data = json.loads(text) if len(text) <= 65536 else None
        if not isinstance(data, dict) or "switcheroo_look" not in data:
            raise ValueError
    except BAD:
        raise SwitcherooError(f"{path.name} is not a Switcheroo look") from None
    try:
        new = _unpack(data)
    except (SwitcherooError, *BAD):
        raise SwitcherooError(f"{path.name} is damaged or needs a newer Switcheroo") from None
    items, base, n = load(), new.name, 2
    while True:
        have = next((i for i in items if i.name.casefold() == new.name.casefold()), None)
        if have is None:
            break
        if have.same_as(new.choice, new.dock):
            return have
        end = f" {n}"
        new.name, n = base[:NAME_MAX - len(end)].rstrip() + end, n + 1
    _store([*items, new])
    return new
