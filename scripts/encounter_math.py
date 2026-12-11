#!/usr/bin/env python3
"""D&D 5e (2014) encounter budget calculator.

Examples:
    python encounter_math.py --level 3 --party-size 4 --monster 0.25 4 --monster 1 1
    python encounter_math.py --level 5 --party-size 5 --monster 2 2 --monster 0.5 6
"""

from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction

# DMG p. 82 — XP thresholds per character.
THRESHOLDS = {
    1: (25, 50, 75, 100),
    2: (50, 100, 150, 200),
    3: (75, 150, 225, 400),
    4: (125, 250, 375, 500),
    5: (250, 500, 750, 1100),
    6: (300, 600, 900, 1400),
    7: (350, 750, 1100, 1700),
    8: (450, 900, 1400, 2100),
    9: (550, 1100, 1600, 2400),
    10: (600, 1200, 1900, 2800),
    11: (800, 1600, 2400, 3600),
    12: (1000, 2000, 3000, 4500),
    13: (1100, 2200, 3400, 5100),
    14: (1250, 2500, 3800, 5700),
    15: (1400, 2800, 4300, 6400),
    16: (1600, 3200, 4800, 7200),
    17: (2000, 3900, 5900, 8800),
    18: (2100, 4200, 6300, 9500),
    19: (2400, 4900, 7300, 10900),
    20: (2800, 5700, 8500, 12700),
}

# DMG p. 82 — adventuring day XP per character (adjusted XP).
DAILY = {
    1: 300, 2: 600, 3: 1200, 4: 1700, 5: 3500, 6: 4000, 7: 5000, 8: 6000,
    9: 7500, 10: 9000, 11: 10500, 12: 11500, 13: 13500, 14: 15000,
    15: 18000, 16: 20000, 17: 25000, 18: 27000, 19: 30000, 20: 40000,
}

# DMG p. 306 — monster XP by challenge rating.
CR_XP = {
    "0": 10, "1/8": 25, "1/4": 50, "1/2": 100, "1": 200, "2": 450, "3": 700,
    "4": 1100, "5": 1800, "6": 2300, "7": 2900, "8": 3900, "9": 5000,
    "10": 5900, "11": 7200, "12": 8400, "13": 10000, "14": 11500,
    "15": 13000, "16": 15000, "17": 18000, "18": 20000, "19": 22000,
    "20": 25000, "21": 33000, "22": 41000, "23": 50000, "24": 62000,
    "25": 75000, "26": 90000, "27": 105000, "28": 120000, "29": 135000,
    "30": 155000,
}

DIFFICULTY = ["łatwe", "średnie", "trudne", "śmiertelne"]


def normalize_cr(value: str) -> str:
    value = str(value).strip().replace(",", ".")
    if value in CR_XP:
        return value
    try:
        fraction = Fraction(value).limit_denominator(100)
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"Nieprawidłowy CR: {value!r}")
    key = f"{fraction.numerator}/{fraction.denominator}"
    if key in CR_XP:
        return key
    if fraction.denominator == 1 and str(fraction.numerator) in CR_XP:
        return str(fraction.numerator)
    raise ValueError(f"Nie ma CR {value!r} w tabeli XP (0–30, ułamki 1/8, 1/4, 1/2).")


def multiplier(count: int, party_size: int) -> float:
    if count <= 1:
        value = 1.0
    elif count == 2:
        value = 1.5
    elif count <= 6:
        value = 2.0
    elif count <= 10:
        value = 2.5
    elif count <= 14:
        value = 3.0
    else:
        value = 4.0
    # DMG: party smaller than 3 uses the next higher multiplier; larger than 5 the next lower.
    steps = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0]
    if party_size < 3:
        value = steps[min(len(steps) - 1, steps.index(value) + 1)]
    elif party_size > 5:
        value = steps[max(0, steps.index(value) - 1)]
    return value


def difficulty(adjusted: int, party_thresholds: tuple[int, int, int, int]) -> str:
    easy, medium, hard, deadly = party_thresholds
    if adjusted >= deadly:
        return "śmiertelne"
    if adjusted >= hard:
        return "trudne"
    if adjusted >= medium:
        return "średnie"
    if adjusted >= easy:
        return "łatwe"
    return "znikome"


def calculate(level: int, party_size: int, monsters: list[tuple[str, int]]) -> dict:
    if level not in THRESHOLDS:
        raise ValueError("Poziom musi być w zakresie 1–20.")
    per_char = THRESHOLDS[level]
    party_thresholds = tuple(value * party_size for value in per_char)
    raw = 0
    count = 0
    lines = []
    for cr, number in monsters:
        cr_key = normalize_cr(cr)
        xp_each = CR_XP[cr_key]
        raw += xp_each * number
        count += number
        lines.append({"cr": cr_key, "count": number, "xp_each": xp_each, "xp": xp_each * number})
    mult = multiplier(count, party_size)
    adjusted = int(raw * mult)
    return {
        "level": level,
        "party_size": party_size,
        "per_character_thresholds": dict(zip(DIFFICULTY, per_char)),
        "party_thresholds": dict(zip(DIFFICULTY, party_thresholds)),
        "monsters": lines,
        "monster_count": count,
        "raw_xp": raw,
        "multiplier": mult,
        "adjusted_xp": adjusted,
        "difficulty": difficulty(adjusted, party_thresholds),
        "daily_budget_party": DAILY[level] * party_size,
        "adjusted_share_of_daily": round(adjusted / (DAILY[level] * party_size) * 100, 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Kalkulator budżetu spotkania D&D 5e (2014)")
    parser.add_argument("--level", type=int, required=True, help="Poziom postaci (1–20)")
    parser.add_argument("--party-size", type=int, default=4, help="Liczba graczy (domyślnie 4)")
    parser.add_argument("--monster", nargs=2, action="append", metavar=("CR", "COUNT"),
                        help="Np. --monster 0.25 4 --monster 1 1")
    parser.add_argument("--json", action="store_true", help="Wypisz JSON zamiast tekstu")
    args = parser.parse_args()

    monsters = [(cr, int(count)) for cr, count in (args.monster or [])]
    try:
        result = calculate(args.level, args.party_size, monsters)
    except ValueError as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"Drużyna: {args.party_size} × poziom {args.level}")
    print("Progi na postać: " + ", ".join(f"{k} {v}" for k, v in result["per_character_thresholds"].items()))
    print("Progi drużyny:   " + ", ".join(f"{k} {v}" for k, v in result["party_thresholds"].items()))
    print()
    if result["monsters"]:
        for item in result["monsters"]:
            print(f"  CR {item['cr']} × {item['count']} = {item['xp']} XP")
        print(f"Suma bazowa: {result['raw_xp']} XP")
        print(f"Mnożnik ({result['monster_count']} potworów, {args.party_size} graczy): ×{result['multiplier']}")
        print(f"Skorygowane XP: {result['adjusted_xp']}")
        print(f"Trudność: {result['difficulty'].upper()}")
    else:
        print("Nie podano potworów — wpisz --monster CR LICZBA.")
    print()
    print(f"Budżet dnia (drużyna): {result['daily_budget_party']} XP")
    print(f"To spotkanie zużywa ok. {result['adjusted_share_of_daily']}% budżetu dnia.")
    print("Uwaga: skorygowane XP służy do trudności, nie do nagród XP.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
