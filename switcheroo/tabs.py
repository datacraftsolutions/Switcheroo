"""Rows of choices in the window. Each look marks the picked one the way its own system does."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton

from .color import mix, readable


class Tabs(QFrame):
    """A row of buttons of which one is picked. `group` has the buttons."""

    def __init__(self, names, picked, fill=False):
        super().__init__(objectName="tabs")
        self.group, row = QButtonGroup(self), QHBoxLayout(self)
        row.setContentsMargins(2, 2, 2, 2)
        row.setSpacing(2)
        for i, name in enumerate(names):
            b = QPushButton(name, checkable=True, objectName="tab")
            b.setFocusPolicy(Qt.FocusPolicy.TabFocus)   # the ring is for the keyboard, not for clicks
            self.group.addButton(b, i)
            row.addWidget(b, 1 if fill else 0)
        self.group.idClicked.connect(picked)


def parts(look, p):
    """The row, a tab and the picked tab, as style sheet rules, and the colors text has to be readable on."""
    soft, strong = mix(p["window"], p["text"], .08), mix(p["window"], p["text"], .15)
    raised = p["button"] if p["dark"] else p["view"]
    if look in ("win11", "win10"):      # a line in the accent color
        return dict(row="", tab="border-radius: 0;", picked=f"border-bottom: 3px solid {p['accent']}; font-weight: 600;",
                    ink=p["text"], on=p["window"])
    if look == "winxp":                 # a paper tab with an orange edge
        edge = f"border: 1px solid {p['border']}; border-radius: 0; border-top-left-radius: 3px; border-top-right-radius: 3px;"
        return dict(row="", tab=f"background: {p['button']}; {edge}", picked=f"background: {p['view']}; border-top: 3px solid #e68b2c;",
                    ink=p["text"], on=p["view"])
    if look in ("macos", "ipad"):       # a raised piece in a groove
        r = 6 if look == "macos" else 9
        return dict(row=f"background: {strong if p['dark'] else soft}; border-radius: {r + 2}px;", tab=f"border-radius: {r}px;",
                    picked=f"background: {mix(raised, p['text'], .12) if p['dark'] else raised}; font-weight: 600;",
                    ink=p["text"], on=mix(raised, p["text"], .12) if p["dark"] else raised)
    if look == "pixel":                 # a pill in a tone of the accent color
        tone = mix(p["window"], p["accent"], .28)
        return dict(row="", tab="border-radius: 16px;", picked=f"background: {tone}; font-weight: 600;",
                    ink=readable(p["text"], [tone], 4.5), on=tone)
    if look == "popos":                 # filled, with the accent color in the words
        return dict(row=f"background: {soft}; border-radius: 8px;", tab="border-radius: 8px;",
                    picked=f"background: {strong}; font-weight: 600;", ink=readable(p["accent"], [strong], 4.5), on=strong)
    return dict(row="", tab="border-radius: 9px;", picked=f"background: {strong}; font-weight: 600;", ink=p["text"], on=strong)


def style(look, p):
    s = parts(look, p)
    back = p["button"] if look == "winxp" else "transparent"
    return f"""
        QFrame#tabs {{ {s['row']} }}
        QFrame#tabs QPushButton#tab {{ background: {back}; border: 2px solid transparent; padding: 5px 12px; min-height: 19px; {s['tab']} }}
        QFrame#tabs QPushButton#tab[slim="true"] {{ padding: 5px 10px; }}
        QFrame#tabs QPushButton#tab[follows="true"] {{ color: {p['muted']}; }}
        QFrame#tabs QPushButton#tab:hover {{ background: {mix(p['window'], p['text'], .12)}; }}
        QFrame#tabs QPushButton#tab:checked {{ color: {s['ink']}; {s['picked']} }}
        QFrame#tabs QPushButton#tab:focus {{ border: 2px solid {p['text']}; }}
        QFrame#tabs QPushButton#tab:disabled {{ color: {mix(p['text'], p['window'], .5)}; }}
    """
