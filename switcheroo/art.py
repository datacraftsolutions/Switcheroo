"""Original wallpapers, and the miniature desktop used for previews."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QRadialGradient)

from .color import lighten, mix, oklab, from_oklab
from .generate import BUTTON_GAP, BUTTON_SIZE, LIGHTS
from .looks import BAR_HEIGHT, dock_height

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


def _bar(p, look, pal, rect, k, dock):
    """Draws the taskbar or dock and the thin top bar. Returns the space left for windows."""
    spec, area = look.panel, QRectF(rect)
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

    t, n = dock_height(look, dock) * k, len(TILES)
    size = min(t * .6, 46 * k)
    step = size * 1.42
    if spec["location"] == "left":
        bar = QRectF(area.left(), area.top(), t, area.height())
        area.setLeft(bar.right())
    elif spec["fit"]:
        lift = 8 * k if spec["floating"] else 0
        w = n * step + 24 * k
        bar = QRectF(area.center().x() - w / 2, area.bottom() - t - lift, w, t)
        area.setBottom(bar.top())
    else:
        bar = QRectF(area.left(), area.bottom() - t, area.width(), t)
        area.setBottom(bar.top())
    p.setBrush(QColor(pal["panel"]))
    r = t * .28 if spec["fit"] else 0
    p.drawRoundedRect(bar, r, r)
    tile_r = {"winxp": .12, "win10": .05, "pixel": .5}.get(look.id, .26) * size
    for i, c in enumerate(TILES):
        if spec["location"] == "left":
            spot = QRectF(bar.center().x() - size / 2, bar.top() + step * (i + .25), size, size)
        else:
            start = bar.left() + 12 * k + step * .15 if spec["fit"] or not spec["centered"] else bar.center().x() - n * step / 2
            spot = QRectF(start + i * step, bar.center().y() - size / 2, size, size)
        p.setBrush(QColor(pal["accent"] if i == 0 and look.id != "winxp" else c))
        p.drawRoundedRect(spot, tile_r, tile_r)
    if not spec["bar"]:
        line(bar.right() - 66 * k, bar.center().y() - 6 * k, 48, 4)
        line(bar.right() - 58 * k, bar.center().y() + 6 * k, 40, 4)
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


def paint_desktop(p, rect, look, pal, title="Files", wallpaper=True, dock=100):
    """A small working picture of the look. Sizes match a 1280 pixel wide screen."""
    k = rect.width() / 1280 * 1.35
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if wallpaper:
        paint_wallpaper(p, rect, look.id, pal)
    else:
        p.fillRect(rect, QColor(mix(pal["window"], pal["text"], .25)))
    p.setPen(Qt.PenStyle.NoPen)
    area = _bar(p, look, pal, rect, k, dock)
    w, h = area.width() * .56, min(area.height() * .74, 340 * k)
    _window(p, look, pal, QRectF(area.center().x() - w / 2, area.center().y() - h / 2, w, h), k, title)
    p.restore()
