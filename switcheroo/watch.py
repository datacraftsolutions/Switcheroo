"""Changes the look when you move between virtual desktops, and when day turns to night."""
import sys

from PyQt6.QtCore import QFileSystemWatcher, QObject, QTimer, pyqtSlot
from PyQt6.QtDBus import QDBusConnection
from PyQt6.QtGui import QGuiApplication

from . import engine


class Watcher(QObject):
    def __init__(self):
        super().__init__()
        self.moved = False    # the desktop changed since the last check
        self.tried = None     # a look that could not be shown, so it is not tried every minute
        self.waited = 0
        self.timer = QTimer(self, singleShot=True, interval=250)   # skip desktops only passed through
        self.timer.timeout.connect(self.update)
        self.minute = QTimer(self, interval=60_000)
        self.minute.timeout.connect(self.update)
        bus = QDBusConnection.sessionBus()
        bus.connect("org.kde.KWin", "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager",
                    "currentChanged", self.changed)
        self.files = QFileSystemWatcher([str(engine.STATE.parent)], self)
        self.files.directoryChanged.connect(self.state_changed)
        self.begin()

    def begin(self):
        """After logging in, wait up to a minute for the taskbar to be there."""
        ready = QDBusConnection.sessionBus().interface().isServiceRegistered("org.kde.plasmashell").value()
        if not ready and self.waited < 60:
            self.waited += 1
            QTimer.singleShot(1000, self.begin)
            return
        self.minute.start()
        self.timer.start()

    @pyqtSlot(str)
    def changed(self, _desktop):
        self.moved = True
        self.timer.start()

    def state_changed(self):
        self.tried = None
        if engine.needs_watcher(engine.load_state()):
            self.timer.start()
        else:
            QGuiApplication.quit()

    def update(self):
        with engine.lock(wait=False) as free:
            if not free:   # the app is changing the desktop right now
                self.timer.start(2000)
                return
            self.timer.setInterval(250)
            state = engine.load_state()
            choice = engine.choice_for(state, engine.current_desktop())
            on_screen = engine.kread("kdeglobals", "General", "ColorScheme")
            moved, self.moved = self.moved, False
            if on_screen == choice.key:
                self.tried = None
                return
            # Colors picked in System Settings stay until you move to another desktop.
            if not moved and (choice.key == self.tried or not on_screen.startswith("switcheroo-")):
                return
            self.tried = choice.key
            for problem in engine.show(choice, state["options"], include_panel=False):
                print(problem, file=sys.stderr)


def main():
    app = QGuiApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    if not QDBusConnection.sessionBus().registerService("io.github.switcheroo.Watcher"):
        return 0   # already running
    if not engine.needs_watcher(engine.load_state()):
        return 0
    watcher = Watcher()
    return app.exec()
