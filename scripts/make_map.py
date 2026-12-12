#!/usr/bin/env python3
"""Generate a print-friendly D&D 5e battle map as SVG from a small JSON spec.

Coordinates are in 5-foot squares. 1 square = 96 SVG units; the SVG is
exported at `inches_per_square` (default 0.5 in), so a 20x14 map fits on an
A4 landscape page with a legend.

Modes:
    dm      -- labels, secret doors, traps, lights and DM notes
    player  -- clean player handout; DM-only elements omitted

The JSON schema is documented in references/03-map-design.md and in
assets/map.example.json. Circular rooms and wells use `round_floors`,
`round_water`, `round_platforms`, `round_difficult` and `round_walls`.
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
    "rock": "#8d7c64",
}

# Low-ink fills for battle maps meant for printing. No texture backgrounds.
PRINT_FLOOR_FILLS = {
    "stone": "#fbfbf8",
    "wood": "#faf6ee",
    "cave": "#faf8f2",
    "grass": "#f9fbf4",
    "sand": "#fbf7ec",
    "temple": "#fcfaf5",
    "ship": "#f7f0e2",
    "marble": "#fcfcfa",
    "rock": "#f6f6f3",
}
PRINT_WOOD_FILL = "#f3ead8"
PRINT_STONE_FILL = "#f7f7f4"
PRINT_METAL_FILL = "#eeeeec"
PRINT_FIRE_FILL = "#f7ddb0"
PRINT_WATER_FILL = "#eaf4f8"
PRINT_INK = "#2a241d"
PRINT_GRID = "#4a4038"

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
        self.battle = spec.get("grid_style") == "battle"
        self.print_mode = bool(spec.get("print", self.battle))
        self.paper = "#ffffff" if self.print_mode else "#f7f0e1"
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
        return not note.get("player_only", False)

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

    def path(self, d: str, **attrs: object) -> str:
        extra = " ".join(f'{k.replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
        return f'<path d="{d}" {extra}/>'

    def rc(self, cx: float, cy: float, r: float, **attrs: object) -> str:
        """Circle in square coordinates (cx, cy, radius)."""
        extra = " ".join(f'{k.replace("_", "-")}="{esc(v)}"' for k, v in attrs.items())
        return f'<circle cx="{self.px(cx):.1f}" cy="{self.py(cy):.1f}" r="{r * UNIT:.1f}" {extra}/>'

    def polar(self, cx: float, cy: float, r: float, angle: float) -> tuple[float, float]:
        rad = math.radians(angle)
        return cx + r * math.cos(rad), cy + r * math.sin(rad)

    def arc_d(self, cx: float, cy: float, r: float, start: float, end: float) -> str:
        """SVG path data for a circular arc. Angles in degrees, 0 = east, clockwise."""
        x1, y1 = self.polar(cx, cy, r, start)
        x2, y2 = self.polar(cx, cy, r, end)
        large = 1 if abs(end - start) % 360 > 180 else 0
        return (
            f"M {self.px(x1):.1f} {self.py(y1):.1f} "
            f"A {r * UNIT:.1f} {r * UNIT:.1f} 0 {large} 1 {self.px(x2):.1f} {self.py(y2):.1f}"
        )

    def ring_d(self, cx: float, cy: float, inner: float, outer: float,
               start: float | None = None, end: float | None = None) -> str:
        """SVG path data for an annulus (full ring or sector)."""
        if start is None or end is None:
            # Two full circles; fill-rule=evenodd makes the inner one a hole.
            return (
                f"M {self.px(cx - outer):.1f} {self.py(cy):.1f} "
                f"A {outer * UNIT:.1f} {outer * UNIT:.1f} 0 1 1 {self.px(cx + outer):.1f} {self.py(cy):.1f} "
                f"A {outer * UNIT:.1f} {outer * UNIT:.1f} 0 1 1 {self.px(cx - outer):.1f} {self.py(cy):.1f} Z "
                f"M {self.px(cx - inner):.1f} {self.py(cy):.1f} "
                f"A {inner * UNIT:.1f} {inner * UNIT:.1f} 0 1 1 {self.px(cx + inner):.1f} {self.py(cy):.1f} "
                f"A {inner * UNIT:.1f} {inner * UNIT:.1f} 0 1 1 {self.px(cx - inner):.1f} {self.py(cy):.1f} Z"
            )
        sweep = (end - start) % 360
        large = 1 if sweep > 180 else 0
        ox1, oy1 = self.polar(cx, cy, outer, start)
        ox2, oy2 = self.polar(cx, cy, outer, end)
        ix2, iy2 = self.polar(cx, cy, inner, end)
        ix1, iy1 = self.polar(cx, cy, inner, start)
        return (
            f"M {self.px(ox1):.1f} {self.py(oy1):.1f} "
            f"A {outer * UNIT:.1f} {outer * UNIT:.1f} 0 {large} 1 {self.px(ox2):.1f} {self.py(oy2):.1f} "
            f"L {self.px(ix2):.1f} {self.py(iy2):.1f} "
            f"A {inner * UNIT:.1f} {inner * UNIT:.1f} 0 {large} 0 {self.px(ix1):.1f} {self.py(iy1):.1f} Z"
        )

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
            "rock": (
                '<pattern id="pat-rock" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#8d7c64"/>'
                '<path d="M12 22l10-6 8 7-6 9-11-2zM64 18l9 5-3 9-10-3zM24 66l12-4 7 8-8 9-10-5zM68 58l10 2-2 11-11-1z" '
                'fill="#7d6d56" stroke="#6e5f4a" stroke-width="1.5"/>'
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
            "water-print": (
                '<pattern id="pat-water-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#eaf4f8"/>'
                '<path d="M0 24c16-10 32 10 48 0s32-10 48 0M0 64c16-10 32 10 48 0s32-10 48 0" '
                'stroke="#7fa9bb" stroke-width="2" fill="none"/>'
                "</pattern>"
            ),
            "difficult-print": (
                '<pattern id="pat-difficult-print" width="48" height="48" patternUnits="userSpaceOnUse">'
                '<rect width="48" height="48" fill="#faf8f1"/>'
                '<circle cx="10" cy="14" r="2" fill="#b8b0a0"/>'
                '<circle cx="34" cy="30" r="2" fill="#b8b0a0"/>'
                '<path d="M4 40l8-8M28 12l8-8" stroke="#b8b0a0" stroke-width="1.4"/>'
                "</pattern>"
            ),
            "stone-print": (
                '<pattern id="pat-stone-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#efe9da"/>'
                '<path d="M0 42c20-8 38 8 52 2s28-8 44-2M18 0c6 20-6 36 4 52M62 56c8 14 2 28 12 40" stroke="#d8cbb2" stroke-width="1.4" fill="none"/>'
                '<circle cx="24" cy="24" r="1.8" fill="#d8cbb2"/>'
                '<circle cx="72" cy="72" r="1.6" fill="#d8cbb2"/>'
                "</pattern>"
            ),
            "wood-print": (
                '<pattern id="pat-wood-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#ead9b8"/>'
                '<path d="M0 24h96M0 48h96M0 72h96" stroke="#d2bb92" stroke-width="2"/>'
                '<path d="M24 0v24M72 24v24M48 48v24M24 72v24" stroke="#d2bb92" stroke-width="1"/>'
                "</pattern>"
            ),
            "cave-print": (
                '<pattern id="pat-cave-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#ece5d5"/>'
                '<path d="M12 20l8 5-6 6M70 14l7 8-9 3M30 70l9 4-4 8M78 62l6 6-8 5" stroke="#d6c9b0" stroke-width="1.8" fill="none"/>'
                "</pattern>"
            ),
            "grass-print": (
                '<pattern id="pat-grass-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#e9efdb"/>'
                '<path d="M18 70l4-10 4 10M62 26l3-8 3 8M44 80l3-8 3 8M80 54l3-7 3 7" stroke="#c3cfa6" stroke-width="1.8" fill="none"/>'
                "</pattern>"
            ),
            "sand-print": (
                '<pattern id="pat-sand-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#f2e6c9"/>'
                '<circle cx="20" cy="20" r="1.4" fill="#ddcba6"/>'
                '<circle cx="70" cy="34" r="1.2" fill="#ddcba6"/>'
                '<circle cx="42" cy="78" r="1.3" fill="#ddcba6"/>'
                '<path d="M0 54c18-8 30 8 48 0s30 8 48 0" stroke="#e4d4b1" stroke-width="1.8" fill="none"/>'
                "</pattern>"
            ),
            "temple-print": (
                '<pattern id="pat-temple-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#f1e8d2"/>'
                '<path d="M0 0h96v96H0zM24 24h48v48H24z" fill="none" stroke="#ddcfb2" stroke-width="1.4"/>'
                "</pattern>"
            ),
            "ship-print": (
                '<pattern id="pat-ship-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#e5d3b0"/>'
                '<path d="M0 24h96M0 48h96M0 72h96" stroke="#cdb68d" stroke-width="2"/>'
                "</pattern>"
            ),
            "marble-print": (
                '<pattern id="pat-marble-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#f4efe3"/>'
                '<path d="M0 60c24-18 44 18 96-8M20 0c10 20-8 40 8 64" stroke="#e0d6c4" stroke-width="1.1" fill="none"/>'
                "</pattern>"
            ),
            "rock-print": (
                '<pattern id="pat-rock-print" width="96" height="96" patternUnits="userSpaceOnUse">'
                '<rect width="96" height="96" fill="#ece7dc"/>'
                '<path d="M12 22l10-6 8 7-6 9-11-2zM64 18l9 5-3 9-10-3zM24 66l12-4 7 8-8 9-10-5z" fill="#e3dccd" stroke="#d2c8b6" stroke-width="1.2"/>'
                "</pattern>"
            ),
        }
        return "<defs>" + "".join(patterns.values()) + self.grid_clip_def() + "</defs>"

    def grid_clip_def(self) -> str:
        clip = self.spec.get("grid_clip")
        if not clip:
            return ""
        shapes = clip if isinstance(clip, list) else [clip]
        body = []
        for shape in shapes:
            if shape.get("shape", "rect") == "circle":
                body.append(
                    f'<circle cx="{self.px(float(shape["cx"])):.1f}" cy="{self.py(float(shape["cy"])):.1f}" '
                    f'r="{float(shape["r"]) * UNIT:.1f}"/>'
                )
            else:
                body.append(
                    f'<rect x="{self.px(float(shape["x"])):.1f}" y="{self.py(float(shape["y"])):.1f}" '
                    f'width="{float(shape["w"]) * UNIT:.1f}" height="{float(shape["h"]) * UNIT:.1f}"/>'
                )
        return f'<clipPath id="grid-clip">{"".join(body)}</clipPath>'

    # ---------------------------------------------------------------- render
    def floor_fill(self, style: str) -> str:
        if self.print_mode:
            return f"url(#pat-{style}-print)" if style in FLOOR_STYLES else "#ffffff"
        return f"url(#pat-{style})"

    def render(self) -> str:
        title = self.spec.get("title", "Mapa")
        self.add(self.defs())
        page_fill = "#ffffff" if self.print_mode else "#f7f0e1"
        self.add(
            f'<rect x="0" y="0" width="{self.width_px:.1f}" height="{self.height_px:.1f}" fill="{page_fill}"/>'
        )
        # base floor
        base_fill = "#ffffff" if self.print_mode else f"url(#pat-{self.base_style})"
        self.add(self.r(0, 0, self.W, self.H, fill=base_fill, stroke="none"))
        # overlapping floors
        for floor in self.spec.get("floors", []):
            if not self.visible(floor):
                continue
            style = floor.get("style", self.base_style)
            if style not in FLOOR_STYLES:
                style = self.base_style
            self.add(self.r(floor["x"], floor["y"], floor["w"], floor["h"], fill=self.floor_fill(style), stroke="none"))
        for floor in self.spec.get("round_floors", []):
            if not self.visible(floor):
                continue
            style = floor.get("style", self.base_style)
            if style not in FLOOR_STYLES:
                style = self.base_style
            self.add(self.round_area(floor, self.floor_fill(style), stroke="none"))
        # water
        water_pattern = "url(#pat-water-print)" if self.print_mode else "url(#pat-water)"
        for water in self.spec.get("water", []):
            if not self.visible(water):
                continue
            self.add(self.r(water["x"], water["y"], water["w"], water["h"], fill=water_pattern, stroke="#7fa9bb", stroke_width="1.5"))
            self.mark_legend("water", "woda", "water")
        for water in self.spec.get("round_water", []):
            if not self.visible(water):
                continue
            self.add(self.round_area(water, water_pattern, stroke="#7fa9bb", stroke_width="1.5"))
            self.mark_legend("water", "woda", "water")
        # raised platforms drawn above water
        for platform in self.spec.get("platforms", []):
            if not self.visible(platform):
                continue
            style = platform.get("style", "stone")
            if style not in FLOOR_STYLES:
                style = "stone"
            if self.print_mode:
                self.add(self.r(platform["x"] + 0.08, platform["y"] + 0.08, platform["w"], platform["h"], fill="#000000", fill_opacity="0.10", stroke="none"))
            self.add(self.r(platform["x"], platform["y"], platform["w"], platform["h"], fill=self.floor_fill(style), stroke="#8a6f4d", stroke_width="2.5"))
            self.add(self.r(platform["x"] + 0.12, platform["y"] + 0.12, platform["w"] - 0.24, platform["h"] - 0.24, fill="none", stroke="#b9a98c", stroke_width="1"))
            if self.mode == "dm" and platform.get("height", 5):
                self.add(self.text(platform["x"] + platform["w"] / 2, platform["y"] + platform["h"] / 2 + 0.2, f"+{platform.get('height', 5)} ft", size=12, fill="#7a5a32", italic=True))
            self.mark_legend("platform", "platforma", "platform")
        for platform in self.spec.get("round_platforms", []):
            if not self.visible(platform):
                continue
            self.add(self.round_platform(platform))
            self.mark_legend("platform", "platforma", "platform")
        # difficult terrain
        diff_pattern = "url(#pat-difficult-print)" if self.print_mode else "url(#pat-difficult)"
        for diff in self.spec.get("difficult", []):
            if not self.visible(diff):
                continue
            self.add(self.r(diff["x"], diff["y"], diff["w"], diff["h"], fill=diff_pattern, stroke="#a89873", stroke_width="1.2", stroke_dasharray="4 3"))
            self.mark_legend("difficult", "trudny teren", "difficult")
        for diff in self.spec.get("round_difficult", []):
            if not self.visible(diff):
                continue
            self.add(self.round_area(diff, diff_pattern, stroke="#a89873", stroke_width="1.2", stroke_dasharray="4 3"))
            self.mark_legend("difficult", "trudny teren", "difficult")
        # elevation zones
        for elev in self.spec.get("elevation", []):
            if not self.visible(elev):
                continue
            elev_fill = "#f7f7f4" if self.print_mode else "#e0d0b0"
            self.add(self.r(elev["x"], elev["y"], elev["w"], elev["h"], fill=elev_fill, fill_opacity="0.65" if not self.print_mode else "1", stroke="#a98d60" if not self.print_mode else PRINT_INK, stroke_width="2", stroke_dasharray="8 4"))
            if self.mode == "dm":
                label = f"+{elev.get('height', 5)} ft"
                self.add(self.text(elev["x"] + elev["w"] / 2, elev["y"] + elev["h"] / 2 + 0.25, label, size=13, fill=PRINT_INK if self.print_mode else "#7a5a32", italic=True))
            self.mark_legend("elevation", "wyniesienie", "elevation")
        # grid
        if self.spec.get("grid", True):
            self.add(self.grid())
        # walls and doors
        for wall in self.spec.get("walls", []):
            if not self.visible(wall):
                continue
            self.add(self.wall(wall))
        for wall in self.spec.get("round_walls", []):
            if not self.visible(wall):
                continue
            self.add(self.round_wall(wall))
        for door in self.spec.get("doors", []):
            if not self.visible_door(door):
                continue
            self.add(self.door(door))
        # cover and objects
        for obj in self.spec.get("cover", []):
            if not self.visible(obj):
                continue
            self.add(self.cover_battle(obj) if self.battle else self.cover(obj))
        # hazards
        for hazard in self.spec.get("hazards", []):
            if not self.visible_hazard(hazard):
                continue
            self.add(self.hazard_battle(hazard) if self.battle else self.hazard(hazard))
        # lights
        for light in self.spec.get("lights", []):
            if not self.visible_light(light):
                continue
            self.add(self.light_marker(light) if self.print_mode else self.light(light))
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
        battle = self.spec.get("grid_style") == "battle"
        lines = []
        color = PRINT_GRID if self.print_mode else GRID
        for x in range(int(self.W) + 1):
            if self.print_mode:
                width = 3.4 if x % 5 == 0 else 1.7
                opacity = 1.0 if x % 5 == 0 else 0.78
            else:
                width = 2.8 if x % 5 == 0 else (1.1 if battle else 0.8)
                opacity = 0.9 if x % 5 == 0 else (0.55 if battle else 0.45)
            lines.append(self.line(x, 0, x, self.H, stroke=color, stroke_width=width, opacity=opacity))
        for y in range(int(self.H) + 1):
            if self.print_mode:
                width = 3.4 if y % 5 == 0 else 1.7
                opacity = 1.0 if y % 5 == 0 else 0.78
            else:
                width = 2.8 if y % 5 == 0 else (1.1 if battle else 0.8)
                opacity = 0.9 if y % 5 == 0 else (0.55 if battle else 0.45)
            lines.append(self.line(0, y, self.W, y, stroke=color, stroke_width=width, opacity=opacity))
        if self.spec.get("grid_clip"):
            return '<g clip-path="url(#grid-clip)">' + "".join(lines) + "</g>"
        return "".join(lines)

    def round_area(self, item: dict, fill: str, **attrs: object) -> str:
        """Circle or annulus fill. Use `inner` for a ring, optional start/end for a sector."""
        cx, cy = float(item["cx"]), float(item["cy"])
        outer = float(item["r"] if "r" in item else item["outer"])
        inner = float(item.get("inner", 0))
        if inner <= 0:
            return self.rc(cx, cy, outer, fill=fill, **attrs)
        d = self.ring_d(cx, cy, inner, outer, item.get("start"), item.get("end"))
        attrs.setdefault("fill_rule", "evenodd")
        return self.path(d, fill=fill, **attrs)

    def round_platform(self, item: dict) -> str:
        cx, cy = float(item["cx"]), float(item["cy"])
        outer = float(item["r"] if "r" in item else item["outer"])
        inner = float(item.get("inner", 0))
        start, end = item.get("start"), item.get("end")
        out = ""
        if self.print_mode:
            shadow_item = dict(item)
            shadow_item["cx"] = cx + 0.06
            shadow_item["cy"] = cy + 0.06
            out += self.round_area(shadow_item, "#000000", fill_opacity="0.10", stroke="none")
        out += self.round_area(item, self.floor_fill("stone"), stroke="#8a6f4d", stroke_width="2.5")
        if inner > 0:
            if start is None or end is None:
                out += self.rc(cx, cy, inner, fill="none", stroke="#b9a98c", stroke_width="1")
            else:
                out += self.path(self.arc_d(cx, cy, inner, end, start), fill="none", stroke="#b9a98c", stroke_width="1")
        if self.mode == "dm":
            if inner > 0 and start is not None and end is not None:
                mid = (float(start) + (float(end) - float(start)) / 2) % 360
                lx, ly = self.polar(cx, cy, (inner + outer) / 2, mid)
            else:
                lx, ly = cx, cy
            self.add(self.text(lx, ly + 0.15, f"+{item.get('height', 5)} ft", size=12, fill=PRINT_INK if self.print_mode else "#7a5a32", italic=True))
        return out

    def round_wall(self, wall: dict) -> str:
        cx, cy = float(wall["cx"]), float(wall["cy"])
        r = float(wall["r"])
        style = wall.get("style", "stone")
        color = WALL if style in ("stone", "cave", "temple", "marble") else "#5b4328"
        width = float(wall.get("width", 9))
        light = WALL_LIGHT
        if self.print_mode:
            color = PRINT_INK
            light = "#8a8a8a"
        start, end = wall.get("start"), wall.get("end")
        inner_w = max(1.5, width - 6)
        if style == "rail":
            color, width = (PRINT_INK if self.print_mode else "#8a6d45"), 5
        if start is None or end is None:
            return (
                self.rc(cx, cy, r, fill="none", stroke=color, stroke_width=f"{width:g}")
                + self.rc(cx, cy, r, fill="none", stroke=light, stroke_width=f"{inner_w:g}")
            )
        d = self.arc_d(cx, cy, r, float(start), float(end))
        if style == "rail":
            return self.path(d, fill="none", stroke=color, stroke_width=f"{width:g}")
        return (
            self.path(d, fill="none", stroke=color, stroke_width=f"{width:g}", stroke_linecap="square")
            + self.path(d, fill="none", stroke=light, stroke_width=f"{inner_w:g}", stroke_linecap="square")
        )

    def wall(self, wall: dict) -> str:
        style = wall.get("style", "stone")
        color = WALL if style in ("stone", "cave", "temple", "marble") else "#5b4328"
        width = 9 if style in ("stone", "cave", "temple", "marble") else 6
        light = WALL_LIGHT
        if self.print_mode:
            color = PRINT_INK
            light = "#8a8a8a"
        if style == "fence":
            return self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke="#6b4f2e", stroke_width="4", stroke_dasharray="8 5")
        if style == "rail":
            return self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke=color, stroke_width="5")
        shadow = ""
        if self.print_mode and style not in ("rail", "fence"):
            shadow = self.line(wall["x1"] + 0.05, wall["y1"] + 0.05, wall["x2"] + 0.05, wall["y2"] + 0.05,
                               stroke="#000000", stroke_width=str(width + 2), opacity="0.12")
        return shadow + (
            self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke=color, stroke_width=str(width), stroke_linecap="square")
            + self.line(wall["x1"], wall["y1"], wall["x2"], wall["y2"], stroke=light, stroke_width=str(max(1.5, width - 6)), stroke_linecap="square")
        )

    def door(self, door: dict) -> str:
        x, y = float(door["x"]), float(door["y"])
        orientation = door.get("orientation", "h")
        kind = door.get("type", "door")
        if self.print_mode:
            if kind == "secret":
                color = "#8a2a2a"
            elif kind == "portcullis":
                color = "#4a4a4a"
            else:
                color = "#7a4a22"
        else:
            color = RED if kind != "secret" else "#a33a2a"
        dash = "6 4" if kind == "secret" else "none"
        erase_fill = "#e6dcc6" if self.print_mode else self.paper
        # erase the wall under the opening
        if orientation == "h":
            self.add(self.r(x - 0.55, y - 0.13, 1.1, 0.26, fill=erase_fill, stroke="none"))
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
            self.add(self.r(x - 0.13, y - 0.55, 0.26, 1.1, fill=erase_fill, stroke="none"))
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
        if kind == "cage":
            w = size
            h = float(obj.get("h", size * 1.4))
            out = self.r(x, y, w, h, fill="#cbb995", fill_opacity="0.18", stroke="#4a3728", stroke_width="3")
            step = 0.25
            bars = int(w / step)
            for i in range(1, bars):
                bx = x + i * step
                out += self.line(bx, y + 0.06, bx, y + h - 0.06, stroke="#4a3728", stroke_width="2")
            out += self.line(x + 0.06, y + 0.06, x + w - 0.06, y + 0.06, stroke="#4a3728", stroke_width="2.5")
            out += self.line(x + 0.06, y + h - 0.06, x + w - 0.06, y + h - 0.06, stroke="#4a3728", stroke_width="2.5")
            out += self.circle(x + w / 2, y + h - 0.12, 0.09, fill="none", stroke="#b0813a", stroke_width="2")
            self.mark_legend("cage", "klatka", "cage")
            return out
        if kind == "sacks":
            out = self.circle(x + size * 0.28, y + size * 0.62, size * 0.24, fill="#c9b48f", stroke="#6b5433", stroke_width="1.5")
            out += self.circle(x + size * 0.62, y + size * 0.5, size * 0.28, fill="#bfa87f", stroke="#6b5433", stroke_width="1.5")
            out += self.circle(x + size * 0.74, y + size * 0.82, size * 0.2, fill="#c9b48f", stroke="#6b5433", stroke_width="1.5")
            return out
        if kind == "hatch":
            self.mark_legend("hatch", "zapadnia", "hatch")
            out = self.r(x, y, size, size, fill="#8a6f4d", stroke="#4a3728", stroke_width="2.5")
            out += self.circle(x + size / 2, y + size / 2, size * 0.28, fill="none", stroke="#d9b877", stroke_width="2")
            out += self.line(x + size * 0.2, y + size * 0.2, x + size * 0.8, y + size * 0.8, stroke="#4a3728", stroke_width="1.5")
            out += self.line(x + size * 0.8, y + size * 0.2, x + size * 0.2, y + size * 0.8, stroke="#4a3728", stroke_width="1.5")
            return out
        if kind == "grate":
            self.mark_legend("grate", "krata studni", "grate")
            cx, cy = x + size / 2, y + size / 2
            r = size * 0.46
            out = ""
            for i in range(-2, 3):
                off = i * r / 2.5
                half = math.sqrt(max(0.0, r * r - off * off))
                out += self.line(cx - half, cy + off, cx + half, cy + off, stroke="#4a3728", stroke_width="1.4")
                out += self.line(cx + off, cy - half, cx + off, cy + half, stroke="#4a3728", stroke_width="1.4")
            out += self.circle(cx, cy, r, fill="none", stroke="#4a3728", stroke_width="3")
            out += self.circle(cx, cy, r * 0.86, fill="none", stroke="#d9b877", stroke_width="1")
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
        if kind == "valve":
            self.mark_legend("valve", "zawór", "valve")
            cx, cy = x + size / 2, y + size / 2
            out = self.circle(cx, cy, size * 0.42, fill="#8a6f4d", stroke="#4a3728", stroke_width="2")
            out += self.circle(cx, cy, size * 0.3, fill="none", stroke="#d9b877", stroke_width="2")
            out += self.circle(cx, cy, size * 0.1, fill="#4a3728", stroke="none")
            for i in range(4):
                angle = math.radians(i * 45)
                out += self.line(
                    cx - math.cos(angle) * size * 0.28, cy - math.sin(angle) * size * 0.28,
                    cx + math.cos(angle) * size * 0.28, cy + math.sin(angle) * size * 0.28,
                    stroke="#4a3728", stroke_width="2",
                )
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

    def battle_footprint(self, obj: dict, kind: str) -> tuple[float, float, float, float]:
        """Snap a battle-map obstacle to whole 5-ft squares. Minimum footprint 1x1."""
        x, y = round(float(obj["x"])), round(float(obj["y"]))
        size = max(1.0, round(float(obj.get("size", 1))))
        if kind in ("table", "bench", "shelf", "fireplace", "cart"):
            return x, y, size * 2.0, size
        if kind == "rowboat":
            return x, y, max(2.0, size * 2.0), size
        if kind == "cage":
            return x, y, max(1.0, round(float(obj.get("size", 2)))), max(1.0, round(float(obj.get("h", 1.5))))
        return x, y, size, size

    def cover_battle(self, obj: dict) -> str:
        """Illustrated, print-friendly obstacle on whole 5-ft squares."""
        kind = obj.get("type", "crate")
        ink = PRINT_INK
        wood = "#d8b274"
        wood_dark = "#9b6c34"
        wood_light = "#efd6a2"
        stone = "#d4ccba"
        stone_dark = "#8f836c"
        stone_light = "#e8e1d1"
        metal = "#c9c5bb"
        metal_dark = "#7d796f"
        fire = "#e7b25d"
        fire_dark = "#b45a2a"
        foliage = "#a8bf7a"
        foliage_dark = "#6f8748"
        water = "#a9d4e2"
        water_dark = "#5e94a6"

        def sh_rect(x0: float, y0: float, w0: float, h0: float) -> str:
            return self.r(x0 + 0.07, y0 + 0.07, w0, h0, fill="#000000", fill_opacity="0.10", stroke="none")

        def sh_circle(cx0: float, cy0: float, r0: float) -> str:
            return self.circle(cx0 + 0.07, cy0 + 0.07, r0, fill="#000000", fill_opacity="0.10", stroke="none")

        if kind in ("low_wall", "chains", "curtain"):
            x1, y1 = round(float(obj["x1"])), round(float(obj["y1"]))
            x2, y2 = round(float(obj["x2"])), round(float(obj["y2"]))
            if (x1, y1) == (x2, y2):
                x2 += 1
            if kind == "low_wall":
                return (
                    self.line(x1 + 0.06, y1 + 0.06, x2 + 0.06, y2 + 0.06, stroke="#000000", stroke_width="9", opacity="0.12")
                    + self.line(x1, y1, x2, y2, stroke=stone_dark, stroke_width="8", stroke_linecap="square")
                    + self.line(x1, y1, x2, y2, stroke=stone, stroke_width="4", stroke_linecap="square")
                )
            if kind == "chains":
                return self.line(x1, y1, x2, y2, stroke=metal_dark, stroke_width="3", stroke_dasharray="5 3")
            return self.line(x1, y1, x2, y2, stroke="#5a4a66", stroke_width="3", stroke_dasharray="8 4")

        x, y, w, h = self.battle_footprint(obj, kind)
        cx, cy = x + w / 2, y + h / 2
        out = ""
        if kind in ("crate", "crate_stack"):
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=wood, stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.1, y + 0.1, w - 0.2, h - 0.2, fill="none", stroke=wood_dark, stroke_width="1.2")
            out += self.line(x + 0.1, y + 0.1, x + w - 0.1, y + h - 0.1, stroke=wood_dark, stroke_width="1.4")
            out += self.line(x + w - 0.1, y + 0.1, x + 0.1, y + h - 0.1, stroke=wood_dark, stroke_width="1.4")
            for nx, ny in ((0.14, 0.14), (w - 0.14, 0.14), (0.14, h - 0.14), (w - 0.14, h - 0.14)):
                out += self.circle(x + nx, y + ny, 0.03, fill=ink, stroke="none")
            if kind == "crate_stack":
                out += self.r(x + 0.2, y + 0.2, w - 0.4, h - 0.4, fill="none", stroke=ink, stroke_width="1")
        elif kind == "barrel":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w / 2, fill=wood, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy, w * 0.34, fill=wood_light, stroke=wood_dark, stroke_width="1.2")
            for dy in (-h * 0.22, h * 0.22):
                out += self.line(x + w * 0.06, cy + dy, x + w * 0.94, cy + dy, stroke=wood_dark, stroke_width="1.5")
            out += self.circle(cx, cy, 0.055, fill=ink, stroke="none")
        elif kind == "pillar":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w / 2, fill=stone, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy, w * 0.34, fill=stone_light, stroke=stone_dark, stroke_width="1.4")
            for i in range(8):
                angle = math.radians(i * 45)
                out += self.line(
                    cx + math.cos(angle) * w * 0.18, cy + math.sin(angle) * w * 0.18,
                    cx + math.cos(angle) * w * 0.46, cy + math.sin(angle) * w * 0.46,
                    stroke=stone_dark, stroke_width="1",
                )
        elif kind in ("table", "bench", "shelf", "fireplace"):
            fill = stone if kind == "fireplace" else wood
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=fill, stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.1, y + 0.1, w - 0.2, h - 0.2, fill="none", stroke=wood_dark if kind != "fireplace" else stone_dark, stroke_width="1")
            if kind == "table":
                for px in (0.3, 0.6, 0.9):
                    if px < w - 0.1:
                        out += self.line(x + px, y + 0.12, x + px, y + h - 0.12, stroke=wood_dark, stroke_width="0.8")
                for lx, ly in ((0.14, 0.14), (w - 0.14, 0.14), (0.14, h - 0.14), (w - 0.14, h - 0.14)):
                    out += self.r(x + lx - 0.04, y + ly - 0.04, 0.08, 0.08, fill=ink, stroke="none")
            elif kind == "bench":
                out += self.line(x + 0.12, y + h * 0.33, x + w - 0.12, y + h * 0.33, stroke=wood_dark, stroke_width="1")
                out += self.line(x + 0.12, y + h * 0.66, x + w - 0.12, y + h * 0.66, stroke=wood_dark, stroke_width="1")
            elif kind == "shelf":
                for dy in (h * 0.32, h * 0.64):
                    out += self.line(x + 0.12, y + dy, x + w - 0.12, y + dy, stroke=wood_dark, stroke_width="1.2")
                for ix, iy in ((0.28, 0.18), (0.62, 0.5), (0.78, 0.18)):
                    out += self.circle(x + w * ix, y + h * iy, 0.045, fill=stone_dark, stroke="none")
            else:
                out += self.r(x + w * 0.22, y + h * 0.62, w * 0.56, h * 0.26, fill="#5b4a3a", stroke=ink, stroke_width="1")
                out += self.polygon([(cx - 0.22, y + h * 0.7), (cx - 0.05, y + h * 0.24), (cx + 0.08, y + h * 0.7)], fill=fire, stroke=fire_dark, stroke_width="1")
                out += self.polygon([(cx - 0.02, y + h * 0.72), (cx + 0.12, y + h * 0.36), (cx + 0.24, y + h * 0.72)], fill=fire, stroke=fire_dark, stroke_width="1")
        elif kind == "chest":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=wood, stroke=ink, stroke_width="2.4")
            out += self.line(x, y + h * 0.3, x + w, y + h * 0.3, stroke=ink, stroke_width="1.5")
            out += self.r(x + w * 0.1, y + h * 0.1, w * 0.8, h * 0.12, fill=metal, stroke=metal_dark, stroke_width="0.8")
            out += self.r(x + w * 0.43, y + h * 0.38, w * 0.14, h * 0.16, fill=metal, stroke=ink, stroke_width="1")
        elif kind == "cage":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill="#f3efe4", stroke=ink, stroke_width="2.6")
            step = 0.25
            bars = int(w / step)
            for i in range(1, bars):
                bx = x + i * step
                out += self.line(bx, y + 0.06, bx, y + h - 0.06, stroke=ink, stroke_width="1.8")
            out += self.line(x + 0.06, y + 0.06, x + w - 0.06, y + 0.06, stroke=ink, stroke_width="2.2")
            out += self.line(x + 0.06, y + h - 0.06, x + w - 0.06, y + h - 0.06, stroke=ink, stroke_width="2.2")
            out += self.circle(cx, y + h - 0.12, 0.09, fill="none", stroke=metal_dark, stroke_width="2")
        elif kind == "hatch":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=stone, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy, w * 0.32, fill=stone_light, stroke=stone_dark, stroke_width="1.5")
            out += self.line(x + w * 0.15, y + h * 0.15, x + w * 0.85, y + h * 0.85, stroke=stone_dark, stroke_width="1.2")
            out += self.line(x + w * 0.85, y + h * 0.15, x + w * 0.15, y + h * 0.85, stroke=stone_dark, stroke_width="1.2")
        elif kind == "grate":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w / 2, fill="#eef2f2", stroke=ink, stroke_width="2.6")
            for i in range(-2, 3):
                off = i * w / 5
                half = math.sqrt(max(0.0, (w / 2) ** 2 - off ** 2))
                out += self.line(cx - half, cy + off, cx + half, cy + off, stroke=ink, stroke_width="1.3")
                out += self.line(cx + off, cy - half, cx + off, cy + half, stroke=ink, stroke_width="1.3")
        elif kind == "stairs":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=stone, stroke=ink, stroke_width="2.4")
            for step in range(1, int(h * 4)):
                sy = y + h * step / 4
                out += self.line(x + 0.08, sy, x + w - 0.08, sy, stroke=stone_dark, stroke_width="1.3")
                if step % 2 == 0:
                    out += self.r(x + 0.1, sy - h / 8, w - 0.2, h / 8, fill=stone_dark, fill_opacity="0.12", stroke="none")
        elif kind == "bell":
            out = sh_circle(cx, cy + h * 0.18, w * 0.3)
            out += self.polygon([
                (cx - w * 0.12, cy - h * 0.3), (cx + w * 0.12, cy - h * 0.3),
                (cx + w * 0.24, cy + h * 0.16), (cx + w * 0.32, cy + h * 0.26),
                (cx - w * 0.32, cy + h * 0.26), (cx - w * 0.24, cy + h * 0.16),
            ], fill=metal, stroke=ink, stroke_width="2")
            out += self.line(cx - w * 0.32, cy + h * 0.26, cx + w * 0.32, cy + h * 0.26, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy + h * 0.34, w * 0.06, fill=ink, stroke="none")
            out += self.circle(cx, y + h * 0.06, w * 0.06, fill="none", stroke=metal_dark, stroke_width="1.4")
        elif kind == "winch":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=wood, stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.1, y + 0.1, w - 0.2, h - 0.2, fill="none", stroke=wood_dark, stroke_width="1.2")
            out += self.circle(cx, cy, w * 0.24, fill=metal, stroke=metal_dark, stroke_width="1.4")
            out += self.line(cx, cy, cx + w * 0.36, cy, stroke=ink, stroke_width="2")
            out += self.circle(cx + w * 0.36, cy, 0.05, fill=ink, stroke="none")
        elif kind == "valve":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w / 2, fill=metal, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy, w * 0.31, fill="none", stroke=metal_dark, stroke_width="1.5")
            for i in range(4):
                angle = math.radians(i * 45)
                out += self.line(
                    cx - math.cos(angle) * w * 0.42, cy - math.sin(angle) * w * 0.42,
                    cx + math.cos(angle) * w * 0.42, cy + math.sin(angle) * w * 0.42,
                    stroke=ink, stroke_width="1.5",
                )
            out += self.circle(cx, cy, w * 0.09, fill=ink, stroke="none")
        elif kind == "altar":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=stone, stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.08, y + 0.08, w - 0.16, h - 0.16, fill=stone_light, stroke=stone_dark, stroke_width="1")
            out += self.polygon([(cx, y + h * 0.18), (x + w * 0.8, cy), (cx, y + h * 0.82), (x + w * 0.2, cy)], fill="none", stroke="#7b1f1f", stroke_width="1.6")
            out += self.circle(cx, cy, 0.06, fill="#b0813a", stroke="none")
        elif kind == "statue":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=stone, stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.18, y + h * 0.62, w * 0.64, h * 0.22, fill=stone_dark, stroke=ink, stroke_width="1.2")
            out += self.circle(cx, y + h * 0.38, w * 0.22, fill=stone_light, stroke=stone_dark, stroke_width="1.4")
            out += self.r(x + w * 0.36, y + h * 0.52, w * 0.28, h * 0.18, fill=stone_light, stroke=stone_dark, stroke_width="1.2")
        elif kind == "fountain":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w / 2, fill=stone, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy, w * 0.38, fill=water, stroke=water_dark, stroke_width="1.4")
            out += self.circle(cx, cy, w * 0.12, fill=water_dark, stroke="none")
            out += self.line(cx - w * 0.28, cy, cx + w * 0.28, cy, stroke="#ffffff", stroke_width="1", opacity="0.6")
        elif kind == "brazier":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w / 2, fill=stone, stroke=ink, stroke_width="2.4")
            out += self.circle(cx, cy, w * 0.34, fill=stone_dark, stroke=ink, stroke_width="1.2")
            out += self.polygon([(cx - 0.2, cy + h * 0.22), (cx - 0.06, cy - h * 0.2), (cx + 0.06, cy + h * 0.05), (cx + 0.2, cy + h * 0.22)], fill=fire, stroke=fire_dark, stroke_width="1")
        elif kind == "tree":
            out = sh_circle(cx, cy, w / 2) + self.circle(cx, cy, w * 0.48, fill=foliage, stroke=foliage_dark, stroke_width="2.2")
            out += self.circle(cx - w * 0.16, cy - h * 0.14, w * 0.2, fill="#b9cc8a", stroke=foliage_dark, stroke_width="1")
            out += self.line(cx, cy, cx, y + h * 0.92, stroke="#7a5a32", stroke_width="4")
        elif kind == "bush":
            out = self.circle(x + w * 0.33, y + h * 0.38, w * 0.28, fill=foliage, stroke=foliage_dark, stroke_width="1.6")
            out += self.circle(x + w * 0.63, y + h * 0.36, w * 0.3, fill=foliage, stroke=foliage_dark, stroke_width="1.6")
            out += self.circle(x + w * 0.48, y + h * 0.68, w * 0.28, fill="#b9cc8a", stroke=foliage_dark, stroke_width="1.6")
        elif kind == "rock":
            out = self.polygon([(x + 0.08, y + h * 0.82), (x + w * 0.2, y + h * 0.22), (x + w * 0.58, y + h * 0.08),
                                (x + w * 0.92, y + h * 0.45), (x + w * 0.82, y + h * 0.9)], fill=stone, stroke=ink, stroke_width="2.2")
            out += self.line(x + w * 0.25, y + h * 0.32, x + w * 0.55, y + h * 0.2, stroke=stone_light, stroke_width="2")
        elif kind == "cart":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=wood, stroke=ink, stroke_width="2.4")
            out += self.line(x + w * 0.08, y + h * 0.5, x + w * 0.92, y + h * 0.5, stroke=wood_dark, stroke_width="1.4")
            out += self.circle(x + w * 0.25, y + h * 0.92, w * 0.14, fill=metal, stroke=ink, stroke_width="1.2")
            out += self.circle(x + w * 0.75, y + h * 0.92, w * 0.14, fill=metal, stroke=ink, stroke_width="1.2")
        elif kind == "rowboat":
            out = self.polygon([(x + 0.1, cy), (x + w * 0.25, y + 0.1), (x + w * 0.75, y + 0.1),
                                (x + w * 0.9, cy), (x + w * 0.75, y + h - 0.1), (x + w * 0.25, y + h - 0.1)],
                               fill=wood, stroke=ink, stroke_width="2.4")
            out += self.line(x + w * 0.2, cy, x + w * 0.8, cy, stroke=wood_dark, stroke_width="1.4")
            for px in (0.3, 0.5, 0.7):
                out += self.line(x + w * px, y + 0.16, x + w * px, y + h - 0.16, stroke=wood_dark, stroke_width="0.9")
        elif kind == "mast":
            out = sh_circle(cx, cy, w * 0.28) + self.circle(cx, cy, w * 0.28, fill=wood, stroke=ink, stroke_width="2")
            out += self.line(cx, y - h * 0.2, cx, y + h * 0.9, stroke="#7a5a32", stroke_width="4")
            out += self.line(cx - w * 0.18, cy, cx + w * 0.18, cy, stroke=ink, stroke_width="1.2")
        elif kind == "bed":
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill="#f7f0df", stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.08, y + 0.08, w - 0.16, h * 0.28, fill="#ffffff", stroke=metal_dark, stroke_width="1")
            out += self.r(x + 0.08, y + h * 0.4, w - 0.16, h * 0.5, fill="#b7c9d6", stroke=metal_dark, stroke_width="1")
        elif kind == "sacks":
            for sx, sy, sr in ((0.3, 0.62, 0.24), (0.62, 0.46, 0.26), (0.72, 0.78, 0.22)):
                out += self.circle(x + w * sx, y + h * sy, w * sr, fill="#d8c39a", stroke="#8a7448", stroke_width="1.6")
                out += self.line(x + w * (sx - 0.06), y + h * (sy - 0.1), x + w * (sx + 0.06), y + h * (sy - 0.1), stroke="#8a7448", stroke_width="1")
        else:
            out = sh_rect(x, y, w, h) + self.r(x, y, w, h, fill=stone, stroke=ink, stroke_width="2.4")
        self.mark_legend("cover", "osłona", "cover")
        return out

    def hazard_battle(self, hazard: dict) -> str:
        """Illustrated, print-friendly hazard on whole 5-ft squares; at least 1x1."""
        kind = hazard.get("type", "pit")
        x, y = round(float(hazard["x"])), round(float(hazard["y"]))
        w = h = max(1.0, round(float(hazard.get("size", 1))))
        cx, cy = x + w / 2, y + h / 2
        ink = PRINT_INK
        if kind == "pit":
            out = self.r(x, y, w, h, fill="#6b5a46", stroke=ink, stroke_width="2.4")
            out += self.r(x + 0.12, y + 0.12, w - 0.24, h - 0.24, fill="#241c15", stroke=ink, stroke_width="1")
            for i in range(1, 4):
                out += self.line(x + 0.12, y + h * i / 4, x + w - 0.12, y + h * i / 4, stroke="#4a3a2c", stroke_width="1")
        elif kind == "fire":
            out = self.r(x, y, w, h, fill="#fbeed7", stroke="#9a4a22", stroke_width="2")
            out += self.polygon([(cx - 0.3, y + h * 0.82), (cx - 0.14, y + h * 0.34), (cx, y + h * 0.62), (cx + 0.12, y + h * 0.22), (cx + 0.3, y + h * 0.82)], fill="#e7a94e", stroke="#9a4a22", stroke_width="1.2")
            out += self.polygon([(cx - 0.12, y + h * 0.82), (cx, y + h * 0.46), (cx + 0.14, y + h * 0.82)], fill="#f5d27a", stroke="#9a4a22", stroke_width="0.8")
        elif kind == "spikes":
            out = self.r(x, y, w, h, fill="#e6e1d6", stroke=ink, stroke_width="2")
            for i in range(4):
                sx = x + 0.15 + i * (w - 0.3) / 3
                out += self.polygon([(sx - 0.07, y + h * 0.82), (sx, y + h * 0.18), (sx + 0.07, y + h * 0.82)], fill="#a8a49a", stroke=ink, stroke_width="1")
                out += self.line(sx, y + h * 0.2, sx + 0.04, y + h * 0.8, stroke="#f4f1e8", stroke_width="1")
        elif kind == "acid":
            out = self.r(x, y, w, h, fill="#dcefb0", stroke="#4f7a2a", stroke_width="2")
            for bx, by, br in ((0.3, 0.35, 0.07), (0.62, 0.55, 0.05), (0.45, 0.75, 0.04)):
                out += self.circle(x + w * bx, y + h * by, w * br, fill="#b8dc7a", stroke="#4f7a2a", stroke_width="0.8")
        elif kind == "grease":
            out = self.r(x, y, w, h, fill="#e8d9a8", stroke="#8a6a2a", stroke_width="2")
            out += self.line(x + 0.1, cy - 0.12, x + w * 0.6, cy + 0.1, stroke="#a88438", stroke_width="1.4", stroke_dasharray="4 2")
            out += self.line(x + w * 0.35, cy + 0.2, x + w - 0.1, cy - 0.08, stroke="#a88438", stroke_width="1.4", stroke_dasharray="4 2")
        elif kind == "ice":
            out = self.r(x, y, w, h, fill="#dff1f6", stroke="#4f7f90", stroke_width="2")
            out += self.line(x + 0.1, y + h * 0.3, x + w * 0.55, y + h * 0.7, stroke="#7fb0bf", stroke_width="1.2")
            out += self.line(x + w * 0.45, y + h * 0.18, x + w * 0.9, y + h * 0.5, stroke="#7fb0bf", stroke_width="1.2")
            out += self.line(x + w * 0.3, y + h * 0.8, x + w * 0.75, y + h * 0.62, stroke="#ffffff", stroke_width="1.4")
        elif kind == "trap":
            out = self.r(x, y, w, h, fill="none", stroke=HAZARD, stroke_width="2.4", stroke_dasharray="5 3")
            out += self.text(cx, cy + 0.15, "T", size=20, fill=HAZARD, weight="700")
        elif kind == "ritual":
            out = self.circle(cx, cy, w / 2, fill="#f5e8c8", stroke="#7b1f1f", stroke_width="2.4", stroke_dasharray="5 3")
            out += self.circle(cx, cy, w * 0.3, fill="none", stroke="#7b1f1f", stroke_width="1.4")
            for i in range(6):
                angle = math.radians(i * 60)
                out += self.circle(cx + math.cos(angle) * w * 0.39, cy + math.sin(angle) * w * 0.39, 0.055, fill="#7b1f1f", stroke="none")
        else:
            out = self.r(x, y, w, h, fill="#f4ddd4", stroke=HAZARD, stroke_width="2")
        self.mark_legend("hazard", "zagrożenie", "hazard")
        return out

    def light_marker(self, light: dict) -> str:
        x, y = float(light["x"]), float(light["y"])
        kind = light.get("type", "fire")
        color = {"fire": LIGHT, "torch": LIGHT, "moon": "#d9e4ef", "day": "#f4e6b8", "magic": "#8fb7a8"}.get(kind, LIGHT)
        return (
            self.circle(x + 0.5, y + 0.5, 0.16, fill=color, stroke=PRINT_INK, stroke_width="1.2")
            + self.circle(x + 0.5, y + 0.5, 0.06, fill=PRINT_INK, stroke="none")
        )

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
            # Marker digits should fill most of the circle, not float inside it.
            radius = float(label.get("radius", 0.38))
            if "size" in label:
                size = float(label["size"])
            else:
                digits = sum(ch.isdigit() for ch in value) or len(value)
                size = 44.0 if digits <= 1 else (34.0 if digits == 2 else 26.0)
            # Baseline offset ~0.36 em keeps the visual centre of the digits
            # in the visual centre of the marker.
            baseline = y + 0.5 + (0.36 * size) / UNIT
            return (
                self.circle(x + 0.5, y + 0.5, radius, fill="#fffaf0", stroke=RED, stroke_width="2.5")
                + self.text(x + 0.5, baseline, value, size=size, fill=RED, weight="700")
            )
        return self.text(x + 0.5, y + 0.5, value, size=float(label.get("size", 12)), fill=label.get("color", INK), weight=label.get("weight", "700"))

    def note(self, note: dict) -> str:
        x, y = float(note["x"]), float(note["y"])
        return self.text(x, y, str(note.get("text", "")), size=float(note.get("size", 10)), anchor=note.get("anchor", "start"), fill=note.get("color", "#5f4b38"), italic=True)

    def compass(self) -> str:
        pos = self.spec.get("compass", {})
        x = float(pos.get("x", self.W - 0.85))
        y = float(pos.get("y", 0.85))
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
        out += self.text(x + 0.5, y - 0.18, self.spec.get("scale_label", "5 ft"), size=10, fill="#2b1a12", weight="700")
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
            elif glyph == "cage":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#cbb995" fill-opacity="0.5" stroke="#4a3728" stroke-width="1.2"/>')
                for bx in (3, 6, 9):
                    out.append(f'<line x1="{gx + bx}" y1="{gy}" x2="{gx + bx}" y2="{gy + 12}" stroke="#4a3728" stroke-width="1"/>')
            elif glyph == "stairs":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#c9b48f" stroke="#5b4a33" stroke-width="1"/>')
                for step in range(1, 4):
                    out.append(f'<line x1="{gx + 2}" y1="{gy + step * 3}" x2="{gx + 10}" y2="{gy + step * 3}" stroke="#8a6f4d" stroke-width="1"/>')
            elif glyph == "bell":
                out.append(f'<circle cx="{gx + 6}" cy="{gy + 6}" r="5" fill="#c9a227" stroke="#5b4a33" stroke-width="1"/>')
            elif glyph == "winch":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#8a6f4d" stroke="#4a3728" stroke-width="1"/><circle cx="{gx + 6}" cy="{gy + 6}" r="3" fill="#b9a98c" stroke="#4a3728" stroke-width="1"/>')
            elif glyph == "valve":
                out.append(f'<circle cx="{gx + 6}" cy="{gy + 6}" r="6" fill="#8a6f4d" stroke="#4a3728" stroke-width="1"/><circle cx="{gx + 6}" cy="{gy + 6}" r="3" fill="none" stroke="#d9b877" stroke-width="1"/><path d="M{gx + 3} {gy + 3}l6 6M{gx + 9} {gy + 3}l-6 6" stroke="#4a3728" stroke-width="1"/>')
            elif glyph == "rowboat":
                out.append(f'<polygon points="{gx},{gy + 6} {gx + 3},{gy + 3} {gx + 9},{gy + 3} {gx + 12},{gy + 6} {gx + 9},{gy + 9} {gx + 3},{gy + 9}" fill="#a9773f" stroke="#5b3c1e" stroke-width="1"/>')
            elif glyph == "mast":
                out.append(f'<line x1="{gx + 6}" y1="{gy}" x2="{gx + 6}" y2="{gy + 12}" stroke="#5b3c1e" stroke-width="3"/><circle cx="{gx + 6}" cy="{gy + 6}" r="4" fill="#9a7b52" stroke="#4a3728" stroke-width="1"/>')
            elif glyph == "hatch":
                out.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" fill="#8a6f4d" stroke="#4a3728" stroke-width="1.5"/><circle cx="{gx + 6}" cy="{gy + 6}" r="3" fill="none" stroke="#d9b877" stroke-width="1.5"/>')
            elif glyph == "grate":
                out.append(f'<circle cx="{gx + 6}" cy="{gy + 6}" r="5.5" fill="none" stroke="#4a3728" stroke-width="1.5"/><path d="M{gx + 2} {gy + 3}h8M{gx + 2} {gy + 6}h8M{gx + 2} {gy + 9}h8M{gx + 3} {gy + 2}v8M{gx + 6} {gy + 2}v8M{gx + 9} {gy + 2}v8" stroke="#4a3728" stroke-width="0.8"/>')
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
