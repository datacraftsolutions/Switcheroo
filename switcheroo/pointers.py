"""Mouse pointers, drawn for each look and written as an Xcursor theme."""
import math
import struct

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QConicalGradient, QImage, QPainter, QPainterPath, QPen, QPolygonF, QTransform

# fill, outline, outline width, corner roundness, and what "busy" looks like
STYLES = {
    "win11": ("#ffffff", "#1a1a1a", 1.0, .7, "ring"),
    "win10": ("#ffffff", "#000000", 1.0, 0, "dots"),
    "winxp": ("#ffffff", "#000000", 1.1, 0, "hourglass"),
    "macos": ("#000000", "#ffffff", 1.3, .4, "wheel"),
    "ipad": ("#6e6e73", "#ffffff", 1.0, 1, "spokes"),
    "pixel": ("#1c1b1f", "#ffffff", 1.4, 2.2, "ring"),
    "ubuntu": ("#1d1d1d", "#ffffff", 1.3, 1.3, "ring"),
    "popos": ("#333130", "#ffffff", 1.2, .9, "ring"),
}
SIZES = (24, 32, 36, 48, 64, 72)
FRAMES, DELAY = 18, 50
BOX = 32   # everything is drawn in a 32 unit box at nominal size 24

# Other names that programs use for the same pointer
ALIASES = {
    "default": "arrow left_ptr top_left_arrow right_ptr center_ptr",
    "pointer": "hand1 hand2 pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106",
    "text": "ibeam xterm",
    "wait": "watch",
    "progress": "half-busy left_ptr_watch 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd "
                "3ecb610c1bf2410f44200f48c40d3599",
    "crosshair": "cross tcross",
    "help": "left_ptr_help question_arrow whats_this 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b",
    "not-allowed": "circle crossed_circle forbidden no-drop dnd-no-drop 03b6e0fcb3499374a867c041f52298f0",
    "openhand": "grab",
    "closedhand": "grabbing dnd-move dnd-none move 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f "
                  "fcf21c00b30f7e3f83fe0dfd12e71cff",
    "fleur": "all-scroll size_all",
    "size_ver": "n-resize s-resize ns-resize sb_v_double_arrow v_double_arrow row-resize split_v top_side bottom_side "
                "00008160000006810000408080010102",
    "size_hor": "e-resize w-resize ew-resize sb_h_double_arrow h_double_arrow col-resize split_h left_side right_side",
    "size_fdiag": "nw-resize se-resize nwse-resize top_left_corner bottom_right_corner",
    "size_bdiag": "ne-resize sw-resize nesw-resize top_right_corner bottom_left_corner",
    "copy": "dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8",
    "alias": "link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8",
}


def _poly(*points):
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(*p) for p in points]))
    path.closeSubpath()
    return path


def _pill(x, y, w, h, turn=0, r=None):
    path = QPainterPath()
    r = min(w, h) / 2 if r is None else r
    path.addRoundedRect(QRectF(x, y, w, h), r, r)
    if turn:
        c = QPointF(x + w / 2, y + h / 2)
        path = QTransform().translate(c.x(), c.y()).rotate(turn).translate(-c.x(), -c.y()).map(path)
    return path


def _circle(x, y, r):
    path = QPainterPath()
    path.addEllipse(QPointF(x, y), r, r)
    return path


def _arrow():
    return _poly((5, 4), (5, 21.6), (9.1, 17.7), (11.9, 24), (14.7, 22.8), (11.9, 16.6), (17.6, 16.6))


def _hand(fingers, thumb):
    """`fingers` are the tops of the four fingers, from the index finger to the little one."""
    path = _pill(9, 15, 14.2, 11.5, r=4)
    for i, top in enumerate(fingers):
        path = path.united(_pill(9 + i * 3.55, top, 3.55, 20 - top))
    return path.united(_pill(*thumb)).simplified()


def _double(turn, head=4.4):
    a, b, deep = 16 - head, 16 + head, head + .6
    path = _poly((16, 5), (b, 5 + deep), (17.1, 5 + deep), (17.1, 27 - deep), (b, 27 - deep), (16, 27), (a, 27 - deep),
                 (14.9, 27 - deep), (14.9, 5 + deep), (a, 5 + deep))
    return QTransform().translate(16, 16).rotate(turn).translate(-16, -16).map(path)


def _ibeam():
    return _poly((12, 6), (15, 6), (16, 7), (17, 6), (20, 6), (20, 7.6), (17.6, 7.6), (16.8, 8.6), (16.8, 23.4), (17.6, 24.4),
                 (20, 24.4), (20, 26), (17, 26), (16, 25), (15, 26), (12, 26), (12, 24.4), (14.4, 24.4), (15.2, 23.4),
                 (15.2, 8.6), (14.4, 7.6), (12, 7.6))


class Artist:
    def __init__(self, look, accent):
        self.fill, self.line, self.width, self.round, self.busy_kind = STYLES[look]
        self.accent, self.disc = accent, look == "ipad"

    def shape(self, p, path, fill=None, line=None):
        fill, line = QColor(fill or self.fill), QColor(line or self.line)
        join = Qt.PenJoinStyle.RoundJoin if self.round else Qt.PenJoinStyle.MiterJoin
        p.setBrush(line)
        p.setPen(QPen(line, self.width * 2 + self.round, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, join))
        p.drawPath(path)
        p.setBrush(fill)   # a little pen in the fill color rounds the corners
        p.setPen(QPen(fill, self.round, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, join) if self.round
                 else QPen(Qt.PenStyle.NoPen))
        p.drawPath(path)

    def main(self, p):
        if self.disc:
            p.setPen(QPen(QColor(255, 255, 255, 190), 1.2))
            p.setBrush(QColor(110, 110, 115, 165))
            p.drawEllipse(QPointF(16, 16), 8.2, 8.2)
        else:
            self.shape(p, _arrow())

    def badge(self, p, kind):
        """The small mark next to the arrow."""
        x, y = 23, 22
        self.shape(p, _circle(x, y, 5), self.accent, "#ffffff")
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#ffffff"), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if kind == "copy":
            p.drawLine(QPointF(x - 2.6, y), QPointF(x + 2.6, y))
            p.drawLine(QPointF(x, y - 2.6), QPointF(x, y + 2.6))
        elif kind == "alias":
            p.drawPolyline(QPolygonF([QPointF(x - 2, y + 2), QPointF(x + 2, y - 2)]))
            p.drawPolyline(QPolygonF([QPointF(x - 1, y - 2), QPointF(x + 2, y - 2), QPointF(x + 2, y + 1)]))
        else:
            hook = QPainterPath(QPointF(x - 1.7, y - 1.4))
            hook.cubicTo(x - 1.6, y - 3.7, x + 2, y - 3.5, x + 1.7, y - 1.3)
            hook.cubicTo(x + 1.5, y - .2, x, y - .2, x, y + 1)
            p.drawPath(hook)
            p.drawPoint(QPointF(x, y + 3))

    def busy(self, p, c, r, t):
        """One moment of the waiting animation. t runs from 0 to 1."""
        x, y = c
        if self.busy_kind == "ring":
            box = QRectF(x - r, y - r, 2 * r, 2 * r)
            w = r * .42
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(self.line), w + 1.6))
            p.drawEllipse(box)
            p.setPen(QPen(QColor(self.fill), w))
            p.drawEllipse(box)
            p.setPen(QPen(QColor(self.accent), w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(box, int(-t * 360 * 16), int(110 * 16))
        elif self.busy_kind in ("dots", "spokes"):
            n = 8
            for i in range(n):
                a = 2 * math.pi * i / n
                age = (t * n - i) % n / n
                q = QPointF(x + math.sin(a) * r, y - math.cos(a) * r)
                color = QColor(self.accent if self.busy_kind == "dots" else self.fill)
                if self.busy_kind == "dots":
                    p.setPen(QPen(QColor("#ffffff"), .7))
                    p.setBrush(color)
                    size = r * (.27 - .17 * age)
                    p.drawEllipse(q, size, size)
                else:
                    inner = QPointF(x + math.sin(a) * r * .5, y - math.cos(a) * r * .5)
                    p.setPen(QPen(QColor(255, 255, 255, 220), r * .3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    p.drawLine(inner, q)
                    color.setAlphaF(1 - .75 * age)
                    p.setPen(QPen(color, r * .18, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    p.drawLine(inner, q)
        elif self.busy_kind == "wheel":   # a turning color wheel in the accent's neighbours
            g = QConicalGradient(QPointF(x, y), -t * 360)
            base = QColor(self.accent).hslHueF()
            for i in range(7):
                g.setColorAt(i / 6, QColor.fromHslF((max(base, 0) + (i % 6) / 6) % 1, .75, .58))
            p.setPen(QPen(QColor("#ffffff"), 1.3))
            p.setBrush(g)
            p.drawEllipse(QPointF(x, y), r, r)
        else:   # hourglass: the sand runs down, then it turns over
            run = min(1, t / .8)
            p.save()
            p.translate(x, y)
            p.rotate(0 if t < .8 else (t - .8) / .2 * 180)
            k = r / 9
            p.scale(k, k)
            glass = _poly((-5.5, -8), (5.5, -8), (5.5, -5.5), (1, 0), (5.5, 5.5), (5.5, 8), (-5.5, 8), (-5.5, 5.5), (-1, 0), (-5.5, -5.5))
            self.shape(p, glass)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(self.accent))
            p.setClipPath(glass, Qt.ClipOperation.IntersectClip)
            p.drawRect(QRectF(-6, -7 + 7 * run, 12, 7 - 7 * run))
            p.drawRect(QRectF(-6, 7.2 - 4.5 * run, 12, 4.5 * run))
            p.setBrush(QColor(self.line))
            p.setClipping(False)
            for top in (-9, 7.6):
                p.drawRect(QRectF(-6.6, top, 13.2, 1.5))
            p.restore()

    def draw(self, p, name, t=0):
        """Draw one pointer and return its hot spot."""
        center, tip = (16, 16), ((16, 16) if self.disc else (5, 4))
        if name == "default":
            self.main(p)
            return tip
        if name in ("copy", "alias", "help"):
            self.main(p)
            self.badge(p, name)
            return tip
        if name == "progress":
            self.main(p)
            self.busy(p, (23.5, 10 if not self.disc else 23), 4.6, t)
            return tip
        if name == "wait":
            self.busy(p, center, 9, t)
            return center
        if name == "pointer" and self.disc:
            p.setPen(QPen(QColor(255, 255, 255, 220), 1.2))
            p.setBrush(QColor(self.accent))
            p.drawEllipse(QPointF(16, 16), 6, 6)
            return center
        if name in ("pointer", "openhand", "closedhand"):
            tops, thumb = {"pointer": ((4, 11, 11.8, 13), (5.2, 14.6, 3.6, 9, -38)),
                           "openhand": ((7.4, 5.8, 6.6, 9), (5.6, 14.6, 3.6, 9, -38)),
                           "closedhand": ((12.4, 11.6, 11.8, 13), (6.6, 15.6, 3.8, 7, -24))}[name]
            self.shape(p, _hand(tops, thumb))
            line = QColor(self.line)
            p.setPen(QPen(line, .9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for i in (1, 2, 3):   # lines between the fingers
                x = 9 + i * 3.55
                p.drawLine(QPointF(x, max(tops[i - 1], tops[i]) + 1.8), QPointF(x, 18))
            return (10.8, 4) if name == "pointer" else (16, 15)
        if name == "text":
            self.shape(p, _ibeam())
        elif name == "vertical-text":
            self.shape(p, QTransform().translate(16, 16).rotate(90).translate(-16, -16).map(_ibeam()))
        elif name == "crosshair":
            self.shape(p, _pill(15.2, 5, 1.6, 22, r=0).united(_pill(5, 15.2, 22, 1.6, r=0)))
        elif name == "not-allowed":
            ring = _circle(16, 16, 9).subtracted(_circle(16, 16, 6.2)).united(_pill(14.6, 8, 2.8, 16, -45, 0))
            self.shape(p, ring, "#d9363e", "#ffffff")
        elif name == "fleur":
            self.shape(p, _double(0, 3).united(_double(90, 3)))
        elif name in ("zoom-in", "zoom-out"):
            lens = _circle(14, 14, 7.5).united(_pill(18, 20.4, 9.5, 3.4, 45))
            self.shape(p, lens)
            p.setPen(QPen(QColor(self.line), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(10.8, 14), QPointF(17.2, 14))
            if name == "zoom-in":
                p.drawLine(QPointF(14, 10.8), QPointF(14, 17.2))
            return 14, 14
        else:
            self.shape(p, _double({"size_ver": 0, "size_hor": 90, "size_fdiag": -45, "size_bdiag": 45}[name]))
        return center


NAMES = (*ALIASES, "vertical-text", "zoom-in", "zoom-out")


def picture(artist, name, size, t=0):
    k = size / 24
    side = math.ceil(BOX * k)
    img = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(k, k)
    x, y = artist.draw(p, name, t)
    p.end()
    return img, (min(side - 1, int(x * k)), min(side - 1, int(y * k)))


def xcursor(artist, name):
    """The file format is described in the Xcursor manual page."""
    frames = FRAMES if name in ("wait", "progress") else 1
    toc, chunks, at = [], [], 16 + 12 * len(SIZES) * frames
    for size in SIZES:
        for i in range(frames):
            img, (hx, hy) = picture(artist, name, size, i / frames)
            pixels = img.constBits().asstring(img.sizeInBytes())
            chunk = struct.pack("<9I", 36, 0xFFFD0002, size, 1, img.width(), img.height(), hx, hy,
                                DELAY if frames > 1 else 0) + pixels
            toc.append(struct.pack("<3I", 0xFFFD0002, size, at))
            chunks.append(chunk)
            at += len(chunk)
    return struct.pack("<4s3I", b"Xcur", 16, 0x10000, len(toc)) + b"".join(toc) + b"".join(chunks)


def save_theme(look, accent, folder, title):
    cursors = folder / "cursors"
    cursors.mkdir(parents=True, exist_ok=True)
    artist = Artist(look, accent)
    for name in NAMES:
        (cursors / name).write_bytes(xcursor(artist, name))
        for other in ALIASES.get(name, "").split():
            (cursors / other).unlink(missing_ok=True)
            (cursors / other).symlink_to(name)
    (folder / "index.theme").write_text(f"[Icon Theme]\nName={title}\nInherits=breeze_cursors\n")
