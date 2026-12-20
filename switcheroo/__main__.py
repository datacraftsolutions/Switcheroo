import argparse
import sys
from dataclasses import asdict

from . import __version__, desktop_entry
from .looks import ALIGNS, EDGES


def main():
    parser = argparse.ArgumentParser(prog="switcheroo", description="Make KDE Plasma look like another operating system.")
    parser.add_argument("--version", action="version", version=f"Switcheroo {__version__}")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("watch", help="change looks when you switch virtual desktops")
    t = sub.add_parser("tray", help="show the tray icon, now and after logging in")
    t.add_argument("--off", action="store_true", help="remove it")
    sub.add_parser("undo", help="undo the last change")
    sub.add_parser("restore", help="go back to the desktop from before Switcheroo")
    sub.add_parser("history", help="list your past desktops")
    b = sub.add_parser("back", help="go back to a past desktop")
    b.add_argument("number", type=int, help="its number in: switcheroo history")
    sub.add_parser("saved", help="list your saved looks")
    u = sub.add_parser("use", help="apply a saved look")
    u.add_argument("name")
    u.add_argument("--desktop", type=int, choices=range(1, 11), metavar="1-10", default=1)
    o = sub.add_parser("open", help="open the app, and add a shared look file if you give one")
    o.add_argument("file", nargs="?")
    sub.add_parser("install", help="add Switcheroo to the app menu")
    a = sub.add_parser("apply", help="apply a look")
    a.add_argument("look")
    a.add_argument("--dark", action="store_true")
    a.add_argument("--auto", action="store_true", help="dark at night, light by day")
    a.add_argument("--dark-from", metavar="TIME", help="with --auto: a time such as 19:30 instead of sunset")
    a.add_argument("--dark-until", metavar="TIME", help="with --auto: a time such as 7:00 instead of sunrise")
    a.add_argument("--accent", help="color such as #3a7bd5")
    a.add_argument("--shade", type=int, default=0, help="-100 darker to 100 lighter")
    a.add_argument("--tint", type=int, default=0, help="0 neutral to 100 tinted")
    a.add_argument("--picture", metavar="FILE", help="your own wallpaper")
    a.add_argument("--dock", type=int, help="dock thickness in percent, 50 to 130")
    a.add_argument("--edge", choices=EDGES, help="which side of the screen the taskbar is on")
    a.add_argument("--icons", choices=ALIGNS, help="where its icons are")
    a.add_argument("--hide", action=argparse.BooleanOptionalAction, help="hide the taskbar until you point at it")
    a.add_argument("--desktop", type=int, choices=range(1, 11), metavar="1-10", default=1)
    args = parser.parse_args()
    if args.command in (None, "open"):
        from .app import main as window
        return window(getattr(args, "file", None))
    if args.command == "saved":
        from . import saved
        for item in saved.load():
            print(item.name)
        return 0
    if args.command == "history":
        from . import history
        for n, past in enumerate(history.load(), 1):
            print(f"{n:3}  until {past.until:%Y-%m-%d %H:%M}  {past.name}")
        return 0
    if args.command == "watch":
        from .watch import main as watch
        return watch()
    if args.command == "tray":
        from . import engine
        if args.off:
            engine.set_tray(False)
            return 0
        if not engine.tray_on():
            engine.set_tray(True)   # starts this command again, on its own
            return 0
        from .tray import main as tray
        return tray()
    if args.command == "install":
        from .engine import DATA, PROJECT, write
        entry = DATA / "applications/switcheroo.desktop"
        write(entry, desktop_entry(f'"{PROJECT / "switcheroo.sh"}"', PROJECT / "switcheroo/icon.svg"))
        print(f"Added to the app menu: {entry}")
        return 0
    from PyQt6.QtGui import QGuiApplication
    from . import daylight, engine
    from .looks import DOCK_MAX, DOCK_MIN, Choice
    app = QGuiApplication(sys.argv[:1])   # needed to paint wallpapers
    try:
        if args.command in ("apply", "use"):
            if engine.wrong_desktop():
                raise engine.SwitcherooError(engine.wrong_desktop())
        if args.command == "use":
            from . import saved
            item = saved.find(args.name)
            if not item:
                raise ValueError(f"You have no saved look called {args.name}. See them with: switcheroo saved")
            state = engine.load_state()
            state["desktops"] += [None] * (args.desktop - len(state["desktops"]))
            state["desktops"][args.desktop - 1] = asdict(item.choice)
            if args.desktop == 1:
                state["options"]["dock"] = item.dock
            problems = engine.apply(state, print)
        elif args.command == "apply":
            from . import pictures
            state = engine.load_state()
            state["desktops"] += [None] * (args.desktop - len(state["desktops"]))
            state["desktops"][args.desktop - 1] = asdict(Choice(
                args.look, "dark" if args.dark else "light", args.accent, args.shade, args.tint, args.auto,
                pictures.keep(args.picture) if args.picture else None))
            if bool(args.dark_from) != bool(args.dark_until):
                raise ValueError("Use --dark-from and --dark-until together")
            if args.dark_from:
                state["options"].update(schedule="times", dark_from=args.dark_from, dark_until=args.dark_until)
                daylight.dark_hours(state["options"])   # raises an error unless both are times
            elif args.auto:
                state["options"]["schedule"] = "sun"
            if args.dock is not None:
                state["options"]["dock"] = max(DOCK_MIN, min(DOCK_MAX, args.dock))
            for key, value in (("edge", args.edge), ("align", args.icons), ("hide", args.hide)):
                if value is not None:
                    state["options"][key] = value
            problems = engine.apply(state, print)
        elif args.command == "back":
            from . import history
            past = history.load()
            if not 1 <= args.number <= len(past):
                raise ValueError("There is no past desktop with that number. See them with: switcheroo history")
            problems = history.go_back(past[args.number - 1], print)
        else:
            problems = (engine.undo if args.command == "undo" else engine.restore_original)(print)
    except (engine.SwitcherooError, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


sys.exit(main())
