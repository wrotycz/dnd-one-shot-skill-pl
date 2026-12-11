# 06 — Postacie do wyboru (pregens)

## Domyślna paczka

- **5 postaci na poziom 3** — drużyna wybiera 3–5.
- **Role:** obrońca / pierwsza linia, zwiadowca / skrytobójca, kontrola / obrażenia obszarowe, wsparcie / leczenie, twarz / wsparcie.
- **Zasady:** PHB; dodatki tylko jeśli użytkownik pozwolił. Nie mieszaj 2024 i 2014.
- **Karty:** oficjalny arkusz WotC 5e (2014), wypełniony, ale edytowalny.
- **Portrety:** domyślnie brak. Pole „CHARACTER IMAGE” zostaje puste, chyba że użytkownik poprosi.
- **Język:** opisy po polsku, terminy mechaniczne po angielsku.

## Role i kompozycja

| Rola | Klasy | Co wnosi | Osobisty haczyk |
|---|---|---|---|
| Obrońca | Fighter, Paladin, Barbarian | trzyma linię, chroni casterów | dług, przysięga, stara drużyna |
| Zwiadowca | Rogue, Monk, Ranger | stealth, zamki, pułapki, mobilność | kradzież, dług, rodzina |
| Kontrola | Wizard, Sorcerer, Warlock, Druid | AoE, kontrola pola, linia widzenia | mentor, patron, zakazana wiedza |
| Wsparcie | Cleric, Bard, Druid | leczenie, buffy,Turn Undead | świątynia, rodzina, poczucie winy |
| Twarz | Bard, Paladin, Warlock | negocjacje, inspiracja, intrygi | patron, dług, ambicja |

Dla 3 graczy: obrońca + zwiadowca + wsparcie (najbezpieczniejszy rdzeń).
Dla 4: obrońca + zwiadowca + kontrola + wsparcie.
Dla 5: wszyscy.

Każda postać powinna mieć:

- **jedną wyraźną przewagę** (np. Sneak Attack, Action Surge, Turn Undead),
- **jedną słabość** (np. niska WIS, brak ciemności, brak leczenia),
- **jeden osobisty haczyk** powiązany z przygodą,
- **jedną scenę, w której może błysnąć** (nie tylko walka).

## Budowa mechaniczna

### Poziom 3

- Proficiency bonus +2.
- Point buy 27 lub standard array (15, 14, 13, 12, 10, 8).
- HP: maksimum na 1. poziomie, średnia na kolejnych (albo średnia + 1, jeśli chcesz hojniej).
- AC: z ekwipunku; nie dawaj magicznej zbroi na start.
- Ekwipunek: klasowy + tło; 1 przedmiot uncommon maksymalnie, jeśli fabuła go wymaga.
- Feat: tylko jeśli postać ma poziom 4+ albo wariant człowieka; nie dokładaj featów „bo fajne”.
- Zaklęcia: tylko z listy klasy; zapisz DC i bonus ataku.
- Nie dawaj latania na poziomie 3, chyba że cała przygoda jest o lataniu.
- Nie dawaj summonów, które zalewają stół; maks. 2 przywołane istoty.

### Poziom 1

- HP niższe; unikaj bossów z multiattack.
- Ogranicz liczbę walk do 2; finał może być społeczny.
- Pregensy powinny mieć proste wybory (mniej opcji zaklęć).

### Poziom 5

- Extra Attack, 3. poziom zaklęć, Feat/ASI.
- Boss musi mieć więcej HP i legendary actions; inaczej drużyna go zdejmie w 1 rundzie.
- Uważaj na Fireball i Spirit Guardians — mogą zdominować finał.

## JSON pregena

Plik `karty/pregens.json`:

```json
{
  "characters": [
    {
      "id": "kael-dorn",
      "name": "Kael Dorn",
      "class_level": "Fighter 3 (Battle Master)",
      "level": 3,
      "race": "Human",
      "background": "Soldier",
      "alignment": "Lawful Good",
      "xp": "900",
      "abilities": {"str": 16, "dex": 14, "con": 16, "int": 10, "wis": 12, "cha": 9},
      "saves": ["str", "con"],
      "skills": ["athletics", "intimidation", "perception", "survival"],
      "expertise": [],
      "ac": 18,
      "initiative": "+2",
      "speed": "30 ft",
      "hp": 31,
      "hit_dice": "3d10",
      "hit_die": 10,
      "attacks": [
        {"name": "Longsword", "bonus": "+5", "damage": "1d8+3 slashing", "notes": "versatile 1d10+3"}
      ],
      "features": "SECOND WIND...\nACTION SURGE...",
      "feat_traits": "SECOND WIND...\nACTION SURGE...",
      "proficiencies": "Armor: ...\nSaves: ...\nSkills: ...",
      "equipment": "Chain mail, shield, longsword...",
      "personality_traits": "...",
      "ideals": "...",
      "bonds": "...",
      "flaws": "...",
      "backstory": "...",
      "allies": "...",
      "faction": "...",
      "age": "34",
      "height": "6 ft 1 in",
      "weight": "210 lb",
      "eyes": "Grey",
      "skin": "Tanned",
      "hair": "Grey, cropped",
      "treasure": "...",
      "coins": {"gp": "15", "sp": "8"}
    }
  ]
}
```

Dla castera dodaj:

```json
"spellcasting": {
  "class": "Wizard 3",
  "ability": "INT",
  "save_dc": 13,
  "attack_bonus": "+5",
  "cantrips": ["Fire Bolt", "Mage Hand", "Minor Illusion"],
  "spells": {
    "1": ["Burning Hands", "Shield", "Sleep", "Detect Magic (R)"],
    "2": ["Misty Step", "Web"]
  },
  "slots": {"1": 4, "2": 2}
},
"keep_spell_page": true
```

Dla nie-castera nie dodawaj `spellcasting`; skrypt usunie trzecią stronę arkusza (spell sheet).

## Jak wypełniamy kartę

`fill_character_sheet.py`:

- wypełnia pola AcroForm oficjalnego arkusza,
- wylicza modyfikatory, saves, skills, passive Perception,
- zaznacza checkboxes,
- wpisuje ataki, cechy, ekwipunek, tło,
- dla casterów wypełnia spell sheet (zaklęcia i slots),
- opcjonalnie wstawia portret,
- zostawia kartę edytowalną.

Przykład:

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 fill_character_sheet.py `
  --data "adventures\latarnia\karty\pregens.json" `
  --outdir "adventures\latarnia\karty"
```

Wynik: `karta-kael-dorn.pdf`, `karta-nyx.pdf`, itd.

## Walidacja

Sprawdź ręcznie lub skryptem:

- AC = 10 + DEX + zbroja + tarcza (lub według klasy),
- HP = hit die + CON na 1. poziomie + średnie HP na kolejnych,
- saves = mod + proficiency, jeśli proficient,
- skills = mod + proficiency/expertise,
- passive Perception = 10 + Perception,
- spell DC = 8 + PB + mod z ability,
- spell attack = PB + mod,
- ataki = PB + mod (lub według broni),
- checkboxes odpowiadają proficiencjom,
- ekwipunek nie zawiera przedmiotów, których postać nie umie używać.

## Osobiste haczyki

Każdy pregen powinien mieć powód, by wejść w przygodę:

- **Kael:** jego stara drużyna zginęła na mieliźnie; chce ciała i odpowiedzi.
- **Nyx:** ukradła solny token; token szepcze jej imię.
- **Elowen:** jej mentor badał Matkę Soli i zniknął; chce perły do badań.
- **Tomas:** świątynia wysłała go, by poświęcić wrak; chce uratować Irenę.
- **Liora:** jej patron chce odzyskać zapomnianą szantę; chce ją usłyszeć.

Haczyk nie może zmuszać do PvP ani odbierać graczowi kontroli. Ma dawać motywację i scenę, nie pułapkę.

## Portrety

Domyślnie brak. Jeśli użytkownik poprosi:

- nie kopiuj artów z internetu bez licencji,
- użyj wygenerowanej grafiki lub własnego SVG,
- wstaw w pole `CHARACTER IMAGE` na drugiej stronie arkusza,
- zachowaj proporcje i nie zasłaniaj pól.

## Częste błędy

- Caster bez zaznaczonej strony zaklęć.
- Rogue bez osłon na mapie (problem mapy, nie karty).
- Fighter z AC 18 i HP 31 na poziomie 3 — to OK, ale upewnij się, że boss nie trafia tylko na 20.
- Bard z Persuasion +7 na poziomie 3 — to możliwe, ale nie dawaj testów, które jeden gracz rozwiązuje za całą drużynę.
- Pregensy, które są „tajnymi zdrajcami” — to nie one-shot, to PvP.
- Pięć postaci tej samej roli — brak synergii.
- Karta wypełniona, ale nieedytowalna — nie używaj flattenowania formularza.
