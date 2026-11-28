#!/usr/bin/env python3
"""Build themes/macos-classic.json from src/classic.json.

The classic palette in src/classic.json is the hand-edited source. This script adds the
Liquid Glass layer and writes four themes:

- "macOS Classic Light" / "macOS Classic Dark": a blurred window. The navigation layer
  (title bar, tab bar, sidebars, status bar) is one translucent glass tint; the content
  layer (editor, terminal) and floating surfaces stay opaque.
- "... Increased Contrast": opaque windows with stronger text, borders and accents, for
  people who turn on Reduce Transparency or Increase Contrast (Zed cannot follow either
  setting, so the variant is chosen in settings).

Text, status, syntax and focus colours are checked for WCAG contrast on the opaque
surfaces, the glass composited over both a black and a white desktop, and hovered and
selected rows on each (terminal ANSI colours are not checked). A colour that falls short is
darkened (light) or lightened (dark) in small steps until it passes, so the shipped file
always meets its targets.

    python3 scripts/build_themes.py          # write themes/macos-classic.json
    python3 scripts/build_themes.py --check  # fail if the file is stale or a target fails
"""

import copy
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src" / "classic.json"
OUTPUT = ROOT / "themes" / "macos-classic.json"

# Apple system colours, HIG "Color" page (unified table, SwiftUI API):
# (default light, default dark, increased-contrast light, increased-contrast dark).
# Source: https://developer.apple.com/tutorials/data/design/human-interface-guidelines/color.json
# (swatch alt text, "Specifications › System colors"; page change log June 9, 2025 and
# December 16, 2025). The unified table has no gray: gray is the "iOS, iPadOS system gray
# colors" row Gray (systemGray) on the same page. All 52 values checked 2026-11-28.
SYSTEM = {
    "red": ((255, 56, 60), (255, 66, 69), (233, 21, 45), (255, 97, 101)),
    "orange": ((255, 141, 40), (255, 146, 48), (197, 83, 0), (255, 160, 86)),
    "yellow": ((255, 204, 0), (255, 214, 0), (161, 106, 0), (254, 223, 67)),
    "green": ((52, 199, 89), (48, 209, 88), (0, 137, 50), (74, 217, 104)),
    "mint": ((0, 200, 179), (0, 218, 195), (0, 133, 117), (84, 223, 203)),
    "teal": ((0, 195, 208), (0, 210, 224), (0, 129, 152), (59, 221, 236)),
    "cyan": ((0, 192, 232), (60, 211, 254), (0, 126, 174), (109, 217, 255)),
    "blue": ((0, 136, 255), (0, 145, 255), (30, 110, 244), (92, 184, 255)),
    "indigo": ((97, 85, 245), (109, 124, 255), (86, 74, 222), (167, 170, 255)),
    "purple": ((203, 48, 224), (219, 52, 242), (176, 47, 194), (234, 141, 255)),
    "pink": ((255, 45, 85), (255, 55, 95), (231, 18, 77), (255, 138, 196)),
    "brown": ((172, 127, 94), (183, 138, 102), (149, 109, 81), (219, 166, 121)),
    "gray": ((142, 142, 147), (142, 142, 147), (108, 108, 112), (174, 174, 178)),
}

# Glass tint of the navigation layer: (rgb, alpha). Zed paints `background` behind the
# docks and panes, and the title and status bars beside it, so those three carry the tint
# and everything drawn on them stays clear (stacked translucent layers would multiply).
# The alpha keeps the source text colours close to macOS: with the worst desktop behind
# the blur (black under light glass, white under dark glass) a thinner tint still passes,
# but only after `ensure` pushes the accents and secondary text further from the system
# colours.
GLASS = {"light": ((246, 246, 246), 0.86), "dark": ((30, 30, 30), 0.88)}
GLASS_KEYS = ["background", "title_bar.background", "title_bar.inactive_background", "status_bar.background"]
CLEAR_KEYS = ["tab_bar.background", "tab.inactive_background", "panel.background"]

# Contrast targets (WCAG 2.2): body text 4.5:1, incidental text 3:1; AAA 7:1 in the
# increased-contrast variants.
TARGETS = {
    False: {"text": 4.5, "minor": 3.0},
    True: {"text": 7.0, "minor": 4.5},
}

TEXT_KEYS = ["text", "text.muted", "text.accent", "editor.foreground", "editor.active_line_number"]
# Incidental text and non-text UI (WCAG 1.4.11): placeholders, line numbers, edit
# predictions, hidden and ignored files, focus rings.
MINOR_KEYS = ["text.placeholder", "editor.line_number", "predictive", "hidden", "ignored",
              "border.focused", "panel.focused_border", "pane.focused_border"]
STATUS = {
    "error": "red",
    "deleted": "red",
    "conflict": "red",
    "warning": "orange",
    "modified": "orange",
    "success": "green",
    "created": "green",
    "info": "blue",
    "hint": "blue",
    "renamed": "blue",
    "hidden": "gray",
    "ignored": "gray",
}
ACCENTS = ["blue", "purple", "pink", "orange", "green", "teal", "indigo"]


def rgb(hex_colour):
    h = hex_colour.lstrip("#")
    if len(h) not in (6, 8):
        raise ValueError(f"bad colour {hex_colour!r}")
    alpha = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4)), alpha


def hexa(c, alpha=1.0):
    s = "#" + "".join(f"{round(v):02x}" for v in c)
    return s if alpha >= 1.0 else s + f"{round(alpha * 255):02x}"


def over(fg, alpha, bg):
    return tuple(f * alpha + b * (1 - alpha) for f, b in zip(fg, bg))


def luminance(c):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def flat(style, key, under):
    """`style[key]` composited over the opaque colour `under`."""
    c, a = rgb(style[key])
    # The GPU stores each blended layer in 8 bits, so round as it does.
    return tuple(round(v) for v in over(c, a, under))


class Theme:
    def __init__(self, appearance, high_contrast):
        self.appearance = appearance
        self.dark = appearance == "dark"
        self.hc = high_contrast
        self.style = copy.deepcopy(json.loads(SOURCE.read_text())[appearance])
        self.adjusted = {}
        self.report = []

    def system(self, name):
        col = SYSTEM[name][(2 if self.hc else 0) + (1 if self.dark else 0)]
        return col

    # Surfaces every UI text colour may sit on, as opaque colours.
    def ui_surfaces(self):
        s = self.style
        surfaces = {
            "editor": rgb(s["editor.background"])[0],
            "elevated": rgb(s["elevated_surface.background"])[0],
            "surface": rgb(s["surface.background"])[0],
        }
        if self.hc:
            bases = {k: rgb(s[f"{k}.background"])[0] for k in ("panel", "title_bar", "tab_bar", "status_bar")}
        else:
            bases = {f"glass/{n}": flat(s, "background", desk)
                     for n, desk in (("black", (0, 0, 0)), ("white", (255, 255, 255)))}
        # Rows and buttons on those bases: hovered, selected, and selected list items.
        for name, base in bases.items():
            surfaces[name] = base
            for fill in ("element.hover", "element.selected", "ghost_element.hover", "ghost_element.selected"):
                surfaces[f"{name}+{fill}"] = flat(s, fill, base)
        return surfaces

    def ensure(self, key, surfaces, target):
        c, a = rgb(self.style[key])
        if a < 1.0:
            raise ValueError(f"{key} must be opaque to be checked, got {self.style[key]}")
        original = c
        toward = (255, 255, 255) if self.dark else (0, 0, 0)
        for _ in range(100):
            # Check the colour as it will be written: rounding to hex can cost 0.01.
            c = tuple(round(v) for v in c)
            worst_name, worst = min(
                ((n, contrast(c, bg)) for n, bg in surfaces.items()), key=lambda x: x[1]
            )
            if worst >= target:
                break
            c = over(toward, 0.04, c)
        else:
            raise AssertionError(f"{self.appearance} hc={self.hc}: {key} cannot reach {target}:1 "
                                 f"on {worst_name} ({worst:.2f})")
        if c != original:
            first = self.adjusted.get(key, (original,))[0]
            self.adjusted[key] = (first, c)
        self.style[key] = hexa(c)
        self.report.append((key, target, round(worst, 2), worst_name))

    def fit_fill(self, name, fill, backdrops, targets):
        """Thin the fill `fill` (a colour) until code on it stays legible over each backdrop:
        editor text at the text target and every syntax colour at the minor one. Checked
        with the alpha rounded to hex, as it is stored. Returns the fitted fill."""
        s = self.style
        colour, alpha = rgb(fill)
        inks = [(s["editor.foreground"], targets["text"])] + [
            (e["color"], targets["minor"]) for e in s["syntax"].values() if "color" in e]
        while True:
            stored = hexa(colour, alpha)
            fills = {n: flat({"f": stored}, "f", bg) for n, bg in backdrops.items()}
            worst = min(((contrast(rgb(ink)[0], f) / want, n, round(contrast(rgb(ink)[0], f), 2), want)
                         for ink, want in inks for n, f in fills.items()))
            if worst[0] >= 1:
                break
            alpha = round(alpha - 0.02, 2)
            if alpha < 0.08:
                raise AssertionError(f"{self.appearance} hc={self.hc}: {name} cannot keep code "
                                     f"legible ({worst[2]} on {worst[1]})")
        if stored != fill:
            self.adjusted[name] = (fill, stored)
        self.report.append((name, worst[3], worst[2], worst[1]))
        return stored

    def fit_highlight(self, key, code, targets):
        self.style[key] = self.fit_fill(key, self.style[key], code, targets)

    def build(self):
        s = self.style
        blue = self.system("blue")
        editor = s["editor.background"]

        # Accent: system blue for fills, focus and the cursor.
        s["border.focused"] = hexa(blue)
        s["panel.focused_border"] = hexa(blue)
        s["pane.focused_border"] = hexa(blue)
        s["icon.accent"] = hexa(blue)
        s["text.accent"] = hexa(blue)
        s["element.selected"] = hexa(blue, 0.24 if self.dark else 0.18)
        s["editor.document_highlight.read_background"] = hexa(blue, 0.14)
        s["players"][0] = {
            "cursor": hexa(blue),
            "background": hexa(blue),
            "selection": hexa(blue, 0.30 if self.dark else 0.24),
        }
        s["accents"] = [hexa(self.system(n)) for n in ACCENTS]
        for key, colour in STATUS.items():
            s[key] = hexa(self.system(colour))

        # Floating and content surfaces stay opaque (no glass in the content layer, and
        # Zed blurs only the desktop, so translucent popovers would show sharp text).
        s.setdefault("terminal.background", editor)
        s.setdefault("editor.gutter.background", editor)
        s["editor.subheader.background"] = editor
        s["toolbar.background"] = editor
        s["tab.active_background"] = editor
        s["scrollbar.track.background"] = "#00000000"

        if self.hc:
            s["background.appearance"] = "opaque"
            s["text"] = "#ffffff" if self.dark else "#000000"
            s["editor.foreground"] = s["text"]
            s["border"] = "#8a8a8a" if self.dark else "#6e6e6e"
            s["border.variant"] = "#6a6a6a" if self.dark else "#8e8e8e"
            # Selected rows must still hold 7:1 text, so the fill stays light and the dark
            # bars drop to the panel colour.
            s["element.selected"] = hexa(blue, 0.20 if self.dark else 0.16)
            wash = (255, 255, 255) if self.dark else (0, 0, 0)
            s["ghost_element.hover"] = hexa(wash, 0.06)
            s["ghost_element.selected"] = hexa(wash, 0.10)
            if self.dark:
                for key in ("title_bar.background", "title_bar.inactive_background",
                            "tab_bar.background", "tab.inactive_background",
                            "status_bar.background"):
                    s[key] = s["panel.background"]
            else:
                # An inactive window keeps the same solid bar: Increased Contrast drops glass.
                s["title_bar.inactive_background"] = s["title_bar.background"]
        else:
            tint, alpha = GLASS[self.appearance]
            s["background.appearance"] = "blurred"
            for key in GLASS_KEYS:
                s[key] = hexa(tint, alpha)
            for key in CLEAR_KEYS:
                s[key] = "#00000000"
            # Separators and hovers in the macOS style: a thin black or white wash.
            wash = (255, 255, 255) if self.dark else (0, 0, 0)
            s["border"] = hexa(wash, 0.14 if self.dark else 0.12)
            s["border.variant"] = hexa(wash, 0.08)
            s["element.hover"] = hexa(wash, 0.10 if self.dark else 0.07)
            s["ghost_element.hover"] = hexa(wash, 0.10 if self.dark else 0.07)
            s["ghost_element.selected"] = hexa(wash, 0.14 if self.dark else 0.10)
            # Sticky rows in the project panel scroll other rows beneath them, so they need
            # an opaque fill. Left unset, Zed makes it `ensure_opaque(panel.background)`,
            # which is black for a clear panel.
            s["panel.overlay_background"] = hexa(tint)
            s["panel.overlay_hover"] = hexa(flat(s, "element.hover", tint))

        # Zed's default placeholder (#7c7b74) is never checked; start from it explicitly.
        s.setdefault("text.placeholder", "#7c7b74")
        targets = TARGETS[self.hc]
        surfaces = self.ui_surfaces()
        for key in TEXT_KEYS + [k for k in STATUS if k not in MINOR_KEYS]:
            self.ensure(key, surfaces, targets["text"])
        for key in MINOR_KEYS:
            self.ensure(key, surfaces, targets["minor"])
        # Icons and secondary text reuse the checked text colours.
        s["icon"] = s["text"]
        s["icon.muted"] = s["text.muted"]
        s["icon.accent"] = s["text.accent"]
        s["link_text.hover"] = s["text.accent"]
        for key in ("text.disabled", "icon.disabled", "icon.placeholder"):
            s[key] = s["text.placeholder"]
        code = {
            "editor": rgb(editor)[0],
            "active_line": flat(s, "editor.active_line.background", rgb(editor)[0]),
        }
        for name, entry in s["syntax"].items():
            if "color" in entry:
                key = f"syntax.{name}"
                s[key] = entry["color"]
                self.ensure(key, code, targets["text"])
                # Outline and symbol lists draw syntax colours on the panels too.
                self.ensure(key, surfaces, targets["minor"])
                entry["color"] = s.pop(key)
        self.fit_highlight("search.active_match_background", code, targets)
        # Other matches: the same yellow, thinner, so the active one stands out.
        yellow, active = rgb(s["search.active_match_background"])
        s["search.match_background"] = hexa(yellow, min(rgb(s["search.match_background"])[1], active * 0.6))
        self.fit_highlight("search.match_background", code, targets)
        assert rgb(s["search.active_match_background"])[1] > rgb(s["search.match_background"])[1], \
            "the active search match must stand out from the other matches"
        # Zed selects the active match and paints the selection over the highlight, on rows
        # without the active-line fill, so code must stay legible on the selection over the
        # editor and over either highlight.
        under = rgb(editor)[0]
        selected = {
            "editor": under,
            "active match": flat(s, "search.active_match_background", under),
            "match": flat(s, "search.match_background", under),
        }
        s["players"][0]["selection"] = self.fit_fill(
            "players.0.selection", s["players"][0]["selection"], selected, targets)
        self.check_layers()
        for i, colour in enumerate(s["accents"]):
            key = f"accents.{i}"
            s[key] = colour
            self.ensure(key, code, targets["minor"])
            s["accents"][i] = s.pop(key)
        return self

    def check_layers(self):
        """The Liquid Glass layer rules, as assertions on the built style."""
        s = self.style
        opaque = [
            "editor.background",
            "editor.gutter.background",
            "editor.subheader.background",
            "terminal.background",
            "toolbar.background",
            "tab.active_background",
            "elevated_surface.background",
            "surface.background",
        ]
        if self.hc:
            opaque += ["background", "panel.background", "title_bar.background",
                       "tab_bar.background", "status_bar.background"]
            assert s["background.appearance"] == "opaque"
        else:
            opaque += ["panel.overlay_background", "panel.overlay_hover"]
            assert s["background.appearance"] == "blurred"
            assert 0 < rgb(s["background"])[1] < 1, "the glass must be translucent"
            # One glass layer: the bars beside the workspace carry the same tint, and the
            # surfaces drawn on the workspace add none of their own.
            for key in GLASS_KEYS:
                assert s[key] == s["background"], f"{key} must be the glass tint"
            for key in CLEAR_KEYS:
                assert rgb(s[key])[1] == 0, f"{key} must be clear over the glass"
        for key in opaque:
            assert rgb(s[key])[1] == 1, f"{key} must be opaque"

    def json(self):
        light_dark = "Dark" if self.dark else "Light"
        name = f"macOS Classic {light_dark}" + (" (Increased Contrast)" if self.hc else "")
        return {"name": name, "appearance": self.appearance, "style": self.style}


def build():
    themes = [Theme(a, hc).build() for hc in (False, True) for a in ("light", "dark")]
    doc = {
        "$schema": "https://zed.dev/schema/themes/v0.2.0.json",
        "name": "macOS Classic",
        "author": "huacnlee",
        "themes": [t.json() for t in themes],
    }
    return themes, json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def main():
    themes, text = build()
    for t in themes:
        name = t.json()["name"]
        worst = min(t.report, key=lambda r: r[2] - r[1])
        print(f"{name}: {len(t.report)} colours checked, tightest {worst[0]} {worst[2]}:1 (target {worst[1]}) on {worst[3]}")
        for key, (before, after) in t.adjusted.items():
            show = [c if isinstance(c, str) else hexa(c) for c in (before, after)]
            print(f"  adjusted {key} {show[0]} -> {show[1]}")
    if "--check" in sys.argv:
        if OUTPUT.read_text() != text:
            sys.exit("themes/macos-classic.json is stale: run scripts/build_themes.py")
        print("up to date")
    else:
        OUTPUT.write_text(text)
        print(f"wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
