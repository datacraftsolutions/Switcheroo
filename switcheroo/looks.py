"""The looks, and the palette each one produces."""
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field

from .color import contrast, lighten, mix, on, readable, surface


@dataclass(frozen=True)
class Look:
    id: str
    name: str
    accent: str
    light: dict          # window, view, button, title, panel ("accent" follows the accent color)
    dark: dict
    fonts: tuple         # first installed one wins
    icons_light: tuple
    icons_dark: tuple
    radius: int          # window corner
    title_height: int
    buttons: str         # drawing style
    left: str = ""       # KWin button letters: I minimize, A maximize, X close
    right: str = "IAX"
    title_align: str = "Center"
    panel: dict = field(default_factory=dict)


BAR_HEIGHT = 30   # the slim top bar that goes with a dock


DOCK_MIN, DOCK_MAX = 50, 130   # percent of the look's own thickness


def dock_height(look, percent):
    """Thickness in pixels. Below 24 the icons get too small to hit."""
    return max(24, round(look.panel["height"] * percent / 100))


def _panel(location="bottom", height=48, fit=False, floating=False, centered=True, bar=None, last=False):
    return dict(location=location, height=height, fit=fit, floating=floating,
                centered=centered, bar=bar, last=last)   # last: the app drawer comes after the apps


_BREEZE_L, _BREEZE_D = ("Yaru", "breeze"), ("Yaru-dark", "breeze-dark")

LOOKS = [
    Look("win11", "Windows 11", "#0078d4",
         dict(window="#f3f3f3", view="#ffffff", button="#fbfbfb", title="#eef2f7", panel="#eff3f8"),
         dict(window="#202020", view="#2a2a2a", button="#333333", title="#1f1f23", panel="#1f2024"),
         ("Segoe UI Variable", "Segoe UI", "Selawik", "Noto Sans"),
         ("Win11", "Fluent-light", "Fluent", "breeze"),
         ("Win11-dark", "Fluent-dark", "breeze-dark"),
         8, 32, "win11", title_align="Left", panel=_panel(height=48)),
    Look("win10", "Windows 10", "#0078d7",
         dict(window="#f0f0f0", view="#ffffff", button="#e3e3e3", title="#ffffff", panel="#e6e9ec"),
         dict(window="#202020", view="#191919", button="#333333", title="#000000", panel="#101214"),
         ("Segoe UI", "Selawik", "Noto Sans"),
         ("Windows-10", "breeze"), ("Windows-10", "breeze-dark"),
         0, 30, "win10", title_align="Left", panel=_panel(height=40, centered=False)),
    Look("winxp", "Windows XP", "#245edc",
         dict(window="#ece9d8", view="#ffffff", button="#f4f2e8", title="accent", panel="accent"),
         dict(window="#2b2d33", view="#212329", button="#3a3d45", title="accent-deep", panel="accent-deep"),
         ("Tahoma", "Verdana", "DejaVu Sans", "Noto Sans"),
         ("Windows-XP", "WinXP", "Windows-10", "breeze"),
         ("Windows-XP", "WinXP", "Windows-10", "breeze-dark"),
         7, 30, "winxp", title_align="Left", panel=_panel(height=32, centered=False)),
    Look("macos", "macOS", "#007aff",
         dict(window="#ececec", view="#ffffff", button="#ffffff", title="#e6e6e8", panel="#f2f2f5"),
         dict(window="#28282a", view="#1e1e20", button="#48484b", title="#323235", panel="#2a2a2e"),
         ("SF Pro Text", "Inter", "Noto Sans"),
         ("WhiteSur-light", "WhiteSur", "Fluent-light", "breeze"),
         ("WhiteSur-dark", "Fluent-dark", "breeze-dark"),
         10, 30, "lights", left="XIA", right="",
         panel=_panel(height=60, fit=True, floating=True, bar="menu")),
    Look("ipad", "iPad", "#0a84ff",
         dict(window="#f2f2f7", view="#ffffff", button="#ffffff", title="#f7f7fa", panel="#eef0f5"),
         dict(window="#1c1c1e", view="#2c2c2e", button="#3a3a3c", title="#242426", panel="#2c2c30"),
         ("SF Pro Text", "Inter", "Noto Sans"),
         ("WhiteSur-light", "WhiteSur", "Fluent-light", "breeze"),
         ("WhiteSur-dark", "Fluent-dark", "breeze-dark"),
         14, 34, "lights", left="XIA", right="",
         panel=_panel(height=72, fit=True, floating=True, bar="clock-left")),
    Look("pixel", "Pixel Tablet", "#4c662b",
         dict(window="#f3f4e9", view="#fafaee", button="#e4e7d8", title="#eceee1", panel="#e8ebdc"),
         dict(window="#12140e", view="#1a1c16", button="#33362e", title="#1e201a", panel="#1e201a"),
         ("Google Sans Text", "Google Sans", "Roboto", "Noto Sans"),
         ("Papirus-Light", "Papirus", "Fluent-light", "breeze"),
         ("Papirus-Dark", "Fluent-dark", "breeze-dark"),
         16, 36, "round", title_align="Left", panel=_panel(height=60, bar="clock-left")),
    Look("ubuntu", "Ubuntu", "#e95420",
         dict(window="#fafafa", view="#ffffff", button="#ececec", title="#ebebeb", panel="#f0eeee"),
         dict(window="#2c2c2c", view="#1d1d1d", button="#3d3d3d", title="#303030", panel="#1b1b1b"),
         ("Ubuntu Sans", "Ubuntu", "Noto Sans"), _BREEZE_L, _BREEZE_D,
         12, 38, "discs", panel=_panel("left", 64, centered=False, bar="clock-center", last=True)),
    Look("popos", "Pop!_OS", "#00818f",
         dict(window="#e6e6e6", view="#f5f5f5", button="#d9d9d9", title="#dcdcdc", panel="#dedede"),
         dict(window="#1b1b1b", view="#272727", button="#3a3a3a", title="#232323", panel="#1b1b1b"),
         ("Open Sans", "Fira Sans", "Noto Sans"),
         ("Pop", "Cosmic", "Papirus", "breeze"),
         ("Pop", "Cosmic", "Papirus-Dark", "breeze-dark"),
         8, 34, "plain", panel=_panel(height=56, fit=True, bar="clock-center")),
]
BY_ID = {l.id: l for l in LOOKS}


EDGES = ("look", "bottom", "top", "left", "right")   # "look" is the look's own
ALIGNS = ("look", "center", "start")


def taskbar(look, options=None):
    """Where the taskbar or dock goes: the look's own way, with the user's changes."""
    o = options or {}
    spec = dict(look.panel, height=dock_height(look, o.get("dock", 100)), hide=bool(o.get("hide")))
    edge, align = o.get("edge", "look"), o.get("align", "look")
    if edge != "look" and not (edge == "top" and spec["bar"]):   # the thin bar is there already
        spec["location"] = edge
    if align != "look":
        spec["centered"] = align == "center"
    if spec["location"] in ("left", "right") and not spec["bar"]:
        spec["height"] = max(48, spec["height"])   # a narrower one cuts off the clock
    return spec


@dataclass
class Choice:
    """What the user picked for one desktop."""
    look: str = "win11"
    mode: str = "light"
    accent: str | None = None   # None means the look's own accent
    shade: int = 0
    tint: int = 0
    auto: bool = False          # the mode follows the time of day
    picture: str | None = None  # the user's own wallpaper, a file name from pictures.py

    def __post_init__(self):
        if self.look not in BY_ID:
            raise ValueError(f"Unknown look: {self.look}")
        if self.mode not in ("light", "dark"):
            raise ValueError("Mode must be light or dark")
        if self.accent is not None:
            h = self.accent.lstrip("#").lower()
            if len(h) != 6 or any(c not in "0123456789abcdef" for c in h):
                raise ValueError("Accent must look like #3a7bd5")
            self.accent = "#" + h
        if self.picture is not None and not re.fullmatch(r"[0-9a-f]{16}\.(png|jpg|webp)", self.picture):
            raise ValueError("Unknown picture")
        self.auto = bool(self.auto)
        self.shade = max(-100, min(100, int(self.shade)))
        self.tint = max(0, min(100, int(self.tint)))

    @property
    def key(self):
        # Bump the number when generated files change, so KDE does not reuse cached ones.
        raw = json.dumps([2, {k: v for k, v in asdict(self).items() if k != "auto" and (k, v) != ("picture", None)}], sort_keys=True)
        return f"switcheroo-{self.look}-{self.mode}-{hashlib.sha1(raw.encode()).hexdigest()[:6]}"


def in_mode(choice, mode):
    return Choice(**dict(asdict(choice), mode=mode))


def palette(choice):
    look = BY_ID[choice.look]
    dark = choice.mode == "dark"
    base = look.dark if dark else look.light
    accent = choice.accent or look.accent
    if dark and contrast(accent, base["window"]) < 3:
        accent = readable(accent, [base["window"]], 3)

    def resolve(v):
        if v == "accent":
            return lighten(accent, choice.shade / 100 * 0.08)
        if v == "accent-deep":
            return lighten(mix(accent, "#101218", 0.5), choice.shade / 100 * 0.08)
        return surface(v, accent, choice.shade, choice.tint)

    p = {k: resolve(base[k]) for k in ("window", "view", "button", "title", "panel")}
    body = [p["window"], p["view"], p["button"]]
    p["dark"] = dark
    p["accent"], p["accent_fg"] = accent, on(accent)
    p["text"] = readable("#f2f2f2" if dark else "#1b1b1b", body, 7)
    p["muted"] = readable(mix(p["text"], p["window"], 0.4), body, 4.5)
    p["alt"] = mix(p["view"], p["window"], 0.5)
    p["border"] = mix(p["window"], p["text"], 0.18)
    p["title_fg"] = readable("#ffffff" if base["title"].startswith("accent") else p["text"], [p["title"]], 4.5)
    p["title_off"] = mix(p["title"], p["window"], 0.55)
    p["title_off_fg"] = readable(mix(p["title_fg"], p["title_off"], 0.35), [p["title_off"]], 3)
    p["panel_fg"] = readable("#ffffff" if base["panel"].startswith("accent") else p["text"], [p["panel"]], 4.5)
    p["link"] = readable(accent, body, 4.5)
    p["negative"] = readable("#d13438", body, 4.5)
    p["neutral"] = readable("#c27c0e", body, 4.5)
    p["positive"] = readable("#2e8b47", body, 4.5)
    return p
