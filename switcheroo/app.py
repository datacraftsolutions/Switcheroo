"""The Switcheroo window."""
import sys
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime

from PyQt6.QtCore import QDate, QDir, QEvent, QLocale, QPointF, QRectF, QSize, QStandardPaths, Qt, QThread, QTime, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QCheckBox, QColorDialog, QComboBox, QFileDialog, QGridLayout,
                             QHBoxLayout, QInputDialog, QLabel, QMenu, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSlider, QStackedWidget, QStyle,
                             QStyleOptionButton,
                             QTimeEdit, QToolButton, QVBoxLayout, QWidget)

from . import daylight, engine, history, pictures, saved
from .art import paint_desktop
from .color import mix
from . import tabs as tab_rows
from .looks import BY_ID, ALIGNS, DOCK_MAX, DOCK_MIN, EDGES, LOOKS, Choice, in_mode, palette, taskbar

ACCENTS = (("Blue", "#1f6fd6"), ("Teal", "#0f8b8d"), ("Green", "#3f8f3a"), ("Olive", "#8a8a2c"),
           ("Orange", "#e0662a"), ("Red", "#c9353f"), ("Pink", "#cf4a8b"), ("Purple", "#7a55c7"))


class Preview(QWidget):
    """The large picture of the desktop."""

    def __init__(self):
        super().__init__()
        self.choice, self.pal, self.wallpaper, self.spec, self.cache = Choice(), palette(Choice()), True, None, None
        self.drawer, self.unknown = False, False
        self.setMinimumSize(480, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def show_unknown(self):
        self.unknown, self.cache = True, None
        self.setAccessibleName("No preview: Switcheroo did not make this desktop")
        self.update()

    def show_choice(self, choice, pal, wallpaper, spec, drawer):
        self.drawer, self.unknown = drawer, False
        self.choice, self.pal, self.wallpaper, self.spec, self.cache = choice, pal, wallpaper, spec, None
        look = BY_ID[choice.look]
        self.setAccessibleName(f"Preview of {look.name}{' with the app drawer open' if drawer else ''}, {'light by day, dark at night' if choice.auto else choice.mode}")
        self.update()

    def resizeEvent(self, _):
        self.cache = None

    def paintEvent(self, _):
        if self.cache is None:
            ratio = self.devicePixelRatioF()
            w = min(self.width(), self.height() * 2)   # fills the column, as long as it still looks like a screen
            h = min(self.height(), w / 1.3)
            r = QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)
            if self.choice.auto and not self.unknown:   # day on one side, night on the other
                day, night = (self.paint_mode(palette(in_mode(self.choice, m)), r, ratio) for m in ("light", "dark"))
                half = QPainterPath(QPointF(r.left() + r.width() * .58, r.top()))
                for x, y in ((r.right(), r.top()), (r.right(), r.bottom()), (r.left() + r.width() * .42, r.bottom())):
                    half.lineTo(x, y)
                half.closeSubpath()
                p = QPainter(day)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                p.setClipPath(half)
                p.drawPixmap(0, 0, night)
                p.end()
                self.cache = day
            else:
                self.cache = self.paint_mode(self.pal, r, ratio)
        QPainter(self).drawPixmap(0, 0, self.cache)

    def paint_mode(self, pal, r, ratio):
        picture = QPixmap(self.size() * ratio)
        picture.setDevicePixelRatio(ratio)
        picture.fill(Qt.GlobalColor.transparent)
        p = QPainter(picture)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(r, 10, 10)
        p.setClipPath(clip)
        if self.unknown:
            paint_unknown(p, r)
            p.end()
            return picture
        look = BY_ID[self.choice.look]
        name = engine.installed_font(look.fonts)
        if name:
            p.setFont(QFont(name))
        paint_desktop(p, r, look, pal, look.name, self.wallpaper, self.spec, self.drawer,
                      pictures.load(self.choice.picture))
        p.end()
        return picture


class LookButton(QAbstractButton):
    CAPTION = 26   # room below the picture

    def __init__(self, look):
        super().__init__()
        self.look, self.mode, self.ink, self.ring, self.cache = look, "light", "#000000", "#000000", None
        self.name = look.name
        self.setCheckable(True)
        self.setAccessibleName(self.name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(132, 106)

    def picture(self):
        return Choice(self.look.id, self.mode)

    def restyle(self, mode, ink, ring, faint="#000000"):
        if mode != self.mode:
            self.cache = None
        self.mode, self.ink, self.ring, self.faint = mode, ink, ring, faint
        self.update()

    def resizeEvent(self, _):
        self.cache = None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(4, 4, self.width() - 8, self.height() - self.CAPTION - 4)
        if self.cache is None:
            ratio = self.devicePixelRatioF()
            self.cache = QPixmap(self.size() * ratio)
            self.cache.setDevicePixelRatio(ratio)
            self.cache.fill(Qt.GlobalColor.transparent)
            q = QPainter(self.cache)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            clip = QPainterPath()
            clip.addRoundedRect(box, 6, 6)
            q.setClipPath(clip)
            self.paint_picture(q, box)
            q.end()
        p.drawPixmap(0, 0, self.cache)
        if self.isChecked() or self.hasFocus() or self.underMouse():
            c = QColor(self.ring)
            if not self.isChecked():
                c.setAlphaF(.5)
            p.setPen(QPen(c, 2.5, Qt.PenStyle.DashLine if self.hasFocus() and not self.isChecked() else Qt.PenStyle.SolidLine))
            p.drawRoundedRect(box.adjusted(-2, -2, 2, 2), 8, 8)
        f = p.font()
        f.setWeight(QFont.Weight.DemiBold if self.isChecked() else QFont.Weight.Normal)
        p.setFont(f)
        p.setPen(QColor(self.ink))
        p.drawText(QRectF(0, box.bottom() + 4, self.width(), 22), Qt.AlignmentFlag.AlignCenter,
                   p.fontMetrics().elidedText(self.name, Qt.TextElideMode.ElideRight, self.width() - 8))
        self.paint_caption(p, box)

    def paint_picture(self, q, box):
        choice = self.picture()
        paint_desktop(q, box, self.look, palette(choice), "", picture=pictures.load(choice.picture, 400))

    def paint_caption(self, p, box):
        pass

    def enterEvent(self, _):
        self.update()

    def leaveEvent(self, _):
        self.update()


class SavedButton(LookButton):
    """A saved look, shown in its own colors."""

    def __init__(self, item):
        super().__init__(BY_ID[item.choice.look])
        self.item, self.name = item, item.name
        self.setAccessibleName(item.name)
        self.setToolTip(item.name.replace("&", "&amp;").replace("<", "&lt;"))

    def picture(self):
        return in_mode(self.item.choice, self.mode)


class PastButton(LookButton):
    """A past desktop, with the time it was replaced."""
    CAPTION = 42

    def __init__(self, past):
        super().__init__(BY_ID[past.choice.look if past.state else "win11"])
        self.past, self.name = past, past.name
        self.when = "Before Switcheroo" if past.first else when(past.until)
        self.setAccessibleName(f"{self.name}, until {when(past.until)}")
        self.setToolTip(f"On your screen until {when(past.until)}")

    def sizeHint(self):
        return QSize(132, 122)

    def picture(self):
        return in_mode(self.past.choice, self.mode)

    def paint_picture(self, q, box):
        if self.past.state:
            super().paint_picture(q, box)
        else:
            paint_unknown(q, box)

    def paint_caption(self, p, box):
        f = p.font()
        f.setWeight(QFont.Weight.Normal)
        f.setPointSizeF(9)
        p.setFont(f)
        p.setPen(QColor(self.faint))
        p.drawText(QRectF(0, box.bottom() + 21, self.width(), 18), Qt.AlignmentFlag.AlignCenter, self.when)


def when(t):
    """A time as people say it, such as "Yesterday, 18:32"."""
    days = (datetime.now().date() - t.date()).days
    day = "Today" if days == 0 else "Yesterday" if days == 1 else QLocale().toString(
        QDate(t.year, t.month, t.day), "ddd d MMM" if 0 < days < 300 else "d MMM yyyy")
    return f"{day}, {QLocale().toString(QTime(t.hour, t.minute), QLocale.FormatType.ShortFormat)}"


def paint_unknown(p, box):
    """A desktop Switcheroo did not make, so it can only be hinted at: an empty screen with a panel."""
    p.fillRect(box, QColor("#8b949e"))
    k = box.width() / 200
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#f4f5f6"))
    p.drawRect(QRectF(box.left(), box.bottom() - 9 * k, box.width(), 9 * k))
    p.drawRoundedRect(QRectF(box.center().x() - 42 * k, box.top() + box.height() * .18, 84 * k, box.height() * .52), 3 * k, 3 * k)


class Swatch(QAbstractButton):
    def __init__(self, name, color):
        super().__init__()
        self.color, self.ring = color, "#000000"
        self.setCheckable(True)
        self.setFixedSize(30, 30)
        self.setToolTip(name)
        self.setAccessibleName(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.color))
        p.drawEllipse(QRectF(5, 5, 20, 20))
        if self.isChecked() or self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(self.ring), 2, Qt.PenStyle.SolidLine if self.isChecked() else Qt.PenStyle.DotLine))
            p.drawEllipse(QRectF(2, 2, 26, 26))


class Tick(QCheckBox):
    """The built-in box is nearly invisible on a dark window while it is empty."""

    def paintEvent(self, event):
        super().paintEvent(event)
        option = QStyleOptionButton()
        self.initStyleOption(option)
        box = QRectF(self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, self)).adjusted(.5, .5, -.5, -.5)
        colors, p = self.palette(), QPainter(self)
        ink = QColor(colors.color(QPalette.ColorRole.Text))
        ink.setAlphaF(1 if self.isEnabled() else .45)
        edge = QColor(ink)
        edge.setAlphaF(.55 if self.isEnabled() else .25)
        p.fillRect(box.adjusted(-1, -1, 1, 1), colors.color(QPalette.ColorRole.Window))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(edge, 1.2))
        p.setBrush(colors.color(QPalette.ColorRole.Base))
        p.drawRoundedRect(box, 2.5, 2.5)
        if self.isChecked():
            p.setPen(QPen(ink, 1.9, cap=Qt.PenCapStyle.RoundCap, join=Qt.PenJoinStyle.RoundJoin))
            c, u = box.center(), box.width() / 13
            p.drawPolyline([c + QPointF(-3.2 * u, .2 * u), c + QPointF(-.9 * u, 2.6 * u), c + QPointF(3.4 * u, -2.6 * u)])


class Pick(QComboBox):
    """A short list. Scrolling the page over it does not change it."""

    def __init__(self, name, items, change):
        super().__init__()
        self.keys = [k for k, _ in items]
        self.addItems([text for _, text in items])
        self.setAccessibleName(name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.activated.connect(lambda i: change(self.keys[i]))

    def show_key(self, key):
        self.setCurrentIndex(self.keys.index(key))

    def wheelEvent(self, event):
        event.ignore()

    def paintEvent(self, event):
        super().paintEvent(event)   # the style sheet leaves the arrow out
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(self.palette().color(QPalette.ColorRole.Text), 1.6, cap=Qt.PenCapStyle.RoundCap, join=Qt.PenJoinStyle.RoundJoin))
        c = QPointF(self.width() - 16, self.height() / 2 + 2)
        p.drawPolyline([c + QPointF(-4, -4), c, c + QPointF(4, -4)])


class Worker(QThread):
    progress = pyqtSignal(str)
    finished_with = pyqtSignal(list, str)

    def __init__(self, job):
        super().__init__()
        self.job = job

    def run(self):
        try:
            self.finished_with.emit(self.job(self.progress.emit) or [], "")
        except Exception as e:   # shown to the user
            self.finished_with.emit([], str(e) or type(e).__name__)


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Switcheroo")
        self.state, self.tab, self.worker, self.loading = engine.load_state(), 0, None, False
        self.loaded = deepcopy(self.state)   # to see whether anything was picked since
        self.past = None   # the past desktop picked on the History page
        room = self.screen().availableSize()
        self.resize(min(1120, room.width()), min(820, room.height() - 40))   # leave space for the title bar

        # Left: which desktop, the preview, the looks
        tab_row = QHBoxLayout()
        tab_row.setSpacing(4)
        self.tab_name = QLabel("Desktop")
        self.add_tab = QPushButton("+", objectName="add")
        self.add_tab.setAccessibleName("Add a desktop")
        self.add_tab.setToolTip("Add a desktop with its own look")
        self.add_tab.clicked.connect(self.add_desktop)
        tab_row.addWidget(self.tab_name)
        desktops = tab_rows.Tabs([""] * engine.MOST_DESKTOPS, self.change_tab)   # fill_tabs shows as many as needed
        self.tabs = desktops.group
        for i, b in enumerate(self.tabs.buttons()):
            b.setAccessibleName(f"Desktop {i + 1}")
        tab_row.addWidget(desktops)
        tab_row.addWidget(self.add_tab)
        self.second = Tick("Give this desktop its own look")
        self.second.toggled.connect(self.toggle_second)
        tab_row.addSpacing(12)
        tab_row.addWidget(self.second)
        tab_row.addStretch()

        self.peek = QPushButton("Show app drawer", checkable=True, objectName="peek")
        self.peek.toggled.connect(lambda: self.loading or self.refresh())
        tab_row.addWidget(self.peek)

        self.preview = Preview()
        self.looks, grid = QButtonGroup(self), QGridLayout()
        grid.setSpacing(6)
        for i, look in enumerate(LOOKS):
            b = LookButton(look)
            self.looks.addButton(b, i)
            grid.addWidget(b, i // 4, i % 4)
        self.looks.idClicked.connect(self.pick_look)

        # The looks area has three pages: the systems, the user's own, and past desktops
        systems, self.shelf, self.shelf_grid = QWidget(), QWidget(), QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        systems.setLayout(grid)
        self.saved = QButtonGroup(self)
        self.saved.idClicked.connect(self.pick_saved)
        self.shelf_grid.setContentsMargins(0, 0, 0, 0)
        self.shelf_grid.setSpacing(6)
        self.log, self.log_grid, self.pasts = QWidget(), QGridLayout(), QButtonGroup(self)
        self.pasts.idClicked.connect(self.pick_past)
        self.log_grid.setContentsMargins(0, 0, 0, 0)
        self.log_grid.setSpacing(6)
        scrolls = []
        for box, rows in ((self.shelf, self.shelf_grid), (self.log, self.log_grid)):
            for i in range(4):
                rows.setColumnStretch(i, 1)
            box.setLayout(rows)
            scroll = QScrollArea(widgetResizable=True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(box)
            scrolls.append(scroll)
        shelf_scroll, log_scroll = scrolls
        self.empty = QLabel("No saved looks yet. Set up a look you like, then choose Save this look.",
                            wordWrap=True, alignment=Qt.AlignmentFlag.AlignCenter)
        self.no_log = QLabel("Nothing here yet. Each time you apply a look, the desktop you had before is kept here.",
                             wordWrap=True, alignment=Qt.AlignmentFlag.AlignCenter)
        self.pages = QStackedWidget()
        for w in (systems, shelf_scroll, self.empty, log_scroll, self.no_log):
            self.pages.addWidget(w)
        self.pages.setFixedHeight(systems.sizeHint().height())
        kinds, look_row = tab_rows.Tabs(("Systems", "Saved looks", "History"), self.change_page), QHBoxLayout()
        look_row.setSpacing(6)
        look_row.addWidget(kinds)
        self.kinds = kinds.group
        self.kinds.button(0).setChecked(True)
        look_row.addStretch()
        self.edit = QToolButton(text="Edit", popupMode=QToolButton.ToolButtonPopupMode.InstantPopup)
        edit_menu = QMenu(self.edit)
        for text, job in (("Rename", self.rename_saved), ("Save as a file to share", self.export_saved),
                          ("Delete", self.delete_saved)):
            edit_menu.addAction(text, job)
        self.edit.setMenu(edit_menu)
        self.bring = QPushButton("Open a look file")
        self.bring.clicked.connect(self.import_saved)
        self.keep = QPushButton("Save this look")
        self.keep.clicked.connect(self.save_look)
        for b in (self.edit, self.bring, self.keep):
            look_row.addWidget(b)

        left = QVBoxLayout()
        left.setSpacing(12)
        left.addLayout(tab_row)
        left.addWidget(self.preview, 1)
        left.addLayout(look_row)
        left.addWidget(self.pages)

        # Right: adjustments
        mode_row = tab_rows.Tabs(("Light", "Dark", "Auto"), self.pick_mode, fill=True)
        self.modes = mode_row.group

        # Shown for Auto only: follow the sun, or fixed times
        kind = tab_rows.Tabs(("Sunset", "Set times"), lambda i: self.change_option("schedule", ("sun", "times")[i]), fill=True)
        self.schedules = kind.group
        self.times, clocks = QWidget(), QGridLayout()
        self.clocks = {}
        for i, (key, text) in enumerate((("dark_from", "Dark from"), ("dark_until", "Until"))):
            edit = QTimeEdit(buttonSymbols=QTimeEdit.ButtonSymbols.NoButtons)
            edit.setDisplayFormat(QLocale().timeFormat(QLocale.FormatType.ShortFormat))
            edit.setAccessibleName(("Dark from", "Dark until")[i])
            edit.setKeyboardTracking(False)
            edit.timeChanged.connect(lambda t, k=key: self.change_option(k, t.toString("HH:mm")))
            self.clocks[key] = edit
            clocks.addWidget(QLabel(text, objectName="note"), 0, i)
            clocks.addWidget(edit, 1, i)
        clocks.setContentsMargins(0, 0, 0, 0)
        clocks.setVerticalSpacing(2)
        self.times.setLayout(clocks)
        self.hours = QLabel(wordWrap=True, objectName="note")
        self.auto_box, auto = QWidget(), QVBoxLayout()
        auto.setContentsMargins(0, 2, 0, 0)
        auto.setSpacing(6)
        auto.addWidget(kind)
        auto.addWidget(self.times)
        auto.addWidget(self.hours)
        self.auto_box.setLayout(auto)

        self.swatches, colors = QButtonGroup(self), QGridLayout()
        colors.setHorizontalSpacing(14)   # packed to the left, in line with the headings
        colors.setVerticalSpacing(6)
        colors.setColumnStretch(5, 1)
        self.own = Swatch("The look's own color", "#000000")
        self.custom = Swatch("Custom color", "#888888")
        for i, b in enumerate([self.own, *(Swatch(n, c) for n, c in ACCENTS)]):
            self.swatches.addButton(b, i)
            colors.addWidget(b, i // 5, i % 5)
        self.swatches.addButton(self.custom, 99)
        colors.addWidget(self.custom, 1, 4)
        self.swatches.idClicked.connect(self.pick_accent)
        choose = QPushButton("Choose a color")
        choose.clicked.connect(self.custom_accent)

        self.shade = self._slider(-100, 100, "Shade", "darker to lighter")
        self.shade.valueChanged.connect(lambda v: self.change(shade=v))
        self.tint = self._slider(0, 100, "Tint", "neutral to tinted")
        self.tint.valueChanged.connect(lambda v: self.change(tint=v))

        self.photo = QPushButton("Use my own picture")
        self.photo.clicked.connect(self.pick_picture)
        self.unphoto = QPushButton("Remove")
        self.unphoto.clicked.connect(lambda: self.change(picture=None))
        self.match = QPushButton("Match accent color to picture")
        self.match.clicked.connect(self.match_accent)
        photo_box = QGridLayout()
        photo_box.setSpacing(6)
        photo_box.addWidget(self.photo, 0, 0)
        photo_box.addWidget(self.unphoto, 0, 1)
        photo_box.addWidget(self.match, 1, 0, 1, 2)

        self.options = {}
        option_box = QGridLayout()
        option_box.setVerticalSpacing(10)
        for i, (key, text) in enumerate((("wallpaper", "Wallpaper"), ("lock", "Lock screen"), ("fonts", "Font"),
                                         ("icons", "Icons"), ("pointer", "Mouse pointer"), ("sounds", "Sounds"),
                                         ("panel", "Taskbar position and size"), ("drawer", "App drawer"), ("windows", "Window behavior"))):
            c = Tick(text)
            c.setChecked(self.state["options"][key])
            c.toggled.connect(lambda on, k=key: self.change_option(k, on))
            c.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)   # never squashed
            self.options[key] = c
            option_box.addWidget(c, i, 0)

        self.dock = self._slider(DOCK_MIN, DOCK_MAX, "Dock thickness", "thinner to thicker")
        self.dock.setValue(self.state["options"]["dock"])
        self.dock.valueChanged.connect(lambda v: self.change_option("dock", v))

        self.edge = Pick("Taskbar position", list(zip(EDGES, ("As in the look", "Bottom", "Top", "Left", "Right"))),
                         lambda v: self.change_option("edge", v))
        self.align = Pick("Taskbar icons", list(zip(ALIGNS, ("As in the look", "Centered", "At the start"))),
                          lambda v: self.change_option("align", v))
        self.hide_bar = Tick("Hide until I point at it")
        self.hide_bar.toggled.connect(lambda on: self.change_option("hide", on))
        bar_box = QGridLayout()
        bar_box.setVerticalSpacing(10)
        bar_box.setColumnStretch(1, 1)
        for i, (text, w) in enumerate((("Position", self.edge), ("App icons", self.align))):
            bar_box.addWidget(QLabel(text), i, 0)
            bar_box.addWidget(w, i, 1)
        bar_box.addWidget(self.hide_bar, 2, 0, 1, 2)

        self.status = QLabel(wordWrap=True, objectName="note")
        self.status.setMinimumHeight(54)
        self.status.setAlignment(Qt.AlignmentFlag.AlignBottom)
        self.go = QPushButton("Apply look", objectName="primary")
        self.go.clicked.connect(lambda: self.go_back() if self.past else self.apply())
        self.back = QPushButton("Undo last change")
        self.back.clicked.connect(lambda: self.start(engine.undo, "Undone. Reopen any app that still looks different."))
        self.more = QToolButton(text="More", popupMode=QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.more)
        self.tray = menu.addAction("Show in the system tray")
        self.tray.setCheckable(True)
        self.tray.setChecked(engine.tray_on())
        self.tray.triggered.connect(self.toggle_tray)
        menu.addSeparator()
        self.restore = menu.addAction("Restore my original desktop", self.original)
        self.more.setMenu(menu)

        # Light or dark, then three pages. They scroll on a small screen; the buttons below always stay in view.
        self.bar_note = QLabel(wordWrap=True, objectName="note")
        self.side_pages = QStackedWidget()
        for rows in ((("Accent color", colors), (None, choose),
                      ("Shade", self._ends(self.shade, "Darker", "Lighter")),
                      ("Tint", self._ends(self.tint, "Neutral", "Tinted")),
                      ("Wallpaper picture", photo_box)),
                     ((None, self.bar_note), ("Taskbar or dock", bar_box),
                      ("Thickness", self._ends(self.dock, "Thinner", "Thicker"))),
                     (("Apply look also changes", option_box),)):
            page, box = QWidget(), QVBoxLayout()
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(8)
            for title, item in rows:
                if title:
                    if box.count() > 1:   # not after the note alone, which is mostly hidden
                        box.addSpacing(12)
                    box.addWidget(QLabel(title, objectName="heading"))
                box.addWidget(item) if isinstance(item, QWidget) else box.addLayout(item)
            box.addStretch()
            page.setLayout(box)
            self.side_pages.addWidget(page)
        sides = tab_rows.Tabs(("Color", "Taskbar", "Also change"), self.side_pages.setCurrentIndex, fill=True)
        self.sides = sides.group
        self.sides.button(0).setChecked(True)
        tools, right = QVBoxLayout(), QVBoxLayout()
        tools.setSpacing(8)
        tools.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(8)
        tools.addWidget(mode_row)
        tools.addWidget(self.auto_box)
        tools.addSpacing(6)
        tools.addWidget(sides)
        tools.addSpacing(6)
        tools.addWidget(self.side_pages, 1)
        inner = self.side_controls = QWidget()
        inner.setLayout(tools)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(inner)
        right.addWidget(scroll, 1)
        right.addWidget(self.status)
        right.addWidget(self.go)
        row = QHBoxLayout()
        row.addWidget(self.back, 1)
        row.addWidget(self.more)
        right.addLayout(row)
        side = QWidget()
        side.setLayout(right)
        side.setFixedWidth(268)
        right.setContentsMargins(0, 0, 0, 0)
        self.side = side

        page = QHBoxLayout(self)
        page.setContentsMargins(20, 16, 20, 20)
        page.setSpacing(24)
        page.addLayout(left, 1)
        page.addWidget(side)
        self.log_items = []
        self.fill_tabs()
        self.fill_shelf()
        self.fill_log()
        self.refresh()
        self.setFocus()   # no ring on anything until a key is used
        self.night = QTimer(self, interval=60_000)   # the window follows the time of day too
        self.night.timeout.connect(lambda: self.choice.auto and not self.worker and self.refresh())
        self.night.start()
        self.back.setEnabled(bool(engine.snapshots()))
        self.restore.setEnabled(bool(engine.snapshots()))

    def _slider(self, low, high, name, hint):
        s = QSlider(Qt.Orientation.Horizontal, minimum=low, maximum=high)
        s.setAccessibleName(f"{name}, {hint}")
        s.setPageStep(10)
        return s

    def _ends(self, slider, low, high):
        box = QVBoxLayout()
        box.setSpacing(0)
        box.addWidget(slider)
        row = QHBoxLayout()
        row.addWidget(QLabel(low, objectName="note"))
        row.addStretch()
        row.addWidget(QLabel(high, objectName="note"))
        box.addLayout(row)
        return box

    # --- Choices

    @property
    def choice(self):
        return engine.choice_for(self.state, self.tab)

    def change(self, **values):
        if self.loading:
            return
        self.give_own(asdict(Choice(**dict(asdict(self.choice), **values))))
        self.status.clear()
        self.refresh()

    def pick_mode(self, i):
        if i == 2:
            self.change(auto=True)
        else:
            self.change(auto=False, mode=("light", "dark")[i])

    def pick_look(self, i):
        self.change(look=LOOKS[i].id, accent=None)   # each look starts in its own color

    def pick_accent(self, i):
        if i == 99:
            self.custom_accent()
        else:
            self.change(accent=None if i == 0 else ACCENTS[i - 1][1])

    def custom_accent(self):
        c = QColorDialog.getColor(QColor(palette(self.choice)["accent"]), self, "Choose an accent color")
        self.change(accent=c.name()) if c.isValid() else self.refresh()

    def pick_picture(self):
        start = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        path, _ = QFileDialog.getOpenFileName(self, "Pick a wallpaper picture", start, "Pictures (*.png *.jpg *.jpeg *.webp)")
        if not path:
            return
        try:
            self.change(picture=pictures.keep(path))
        except engine.SwitcherooError as e:
            self.status.setText(str(e))

    def match_accent(self):
        color = pictures.main_color(self.choice.picture)
        if color:
            self.change(accent=color)
        else:
            self.status.setText("This picture has no strong color to match.")

    def change_option(self, key, on):
        if self.loading:
            return
        self.state["options"][key] = on
        self.refresh()

    def change_tab(self, i):
        self.tab, self.past = i, None
        self.refresh()

    def toggle_second(self, on):
        if self.loading:
            return
        self.give_own(dict(self.state["desktops"][0]) if on else None)
        self.refresh()

    def give_own(self, choice):
        """Set what is picked for the desktop of this tab. None: it follows Desktop 1."""
        desktops = self.state["desktops"]
        desktops += [None] * (self.tab + 1 - len(desktops))
        desktops[self.tab] = choice
        self.state["desktops"] = engine.trimmed(desktops)

    def fill_tabs(self, more=0):
        """One tab for each desktop there is, and for those that applying will add."""
        n = min(engine.MOST_DESKTOPS, max(engine.desktop_count(), len(self.state["desktops"]), more))
        self.tab = min(self.tab, n - 1)
        self.tab_count = n
        for i, b in enumerate(self.tabs.buttons()):   # only numbers once the names would not fit
            b.setText(f"Desktop {i + 1}" if n < 4 else str(i + 1))
            b.setProperty("slim", n > 3)
            b.setVisible(i < n)
        self.tabs.button(self.tab).setChecked(True)
        self.tab_name.setVisible(n > 3)
        self.add_tab.setVisible(n < engine.MOST_DESKTOPS)

    def add_desktop(self):
        self.tab, self.past = self.tab_count, None
        self.give_own(dict(self.state["desktops"][0]))
        self.fill_tabs()
        self.refresh()
        self.status.setText(f"Press Apply look to add Desktop {self.tab + 1}.")

    # --- Past desktops

    def pick_past(self, i):
        self.past = self.log_items[i]
        self.refresh()
        self.status.setText("Puts back colors, taskbar, wallpaper and the rest. You can undo it.")

    def go_back(self):
        past = self.past
        done = "Your original desktop is back." if past.first else f"{past.name} is back."
        self.start(lambda say: history.go_back(past, say), done + " Reopen any app that still looks different.")

    # --- Saved looks

    @staticmethod
    def fill(group, grid, buttons):
        for b in group.buttons():
            group.removeButton(b)
            grid.removeWidget(b)
            b.hide()
            b.deleteLater()
        for row in range(grid.rowCount()):
            grid.setRowStretch(row, 0)
        for i, b in enumerate(buttons):
            group.addButton(b, i)
            grid.addWidget(b, i // 4, i % 4)
        grid.setRowStretch(len(buttons) // 4 + 1, 1)

    def fill_shelf(self):
        self.items = saved.load()
        self.fill(self.saved, self.shelf_grid, [SavedButton(i) for i in self.items])
        self.show_page()

    def fill_log(self):
        self.log_items = history.load()
        self.past = next((i for i in self.log_items if self.past and i.folder == self.past.folder), None)
        self.fill(self.pasts, self.log_grid, [PastButton(i) for i in self.log_items])
        self.show_page()

    def change_page(self, _=None):
        if self.past:
            self.status.clear()
        self.past = None
        self.show_page()
        self.refresh()

    def show_page(self):
        page = self.kinds.checkedId()
        mine = page == 1
        self.pages.setCurrentIndex((0, 1 if self.items else 2, 3 if self.log_items else 4)[page])
        self.keep.setVisible(page != 2)
        self.edit.setVisible(mine and bool(self.items))
        self.bring.setVisible(mine)

    def picked(self):
        """The saved look that matches what is set up now, or None."""
        dock = self.state["options"]["dock"] if self.tab == 0 else None
        return next((i for i in self.items if i.same_as(self.choice, dock)), None)

    def pick_saved(self, i):
        item = self.items[i]
        self.give_own(asdict(item.choice))
        if self.tab == 0:   # the dock belongs to Desktop 1
            self.state["options"]["dock"] = item.dock
        self.status.clear()
        self.refresh()

    def ask_name(self, title, text):
        name, ok = QInputDialog.getText(self, title, "Name", text=text)
        return name if ok else None

    def saved_job(self, job):
        """Run something that changes the saved looks, and show what went wrong if it fails."""
        try:
            message = job()
        except engine.SwitcherooError as e:
            message = str(e)
        except OSError as e:
            message = f"Could not change your saved looks: {e.strerror}"
        self.fill_shelf()
        self.refresh()
        self.status.setText(message)

    def save_look(self):
        now = self.picked()
        name = self.ask_name("Save this look", now.name if now else saved.suggest(self.choice))
        if name is None:
            return

        def job():
            clean = saved.clean_name(name)
            if saved.find(clean) and not self.sure(f"Replace {clean}?", "You already have a look with this name.", "Replace"):
                return ""
            saved.save(clean, self.choice, self.state["options"]["dock"])
            self.kinds.button(1).setChecked(True)
            return f"Saved as {clean}."
        self.saved_job(job)

    def rename_saved(self):
        item = self.picked()
        name = item and self.ask_name("Rename", item.name)
        if name:
            self.saved_job(lambda: f"Renamed to {saved.rename(item.name, name)}.")

    def delete_saved(self):
        item = self.picked()
        if item and self.sure(f"Delete {item.name}?", "Your desktop stays as it is. This cannot be undone.", "Delete"):
            self.saved_job(lambda: saved.delete(item.name) or f"Deleted {item.name}.")

    def export_saved(self):
        item = self.picked()
        if not item:
            return
        start = QDir.homePath() + "/" + item.name.replace("/", "-").lstrip(".") + saved.SUFFIX
        path, _ = QFileDialog.getSaveFileName(self, "Save as a file to share", start, f"Switcheroo looks (*{saved.SUFFIX})")
        if path:
            note = " Your wallpaper picture is not included." if item.choice.picture else ""
            self.saved_job(lambda: f"Saved {saved.export_to(item, path).name}.{note}")

    def import_saved(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open a look file", QDir.homePath(), f"Switcheroo looks (*{saved.SUFFIX})")
        if path:
            self.open_file(path)

    def open_file(self, path):
        def job():
            item = saved.import_from(path)
            self.kinds.button(1).setChecked(True)
            self.change_tab(0)
            self.tabs.button(0).setChecked(True)
            self.state["desktops"][0] = asdict(item.choice)
            self.state["options"]["dock"] = item.dock
            return f"Added {item.name}. Press Apply look to use it."
        self.saved_job(job)

    def sure(self, title, text, button):
        box = QMessageBox(QMessageBox.Icon.Question, "Switcheroo", title, parent=self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setInformativeText(text)
        yes = box.addButton(button, QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(box.addButton(QMessageBox.StandardButton.Cancel))
        box.exec()
        return box.clickedButton() is yes

    def changeEvent(self, event):
        # The tray icon, a command or another window may have changed things.
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow() and not self.worker \
                and hasattr(self, "log_items"):
            self.tray.setChecked(engine.tray_on())
            self.fill_tabs(more=self.tab_count if self.state != self.loaded else 0)
            now = engine.load_state()
            changed = now != self.loaded and self.state == self.loaded   # never drops what was picked here
            if changed:
                self.take(now)
            looks, log = saved.load() != self.items, history.load() != self.log_items
            if looks:
                self.fill_shelf()
            if log:
                self.fill_log()
            if looks or log or changed:
                self.refresh()
        super().changeEvent(event)

    # --- Drawing

    def refresh(self):
        self.loading = True
        if not self.past:
            self.show_controls()
        else:
            self.show_past()
        self.side_controls.setEnabled(not self.past)
        self.peek.setVisible(self.tab == 0 and not self.past)   # the others have Desktop 1's drawer
        self.second.setVisible(self.tab > 0 and not self.past)
        self.go.setText("Go back to this desktop" if self.past else "Apply look")
        self.loading = False

    def show_past(self):
        past = self.past
        choice = engine.choice_for(past.state, 0) if past.state else self.choice
        pal = palette(choice)
        if past.state:
            options = past.state["options"]
            self.preview.show_choice(past.choice, pal, options["wallpaper"],
                                     taskbar(BY_ID[choice.look], options if options["panel"] else None), False)
        else:
            self.preview.show_unknown()
        self.dress(pal, BY_ID[choice.look])
        self.mark_past(pal)

    def mark_past(self, pal):
        self.pasts.setExclusive(False)
        for b in self.pasts.buttons():
            b.setChecked(b.past is self.past)
            mode = engine.choice_for(b.past.state, 0).mode if b.past.state else "light"
            b.restyle(mode, pal["text"], pal["accent"], pal["muted"])
        self.pasts.setExclusive(self.past is not None)

    def show_controls(self):
        choice, pal = self.choice, palette(self.choice)
        desktops = self.state["desktops"]
        own = self.tab < len(desktops) and bool(desktops[self.tab])
        editable = self.tab == 0 or own
        self.second.setChecked(own)
        for i, b in enumerate(self.tabs.buttons()):
            follows = i > 0 and not (i < len(desktops) and desktops[i])
            b.setProperty("follows", follows)
            b.setToolTip("Looks like Desktop 1" if follows else BY_ID[engine.choice_for(self.state, i).look].name)
        for b in self.looks.buttons():
            b.setChecked(b.look.id == choice.look)
            b.restyle(choice.mode, pal["text"], pal["accent"])
            b.setEnabled(editable)
        now = self.picked()
        self.saved.setExclusive(False)   # none may be picked
        night = any(i.choice.auto for i in self.items) and daylight.is_dark(self.state["options"])
        for b in self.saved.buttons():
            c = b.item.choice
            b.setChecked(b.item is now)
            b.restyle(("dark" if night else "light") if c.auto else c.mode, pal["text"], pal["accent"])
            b.setEnabled(editable)
        self.saved.setExclusive(now is not None)
        self.edit.setEnabled(now is not None)
        self.edit.setToolTip("" if now else "Pick a saved look first")
        self.keep.setEnabled(editable)
        self.modes.button(2 if choice.auto else 1 if choice.mode == "dark" else 0).setChecked(True)
        self.auto_box.setVisible(choice.auto)
        if choice.auto:
            self.show_schedule()
        known = [c for _, c in ACCENTS]
        self.own.color = BY_ID[choice.look].accent
        is_custom = choice.accent is not None and choice.accent not in known
        self.custom.setVisible(is_custom)
        if is_custom:
            self.custom.color = choice.accent
        chosen = 0 if choice.accent is None else 99 if is_custom else known.index(choice.accent) + 1
        self.swatches.button(chosen).setChecked(True)
        for b in self.swatches.buttons():
            b.ring = pal["text"]
            b.update()
        self.shade.setValue(choice.shade)
        self.tint.setValue(choice.tint)
        for w in (*self.modes.buttons(), *self.swatches.buttons(), self.shade, self.tint, self.auto_box):
            w.setEnabled(editable)
        has = pictures.find(choice.picture) is not None
        wanted = self.state["options"]["wallpaper"]
        self.photo.setText("Change picture" if has else "Use my own picture")
        self.photo.setToolTip("" if wanted else "Tick Wallpaper under Also change first")
        self.unphoto.setVisible(has)
        self.match.setVisible(has)
        for w in (self.photo, self.unphoto, self.match):
            w.setEnabled(editable and wanted)
        self.options["panel"].setText("Taskbar position and size" if self.tab == 0 else "Taskbar (follows Desktop 1)")
        self.options["panel"].setEnabled(self.tab == 0)
        self.options["drawer"].setEnabled(self.tab == 0 and self.state["options"]["panel"])
        options = self.state["options"]
        self.dock.setValue(options["dock"])
        has_bar = bool(BY_ID[choice.look].panel["bar"])
        self.edge.model().item(EDGES.index("top")).setEnabled(not has_bar)
        self.edge.setToolTip("This look has its own bar at the top" if has_bar else "")
        self.edge.show_key("look" if has_bar and options["edge"] == "top" else options["edge"])
        self.align.show_key(options["align"])
        self.hide_bar.setChecked(options["hide"])
        self.bar_note.setText("The taskbar is the same on every desktop. Change it on Desktop 1." if self.tab else
                              "Tick Taskbar position and size under Also change to use these.")
        self.bar_note.setVisible(self.tab > 0 or not options["panel"])
        for w in (self.dock, self.edge, self.align, self.hide_bar):
            w.setEnabled(self.tab == 0 and options["panel"])
        has_drawer = self.tab == 0 and options["panel"] and options["drawer"]
        self.peek.setEnabled(has_drawer)
        self.peek.setToolTip("" if has_drawer else "Tick App drawer under Also change first")
        # Other desktops keep Desktop 1's taskbar, and an unchanged taskbar is not resized.
        self.preview.show_choice(choice, pal, options["wallpaper"], taskbar(BY_ID[choice.look], options if options["panel"] else None),
                                 self.peek.isChecked() and has_drawer)
        self.dress(pal, BY_ID[choice.look])
        self.mark_past(pal)

    def show_schedule(self):
        options = self.state["options"]
        fixed = options["schedule"] == "times"
        self.schedules.button(1 if fixed else 0).setChecked(True)
        self.times.setVisible(fixed)
        for key, edit in self.clocks.items():
            edit.setTime(QTime.fromString(options[key], "HH:mm"))
        hours = daylight.dark_hours(options)
        if fixed:
            text = "Pick two different times." if hours[0] == hours[1] else ""
        elif hours is None:
            text = "The sun does not rise or set today where you are."
        else:
            start, end = (QLocale().toString(QTime(m // 60, m % 60), QLocale.FormatType.ShortFormat) for m in hours)
            known = daylight.place(daylight.zone())
            text = (f"Tonight: {start} to {end}, " +
                    ("based on your time zone." if known else "because your time zone has no place."))
        self.hours.setText(text)
        self.hours.setVisible(bool(text))

    def dress(self, p, look):
        """The app wears the selected look."""
        r = min(look.radius, 10)
        font = engine.installed_font(look.fonts)
        colors = self.palette()   # the check marks are drawn from these
        for role, c in ((QPalette.ColorRole.Base, p["view"]), (QPalette.ColorRole.Text, p["text"]),
                        (QPalette.ColorRole.Window, p["window"]), (QPalette.ColorRole.WindowText, p["text"]),
                        (QPalette.ColorRole.Button, p["button"]), (QPalette.ColorRole.Highlight, p["accent"])):
            colors.setColor(role, QColor(c))
        QApplication.setPalette(colors)
        hover, faint = mix(p["button"], p["text"], .08), mix(p["window"], p["text"], .28)
        self.setStyleSheet(f"""
            QWidget {{ background: {p['window']}; color: {p['text']}; {f"font-family: '{font}';" if font else ""} font-size: 10pt; }}
            QLabel#heading {{ font-weight: 600; }}
            QLabel#note {{ color: {p['muted']}; font-size: 9pt; }}
            QPushButton, QToolButton {{ background: {p['button']}; border: 1px solid {p['border']}; border-radius: {r}px; padding: 7px 14px; }}
            QPushButton#add {{ padding: 7px 11px; }} QPushButton#add:focus {{ padding: 6px 10px; }}
            QPushButton:hover, QToolButton:hover {{ background: {hover}; }}
            QPushButton:focus, QToolButton:focus {{ border: 2px solid {p['accent']}; padding: 6px 13px; }}
            QPushButton:disabled, QToolButton:disabled, QCheckBox:disabled {{ color: {mix(p['text'], p['window'], .5)}; }}
            QPushButton#peek:checked:enabled {{ background: {mix(p['button'], p['text'], .15)}; font-weight: 600; }}
            QPushButton#primary {{ background: {p['accent']}; color: {p['accent_fg']}; border-color: {p['accent']}; }}
            QPushButton#primary:focus {{ border-color: {p['text']}; }}
            QPushButton#primary {{ font-weight: 600; padding: 10px; }}
            QPushButton#primary:disabled {{ background: {p['button']}; color: {p['muted']}; border-color: {p['border']}; }}
            QToolButton::menu-indicator {{ image: none; }}
            QTimeEdit {{ background: {p['view']}; border: 1px solid {p['border']}; border-radius: {r}px; padding: 6px 8px;
                selection-background-color: {p['accent']}; selection-color: {p['accent_fg']}; }}
            QTimeEdit:focus {{ border: 2px solid {p['accent']}; padding: 5px 7px; }}
            QComboBox {{ background: {p['button']}; border: 1px solid {p['border']}; border-radius: {r}px; padding: 5px 10px; }}
            QComboBox::drop-down {{ border: none; width: 26px; }} QComboBox::down-arrow {{ image: none; }}
            QComboBox:hover {{ background: {hover}; }}
            QComboBox:focus {{ border: 2px solid {p['accent']}; padding: 4px 9px; }}
            QComboBox:disabled {{ color: {mix(p['text'], p['window'], .5)}; }}
            QComboBox QAbstractItemView {{ background: {p['view']}; border: 1px solid {p['border']}; padding: 4px;
                selection-background-color: {p['accent']}; selection-color: {p['accent_fg']}; }}
            QCheckBox {{ spacing: 8px; padding: 2px; }}
            QCheckBox:focus {{ text-decoration: underline; }}
            QSlider {{ height: 26px; }}
            QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: {faint}; }}
            QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -6px 0; border-radius: {min(8, r)}px; background: {p['accent']}; }}
            QSlider::handle:horizontal:focus {{ border: 2px solid {p['text']}; width: 12px; height: 12px; }}
            QSlider::handle:horizontal:disabled {{ background: {faint}; }}
            QScrollBar:vertical {{ width: 14px; margin-left: 6px; border: none; }}
            QScrollBar::handle:vertical {{ background: {faint}; border-radius: {min(4, r)}px; min-height: 40px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
            QMenu {{ border: 1px solid {p['border']}; padding: 4px; }}
            QMenu::item {{ padding: 6px 14px; }} QMenu::item:selected {{ background: {p['accent']}; color: {p['accent_fg']}; }}
        """ + tab_rows.style(look.id, p))

    # --- Work

    def apply(self):
        state = {"desktops": list(self.state["desktops"]), "options": dict(self.state["options"])}
        name = BY_ID[self.state["desktops"][0]["look"]].name
        self.start(lambda say: engine.apply(state, say), f"{name} look applied. Reopen any app that still looks different.")

    def toggle_tray(self, on):
        engine.set_tray(on)
        self.status.setText("The icon is in the system tray. It comes back each time you log in." if on
                            else "The tray icon is gone.")

    def original(self):
        answer = QMessageBox.question(
            self, "Restore my original desktop",
            "This puts back the desktop you had before Switcheroo. You can undo it afterwards.",
            QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Ok:
            self.start(engine.restore_original, "Original desktop restored. Reopen any app that still looks different.")

    def start(self, job, done):
        if self.worker:
            return
        self.setEnabledAll(False)
        self.worker = Worker(job)
        self.worker.progress.connect(lambda s: self.status.setText(s + "…"))
        self.worker.finished_with.connect(lambda problems, error: self.finish(problems, error, done))
        self.worker.start()

    def take(self, state):
        """Show what is on the desktop now."""
        self.state, self.loaded, self.loading = state, deepcopy(state), True
        for k, c in self.options.items():
            c.setChecked(state["options"][k])
        self.dock.setValue(state["options"]["dock"])
        self.loading = False
        self.fill_tabs()

    def finish(self, problems, error, done):
        self.worker.wait()
        self.worker, self.past = None, None
        self.take(engine.load_state())
        self.setEnabledAll(True)
        self.fill_log()
        self.refresh()
        if error:
            self.status.setText(f"Not applied. {error}")
        elif problems:
            self.status.setText("Mostly done. " + problems[0])
            self.status.setToolTip("\n".join(problems))
        else:
            self.status.setText(done)

    def setEnabledAll(self, on):
        for w in (self.go, self.side, self.edit, self.bring, self.keep):
            w.setEnabled(on)
        for b in (*self.looks.buttons(), *self.saved.buttons(), *self.pasts.buttons(), *self.tabs.buttons(), self.add_tab, *self.kinds.buttons()):
            b.setEnabled(on)
        if on:
            has = bool(engine.snapshots())
            self.back.setEnabled(has)
            self.restore.setEnabled(has)

    def closeEvent(self, event):
        if self.worker:   # never stop halfway through a change
            self.status.setText("Finishing the current change first…")
            event.ignore()


def main(file=None):
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Switcheroo")
    app.setDesktopFileName("switcheroo")
    app.setStyle("Fusion")   # draws the same whatever the desktop's own style is
    problem = engine.wrong_desktop()
    if problem:
        QMessageBox.information(None, "Switcheroo", problem)
        return 1
    w = Window()
    w.show()
    if file:
        w.open_file(file)
    return app.exec()
