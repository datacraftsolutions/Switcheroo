"""Original wallpapers, and the miniature desktop used for previews."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QRadialGradient)

from .color import lighten, mix, oklab, from_oklab
from .generate import BUTTON_GAP, BUTTON_SIZE, LIGHTS
from .looks import BAR_HEIGHT, taskbar

W, H = 2560, 1600


def _turn(h, degrees):
    L, a, b = oklab(h)
    t = math.radians(degrees)
    return from_oklab(L, a * math.cos(t) - b * math.sin(t), a * math.sin(t) + b * math.cos(t))


def _grad(x1, y1, x2, y2, *colors):
    g = QLinearGradient(x1, y1, x2, y2)
    for i, c in enumerate(colors):
        g.setColorAt(i / (len(colors) - 1), QColor(c))
    return QBrush(g)


def _glow(p, x, y, r, color, alpha):
    g = QRadialGradient(x, y, r)
    c = QColor(color)
    c.setAlphaF(alpha)
    g.setColorAt(0, c)
    c.setAlphaF(0)
    g.setColorAt(1, c)
    p.fillRect(QRectF(x - r, y - r, 2 * r, 2 * r), QBrush(g))


def _wave(y, amp, phase, length):
    path = QPainterPath(QPointF(-10, H + 10))
    path.lineTo(-10, y + amp * math.sin(phase))
    for x in range(0, W + 21, 20):
        path.lineTo(x, y + amp * math.sin(phase + x / length) + amp * 0.45 * math.sin(phase * 2 + x / length * 1.9))
    path.lineTo(W + 20, H + 10)
    path.closeSubpath()
    return path


def paint_wallpaper(p, rect, look, pal):
    """Paint into rect, cropping to fill it."""
    p.save()
    p.setClipRect(rect, Qt.ClipOperation.IntersectClip)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = max(rect.width() / W, rect.height() / H)
    p.translate(rect.center().x() - W * s / 2, rect.center().y() - H * s / 2)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    a, dark = pal["accent"], pal["dark"]
    paper = pal["window"]
    full = QRectF(0, 0, W, H)
    {"win11": _petals, "win10": _beams, "winxp": _hill, "macos": _waves, "ipad": _ribbons,
     "pixel": _shapes, "ubuntu": _facets, "popos": _planets}[look](p, full, a, paper, dark)
    p.restore()


def _petals(p, full, a, paper, dark):
    p.fillRect(full, _grad(0, 0, W, H, lighten(mix(paper, a, 0.12), 0), mix(paper, a, 0.3)))
    _glow(p, W / 2, H * .55, 1100, a, .35)
    for ring, (n, length, width) in enumerate(((11, 760, 250), (9, 560, 220), (7, 360, 170))):
        for i in range(n):
            p.save()
            p.translate(W / 2, H * .6)
            p.rotate(-100 + 200 * i / (n - 1) + ring * 4)
            petal = QPainterPath(QPointF(0, 40))
            petal.cubicTo(-width, -length * .3, -width * .7, -length, 0, -length)
            petal.cubicTo(width * .35, -length * .9, width * .6, -length * .25, 0, 40)
            tone = _turn(a, -16 + 32 * i / (n - 1))
            p.setOpacity(.86)
            p.fillPath(petal, _grad(-width * .6, -length, width * .5, 0,
                                    lighten(tone, .2 - ring * .03), tone, lighten(tone, -.2)))
            p.restore()


def _beams(p, full, a, paper, dark):
    p.fillRect(full, _grad(0, 0, W, 0, lighten(a, -.38 if dark else -.2), lighten(a, -.22 if dark else -.02)))
    cx, cy, w, h, g = W * .68, H * .5, 250, 230, 16
    p.save()
    for k, spread in enumerate((1.0, 1.7, 2.6)):
        beam = QPainterPath(QPointF(cx - w, cy - h))
        beam.lineTo(cx - w, cy + h)
        beam.lineTo(-200, cy + h * spread * 2.4)
        beam.lineTo(-200, cy - h * spread * 2.4)
        p.setOpacity(.16)
        p.fillPath(beam, _grad(cx, 0, 0, 0, lighten(a, .3), a))
    p.restore()
    _glow(p, cx, cy, 900, lighten(a, .25), .55)
    for sx in (-1, 1):
        for sy in (-1, 1):
            # Panes lean, like light through an open window.
            x0, x1 = cx + sx * g / 2, cx + sx * w
            k0, k1 = (1 - .08 * (x0 - cx) / w * -1), (1 + .12 * (x1 - cx) / w)
            pane = QPainterPath(QPointF(x0, cy + sy * g / 2))
            pane.lineTo(x1, cy + sy * g / 2)
            pane.lineTo(x1, cy + sy * h * k1)
            pane.lineTo(x0, cy + sy * h * k0)
            pane.closeSubpath()
            p.fillPath(pane, _grad(cx - w, 0, cx + w, 0, lighten(a, .36), lighten(a, .2)))


def _hill(p, full, a, paper, dark):
    sky = lighten(a, .02)
    p.fillRect(full, _grad(0, 0, 0, H * .75, *(("#0b1430", "#1c2f63", "#4a5f93") if dark else
                                             (lighten(sky, -.02), lighten(sky, .16), "#dcebfb"))))
    if dark:
        _glow(p, W * .78, H * .2, 420, "#dfe8ff", .4)
        p.setBrush(QColor("#eef2ff"))
        p.drawEllipse(QPointF(W * .78, H * .2), 62, 62)
    p.setBrush(QColor(255, 255, 255, 34 if dark else 120))
    for x, y, k in ((380, 330, 1.3), (1150, 210, .8), (1900, 470, 1.1), (2350, 180, .7)):
        for dx, dy, r in ((-150, 18, 60), (-70, -8, 90), (40, -22, 110), (150, 12, 75), (0, 32, 80)):
            p.drawEllipse(QPointF(x + dx * k, y + dy * k), r * k * 1.5, r * k * .62)
    for y, amp, ph, ln, c1, c2 in ((H * .68, 60, 1.0, 620, "#6f9e3f", "#4d7d2c"),
                                   (H * .74, 120, 3.6, 760, "#86c440", "#3f8a22")):
        if dark:
            c1, c2 = mix(c1, "#0b1430", .62), mix(c2, "#0b1430", .68)
        p.fillPath(_wave(y, amp, ph, ln), _grad(0, y - amp, 0, H, c1, c2))


def _waves(p, full, a, paper, dark):
    warm = _turn(a, 95)
    p.fillRect(full, _grad(0, 0, W, H * .8, *((lighten(a, -.36), lighten(warm, -.3)) if dark else
                                             (lighten(a, .24), lighten(warm, .2)))))
    for i in range(6):
        c = _turn(a, i * 19)
        c = lighten(c, -.1 - .05 * i if dark else .16 - .05 * i)
        y = H * (.36 + .105 * i)
        p.setOpacity(.9)
        p.fillPath(_wave(y, 150 - i * 10, 1.1 + i * .9, 560 + i * 45),
                   _grad(0, y - 200, W, H, lighten(c, .1), lighten(c, -.07)))


def _ribbons(p, full, a, paper, dark):
    p.fillRect(full, QColor(mix(paper, a, .16)))
    for i, (x, w, turn) in enumerate(((-100, 900, 0), (520, 760, 48), (1080, 800, 96), (1700, 760, 150), (2200, 700, 200))):
        c = lighten(_turn(a, turn), -.16 if dark else .1)
        band = QPainterPath(QPointF(x, H + 20))
        band.cubicTo(x + 120, H * .55, x + 620, H * .5, x + 560, -20)
        band.lineTo(x + 560 + w, -20)
        band.cubicTo(x + 620 + w, H * .5, x + 120 + w, H * .55, x + w, H + 20)
        p.setOpacity(.8)
        p.fillPath(band, _grad(x, 0, x + w + 400, 0, lighten(c, .08), lighten(c, -.09)))


def _shapes(p, full, a, paper, dark):
    p.fillRect(full, QColor(mix(paper, a, .14)))
    tone = lambda turn, t: mix(paper, _turn(a, turn), t)
    p.setBrush(QColor(tone(0, .5)))
    p.drawRoundedRect(QRectF(-300, 820, 1300, 1100), 320, 320)
    p.setBrush(QColor(tone(-45, .42)))
    p.drawEllipse(QPointF(1960, 420), 560, 560)
    flower = QPainterPath()   # a soft twelve-sided cookie
    for i in range(361):
        t = math.radians(i)
        r = 430 + 38 * math.cos(12 * t)
        q = QPointF(1330 + r * math.cos(t), 1010 + r * math.sin(t))
        flower.lineTo(q) if i else flower.moveTo(q)
    p.fillPath(flower, QColor(tone(70, .55)))
    p.save()
    p.translate(620, 380)
    p.rotate(-32)
    p.setBrush(QColor(tone(25, .7)))
    p.drawRoundedRect(QRectF(-420, -130, 840, 260), 130, 130)
    p.restore()
    p.setBrush(QColor(tone(0, .85)))
    p.drawRoundedRect(QRectF(1980, 1120, 360, 360), 110, 110)


def _facets(p, full, a, paper, dark):
    plum = "#2c001e" if dark else "#77216f"
    p.fillRect(full, _grad(0, H, W, 0, plum, mix(plum, a, .55), a))
    for i, pts in enumerate((((0, 0), (1250, 0), (620, 900)), ((1250, 0), (2560, 0), (1700, 760)),
                             ((1250, 0), (1700, 760), (620, 900)), ((2560, 0), (2560, 980), (1700, 760)),
                             ((620, 900), (1700, 760), (1380, 1600)), ((0, 0), (620, 900), (0, 1250)),
                             ((1700, 760), (2560, 980), (2100, 1600)), ((0, 1250), (620, 900), (560, 1600)))):
        path = QPainterPath(QPointF(*pts[0]))
        for q in pts[1:]:
            path.lineTo(*q)
        path.closeSubpath()
        light = i % 3 == 0
        p.fillPath(path, QColor(255, 255, 255, 12 + 5 * (i % 4)) if light else QColor(0, 0, 0, 12 + 8 * (i % 3)))


def _planets(p, full, a, paper, dark):
    sun = "#faa41a"
    p.fillRect(full, _grad(0, 0, 0, H, *((lighten(a, -.3), lighten(a, -.18)) if dark else
                                        (lighten(a, .06), lighten(a, .3)))))
    p.setBrush(_grad(0, 250, 0, 1200, sun, "#f15d22"))
    p.drawEllipse(QPointF(1750, 700), 430, 430)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i in range(4):
        c = QColor("#ffffff")
        c.setAlphaF(.3 - i * .06)
        p.setPen(QPen(c, 7))
        p.drawEllipse(QPointF(1750, 700), 560 + i * 130, 560 + i * 130)
    p.setPen(Qt.PenStyle.NoPen)
    for y, amp, ph, ln, l in ((1120, 70, .4, 500, -.1), (1270, 60, 2.2, 420, -.17), (1420, 40, 4, 380, -.24)):
        p.fillPath(_wave(y, amp, ph, ln), QColor(lighten(a, l - (.1 if dark else 0))))


def save_wallpaper(look, pal, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = QImage(W, H, QImage.Format.Format_RGB32)
    p = QPainter(img)
    paint_wallpaper(p, QRectF(0, 0, W, H), look, pal)
    p.end()
    if not img.save(str(path), "PNG"):
        raise OSError(f"Could not save {path}")


# --- Miniature desktop ----------------------------------------------------------------------------

TILES = ("#e8593b", "#f2b52c", "#3aa65a", "#2f7fd6", "#8657c9", "#4a5560")


def _glyph(p, kind, c, s, color, width):
    p.setPen(QPen(QColor(color), width))
    p.setBrush(Qt.BrushStyle.NoBrush)
    if kind == "X":
        p.drawLine(c + QPointF(-s, -s), c + QPointF(s, s))
        p.drawLine(c + QPointF(-s, s), c + QPointF(s, -s))
    elif kind == "I":
        p.drawLine(c + QPointF(-s, 0), c + QPointF(s, 0))
    else:
        p.drawRect(QRectF(c.x() - s, c.y() - s, 2 * s, 2 * s))
    p.setPen(Qt.PenStyle.NoPen)


def _buttons(p, look, pal, area, k):
    w, h = (v * k for v in BUTTON_SIZE[look.buttons])
    gap, names = BUTTON_GAP[look.buttons] * k, {"X": "close", "I": "minimize", "A": "maximize"}
    edge = 0 if look.buttons in ("win11", "win10") else 10 * k
    letters = look.left or look.right
    x = area.left() + edge if look.left else area.right() - edge - len(letters) * w - (len(letters) - 1) * gap
    for ch in letters:
        box = QRectF(x, area.center().y() - h / 2, w, h)
        c = box.center()
        p.setPen(Qt.PenStyle.NoPen)
        if look.buttons == "lights":
            p.setBrush(QColor(LIGHTS[names[ch]]))
            p.drawEllipse(box)
        elif look.buttons == "winxp":
            p.setPen(QPen(QColor(255, 255, 255, 210), max(.6, k)))
            p.setBrush(QColor("#d8492b" if ch == "X" else lighten(pal["title"], .1)))
            p.drawRoundedRect(box, 3.5 * k, 3.5 * k)
            _glyph(p, ch, c, 4.5 * k, "#ffffff", 2 * k)
        else:
            if look.buttons == "discs":
                p.setBrush(QColor(mix(pal["title"], pal["title_fg"], .1)))
                p.drawEllipse(box)
            _glyph(p, ch, c, 4.6 * k, pal["title_fg"], max(.7, 1.3 * k))
        x += w + gap


def _bar(p, look, pal, rect, k, spec):
    """Draws the taskbar or dock and the thin top bar. Returns the space left for windows."""
    area, edge = QRectF(rect), spec["location"]
    p.setPen(Qt.PenStyle.NoPen)
    ink = QColor(pal["panel_fg"])

    def line(x, y, w, h=3.4, alpha=.75):
        c = QColor(ink)
        c.setAlphaF(alpha)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(x, y - h * k / 2, w * k, h * k), h * k / 2, h * k / 2)

    if spec["bar"]:
        top = QRectF(rect.left(), rect.top(), rect.width(), BAR_HEIGHT * k)
        p.fillRect(top, QColor(pal["panel"]))
        y = top.center().y()
        if spec["bar"] == "menu":
            for i, w in enumerate((34, 24, 24, 30)):
                line(top.left() + (16 + i * 46) * k, y, w, 4)
        elif spec["bar"] == "clock-left":
            line(top.left() + 18 * k, y, 48, 4)
        else:
            line(top.center().x() - 28 * k, y, 56, 4)
        for i in range(4):   # tray
            line(top.right() - (24 + i * 20) * k, y, 9, 9)
        area.setTop(top.bottom())

    t, n = spec["height"] * k, len(TILES)
    size = min(t * .6, 46 * k)
    step = size * 1.42
    tall = edge in ("left", "right")
    lift = 8 * k if spec["fit"] and spec["floating"] else 0
    side = area.height() if tall else area.width()
    long = n * step + 24 * k if spec["fit"] else side      # along the edge
    ahead = (side - long) / 2 if spec["centered"] else lift if spec["fit"] else 0
    bar = QRectF(area.right() - t - lift if edge == "right" else area.left() + (lift if tall else ahead),
                 area.bottom() - t - lift if edge == "bottom" else area.top() + (ahead if tall else lift),
                 t if tall else long, long if tall else t)
    {"left": lambda: area.setLeft(bar.right()), "right": lambda: area.setRight(bar.left()),
     "top": lambda: area.setTop(bar.bottom()), "bottom": lambda: area.setBottom(bar.top())}[edge]()
    p.save()
    if spec["hide"]:
        p.setOpacity(.4)   # there only when pointed at
    p.setBrush(QColor(pal["panel"]))
    r = t * .28 if spec["fit"] else 0
    p.drawRoundedRect(bar, r, r)
    tile_r = {"winxp": .12, "win10": .05, "pixel": .5}.get(look.id, .26) * size
    for i, c in enumerate(TILES):
        at = 12 * k + step * .15 if spec["fit"] or not spec["centered"] else (long - n * step) / 2
        at += i * step
        spot = QRectF(bar.center().x() - size / 2, bar.top() + at, size, size) if tall else \
            QRectF(bar.left() + at, bar.center().y() - size / 2, size, size)
        p.setBrush(QColor(pal["accent"] if i == 0 and look.id != "winxp" else c))
        p.drawRoundedRect(spot, tile_r, tile_r)
    if not spec["bar"] and tall:
        line(bar.center().x() - 13 * k, bar.bottom() - 26 * k, 26, 4)
        line(bar.center().x() - 9 * k, bar.bottom() - 14 * k, 18, 4)
    elif not spec["bar"]:
        line(bar.right() - 66 * k, bar.center().y() - 6 * k, 48, 4)
        line(bar.right() - 58 * k, bar.center().y() + 6 * k, 40, 4)
    p.restore()
    return area


def _window(p, look, pal, box, k, title):
    r = look.radius * k
    for i in range(10):   # shadow
        p.setBrush(QColor(0, 0, 0, 9))
        p.drawRoundedRect(box.adjusted(-i * k * 1.6, -i * k, i * k * 1.6, i * k * 2.2), r + i * k, r + i * k)
    frame = QPainterPath()
    frame.addRoundedRect(box, r, r)
    p.fillPath(frame, QColor(pal["window"]))
    p.save()
    p.setClipPath(frame, Qt.ClipOperation.IntersectClip)
    bar = QRectF(box.left(), box.top(), box.width(), look.title_height * k)
    p.fillRect(bar, _grad(0, bar.top(), 0, bar.bottom(), lighten(pal["title"], .13), pal["title"], pal["title"])
               if look.buttons == "winxp" else QColor(pal["title"]))
    _buttons(p, look, pal, bar, k)
    px = 13 * k
    if px >= 7:
        f = QFont(p.font())
        f.setPixelSize(round(px))
        p.setFont(f)
        p.setPen(QColor(pal["title_fg"]))
        align = Qt.AlignmentFlag.AlignLeft if look.title_align == "Left" else Qt.AlignmentFlag.AlignHCenter
        p.drawText(bar.adjusted(14 * k, 0, -14 * k, 0), align | Qt.AlignmentFlag.AlignVCenter, title)
        p.setPen(Qt.PenStyle.NoPen)
    side = QRectF(box.left(), bar.bottom(), box.width() * .27, box.bottom() - bar.bottom())
    view = QRectF(side.right(), bar.bottom(), box.right() - side.right(), side.height())
    p.fillRect(view, QColor(pal["view"]))
    soft, small = mix(pal["window"], pal["text"], .45), 3 * k
    for i in range(5):
        row = QRectF(side.left() + 10 * k, side.top() + (12 + i * 30) * k, side.width() - 20 * k, 24 * k)
        if i == 1:
            p.setBrush(QColor(pal["accent"]))
            p.drawRoundedRect(row, min(r, 6 * k), min(r, 6 * k))
        p.setBrush(QColor(pal["accent_fg"] if i == 1 else soft))
        p.drawRoundedRect(QRectF(row.left() + 10 * k, row.center().y() - 2.5 * k, row.width() * (.4 + .09 * (i % 3)), 5 * k), small, small)
    cols, gap = 3, 14 * k
    cw = (view.width() - gap * (cols + 1)) / cols
    for i in range(6):
        cell = QRectF(view.left() + gap + (i % cols) * (cw + gap), view.top() + gap + (i // cols) * (70 * k + gap), cw, 70 * k)
        p.setBrush(QColor(pal["button"] if i != 4 else mix(pal["view"], pal["accent"], .28)))
        p.drawRoundedRect(cell, min(r, 8 * k), min(r, 8 * k))
        p.setBrush(QColor(pal["accent"] if i in (0, 4) else soft))
        p.drawRoundedRect(QRectF(cell.left() + 12 * k, cell.bottom() - 18 * k, cell.width() * .5, 5 * k), small, small)
    button = QRectF(view.right() - 104 * k, view.bottom() - 42 * k, 90 * k, 28 * k)
    p.setBrush(QColor(pal["accent"]))
    p.drawRoundedRect(button, min(r, 14 * k), min(r, 14 * k))
    p.setBrush(QColor(pal["accent_fg"]))
    p.drawRoundedRect(QRectF(button.center().x() - 20 * k, button.center().y() - 2.5 * k, 40 * k, 5 * k), small, small)
    p.restore()


class _Drawer:
    """Draws the app drawer. Each method matches a layout in drawer/contents/ui."""

    def __init__(self, p, look, pal, screen, area, k, spec):
        self.p, self.look, self.pal, self.screen, self.area, self.k, self.spec = p, look, pal, screen, area, k, spec
        self.back, self.ink = QColor(pal["panel"]), QColor(pal["panel_fg"])
        self.icon_round = {"win10": .08, "winxp": .12, "pixel": .5}.get(look.id, .26)

    def corner(self, w, h, gap=0):
        """Where a start menu opens: next to the taskbar. Matches place() in main.qml."""
        a, s, edge, centered = self.area, self.screen, self.spec["location"], self.spec["centered"]
        if edge in ("left", "right"):
            return (a.left() + gap if edge == "left" else a.right() - w - gap,
                    a.center().y() - h / 2 if centered else a.top() + gap)
        return (s.center().x() - w / 2 if centered else a.left() + gap,
                a.top() + gap if edge == "top" else a.bottom() - h - gap)

    def soft(self, alpha, color=None):
        c = QColor(color or self.ink)
        c.setAlphaF(alpha)
        return c

    def box(self, x, y, w, h, color, r=0.0, border=None):
        self.p.setPen(QPen(border, max(.7, self.k)) if border else Qt.PenStyle.NoPen)
        self.p.setBrush(color)
        self.p.drawRoundedRect(QRectF(x, y, w, h), r, r)
        self.p.setPen(Qt.PenStyle.NoPen)

    def shadow(self, x, y, w, h, r):
        for i in range(8):
            self.box(x - i * self.k, y - i * self.k * .5, w + 2 * i * self.k, h + 1.5 * i * self.k, QColor(0, 0, 0, 10), r + i * self.k)

    def words(self, x, y, w, color=None, alpha=.7, h=4.5):
        """A line that stands for text, centred on y."""
        h *= self.k
        self.box(x, y - h / 2, w, h, self.soft(alpha, color), h / 2)

    def icon(self, x, y, size, n, r=None):
        self.box(x, y, size, size, QColor(TILES[(n * 5 + n // 6 * 2) % len(TILES)]), size * (self.icon_round if r is None else r))

    def app(self, cx, y, size, n, color=None):
        """An icon with its name below."""
        self.icon(cx - size / 2, y, size, n)
        w = size * (.75 + .12 * (n * 7 % 4))
        self.words(cx - w / 2, y + size + 8 * self.k, w, color)

    def grid(self, x, y, w, h, cols, rows, size, color=None, first=0):
        for i in range(cols * rows):
            self.app(x + (i % cols + .5) * w / cols, y + i // cols * h / rows + (h / rows - size - 12 * self.k) / 2, size, first + i, color)

    def search(self, x, y, w, h, r=None, color=None):
        color = QColor(color or self.ink)
        self.box(x, y, w, h, self.soft(.08, color), h / 2 if r is None else r, self.soft(.22, color))
        self.p.setPen(QPen(self.soft(.8, color), max(.8, 1.4 * self.k)))
        self.p.setBrush(Qt.BrushStyle.NoBrush)
        c, s = QPointF(x + 15 * self.k, y + h / 2 - self.k), 3.6 * self.k
        self.p.drawEllipse(c, s, s)
        self.p.drawLine(c + QPointF(s * .7, s * .7), c + QPointF(s * 1.6, s * 1.6))
        self.p.setPen(Qt.PenStyle.NoPen)
        self.words(x + 27 * self.k, y + h / 2, min(w * .35, 110 * self.k), color, .45)

    def paint(self):
        getattr(self, {"win11": "start11", "win10": "start10", "winxp": "startxp", "ipad": "library",
                       "pixel": "sheet", "popos": "floating"}.get(self.look.id, "pages"))()

    def start11(self):
        k, a = self.k, self.area
        w, h = 470 * k, min(430 * k, a.height() - 20 * k)
        (x, y), pad = self.corner(w, h, 10 * k), 22 * k
        self.shadow(x, y, w, h, 9 * k)
        self.box(x, y, w, h, self.back, 9 * k, self.soft(.18))
        self.search(x + pad, y + pad * .8, w - 2 * pad, 26 * k)
        top = y + pad * .8 + 46 * k
        self.words(x + pad * 1.4, top, 46 * k, alpha=.9)
        self.box(x + w - pad - 58 * k, top - 10 * k, 58 * k, 20 * k, self.soft(.07), 5 * k)
        self.words(x + w - pad - 46 * k, top, 34 * k)
        foot, rows = 42 * k, h * .40
        self.grid(x + pad, top + 12 * k, w - 2 * pad, rows, 6, 3, 23 * k)
        low = top + 12 * k + rows + 14 * k
        self.words(x + pad * 1.4, low, 78 * k, alpha=.9)
        for i in range(4):
            cx, cy = x + pad * 1.4 + i % 2 * (w / 2 - pad), low + (16 + i // 2 * 28) * k
            if cy + 20 * k < y + h - foot:
                self.icon(cx, cy, 18 * k, i + 3)
                self.words(cx + 27 * k, cy + 6 * k, (70 + i * 9) * k)
                self.words(cx + 27 * k, cy + 14 * k, 48 * k, alpha=.4, h=3.5)
        self.box(x + k, y + h - foot, w - 2 * k, foot - k, self.soft(.05), 8 * k)
        self.box(x + pad * 1.5, y + h - foot / 2 - 8 * k, 16 * k, 16 * k, self.soft(.55), 8 * k)
        self.words(x + pad * 1.5 + 25 * k, y + h - foot / 2, 54 * k)
        self.power(x + w - pad * 1.9, y + h - foot / 2)

    def power(self, x, y, color=None):
        s = 5 * self.k
        self.p.setPen(QPen(self.soft(.85, color), max(.8, 1.5 * self.k)))
        self.p.setBrush(Qt.BrushStyle.NoBrush)
        self.p.drawArc(QRectF(x - s, y - s, 2 * s, 2 * s), 125 * 16, 290 * 16)
        self.p.drawLine(QPointF(x, y - s * 1.2), QPointF(x, y - s * .1))
        self.p.setPen(Qt.PenStyle.NoPen)

    def start10(self):
        k, a = self.k, self.area
        w, h = 520 * k, min(430 * k, a.height() - 16 * k)
        x, y = self.corner(w, h)
        self.box(x, y, w, h, self.back)
        for i in range(4):
            self.box(x + 12 * k, y + h - (148 - i * 31) * k, 13 * k, 13 * k, self.soft(.6), (6.5 if i == 0 else 2) * k)
        self.power(x + 18.5 * k, y + h - 17 * k)
        row, yy = 27 * k, y + 18 * k
        for i in range(40):
            if yy > y + h - 56 * k:
                break
            if i % 4 == 0:
                self.words(x + 50 * k, yy, 8 * k, alpha=.9, h=6)
            else:
                self.icon(x + 49 * k, yy - 9 * k, 18 * k, i)
                self.words(x + 78 * k, yy, (56 + i * 23 % 48) * k)
            yy += row
        self.search(x + 44 * k, y + h - 32 * k, 178 * k, 25 * k, 0)
        tx, ts = x + 238 * k, (w - 250 * k) / 3
        for i in range(8):
            cx, cy = tx + i % 3 * ts, y + 12 * k + i // 3 * ts
            self.box(cx + k, cy + k, ts - 3 * k, ts - 3 * k, QColor(self.pal["accent"]))
            self.box(cx + ts * .33, cy + ts * .21, ts * .32, ts * .32, self.soft(.92, self.pal["accent_fg"]), 2 * k)
            self.words(cx + ts * .2, cy + ts * .78, ts * .55, self.pal["accent_fg"], .9)

    def startxp(self):
        k, a, dark = self.k, self.area, self.pal["dark"]
        w, h = 330 * k, min(390 * k, a.height() - 14 * k)
        (x, y), head, foot = self.corner(w, h), 48 * k, 34 * k
        paper = QColor("#25272d" if dark else "#ffffff")
        side = QColor(mix(paper.name(), self.pal["panel"], .55 if dark else .22))
        text, light = "#f0f0f0" if dark else "#1b1b1b", lighten(self.pal["panel"], .08)
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, y, w, h + 10 * k), 7 * k, 7 * k)
        self.p.save()
        self.p.setClipRect(QRectF(x, y, w, h), Qt.ClipOperation.IntersectClip)
        self.p.fillPath(path, self.back)
        self.p.setClipPath(path, Qt.ClipOperation.IntersectClip)
        self.p.fillRect(QRectF(x, y, w, head), _grad(0, y, 0, y + head, light, self.pal["panel"], light))
        self.p.restore()
        self.box(x + 8 * k, y + 7 * k, 34 * k, 34 * k, paper, 4 * k, QColor("#ffffff"))
        self.box(x + 19 * k, y + 14 * k, 12 * k, 12 * k, self.soft(.6, text), 6 * k)
        self.box(x + 15 * k, y + 28 * k, 20 * k, 9 * k, self.soft(.6, text), 4 * k)
        self.words(x + 54 * k, y + head / 2, 82 * k, alpha=.95, h=8)
        self.box(x, y + head, w, 2 * k, QColor("#e78f2f"))
        mid, body = x + w * .54, h - head - foot - 2 * k
        top = y + head + 2 * k
        self.box(x + k, top, w * .54 - k, body, paper)
        self.box(mid, top, w * .46 - k, body, side)
        step = (body - 62 * k) / 7
        for i in range(7):
            self.icon(x + 12 * k, top + 5 * k + i * step, min(22 * k, step * .8), i)
            self.words(x + 43 * k, top + 5 * k + i * step + min(22 * k, step * .8) / 2, (54 + i * 17 % 40) * k, text)
        self.box(x + 10 * k, top + body - 56 * k, w * .54 - 20 * k, max(.7, k), self.soft(.2, text))
        self.words(x + w * .27 - 36 * k, top + body - 42 * k, 72 * k, text, .9)
        self.search(x + 10 * k, top + body - 29 * k, w * .54 - 20 * k, 21 * k, 2 * k, text)
        for i in range(6):
            yy = top + (16 + i * 27 + (8 if i > 3 else 0)) * k
            self.icon(mid + 10 * k, yy - 8 * k, 16 * k, i + 2)
            self.words(mid + 34 * k, yy, (62 + i * 13 % 30) * k, text)
        for i, color in enumerate(("#e7a33a", "#d8492b")):
            bx = x + w - (186 - i * 78) * k
            self.box(bx, y + h - foot / 2 - 7 * k, 14 * k, 14 * k, QColor(color), 3 * k)
            self.words(bx + 20 * k, y + h - foot / 2, (44 if i == 0 else 74) * k, alpha=.9)

    def pages(self):   # macOS and Ubuntu
        k, s, mac = self.k, self.screen, self.look.id == "macos"
        white = "#ffffff"
        w = (190 if mac else 260) * k
        self.search(s.center().x() - w / 2, s.top() + 26 * k, w, (24 if mac else 30) * k, 5 * k if mac else None, white)
        cols, rows = (7, 5) if mac else (8, 4)
        top = s.top() + 68 * k
        h = s.bottom() - 42 * k - top
        self.grid(s.left() + s.width() * .08, top, s.width() * .84, h, cols, rows, min(h / rows * .52, 54 * k), white)
        for i in range(3):
            self.box(s.center().x() + (i - 1) * 16 * k - 3 * k, s.bottom() - 26 * k, 6 * k, 6 * k, self.soft(1 if i == 0 else .4, white), 3 * k)

    def library(self):   # iPad
        k, s, white = self.k, self.screen, "#ffffff"
        self.search(s.center().x() - s.width() * .25, s.top() + 22 * k, s.width() * .5, 30 * k, 9 * k, white)
        top, cols, rows = s.top() + 66 * k, 4, 2
        cell = min((s.bottom() - top) / rows, s.width() * .84 / cols)
        size = cell - 34 * k
        for i in range(cols * rows):
            x = s.center().x() + (i % cols - cols / 2) * cell * 1.1 + (cell * 1.1 - size) / 2
            y = top + i // cols * cell + 4 * k
            self.box(x, y, size, size, self.soft(.2, white), size * .19)
            small, gap = size * .36, size * .09
            for j in range(4):
                ix, iy = x + gap * 1.1 + j % 2 * (small + gap), y + gap * 1.1 + j // 2 * (small + gap)
                if j < 3:
                    self.icon(ix, iy, small, i * 3 + j)
                else:
                    for m in range(4):
                        self.icon(ix + m % 2 * small * .53, iy + m // 2 * small * .53, small * .45, i + m + 2)
            self.words(x + size * .25, y + size + 11 * k, size * .5, white, .85)

    def sheet(self):   # Pixel
        k, s = self.k, self.screen
        w, y = s.width() * .86, s.top() + 34 * k
        x, r = s.center().x() - w / 2, 22 * k
        self.box(x, y, w, s.bottom() - y + r, self.back, r)
        self.box(s.center().x() - 14 * k, y + 9 * k, 28 * k, 3 * k, self.soft(.4), 1.5 * k)
        self.search(x + 30 * k, y + 24 * k, w - 60 * k, 38 * k)
        top, row, size = y + 72 * k, 76 * k, 40 * k
        self.grid(x + 24 * k, top, w - 48 * k, row, 7, 1, size, first=3)
        self.box(x + 24 * k, top + row + 2 * k, w - 48 * k, max(.7, k), self.soft(.15))
        self.grid(x + 24 * k, top + row + 8 * k, w - 48 * k, row * 6, 7, 6, size, first=9)

    def floating(self):   # Pop!_OS
        k, s = self.k, self.screen
        w, h = s.width() * .84, s.height() * .78
        x, y = s.center().x() - w / 2, s.center().y() - h / 2
        self.box(x, y, w, h, self.back, 13 * k, self.soft(.2))
        self.search(s.center().x() - 120 * k, y + 18 * k, 240 * k, 27 * k)
        tabs = 58 * k
        self.grid(x + 18 * k, y + 54 * k, w - 36 * k, h - 54 * k - tabs - 8 * k, 7, 3, min(46 * k, h * .11))
        self.box(x + 18 * k, y + h - tabs - 6 * k, w - 36 * k, max(.7, k), self.soft(.15))
        n, cell = 8, min(84 * k, (w - 40 * k) / 8)
        for i in range(n):
            cx = s.center().x() + (i - n / 2) * cell
            if i == 0:
                self.box(cx + 2 * k, y + h - tabs, cell - 4 * k, tabs - 8 * k, self.soft(.35, self.pal["accent"]), 8 * k)
            self.box(cx + cell / 2 - 8 * k, y + h - tabs + 10 * k, 16 * k, 16 * k, self.soft(.7), 4 * k)
            self.words(cx + cell * .24, y + h - tabs + 37 * k, cell * .52, h=4)


# What lies over the wallpaper behind the drawers that fill the screen. Matches main.qml.
VEILS = {"macos": "#8c14141e", "ipad": "#80202433", "pixel": "#59000000", "ubuntu": "#f0262626", "popos": "#59000000"}


def paint_desktop(p, rect, look, pal, title="Files", wallpaper=True, spec=None, drawer=False, picture=None):
    """A small working picture of the look. Sizes match a 1280 pixel wide screen."""
    k = rect.width() / 1280 * 1.35
    spec = spec or taskbar(look)
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if wallpaper and picture:   # cropped to fill, as Plasma does
        s = max(rect.width() / picture.width(), rect.height() / picture.height())
        part = QRectF(0, 0, rect.width() / s, rect.height() / s)
        part.moveCenter(QRectF(picture.rect()).center())
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(rect, picture, part)
    elif wallpaper:
        paint_wallpaper(p, rect, look.id, pal)
    else:
        p.fillRect(rect, QColor(mix(pal["window"], pal["text"], .25)))
    p.setPen(Qt.PenStyle.NoPen)
    if drawer:
        p.setClipRect(rect, Qt.ClipOperation.IntersectClip)
        veil = VEILS.get(look.id)
        if veil:   # these cover the taskbar too
            p.fillRect(rect, QColor(veil))
        _Drawer(p, look, pal, rect, rect if veil else _bar(p, look, pal, rect, k, spec), k, spec).paint()
        p.restore()
        return
    area = _bar(p, look, pal, rect, k, spec)
    w, h = area.width() * .56, min(area.height() * .74, 340 * k)
    _window(p, look, pal, QRectF(area.center().x() - w / 2, area.center().y() - h / 2, w, h), k, title)
    p.restore()
