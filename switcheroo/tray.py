"""The icon in the system tray: switch looks without opening the window."""
import sys
from dataclasses import asdict
from pathlib import Path

from PyQt6.QtCore import QFileSystemWatcher, QObject, QTimer
from PyQt6.QtDBus import QDBusConnection
from PyQt6.QtGui import QActionGroup, QIcon
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import engine, saved
from .app import Worker
from .looks import BY_ID, Choice

MODES = (("Light", dict(mode="light", auto=False)), ("Dark", dict(mode="dark", auto=False)), ("Auto", dict(auto=True)))


class Tray(QObject):
    def __init__(self):
        super().__init__()
        self.worker, self.waited = None, 0
        self.menu = QMenu()
        self.icon = QSystemTrayIcon(QIcon.fromTheme("switcheroo", QIcon(str(Path(__file__).with_name("icon.svg")))), self)
        self.icon.setContextMenu(self.menu)
        self.icon.activated.connect(self.clicked)
        self.later = QTimer(self, singleShot=True, interval=300)   # files change several at a time
        self.later.timeout.connect(self.files_changed)
        for folder in (engine.STATE.parent, saved.SAVED.parent, engine.SNAPSHOTS, engine.TRAY.parent):
            folder.mkdir(parents=True, exist_ok=True)
        self.files = QFileSystemWatcher([str(f) for f in (engine.STATE.parent, saved.SAVED.parent, engine.SNAPSHOTS,
                                                          engine.TRAY.parent)], self)
        self.files.directoryChanged.connect(lambda: self.later.start())
        self.fill()
        self.begin()

    def begin(self):
        """After logging in, wait up to a minute for the tray to be there."""
        if QSystemTrayIcon.isSystemTrayAvailable() or self.waited >= 60:
            self.icon.show()
        else:
            self.waited += 1
            QTimer.singleShot(1000, self.begin)

    def files_changed(self):
        if self.worker:
            return
        if engine.tray_on():
            self.fill()
        else:
            QApplication.quit()

    def clicked(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open()

    # --- The menu

    def place(self, state):
        """Which desktop to change: the one on screen if it has its own look, and otherwise the first."""
        index = engine.current_desktop()
        return index if index < len(state["desktops"]) and state["desktops"][index] else 0

    def fill(self):
        self.menu.clear()
        state = engine.load_state()
        used = engine.STATE.is_file()   # otherwise the desktop is not Switcheroo's, and there is no look to turn dark
        index = self.place(state)
        choice = engine.choice_for(state, index)
        dock = state["options"]["dock"] if index == 0 else None

        modes = QActionGroup(self.menu)
        now = 2 if choice.auto else 1 if choice.mode == "dark" else 0
        for i, (name, change) in enumerate(MODES):
            a = self.menu.addAction(name, lambda c=change, n=name: self.change_mode(c, n))
            a.setCheckable(True)
            a.setChecked(used and i == now)
            a.setEnabled(used)
            modes.addAction(a)
        items = saved.load()
        if items:
            self.menu.addSection("Saved looks")
            looks = QActionGroup(self.menu)
            looks.setExclusionPolicy(QActionGroup.ExclusionPolicy.ExclusiveOptional)
            for item in items:
                a = self.menu.addAction(item.name.replace("&", "&&"), lambda i=item: self.use(i))
                a.setCheckable(True)
                a.setChecked(used and item.same_as(choice, dock))
                looks.addAction(a)
        self.menu.addSeparator()
        self.menu.addAction("Undo last change", self.undo).setEnabled(bool(engine.snapshots()))
        self.menu.addAction("Open Switcheroo", self.open)
        self.menu.addSeparator()
        self.menu.addAction("Remove this icon", self.remove)
        self.icon.setToolTip(f"Switcheroo: {BY_ID[choice.look].name}" if used else "Switcheroo")

    # --- What it does

    def change_mode(self, change, name):
        def job(say):
            state = engine.load_state()
            i = self.place(state)
            state["desktops"][i] = asdict(Choice(**dict(state["desktops"][i], **change)))
            return engine.apply(state, say)
        self.start(job, name)

    def use(self, item):
        def job(say):
            state = engine.load_state()
            i = self.place(state)
            state["desktops"][i] = asdict(item.choice)
            if i == 0:   # the dock belongs to Desktop 1
                state["options"]["dock"] = item.dock
            return engine.apply(state, say)
        self.start(job, item.name)

    def undo(self):
        self.start(engine.undo, "the desktop from before")

    def open(self):
        engine.background()

    def remove(self):
        engine.set_tray(False)
        self.files_changed()

    def start(self, job, name):
        if self.worker:
            return
        for a in self.menu.actions():
            a.setEnabled(False)
        self.icon.setToolTip(f"Switcheroo: changing to {name}…")
        self.worker = Worker(job)
        self.worker.finished_with.connect(self.finish)
        self.worker.start()

    def finish(self, problems, error):
        self.worker.wait()
        self.worker = None
        self.files_changed()
        if error or problems:
            self.icon.showMessage("Not applied" if error else "Mostly done", error or problems[0],
                                  QSystemTrayIcon.MessageIcon.Warning)


def main():
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Switcheroo")
    app.setDesktopFileName("switcheroo")
    app.setQuitOnLastWindowClosed(False)
    if not QDBusConnection.sessionBus().registerService("io.github.switcheroo.Tray"):
        return 0   # already running
    if not engine.tray_on():
        return 0
    tray = Tray()   # noqa: F841  (kept while the app runs)
    return app.exec()
