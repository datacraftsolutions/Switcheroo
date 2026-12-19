"""How windows behave in each look: snapping, hot corners, animations and switching."""
from pathlib import Path

SCRIPTS = ("switcheroo-snap", "switcheroo-tiling")
NO_CORNER, TOP_LEFT, BOTTOM = "9", "7", "4"   # KWin's numbers for screen edges


def _set(snap=True, corner=NO_CORNER, swipe=NO_CORNER, genie=False, switcher="thumbnail_grid", by_app=False,
         placement="Centered", script=None):
    return dict(snap=snap, corner=corner, swipe=swipe, genie=genie, switcher=switcher, by_app=by_app,
                placement=placement, script=script)


BEHAVIOR = {
    "win11": _set(script="switcheroo-snap"),
    "win10": _set(),
    "winxp": _set(snap=False, switcher="big_icons"),
    "macos": _set(corner=TOP_LEFT, genie=True, switcher="big_icons", by_app=True),
    "ipad": _set(snap=False, swipe=BOTTOM, switcher="big_icons", by_app=True, placement="Maximizing"),
    "pixel": _set(snap=False, swipe=BOTTOM, placement="Maximizing"),
    "ubuntu": _set(corner=TOP_LEFT, switcher="big_icons", by_app=True),
    "popos": _set(switcher="big_icons", script="switcheroo-tiling"),
}


def settings(look):
    """(group, key, value) for kwinrc."""
    b = BEHAVIOR[look]
    yes = {True: "true", False: "false"}
    switcher = b["switcher"]
    if not any((Path(d) / switcher).is_dir() for d in ("/usr/share/kwin/tabbox", "/usr/share/kwin-wayland/tabbox")):
        switcher = "thumbnail_grid"   # always there
    return [
        ("Windows", "ElectricBorderTiling", yes[b["snap"]]),
        ("Windows", "ElectricBorderMaximize", yes[b["snap"]]),
        ("Windows", "Placement", b["placement"]),
        ("Effect-overview", "BorderActivate", b["corner"]),
        ("Effect-overview", "TouchBorderActivate", b["swipe"]),
        ("TabBox", "LayoutName", switcher),
        ("TabBox", "ApplicationsMode", "1" if b["by_app"] else "0"),
        ("Plugins", "magiclampEnabled", yes[b["genie"]]),
        ("Plugins", "squashEnabled", yes[not b["genie"]]),
        *(("Plugins", f"{s}Enabled", yes[b["script"] == s]) for s in SCRIPTS),
    ]
