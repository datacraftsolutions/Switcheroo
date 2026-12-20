"""The window, used the way a person does: every click and key is a real event sent to the widget."""
import json
import os
import unittest
from unittest import mock

import test_switcheroo   # noqa: F401  (sets up the throwaway home)
import desk
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from switcheroo import app, engine, history, pictures, saved
from switcheroo.color import rgb
from switcheroo.looks import Choice

QT = QApplication.instance() or QApplication(["test"])
QT.setStyle("Fusion")


class WindowCase(unittest.TestCase):
    def setUp(self):
        for folder in (engine.SNAPSHOTS, engine.STATE.parent):
            engine.shutil.rmtree(folder, ignore_errors=True)
        saved.SAVED.unlink(missing_ok=True)

    def open(self):
        w = app.Window()
        w.resize(1120, 820)
        w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(w))
        self.addCleanup(w.deleteLater)
        self.addCleanup(w.close)
        return w

    def click(self, widget, at=None):
        QT.processEvents()
        self.assertTrue(widget.isVisible() and widget.isEnabled(), "it cannot be clicked")
        spot = at or widget.rect().center()
        # What is really under the pointer there, so a covered or scrolled-away widget fails the test
        hit = widget.window().childAt(widget.mapTo(widget.window(), spot))
        self.assertIs(hit, widget)
        QTest.mouseClick(widget, Qt.MouseButton.LeftButton, pos=spot)
        QT.processEvents()

    def tick(self, box):
        self.click(box, QPoint(10, box.height() // 2))

    def finish(self, w):
        while w.worker:
            QTest.qWait(10)


class History(WindowCase):
    def test_names(self):
        desk.some_history()
        desk.past("20261219-230000", Choice("win10"), Choice("ipad"))
        (desk.past("20261219-231000") / "snapshot.json").write_text("{")
        items = history.load()
        self.assertEqual([i.name for i in items],
                         ["Windows 10 and iPad", "Pixel Tablet", "Pop!_OS", "Your own desktop", "macOS and Ubuntu",
                          "Windows XP", "Original desktop"])
        self.assertEqual([i.first for i in items], [False] * 6 + [True])

    def test_going_back(self):
        desk.some_history()
        w = self.open()
        self.click(w.kinds.button(2))
        self.assertFalse(w.keep.isVisible())
        self.click(w.pasts.button(1))   # Pop!_OS
        self.assertEqual((w.preview.choice.look, w.preview.choice.accent), ("popos", "#cf4a8b"))
        self.assertEqual(w.go.text(), "Go back to this desktop")
        self.assertFalse(w.dock.isEnabled())
        self.assertEqual(w.choice.look, "win11")   # only looking so far
        with mock.patch.object(engine, "_restore", return_value=[]) as restore:
            self.click(w.go)
            self.finish(w)
        self.assertEqual(restore.call_args[0][0].name, "20261219-120500")
        self.assertEqual(len(w.log_items), 7)      # the desktop from a moment ago was kept
        self.assertEqual(w.go.text(), "Apply look")
        self.assertIn("Pop!_OS is back", w.status.text())

    def test_leaving_the_page_lets_go(self):
        desk.some_history()
        w = self.open()
        self.click(w.kinds.button(2))
        w.pasts.button(0).setFocus()
        QTest.keyClick(w.pasts.button(0), Qt.Key.Key_Space)
        self.assertTrue(w.past)
        self.click(w.kinds.button(0))
        self.assertIsNone(w.past)
        self.assertEqual((w.go.text(), w.preview.choice.look), ("Apply look", "win11"))

    def test_the_picked_one_is_never_tidied_away(self):
        for n in range(engine.KEEP_SNAPSHOTS + 1):
            desk.past(f"20261101-{n:02}0000", Choice("win10"))
        second = engine.snapshots()[1]
        with mock.patch.object(engine, "_restore", side_effect=lambda folder, say: self.assertTrue(folder.exists()) or []):
            engine.go_back(second)
        with mock.patch.object(engine, "_restore"):
            self.assertRaises(engine.SwitcherooError, engine.go_back, engine.SNAPSHOTS / "20200101-000000")

    def test_empty(self):
        w = self.open()
        self.click(w.kinds.button(2))
        self.assertTrue(w.no_log.isVisible())
        self.assertEqual(json.dumps(w.log_items), "[]")


class OwnPicture(WindowCase):
    def choose(self, w, path, button=None):
        with mock.patch.object(app.QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.click(button or w.photo)

    def test_pick_match_and_remove(self):
        w = self.open()
        self.assertFalse(w.match.isVisible())
        before = w.preview.grab().toImage()
        self.choose(w, desk.photo())
        self.assertNotEqual(w.preview.grab().toImage(), before)
        self.assertEqual(w.photo.text(), "Change picture")
        self.click(w.match)
        r, g, b = rgb(w.choice.accent)
        self.assertGreater(r, b)   # the sunset, not the dark hills
        self.assertTrue(w.custom.isChecked())
        self.click(w.looks.button(3))   # the picture goes along to another look
        self.assertEqual(w.choice.look, "macos")
        self.assertTrue(w.choice.picture)
        self.click(w.unphoto)
        self.assertIsNone(w.choice.picture)
        self.assertFalse(w.unphoto.isVisible())

    def test_the_copy_is_what_counts(self):
        path = desk.photo("gone.png")
        name = pictures.keep(path)
        path.unlink()
        self.assertTrue(pictures.find(name))
        choice = Choice("win11", picture=name)
        self.assertNotEqual(choice.key, Choice("win11").key)
        self.assertEqual(Choice("win11").key, "switcheroo-win11-light-1cc01b")   # as in 1.4.4: nothing reapplies itself
        pictures.find(name).unlink()
        self.assertIsNone(pictures.load(name))   # falls back to the look's own

    def test_bad_pictures(self):
        bad = desk.photo().with_name("notes.png")
        bad.write_text("not a picture")
        w = self.open()
        self.choose(w, bad)
        self.assertIn("cannot be used", w.status.text())
        self.assertIsNone(w.choice.picture)
        self.choose(w, desk.photo("grey.png", ("#999999", "#dddddd", "#555555", "#222222")))
        self.click(w.match)
        self.assertIn("no strong color", w.status.text())
        for name in ("../../etc/passwd", "a.png", 5):
            self.assertRaises((ValueError, TypeError), Choice, picture=name)

    def test_off_when_wallpapers_are_not_changed(self):
        w = self.open()
        w.side_controls.parent().parent().ensureWidgetVisible(w.options["wallpaper"])
        self.tick(w.options["wallpaper"])
        self.assertFalse(w.photo.isEnabled())

    def test_saved_but_never_shared(self):
        name = pictures.keep(desk.photo())
        item = saved.save("Lake", Choice("ipad", picture=name), 100)
        self.assertEqual(saved.load()[0].choice.picture, name)
        path = saved.export_to(item, desk.photo().with_name("lake"))
        self.assertNotIn("picture", path.read_text())
        path.write_text(json.dumps(dict(json.loads(path.read_text()), picture=name)))
        self.assertIsNone(saved.import_from(path).choice.picture)

    def test_unused_pictures_are_cleared(self):
        colors = ["#f3a25a", "#c2545c", "#1d4e5f", "#0f2c3a"]
        names = [pictures.keep(desk.photo(f"{n}.png", colors[n:] + colors[:n])) for n in range(4)]
        for name in names[:3]:
            os.utime(pictures.find(name), (0, 0))
        saved.save("Keep", Choice("ipad", picture=names[0]), 100)
        desk.past("20261201-090000", Choice("win10", picture=names[1]))
        engine.clean_generated(engine.load_state())
        self.assertEqual([bool(pictures.find(n)) for n in names], [True, True, False, True])   # the last one is new


if __name__ == "__main__":
    unittest.main()
