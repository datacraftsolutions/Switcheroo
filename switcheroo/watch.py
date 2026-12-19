"""Changes the look when you move between virtual desktops."""
import sys

from PyQt6.QtCore import QFileSystemWatcher, QObject, QTimer, pyqtSlot
from PyQt6.QtDBus import QDBusConnection
from PyQt6.QtGui import QGuiApplication

from . import engine


class Watcher(QObject):
    def __init__(self):
        super().__init__()
        self.timer = QTimer(self, singleShot=True, interval=250)   # skip desktops only passed through
        self.timer.timeout.connect(self.update)
        self.shown = engine.choice_for(engine.load_state(), engine.current_desktop()).key
        QDBusConnection.sessionBus().connect(
            "org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager",
            "currentChanged", self.changed)
        self.files = QFileSystemWatcher([str(engine.STATE.parent)], self)
        self.files.directoryChanged.connect(self.state_changed)

    @pyqtSlot(str)
    def changed(self, _desktop):
        self.timer.start()

    def state_changed(self):
        state = engine.load_state()
        if not state["desktops"][1]:
            QGuiApplication.quit()
        else:   # the app has just shown this one itself
            self.shown = engine.choice_for(state, engine.current_desktop()).key

    def update(self):
        state = engine.load_state()
        choice = engine.choice_for(state, engine.current_desktop())
        if choice.key != self.shown:
            self.shown = choice.key
            for problem in engine.show(choice, state["options"], include_panel=False):
                print(problem, file=sys.stderr)


def main():
    app = QGuiApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    if not QDBusConnection.sessionBus().registerService("io.github.switcheroo.Watcher"):
        return 0   # already running
    if not engine.load_state()["desktops"][1]:
        return 0
    watcher = Watcher()
    return app.exec()
