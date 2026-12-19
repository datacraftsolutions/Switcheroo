"""Turns a palette into the files KDE, GTK and the window manager read."""
from .color import contrast, lighten, mix, on, readable, rgb


def _c(h):
    return ",".join(map(str, rgb(h)))


def _group(p, name, bg, fg, alt=None):
    ok = lambda c: readable(c, [bg], 4.5)
    return "\n".join([
        f"[Colors:{name}]",
        f"BackgroundNormal={_c(bg)}", f"BackgroundAlternate={_c(alt or mix(bg, fg, 0.06))}",
        f"DecorationFocus={_c(p['accent'])}", f"DecorationHover={_c(p['accent'])}",
        f"ForegroundNormal={_c(fg)}", f"ForegroundInactive={_c(ok(mix(fg, bg, 0.35)))}",
        f"ForegroundActive={_c(ok(p['accent']))}", f"ForegroundLink={_c(ok(p['accent']))}",
        f"ForegroundVisited={_c(ok(mix(p['accent'], '#8040a0', 0.5)))}",
        f"ForegroundNegative={_c(ok(p['negative']))}", f"ForegroundNeutral={_c(ok(p['neutral']))}",
        f"ForegroundPositive={_c(ok(p['positive']))}", ""])


def color_scheme(p, name, label, panel=False):
    """A KDE color scheme. With panel=True, the version used by the taskbar and menus."""
    win, fg = (p["panel"], p["panel_fg"]) if panel else (p["window"], p["text"])
    view = mix(win, fg, 0.05) if panel else p["view"]
    button = mix(win, fg, 0.1) if panel else p["button"]
    # Apps draw their menus and toolbars with the header text color, sometimes on the window's background. So the header
    # is like the title bar only if its text can be read on both. Windows XP has a blue title bar and beige menus.
    calm = not panel and min(contrast(p[k], p["window"]) for k in ("title_fg", "title_off_fg")) >= 4
    head, head_fg = (p["title"], p["title_fg"]) if calm else (win, fg)
    off, off_fg = (p["title_off"], p["title_off_fg"]) if calm else (win, fg)
    tip = mix(p["window"], p["text"], 0.04)
    # A taskbar in the accent color needs a highlight that still shows on it.
    accent = readable(p["accent"], [win], 1.6) if panel else p["accent"]
    q = dict(p, accent=accent)
    parts = [
        "[ColorEffects:Disabled]\nColor=112,111,110\nColorAmount=0\nColorEffect=0\n"
        "ContrastAmount=0.65\nContrastEffect=1\nIntensityAmount=0.1\nIntensityEffect=0\n",
        "[ColorEffects:Inactive]\nChangeSelectionColor=true\nEnable=false\n",
        _group(q, "Window", win, fg), _group(q, "View", view, fg, None if panel else p["alt"]),
        _group(q, "Button", button, fg), _group(q, "Header", head, head_fg),
        _group(q, "Header][Inactive", off, off_fg),
        _group(q, "Tooltip", tip, readable(p["text"], [tip], 7)),
        _group(q, "Complementary", win if panel else p["panel"], fg if panel else p["panel_fg"]),
        _group(q, "Selection", accent, on(accent), lighten(accent, -0.06)),
        f"[General]\nColorScheme={name}\nName={label}\nshadeSortColumn=true\n",
        "[KDE]\ncontrast=4\n",
        f"[WM]\nactiveBackground={_c(p['title'])}\nactiveBlend={_c(p['title'])}\n"
        f"activeForeground={_c(p['title_fg'])}\ninactiveBackground={_c(p['title_off'])}\n"
        f"inactiveBlend={_c(p['title_off'])}\ninactiveForeground={_c(p['title_off_fg'])}\n",
    ]
    return "\n".join(parts)


def gtk4_css(p):
    """Colors for GNOME apps, which ignore the GTK theme setting."""
    names = {
        "accent_color": p["link"], "accent_bg_color": p["accent"], "accent_fg_color": p["accent_fg"],
        "window_bg_color": p["window"], "window_fg_color": p["text"],
        "view_bg_color": p["view"], "view_fg_color": p["text"],
        "headerbar_bg_color": p["title"], "headerbar_fg_color": p["title_fg"],
        "headerbar_backdrop_color": p["title_off"],
        "sidebar_bg_color": p["window"], "sidebar_fg_color": p["text"],
        "sidebar_backdrop_color": p["window"],
        "secondary_sidebar_bg_color": p["alt"], "secondary_sidebar_fg_color": p["text"],
        "card_bg_color": p["button"], "card_fg_color": p["text"],
        "dialog_bg_color": p["window"], "dialog_fg_color": p["text"],
        "popover_bg_color": p["view"], "popover_fg_color": p["text"],
        "destructive_color": p["negative"], "success_color": p["positive"],
        "warning_color": p["neutral"], "error_color": p["negative"],
    }
    old = "\n".join(f"@define-color {k} {v};" for k, v in names.items())
    new = "\n".join(f"  --{k.replace('_', '-')}: {v};" for k, v in names.items())
    return f"/* Written by Switcheroo. Your earlier file is in the Switcheroo snapshots. */\n@import 'colors.css';\n{old}\n:root {{\n{new}\n}}\n"


# --- Window borders (Aurorae theme) -------------------------------------------------------------

PAD = 36   # room for the shadow


def _stops(r, size, strength):
    """Shadow opacity by distance from the window edge, for a gradient of the given size."""
    out = []
    for i in range(9):
        d = i / 8
        out.append(f'<stop offset="{(r + d * PAD) / size:.4f}" stop-color="#000" '
                   f'stop-opacity="{strength * (1 - d) ** 2.4:.4f}"/>')
    return "".join(out)


def decoration_svg(look, p):
    r, t = look.radius, PAD + look.radius
    out, defs, y0 = [], [], 0
    for state, fill, strength in (("", p["title"], 0.34), ("-inactive", p["title_off"], 0.18)):
        line = mix(fill, "#000000", 0.35 if not p["dark"] else 0.0)
        if p["dark"]:
            line = lighten(fill, 0.14)
        g = f"{state.strip('-') or 'active'}"
        x1, x2, yb = t + 4, t + 4 + 32 + 4, y0 + t + 4 + 32 + 4   # tile origins
        face = fill
        if look.buttons == "winxp":   # the glossy strip along the top of the title bar
            defs.append(f'<linearGradient id="{g}gloss" gradientUnits="userSpaceOnUse" x1="0" x2="0" '
                        f'y1="{y0 + PAD}" y2="{y0 + t}"><stop offset="0" stop-color="{lighten(fill, 0.02)}"/>'
                        f'<stop offset=".35" stop-color="{lighten(fill, 0.13)}"/>'
                        f'<stop offset="1" stop-color="{fill}"/></linearGradient>')
            face = f"url(#{g}gloss)"

        def radial(n, cx, cy, size, base):
            defs.append(f'<radialGradient id="{g}{n}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" '
                        f'r="{size}">{_stops(base, size, strength)}</radialGradient>')
            return f"url(#{g}{n})"

        def linear(n, a, b, c, d, size, base):
            defs.append(f'<linearGradient id="{g}{n}" gradientUnits="userSpaceOnUse" x1="{a}" y1="{b}" '
                        f'x2="{c}" y2="{d}">{_stops(base, size, strength)}</linearGradient>')
            return f"url(#{g}{n})"

        def rect(x, y, w, h, f, extra=""):
            return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" {extra}/>'

        def tile(name, body):
            out.append(f'<g id="decoration{state}-{name}">{body}</g>')

        # Top corners: a quarter circle around the tile's inner corner, shadow around it.
        for name, x, cx, s in (("topleft", 0, t, 1), ("topright", x2, x2, -1)):
            body = rect(x, y0, t, t, radial(name, cx, y0 + t, t, r))
            if r:
                # Outline, then face, as filled quarters. A stroke would reach past the tile and
                # make KDE rescale it.
                for q, f in ((r, line), (r - 1, face)):
                    body += (f'<path d="M{cx} {y0+t} L{cx - s*q} {y0+t} A{q} {q} 0 0 {1 if s > 0 else 0} '
                             f'{cx} {y0+t-q} Z" fill="{f}"/>')
            tile(name, body)
        tile("top", rect(x1, y0, 32, t, linear("top", 0, y0 + t, 0, y0, t, r))
             + (rect(x1, y0 + PAD, 32, r, face) if r else "")
             + rect(x1, y0 + PAD, 32, 1, line))
        ym = y0 + t + 4
        for name, x, a, b, fx, lx in (("left", 0, t, 0, PAD, PAD), ("right", x2, x2, x2 + t, x2, x2 + r - 1)):
            tile(name, rect(x, ym, t, 32, linear(name, a, 0, b, 0, t, r))
                 + (rect(fx, ym, r, 32, fill) + rect(lx, ym, 1, 32, line) if r else ""))
        tile("center", rect(x1, ym, 32, 32, fill))
        # Bottom corners stay square, because KWin does not clip app contents to them.
        for name, x, edge, s in (("bottomleft", 0, PAD, 1), ("bottomright", x2, x2 + r, -1)):
            sx = x if s > 0 else edge
            body = rect(sx, yb + r, PAD, PAD, radial(name, edge, yb + r, PAD, 0))
            if r:
                fx = edge if s > 0 else x
                body += rect(sx, yb, PAD, r, linear(name + "s", edge, 0, edge - s * PAD, 0, PAD, 0))
                body += rect(fx, yb + r, r, PAD, linear(name + "b", 0, yb + r, 0, yb + t, PAD, 0))
                body += rect(fx, yb, r, r, fill)
            tile(name, body)
        tile("bottom", rect(x1, yb, 32, t, linear("bottom", 0, yb, 0, yb + t, t, r))
             + (rect(x1, yb, 32, r, fill) if r else ""))
        out.append(f'<rect id="decoration-maximized{state}-center" x="{x2 + t + 4}" y="{y0}" '
                   f'width="32" height="32" fill="{fill}"/>')
        y0 = yb + t + 8
    w = 2 * t + 40 + 40
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{y0}" viewBox="0 0 {w} {y0}">'
            f'<defs>{"".join(defs)}</defs>{"".join(out)}</svg>')


BUTTON_SIZE = {"win11": (46, 32), "win10": (46, 30), "winxp": (22, 22), "lights": (14, 14),
               "round": (28, 28), "discs": (24, 24), "plain": (26, 26)}
BUTTON_GAP = {"win11": 0, "win10": 0, "winxp": 2, "lights": 7, "round": 6, "discs": 10, "plain": 4}


def _glyph(kind, cx, cy, s, color, width):
    a = f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "close":
        return f'<path d="M{cx-s} {cy-s} L{cx+s} {cy+s} M{cx+s} {cy-s} L{cx-s} {cy+s}" {a}/>'
    if kind == "minimize":
        return f'<path d="M{cx-s} {cy} L{cx+s} {cy}" {a}/>'
    if kind == "maximize":
        return f'<rect x="{cx-s}" y="{cy-s}" width="{2*s}" height="{2*s}" {a}/>'
    k = s * 0.6
    return (f'<rect x="{cx-s}" y="{cy-k}" width="{s+k}" height="{s+k}" {a}/>'
            f'<path d="M{cx-k} {cy-s} L{cx+s} {cy-s} L{cx+s} {cy+k}" {a}/>')


LIGHTS = {"close": "#ff5f57", "minimize": "#febc2e", "maximize": "#28c840", "restore": "#28c840"}


def button_face(look, p, kind, state):
    """One button state as SVG shapes, drawn from 0,0. Also used for the preview."""
    style, (w, h) = look.buttons, BUTTON_SIZE[look.buttons]
    cx, cy = w / 2, h / 2
    hover, press, off = state in ("hover", "pressed"), state == "pressed", state == "inactive"
    bar = p["title_off"] if off else p["title"]
    fg = p["title_off_fg"] if off else p["title_fg"]
    red = "#c42b1c" if not press else "#a32216"
    soft = mix(bar, p["title_fg"], 0.2 if press else 0.12)
    if style in ("win11", "win10"):
        bg = (red if kind == "close" else soft) if hover else "none"
        return (f'<rect width="{w}" height="{h}" fill="{bg}"/>'
                + _glyph(kind, cx, cy, 5, "#ffffff" if hover and kind == "close" else fg, 1))
    if style == "winxp":
        base = "#d8492b" if kind == "close" else lighten(p["title"], 0.1)
        if off:
            base = mix(base, bar, 0.5)
        if hover:
            base = lighten(base, -0.06 if press else 0.08)
        return (f'<rect x=".5" y=".5" width="21" height="21" rx="3.5" fill="{base}" stroke="#ffffff" stroke-opacity=".85"/>'
                f'<rect x="2" y="2" width="18" height="8" rx="2.5" fill="#ffffff" fill-opacity=".22"/>'
                + _glyph(kind, cx, cy, 4.5, "#ffffff", 2))
    if style == "lights":
        col = mix(bar, fg, 0.28) if off else LIGHTS[kind]
        if press:
            col = lighten(col, -0.1)
        return (f'<circle cx="7" cy="7" r="6.5" fill="{col}"/>'
                + (_glyph(kind, cx, cy, 2.4, "#3a2a10", 1.2) if hover else ""))
    if style == "discs":
        bg = mix(bar, p["title_fg"], 0.3 if press else 0.2 if hover else 0.1)
        return f'<circle cx="{cx}" cy="{cy}" r="{w/2}" fill="{bg}"/>' + _glyph(kind, cx, cy, 4, fg, 1.4)
    # "round" and "plain" show a disc on hover
    bg = (p["negative"] if kind == "close" else soft) if hover else "none"
    ink = on(p["negative"]) if hover and kind == "close" else fg
    r = w / 2
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{bg}"/>' + _glyph(kind, cx, cy, 4.5, ink, 1.8 if style == "round" else 1.5)


def button_svg(look, p, kind):
    w, h = BUTTON_SIZE[look.buttons]
    body = ""
    for i, state in enumerate(("active", "hover", "pressed", "inactive")):
        # An invisible rectangle keeps every state the same size.
        body += (f'<g id="{state}-center" transform="translate({i * (w + 4)} 0)">'
                 f'<rect width="{w}" height="{h}" fill="#000" fill-opacity="0"/>{button_face(look, p, kind, state)}</g>')
    tw = 4 * (w + 4)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="{h}" viewBox="0 0 {tw} {h}">{body}</svg>'


def aurorae_rc(look, p):
    w, h = BUTTON_SIZE[look.buttons]
    flush = look.buttons in ("win11", "win10")
    side = 0 if flush else 10
    height = look.title_height
    return f"""[General]
ActiveTextColor={_c(p['title_fg'])},255
InactiveTextColor={_c(p['title_off_fg'])},255
TitleAlignment={look.title_align}
TitleVerticalAlignment=Center
UseTextShadow=false
Animation=0
Shadow=true
LeftButtons={look.left}
RightButtons={look.right}

[Layout]
BorderLeft=0
BorderRight=0
BorderBottom=0
TitleEdgeTop=0
TitleEdgeBottom=0
TitleEdgeLeft={side}
TitleEdgeRight={side}
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized={side}
TitleEdgeRightMaximized={side}
TitleBorderLeft=10
TitleBorderRight=10
TitleHeight={height}
ButtonWidth={w}
ButtonHeight={h}
ButtonSpacing={BUTTON_GAP[look.buttons]}
ButtonMarginTop={max(0, (height - h) // 2)}
ExplicitButtonSpacer=10
PaddingTop={PAD}
PaddingBottom={PAD}
PaddingLeft={PAD}
PaddingRight={PAD}
"""
