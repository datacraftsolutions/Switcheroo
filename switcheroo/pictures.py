"""The user's own wallpaper pictures. Each is copied, so moving or deleting the original changes nothing."""
import hashlib
import math
import os
import shutil
from functools import lru_cache
from pathlib import Path

from PyQt6.QtCore import QSize
from PyQt6.QtGui import QImageReader

from .color import from_oklab, oklab
from .engine import DATA, SwitcherooError

FOLDER = DATA / "switcheroo/pictures"
KINDS = {b"png": "png", b"jpeg": "jpg", b"webp": "webp"}   # what Qt calls them, and the file endings
LARGEST = 100_000_000


def keep(path):
    """Copy a picture. Returns the name to store in a Choice."""
    path = Path(path)
    try:
        if path.stat().st_size > LARGEST:
            raise SwitcherooError(f"{path.name} is too big. Pick a picture below 100 MB")
        reader = QImageReader(str(path))
        reader.setDecideFormatFromContent(True)
        kind = KINDS.get(bytes(reader.format()))
        reader.setScaledSize(QSize(64, 64))
        if not kind or reader.read().isNull():
            raise SwitcherooError(f"{path.name} cannot be used. Pick a PNG, JPEG or WebP picture")
        name = f"{hashlib.sha256(path.read_bytes()).hexdigest()[:16]}.{kind}"
        target = FOLDER / name
        FOLDER.mkdir(parents=True, exist_ok=True)
        if target.exists():
            os.utime(target)   # counts as new, see engine.clean_generated
        else:
            work = target.with_name("." + name)
            shutil.copyfile(path, work)
            os.replace(work, target)
    except OSError as e:
        raise SwitcherooError(f"Could not open {path.name}: {e.strerror}") from e
    return name


def find(name):
    """The file, or None if there is no picture or it is gone. The look's own wallpaper is used then."""
    return FOLDER / name if name and (FOLDER / name).is_file() else None


@lru_cache(maxsize=24)
def _read(path, width, _changed):
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)   # phones store which way is up separately
    size = reader.size()
    if size.width() > width:
        reader.setScaledSize(QSize(width, max(1, round(size.height() * width / size.width()))))
    return reader.read()


def load(name, width=1600):
    """The picture for a preview, or None."""
    path = find(name)
    image = _read(path, width, path.stat().st_mtime) if path else None
    return None if image is None or image.isNull() else image


def main_color(name):
    """The most noticeable color, or None for a picture without any, such as a black and white one."""
    image = load(name, 160)
    if image is None:
        return None
    groups = {}   # by hue: colorful pixels count for more than many dull ones
    for y in range(0, image.height(), 2):
        for x in range(0, image.width(), 2):
            L, a, b = oklab(image.pixelColor(x, y).name())
            chroma = math.hypot(a, b)
            if chroma < .04 or not .2 < L < .95:
                continue
            weight = chroma ** 1.5
            g = groups.setdefault(int((math.atan2(b, a) + math.pi) / (2 * math.pi) * 18) % 18, [0, 0, 0, 0])
            for i, v in enumerate((1, L, a, b)):
                g[i] += v * weight
    if not groups:
        return None
    total, L, a, b = max(groups.values())
    L, a, b = L / total, a / total, b / total
    # Strong enough for buttons, and neither too dark nor too pale
    stretch = max(1, .11 / max(.001, math.hypot(a, b)))
    return from_oklab(max(.48, min(.68, L)), a * stretch, b * stretch)
