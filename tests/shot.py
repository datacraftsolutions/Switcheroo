"""Pictures of the window, without showing it: python3 tests/shot.py out.png "w.kinds.button(2).click()"
The Python after the file name runs first. `w` is the window."""
import sys

import desk   # noqa: F401  (first, so the real home is never used)
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
from switcheroo import app, engine, history, saved   # noqa: F401
from switcheroo.looks import Choice   # noqa: F401

qt = QApplication(sys.argv[:1])
qt.setStyle("Fusion")
desk.some_history()
w = app.Window()
w.resize(1120, 820)
w.show()
exec(sys.argv[2] if len(sys.argv) > 2 else "")
QTimer.singleShot(400, lambda: (w.grab().save(sys.argv[1]), qt.quit()))
qt.exec()
