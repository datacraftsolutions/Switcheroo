"""Applies a look, and puts everything back."""
import fcntl
import json
import os
import re
import shutil
import subprocess
import time
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from . import daylight, generate
from . import windows as window_rules
from .looks import ALIGNS, BAR_HEIGHT, BY_ID, DOCK_MAX, DOCK_MIN, EDGES, Choice, in_mode, palette, taskbar

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
STATE = CONFIG / "switcheroo/state.json"
SNAPSHOTS = DATA / "switcheroo/snapshots"
POINTERS = HOME / ".icons"   # the one personal folder that KDE, GTK and X11 programs all search
AUTOSTART = CONFIG / "autostart/switcheroo-watch.desktop"
TRAY = CONFIG / "autostart/switcheroo-tray.desktop"   # its presence is the setting. Not in the snapshots: undo leaves it
KEEP_SNAPSHOTS = 20
MOST_DESKTOPS = 10
PROJECT = Path(__file__).resolve().parent.parent

# Everything an apply can change.
CONFIG_FILES = [
    "kdeglobals", "kwinrc", "plasmarc", "plasmashellrc", "plasma-org.kde.plasma.desktop-appletsrc",
    "gtk-3.0/gtk.css", "gtk-3.0/colors.css", "gtk-3.0/settings.ini",
    "gtk-3.0/assets", "gtk-3.0/window_decorations.css", "gtk-4.0/window_decorations.css", "Trolltech.conf",
    "gtk-4.0/gtk.css", "gtk-4.0/gtk-dark.css", "gtk-4.0/colors.css", "gtk-4.0/settings.ini", "gtk-4.0/assets",
    "gtkrc", "gtkrc-2.0", "xsettingsd/xsettingsd.conf", "switcheroo/state.json", "autostart/switcheroo-watch.desktop",
]
APPLETS = "plasma-org.kde.plasma.desktop-appletsrc"
GSETTINGS = [("org.gnome.desktop.interface", k) for k in
             ("color-scheme", "gtk-theme", "icon-theme", "font-name", "document-font-name")]
# Files that hold other settings too, such as the lock screen's timeout. Only these keys are saved and put back.
LOCK_IMAGE = ("Greeter", "Wallpaper", "org.kde.image", "General")
SINGLE_KEYS = {
    "pointer": ("kcminputrc", ("Mouse",), "cursorTheme"),
    "sounds": ("kdeglobals", ("Sounds",), "Theme"),
    "lock_plugin": ("kscreenlockerrc", ("Greeter",), "WallpaperPlugin"),
    "lock_image": ("kscreenlockerrc", LOCK_IMAGE, "Image"),
    "lock_preview": ("kscreenlockerrc", LOCK_IMAGE, "PreviewImage"),
}
DEFAULT_OPTIONS = dict(wallpaper=True, fonts=True, icons=True, pointer=True, sounds=True, lock=True, windows=True, panel=True, drawer=True, dock=100,   # dock is a percentage
                       edge="look", align="look", hide=False,   # where the taskbar goes, see looks.taskbar
                       schedule="sun", dark_from="19:00", dark_until="07:00")   # for looks that follow the time of day


class SwitcherooError(Exception):
    pass


def wrong_desktop():
    """What to tell someone who is not using KDE Plasma 6, or None."""
    desktop, version = os.environ.get("XDG_CURRENT_DESKTOP", ""), os.environ.get("KDE_SESSION_VERSION", "")
    if desktop and "KDE" not in desktop.upper().split(":"):
        return (f"Switcheroo needs the KDE Plasma desktop, and you are using {desktop.split(':')[-1]}. "
                "Log out, choose Plasma on the login screen, log in and open Switcheroo again.")
    if version and version != "6":
        return f"Switcheroo needs KDE Plasma 6, and you are using version {version}. Update your system first."


# --- Small helpers --------------------------------------------------------------------------------

def run(*cmd, check=True, timeout=30):
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise SwitcherooError(f"{cmd[0]} is not installed")
    except subprocess.TimeoutExpired:
        raise SwitcherooError(f"{Path(str(cmd[0])).name} took too long")
    if check and r.returncode:
        detail = (r.stderr.strip() or r.stdout.strip() or "no details").splitlines()[-1]
        raise SwitcherooError(f"{Path(str(cmd[0])).name} failed: {detail}")
    return r.stdout


def libexec(name):
    for base in (*Path("/usr/lib").glob("*/libexec"), Path("/usr/libexec"), Path("/usr/lib")):
        if (base / name).is_file():
            return base / name
    raise SwitcherooError(f"{name} is not installed")


def write(path, text):
    """Replace a file. A symlink is replaced too, so a theme it points into is never edited."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".switcheroo-tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def _groups(group):
    return [a for g in ((group,) if isinstance(group, str) else group) for a in ("--group", g)]


def kread(file, group, key):
    """`group` is a name, or several names for a group inside a group."""
    return run("kreadconfig6", "--file", file, *_groups(group), "--key", key, check=False).strip()


def kwrite(file, group, key, value):
    run("kwriteconfig6", "--notify", "--file", file, *_groups(group), "--key", key, value)


def kdelete(file, group, key):
    """Back to KDE's default. Not the same as an empty value: no buttons on one side is a choice."""
    run("kwriteconfig6", "--notify", "--file", file, *_groups(group), "--key", key, "--delete", "")


def notify_apps(kind):
    """Tell running KDE apps: 0 colors, 2 style."""
    run("busctl", "--user", "emit", "/KGlobalSettings", "org.kde.KGlobalSettings", "notifyChange",
        "ii", kind, 0, check=False)


def notify_fonts():
    run("busctl", "--user", "emit", "/KDEPlatformTheme", "org.kde.KDEPlatformTheme", "refreshFonts", check=False)


def change_icons(name):
    """Call this before changing colors: open apps redraw their icons when the colors change."""
    run(libexec("plasma-changeicons"), name)


def change_pointer(name):
    if name != kread(*SINGLE_KEYS["pointer"]):
        run("plasma-apply-cursortheme", name)


def kwin_reload():
    run("busctl", "--user", "call", "org.kde.KWin", "/KWin", "org.kde.KWin", "reconfigure", check=False)


def load_behavior():
    """Make KWin load and unload animations and scripts as kwinrc says. Reloading its settings is not enough."""
    def call(path, interface, method, *args):
        return run("busctl", "--user", "call", "org.kde.KWin", path, interface, method, *args, check=False)
    for effect, default in (("magiclamp", "false"), ("squash", "true")):
        on = (kread("kwinrc", "Plugins", f"{effect}Enabled") or default) == "true"
        call("/Effects", "org.kde.kwin.Effects", "loadEffect" if on else "unloadEffect", "s", effect)
    call("/Effects", "org.kde.kwin.Effects", "reconfigureEffect", "s", "overview")
    wanted = {s: kread("kwinrc", "Plugins", f"{s}Enabled") == "true" for s in window_rules.SCRIPTS}
    for _ in range(8):   # KWin rereads its settings a moment after being asked to
        loaded = {s: "true" in call("/Scripting", "org.kde.kwin.Scripting", "isScriptLoaded", "s", s) for s in wanted}
        if loaded == wanted:
            return
        for script, on in wanted.items():
            if loaded[script] and not on:
                call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", script)
        time.sleep(0.3)
        if any(on and not loaded[s] for s, on in wanted.items()):
            call("/Scripting", "org.kde.kwin.Scripting", "start")
            time.sleep(0.2)


def plasma_script(js):
    out = run("busctl", "--user", "--json=short", "call", "org.kde.plasmashell", "/PlasmaShell",
              "org.kde.PlasmaShell", "evaluateScript", "s", js)
    return json.loads(out)["data"][0] if out.strip() else ""


def installed_font(names):
    have = {f.strip().lower() for line in run("fc-list", ":", "family").splitlines() for f in line.split(",")}
    return next((n for n in names if n.lower() in have), None)


def installed_icons(names):
    bases = [HOME / ".icons", DATA / "icons", HOME / ".local/share/icons", Path("/usr/share/icons")]
    return next((n for n in names for b in bases if (b / n / "index.theme").is_file()), None)


# --- Saved choices --------------------------------------------------------------------------------

def load_state():
    return read_state(STATE) or {"desktops": [asdict(Choice()), None], "options": dict(DEFAULT_OPTIONS)}


def read_state(path):
    """The choices in a state file, or None if there are none that can be used."""
    state = {"desktops": [], "options": dict(DEFAULT_OPTIONS)}
    try:
        saved = json.loads(path.read_text())
        one, *others = saved["desktops"][:MOST_DESKTOPS]
        state["desktops"] = trimmed([asdict(Choice(**one)), *(asdict(Choice(**d)) if d else None for d in others)])
        for k, v in saved["options"].items():
            if k == "dock":
                state["options"][k] = max(DOCK_MIN, min(DOCK_MAX, int(v)))
            elif k == "schedule":
                state["options"][k] = "times" if v == "times" else "sun"
            elif k in ("edge", "align"):
                state["options"][k] = v if v in (EDGES if k == "edge" else ALIGNS) else "look"
            elif k in ("dark_from", "dark_until"):
                daylight.minutes(v)   # raises an error unless it is a time
                state["options"][k] = v
            elif k in DEFAULT_OPTIONS:
                state["options"][k] = bool(v)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return state


def needs_watcher(state):
    one, *others = state["desktops"]
    return bool(any(others) or one["auto"])


def trimmed(desktops):
    """Without the desktops at the end that just follow the first. Always at least two entries."""
    n = max([1, *(i for i, d in enumerate(desktops) if d)])
    return (desktops + [None])[:n + 1]


def save_state(state):
    write(STATE, json.dumps(state, indent=2))


# --- Virtual desktops -----------------------------------------------------------------------------

def _kwin_desktops(prop):
    out = run("busctl", "--user", "--json=short", "get-property", "org.kde.KWin", "/VirtualDesktopManager",
              "org.kde.KWin.VirtualDesktopManager", prop)
    return json.loads(out)["data"]


def current_desktop():
    """0 for the first virtual desktop, 1 for the second, and so on."""
    try:
        ids = [d[1] for d in sorted(_kwin_desktops("desktops"))]
        return ids.index(_kwin_desktops("current"))
    except (SwitcherooError, ValueError, KeyError):
        return 0


def desktop_count():
    try:
        return len(_kwin_desktops("desktops"))
    except (SwitcherooError, ValueError, KeyError):
        return 1


def ensure_desktops(wanted):
    for n in range(len(_kwin_desktops("desktops")), wanted):
        run("busctl", "--user", "call", "org.kde.KWin", "/VirtualDesktopManager",
            "org.kde.KWin.VirtualDesktopManager", "createDesktop", "us", n, f"Desktop {n + 1}")


def choice_for(state, index):
    """A desktop without a look of its own has the first one's."""
    desktops = state["desktops"]
    choice = Choice(**((desktops[index] if index < len(desktops) else None) or desktops[0]))
    return in_mode(choice, "dark" if daylight.is_dark(state["options"]) else "light") if choice.auto else choice


# --- Snapshots ------------------------------------------------------------------------------------

def _app_overrides():
    """Apps that were told to ignore the system colors, as names of files in the config folder."""
    found = []
    for f in CONFIG.glob("*rc"):
        if f.is_file() and f.stat().st_size < 2_000_000:
            m = re.search(r"^\[UiSettings\]\n(?:(?!\[).*\n)*?ColorScheme=(.+)$", f.read_text(errors="ignore"), re.M)
            if m:
                found.append(f.name)
    return sorted(found)


def _copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir() and not src.is_symlink():
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst, follow_symlinks=False)


def _remove(path):
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


PANEL_KEYS = ("location", "height", "floating", "alignment", "lengthMode", "hiding", "offset")


def live_panels():
    """Plasma writes panel changes to disk late, so ask it directly."""
    js = ("print(JSON.stringify(panels().map(function(p){var o={id:p.id};%s.forEach(function(k){o[k]=p[k]});"
          "return o})))" % json.dumps(PANEL_KEYS))
    try:
        return json.loads(plasma_script(js) or "[]")
    except (SwitcherooError, ValueError):
        return []


def restore_panels(saved):
    js = ("var saved=%s;panels().forEach(function(p){saved.forEach(function(o){if(o.id===p.id)"
          "%s.forEach(function(k){if(p[k]!==o[k])p[k]=o[k]})})})" % (json.dumps(saved), json.dumps(PANEL_KEYS)))
    for _ in range(20):   # Plasma needs a moment after starting
        try:
            plasma_script(js)
            return
        except SwitcherooError:
            time.sleep(0.5)
    raise SwitcherooError("Plasma did not answer")


def single_keys():
    return {name: kread(*where) for name, where in SINGLE_KEYS.items()}


def _complete_old_snapshots(keys):
    """Snapshots from before version 1.3 lack these keys. Switcheroo had not changed them yet,
    so what is set the first time this runs is also what was set back then."""
    for folder in snapshots():
        file = folder / "snapshot.json"
        info = json.loads(file.read_text())
        if "keys" not in info:
            write(file, json.dumps(dict(info, keys=keys), indent=2))


def take_snapshot(reason, keep=None):
    keys = single_keys()
    _complete_old_snapshots(keys)
    files = CONFIG_FILES + _app_overrides()
    folder = SNAPSHOTS / time.strftime("%Y%m%d-%H%M%S")
    while folder.exists():
        folder = folder.with_name(folder.name + "x")
    work = folder.with_name("." + folder.name)
    shutil.rmtree(work, ignore_errors=True)
    present = []
    for name in files:
        src = CONFIG / name
        if src.exists() or src.is_symlink():
            _copy(src, work / "config" / name)
            present.append(name)
    settings = [[s, k, run("gsettings", "get", s, k, check=False).strip()] for s, k in GSETTINGS]
    work.mkdir(parents=True, exist_ok=True)
    (work / "snapshot.json").write_text(json.dumps(
        {"reason": reason, "files": files, "present": present, "gsettings": settings,
         "keys": keys, "panels": live_panels()}, indent=2))
    os.replace(work, folder)   # appears only once it is complete
    _tidy(keep)
    return folder


def snapshots():
    return sorted(p.parent for p in SNAPSHOTS.glob("[0-9]*/snapshot.json"))


def _tidy(keep=None):
    """Drop old snapshots, but always keep the first: it is the desktop from before Switcheroo.
    `keep` is one that is about to be put back."""
    for old in snapshots()[1:-KEEP_SNAPSHOTS]:
        if old != keep:
            shutil.rmtree(old)


def clean_generated(state):
    """Remove generated themes that no saved choice or snapshot uses."""
    text = " ".join((s / "config" / f).read_text(errors="ignore") for s in snapshots()
                    for f in ("kdeglobals", "plasmarc", "kwinrc", APPLETS, "switcheroo/state.json") if (s / "config" / f).is_file())
    text += " ".join((s / "snapshot.json").read_text() for s in snapshots()) + json.dumps(single_keys())
    keep = set(re.findall(r"switcheroo-[a-z0-9]+-(?:light|dark)-[0-9a-f]{6}", text))
    keep |= set(re.findall(r"switcheroo-(?:pointer|sounds)-[a-z0-9-]+", text))
    keep |= {in_mode(Choice(**d), mode).key for d in state["desktops"] if d
             for mode in (("light", "dark") if d["auto"] else (d["mode"],))}
    keep |= {name(Choice(**d)) for d in state["desktops"] if d for name in (pointer_id, sounds_id)}
    for folder in ("color-schemes", "aurorae/themes", "plasma/desktoptheme", "switcheroo/wallpapers", "sounds", POINTERS):
        for p in (DATA / folder).glob("switcheroo-*"):
            if p.name.split(".")[0] not in keep:
                _remove(p)
    # The user's pictures. A recent one may be picked in an open window and not applied yet.
    saved = DATA / "switcheroo/looks.json"
    text += json.dumps(state) + (saved.read_text(errors="ignore") if saved.is_file() else "")
    for p in (DATA / "switcheroo/pictures").glob("*"):
        if p.name not in text and time.time() - p.stat().st_mtime > 86400:
            _remove(p)


def restore(folder, say=lambda s: None):
    """Put back a snapshot. Live tools run first, then the exact files."""
    with lock():
        return _restore(folder, say)


def _restore(folder, say):
    info = json.loads((folder / "snapshot.json").read_text())
    saved = folder / "config"
    problems = []

    def attempt(what, fn):
        try:
            fn()
        except SwitcherooError as e:
            problems.append(f"{what}: {e}")

    def old(file, group, key):
        return kread(saved / file, group, key) if (saved / file).is_file() else ""

    say("Putting colors back")
    # A desktop on the default icons has no icon setting saved, so look up what the default is.
    icons = (old("kdeglobals", "Icons", "Theme")
             or kread(CONFIG / "kdedefaults/kdeglobals", "Icons", "Theme") or "breeze")
    attempt("Icons", lambda: change_icons(icons))
    scheme = old("kdeglobals", "General", "ColorScheme")
    if scheme:
        attempt("Colors", lambda: run("plasma-apply-colorscheme", scheme))
    attempt("Taskbar style", lambda: run("plasma-apply-desktoptheme", old("plasmarc", "Theme", "name") or "default"))
    keys = info.get("keys") or {}
    if keys:
        attempt("Mouse pointer", lambda: change_pointer(keys["pointer"] or "breeze_cursors"))
        for name in ("sounds", "lock_plugin", "lock_image", "lock_preview"):
            if kread(*SINGLE_KEYS[name]) != keys[name]:
                attempt("Sounds and lock screen", lambda: kwrite(*SINGLE_KEYS[name], keys[name]) if keys[name]
                        else kdelete(*SINGLE_KEYS[name]))
    for schema, key, value in info["gsettings"]:
        if value:
            attempt("App settings", lambda: run("gsettings", "set", schema, key, value))
            if key == "gtk-theme":
                run("busctl", "--user", "call", "org.kde.GtkConfig", "/GtkConfig", "org.kde.GtkConfig",
                    "setGtkTheme", "s", value.strip("'"), check=False)
    time.sleep(2)   # KDE rewrites the GTK files in the background after these calls

    say("Putting files and taskbar back")
    old_panel = saved / APPLETS
    same = info["panels"] == live_panels() and old_panel.is_file() and (CONFIG / APPLETS).is_file() and \
        old_panel.read_bytes() == (CONFIG / APPLETS).read_bytes()
    restart = None if same else _stop_plasma()
    try:
        for name in info["files"]:
            target = CONFIG / name
            if target.exists() or target.is_symlink():
                _remove(target)
            if name in info["present"]:
                _copy(saved / name, target)
    finally:
        if restart:
            restart()
    if restart and info["panels"]:
        time.sleep(2)
        attempt("Taskbar", lambda: restore_panels(info["panels"]))
    notify_apps(2)
    notify_fonts()
    notify_apps(0)
    kwin_reload()
    load_behavior()
    sync_watcher(load_state())
    return problems


def _stop_plasma():
    """Plasma saves its layout when it quits, so it has to be stopped before the file is replaced."""
    unit = "plasma-plasmashell.service"
    managed = subprocess.run(["systemctl", "--user", "is-active", "--quiet", unit],
                             capture_output=True).returncode == 0
    if managed:
        run("systemctl", "--user", "stop", unit)
        return lambda: run("systemctl", "--user", "start", unit)
    run("kquitapp6", "plasmashell", check=False)
    time.sleep(2)
    return lambda: subprocess.Popen(["plasmashell"], start_new_session=True,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def undo(say=lambda s: None):
    last = snapshots()
    if not last:
        raise SwitcherooError("There is nothing to undo yet")
    problems = restore(last[-1], say)
    if len(last) > 1:   # the first snapshot always stays
        shutil.rmtree(last[-1])
    return problems


def restore_original(say=lambda s: None):
    first = snapshots()
    if not first:
        raise SwitcherooError("Switcheroo has not changed this desktop yet")
    return go_back(first[0], say)


def go_back(folder, say=lambda s: None):
    """Put back any snapshot, after saving the current desktop so that this can be undone."""
    with lock():
        if folder not in snapshots():
            raise SwitcherooError("That desktop is no longer kept. Pick another one")
        say("Saving your current desktop")
        take_snapshot("Before going back", keep=folder)
        return _restore(folder, say)


# --- Applying -------------------------------------------------------------------------------------

# The number goes up when the drawings or sounds change, so KDE does not reuse cached ones.
def pointer_id(choice):
    return f"switcheroo-pointer-{choice.look}-{(choice.accent or BY_ID[choice.look].accent).lstrip('#')}-1"


def sounds_id(choice):
    return f"switcheroo-sounds-{choice.look}-1"


def _once(folder, make):
    """Make a theme folder unless it is there already. It appears only once it is complete."""
    if not folder.exists():
        work = folder.with_name(f".{folder.name}-new")
        shutil.rmtree(work, ignore_errors=True)
        make(work)
        os.replace(work, folder)


def generate_files(choice):
    """Write the theme files for a choice. Nothing on screen changes."""
    look, p, key = BY_ID[choice.look], palette(choice), choice.key
    label = f"Switcheroo {look.name} {choice.mode}"
    write(DATA / f"color-schemes/{key}.colors", generate.color_scheme(p, key, label))
    frame = DATA / "aurorae/themes" / key
    write(frame / "decoration.svg", generate.decoration_svg(look, p))
    for kind in ("close", "minimize", "maximize", "restore"):
        write(frame / f"{kind}.svg", generate.button_svg(look, p, kind))
    write(frame / f"{key}rc", generate.aurorae_rc(look, p))
    write(frame / "metadata.desktop", f"[Desktop Entry]\nName={label}\nX-KDE-PluginInfo-Name={key}\n")
    theme = DATA / "plasma/desktoptheme" / key
    write(theme / "colors", generate.color_scheme(p, key, label, panel=True))
    write(theme / "metadata.json", json.dumps({
        "KPlugin": {"Id": key, "Name": label, "Version": "1.0", "License": "MIT"}, "X-Plasma-API": "5.0"}))
    return p


def panel_script(spec):
    """Rearrange the taskbar. See panel.js."""
    return f"var spec = {json.dumps(dict(spec, barHeight=BAR_HEIGHT))};\n" + Path(__file__).with_name("panel.js").read_text()


def install_drawer():
    """Put the app drawer widget where Plasma looks for widgets. Returns whether an older one was replaced."""
    target = DATA / "plasma/plasmoids/org.switcheroo.drawer"
    updated = target.is_dir()
    return _install(Path(__file__).with_name("drawer"), target) and updated


def restart_plasma():
    """Needed after the drawer is updated: Plasma keeps the old one in memory and would mix it with the new files.
    Do this last. A taskbar that is changed while Plasma starts does not show up."""
    time.sleep(2)   # it saves its layout a moment after a change
    _stop_plasma()()
    for _ in range(40):
        time.sleep(0.5)
        try:
            if plasma_script("print(panels().length)").strip() not in ("", "0"):
                return
        except SwitcherooError:
            pass
    raise SwitcherooError("The taskbar did not come back. Log out and in again")


def _install(source, target):
    """Copy a folder if it is missing or different. Returns whether it did."""
    files = {f.relative_to(source): f.read_bytes() for f in source.rglob("*") if f.is_file()}
    have = {f.relative_to(target): f.read_bytes() for f in target.rglob("*") if f.is_file()} if target.is_dir() else {}
    if files != have:
        work = target.with_name(f".{target.name}-new")
        shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(source, work)
        shutil.rmtree(target, ignore_errors=True)
        os.replace(work, target)
    return files != have


def arrange_panel(look, options, dark):
    spec = dict(taskbar(look, options), drawer=look.id if options["drawer"] else "", dark=dark)
    updated = options["drawer"] and install_drawer()
    here = Path(__file__)
    plasma_script(panel_script(spec))
    script, settled = here.with_name("order.js").read_text(), 0
    for _ in range(16):
        time.sleep(0.4)
        settled = settled + 1 if plasma_script(script).strip() == "ok" else 0
        if settled == 2:   # still right after a second look
            for expand in ("false", "true"):
                plasma_script(f"var expand = {expand};\n" + here.with_name("center.js").read_text())
                time.sleep(0.3)
            if updated:
                restart_plasma()
            return
    raise SwitcherooError("Plasma kept moving the widgets. Apply the look again")


def show(choice, options, include_panel, say=lambda s: None):
    """Put one choice on screen. Returns a list of things that did not work."""
    look, key, dark = BY_ID[choice.look], choice.key, choice.mode == "dark"
    problems = []

    def step(what, fn):
        say(what)
        try:
            fn()
        except (SwitcherooError, OSError, ValueError) as e:
            problems.append(f"{what}: {e}")

    p = generate_files(choice)

    if options["icons"]:
        def icons():
            name = installed_icons(look.icons_dark if dark else look.icons_light)
            if name and name != kread("kdeglobals", "Icons", "Theme"):
                change_icons(name)
        step("Changing icons", icons)

    def colors():
        # Per-app overrides would leave those apps in their old colors.
        for name in _app_overrides():
            run("kwriteconfig6", "--file", name, "--group", "UiSettings", "--key", "ColorScheme", "--delete", "")
        # Fixed-color styles such as Kvantum ignore the color scheme. Breeze follows it.
        if kread("kdeglobals", "KDE", "widgetStyle").lower() != "breeze":
            kwrite("kdeglobals", "KDE", "widgetStyle", "Breeze")
            notify_apps(2)
        # KDE can change its own theme at night, which would undo this look.
        if kread("kdeglobals", "KDE", "AutomaticLookAndFeel") == "true":
            kwrite("kdeglobals", "KDE", "AutomaticLookAndFeel", "false")
        run("plasma-apply-colorscheme", key)
    step("Coloring apps", colors)

    def frames():
        for k, v in (("library", "org.kde.kwin.aurorae.v2"), ("theme", f"__aurorae__svg__{key}"),
                     ("ButtonsOnLeft", look.left), ("ButtonsOnRight", look.right),
                     ("BorderSizeAuto", "false"), ("BorderSize", "Normal" if look.id == "winxp" else "None")):
            kwrite("kwinrc", "org.kde.kdecoration2", k, v)
        kwin_reload()
    step("Drawing window borders", frames)

    def taskbar():
        run("plasma-apply-desktoptheme", key)
        plasma_script("panels().forEach(function(p){p.widgets('org.switcheroo.drawer').forEach(function(w){"
                      f"w.currentConfigGroup=['General'];w.writeConfig('dark',{json.dumps(dark)});w.reloadConfig()}})}})")
    step("Styling the taskbar", taskbar)

    if options["windows"]:
        def behavior():
            for name in window_rules.SCRIPTS:
                _install(Path(__file__).with_name("kwin") / name, DATA / "kwin/scripts" / name)
            for group, name, value in window_rules.settings(look.id):
                kwrite("kwinrc", group, name, value)
            kwin_reload()
            load_behavior()
        step("Setting how windows behave", behavior)

    def picture():
        from . import pictures
        from .art import save_wallpaper
        mine = pictures.find(choice.picture)
        if mine:
            return mine
        path = DATA / f"switcheroo/wallpapers/{key}.png"
        if not path.exists():
            save_wallpaper(look.id, p, path)
        return path

    if options["wallpaper"]:
        step("Setting the wallpaper", lambda: run("plasma-apply-wallpaperimage", picture()))

    if options["lock"]:
        def lock_screen():
            url = picture().as_uri()
            for name, value in (("lock_plugin", "org.kde.image"), ("lock_image", url), ("lock_preview", url)):
                kwrite(*SINGLE_KEYS[name], value)
        step("Setting the lock screen", lock_screen)

    if options["pointer"]:
        def pointer():
            from .pointers import save_theme
            name, accent = pointer_id(choice), choice.accent or look.accent
            _once(POINTERS / name, lambda f: save_theme(look.id, accent, f, f"Switcheroo {look.name}"))
            change_pointer(name)
        step("Changing the mouse pointer", pointer)

    if options["sounds"]:
        def sounds():
            from .chimes import save_theme
            name = sounds_id(choice)
            _once(DATA / "sounds" / name, lambda f: save_theme(look.id, f, f"Switcheroo {look.name}"))
            if name != kread(*SINGLE_KEYS["sounds"]):
                kwrite(*SINGLE_KEYS["sounds"], name)
        step("Changing the sounds", sounds)

    if options["fonts"]:
        def fonts():
            name = installed_font(look.fonts)
            if not name:
                return
            size = (kread("kdeglobals", "General", "font").split(",") + ["", "10"])[1] or "10"
            for k in ("font", "menuFont", "toolBarFont"):
                kwrite("kdeglobals", "General", k, f"{name},{size},-1,5,400,0,0,0,0,0,0,0,0,0,0,1")
            notify_fonts()
        step("Changing the font", fonts)

    if include_panel and options["panel"]:
        step("Arranging the taskbar", lambda: arrange_panel(look, options, dark))

    def gtk():
        run("busctl", "--user", "call", "org.kde.GtkConfig", "/GtkConfig", "org.kde.GtkConfig",
            "setGtkTheme", "s", "Breeze")
        run("gsettings", "set", "org.gnome.desktop.interface", "color-scheme",
            "prefer-dark" if dark else "default")
        time.sleep(0.8)   # KDE writes its own GTK files first
        css = generate.gtk4_css(p)
        for name in ("gtk.css", "gtk-dark.css"):
            write(CONFIG / "gtk-4.0" / name, css)
    step("Coloring GNOME and GTK apps", gtk)
    return problems


@contextmanager
def lock(wait=True):
    """Only one Switcheroo changes the desktop at a time. Gives False if it is busy and wait is off."""
    path = DATA / "switcheroo/lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True


def apply(state, say=lambda s: None):
    """Save the current desktop, then apply the user's choices."""
    with lock():
        return _apply(state, say)


def _apply(state, say):
    for tool in ("plasma-apply-colorscheme", "kwriteconfig6", "busctl"):
        if not shutil.which(tool):
            raise SwitcherooError(f"Switcheroo needs KDE Plasma 6, and {tool} is missing")
    say("Saving your current desktop")
    take_snapshot("Before " + BY_ID[state["desktops"][0]["look"]].name)
    save_state(state)
    if any(state["desktops"][1:]):
        ensure_desktops(len(trimmed(state["desktops"])))
    index = current_desktop()
    # The taskbar's position always follows the first desktop, so it does not jump around.
    problems = show(choice_for(state, index), dict(state["options"], panel=False), False, say)
    if state["options"]["panel"]:
        say("Arranging the taskbar")
        try:
            first = choice_for(state, 0)
            arrange_panel(BY_ID[first.look], state["options"], first.mode == "dark")
        except SwitcherooError as e:
            problems.append(f"Arranging the taskbar: {e}")
    ready = {choice_for(state, index).key}
    for i, own in enumerate(state["desktops"]):   # prepare the other looks now, so switching is quick
        other = choice_for(state, i)
        if not own or other.key in ready:
            continue
        ready.add(other.key)
        p = generate_files(other)
        if state["options"]["wallpaper"] and not other.picture:
            from .art import save_wallpaper
            save_wallpaper(other.look, p, DATA / f"switcheroo/wallpapers/{other.key}.png")
    clean_generated(state)
    sync_watcher(state)
    return problems


def sync_watcher(state):
    """The watcher runs only while another desktop has its own look or a look follows the time of day.
    It stops by itself otherwise."""
    if not needs_watcher(state):
        AUTOSTART.unlink(missing_ok=True)
        return
    _start_at_login(AUTOSTART, "Switcheroo automatic changes", "watch")


def tray_on():
    return TRAY.is_file()


def set_tray(on):
    """Show or remove the tray icon. A running one notices the file is gone and stops."""
    if on:
        _start_at_login(TRAY, "Switcheroo tray icon", "tray")
    else:
        TRAY.unlink(missing_ok=True)


def _start_at_login(file, name, command):
    """And start it now. A second copy stops by itself."""
    write(file, f"[Desktop Entry]\nType=Application\nName={name}\n"
                f'TryExec={PROJECT / "switcheroo.sh"}\n'   # ignored once Switcheroo is removed
                f'Exec="{PROJECT / "switcheroo.sh"}" {command}\nOnlyShowIn=KDE;\nNoDisplay=true\n')
    background(command)


def background(*command):
    """Start another Switcheroo that keeps running when this one closes."""
    subprocess.Popen([str(PROJECT / "switcheroo.sh"), *command], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
