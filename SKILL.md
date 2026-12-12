---
name: dnd-one-shot
description: Tworzy jednostrzałowe przygody do D&D 5e (2014) w formacie oficjalnych modułów — PDF z okładką, streszczeniem, scenami, statblockami, tabelami losowymi, mapami taktycznymi, planszami bitewnymi 1 cal = 1 kratka i wypełnionymi kartami postaci. Użyj, gdy użytkownik prosi o przygodę, jednostrzał, one-shot, scenariusz na jedną sesję, "zbuduj przygodę", "przygotuj sesję D&D" itp.
---

# D&D 5e (2014) — jednostrzały w formacie oficjalnym

Ten skill prowadzi od briefu do gotowej paczki PDF: książki przygody, pakietu map i wypełnionych kart postaci. Ma reagować na prośby typu „zbuduj jednostrzał”, „przygotuj przygodę na sesję”, „one-shot do D&D 5e”, „scenariusz na 4 godziny”.

## Zasady nadrzędne

1. **Brief użytkownika jest najważniejszy.** Najpierw wyciągnij z niego wszystko, co już zostało ustalone: oś fabularną, ton, poziom, liczbę graczy, czas, wymagane elementy, oczekiwany efekt. Nie pytaj ponownie o rzeczy, które padły.
2. **Pytaj o oś fabularną, gdy nie jest jasna.** Jeśli użytkownik podał ogólny pomysł, zaproponuj 2–4 konkretne osie w `AskUserQuestion`. Jeśli podał pełną fabułę — nie proponuj alternatyw, tylko potwierdź i buduj.
3. **Nie pytaj o drobiazgi.** Nazwy NPC, DC, liczbę pokoi, szczegóły tabel, wybór konkretnych potworów, układ mapy — decyduj sam i zaznacz to w podsumowaniu. Pytaj tylko o rzeczy, które zmieniają strukturę przygody.
4. **Maksymalnie dwie rundy pytań.** Najpierw brief i oś, potem ewentualnie doprecyzowanie. Potem przedstaw szkielet do akceptacji i buduj.
5. **Domyślnie: polski + angielskie terminy mechaniczne** (AC, HP, CR, saving throw, action, advantage). Karty oficjalne WotC pozostają po angielsku, opisy na nich są po polsku.
6. **Domyślnie bez portretów.** Karty postaci są wypełnione, ale edytowalne; portret trafia do karty tylko na wyraźne życzenie.
7. **Domyślnie 5 pregenów na poziomie 3.** Użytkownik może wybrać 3–5 postaci; karty są w osobnych PDF-ach.
8. **Każda walka musi być zaprojektowana pod archetypy graczy.** Nie twórz pustych sal ani jednej ścieżki. Sprawdź `references/03-map-design.md` przed rysowaniem mapy. Dla każdego większego starcia zrób **osobną planszę bitewną 1 cal = 1 kratka** do druku, z wyraźnymi przeszkodami; rozstawienie pomieszczeń i osłon ma dawać każdej klasie okno do popisu.
9. **Numery lokacji muszą być duże.** W `make_map.py` marker numbers domyślnie dostają 44 px (1 cyfra), 34 px (2 cyfry), 26 px (3+). Nie zmniejszaj ich do „kropki w kole”; numer ma wypełniać większość markera.
10. **Najpierw szkielet, potem produkcja.** Nie buduj 20-stronicowego PDF-a, zanim użytkownik nie zaakceptuje osi i listy scen. Wyjątek: użytkownik wyraźnie mówi „rób od razu, bez pytań”.
11. **Dostarczaj źródła, nie tylko PDF.** HTML, JSON map, JSON pregensów i SVG zostają w folderze przygody, żeby dało się je edytować.

## Workflow

### Faza 0 — przeczytaj brief

Zapisz sobie (w odpowiedzi lub w pliku roboczym), co jest ustalone:

- tytuł lub temat,
- oś fabularna / główny konflikt,
- obowiązkowe elementy (NPC, miejsca, przedmioty, twisty),
- ton i poziom grozy,
- poziom postaci, liczba graczy, czas sesji,
- setting i ograniczenia świata,
- oczekiwany efekt końcowy (np. „karty do wyboru”, „mapa do druku”, „dużo tabel”),
- język, portraity, zakres zasad (PHB / dodatki).

Brakujące elementy uzupełnij domyślnymi, chyba że należą do „pytań obowiązkowych”.

### Faza 1 — pytania (tylko gdy trzeba)

Przeczytaj `references/01-workflow.md`. Użyj `AskUserQuestion`:

- **Oś fabularna** — jeśli brief jest ogólny. Zaproponuj 3–4 opcje różniące się strukturą, nie tylko kolorem: śledztwo, dungeon crawl, heist, obrona, ucieczka, dyplomacja, horror, „prosta robota, która idzie nie tak”.
- **Ton / śmiertelność** — jeśli wpływa na zawartość (heroic vs deadly, horror vs pulp).
- **Poziom / drużyna / czas** — jeśli nie podano; jeśli użytkownik nie ma preferencji, użyj domyślnych.
- **Zakres zasad** — PHB tylko, czy dodatki (XGE, TCoE). Domyślnie PHB + opcjonalne dodatki, ale pregeny trzymaj blisko PHB.
- **Wymagane elementy** — jeśli użytkownik wspomniał, że sam je nakreśli, zapytaj o nie tylko wtedy, gdy ich brakuje.

Nie pytaj o: nazwy, DC, liczbę pokoi, konkretne potwory, szczegóły tabel, wygląd mapy, format PDF. To decyzje projektowe.

### Faza 2 — szkielet do akceptacji

Przedstaw zwięzły szkielet (maks. 1 strona):

```
Tytuł:
Logline (1 zdanie):
Poziom / drużyna / czas:
Ton i filary (walka / interakcje / eksploracja):
Oś fabularna (3 zdania):
Sceny (3–5, każda z celem):
Spotkania (2–3, typ + mapa):
Mapy (2–3, motyw + kluczowe elementy):
Mapy bitewne (1 na każde większe starcie; 1 cal = 1 kratka; przeszkody i archetypy):
Pregens (5 ról + osobiste haczyki):
Tabele losowe (6 tematów):
Zakończenia (2–3 warianty):
```

Zapytaj: „Buduję ten szkielet, czy zmieniamy?”. Jeśli użytkownik chce zmiany, popraw i pokaż krótko ponownie. Dopiero potem generuj pełny PDF.

### Faza 3 — produkcja

1. Utwórz folder (domyślnie `adventures\<slug>`):
   ```powershell
   .\.claude\skills\dnd-one-shot\scripts\run.ps1 new_adventure.py --title "Tytuł" --slug "slug"
   $adv = "adventures\slug"
   ```
2. Wypełnij `$adv\przygoda.html` według `references/02-adventure-format.md`.
3. Zaprojektuj mapy taktyczne w JSON i wygeneruj SVG:
   ```powershell
   .\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py --spec "$adv\mapy\mapa-1.json" --out "$adv\mapy\mapa-1-dm.svg" --mode dm
   .\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py --spec "$adv\mapy\mapa-1.json" --out "$adv\mapy\mapa-1-player.svg" --mode player
   ```
4. Opisz mapy w `$adv\mapy.json`.
5. Zaprojektuj **plansze bitewne** dla każdego większego starcia: osobne JSON-y z `"inches_per_square": 1.0`, `"grid_style": "battle"`, `"scale_label": "5 ft (1 in)"`; wygeneruj wersje DM i gracza. Opisz je w `$adv\mapy-bitewne.json` z sekcją `briefing` (rozstawienie wrogów, teren, archetypy).
6. Zbuduj pregeny w `$adv\karty\pregens.json` według `references/06-pregens.md`.
7. Zbuduj paczkę:
   ```powershell
   .\.claude\skills\dnd-one-shot\scripts\run.ps1 build_adventure.py $adv
   ```
8. Zajrzyj do `references/07-pdf-pipeline.md`, jeśli build się wysypie.

### Faza 4 — QA i dostarczenie

- Uruchom walidator:
  ```powershell
  .\.claude\skills\dnd-one-shot\scripts\run.ps1 validate_adventure.py "adventures\slug"
  ```
- Wyrenderuj kilka stron PDF do PNG i sprawdź: okładkę, spis treści, statblock, mapę, tabelę, handout, kartę postaci.
  ```powershell
  .\.claude\skills\dnd-one-shot\scripts\run.ps1 qa_pdf.py --pdf "adventures\slug\przygoda.pdf" --outdir "adventures\slug\qa" --pages 1-6
  ```
- Sprawdź, czy nie ma pustych stron, urwanych tabel, tekstu poza ramką, brakujących polskich znaków.
- Sprawdź karty: AC, HP, saves, skills, spell DC, zaklęcia, checkboxes.
- Sprawdź mapy: wersja gracza nie zdradza sekretów, wersja DM ma numery i pułapki.
- Sprawdź mapy bitewne: strona gracza jest czysta, posadzki są jasne i print-friendly (lekkie tekstury, bez ciężkich teł), siatka jest ciemna i ma **dokładnie 1 cal** (zmierz linijką albo w PDF: odstęp linii 72 pt), a każda przeszkoda zajmuje co najmniej pełną kratkę. Na stronie intro jest próba skali; briefing DM opisuje rozstawienie wrogów i archetypy.
- Dostarcz: ścieżki do `przygoda.pdf`, `mapy.pdf`, `mapy-bitewne.pdf`, `karty/*.pdf`, źródła i krótkie podsumowanie.

## Domyślne parametry

| Parametr | Domyślnie |
|---|---|
| System | D&D 5e (2014), PHB + opcjonalnie XGE/TCoE |
| Poziom | 3 |
| Drużyna | 4 graczy (3–5) |
| Czas | 4 godziny |
| Format | A4, książka + osobny pakiet map A4 poziomo + pakiet map bitewnych A4 poziomo (1 cal/kratka); print-ready (białe tło, jasne tabele) |
| Język | polski + angielskie terminy mechaniczne |
| Pregens | 5 postaci, poziom 3, bez portretów |
| Spotkania | 3 (2 walki + 1 społeczne/eksploracyjne; finał może być trudny) |
| Mapy | 2–3, każda w wersji DM i gracza |
| Mapy bitewne | 1 na każde większe starcie; 1 cal = 1 kratka = 5 stóp; strony graczy do druku + briefing DM |
| Tabele | 6–8, tematyczne, d6/d8/d10/d12 |
| Nagrody | milestone + 1 przedmiot uncommon + złoto |
| Ton | kinowy, z ciemniejszą krawędzią; nie „grimdark” bez zgody |

Domyślne można zmienić jednym zdaniem użytkownika. Jeśli użytkownik nie określił poziomu, a przygoda jest „na pierwszą sesję”, rozważ poziom 1–3; jeśli „na jedną sesję dla doświadczonych”, poziom 5–7.

## Struktura folderu przygody

```
adventures/<slug>/
  adventure.json          # konfiguracja builda
  przygoda.html           # źródło książki
  przygoda.pdf            # wynik
  mapy.json               # manifest map taktycznych
  mapy.html               # źródło pakietu map
  mapy.pdf                # wynik
  mapy-bitewne.json       # manifest plansz bitewnych 1 cal = 1 kratka
  mapy-bitewne.html       # źródło pakietu plansz
  mapy-bitewne.pdf        # wynik
  mapy/
    mapa-1.json
    mapa-1-dm.svg
    mapa-1-player.svg
    b1-dno-studni.json
    b1-dm.svg
    b1-player.svg
  karty/
    pregens.json
    karta-<imie>.pdf
  materialy/
  bookmarks.json
  README.md
```

## Najważniejsze referencje

Czytaj w tej kolejności, zależnie od potrzeby:

1. `references/01-workflow.md` — jak prowadzić rozmowę, pytać i akceptować szkielet.
2. `references/02-adventure-format.md` — struktura oficjalnego modułu, szablony scen, czytanie na głos, wskazówki, zakończenia.
3. `references/03-map-design.md` — strategie archetypów, projektowanie poziomów, plansze bitewne 1 cal = 1 kratka, schemat JSON mapy i checklisty.
4. `references/04-statblocks-and-monsters.md` — statblocki, budżet spotkań, tworzenie potworów, boss, skalowanie.
5. `references/05-random-tables.md` — jak pisać tabele, które są użyteczne.
6. `references/06-pregens.md` — budowa 5 postaci, JSON, karty, balans.
7. `references/07-pdf-pipeline.md` — build, fonty, strony, TOC, troubleshooting.
8. `references/08-example.md` — skrót gotowego przykładu `examples/latarnia-solna-mielizna/`.

Gotowy, kompletny przykład (HTML, mapy JSON/SVG, pregens JSON, PDF-y, karty) leży w `examples/latarnia-solna-mielizna/`. Możesz go skopiować jako punkt startowy nowej przygody.

## Zasady projektowe, których nie łam

- **Każda scena ma cel, konflikt i wybór.** Nie ma scen „tylko po to, żeby coś opisać”.
- **Każda walka ma 2+ trasy, 3+ osłony, 1+ hazard, 1+ interakcję i sensowną taktykę wroga.** Wyjątkiem są małe potyczki, ale i tam łotr musi mieć za czym się schować.
- **Każde większe starcie dostaje planszę bitewną 1 cal = 1 kratka.** Plansza gracza jest czysta (bez numerów, pułapek i sekretów), ma wyraźne przeszkody i co najmniej jedną okazję dla każdego archetypu z drużyny. Strony DM i briefing służą do rozstawienia wrogów.
- **Plansza bitewna jest print-friendly i „mapowa”.** Jasne, lekkie tekstury posadzek (kamień, drewno, woda), bez ciężkich dekoracyjnych teł; meble i przeszkody rysowane jak na oficjalnych mapach D&D — top-down, z cieniami, grubymi obrysami, czytelnymi drzwiami i symbolami terenu. Ustaw `"grid_style": "battle"` i `"print": true`.
- **Każda przeszkoda zajmuje co najmniej pełną kratkę 5 × 5 stóp i jest wyrównana do siatki.** Beczka to całe pole, nie ikonka w środku; skrzynia, filar, klatka, stół i schody też mają pełnokomórkowy footprint. `make_map.py` w trybie battle snapuje pozycje i przycina rozmiar do min. 1 × 1.
- **Numery lokacji są duże.** Marker ma wypełniać większość koła: 44 px dla 1 cyfry, 34 px dla 2, 26 px dla 3+. Nie wracaj do małych numerków „dla estetyki”.
- **Każda istotna wskazówka występuje w trzech miejscach.** Jeden nieudany test nie może zatrzymać śledztwa.
- **Zegar presji jest widoczny w świecie, nie w liczbach.** Gracze widzą podnoszącą się wodę, nie „zostały 2 rundy”.
- **Boss nie stoi w pustym pokoju.** Fazy, lair actions, miniony, teren, słabość, możliwość ucieczki.
- **Pregensy mają osobiste haczyki, ale nie są tajnymi zdrajcami.** Nie zmuszaj graczy do PvP.
- **Nie kopiuj grafik ani logo WotC na okładki i mapy.** Używaj własnych SVG, typografii i ornamentów. Wyjątkiem jest darmowy oficjalny arkusz postaci 5e, używany jako formularz do użytku domowego.
- **PDF ma być od razu do druku.** Białe tło stron, jasna okładka, ascetyczna strona tytułowa, tabele z wyraźnym marginesem góra-dół, diagramy w kolumnach (bez `column-span: all`), mapy poza kolumnami. Nie zostawiaj pustych stron po diagramach.
- **Nie generuj treści, która łamie granice grupy.** Zawsze dodaj sekcję bezpieczeństwa i zapytaj o granice, jeśli przygoda jest horrorowa.

## Szybki start

```powershell
# 1. Nowa przygoda
.\.claude\skills\dnd-one-shot\scripts\run.ps1 new_adventure.py --title "Latarnia na Solnej Mieliźnie" --slug "latarnia"

# 2. Mapy taktyczne
.\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py --spec "adventures\latarnia\mapy\mapa-1.json" --out "adventures\latarnia\mapy\mapa-1-dm.svg" --mode dm
.\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py --spec "adventures\latarnia\mapy\mapa-1.json" --out "adventures\latarnia\mapy\mapa-1-player.svg" --mode player

# 2b. Plansza bitewna 1 cal = 1 kratka
.\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py --spec "adventures\latarnia\mapy\b1.json" --out "adventures\latarnia\mapy\b1-dm.svg" --mode dm
.\.claude\skills\dnd-one-shot\scripts\run.ps1 make_map.py --spec "adventures\latarnia\mapy\b1.json" --out "adventures\latarnia\mapy\b1-player.svg" --mode player

# 3. Build
.\.claude\skills\dnd-one-shot\scripts\run.ps1 build_adventure.py "adventures\latarnia"
```

Jeśli `run.ps1` zgłosi brak PyMuPDF:

```powershell
.\.claude\skills\dnd-one-shot\scripts\setup_env.ps1
```

## Co powiedzieć użytkownikowi na końcu

Krótko:

- gdzie są pliki (`przygoda.pdf`, `mapy.pdf`, `mapy-bitewne.pdf`, `karty/`),
- ile stron / map / plansz bitewnych / postaci,
- jaki jest domyślny poziom, czas i skład drużyny,
- co zostało dopisane „wedle uznania” (i że można to zmienić),
- jak drukować mapy taktyczne (A4, 100%, do figurek 1 cala — 200% lub A3),
- jak drukować mapy bitewne (A4 poziomo, **100%**, siatka 1 cal = 1 kratka; najpierw próba skali z pierwszej strony pakietu),
- jedno pytanie o ewentualną korektę tonu/poziomu, jeśli użytkownik tego nie określił.

Nie wklejaj całej przygody w odpowiedź — wskaż pliki i podaj 3–5 zdań streszczenia.
