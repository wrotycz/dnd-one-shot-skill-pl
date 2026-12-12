#!/usr/bin/env python3
"""Fill the official WotC 2014 fillable character sheet from a JSON file.

The sheet stays a fillable AcroForm: values are put into the existing fields,
so the player can still edit every number and description.

Usage:
    python fill_character_sheet.py --data karty/kael.json --out karty/kael.pdf
    python fill_character_sheet.py --data karty/pregens.json --outdir karty
    python fill_character_sheet.py --data ... --portrait portret.jpg
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

try:
    import pymupdf
except ImportError:  # older PyMuPDF
    import fitz as pymupdf  # type: ignore

SKILL_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = SKILL_ROOT.parents[2] if len(SKILL_ROOT.parents) > 2 else SKILL_ROOT
DEFAULT_SHEET_CANDIDATES = [
    Path(os.environ["DND_SHEET"]) if os.environ.get("DND_SHEET") else None,
    PROJECT_ROOT / "Vaeril" / "downloads" / "official-sheet" / "5e_sheet_wizards.pdf",
    SKILL_ROOT / "assets" / "official-sheet" / "5e_sheet_wizards.pdf",
]
DEFAULT_SHEET_CANDIDATES = [path for path in DEFAULT_SHEET_CANDIDATES if path is not None]

ABILITIES = [
    ("str", "STR", "STRmod"),
    ("dex", "DEX", "DEXmod "),
    ("con", "CON", "CONmod"),
    ("int", "INT", "INTmod"),
    ("wis", "WIS", "WISmod"),
    ("cha", "CHA", "CHamod"),
]

SAVES = [
    ("str", "ST Strength", "Check Box 11"),
    ("dex", "ST Dexterity", "Check Box 18"),
    ("con", "ST Constitution", "Check Box 19"),
    ("int", "ST Intelligence", "Check Box 20"),
    ("wis", "ST Wisdom", "Check Box 21"),
    ("cha", "ST Charisma", "Check Box 22"),
]

SKILLS = [
    ("acrobatics", "Acrobatics", "dex", "Check Box 23"),
    ("animal_handling", "Animal", "wis", "Check Box 24"),
    ("arcana", "Arcana", "int", "Check Box 25"),
    ("athletics", "Athletics", "str", "Check Box 26"),
    ("deception", "Deception ", "cha", "Check Box 27"),
    ("history", "History ", "int", "Check Box 28"),
    ("insight", "Insight", "wis", "Check Box 29"),
    ("intimidation", "Intimidation", "cha", "Check Box 30"),
    ("investigation", "Investigation ", "int", "Check Box 31"),
    ("medicine", "Medicine", "wis", "Check Box 32"),
    ("nature", "Nature", "int", "Check Box 33"),
    ("perception", "Perception ", "wis", "Check Box 34"),
    ("performance", "Performance", "cha", "Check Box 35"),
    ("persuasion", "Persuasion", "cha", "Check Box 36"),
    ("religion", "Religion", "int", "Check Box 37"),
    ("sleight_of_hand", "SleightofHand", "dex", "Check Box 38"),
    ("stealth", "Stealth ", "dex", "Check Box 39"),
    ("survival", "Survival", "wis", "Check Box 40"),
]

# Page 3 spell fields are grouped by the printed level blocks.
SPELL_GROUPS = {
    0: (0, 155, 305),
    1: (0, 345, 535),
    2: (0, 565, 765),
    3: (1, 155, 365),
    4: (1, 385, 600),
    5: (1, 615, 765),
    6: (2, 155, 315),
    7: (2, 325, 490),
    8: (2, 495, 625),
    9: (2, 635, 765),
}

SLOT_FIELDS = {1: 19, 2: 20, 3: 21, 4: 22, 5: 23, 6: 24, 7: 25, 8: 26, 9: 27}

XP_BY_LEVEL = {
    1: "0", 2: "300", 3: "900", 4: "2,700", 5: "6,500", 6: "14,000",
    7: "23,000", 8: "34,000", 9: "48,000", 10: "64,000", 11: "85,000",
    12: "100,000", 13: "120,000", 14: "140,000", 15: "165,000", 16: "195,000",
    17: "225,000", 18: "265,000", 19: "305,000", 20: "355,000",
}


def key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return [str(item).strip() for item in value if str(item).strip()]


def modifier(score: int) -> int:
    return math.floor((score - 10) / 2)


def fmt(value: int) -> str:
    return f"{value:+d}"


def proficiency_bonus(level: int) -> int:
    return 2 + max(0, (level - 1) // 4)


def ability_scores(data: dict[str, Any]) -> dict[str, int]:
    raw = data.get("abilities", {})
    normalized = {key(k): int(v) for k, v in raw.items()}
    aliases = {
        "strength": "str", "dexterity": "dex", "constitution": "con",
        "intelligence": "int", "wisdom": "wis", "charisma": "cha",
    }
    for full, short in aliases.items():
        if full in normalized:
            normalized[short] = normalized[full]
    for _, short, _ in ABILITIES:
        normalized.setdefault(short.lower(), 10)
    return normalized


def normalized_skill_set(data: dict[str, Any], field: str) -> set[str]:
    aliases = {
        "animal": "animal_handling", "sleightofhand": "sleight_of_hand",
        "sleight of hand": "sleight_of_hand", "sleight_of_hand": "sleight_of_hand",
        "animalhandling": "animal_handling", "animal_handling": "animal_handling",
    }
    result = set()
    for item in as_list(data.get(field)):
        k = key(item)
        result.add(aliases.get(k, k))
    return result


def autosize(text: str, rect: "pymupdf.Rect", base: float, minimum: float = 5.5) -> float:
    if not text:
        return base
    lines = text.split("\n")
    longest = max((len(line) for line in lines), default=1)
    # Rough estimate: average glyph width ~0.48 * font size; line height ~1.18.
    by_width = (rect.width - 3.0) / max(1.0, longest * 0.48)
    by_height = (rect.height - 2.0) / max(1.0, len(lines) * 1.18)
    return max(minimum, min(base, by_width, by_height))


def set_field(widget: "pymupdf.Widget", value: Any, sizes: dict[str, float], base: float = 8.0) -> None:
    if value is None:
        return
    text = str(value)
    if text == "":
        return
    size = sizes.get(widget.field_name, autosize(text, widget.rect, base))
    widget.field_value = text
    try:
        widget.text_fontsize = size
    except Exception:
        pass
    widget.update()


def set_checkbox(widget: "pymupdf.Widget", checked: bool) -> None:
    if checked:
        widget.field_value = "Yes"
        widget.update()


def fill_page_one(page: "pymupdf.Page", data: dict[str, Any], level: int, pb: int) -> dict[str, Any]:
    abilities = ability_scores(data)
    mods = {short: modifier(abilities[short.lower()]) for _, short, _ in ABILITIES}
    saves = {key(x) for x in as_list(data.get("saves"))}
    skills = normalized_skill_set(data, "skills")
    expertise = normalized_skill_set(data, "expertise")

    # page-1 text fields and sensible defaults
    name = data.get("name", "")
    class_level = data.get("class_level", data.get("class", ""))
    races = data.get("race", "")
    background = data.get("background", "")
    alignment = data.get("alignment", "")
    hp = data.get("hp", data.get("hp_max", ""))

    derived = {
        "CharacterName": name,
        "ClassLevel": class_level,
        "Background": background,
        "PlayerName": data.get("player_name", ""),
        "Race ": races,
        "Alignment": alignment,
        "XP": data.get("xp", XP_BY_LEVEL.get(level, "")),
        "Inspiration": data.get("inspiration", ""),
        "ProfBonus": data.get("prof_bonus", fmt(pb)),
        "AC": data.get("ac", ""),
        "Initiative": data.get("initiative", fmt(mods["DEX"])),
        "Speed": data.get("speed", "30 ft"),
        "HPMax": hp,
        "HPCurrent": data.get("hp_current", hp),
        "HPTemp": data.get("hp_temp", ""),
        "HDTotal": data.get("hd_total", str(level)),
        "HD": data.get("hit_dice", f"{level}d{data.get('hit_die', 8)}"),
        "Passive": data.get("passive_perception", ""),
        "CP": data.get("coins", {}).get("cp", data.get("cp", "")),
        "SP": data.get("coins", {}).get("sp", data.get("sp", "")),
        "EP": data.get("coins", {}).get("ep", data.get("ep", "")),
        "GP": data.get("coins", {}).get("gp", data.get("gp", "")),
        "PP": data.get("coins", {}).get("pp", data.get("pp", "")),
        "PersonalityTraits ": data.get("personality_traits", data.get("personality", "")),
        "Ideals": data.get("ideals", ""),
        "Bonds": data.get("bonds", ""),
        "Flaws": data.get("flaws", ""),
        "ProficienciesLang": data.get("proficiencies", ""),
        "Equipment": data.get("equipment", ""),
        "Features and Traits": data.get("features", ""),
    }

    for _, short, field in ABILITIES:
        derived[short] = str(abilities[short.lower()])
        derived[field] = data.get("mods", {}).get(short.lower(), fmt(mods[short]))

    for ability_key, field, _ in SAVES:
        bonus = mods[ability_key.upper()] + (pb if ability_key in saves else 0)
        derived[field] = fmt(bonus)

    perception_bonus = None
    for skill_key, field, ability_short, _ in SKILLS:
        ability_mod = mods[ability_short.upper()]
        bonus = ability_mod
        if skill_key in expertise:
            bonus += pb * 2
        elif skill_key in skills:
            bonus += pb
        derived[field] = fmt(bonus)
        if skill_key == "perception":
            perception_bonus = bonus
    if perceived := data.get("passive_perception"):
        derived["Passive"] = perceived
    elif perception_bonus is not None:
        derived["Passive"] = str(10 + perception_bonus)

    # attacks
    attacks = data.get("attacks", [])
    attack_field_suffixes = [
        ("Wpn Name", "Wpn1 AtkBonus", "Wpn1 Damage"),
        ("Wpn Name 2", "Wpn2 AtkBonus ", "Wpn2 Damage "),
        ("Wpn Name 3", "Wpn3 AtkBonus  ", "Wpn3 Damage "),
    ]
    for index, (name_field, bonus_field, damage_field) in enumerate(attack_field_suffixes):
        attack = attacks[index] if index < len(attacks) else {}
        derived[name_field] = attack.get("name", "")
        derived[bonus_field] = attack.get("bonus", "")
        derived[damage_field] = attack.get("damage", "")

    # build a readable attack/spellcasting text block
    attack_lines = []
    for attack in attacks:
        line = f"{attack.get('name', 'Atak')}: {attack.get('bonus', '')} to hit; {attack.get('damage', '')}"
        if attack.get("notes"):
            line += f" ({attack['notes']})"
        attack_lines.append(line)
    spellcasting = data.get("spellcasting")
    if spellcasting:
        attack_lines.append(
            f"Spellcasting: {spellcasting.get('class', '')}; save DC {spellcasting.get('save_dc', '')}; "
            f"spell attack {spellcasting.get('attack_bonus', '')}."
        )
    derived["AttacksSpellcasting"] = data.get("attacks_spellcasting", "\n".join(attack_lines))

    sizes = {
        "CharacterName": 14, "ClassLevel": 8.6, "Background": 8.6, "Race ": 8.6,
        "Alignment": 8.6, "XP": 8.6, "PlayerName": 8.6, "STR": 15, "DEX": 15,
        "CON": 15, "INT": 15, "WIS": 15, "CHA": 15, "STRmod": 9, "DEXmod ": 9,
        "CONmod": 9, "INTmod": 9, "WISmod": 9, "CHamod": 9, "ProfBonus": 11,
        "AC": 13, "Initiative": 11, "Speed": 10, "HPMax": 14, "HPCurrent": 14,
        "HDTotal": 9, "HD": 9, "Passive": 11, "CP": 10, "SP": 10, "EP": 10,
        "GP": 10, "PP": 10, "Wpn Name": 7.2, "Wpn1 AtkBonus": 7.0,
        "Wpn1 Damage": 7.0, "Wpn Name 2": 7.2, "Wpn2 AtkBonus ": 7.0,
        "Wpn2 Damage ": 7.0, "Wpn Name 3": 7.2, "Wpn3 AtkBonus  ": 7.0,
        "Wpn3 Damage ": 7.0, "AttacksSpellcasting": 7.8,
        "PersonalityTraits ": 7.4, "Ideals": 7.4, "Bonds": 7.4, "Flaws": 7.4,
        "ProficienciesLang": 7.6, "Equipment": 7.4, "Features and Traits": 7.4,
    }
    for _, field, _ in SAVES:
        sizes[field] = 7.2
    for _, field, _, _ in SKILLS:
        sizes[field] = 7.2
    sizes.update(data.get("font_sizes", {}))

    checks = {checkbox for ability_key, _, checkbox in SAVES if ability_key in saves}
    checks |= {field for skill_key, _, _, field in SKILLS if skill_key in skills}

    filled = 0
    for widget in page.widgets():
        field = widget.field_name
        if field in derived:
            set_field(widget, derived[field], sizes, base=8)
            filled += 1
        elif field in checks:
            set_checkbox(widget, True)
            filled += 1
    return {"filled": filled, "derived": derived, "checks": checks, "mods": mods}


def fill_page_two(page: "pymupdf.Page", data: dict[str, Any]) -> int:
    values = {
        "CharacterName 2": data.get("name", ""),
        "Age": data.get("age", ""),
        "Height": data.get("height", ""),
        "Weight": data.get("weight", ""),
        "Eyes": data.get("eyes", ""),
        "Skin": data.get("skin", ""),
        "Hair": data.get("hair", ""),
        "FactionName": data.get("faction", ""),
        "Allies": data.get("allies", ""),
        "Backstory": data.get("backstory", ""),
        "Feat+Traits": data.get("feat_traits", data.get("features", "")),
        "Treasure": data.get("treasure", ""),
    }
    sizes = {
        "CharacterName 2": 14, "Age": 8.8, "Height": 8.8, "Weight": 8.8,
        "Eyes": 8.8, "Skin": 8.8, "Hair": 8.8, "FactionName": 8.2,
        "Allies": 7.8, "Backstory": 7.8, "Feat+Traits": 6.4, "Treasure": 7.4,
    }
    sizes.update(data.get("font_sizes_page2", {}))
    filled = 0
    for widget in page.widgets():
        field = widget.field_name
        if field in values:
            set_field(widget, values[field], sizes, base=8)
            filled += 1
    return filled


def spell_entries(spellcasting: dict[str, Any]) -> dict[int, list[str]]:
    entries: dict[int, list[str]] = {level: [] for level in range(10)}
    cantrips = spellcasting.get("cantrips", [])
    entries[0] = [str(x) for x in cantrips]
    spells = spellcasting.get("spells", {})
    for level_key, values in spells.items():
        try:
            level = int(level_key)
        except (TypeError, ValueError):
            continue
        if 0 <= level <= 9:
            entries[level] = [str(x) for x in values]
    return entries


def fill_spell_page(page: "pymupdf.Page", data: dict[str, Any]) -> tuple[int, list[str]]:
    spellcasting = data.get("spellcasting") or {}
    values = {
        "Spellcasting Class 2": spellcasting.get("class", ""),
        "SpellcastingAbility 2": spellcasting.get("ability", ""),
        "SpellSaveDC  2": str(spellcasting.get("save_dc", "")),
        "SpellAtkBonus 2": str(spellcasting.get("attack_bonus", "")),
    }
    entries = spell_entries(spellcasting)
    slots = {int(k): int(v) for k, v in spellcasting.get("slots", {}).items() if str(v).strip() != ""}

    widgets = list(page.widgets())
    spell_widgets = [
        w for w in widgets
        if w.field_type_string == "Text" and re.match(r"^Spells \d+$", w.field_name or "")
    ]

    warnings: list[str] = []
    filled = 0
    for level, (column, y0, y1) in SPELL_GROUPS.items():
        candidates = [
            w for w in spell_widgets
            if (w.rect.x0 < 220 and column == 0)
            or (220 <= w.rect.x0 < 400 and column == 1)
            or (w.rect.x0 >= 400 and column == 2)
        ]
        candidates = [w for w in candidates if y0 <= w.rect.y0 <= y1]
        candidates.sort(key=lambda w: (w.rect.y0, w.rect.x0))
        for text, widget in zip(entries[level], candidates):
            size = autosize(text, widget.rect, base=7.4, minimum=5.2)
            widget.field_value = text
            try:
                widget.text_fontsize = size
            except Exception:
                pass
            widget.update()
            filled += 1
        if len(entries[level]) > len(candidates):
            warnings.append(
                f"Poziom {level}: {len(entries[level])} zaklęć, tylko {len(candidates)} pól na karcie."
            )

    for level, number in SLOT_FIELDS.items():
        if slots.get(level, 0) <= 0:
            continue
        for widget in widgets:
            if widget.field_name in (f"SlotsTotal {number}", f"SlotsRemaining {number}"):
                widget.field_value = str(slots[level])
                widget.text_fontsize = 10
                widget.update()
                filled += 1

    for widget in widgets:
        if widget.field_name in values and values[widget.field_name]:
            set_field(widget, values[widget.field_name], {}, base=9)
            filled += 1
    return filled, warnings


def insert_portrait(page: "pymupdf.Page", path: Path) -> None:
    rect = pymupdf.Rect(36.48, 130.5, 199.17, 348.6)
    image = pymupdf.open(path)
    width, height = image.width, image.height
    scale = min(rect.width / width, rect.height / height)
    draw_w, draw_h = width * scale, height * scale
    x0 = rect.x0 + (rect.width - draw_w) / 2
    y0 = rect.y0 + (rect.height - draw_h) / 2
    page.insert_image(pymupdf.Rect(x0, y0, x0 + draw_w, y0 + draw_h), filename=str(path))
    image.close()


def resolve_sheet(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit)
        if path.is_file():
            return path
        raise FileNotFoundError(f"Nie znaleziono arkusza: {path}")
    for candidate in DEFAULT_SHEET_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "Nie znaleziono oficjalnego arkusza 5e. Wskaż go przez --sheet. "
        "Możesz też pobrać darmowy arkusz z oficjalnej strony D&D i zapisać jako "
        "assets/official-sheet/5e_sheet_wizards.pdf."
    )


def level_from(data: dict[str, Any]) -> int:
    if data.get("level"):
        return int(data["level"])
    match = re.search(r"(\d+)", str(data.get("class_level", "")))
    return int(match.group(1)) if match else 1


def fill_character(data: dict[str, Any], sheet: Path, out: Path, portrait: Path | None) -> dict[str, Any]:
    doc = pymupdf.open(sheet)
    level = level_from(data)
    pb = int(data.get("proficiency_bonus", proficiency_bonus(level)))
    summary = fill_page_one(doc[0], data, level, pb)
    page_two = fill_page_two(doc[1], data)
    warnings: list[str] = []

    has_spellcasting = bool(data.get("spellcasting"))
    keep_spell_page = data.get("keep_spell_page", has_spellcasting)
    if keep_spell_page and doc.page_count > 2:
        spell_filled, spell_warnings = fill_spell_page(doc[2], data)
        summary["spell_fields"] = spell_filled
        warnings.extend(spell_warnings)
    elif doc.page_count > 2:
        doc.delete_page(2)

    if portrait:
        insert_portrait(doc[1], portrait)

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out, garbage=4, deflate=True)
    pages = doc.page_count
    doc.close()
    return {
        "name": data.get("name", out.stem),
        "out": str(out),
        "pages": pages,
        "fields_page1": summary["filled"],
        "fields_page2": page_two,
        "spell_page": keep_spell_page,
        "warnings": warnings,
    }


def load_characters(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "characters" in data:
        return data["characters"]
    return [data]


def slugify(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[ąćęłńóśźż]", lambda m: {
        "ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n", "ó": "o", "ś": "s", "ź": "z", "ż": "z",
    }[m.group(0)], value)
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "postac"


def main() -> int:
    parser = argparse.ArgumentParser(description="Wypełnij oficjalną kartę postaci 5e (2014)")
    parser.add_argument("--data", required=True, help="JSON z jedną postacią lub listą postaci")
    parser.add_argument("--out", help="Wyjściowy PDF (dla jednej postaci)")
    parser.add_argument("--outdir", help="Katalog wyjściowy (dla listy postaci)")
    parser.add_argument("--sheet", help="Ścieżka do oficjalnego arkusza WotC")
    parser.add_argument("--portrait", help="Opcjonalny portret (JPG/PNG) dla jednej postaci")
    args = parser.parse_args()

    data_path = Path(args.data)
    characters = load_characters(data_path)
    sheet = resolve_sheet(args.sheet)

    if len(characters) > 1 or args.outdir:
        if args.out and not args.outdir:
            parser.error("Dla listy postaci użyj --outdir, nie --out.")
        outdir = Path(args.outdir) if args.outdir else data_path.parent
        results = []
        for character in characters:
            filename = f"karta-{slugify(character.get('id') or character.get('name', 'postac'))}.pdf"
            portrait = character.get("portrait")
            portrait_path = Path(portrait) if portrait else None
            if portrait_path and not portrait_path.is_absolute():
                portrait_path = data_path.parent / portrait_path
            results.append(fill_character(character, sheet, outdir / filename, portrait_path))
    else:
        if not args.out:
            parser.error("Podaj --out dla jednej postaci albo --outdir dla listy.")
        portrait_path = Path(args.portrait) if args.portrait else None
        results = [fill_character(characters[0], sheet, Path(args.out), portrait_path)]

    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
