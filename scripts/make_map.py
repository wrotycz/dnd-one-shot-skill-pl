#!/usr/bin/env python3
"""Generate a print-friendly D&D 5e battle map as SVG from a small JSON spec.

Coordinates are in 5-foot squares. 1 square = 96 SVG units; the SVG is
exported at `inches_per_square` (default 0.5 in), so a 20x14 map fits on an
A4 landscape page with a legend.

Modes:
    dm      -- labels, secret doors, traps, lights and DM notes
    player  -- clean player handout; DM-only elements omitted

The JSON schema is documented in references/03-projektowanie-map.md and in
assets/map.example.json.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

UNIT = 96.0
PAD = 0.12 * UNIT

FLOOR_STYLES = {
    "stone": "#e7ddc5",
    "wood": "#dcc29a",
    "cave": "#dad0b8",
    "grass": "#cdd5b3",
    "sand": "#e9dab8",
    "temple": "#e5d8c2",
    "ship": "#cba97a",
    "marble": "#eee8da",
}

INK = "#2b1a12"
WALL = "#4a3728"
WALL_LIGHT = "#7a6248"
GRID = "#9b896c"
RED = "#7b1f1f"
GOLD = "#b0813a"
WATER = "#aecfdb"
DIFFICULT = "#c9bb98"
HAZARD = "#a33a2a"
LIGHT = "#e0a93a"
COVER = "#8b6b45"
TEAL = "#2f5a57"


def esc(value: object) -> str:
    return escape(str(value), {"'": "&apos;", '"': "&quot;"})


class MapRenderer:
    def __init__(self, spec: dict, mode: str):
        self.spec = spec
        self.mode = mode
        self.W = float(spec.get("width", 20))
        self.H = float(spec.get("height", 14))
        self.inches = float(spec.get("inches_per_square", 0.5))
        self.legend = bool(spec.get("legend", False))
        self.legend_h = 0.62 * UNIT if self.legend else 0.0
        self.width_px = self.W * UNIT + 2 * PAD
        self.height_px = self.H * UNIT + 2 * PAD + self.legend_h
        self.width_in = self.W * self.inches + 2 * (PAD / UNIT)
        self.height_in = self.H * self.inches + 2 * (PAD / UNIT) + (self.legend_h / UNIT)
        self.base_style = spec.get("theme", "stone")
        if self.base_style not in FLOOR_STYLES:
            self.base_style = "stone"
        self.parts: list[str] = []
        self.legend_items: dict[str, tuple[str, str]] = {}

    # ---------------------------------------------------------------- helpers
    def px(self, x: float) -> float:
        return PAD + x * UNIT

    def py(self, y: float) -> float:
        return PAD + y * UNIT

    def add(self, svg: str) -> None:
        self.parts.append(svg)

    def visible(self, obj: dict) -> bool:
        if self.mode == "player":
            if obj.get("dm_only") or obj.get("visibility") == "dm":
                return False
            if obj.get("secret"):
                return False
        if obj.get("player_only") and self.mode != "player":
            return False
        return True

    def visible_label(self, label: dict) -> bool:
        if self.mode == "player":
            # Area numbers and DM labels are hidden unless explicitly player-visible.
            return bool(label.get("player_visible")) or label.get("dm_only") is False
        return not label.get("player_only", False)

    def visible_light(self, light: dict) -> bool:
        if self.mode == "player":
            return bool(light.get("player_visible"))
        return True

    def visible_door(self, door: dict) -> bool:
        if self.mode == "player" and door.get("type") == "secret":
            return False
        return self.visible(door)

    def visible_hazard(self, hazard: dict) -> bool:
        if self.mode == "player" and hazard.get("type") == "trap":
            return False
        return self.visible(hazard)

    def visible_note(self, note: dict) -> bool:
        if self.mode == "player":
            return bool(note.get("player_visible"))
        return True

    def r(self, x: float, y: float, w: float, h: float, **attrs: object) -> str:
        extra = " ".join(f'{k.replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
        return f'<rect x="{self.px(x):.1f}" y="{self.py(y):.1f}" width="{w * UNIT:.1f}" height="{h * UNIT:.1f}" {extra}/>'

    def line(self, x1: float, y1: float, x2: float, y2: float, **attrs: object) -> str:
        extra = " ".join(f'{k.replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
        return (
            f'<line x1="{self.px(x1):.1f}" y1="{self.py(y1):.1f}" '
            f'x2="{self.px(x2):.1f}" y2="{self.py(y2):.1f}" {extra}/>'
        )

    def circle(self, cx: float, cy: float, r: float, **attrs: object) -> str:
        extra = " ".join(f'{k.replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
        return f'<circle cx="{self.px(cx):.1f}" cy="{self.py(cy):.1f}" r="{r * UNIT:.1f}" {extra}/>'

    def text(
        self,
        x: float,
        y: float,
        value: str,
        size: float = 10,
        anchor: str = "middle",
        fill: str = INK,
        family: str = "'Alegreya Sans','Segoe UI',sans-serif",
        weight: str = "400",
        italic: bool = False,
    ) -> str:
        style = f"font-family:{family};font-size:{size}px;font-weight:{weight};fill:{fill};"
        if italic:
            style += "font-style:italic;"
        return (
            f'<text x="{self.px(x):.1f}" y="{self.py(y):.1f}" text-anchor="{anchor}" '
            f'style="{style}">{esc(value)}</text>'
        )

    def polygon(self, points: list[tuple[float, float]], **attrs: object) -> str:
        extra = " ".join(f'{k.replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
        pts = " ".join(f"{self.px(x):.1f},{self.py(y):.1f}" for x, y in points)
        return f'<polygon points="{pts}" {extra}/>'

    def mark_legend(self, key: str, label: str, glyph: str) -> None:
        self.legend_items.setdefault(key, (label, glyph))

    # ---------------------------------------------------------------- defs
    def defs(self) -> str:
        patterns = {
            "stone": (
                '<pattern id="pat-stone" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#e7ddc5"/>'
                '<path d="M0 48h96M48 0v96" stroke="#d6c8ab" stroke-width="2"/>'
                '<circle cx="24" cy="24" r="2.2" fill="#d0c1a1"/>'
                '<circle cx="72" cy="72" r="2" fill="#d0c1a1"/>'
                "</pattern>"
            ),
            "wood": (
                '<pattern id="pat-wood" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#dcc29a"/>'
                '<path d="M0 24h96M0 72h96M0 48h96" stroke="#c7aa7c" stroke-width="2"/>'
                '<path d="M24 0v24M72 24v24M48 48v24M24 72v24" stroke="#c7aa7c" stroke-width="1.2"/>'
                "</pattern>"
            ),
            "cave": (
                '<pattern id="pat-cave" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#dad0b8"/>'
                '<path d="M12 20l8 5-6 6M70 14l7 8-9 3M30 70l9 4-4 8M78 62l6 6-8 5" '
                'stroke="#c8b99d" stroke-width="2" fill="none"/>'
                '<circle cx="54" cy="40" r="1.6" fill="#c8b99d"/>'
                "</pattern>"
            ),
            "grass": (
                '<pattern id="pat-grass" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#cdd5b3"/>'
                '<path d="M18 70l4-10 4 10M62 26l3-8 3 8M44 80l3-8 3 8M80 54l3-7 3 7" '
                'stroke="#aab68f" stroke-width="2" fill="none"/>'
                "</pattern>"
            ),
            "sand": (
                '<pattern id="pat-sand" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#e9dab8"/>'
                '<circle cx="20" cy="20" r="1.5" fill="#d6c39e"/>'
                '<circle cx="70" cy="34" r="1.2" fill="#d6c39e"/>'
                '<circle cx="42" cy="78" r="1.4" fill="#d6c39e"/>'
                '<path d="M0 54c18-8 30 8 48 0s30 8 48 0" stroke="#ddcba7" stroke-width="2" fill="none"/>'
                "</pattern>"
            ),
            "temple": (
                '<pattern id="pat-temple" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#e5d8c2"/>'
                '<path d="M0 0h96v96H0zM24 24h48v48H24z" fill="none" stroke="#d4c2a2" stroke-width="1.5"/>'
                "</pattern>"
            ),
            "ship": (
                '<pattern id="pat-ship" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#cba97a"/>'
                '<path d="M0 24h96M0 48h96M0 72h96" stroke="#ad8b5d" stroke-width="2"/>'
                "</pattern>"
            ),
            "marble": (
                '<pattern id="pat-marble" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#eee8da"/>'
                '<path d="M0 60c24-18 44 18 96-8M20 0c10 20-8 40 8 64" stroke="#dcd2bf" stroke-width="1.2" fill="none"/>'
                "</pattern>"
            ),
            "water": (
                '<pattern id="pat-water" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#aecfdb"/>'
                '<path d="M0 24c16-10 32 10 48 0s32-10 48 0M0 64c16-10 32 10 48 0s32-10 48 0" '
                'stroke="#8fb9ca" stroke-width="2.5" fill="none"/>'
                "</pattern>"
            ),
            "difficult": (
                '<pattern id="pat-difficult" width="48" height="48" patternUnits="userSpaceOnUse">'
                '<rect width="48" height="48" fill="#c9bb98"/>'
                '<circle cx="10" cy="14" r="2" fill="#a89873"/>'
                '<circle cx="34" cy="30" r="2" fill="#a89873"/>'
                '<path d="M4 40l8-8M28 12l8-8" stroke="#a89873" stroke-width="1.5"/>'
                "</pattern>"
            ),
        }
        return "<defs>" + "".join(patterns.values()) + "</defs>"

    # ---------------------------------------------------------------- render
    def render(self) -> str:
        title = self.spec.get("title", "Mapa")
        self.add(self.defs())
        self.add(
            f'<rect x="0" y="0" width="{self.width_px:.1f}" height="{self.height_px:.1f}" fill="#f7f0e1"/>'
        )
        # base floor
        self.add(self.r(0, 0, self.W, self.H, fill=f"url(#pat-{self.base_style})", stroke="none"))
        # overlapping floors
        for floor in self.spec.get("floors", []):
            if not self.visible(floor):
                continue
            style = floor.get("style", self.base_style)
            if style not in FLOOR_STYLES:
                style = self.base_style
            self.add(self.r(floor["x"], floor["y"], floor["w"], floor["h"], fill=f"url(#pat-{style})", stroke="none"))
        # water
        for water in self.spec.get("water", []):
            if not self.visible(water):
                continue
            self.add(self.r(water["x"], water["y"], water["w"], water["h"], fill="url(#pat-water)", stroke="#7fa9bb", stroke_width="1.5"))
            self.mark_legend("water", "woda", "water")
        # raised platforms drawn above water
        for platform in self.spec.get("platforms", []):
            if not self.visible(platform):
                continue
            self.add(self.r(platform["x"], platform["y"], platform["w"], platform["h"], fill="url(#pat-stone)", stroke="#8a6f4d", stroke_width="2.5"))
            self.add(self.r(platform["x"] + 0.12, platform["y"] + 0.12, platform["w"] - 0.24, platform["h"] - 0.24, fill="none", stroke="#b9a98c", stroke_width="1"))
            if self.mode == "dm":
                self.add(self.text(platform["x"] + platform["w"] / 2, platform["y"] + platform["h"] / 2 + 0.2, f"+{platform.get('height', 5)} ft", size=12, fill="#7a5a32", italic=True))
            self.mark_legend("platform", "platforma", "platform")
        # difficult terrain
        for diff in self.spec.get("difficult", []):
            if not self.visible(diff):
                continue
            self.add(self.r(diff["x"], diff["y"], diff["w"], diff["h"], fill="url(#pat-difficult)", stroke="#a89873", stroke_width="1.2", stroke_dasharray="4 3"))
            self.mark_legend("difficult", "trudny teren", "difficult")
        # elevation zones
        for elev in self.spec.get("elevation", []):
            if not self.visible(elev):
                continue
            self.add(self.r(elev["x"], elev["y"], elev["w"], elev["h"], fill="#e0d0b0", fill_opacity="0.65", stroke="#a98d60", stroke_width="2", stroke_dasharray="8 4"))
            if self.mode == "dm":
                label = f"+{elev.get('height', 5)} ft"
                self.add(self.text(elev["x"] + elev["w"] / 2, elev["y"] + elev["h"] / 2 + 0.25, label, size=13, fill="#7a5a32", italic=True))
            self.mark_legend("elevation", "wyniesienie", "elevation")
        # grid
        if self.spec.get("grid", True):
            self.add(self.grid())
        # walls and doors
        for wall in self.spec.get("walls", []):
            if not self.visible(wall):
                continue
            self.add(self.wall(wall))
        for door in self.spec.get("doors", []):
            if not self.visible_door(door):
                continue
            self.add(self.door(door))
        # cover and objects
        for obj in self.spec.get("cover", []):
            if not self.visible(obj):
                continue
            self.add(self.cover(obj))
        # hazards
        for hazard in self.spec.get("hazards", []):
            if not self.visible_hazard(hazard):
                continue
            self.add(self.hazard(hazard))
        # lights
        for light in self.spec.get("lights", []):
            if not self.visible_light(light):
                continue
            self.add(self.light(light))
        # labels and notes
        for label in self.spec.get("labels", []):
            if not self.visible_label(label):
                continue
            self.add(self.label(label))
        for note in self.spec.get("notes", []):
            if not self.visible_note(note):
                continue
            self.add(self.note(note))
        # compass and scale
        self.add(self.compass())
        self.add(self.scale_bar())
        # legend
        if self.legend:
            self.add(self.legend_strip())
        body = "".join(self.parts)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width_in:.3f}in" '
            f'height="{self.height_in:.3f}in" viewBox="0 0 {self.width_px:.1f} {self.height_px:.1f}" '
            f'role="img" aria-label="{esc(title)}">'
            f"<title>{esc(title)}</title>"
            f"<desc>{esc(self.spec.get('subtitle', ''))}</desc>"
            f"{body}</svg>"
        )

    def grid(self) -> str:
        lines = []
        for x in range(int(self.W) + 1):
            width = 2.2 if x % 5 == 0 else 0.8
            opacity = 0.8 if x % 5 == 0 else 0.45
            lines.append(self.line(x, 0, x, self.H, stroke=GRID, stroke_width=width, opacity=opacity))
        for y in range(int(self.H) + 1):
            width = 2.2 if y % 5 == 0 else 0.8
            opacity = 0.8 if y % 5 == 0 else 0.45
            lines.append(self.line(0, y, self.W, y, stroke=GRID, stroke_width=width, opacity=opacity))
        return "".join(lines)

    def wall(self, wall: dict) -> str:
        style = wall.get("style", "stone")
        color = WALL if style in ("stone", "cave", "temple", "marble") else "#5b4328"
        width = 9 if style in ("stone", "cave", "temple", "marble") else 6
        if style == "fence":
            return self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke="#6b4f2e", stroke_width="4", stroke_dasharray="8 5")
        if style == "rail":
            return self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke="#8a6d45", stroke_width="5")
        return (
            self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke=color, stroke_width=str(width), stroke_linecap="square")
            + self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke=WALL_LIGHT, stroke_width=str(max(1.5, width - 6)), stroke_linecap="square")
        )

    def door(self, door: dict) -> str:
        x, y = float(door["x"]), float(door["y"])
        orientation = door.get("orientation", "h")
        kind = door.get("type", "door")
        color = RED if kind != "secret" else "#a33a2a"
        dash = "6 4" if kind == "secret" else "none"
        # erase the wall under the opening
        if orientation == "h":
            self.add(self.r(x - 0.55, y - 0.13, 1.1, 0.26, fill="#f7f0e1", stroke="none"))
            self.add(self.line(x - 0.5, y, x + 0.5, y, stroke=color, stroke_width="3", stroke_dasharray=dash))
            if kind in ("door", "locked", "double"):
                self.add(self.line(x - 0.5, y, x - 0.5, y - 0.55, stroke=color, stroke_width="2"))
                self.add(f'<path d="M{self.px(x - 0.5):.1f} {self.py(y - 0.55):.1f} A{0.55 * UNIT:.1f} {0.55 * UNIT:.1f} 0 0 1 {self.px(x):.1f} {self.py(y):.1f}" fill="none" stroke="{color}" stroke-width="1.4" stroke-dasharray="3 2"/>')
            if kind == "double":
                self.add(self.line(x + 0.5, y, x + 0.5, y - 0.55, stroke=color, stroke_width="2"))
            if kind == "locked":
                self.add(self.circle(x, y - 0.08, 0.1, fill="none", stroke=color, stroke_width="1.5"))
            if kind == "portcullis":
                for dx in (-0.35, -0.17, 0, 0.17, 0.35):
                    self.add(self.line(x + dx, y - 0.18, x + dx, y + 0.18, stroke=color, stroke_width="1.6"))
        else:
            self.add(self.r(x - 0.13, y - 0.55, 0.26, 1.1, fill="#f7f0e1", stroke="none"))
            self.add(self.line(x, y - 0.5, x, y + 0.5, stroke=color, stroke_width="3", stroke_dasharray=dash))
            if kind in ("door", "locked", "double"):
                self.add(self.line(x, y - 0.5, x - 0.55, y - 0.5, stroke=color, stroke_width="2"))
                self.add(f'<path d="M{self.px(x - 0.55):.1f} {self.py(y - 0.5):.1f} A{0.55 * UNIT:.1f} {0.55 * UNIT:.1f} 0 0 1 {self.px(x):.1f} {self.py(y):.1f}" fill="none" stroke="{color}" stroke-width="1.4" stroke-dasharray="3 2"/>')
            if kind == "double":
                self.add(self.line(x, y + 0.5, x - 0.55, y + 0.5, stroke=color, stroke_width="2"))
            if kind == "locked":
                self.add(self.circle(x - 0.08, y, 0.1, fill="none", stroke=color, stroke_width="1.5"))
            if kind == "portcullis":
                for dy in (-0.35, -0.17, 0, 0.17, 0.35):
                    self.add(self.line(x - 0.18, y + dy, x + 0.18, y + dy, stroke=color, stroke_width="1.6"))
        if kind == "secret" and self.mode == "dm":
            self.add(self.text(x + 0.55, y - 0.35, "S", size=11, fill=color, weight="700"))
        self.mark_legend("door", "drzwi", "door")
        if kind == "secret":
            self.mark_legend("secret", "sekretne drzwi", "secret")
        return ""

    def cover(self, obj: dict) -> str:
        kind = obj.get("type", "crate")
        self.mark_legend("cover", "osłona", "cover")
        if kind == "low_wall":
            return self.line(obj["x1"], obj["y1"], obj["x2"], obj["y2"], stroke=COVER, stroke_width="7", stroke_linecap="square")
        if kind == "chains":
            self.mark_legend("chains", "łańcuchy", "chains")
            return self.line(obj["x1"], obj["y1"], obj["x2"], obj["y2"], stroke="#6b6b72", stroke_width="5", stroke_dasharray="10 5")
        x, y = float(obj["x"]), float(obj["y"])
        size = float(obj.get("size", 1))
        if kind in ("crate", "crate_stack"):
            out = self.r(x, y, size, size, fill="#b88952", stroke="#5b3c1e", stroke_width="2")
            out += self.line(x, y, x + size, y + size, stroke="#7a542d", stroke_width="1.5")
            out += self.line(x + size, y, x, y + size, stroke="#7a542d", stroke_width="1.5")
            return out
        if kind == "barrel":
            out = self.circle(x + size / 2, y + size / 2, size * 0.42, fill="#a9773f", stroke="#5b3c1e", stroke_width="2")
            out += self.line(x + size * 0.12, y + size * 0.35, x + size * 0.88, y + size * 0.35, stroke="#5b3c1e", stroke_width="1.2")
            out += self.line(x + size * 0.12, y + size * 0.65, x + size * 0.88, y + size * 0.65, stroke="#5b3c1e", stroke_width="1.2")
            return out
        if kind == "table":
            w = size * 1.5
            h = size * 0.7
            return self.r(x, y, w, h, fill="#b98d58", stroke="#5b3c1e", stroke_width="2") + self.r(x + 0.12, y + 0.12, w - 0.24, h - 0.24, fill="none", stroke="#8a6234", stroke_width="1")
        if kind == "bench":
            return self.r(x, y, size * 1.4, size * 0.35, fill="#b98d58", stroke="#5b3c1e", stroke_width="1.5")
        if kind == "pillar":
            out = self.circle(x + size / 2, y + size / 2, size * 0.42, fill="#bcae94", stroke="#5b4a33", stroke_width="2")
            out += self.circle(x + size / 2, y + size / 2, size * 0.28, fill="none", stroke="#8f7f63", stroke_width="1.2")
            return out
        if kind == "tree":
            out = self.circle(x + size / 2, y + size / 2, size * 0.48, fill="#7f9a5d", stroke="#4f6638", stroke_width="2")
            out += self.line(x + size / 2, y + size / 2, x + size / 2, y + size * 0.9, stroke="#5b4328", stroke_width="4")
            return out
        if kind == "bush":
            out = ""
            for dx, dy, r in ((0.3, 0.4, 0.28), (0.65, 0.35, 0.3), (0.5, 0.65, 0.3)):
                out += self.circle(x + dx, y + dy, r, fill="#7f9a5d", stroke="#4f6638", stroke_width="1.2")
            return out
        if kind == "rock":
            return self.polygon(
                [(x + 0.1, y + size * 0.8), (x + 0.2, y + size * 0.25), (x + size * 0.55, y + size * 0.1),
                 (x + size * 0.9, y + size * 0.45), (x + size * 0.8, y + size * 0.9)],
                fill="#a79b83", stroke="#5b4a33", stroke_width="2",
            )
        if kind == "cart":
            out = self.r(x, y, size * 1.3, size * 0.7, fill="#a9773f", stroke="#5b3c1e", stroke_width="2")
            out += self.circle(x + size * 0.3, y + size * 0.85, size * 0.18, fill="#5b3c1e")
            out += self.circle(x + size * 1.0, y + size * 0.85, size * 0.18, fill="#5b3c1e")
            return out
        if kind == "altar":
            out = self.r(x, y, size, size * 0.7, fill="#c9b48f", stroke="#5b4a33", stroke_width="2")
            out += self.polygon([(x + size / 2, y + 0.15), (x + size * 0.8, y + size * 0.35), (x + size / 2, y + size * 0.55), (x + size * 0.2, y + size * 0.35)], fill="none", stroke="#7b1f1f", stroke_width="1.5")
            return out
        if kind == "statue":
            out = self.r(x + size * 0.2, y + size * 0.7, size * 0.6, size * 0.25, fill="#b8aa90", stroke="#5b4a33", stroke_width="1.5")
            out += self.circle(x + size / 2, y + size * 0.4, size * 0.25, fill="#c9bda5", stroke="#5b4a33", stroke_width="1.5")
            return out
        if kind == "fountain":
            out = self.circle(x + size / 2, y + size / 2, size * 0.45, fill="#aecfdb", stroke="#5b4a33", stroke_width="2")
            out += self.circle(x + size / 2, y + size / 2, size * 0.14, fill="#8fb9ca", stroke="#5b4a33", stroke_width="1.2")
            return out
        if kind == "brazier":
            out = self.circle(x + size / 2, y + size / 2, size * 0.3, fill="#5b4a33", stroke="#2b1a12", stroke_width="1.5")
            out += self.polygon([(x + size * 0.35, y + size * 0.45), (x + size * 0.5, y + size * 0.1), (x + size * 0.65, y + size * 0.45)], fill=LIGHT, stroke="#a33a2a", stroke_width="1")
            return out
        if kind == "curtain":
            return self.line(obj["x1"], obj["y1"], obj["x2"], obj["y2"], stroke="#7b1f1f", stroke_width="4", stroke_dasharray="10 4")
        if kind == "chest":
            out = self.r(x, y, size, size * 0.7, fill="#8a5a2b", stroke="#4a2d12", stroke_width="2")
            out += self.r(x, y + size * 0.3, size, 0.12, fill="#d9b877", stroke="none")
            return out
        if kind == "hatch":
            self.mark_legend("hatch", "zapadnia", "hatch")
            out = self.r(x, y, size, size, fill="#8a6f4d", stroke="#4a3728", stroke_width="2.5")
            out += self.circle(x + size / 2, y + size / 2, size * 0.28, fill="none", stroke="#d9b877", stroke_width="2")
            out += self.line(x + size * 0.2, y + size * 0.2, x + size * 0.8, y + size * 0.8, stroke="#4a3728", stroke_width="1.5")
            out += self.line(x + size * 0.8, y + size * 0.2, x + size * 0.2, y + size * 0.8, stroke="#4a3728", stroke_width="1.5")
            return out
        if kind == "stairs":
            self.mark_legend("stairs", "schody", "stairs")
            out = self.r(x, y, size, size * 1.6, fill="#c9b48f", stroke="#5b4a33", stroke_width="2")
            for step in range(1, 6):
                sy = y + size * 1.6 * step / 6
                out += self.line(x + 0.08, sy, x + size - 0.08, sy, stroke="#8a6f4d", stroke_width="1.2")
            return out
        if kind == "bell":
            self.mark_legend("bell", "dzwon", "bell")
            out = self.circle(x + size / 2, y + size / 2, size * 0.4, fill="#c9a227", stroke="#5b4a33", stroke_width="2")
            out += self.polygon([(x + size * 0.3, y + size * 0.65), (x + size * 0.5, y + size * 0.15), (x + size * 0.7, y + size * 0.65)], fill="#e0c25a", stroke="#5b4a33", stroke_width="1.5")
            return out
        if kind == "winch":
            self.mark_legend("winch", "wyciąg", "winch")
            out = self.r(x, y, size, size * 0.8, fill="#8a6f4d", stroke="#4a3728", stroke_width="2")
            out += self.circle(x + size * 0.5, y + size * 0.4, size * 0.22, fill="#b9a98c", stroke="#4a3728", stroke_width="1.5")
            out += self.line(x + size * 0.5, y + size * 0.4, x + size * 0.8, y + size * 0.4, stroke="#4a3728", stroke_width="2")
            return out
        if kind == "shelf":
            out = self.r(x, y, size * 1.4, size * 0.35, fill="#a9773f", stroke="#5b3c1e", stroke_width="1.5")
            for line in (0.35, 0.7):
                out += self.line(x + 0.08, y + size * line, x + size * 1.32, y + size * line, stroke="#5b3c1e", stroke_width="1")
            return out
        if kind == "fireplace":
            out = self.r(x, y, size * 1.4, size * 0.8, fill="#8a6f4d", stroke="#4a3728", stroke_width="2")
            out += self.polygon([(x + size * 0.35, y + size * 0.65), (x + size * 0.7, y + size * 0.1), (x + size * 1.05, y + size * 0.65)], fill=LIGHT, stroke="#a33a2a", stroke_width="1.2")
            return out
        if kind == "rowboat":
            self.mark_legend("rowboat", "łódź", "rowboat")
            out = self.polygon(
                [(x, y + size * 0.5), (x + size * 0.2, y + size * 0.1), (x + size * 1.6, y + size * 0.1),
                 (x + size * 1.8, y + size * 0.5), (x + size * 1.6, y + size * 0.9), (x + size * 0.2, y + size * 0.9)],
                fill="#a9773f", stroke="#5b3c1e", stroke_width="2",
            )
            out += self.line(x + size * 0.3, y + size * 0.5, x + size * 1.5, y + size * 0.5, stroke="#5b3c1e", stroke_width="1.5")
            return out
        if kind == "mast":
            self.mark_legend("mast", "maszt", "mast")
            out = self.circle(x + size / 2, y + size / 2, size * 0.35, fill="#9a7b52", stroke="#4a3728", stroke_width="2")
            out += self.line(x + size / 2, y - size * 0.4, x + size / 2, y + size * 0.8, stroke="#5b3c1e", stroke_width="5")
            return out
        if kind == "bed":
            out = self.r(x, y, size, size * 0.6, fill="#c9b48f", stroke="#5b4a33", stroke_width="2")
            out += self.r(x + size * 0.08, y + size * 0.08, size * 0.84, size * 0.18, fill="#fffaf0", stroke="#8a6f4d", stroke_width="1")
            return out
        return self.r(x, y, size, size, fill=COVER, stroke="#5b3c1e", stroke_width="1.5")

    def hazard(self, hazard: dict) -> str:
        kind = hazard.get("type", "pit")
        x, y = float(hazard["x"]), float(hazard["y"])
        size = float(hazard.get("size", 1))
        self.mark_legend("hazard", "zagrożenie", "hazard")
        if kind == "pit":
            return self.circle(x + size / 2, y + size / 2, size * 0.45, fill="#3a2a1e", stroke="#1d120c", stroke_width="2", stroke_dasharray="5 3")
        if kind == "fire":
            out = ""
            for i in range(3):
                fx = x + size * (0.25 + i * 0.25)
                out += self.polygon([(fx - 0.12, y + size * 0.75), (fx, y + size * 0.2), (fx + 0.12, y + size * 0.75)], fill=LIGHT, stroke="#a33a2a", stroke_width="1")
            return out
        if kind == "spikes":
            out = ""
            for i in range(4):
                sx = x + 0.12 + i * (size - 0.24) / 3
                out += self.polygon([(sx - 0.07, y + size * 0.8), (sx, y + size * 0.2), (sx + 0.07, y + size * 0.8)], fill="#8d8d8d", stroke="#4a4a4a", stroke_width="1")
            return out
        if kind == "acid":
            return self.r(x, y, size, size, fill="#8fbf5a", fill_opacity="0.8", stroke="#4f7a2a", stroke_width="2", stroke_dasharray="4 2")
        if kind == "grease":
            return self.r(x, y, size, size, fill="#b08a3a", fill_opacity="0.55", stroke="#7a5a24", stroke_width="1.5")
        if kind == "ice":
            return self.r(x, y, size, size, fill="#cfe8ef", fill_opacity="0.85", stroke="#7fa9bb", stroke_width="2")
        if kind == "trap":
            out = self.r(x, y, size, size, fill="none", stroke=HAZARD, stroke_width="2", stroke_dasharray="4 3")
            out += self.text(x + size / 2, y + size / 2 + 0.15, "T", size=16, fill=HAZARD, weight="700")
            return out
        if kind == "ritual":
            self.mark_legend("ritual", "krąg rytualny", "ritual")
            out = self.circle(x + size / 2, y + size / 2, size * 0.46, fill="#f3e8c9", fill_opacity="0.55", stroke="#7b1f1f", stroke_width="2.5", stroke_dasharray="6 3")
            out += self.circle(x + size / 2, y + size / 2, size * 0.3, fill="none", stroke="#b0813a", stroke_width="1.5")
            for i in range(6):
                angle = math.radians(i * 60)
                px = x + size / 2 + math.cos(angle) * size * 0.38
                py = y + size / 2 + math.sin(angle) * size * 0.38
                out += self.circle(px, py, 0.06, fill="#7b1f1f", stroke="none")
            return out
        return self.r(x, y, size, size, fill=HAZARD, fill_opacity="0.7", stroke=HAZARD, stroke_width="2")

    def light(self, light: dict) -> str:
        x, y = float(light["x"]), float(light["y"])
        radius = float(light.get("radius", 4))
        kind = light.get("type", "fire")
        color = {"fire": LIGHT, "torch": LIGHT, "moon": "#d9e4ef", "day": "#f4e6b8", "magic": "#8fb7a8"}.get(kind, LIGHT)
        out = self.circle(x + 0.5, y + 0.5, radius, fill=color, fill_opacity="0.08", stroke=color, stroke_width="2", stroke_dasharray="6 4")
        out += self.circle(x + 0.5, y + 0.5, 0.12, fill=color, stroke="none")
        if self.mode == "dm":
            out += self.text(x + 0.5, y + 0.5 - radius - 0.15, f"{int(radius * 5)} ft", size=10, fill="#8a6a2a", italic=True)
        self.mark_legend("light", "źródło światła", "light")
        return out

    def label(self, label: dict) -> str:
        x, y = float(label["x"]), float(label["y"])
        value = str(label.get("text", ""))
        kind = label.get("kind", "number")
        if kind == "number":
            return (
                self.circle(x + 0.5, y + 0.5, 0.32, fill="#fffaf0", stroke=RED, stroke_width="2")
                + self.text(x + 0.5, y + 0.5 + 0.17, value, size=18, fill=RED, weight="700")
            )
        return self.text(x + 0.5, y + 0.5, value, size=float(label.get("size", 12)), fill=label.get("color", INK), weight=label.get("weight", "700"))

    def note(self, note: dict) -> str:
        x, y = float(note["x"]), float(note["y"])
        return self.text(x, y, str(note.get("text", "")), size=float(note.get("size", 10)), anchor=note.get("anchor", "start"), fill=note.get("color", "#5f4b38"), italic=True)

    def compass(self) -> str:
        x = self.W - 0.85
        y = 0.85
        out = self.circle(x, y, 0.48, fill="#fffaf0", fill_opacity="0.8", stroke="#5b4a33", stroke_width="1.5")
        out += self.polygon([(x, y - 0.38), (x + 0.12, y + 0.05), (x, y - 0.05), (x - 0.12, y + 0.05)], fill="#7b1f1f", stroke="none")
        out += self.text(x, y - 0.55, "N", size=11, fill="#5b4a33", weight="700")
        return out

    def scale_bar(self) -> str:
        x = 0.55
        y = self.H - 0.45
        out = self.line(x, y, x + 1, y, stroke="#2b1a12", stroke_width="3")
        out += self.line(x, y - 0.1, x, y + 0.1, stroke="#2b1a12", stroke_width="2")
        out += self.line(x + 1, y - 0.1, x + 1, y + 0.1, stroke="#2b1a12", stroke_width="2")
        out += self.text(x + 0.5, y - 0.18, "5 ft", size=10, fill="#2b1a12", weight="700")
        return out

    def legend_strip(self) -> str:
        if not self.legend_items:
            return ""
        top = self.H * UNIT + PAD
        out = [f'<rect x="0" y="{top:.1f}" width="{self.width_px:.1f}" height="{self.legend_h:.1f}" fill="#efe3cc"/>']
        out.append(f'<line x1="{PAD:.1f}" y1="{top:.1f}" x2="{self.width_px - PAD:.1f}" y2="{top:.1f}" stroke="#b0813a" stroke-width="1.5"/>')
        title = self.spec.get("title", "")
        out.append(f'<text x="{PAD + 4:.1f}" y="{top + 24:.1f}" style="font-family:Cinzel,Georgia,serif;font-size:13px;fill:#511313;font-weight:700;">{esc(title)}</text>')
        x = PAD + 4
        y = top + 28
        for key, (label, glyph) in self.legend_items.items():
            x += 150
            if x > self.width_px - 170:
                break
            # simple glyphs
            gx, gy = x, y - 6
            if glyph == "cover":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#b88952" stroke="#5b3c1e" stroke-width="1.5"/>')
            elif glyph == "difficult":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="url(#pat-difficult)" stroke="#a89873" stroke-width="1"/>')
            elif glyph == "water":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="url(#pat-water)" stroke="#7fa9bb" stroke-width="1"/>')
            elif glyph == "hazard":
                out.append(f'<polygon points="{gx + 6},{gy} {gx + 12},{gy + 12} {gx},{gy + 12}" fill="#a33a2a"/>')
            elif glyph == "door":
                out.append(f'<line x1="{gx}" y1="{gy + 6}" x2="{gx + 12}" y2="{gy + 6}" stroke="#7b1f1f" stroke-width="3"/>')
            elif glyph == "secret":
                out.append(f'<line x1="{gx}" y1="{gy + 6}" x2="{gx + 12}" y2="{gy + 6}" stroke="#a33a2a" stroke-width="2" stroke-dasharray="3 2"/>')
            elif glyph == "light":
                out.append(f'<circle cx="{gx + 6}" cy="{gy + 6}" r="5" fill="none" stroke="#e0a93a" stroke-width="1.5" stroke-dasharray="3 2"/>')
            elif glyph == "elevation":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#e0d0b0" stroke="#a98d60" stroke-width="1" stroke-dasharray="3 2"/>')
            elif glyph == "platform":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#e7ddc5" stroke="#8a6f4d" stroke-width="1.5"/>')
            elif glyph == "ritual":
                out.append(f'<circle cx="{gx + 6}" cy="{gy + 6}" r="5" fill="none" stroke="#7b1f1f" stroke-width="1.5" stroke-dasharray="2 1"/>')
            elif glyph == "chains":
                out.append(f'<line x1="{gx}" y1="{gy + 6}" x2="{gx + 12}" y2="{gy + 6}" stroke="#6b6b72" stroke-width="3" stroke-dasharray="4 2"/>')
            elif glyph == "stairs":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#c9b48f" stroke="#5b4a33" stroke-width="1"/>')
                for step in range(1, 4):
                    out.append(f'<line x1="{gx + 2}" y1="{gy + step * 3}" x2="{gx + 10}" y2="{gy + step * 3}" stroke="#8a6f4d" stroke-width="1"/>')
            elif glyph == "bell":
                out.append(f'<circle cx="{gx + 6}" cy="{gy + 6}" r="5" fill="#c9a227" stroke="#5b4a33" stroke-width="1"/>')
            elif glyph == "winch":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#8a6f4d" stroke="#4a3728" stroke-width="1"/><circle cx="{gx + 6}" cy="{gy + 6}" r="3" fill="#b9a98c" stroke="#4a3728" stroke-width="1"/>')
            elif glyph == "rowboat":
                out.append(f'<polygon points="{gx},{gy + 6} {gx + 3},{gy + 3} {gx + 9},{gy + 3} {gx + 12},{gy + 6} {gx + 9},{gy + 9} {gx + 3},{gy + 9}" fill="#a9773f" stroke="#5b3c1e" stroke-width="1"/>')
            elif glyph == "mast":
                out.append(f'<line x1="{gx + 6}" y1="{gy}" x2="{gx + 6}" y2="{gy + 12}" stroke="#5b3c1e" stroke-width="3"/><circle cx="{gx + 6}" cy="{gy + 6}" r="4" fill="#9a7b52" stroke="#4a3728" stroke-width="1"/>')
            elif glyph == "hatch":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#8a6f4d" stroke="#4a3728" stroke-width="1.5"/><circle cx="{gx + 6}" cy="{gy + 6}" r="3" fill="none" stroke="#d9b877" stroke-width="1.5"/>')
            out.append(f'<text x="{gx + 18}" y="{gy + 10}" style="font-family:Alegreya Sans,sans-serif;font-size:11px;fill:#4b3826;">{esc(label)}</text>')
        return "".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="JSON -> SVG mapa taktyczna D&D 5e")
    parser.add_argument("--spec", required=True, help="Plik JSON z opisem mapy")
    parser.add_argument("--out", required=True, help="Wyjściowy SVG")
    parser.add_argument("--mode", choices=["dm", "player"], default="dm")
    args = parser.parse_args()

    spec_path = Path(args.spec)
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    renderer = MapRenderer(spec, args.mode)
    svg = renderer.render()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"OK: {out} ({len(svg) / 1024:.1f} KiB, {renderer.width_in:.1f} x {renderer.height_in:.1f} in)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
