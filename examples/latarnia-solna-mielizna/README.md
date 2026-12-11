# Latarnia na Solnej Mieliźnie — przykład

Przykładowy jednostrzał do D&D 5e (2014), poziom 3, 3–5 graczy, ok. 4 godziny. Wersja print-ready: białe tło stron, jasne tabele, ascetyczna okładka i strona tytułowa.

## Co jest w środku

- `przygoda.pdf` — 22-stronicowa książka przygody (A4).
- `mapy.pdf` — 7 stron: intro + 3 mapy × (DM + gracze), A4 poziomo.
- `karty/*.pdf` — 5 wypełnionych, edytowalnych kart postaci na oficjalnym arkuszu WotC 5e (2014).
- `przygoda.html` — źródło książki.
- `mapy/*.json` — specyfikacje map; `mapy/*.svg` — wygenerowane mapy.
- `karty/pregens.json` — dane postaci.
- `assets/` — CSS i fonty potrzebne do ponownego builda.

## Build

Z katalogu projektu:

```powershell
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_adventure.py ".\.claude\skills\dnd-one-shot\examples\latarnia-solna-mielizna"
```

albo z katalogu skilla:

```powershell
.\scripts\run.ps1 build_adventure.py ".\examples\latarnia-solna-mielizna"
```

## Co pokazuje ten przykład

- Strukturę oficjalnego jednostrzału: okładka, TOC, streszczenie, zegar, obsada, 3 części, zakończenie, dodatki, pregeny, ściąga DM.
- Projekt map pod archetypy: osłony dla łotra, chokepoint dla tanka, linie dla castera, platformy i łańcuchy.
- 5 pregenów: Fighter, Rogue, Wizard, Cleric, Bard.
- 7 tabel losowych i handout.
- Karty bez portretów (domyślna zasada).

## Uwagi

- Mapy są dopasowane do A4; do figurek 1 cala drukuj w 200% lub na A3.
- Numery stron w TOC są generowane przez `update_toc.py` przy buildzie.
- Tekst jest przykładem; możesz go dowolnie zmieniać.
