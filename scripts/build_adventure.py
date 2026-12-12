#!/usr/bin/env python3
"""Build a complete one-shot package: booklet PDF, map pack PDF, filled sheets."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent


def load_json(path: Path, default: dict | None = None) -> dict:
    if not path.is_file():
        return default or {}
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run(args: list[str]) -> None:
    print(">", " ".join(str(a) for a in args))
    subprocess.run([sys.executable] + [str(a) for a in args], check=True)


def collect_placeholders(html: str) -> list[str]:
    return sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", html)))


def main() -> int:
    parser = argparse.ArgumentParser(description="Zbuduj paczkę jednostrzału (PDF + mapy + karty)")
    parser.add_argument("adventure", help="Folder przygody (z adventure.json)")
    parser.add_argument("--skip-maps", action="store_true")
    parser.add_argument("--skip-battle-maps", action="store_true")
    parser.add_argument("--skip-sheets", action="store_true")
    parser.add_argument("--no-postprocess", action="store_true")
    parser.add_argument("--no-toc-update", action="store_true")
    parser.add_argument("--allow-placeholders", action="store_true")
    args = parser.parse_args()

    adventure = Path(args.adventure).resolve()
    config = load_json(adventure / "adventure.json")
    if not config:
        config = {
            "title": adventure.name,
            "html": "przygoda.html",
            "output": "przygoda.pdf",
            "map_manifest": "mapy.json",
            "map_output": "mapy.pdf",
            "pregens": "karty/pregens.json",
            "bookmarks": "bookmarks.json",
        }
    title = config.get("title", adventure.name)
    subtitle = config.get("subtitle", "")
    html_path = adventure / config.get("html", "przygoda.html")
    pdf_path = adventure / config.get("output", "przygoda.pdf")

    if not html_path.is_file():
        print(f"Brak pliku HTML: {html_path}", file=sys.stderr)
        return 2

    html = html_path.read_text(encoding="utf-8")
    placeholders = collect_placeholders(html)
    if placeholders and not args.allow_placeholders:
        print("Nieuzupełnione placeholdery w HTML:", file=sys.stderr)
        for item in placeholders:
            print(f"  - {{{{{item}}}}}", file=sys.stderr)
        print("Uzupełnij je albo użyj --allow-placeholders (niezalecane).", file=sys.stderr)
        return 3

    if not args.no_postprocess:
        try:
            import pymupdf  # noqa: F401
        except ImportError:
            print(
                "Brak PyMuPDF w używanym Pythonie. Uruchom przez scripts/run.ps1 "
                "albo scripts/setup_env.ps1.",
                file=sys.stderr,
            )
            return 4

    # 1. Booklet. If the TOC has placeholders, render once, fill page numbers, render again.
    has_toc_placeholders = 'class="toc-page"' in html
    if has_toc_placeholders and not args.no_toc_update:
        run([SCRIPTS / "build_pdf.py", "--html", html_path, "--out", pdf_path])
        run([SCRIPTS / "update_toc.py", "--pdf", pdf_path, "--html", html_path,
             "--start-page", "2"])
    run([SCRIPTS / "build_pdf.py", "--html", html_path, "--out", pdf_path])
    if not args.no_postprocess:
        bookmarks = adventure / config.get("bookmarks", "bookmarks.json")
        post_args = [
            SCRIPTS / "postprocess_pdf.py",
            "--pdf", pdf_path,
            "--title", title,
            "--subtitle", subtitle,
            "--skip-first",
            "--start-number", "2",
        ]
        if bookmarks.is_file():
            post_args += ["--bookmarks", bookmarks]
        run(post_args)

    # 2. Map pack
    map_manifest = adventure / config.get("map_manifest", "mapy.json")
    if not args.skip_maps and not config.get("skip_maps"):
        manifest = load_json(map_manifest, {"maps": []})
        maps = manifest.get("maps", [])
        if maps:
            map_output = adventure / config.get("map_output", "mapy.pdf")
            run([SCRIPTS / "build_map_pack.py", "--manifest", map_manifest,
                 "--out", adventure / "mapy.html", "--pdf", map_output])
        else:
            print("Pominięto pakiet map: brak wpisów w mapy.json.")

    # 2b. Battle map pack (1 inch per square, print-ready)
    battle_manifest = adventure / config.get("battle_map_manifest", "mapy-bitewne.json")
    battle_output = adventure / config.get("battle_map_output", "mapy-bitewne.pdf")
    if not args.skip_battle_maps and not config.get("skip_battle_maps") and battle_manifest.is_file():
        battle_config = load_json(battle_manifest, {"maps": []})
        if battle_config.get("maps"):
            run([SCRIPTS / "build_map_pack.py", "--manifest", battle_manifest,
                 "--out", adventure / "mapy-bitewne.html", "--pdf", battle_output])
        else:
            print("Pominięto mapy bitewne: brak wpisów w mapy-bitewne.json.")

    # 3. Character sheets
    pregens_path = adventure / config.get("pregens", "karty/pregens.json")
    if not args.skip_sheets and not config.get("skip_sheets"):
        pregens = load_json(pregens_path, {"characters": []})
        characters = pregens.get("characters", []) if isinstance(pregens, dict) else pregens
        if characters:
            sheet = config.get("sheet")
            sheet_args = [SCRIPTS / "fill_character_sheet.py",
                          "--data", pregens_path,
                          "--outdir", adventure / "karty"]
            if sheet:
                sheet_path = Path(sheet)
                if not sheet_path.is_absolute():
                    sheet_path = adventure / sheet_path
                sheet_args += ["--sheet", sheet_path]
            run(sheet_args)
        else:
            print("Pominięto karty postaci: brak postaci w pregens.json.")

    print("\nGOTOWE:")
    print(f"  książka: {pdf_path}")
    if (adventure / config.get("map_output", "mapy.pdf")).is_file():
        print(f"  mapy:    {adventure / config.get('map_output', 'mapy.pdf')}")
    if battle_output.is_file():
        print(f"  bitewne: {battle_output}")
    if (adventure / "karty").is_dir():
        sheets = sorted((adventure / "karty").glob("karta-*.pdf"))
        for sheet in sheets:
            print(f"  karta:   {sheet}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
