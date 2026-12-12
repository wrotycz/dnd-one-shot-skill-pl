# 01 — Workflow: od briefu do akceptacji

## Cel

Doprowadzić do wspólnego szkieletu przygody w maksymalnie dwóch rundach pytań, a potem wyprodukować PDF bez ciągłego przerywania użytkownika. Użytkownik ma zawsze ostatnie słowo w sprawie osi fabularnej, tonu i zakresu, ale nie musi zatwierdzać nazwisk, DC ani liczby beczek w magazynie.

## Faza 0 — wyciągnij brief

Zanim zadasz pytanie, zapisz w krótkiej liście:

| Element | Pytanie do briefu | Jeśli brak |
|---|---|---|
| Oś | Jaki jest główny konflikt? Kto czego chce? | Pytanie obowiązkowe, jeśli brief ogólny |
| Ton | Heroic, horror, pulp, polityka, komedia? | Domyślnie kinowy z ciemną krawędzią |
| Poziom | 1–3, 5, 7? | Domyślnie 3 |
| Drużyna | 3, 4, 5 graczy? | Domyślnie 4 |
| Czas | 2, 3, 4, 5 godzin? | Domyślnie 4 |
| Setting | Forgotten Realms, własny świat, morska wyspa? | Domyślnie własny, lekko mroczny świat przybrzeżny |
| Obowiązkowe elementy | Konkretni NPC, miejsca, przedmioty, twisty? | Traktuj jako twarde wymagania |
| Oczekiwany efekt | „Karty do wyboru”, „mapy do druku”, „dużo tabel”? | Domyślnie pełna paczka |
| Zasady | PHB tylko, dodatki, homebrew? | Domyślnie PHB + opcjonalne XGE/TCoE |
| Język | PL, EN, mieszany? | Domyślnie PL + angielskie terminy |
| Portrety | Tak/Nie? | Domyślnie nie |

Jeśli użytkownik mówi „zrób jak chcesz”, wybierz wartości domyślne i **zapisz je w szkielecie**, żeby mógł je zobaczyć i zmienić.

## Faza 1 — pytania, które mają sens

### Kiedy pytać

- **Oś fabularna jest ogólna.** Np. „przygoda o latarni” — nie wiadomo, czy to śledztwo, horror, heist czy obrona.
- **Ton zmienia strukturę.** Horror wymaga zegara i ograniczonych zasobów; heist wymaga planowania i alarmu; dyplomacja wymaga frakcji i kompromisów.
- **Poziom lub czas są niejasne i wpływają na liczbę scen.** 2 godziny = 2–3 sceny; 4 godziny = 4–5 scen.
- **Brief zawiera sprzeczność.** Np. „2 godziny, 5 walk, dużo śledztwa” — zapytaj, co jest priorytetem.
- **Użytkownik sam zapowiedział, że poda elementy.** Jeśli ich nie podał, zapytaj o nie w jednym pytaniu, nie w pięciu.

### Kiedy nie pytać

- Nazwy NPC, miast, statków — wymyśl.
- DC testów — ustaw według tabeli 10/15/20.
- Liczba pokoi, rozmiar mapy — zaprojektuj.
- Konkretne potwory — wybierz i podaj odpowiedniki.
- Zawartość tabel — wymyśl 6–8 tematycznych.
- Format PDF — A4, książka + mapy.
- Czy dodać pregeny — domyślnie tak, 5.
- Czy dodać mapy — domyślnie tak, 2–3.

### Jak pytać

Używaj `AskUserQuestion` z 2–4 opcjami. Pierwsza opcja to rekomendacja. Opisy mają 1–2 zdania i mówią, **co to znaczy dla sesji**, nie tylko jaki to gatunek.

Przykład — oś:

> **Pytanie:** Którą osią fabularną chcesz zbudować jednostrzał?
>
> 1. **Śledztwo w latarni** (Rekomendowane) — gracze badają zniknięcie załogi, zbierają wskazówki i wybierają, komu zaufać. 3 sceny, 2 walki, dużo rozmów.
> 2. **Szturm na latarnię** — przemytnicy zajęli budynek, a drużyna musi go odbić przed przypływem. 3 walki, jedna mapa, szybkie tempo.
> 3. **Heist w latarni** — gracze planują kradzież perły, omijają strażników i uciekają przed sztormem. Planowanie + egzekucja + komplikacja.
> 4. **Horror przetrwania** — latarnia jest nawiedzona, a morze odcina drogę ucieczki. Zegar, ciemność, ograniczone zasoby.

Przykład — ton:

> **Pytanie:** Jak śmiertelna ma być przygoda?
>
> 1. **Kinowa** (Rekomendowane) — porażka kosztuje, ale fabuła idzie naprzód; gracze mogą przegrać walkę i nadal skończyć sesję.
> 2. **Standardowa** — walki są uczciwe, postacie mogą zginąć, jeśli gracze podejmą złe decyzje.
> 3. **Deadly** — finał jest śmiertelny; gracze proszeni są o optymalizację i plan B.

## Faza 1a — opcje osi fabularnej

Oferuj osie, które różnią się **strukturą**, nie tylko kostiumem:

| Oś | Struktura | Co robią gracze | Dobre dla |
|---|---|---|---|
| Śledztwo | 3 wskazówki → 2 miejsca → konfrontacja | Badają, rozmawiają, łączą fakty | Grup z łotrem, bardem, klerykiem |
| Dungeon crawl | 4–6 kluczowanych lokacji → boss | Eksplorują, walczą, oszczędzają zasoby | Grup, które lubią taktykę i mapy |
| Heist | Brief → plan → egzekucja → komplikacja → ucieczka | Planują, skradają się, improwizują | Grup z łotrem, iluzjonistą, bardem |
| Obrona | Fale wrogów + zasoby + NPC do ochrony | Ustawiają barykady, rozdzielają siły | Grup z tankiem i wsparciem |
| Ucieczka | Strefy, pościg, zegar | Biegną, walczą o czas, wybierają trasy | Grup, które lubią tempo |
| Dyplomacja | Frakcje, zegary, kompromisy | Negocjują, zdobywają poparcie | Grup z bardem, paladynem, klerykiem |
| Horror | Zegar, ciemność, ograniczone zasoby | Przetrwają, badają, unikają walki | Grup, które lubią napięcie |
| Prosta robota | Zlecenie → komplikacja → twist → wybór | Wykonują zadanie, odkrywają prawdę | Jednostrzały „na start” |

Jeśli użytkownik podał własną oś, **nie** przedstawiaj alternatyw. Zamiast tego potwierdź ją jednym zdaniem i przejdź do szkieletu.

## Faza 2 — szkielet

Szkielet ma zmieścić się na jednej stronie i zawierać:

```
Tytuł:
Logline:
Poziom / drużyna / czas:
Ton / filary:
Oś:
Scena 1 — cel, konflikt, wybór:
Scena 2 — cel, konflikt, wybór:
Scena 3 — cel, konflikt, wybór:
Finał — cel, konflikt, wybór:
Spotkania (2–3) — typ, mapa, trudność:
Mapy (2–3) — motyw, kluczowe elementy:
Mapy bitewne (1 na większe starcie) — 1 cal = 1 kratka, przeszkody, okazje archetypów:
Pregens (5) — rola, osobisty haczyk:
Tabele (6) — tematy:
Zakończenia (2–3):
Domyślne decyzje (jeśli użytkownik ich nie podał):
```

Zapytaj o akceptację. Dobrze sformułowane pytanie:

> „Czy buduję ten szkielet, czy zmieniamy którąś scenę?”

Nie pytaj „czy jest OK?” — to zaproszenie do biernej akceptacji. Daj konkretne opcje: „Buduj”, „Zmień oś”, „Zmień sceny”, „Zmień ton”.

## Faza 3 — produkcja bez przerywania

Po akceptacji:

1. Utwórz folder przez `new_adventure.py`.
2. Wypełnij `przygoda.html` w całości; nie zostawiaj placeholderów `{{...}}`.
3. Zrób mapy taktyczne: JSON → SVG DM i gracz.
4. Zrób `mapy.json`.
5. Zrób plansze bitewne dla większych starć: JSON (1 cal/kratka) → SVG DM i gracz; opisz w `mapy-bitewne.json` z briefingiem DM.
6. Zrób `karty/pregens.json`.
7. Uruchom `build_adventure.py`.
8. Zrób QA i popraw.

Jeśli w trakcie pojawi się **nowa** decyzja strukturalna (np. „czy finał ma być walką, czy negocjacją?”), możesz zapytać, ale tylko jeśli naprawdę zmienia kształt przygody. Drobne decyzje podejmuj sam.

## Faza 4 — QA

Zanim odpowiesz użytkownikowi:

- PDF ma co najmniej: okładkę, stronę tytułową, streszczenie, zaczepki, obsadę, 3 części, zakończenie, dodatki, pregeny, ściągę DM.
- Nie ma pustych stron ani tabel urwanych w połowie.
- Mapy są w dwóch wersjach; wersja gracza nie pokazuje numerów, sekretów, pułapek ani zasięgu światła.
- Mapy bitewne mają czyste strony graczy z siatką dokładnie 1 cal = 1 kratka, próbę skali i briefing DM; strona DM może być pomniejszona.
- Numery lokacji są duże i czytelne, nie mniejsze niż 44/34/26 px zależnie od liczby cyfr.
- Karty mają wypełnione AC, HP, saves, skills, ataki, cechy, ekwipunek, zaklęcia (u casterów).
- Polskie znaki działają w PDF i na kartach.
- TOC / zakładki działają; numery stron są spójne.
- Każda walka ma osłony, trasę obejścia i hazard.
- Każdy pregen ma moment, w którym może zabłysnąć.

## Dobre i złe pytania

**Dobre:**

- „Którą z trzech osi chcesz zbudować: śledztwo, szturm czy heist?”
- „Czy finał ma być walką z bossem, negocjacją, czy wyborem moralnym?”
- „Czy dopuszczasz dodatki XGE/TCoE w pregenach?”
- „Czy przygoda może zawierać horror ciała i utonięcia, czy to za dużo dla Twojej grupy?”

**Złe:**

- „Jaki ma być poziom AC bossa?”
- „Ile pokoi ma mieć latarnia?”
- „Jak nazwać karczmę?”
- „Czy dodać tabelę losową?”
- „Czy zrobić PDF?”

## Obsługa „zrób jak chcesz”

Jeśli użytkownik zrzeka się decyzji:

- Wybierz domyślne.
- Napisz w szkielecie: „Przyjąłem: poziom 3, 4 graczy, 4 h, 5 pregenów, ton kinowy z horrorem, 3 spotkania, 2 mapy, 6 tabel.”
- Nie pytaj ponownie o to samo.
- Zostaw użytkownikowi jedno zdanie furtki: „Jeśli chcesz, mogę zmienić poziom, ton lub liczbę pregenów przed buildem.”

## Obsługa briefu „wszystko już masz”

Jeśli użytkownik podał pełną fabułę i listę elementów:

- Nie proponuj alternatywnej osi.
- Sprawdź, czy elementy są spójne; jeśli nie, wskaż konflikt i zapytaj o priorytet.
- Zbuduj szkielet **z jego elementów**, nie z własnych.
- Dopisz tylko to, co jest potrzebne do działania scen (NPC, wskazówki, mapy).
- W podsumowaniu wyraźnie oddziel: „od Ciebie” vs „ode mnie”.
