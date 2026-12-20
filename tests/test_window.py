"""The window, used the way a person does: every click and key is a real event sent to the widget."""
import json
import unittest
from unittest import mock

import test_switcheroo   # noqa: F401  (sets up the throwaway home)
import desk
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from switcheroo import app, engine, history, saved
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


if __name__ == "__main__":
    unittest.main()
