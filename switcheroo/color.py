"""Color maths. Shades are made in OKLab, so a step looks the same size on every hue."""
import math


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def _lin(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _unlin(v):
    v = max(0.0, min(1.0, v))
    return 255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def oklab(h):
    r, g, b = (_lin(v) for v in rgb(h))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def from_oklab(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return to_hex(tuple(_unlin(v) for v in (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)))


def lighten(h, amount):
    L, a, b = oklab(h)
    return from_oklab(max(0.0, min(1.0, L + amount)), a, b)


def mix(x, y, t):
    p, q = oklab(x), oklab(y)
    return from_oklab(*(i + (j - i) * t for i, j in zip(p, q)))


def surface(h, accent, shade, tint):
    """Shift a background: shade -100..100 is darker..lighter, tint 0..100 adds accent color."""
    L, a, b = oklab(h)
    _, aa, ab = oklab(accent)
    # Dark backgrounds stop at 0.42, the lightest that still leaves text easy to read.
    top = 0.42 if L < 0.5 else 0.995
    L = max(0.12, min(top, L + shade / 100 * 0.13))
    c = math.hypot(aa, ab) or 1
    t = tint / 100
    # Pale backgrounds turn neon with much color in them, so they take less.
    strength = (0.05 if L < 0.5 else 0.034) * min(1, c / 0.1)
    return from_oklab(L, a + (aa / c * strength - a) * t, b + (ab / c * strength - b) * t)


def luminance(h):
    r, g, b = (_lin(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(x, y):
    p, q = sorted((luminance(x), luminance(y)), reverse=True)
    return (p + 0.05) / (q + 0.05)


def readable(color, backgrounds, ratio):
    """Move a text color towards black or white until it is readable on every background."""
    worst = lambda c: min(contrast(c, b) for b in backgrounds)
    end = max(("#000000", "#ffffff"), key=worst)
    for i in range(21):
        c = mix(color, end, i / 20)
        if worst(c) >= ratio:
            return c
    return end


def on(color):
    """Text for a filled button."""
    if contrast("#ffffff", color) >= 3.5:
        return "#ffffff"
    return max(("#ffffff", "#101010"), key=lambda c: contrast(c, color))
