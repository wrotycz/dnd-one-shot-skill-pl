# 07 — Pipeline PDF: HTML → Edge → PDF + mapy + karty

## Architektura

```
przygoda.html + assets/booklet.css + fonty
        │
        ▼
build_pdf.py (headless Edge/Chrome)
        │
        ▼
przygoda.pdf ──► postprocess_pdf.py (stopki, metadane, zakładki)
        ▲
        │
update_toc.py (numery stron w spisie treści; dwa przebiegi)

mapy/*.json ──► make_map.py ──► SVG DM / gracz
        │
        ▼
mapy.json ──► build_map_pack.py ──► mapy.html ──► mapy.pdf

mapy/b*.json ──► make_map.py (1 cal/kratka) ──► SVG DM / gracz
        │
        ▼
mapy-bitewne.json ──► build_map_pack.py (kind: battle) ──► mapy-bitewne.html ──► mapy-bitewne.pdf

karty/pregens.json
        │
        ▼
fill_character_sheet.py ──► karta-*.pdf (oficjalny arkusz WotC)
```

## Wymagania

- Windows z Edge lub Chrome.
- Python 3.11+.
- PyMuPDF (`pymupdf`).
- Opcjonalnie: własny venv w skillu (`.venv`).

Sprawdzenie:

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 --version
```

`run.ps1` szuka Pythona w tej kolejności:

1. `DND_ONESHOT_PYTHON`,
2. `.claude\skills\dnd-one-shot\.venv\Scripts\python.exe`,
3. `Vaeril\build\venv\Scripts\python.exe` (jeśli istnieje),
4. systemowy `python` z PyMuPDF.

Jeśli brakuje PyMuPDF:

```powershell
.\.claude\skills\dnd-one-shot\scripts\setup_env.ps1
```

## Build całej paczki

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_adventure.py "adventures\latarnia"
```

Co robi:

1. Sprawdza, czy w HTML nie zostały `{{PLACEHOLDERY}}`.
2. Renderuje książkę.
3. Jeśli TOC ma `class="toc-page"`, uruchamia pierwszy render, `update_toc.py`, drugi render.
4. Dodaje stopki, metadane i zakładki.
5. Renderuje `mapy.pdf` z manifestu.
6. Jeśli istnieje `mapy-bitewne.json` (albo `battle_map_manifest` w `adventure.json`), renderuje `mapy-bitewne.pdf` w trybie battle: ciasne marginesy, strony graczy w 1 calu, strony DM referencyjne, briefing DM.
7. Wypełnia karty postaci.
8. Wypisuje ścieżki.

Opcje:

- `--skip-maps`, `--skip-battle-maps`, `--skip-sheets`,
- `--no-postprocess`,
- `--no-toc-update`,
- `--allow-placeholders` (niezalecane).

## Ręczne komendy

### Książka

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_pdf.py `
  --html "adventures\latarnia\przygoda.html" `
  --out "adventures\latarnia\przygoda.pdf"
```

### Stopki / zakładki

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 postprocess_pdf.py `
  --pdf "adventures\latarnia\przygoda.pdf" `
  --title "Latarnia" `
  --skip-first `
  --start-number 2 `
  --bookmarks "adventures\latarnia\bookmarks.json"
```

`--start-number 2` sprawia, że okładka jest stroną 1 (bez stopki), a strona tytułowa — stroną 2. Dzięki temu numery stron w PDF zgadzają się z TOC.

### TOC

HTML:

```html
<span class="toc-page" data-search="Obsada">—</span>
```

`update_toc.py` szuka nagłówka w PDF i wpisuje `s. N`. Uruchamiaj po pierwszym renderze; potem renderuj ponownie.

### Mapy

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py `
  --spec "adventures\latarnia\mapy\mapa-1.json" `
  --out "adventures\latarnia\mapy\mapa-1-dm.svg" --mode dm

.\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py `
  --spec "adventures\latarnia\mapy\mapa-1.json" `
  --out "adventures\latarnia\mapy\mapa-1-player.svg" --mode player
```

### Pakiet map

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_map_pack.py `
  --manifest "adventures\latarnia\mapy.json" `
  --out "adventures\latarnia\mapy.html" `
  --pdf "adventures\latarnia\mapy.pdf"
```

### Pakiet map bitewnych

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_map_pack.py `
  --manifest "adventures\latarnia\mapy-bitewne.json" `
  --out "adventures\latarnia\mapy-bitewne.html" `
  --pdf "adventures\latarnia\mapy-bitewne.pdf"
```

Manifest ma `"kind": "battle"`, mapy z `"player"` (opcjonalnie `"dm"`) i sekcję `"briefing"`. Strona gracza jest pełnostronicowa, w 1 calu na kratkę; strona DM ma notatki i może być pomniejszona. Intro zawiera próbę skali 1 cala. Plansze są generowane w trybie `print`: jasne tekstury posadzek, cienie pod meblami, mocna siatka i przeszkody zajmujące pełne kratki 5 × 5 stóp.

Pakiety map numerują strony od 1 łącznie ze stroną intro, więc numer w stopce odpowiada indeksowi strony w PDF. Odwołania w książce („B1 — s. 3”) używają tego samego numeru.

Sprawdzenie skali w gotowym PDF:

```powershell
# Odległość między liniami siatki powinna wynosić 72 pt = 1 cal.
.\.claude\skills\dnd-one-shot\scripts\run.ps1 -c "import pymupdf; d=pymupdf.open(r'...\mapy-bitewne.pdf'); print(d[2].rect)"
```

Najpewniejsza kontrola: wydrukuj stronę 1 (próba skali) i zmierz kwadrat linijką.

### Karty

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 fill_character_sheet.py `
  --data "adventures\latarnia\karty\pregens.json" `
  --outdir "adventures\latarnia\karty"
```

Opcjonalny portret:

```powershell
... fill_character_sheet.py --data ... --out ... --portrait "portret.jpg"
```

## HTML: klasy i konwencje

- `.cover` — pełna strona okładki, `@page cover`.
- `.frontmatter` — strona tytułowa.
- `.part-banner` — pasek części.
- `.columns` — dwukolumnowy tekst.
- `.wide` / `.table-wide` — element na całą szerokość kolumn.
- `.read-aloud` — ramka „Czytaj na głos”.
- `.dm-note` — wskazówka DM.
- `.scaling` — skalowanie.
- `.treasure` — skarb.
- `.clue` — wskazówka.
- `.objective` — cel sceny.
- `.statblock` — statblock; `.statblock.wide` — na całą szerokość.
- `.npc` — karta NPC.
- `.map-figure` — mapa w książce; `INLINE_SVG` jest podmieniany przez `build_pdf.py`.
- `.handout` — pełna strona handoutu.
- `.cheat-sheet` — ściąga DM.
- `.notes-inline` — linie na notatki.
- `.part-art` — ozdobnik otwarcia części.

## Fonty

W `assets/fonts/`:

- Cinzel (tytuły),
- EB Garamond (tekst),
- Alegreya Sans (statblocki, tabele, UI).

Wszystkie na licencji OFL. Pliki `OFL-*.txt` muszą zostać w folderze. `booklet.css` używa `url("fonts/...")`, więc folder `assets/fonts` musi być obok `assets/booklet.css`.

## Strony i podział

- A4 pionowo: `@page { size: A4; margin: 15mm 14mm 17mm; }`.
- Okładka: `@page cover { margin: 0; }` — biała, bez pełnego tła.
- Handout: `@page full { margin: 0; }`.
- Mapy: `@page landscape { size: A4 landscape; margin: 0; }`.
- Chrome/Edge obsługują named pages, więc można mieszać orientacje w jednym dokumencie.
- `body` i strony mają białe tło (`--paper: #fff`); brak pełnostronicowych tint.
- `break-inside: avoid` na statblockach, tabelach, ramkach.
- `break-after: avoid` na nagłówkach.
- Tabele: `margin: 4.5mm 0 5mm`, jasny `th`, delikatna zebra.
- Diagramy: `.flow` jako siatka 2×2 w kolumnie, bez `column-span: all`.
- Mapy: `.map-figure` **poza** `.columns`, bez `column-span: all`; w przeciwnym razie Chrome może przenieść cały blok kolumn i zostawić pustą stronę.
- Nie ustawiaj `height: 297mm` na zwykłych stronach — to powoduje puste strony. Używaj `min-height` tylko na okładce/handoutach.

## Typowe problemy

### PDF nie powstaje

- Sprawdź, czy Edge/Chrome istnieje.
- Sprawdź, czy HTML ma `file://` dostęp do CSS/fontów (`--allow-file-access-from-files` jest ustawione).
- Sprawdź, czy ścieżka do HTML nie zawiera znaków, których Edge nie lubi (najlepiej ASCII).
- Uruchom z `--keep-html` i otwórz tymczasowy HTML w przeglądarce.

### Fonty nie działają

- Ścieżki `@font-face` są względne wobec `booklet.css`.
- Folder `assets/fonts` musi istnieć.
- Sprawdź, czy pliki `.ttf` nie są uszkodzone.
- W PDF sprawdź, czy polskie znaki są osadzone (np. ąćęłńóśźż).

### Tło nie drukuje się

- CSS ma `-webkit-print-color-adjust: exact; print-color-adjust: exact;`.
- Edge `--print-to-pdf` domyślnie drukuje tła; jeśli nie, dodaj `--print-background` (w nowych wersjach niepotrzebne).
- Nie używaj zewnętrznych obrazów bez `file://`.

### Puste strony

- Najczęściej `height: 297mm` + `break-after: page`.
- Tabela/statblock większy niż strona z `break-inside: avoid` może wypchnąć sąsiednie elementy.
- Map figure z `max-height` i `column-span: all` może przenieść cały blok kolumn na następną stronę; podziel sekcję.

### Tabele urwane

- `break-inside: avoid` na tabeli.
- Podziel tabelę na dwie mniejsze.
- Przenieś tabelę na osobną stronę.

### Mapy nie skalują się

- `.map-figure svg { max-width:100%; max-height:112mm; width:auto; }`.
- W map pack `.map-canvas svg { max-width:100%; max-height:100%; }`.
- SVG ma `width`/`height` w calach; CSS nadpisuje.

### Karty: brak checkboxes

- Checkboxy ustawiane jako `"Yes"`; jeśli arkusz ma inny on-state, użyj `widget.on_state()`.
- Sprawdź, czy pole nie jest readonly.
- Nie flattenuj formularza.

### Karty: tekst ucięty

- Skrypt liczy font size, ale długi tekst może się nie zmieścić.
- Skróć `features`, `backstory`, `feat_traits`.
- Zwiększ pole lub zmniejsz `font_sizes` w JSON.
- Nie wstawiaj całych statblocków w cechy.

### TOC: złe numery

- Uruchom `update_toc.py` po pierwszym renderze i renderuj ponownie.
- `data-search` musi pasować do nagłówka w PDF; unikaj słów, które występują w tabelach (np. „Zakończenie” w tabeli tempa).
- Użyj bardziej unikalnej frazy („Konsekwencje”, „Wariant A”).

## QA PDF

1. Wyrenderuj strony do PNG:

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 -c "import pymupdf; d=pymupdf.open(r'...'); [p.get_pixmap(dpi=100).save(f'qa-{i+1}.png') for i,p in enumerate(d)]"
```

2. Sprawdź:

- okładka,
- strona tytułowa i TOC,
- pierwsza strona każdej części,
- strona z mapą,
- statblock bossa,
- tabela losowa,
- handout,
- karta postaci (front, back, spell sheet).

3. Sprawdź metadane:

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 -c "import pymupdf; d=pymupdf.open(r'...'); print(d.metadata); print(d.get_toc())"
```

## Walidacja i QA

```powershell
# Kompletność źródła
.\.claude\skills\dnd-one-shot\scripts\run.ps1 validate_adventure.py "adventures\latarnia"

# Render + wykrywanie podejrzanie pustych stron
.\.claude\skills\dnd-one-shot\scripts\run.ps1 qa_pdf.py `
  --pdf "adventures\latarnia\przygoda.pdf" `
  --outdir "adventures\latarnia\qa" `
  --pages 1-6
```

`validate_adventure.py` sprawdza placeholdery, obecność kluczowych sekcji, mapy DM/gracz, pregeny i PDF-y. `qa_pdf.py` renderuje strony do PNG i oznacza strony z małą ilością tekstu — mapy i handouty mogą być „puste” legalnie, więc sprawdzaj je ręcznie.

## Dystrybucja

- `przygoda.pdf` — książka A4.
- `mapy.pdf` — pakiet map taktycznych A4 poziomo.
- `mapy-bitewne.pdf` — plansze bitewne 1 cal = 1 kratka (strony graczy + DM + briefing).
- `karty/*.pdf` — osobne karty.
- `przygoda.html`, `mapy/*.json`, `mapy-bitewne.json`, `karty/pregens.json` — źródła do edycji.
- `README.md` — instrukcja dla użytkownika.

Nie wysyłaj samych PDF-ów bez źródeł, jeśli użytkownik chce później zmieniać przygodę.
