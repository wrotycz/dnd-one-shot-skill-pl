#!/usr/bin/env python3
"""Validate an adventure folder before/after build."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def load(path: Path, default=None):
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Sprawdź kompletność przygody")
    parser.add_argument("adventure")
    args = parser.parse_args()

    root = Path(args.adventure).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    config = load(root / "adventure.json", {})
    html_path = root / config.get("html", "przygoda.html")
    if not html_path.is_file():
        errors.append(f"Brak HTML: {html_path}")
        html = ""
    else:
        html = html_path.read_text(encoding="utf-8-sig")
        placeholders = sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", html)))
        if placeholders:
            errors.append("Nieuzupełnione placeholdery: " + ", ".join(placeholders[:20]))

    required_classes = [
        ("cover", "okładka"),
        ("read-aloud", "ramka czytania na głos"),
        ("statblock", "statblock"),
        ("map-figure", "mapa w książce"),
        ("treasure", "skarb"),
        ("scaling", "skalowanie"),
        ("table", "tabela"),
    ]
    for css_class, label in required_classes:
        if f'class="{css_class}' not in html and f"class='{css_class}" not in html:
            warnings.append(f"Brak elementu: {label} (.{css_class})")

    maps = load(root / config.get("map_manifest", "mapy.json"), {"maps": []})
    if not maps.get("maps"):
        warnings.append("Brak map w mapy.json")
    for index, item in enumerate(maps.get("maps", []), start=1):
        for key in ("dm", "player"):
            if not item.get(key):
                errors.append(f"Mapa {index}: brak klucza {key}")
                continue
            path = root / item[key]
            if not path.is_file():
                errors.append(f"Mapa {index}: brak pliku {path}")

    pregens_path = root / config.get("pregens", "karty/pregens.json")
    pregens = load(pregens_path, {"characters": []})
    characters = pregens.get("characters", []) if isinstance(pregens, dict) else pregens
    if len(characters) < 3:
        warnings.append(f"Mało pregenów: {len(characters)} (zalecane 5)")
    required_keys = {"name", "class_level", "level", "abilities", "ac", "hp", "attacks"}
    for index, character in enumerate(characters, start=1):
        missing = required_keys - set(character)
        if missing:
            errors.append(f"Pregen {index} ({character.get('name', '?')}): brak {', '.join(sorted(missing))}")

    for pdf in [root / config.get("output", "przygoda.pdf"),
                root / config.get("map_output", "mapy.pdf")]:
        if not pdf.is_file():
            warnings.append(f"Brak PDF (jeszcze nie zbudowano?): {pdf}")

    print(f"Przygoda: {root.name}")
    print(f"HTML: {html_path.name} · mapy: {len(maps.get('maps', []))} · pregeny: {len(characters)}")
    for item in warnings:
        print(f"UWAGA: {item}")
    for item in errors:
        print(f"BŁĄD: {item}")
    if errors:
        return 1
    print("OK: brak błędów krytycznych.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
