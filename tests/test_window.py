"""The window, used the way a person does: every click and key is a real event sent to the widget."""
import json
import os
import unittest
from dataclasses import asdict
from unittest import mock

import test_switcheroo   # noqa: F401  (sets up the throwaway home)
import desk
from PyQt6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PyQt6.QtGui import QImage, QPainter, QWheelEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from switcheroo import app, engine, history, pictures, saved, tabs, tray
from switcheroo.color import contrast, rgb
from switcheroo.art import paint_desktop
from switcheroo.looks import ALIGNS, EDGES, LOOKS, Choice, palette, taskbar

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
        self.click(w.sides.button(2))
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


class TrayIcon(WindowCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(engine, "background")   # no background programs from tests
        self.background = patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(lambda: engine.TRAY.unlink(missing_ok=True))

    def tray(self):
        engine.set_tray(True)
        t = tray.Tray()
        self.addCleanup(t.deleteLater)
        return t

    def choose(self, menu, text):
        menu.popup(QPoint(0, 0))
        self.assertTrue(QTest.qWaitForWindowExposed(menu))
        action = next(a for a in menu.actions() if a.text() == text)
        self.assertTrue(action.isEnabled())
        QTest.mouseClick(menu, Qt.MouseButton.LeftButton, pos=menu.actionGeometry(action).center())
        QT.processEvents()

    def texts(self, t, checked=False):
        return [a.text() for a in t.menu.actions() if not a.isSeparator() and (a.isChecked() or not checked)]

    def pick(self, t, text):
        with mock.patch.object(engine, "apply", side_effect=lambda state, say: engine.save_state(state)) as apply:
            self.choose(t.menu, text)
            self.finish(t)
        return apply.call_args[0][0]

    def test_menu(self):
        engine.save_state(dict(engine.load_state()))
        saved.save("Work & play", Choice("ubuntu", "dark", tint=20), 80)
        t = self.tray()
        self.assertEqual(self.texts(t, checked=True), ["Light"])
        state = self.pick(t, "Dark")
        self.assertEqual((state["desktops"][0]["look"], state["desktops"][0]["mode"]), ("win11", "dark"))
        self.assertEqual(self.texts(t, checked=True), ["Dark"])
        state = self.pick(t, "Work && play")
        self.assertEqual((state["desktops"][0]["look"], state["options"]["dock"]), ("ubuntu", 80))
        self.assertEqual(self.texts(t, checked=True), ["Dark", "Work && play"])

    def test_changes_the_desktop_on_screen(self):
        engine.save_state(dict(engine.load_state(), desktops=[asdict(Choice("win10")), asdict(Choice("macos"))]))
        with mock.patch.object(engine, "current_desktop", return_value=1):
            state = self.pick(self.tray(), "Dark")
        self.assertEqual([d["mode"] for d in state["desktops"]], ["light", "dark"])

    def test_before_any_look(self):
        t = self.tray()
        self.assertEqual([a.isEnabled() for a in t.menu.actions() if a.text() in ("Light", "Dark", "Auto", "Undo last change")],
                         [False] * 4)

    def test_failure_is_shown(self):
        engine.save_state(engine.load_state())
        t = self.tray()
        with mock.patch.object(engine, "apply", side_effect=engine.SwitcherooError("No luck")), \
                mock.patch.object(t.icon, "showMessage") as message:
            self.choose(t.menu, "Dark")
            self.finish(t)
        self.assertEqual(message.call_args[0][:2], ("Not applied", "No luck"))
        self.assertIn("Dark", self.texts(t))
        self.assertTrue(t.menu.actions()[0].isEnabled())
        desk.some_history()
        t.fill()
        with mock.patch.object(engine, "undo", return_value=[]) as undo:
            self.choose(t.menu, "Undo last change")
            self.finish(t)
        self.assertTrue(undo.called)

    def test_turning_it_on_and_off(self):
        w = self.open()
        menu = w.more.menu()
        self.choose(menu, "Show in the system tray")
        self.assertTrue(engine.tray_on())
        self.background.assert_called_once_with("tray")
        t = tray.Tray()
        self.addCleanup(t.deleteLater)
        with mock.patch.object(tray.QApplication, "quit") as leave:
            self.choose(t.menu, "Remove this icon")
            self.assertTrue(leave.called)
        self.assertFalse(engine.tray_on())
        self.assertNotIn(str(engine.TRAY.name), str(engine.CONFIG_FILES))   # undo does not bring it back

    def test_open_window_keeps_up(self):
        w = self.open()
        engine.save_state(dict(w.state, desktops=[asdict(Choice("ipad")), None]))
        with mock.patch.object(w, "isActiveWindow", return_value=True):
            QT.sendEvent(w, QEvent(QEvent.Type.ActivationChange))
            self.assertEqual(w.choice.look, "ipad")
            self.click(w.looks.button(3))
            engine.save_state(dict(w.state, desktops=[asdict(Choice("win10")), None]))
            QT.sendEvent(w, QEvent(QEvent.Type.ActivationChange))
            self.assertEqual(w.choice.look, "macos")   # picked here and not applied yet


class Taskbar(WindowCase):
    def test_picking_a_place(self):
        w = self.open()
        self.click(w.sides.button(1))
        before = w.preview.grab().toImage()
        w.edge.setFocus()
        QTest.keyClick(w.edge, Qt.Key.Key_L)   # Left
        self.assertEqual(w.state["options"]["edge"], "left")
        self.assertNotEqual(w.preview.grab().toImage(), before)
        self.tick(w.hide_bar)
        self.assertTrue(w.state["options"]["hide"])
        engine.save_state(w.state)
        self.assertEqual(engine.load_state()["options"], w.state["options"])
        self.assertFalse(w.bar_note.isVisible())
        self.click(w.sides.button(2))
        self.tick(w.options["panel"])
        self.assertFalse(w.edge.isEnabled() or w.align.isEnabled() or w.hide_bar.isEnabled())
        self.click(w.sides.button(1))
        self.assertIn("Also change", w.bar_note.text())

    def test_no_second_bar_at_the_top(self):
        w = self.open()
        self.click(w.sides.button(1))
        w.edge.setFocus()
        QTest.keyClick(w.edge, Qt.Key.Key_T)
        self.assertEqual(w.state["options"]["edge"], "top")
        self.assertEqual(w.preview.spec["location"], "top")
        self.click(w.looks.button(3))   # macOS has its menu bar there
        self.assertEqual((w.preview.spec["location"], w.edge.currentText()), ("bottom", "As in the look"))
        self.click(w.looks.button(1))   # and the choice is still there for the others
        self.assertEqual((w.preview.spec["location"], w.edge.currentText()), ("top", "Top"))

    def test_scrolling_past_changes_nothing(self):
        w = self.open()
        self.click(w.sides.button(1))
        spot = QPointF(w.edge.rect().center())
        QT.sendEvent(w.edge, QWheelEvent(spot, QPointF(w.edge.mapToGlobal(spot.toPoint())), QPoint(), QPoint(0, -120),
                                         Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                         Qt.ScrollPhase.NoScrollPhase, False))
        self.assertEqual(w.state["options"]["edge"], "look")

    def test_every_combination_draws(self):
        for look in LOOKS:
            own = taskbar(look)
            self.assertEqual((own["location"], own["centered"], own["hide"]),
                             (look.panel["location"], look.panel["centered"], False))
            for edge in EDGES:
                for align in ALIGNS:
                    spec = taskbar(look, dict(edge=edge, align=align, hide=True, dock=50))
                    self.assertGreaterEqual(spec["height"], 24)
                    for drawer in (False, True):
                        img = QImage(320, 200, QImage.Format.Format_RGB32)
                        p = QPainter(img)
                        paint_desktop(p, QRectF(0, 0, 320, 200), look, palette(Choice(look.id)), spec=spec, drawer=drawer)
                        p.end()

    def test_unknown_places_are_ignored(self):
        engine.save_state(dict(engine.load_state(), options=dict(engine.DEFAULT_OPTIONS, edge="middle", align=3, dock=70)))
        options = engine.load_state()["options"]
        self.assertEqual((options["edge"], options["align"], options["dock"]), ("look", "look", 70))


class EveryDesktop(WindowCase):
    def setUp(self):
        super().setUp()
        self.real = 2
        patch = mock.patch.object(engine, "desktop_count", side_effect=lambda: self.real)
        patch.start()
        self.addCleanup(patch.stop)

    def names(self, w):
        return [b.text() for b in w.tabs.buttons() if b.isVisible()]

    def test_a_third_desktop(self):
        self.real = 3
        w = self.open()
        self.assertEqual(self.names(w), ["Desktop 1", "Desktop 2", "Desktop 3"])
        self.click(w.tabs.button(2))
        self.assertFalse(w.looks.button(3).isEnabled())   # follows Desktop 1 until asked
        self.tick(w.second)
        self.click(w.looks.button(3))
        self.assertEqual([d and d["look"] for d in w.state["desktops"]], ["win11", None, "macos"])
        self.click(w.tabs.button(1))
        self.assertEqual((w.choice.look, w.second.isChecked()), ("win11", False))
        self.click(w.tabs.button(2))
        self.tick(w.second)
        self.assertEqual(w.state["desktops"][1:], [None])

    def test_adding(self):
        w = self.open()
        self.assertIs(w.focusWidget(), w)   # so Space does not add one by accident
        QTest.keyClick(w, Qt.Key.Key_Tab)
        self.assertIs(w.focusWidget(), w.tabs.button(0))
        self.click(w.add_tab)
        self.click(w.looks.button(4))
        self.click(w.add_tab)
        self.assertEqual(self.names(w), ["1", "2", "3", "4"])
        self.assertEqual([d and d["look"] for d in w.state["desktops"]], ["win11", None, "ipad", "win11"])
        for _ in range(6):
            self.click(w.add_tab)
        self.assertFalse(w.add_tab.isVisible())
        self.assertLessEqual(w.minimumSizeHint().width(), 1120)
        with mock.patch.object(engine, "apply", side_effect=lambda state, say: engine.save_state(state)):
            self.click(w.go)
            self.finish(w)
        self.assertEqual(len(engine.load_state()["desktops"]), 10)

    def test_going_back_to_fewer(self):
        engine.save_state(dict(engine.load_state(), desktops=[asdict(Choice("win10")), None, asdict(Choice("macos"))]))
        w = self.open()
        self.click(w.tabs.button(2))
        w.take(dict(engine.load_state(), desktops=[asdict(Choice("win10")), None]))
        w.refresh()
        self.assertEqual((len(self.names(w)), w.tab), (2, 1))

    def test_old_and_odd_files(self):
        one, two = asdict(Choice("win10")), asdict(Choice("macos"))
        engine.save_state(engine.load_state())
        for old, want in (([one, None], [one, None]), ([one, two], [one, two]), ([one], [one, None]),
                          ([one, None, None, None], [one, None]), ([one] * 30, [one] * 10)):
            engine.STATE.write_text(json.dumps({"desktops": old, "options": {}}))
            self.assertEqual(engine.load_state()["desktops"], want)
        state = {"desktops": [one, None, two], "options": engine.DEFAULT_OPTIONS}
        self.assertEqual([engine.choice_for(state, i).look for i in range(5)], ["win10", "win10", "macos", "win10", "win10"])
        self.assertTrue(engine.needs_watcher(state))


class Design(WindowCase):
    def test_every_page_fits_without_scrolling(self):
        w = self.open()
        bar = w.side_controls.parent().parent().verticalScrollBar()
        for look in w.looks.buttons():
            self.click(look)
            for page in w.sides.buttons():
                self.click(page)
                self.assertEqual(bar.maximum(), 0, f"{look.name} {page.text()}")

    def test_picked_tabs_can_be_read(self):
        for look in LOOKS:
            for mode in ("light", "dark"):
                for accent in (None, "#ffff00", "#000000", "#cf4a8b"):
                    s = tabs.parts(look.id, palette(Choice(look.id, mode, accent)))
                    self.assertGreaterEqual(contrast(s["ink"], s["on"]), 4.4, f"{look.id} {mode} {accent}")

    def test_arrow_keys_move_between_tabs(self):
        w = self.open()
        w.kinds.button(0).setFocus(Qt.FocusReason.TabFocusReason)
        QTest.keyClick(w.kinds.button(0), Qt.Key.Key_Right)
        QT.processEvents()
        self.assertEqual((w.kinds.checkedId(), w.pages.currentWidget()), (1, w.empty))


if __name__ == "__main__":
    unittest.main()
