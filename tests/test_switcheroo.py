"""Run with: python3 -m unittest discover tests"""
import itertools
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import unittest
import wave
from unittest import mock
import xml.dom.minidom
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QRectF   # noqa: E402
from PyQt6.QtGui import QGuiApplication, QImage, QPainter   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.TemporaryDirectory()   # never the real home
os.environ["XDG_CONFIG_HOME"], os.environ["XDG_DATA_HOME"] = TMP.name + "/config", TMP.name + "/data"

from switcheroo import chimes, daylight, engine, generate, pointers, saved, windows   # noqa: E402
from switcheroo.art import paint_desktop   # noqa: E402
from switcheroo.color import contrast, from_oklab, oklab, rgb   # noqa: E402
from switcheroo.looks import LOOKS, Choice, dock_height, palette, taskbar   # noqa: E402


class Colors(unittest.TestCase):
    def test_oklab_round_trip(self):
        for h in ("#000000", "#ffffff", "#e95420", "#0078d4", "#3f8f3a"):
            for a, b in zip(rgb(h), rgb(from_oklab(*oklab(h)))):
                self.assertLessEqual(abs(a - b), 1)

    def test_text_is_always_readable(self):
        accents = (None, "#ffff00", "#000000", "#ffffff", "#ff00ff", "#0f8b8d")
        for look, mode, accent, shade, tint in itertools.product(
                LOOKS, ("light", "dark"), accents, (-100, 0, 100), (0, 100)):
            p = palette(Choice(look.id, mode, accent, shade, tint))
            with self.subTest(look=look.id, mode=mode, accent=accent, shade=shade, tint=tint):
                for bg in ("window", "view", "button"):
                    self.assertGreaterEqual(contrast(p["text"], p[bg]), 7)
                self.assertGreaterEqual(contrast(p["title_fg"], p["title"]), 4.5)
                self.assertGreaterEqual(contrast(p["panel_fg"], p["panel"]), 4.5)
                self.assertGreaterEqual(contrast(p["accent_fg"], p["accent"]), 3.5)

    def test_shade_moves_the_right_way(self):
        for look in LOOKS:
            for mode in ("light", "dark"):
                dark, light = (sum(rgb(palette(Choice(look.id, mode, shade=s))["window"])) for s in (-100, 100))
                self.assertLess(dark, light)


class Files(unittest.TestCase):
    def test_svgs_are_valid_and_complete(self):
        for look in LOOKS:
            p = palette(Choice(look.id))
            svg = generate.decoration_svg(look, p)
            xml.dom.minidom.parseString(svg)
            for part in ("top", "topleft", "topright", "left", "right", "center", "bottom", "bottomleft", "bottomright"):
                self.assertIn(f'id="decoration-{part}"', svg)
                self.assertIn(f'id="decoration-inactive-{part}"', svg)
            for kind in ("close", "minimize", "maximize", "restore"):
                xml.dom.minidom.parseString(generate.button_svg(look, p, kind))

    def test_panel_script_has_every_setting_it_uses(self):
        import re
        for look in LOOKS:
            script = engine.panel_script(dict(taskbar(look), drawer=look.id, dark=False))
            spec = json.loads(script.split("\n")[0][len("var spec = "):-1])
            self.assertLessEqual(set(re.findall(r"spec\.(\w+)", script)), set(spec))

    def test_bad_choices_are_refused(self):
        for bad in (dict(look="../x"), dict(mode="blue"), dict(accent="red; }")):
            with self.assertRaises(ValueError):
                Choice(**bad)

    def test_write_does_not_edit_through_a_symlink(self):
        base = Path(TMP.name) / "links"
        base.mkdir()
        (base / "theme.css").write_text("original")
        (base / "gtk.css").symlink_to(base / "theme.css")
        engine.write(base / "gtk.css", "new")
        self.assertEqual((base / "theme.css").read_text(), "original")
        self.assertEqual((base / "gtk.css").read_text(), "new")

    def test_damaged_state_falls_back(self):
        engine.STATE.parent.mkdir(parents=True, exist_ok=True)
        for text in ("{", "[]", json.dumps({"desktops": [{"look": "gone"}, None], "options": {}})):
            engine.STATE.write_text(text)
            self.assertEqual(engine.load_state()["desktops"][0]["look"], "win11")

    def test_dock_thickness_is_kept_in_range(self):
        engine.STATE.parent.mkdir(parents=True, exist_ok=True)
        for saved, want in ((70, 70), (5, 50), (999, 130)):
            engine.STATE.write_text(json.dumps({"desktops": [{"look": "ipad"}, None], "options": {"dock": saved}}))
            self.assertEqual(engine.load_state()["options"]["dock"], want)
        for look in LOOKS:
            self.assertEqual(dock_height(look, 100), look.panel["height"])
            self.assertGreaterEqual(dock_height(look, 50), 24)

    def test_dark_hours(self):
        def dark(clock, **options):
            return daylight.is_dark(dict(engine.DEFAULT_OPTIONS, **options), datetime.fromisoformat(clock).astimezone())
        night = dict(schedule="times", dark_from="19:30", dark_until="06:00")
        self.assertEqual([dark(f"2026-03-01T{t}", **night) for t in ("19:29", "19:30", "23:59", "05:59", "06:00")],
                         [False, True, True, True, False])
        day = dict(schedule="times", dark_from="09:00", dark_until="17:00")
        self.assertEqual([dark(f"2026-03-01T{t}", **day) for t in ("08:59", "12:00", "17:00")], [False, True, False])
        self.assertRaises(ValueError, daylight.minutes, "25:00")

    def test_sunset_comes_from_the_time_zone(self):
        def hours(zone, day):
            with mock.patch.dict(os.environ, TZ=zone):
                return daylight.dark_hours(engine.DEFAULT_OPTIONS,
                                           datetime.fromisoformat(day + "T12:00").replace(tzinfo=ZoneInfo(zone)))
        start, end = hours("Europe/London", "2026-06-21")   # 21:21 and 04:43
        self.assertLess(abs(start - 1281) + abs(end - 283), 6)
        self.assertIsNone(hours("Arctic/Longyearbyen", "2026-06-21"))
        self.assertEqual(hours("Etc/UTC", "2026-06-21"), (daylight.DUSK, daylight.DAWN))

    def test_auto_follows_the_clock_on_each_desktop(self):
        state = {"desktops": [engine.asdict(Choice("win11", auto=True)), engine.asdict(Choice("macos", "light"))],
                 "options": engine.DEFAULT_OPTIONS}
        with mock.patch.object(daylight, "is_dark", return_value=True):
            self.assertEqual([engine.choice_for(state, i).mode for i in range(3)], ["dark", "light", "dark"])
        self.assertEqual(Choice("win11", auto=True).key, Choice("win11").key)
        self.assertTrue(engine.needs_watcher(state))

    def test_only_one_change_at_a_time(self):
        with engine.lock() as mine, engine.lock(wait=False) as other:
            self.assertEqual((mine, other), (True, False))

    def test_saved_looks(self):
        mine = Choice("macos", "dark", "#3a7bd5", -20, 30)
        saved.save("  Night\nwork ", mine, 70)
        self.assertEqual([(i.name, i.choice, i.dock) for i in saved.load()], [("Night work", mine, 70)])
        saved.save("night WORK", Choice("win10"), 100)   # same name replaces
        self.assertEqual(len(saved.load()), 1)
        saved.save("Day", Choice("win11", auto=True), 100)
        self.assertRaises(engine.SwitcherooError, saved.rename, "Day", "Night work")
        self.assertRaises(engine.SwitcherooError, saved.save, "  ", mine, 100)
        self.assertTrue(saved.find("day").same_as(Choice("win11", "dark", auto=True), 100))
        saved.delete("night WORK")
        self.assertEqual([i.name for i in saved.load()], ["Day"])
        saved.SAVED.write_text("{broken")
        saved.save("New", mine, 100)
        self.assertEqual(len(saved.load()), 1)
        self.assertEqual(saved.SAVED.with_name("looks-unreadable.json").read_text(), "{broken")
        saved.delete("New")

    def test_shared_files(self):
        folder = Path(TMP.name)
        item = saved.save("Café / late", Choice("popos", "dark", tint=40), 90)
        path = saved.export_to(item, folder / "shared")
        self.assertEqual(path.name, "shared.switcheroo")
        self.assertEqual(saved.import_from(path).name, "Café / late")   # already there
        self.assertEqual(len(saved.load()), 1)
        saved.save("Café / late", Choice("win10"), 100)
        self.assertEqual(saved.import_from(path).name, "Café / late 2")
        good = json.loads(path.read_text())
        bad = folder / "bad.switcheroo"
        for text in ("", "[]", "{}", "nonsense", "[" * 50000, "x" * 70000, *(json.dumps(dict(good, **change)) for change in (
                dict(look="../../etc"), dict(look=["a"]), dict(mode="x"), dict(accent="url(x)"), dict(accent=5),
                dict(shade=float("inf")), dict(shade="a"), dict(name=""), dict(name=7), dict(dock=None)))):
            bad.write_text(text)
            self.assertRaises(engine.SwitcherooError, saved.import_from, bad)
        bad.write_bytes(b"\xff\xfe\x00")
        self.assertRaises(engine.SwitcherooError, saved.import_from, bad)
        self.assertRaises(engine.SwitcherooError, saved.import_from, folder / "missing")
        self.assertEqual(len(saved.load()), 2)

    def test_pointers(self):
        app = QGuiApplication.instance() or QGuiApplication(["test"])
        self.assertEqual(set(pointers.STYLES), {look.id for look in LOOKS})
        every = [n for names in pointers.ALIASES.values() for n in names.split()]
        self.assertEqual(len(every), len(set(every)))
        for look in LOOKS:
            artist = pointers.Artist(look.id, look.accent)
            for name in pointers.NAMES:
                img, (x, y) = pointers.picture(artist, name, 48, .5)
                self.assertTrue(0 <= x < img.width() and 0 <= y < img.height())
                edge = [img.pixelColor(i, j).alpha() for k in range(img.width())
                        for i, j in ((k, 0), (0, k), (k, img.height() - 1), (img.width() - 1, k))]
                self.assertEqual(max(edge), 0, f"{look.id} {name} is cut off")
        data = pointers.xcursor(pointers.Artist("win11", "#0078d4"), "default")
        self.assertEqual(data[:4], b"Xcur")
        kind, size, at = struct.unpack_from("<3I", data, 16)
        self.assertEqual(struct.unpack_from("<4I", data, at), (36, 0xFFFD0002, size, 1))
        del app

    def test_sounds(self):
        self.assertEqual(set(chimes.VOICES), {look.id for look in LOOKS})
        self.assertTrue(set(chimes.ALIASES.values()) <= set(chimes.EVENTS))
        for look in LOOKS:
            data = chimes.samples(look.id, "dialog-error")
            self.assertTrue(.1 < max(map(abs, data)) <= .51)
            self.assertLess(abs(data[0]) + abs(data[-1]), .01)   # no clicks
        folder = Path(TMP.name) / "sounds"
        chimes.save_theme("macos", folder, "Test")
        with wave.open(str(folder / "stereo/bell-window-system.wav")) as f:
            self.assertEqual((f.getframerate(), f.getsampwidth()), (44100, 2))

    def test_preview_shows_each_drawer(self):
        app = QGuiApplication.instance() or QGuiApplication(["test"])
        for look in LOOKS:
            for mode in ("light", "dark"):
                pictures = []
                for drawer in (False, True):
                    img = QImage(480, 300, QImage.Format.Format_RGB32)
                    img.fill(0)
                    p = QPainter(img)
                    paint_desktop(p, QRectF(0, 0, 480, 300), look, palette(Choice(look.id, mode)), drawer=drawer)
                    p.end()
                    pictures.append(img)
                self.assertNotEqual(*pictures)
        del app

    @unittest.skipUnless(shutil.which("kwriteconfig6"), "needs KDE")
    def test_empty_setting_is_not_a_missing_one(self):
        engine.CONFIG.mkdir(parents=True, exist_ok=True)
        file = engine.CONFIG / "kwinrc"
        engine.kwrite("kwinrc", "org.kde.kdecoration2", "ButtonsOnRight", "")   # macOS: all buttons on the left
        self.assertIn("ButtonsOnRight=\n", file.read_text())
        engine.kdelete("kwinrc", "org.kde.kdecoration2", "ButtonsOnRight")
        self.assertNotIn("ButtonsOnRight", file.read_text())

    def test_window_behavior(self):
        self.assertEqual(set(windows.BEHAVIOR), {look.id for look in LOOKS})
        keys = [{(g, k) for g, k, _ in windows.settings(look.id)} for look in LOOKS]
        self.assertTrue(all(k == keys[0] for k in keys))   # so no look leaves something behind
        for look in LOOKS:
            self.assertTrue(all(isinstance(v, str) and v for _, _, v in windows.settings(look.id)))
        for name in windows.SCRIPTS:
            folder = ROOT / "switcheroo/kwin" / name
            self.assertEqual(json.loads((folder / "metadata.json").read_text())["KPlugin"]["Id"], name)

    def test_drawer_has_its_own_symbols(self):
        ui = ROOT / "switcheroo/drawer/contents/ui"
        text = "".join(f.read_text() for f in ui.glob("*.qml"))
        self.assertNotIn("start-here", text)   # icon sets put other systems' logos there
        for name in re.findall(r'(?:symbol|name): "([a-z]+)"', text):
            self.assertTrue((ui / f"symbols/switcheroo-{name}.svg").is_file(), name)

    def test_menu_text_can_be_read_on_the_window(self):
        for look in LOOKS:
            for mode in ("light", "dark"):
                for accent in (None, "#1f6fd6", "#e0662a", "#8a8a2c"):
                    p = palette(Choice(look.id, mode, accent))
                    text = generate.color_scheme(p, "x", "X")
                    for part in re.findall(r"\[Colors:Header\](?:\[Inactive\])?\n(.*?)\n\n", text, re.S):
                        fg = re.search(r"ForegroundNormal=(\d+),(\d+),(\d+)", part)
                        self.assertGreaterEqual(contrast("#%02x%02x%02x" % tuple(map(int, fg.groups())), p["window"]), 4,
                                                f"{look.id} {mode} {accent}")

    def test_wrong_desktop_is_explained(self):
        def check(**env):
            with mock.patch.dict(os.environ, env):
                return engine.wrong_desktop()
        self.assertIsNone(check(XDG_CURRENT_DESKTOP="KDE", KDE_SESSION_VERSION="6"))
        self.assertIn("GNOME", check(XDG_CURRENT_DESKTOP="ubuntu:GNOME", KDE_SESSION_VERSION=""))
        self.assertIn("version 5", check(XDG_CURRENT_DESKTOP="KDE", KDE_SESSION_VERSION="5"))

    def test_drawer_is_installed_and_updated(self):
        target = engine.DATA / "plasma/plasmoids/org.switcheroo.drawer"
        self.assertFalse(engine.install_drawer())   # the first one needs no restart
        self.assertTrue((target / "metadata.json").is_file())
        (target / "contents/ui/main.qml").write_text("old")
        self.assertTrue(engine.install_drawer())    # an older one was replaced, so Plasma has to restart
        self.assertFalse(engine.install_drawer())   # nothing new
        self.assertEqual((target / "contents/ui/main.qml").read_bytes(),
                         (ROOT / "switcheroo/drawer/contents/ui/main.qml").read_bytes())

    def test_app_overrides_are_found(self):
        engine.CONFIG.mkdir(parents=True, exist_ok=True)
        (engine.CONFIG / "harunarc").write_text("[Other]\nColorScheme=x\n[UiSettings]\nA=1\nColorScheme=Old\n")
        (engine.CONFIG / "plainrc").write_text("[UiSettings]\nA=1\n[Other]\nColorScheme=x\n")
        self.assertEqual(engine._app_overrides(), ["harunarc"])


if __name__ == "__main__":
    unittest.main()
