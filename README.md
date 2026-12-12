# dnd-one-shot

Skill do budowania jednostrzałowych przygód D&D 5e (2014) w formacie oficjalnych modułów: książka PDF, pakiet map, wypełnione karty postaci.

## Co potrafi

- prowadzi rozmowę o osi fabularnej i tonie, pyta tylko o rzeczy, które zmieniają strukturę,
- generuje książkę A4: okładka, TOC, streszczenie, zegar, obsada, 3 części, zakończenie, dodatki, tabele, handouty, pregeny, ściąga DM,
- generuje mapy SVG/PDF w wersji DM i dla graczy (osłony, trudny teren, wyniesienia, hazardy, światło, interakcje),
- generuje osobny pakiet plansz bitewnych 1 cal = 1 kratka do druku: czyste strony graczy, strony DM i briefing z rozstawieniem wrogów,
- obsługuje okrągłe plany studni, wież i cystern (pierścienie galerii, szyby, łuki),
- wypełnia oficjalne, edytowalne karty postaci WotC 5e (2014),
- buduje całość jedną komendą,
- domyślnie generuje wersję print-ready: białe tło, jasne tabele, ascetyczna okładka i strona tytułowa, bez pustych stron po diagramach.

## Szybki test

Z katalogu projektu:

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_adventure.py ".\.claude\skills\dnd-one-shot\examples\latarnia-solna-mielizna"
```

Wynik:

- `examples/latarnia-solna-mielizna/przygoda.pdf` — 22 strony,
- `.../mapy.pdf` — 7 stron,
- `.../karty/karta-*.pdf` — 5 kart.

## Wymagania

- Windows + Edge/Chrome,
- Python 3.11+ z PyMuPDF.

Jeśli brakuje środowiska:

```powershell
.\.claude\skills\dnd-one-shot\scripts\setup_env.ps1
```

## Struktura

- `SKILL.md` — główna instrukcja dla Claude'a.
- `references/` — workflow, format, mapy, statblocki, tabele, pregeny, pipeline, przykład.
- `scripts/` — build PDF, mapy, karty, walidacja, QA.
- `assets/` — CSS, fonty OFL, szablon HTML, przykładowy JSON mapy i pregena, oficjalny arkusz WotC.
- `examples/latarnia-solna-mielizna/` — kompletny przykład.

## Uwagi

- Domyślnie: poziom 3, 4 graczy, 4 godziny, 5 pregenów, bez portretów, polski + angielskie terminy mechaniczne.
- Mapy taktyczne są dopasowane do A4; do figurek 1 cala drukuj w 200% lub na A3.
- Mapy bitewne są zaprojektowane pod druk A4 poziomo w 100% — siatka ma dokładnie 1 cal na kratkę; w pakiecie jest próba skali. Plansze są print-friendly i „mapowe” (jasne tekstury posadzek, meble z cieniami, mocna siatka), a każda przeszkoda zajmuje pełną kratkę 5 × 5 stóp.
- Materiał nieoficjalny; nie zawiera logo ani grafik WotC. Arkusz postaci jest darmowym oficjalnym arkuszem WotC do użytku domowego.
