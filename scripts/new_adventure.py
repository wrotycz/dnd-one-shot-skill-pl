#!/usr/bin/env python3
"""Scaffold a new one-shot adventure folder from the skill template."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SKILL_ROOT.parents[2] if len(SKILL_ROOT.parents) > 2 else SKILL_ROOT


def slugify(value: str) -> str:
    value = value.lower()
    value = re.sub(
        r"[ąćęłńóśźż]",
        lambda m: {
            "ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n",
            "ó": "o", "ś": "s", "ź": "z", "ż": "z",
        }[m.group(0)],
        value,
    )
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "przygoda"


def main() -> int:
    parser = argparse.ArgumentParser(description="Utwórz szkielet nowego jednostrzału")
    parser.add_argument("--title", required=True, help="Tytuł przygody")
    parser.add_argument("--slug", help="Nazwa folderu (domyślnie z tytułu)")
    parser.add_argument("--out-root", default=str(PROJECT_ROOT / "adventures"),
                        help="Katalog na przygody (domyślnie ./adventures)")
    parser.add_argument("--force", action="store_true", help="Nadpisz istniejący folder")
    args = parser.parse_args()

    slug = args.slug or slugify(args.title)
    target = Path(args.out_root).resolve() / slug
    if target.exists() and not args.force:
        print(f"Folder już istnieje: {target}\nUżyj --force, aby nadpisać.", file=sys.stderr)
        return 2
    target.mkdir(parents=True, exist_ok=True)

    assets = target / "assets"
    fonts = assets / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SKILL_ROOT / "assets" / "booklet.css", assets / "booklet.css")
    for font in (SKILL_ROOT / "assets" / "fonts").glob("*.ttf"):
        shutil.copy2(font, fonts / font.name)
    for lic in (SKILL_ROOT / "assets" / "fonts").glob("OFL*.txt"):
        shutil.copy2(lic, fonts / lic.name)

    html = (SKILL_ROOT / "assets" / "templates" / "przygoda.html").read_text(encoding="utf-8")
    html = html.replace("{{TITLE}}", args.title)
    html = html.replace("{{DATE}}", date.today().strftime("%d.%m.%Y"))
    (target / "przygoda.html").write_text(html, encoding="utf-8")

    (target / "mapy").mkdir(exist_ok=True)
    (target / "karty").mkdir(exist_ok=True)
    (target / "materialy").mkdir(exist_ok=True)
    (target / "karty" / "pregens.json").write_text(
        json.dumps({"characters": []}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (target / "mapy.json").write_text(
        json.dumps(
            {"title": f"Mapy — {args.title}", "subtitle": "Pakiet map do przygody", "maps": []},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (target / "mapy-bitewne.json").write_text(
        json.dumps(
            {
                "title": f"Mapy bitewne — {args.title}",
                "subtitle": "Plansze do starć 1 cal = 1 kratka = 5 stóp.",
                "kind": "battle",
                "scale_note": "DRUKUJ W 100% — 1 kratka = 1 cal = 5 stóp",
                "maps": [],
                "briefing": [],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (target / "bookmarks.json").write_text(
        json.dumps(
            {
                "bookmarks": [
                    {"title": "Streszczenie", "search": "Streszczenie przygody", "level": 1},
                    {"title": "Obsada", "search": "Obsada", "level": 1},
                    {"title": "Część I", "search": "Część I", "level": 1},
                    {"title": "Część II", "search": "Część II", "level": 1},
                    {"title": "Część III", "search": "Część III", "level": 1},
                    {"title": "Przedmioty magiczne", "search": "Przedmioty magiczne", "level": 1},
                    {"title": "Potwory i NPC", "search": "Potwory i NPC", "level": 1},
                    {"title": "Tabele losowe", "search": "Tabele losowe", "level": 1},
                    {"title": "Postacie do wyboru", "search": "Postacie do wyboru", "level": 1},
                    {"title": "Ściąga DM", "search": "Ściąga DM", "level": 1},
                ]
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (target / "adventure.json").write_text(
        json.dumps(
            {
                "title": args.title,
                "subtitle": "",
                "html": "przygoda.html",
                "output": "przygoda.pdf",
                "map_manifest": "mapy.json",
                "map_output": "mapy.pdf",
                "battle_map_manifest": "mapy-bitewne.json",
                "battle_map_output": "mapy-bitewne.pdf",
                "pregens": "karty/pregens.json",
                "bookmarks": "bookmarks.json",
                "skip_maps": False,
                "skip_battle_maps": False,
                "skip_sheets": False,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    (target / "README.md").write_text(
        f"""# {args.title}

Jednostrzał do D&D 5e (2014).

## Budowa

Z katalogu projektu:

```powershell
.\\.claude\\skills\\dnd-one-shot\\scripts\\run.ps1 build_adventure.py "adventures\\{slug}"
```

albo bezpośrednio:

```powershell
& ".\\Vaeril\\build\\venv\\Scripts\\python.exe" ".claude\\skills\\dnd-one-shot\\scripts\\build_adventure.py" "adventures\\{slug}"
```

## Pliki

- `przygoda.html` — treść książki przygody (szablon z placeholdera `{{{{...}}}}`).
- `mapy.json` — manifest map taktycznych; SVG w `mapy/`.
- `mapy-bitewne.json` — manifest plansz bitewnych 1 cal = 1 kratka; SVG w `mapy/`, briefing DM w JSON.
- `karty/pregens.json` — dane postaci; wypełnione karty PDF trafią do `karty/`.
- `materialy/` — handouty, obrazy, dodatkowe pliki.
- `bookmarks.json` — zakładki PDF.

## Zasady

- Język: polski + angielskie terminy mechaniczne (AC, HP, CR, saving throw).
- Karty: oficjalny arkusz WotC 5e (2014), wypełniony, edytowalny; domyślnie bez portretów.
- Mapy taktyczne: 1 kratka = 5 stóp; wersja DM i dla graczy.
- Mapy bitewne: 1 cal = 1 kratka = 5 stóp; czyste strony graczy do druku + briefing DM.
""",
        encoding="utf-8",
    )
    (target / "mapy" / "README.txt").write_text(
        "Wrzuć tutaj pliki SVG (wersja DM i graczy) oraz opisz je w ../mapy.json.\n"
        "Plansze bitewne 1 cal = 1 kratka opisz w ../mapy-bitewne.json (kind: battle, maps, briefing).\n"
        "Możesz wygenerować mapę z JSON: scripts/make_map.py --spec plik.json --out plik.svg --mode dm\n"
        "Dla plansz bitewnych ustaw inches_per_square = 1.0, grid_style = battle i print = true.\n"
        "Przeszkody w trybie battle są snapowane do pełnych kratek (min. 1x1); beczka zajmuje całe pole 5x5 stóp.\n",
        encoding="utf-8",
    )

    print(f"Utworzono: {target}")
    print("Następny krok: wypełnij przygoda.html, mapy.json, mapy-bitewne.json i karty/pregens.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
