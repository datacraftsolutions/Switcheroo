"""Run with: python3 -m unittest discover tests"""
import itertools
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.TemporaryDirectory()   # never the real home
os.environ["XDG_CONFIG_HOME"], os.environ["XDG_DATA_HOME"] = TMP.name + "/config", TMP.name + "/data"

from switcheroo import engine, generate   # noqa: E402
from switcheroo.color import contrast, from_oklab, oklab, rgb   # noqa: E402
from switcheroo.looks import LOOKS, Choice, dock_height, palette   # noqa: E402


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
            script = engine.panel_script(dict(look.panel, drawer=look.id, dark=False))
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

    def test_wrong_desktop_is_explained(self):
        def check(**env):
            with mock.patch.dict(os.environ, env):
                return engine.wrong_desktop()
        self.assertIsNone(check(XDG_CURRENT_DESKTOP="KDE", KDE_SESSION_VERSION="6"))
        self.assertIn("GNOME", check(XDG_CURRENT_DESKTOP="ubuntu:GNOME", KDE_SESSION_VERSION=""))
        self.assertIn("version 5", check(XDG_CURRENT_DESKTOP="KDE", KDE_SESSION_VERSION="5"))

    def test_drawer_is_installed_and_updated(self):
        target = engine.DATA / "plasma/plasmoids/org.switcheroo.drawer"
        engine.install_drawer()
        self.assertTrue((target / "metadata.json").is_file())
        (target / "contents/ui/main.qml").write_text("old")
        engine.install_drawer()
        self.assertEqual((target / "contents/ui/main.qml").read_bytes(),
                         (ROOT / "switcheroo/drawer/contents/ui/main.qml").read_bytes())

    def test_app_overrides_are_found(self):
        engine.CONFIG.mkdir(parents=True, exist_ok=True)
        (engine.CONFIG / "harunarc").write_text("[Other]\nColorScheme=x\n[UiSettings]\nA=1\nColorScheme=Old\n")
        (engine.CONFIG / "plainrc").write_text("[UiSettings]\nA=1\n[Other]\nColorScheme=x\n")
        self.assertEqual(engine._app_overrides(), ["harunarc"])


if __name__ == "__main__":
    unittest.main()
