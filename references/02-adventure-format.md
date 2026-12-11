# 02 — Format przygody: jak wygląda oficjalny jednostrzał

## Czego uczy przegląd oficjalnych modułów

- **Lost Mine of Phandelver** (Starter Set): wprowadzenie → tło → zaczepka → część I–IV z kluczowanymi lokacjami → zakończenie → Dodatek A (przedmioty magiczne) → Dodatek B (potwory, alfabetycznie). Czytane na głos ramki, pogrubione nazwy potworów jako odnośniki do statblocków, mapy z numeracją.
- **Curse of Strahd**: ton jest równie ważny jak fabuła. Każdy NPC ma pragnienie i sekret; świat zapowiada zagrożenie zanim gracze je spotkają; tabele losowe budują nastrój, nie tylko loot.
- **Tomb of Annihilation**: zegar (klątwa) napędza całą kampanię; losowe spotkania i odkrycia są częścią struktury; dodatki zawierają potwory, handouty i tabele.
- **Waterdeep: Dragon Heist**: frakcje, zegary i społeczne konsekwencje; walka nie jest jedynym sposobem rozwiązania konfliktu; przeciwnicy mają własne cele.
- **Candlekeep Mysteries**: krótka przygoda może opierać się na jednym miejscu i jednym mocnym pomyśle; nie potrzebuje całego kontynentu.
- **Keys from the Golden Vault**: heist ma brief, zabezpieczenia, komplikacje i plan ucieczki; mapa jest narzędziem planowania, nie tylko tłem walki.
- **Dungeoncraft / Adventurers League**: 2- lub 4-godzinny moduł ma 2–3 spotkania, jasny APL, skalowanie i konkretne nagrody. Krótkość wymusza dyscyplinę.

**Wniosek dla jednostrzału:** 3–5 scen, 2–3 walki, 1 scena społeczna, 1 scena eksploracyjna, mocna zaczepka, zegar presji, wybór na końcu, dodatki z statblockami i tabelami.

## Struktura dokumentu (16–24 strony)

| Strony | Sekcja | Co zawiera |
|---|---|---|
| 1 | Okładka | tytuł, podtytuł, poziom, drużyna, czas, ton |
| 2 | Strona tytułowa | tytuł, podtytuł, poziom/drużyna/czas, logline, krótka nota o zawartości i zasadach, spis treści, kolofon — bez ciężkich boxów |
| 3 | Streszczenie | logline, tło, streszczenie dla DM, prawda za sceną |
| 4 | Zegar i zaczepki | zegar presji, tempo sesji, zaczepki, zasada trzech wskazówek |
| 5 | Obsada | tabela NPC + karty NPC (pragnienie, sekret, głos) |
| 6–8 | Część I | scena otwierająca, mapa 1, klucz, spotkanie, wskazówki, skalowanie |
| 9–12 | Część II | scena główna, mapa 2, klucz, spotkanie, negocjacje, przejście dalej |
| 13–16 | Część III | finał, mapa 3, boss, fazy, możliwe rozwiązania |
| 17–18 | Zakończenie | 2–3 warianty, konsekwencje, epilog, nagrody |
| 19–20 | Dodatek A | przedmioty magiczne, skarb według scen |
| 20–22 | Dodatek B | statblocki potworów i NPC |
| 22–23 | Dodatek C | tabele losowe |
| 24 | Dodatek D | handouty i postacie do wyboru |
| 25 | Ściąga DM | jedna strona: cel, zegar, DC, NPC, spotkania, nagrody |

To elastyczna siatka. Jeśli przygoda ma 2 mapy i 15 stron, tym lepiej. Nie dodawaj stron tylko po to, żeby dopchać do 24.

## Sekcje i szablony

### Strona tytułowa

Ma być lekka i czytelna, nie przeładowana:

- **Tytuł i podtytuł.**
- **Poziom / drużyna / czas / ton** w jednej linii metadanych.
- **Logline:** jedno zdanie, które mówi, co drużyna musi zrobić i co jej grozi.
- **Zawartość / bezpieczeństwo:** śmierć, utonięcie, horror, manipulacja — krótko.
- **Zasady:** PHB + dodatki.
- **Jak korzystać:** książka + `mapy.pdf` + `karty/*.pdf` — dwa zdania.
- **Spis treści:** z numerami stron (skrypt `update_toc.py` potrafi je uzupełnić).
- **Kolofon:** data, informacja o materiale domowym.

Nie umieszczaj tu siatki boxów, listy „co przygotować” ani pełnej „W pigułce”. Filary (walka/interakcje/eksploracja) mogą zostać w notatkach DM, ale nie muszą być drukowane na stronie tytułowej.

### Tło

Trzy akapity maksymalnie:

1. Co się stało dawno temu i dlaczego to wciąż ważne.
2. Co się stało ostatnio i kto za tym stoi.
3. Co stanie się za kilka godzin, jeśli nikt nie interweniuje.

Tło nie jest dla graczy. Gracze dostają tylko to, co wynika z zaczepki i scen.

### Streszczenie dla DM

Pięć zdań lub pięć punktów:

1. Co drużyna myśli, że robi.
2. Co naprawdę się dzieje.
3. Gdzie jest prawda / przedmiot / sojusznik.
4. Jaki jest zegar i co się stanie, gdy wybije.
5. Jaki wybór czeka na końcu.

### Prawda za sceną

Box dla DM: sekret, który zmienia interpretację wcześniejszych scen. Nie musi być odkryty. Jeśli gracze go nie znajdą, przygoda nadal ma sens.

### Zaczepki

Trzy warianty, każdy z innym powodem do działania:

- **Obowiązek / kontrakt** — płaca, rozkaz, dług.
- **Osobisty** — rodzina, przyjaciel, zemsta, wstyd.
- **Ciekawość / chciwość** — artefakt, tajemnica, zysk.

Każda zaczepka musi prowadzić do pierwszej sceny w ciągu 10 minut. Nie zaczynaj od „spotykacie się w tawernie i nic się nie dzieje”.

### Zegar presji

Zegar to nie licznik rund. To seria widocznych w świecie sygnałów:

- woda podnosi się o stopień,
- dzwon bije,
- śpiew staje się głośniejszy,
- statek pojawia się na horyzoncie,
- NPC zaczyna panikować.

Zasady:

- 4–6 kroków.
- Każda scena lub krótki odpoczynek przesuwa zegar o 1.
- Gracze mogą cofnąć zegar, jeśli zrobią coś naprawdę sprytnego — raz na sesję.
- Nie pokazuj tabeli graczom. Pokazuj symptomy.

### Obsada

Tabela: postać, rola, pragnienie, sekret, głos/tell. Pod tabelą 3–5 krótkich kart NPC. Każda karta:

- **Pragnienie:** czego chce teraz.
- **Co wie:** trzy fakty, w tym jeden użyteczny.
- **Jak reaguje:** na prośbę, groźbę, prawdę.
- **Jeśli dojdzie do walki:** statblock lub odnośnik.
- **Tell:** jeden gest, który zdradza kłamstwo.

### Scena / kluczowana lokacja

Szablon:

```
### N. Nazwa lokacji (Mapa X, obszar N)
[Czytaj na głos — 2–4 zdania]

**Co tu się dzieje:** ...
**Wrogowie:** ... (statblock, strona)
**Taktyka:** ...
**Terrain i okazje:** ...
**Wskazówka:** ...
**Skarb:** ...
**Skalowanie:** 3 graczy / 5 graczy
**Jeśli gracze...:** ...
```

- **Czytaj na głos** nie zawiera testów, liczb ani decyzji graczy. To zmysły i atmosfera.
- **Co tu się dzieje** to prawda dla DM, nie powtórzenie read-aloud.
- **Taktyka** mówi, co robią wrogowie w rundzie 1, 2, 3 i kiedy uciekają.
- **Terrain i okazje** wymienia osłony, hazardy, wyniesienia, interakcje.
- **Wskazówka** prowadzi do następnej sceny; jeśli gracze ją przegapią, jest alternatywa.
- **Skalowanie** podaje konkretne zmiany dla 3 i 5 graczy.

### Czytanie na głos

- 2–4 zdania.
- Czas teraźniejszy, druga osoba lub bezosobowo.
- Zmysły: wzrok, słuch, zapach, dotyk, smak.
- Bez nazw mechanicznych („rzućcie na Perception”).
- Bez decyzji za graczy („postanawiacie wejść”).
- Jedna ramka na scenę; nie czytaj całych akapitów.
- Jeśli tekst jest dłuższy niż 5 zdań, podziel go na dwie ramki albo skróć.

### Wskazówki i śledztwo

Zasada trzech wskazówek:

1. **NPC** — ktoś wie lub kłamie.
2. **Otoczenie** — ślad, przedmiot, dźwięk, mapa.
3. **Dokument** — list, dziennik, kontrakt, raport.

Każda wskazówka musi:

- być zrozumiała bez testu, jeśli gracze zadają właściwe pytanie,
- mieć test tylko wtedy, gdy koszt porażki jest ciekawy,
- prowadzić do akcji, nie do kolejnej wskazówki,
- mieć alternatywę, jeśli gracze ją zignorują.

Nie blokuj sceny za jednym rzutem. Porażka kosztuje czas, zasoby, hałas, uwagę wroga — nie zatrzymuje fabuły.

### Finał

- **Cel wroga:** co próbuje osiągnąć i w jakim czasie.
- **Plan wroga:** co robi w rundzie 1, 2, 3.
- **Fazy:** zmiana taktyki przy połowie HP, pojawienie się minionów, zmiana terenu.
- **Lair actions / terrain:** co robi miejsce, nie tylko boss.
- **Słabość:** jedno odkrycie, które daje przewagę (klucz, dzwon, imię, żywioł).
- **Możliwe rozwiązania:** walka, negocjacja, rytuał, ucieczka, zdrada.
- **Ucieczka:** boss może uciec, jeśli straci połowę HP; to nie porażka, to kontynuacja.

### Zakończenie

2–3 warianty:

- **Dobry / kosztowny** — cel osiągnięty, ale coś zostało stracone.
- **Układ** — kompromis, który ma przyszłe konsekwencje.
- **Cichy / gorzki** — drużyna przeżyła, ale świat zapłacił.

Każdy wariant: co widzą gracze, co dzieje się z NPC, jakie są nagrody, jaki jest haczyk na przyszłość.

### Nagrody

- **Milestone:** awans po zakończeniu, niezależnie od tego, ile potworów zabito.
- **Złoto:** 100–300 gp na postać na poziomie 3; więcej, jeśli przygoda jest „za karę”.
- **Przedmiot uncommon:** jeden, tematyczny, nie rozwiązujący przyszłych problemów.
- **Konsumowalne:** 2–3 potions / scrolls, jeśli drużyna miała trudną sesję.
- **Nagrody narrracyjne:** przychylność NPC, mapa, tytuł, informacja.

Nie dawaj przedmiotu, który czyni jednego pregena nieśmiertelnym. Nie dawaj przedmiotu, którego nie rozumiesz mechanicznie.

### Handouty

1–3 materiały:

- kontrakt / list,
- fragment mapy,
- rymowanka / hasło,
- rachunek / pokwitowanie,
- strona dziennika.

Handout ma jedną wyraźną funkcję: informować, zmuszać do wyboru, albo budować nastrój. Jeśli nie robi żadnej z tych rzeczy, wytnij.

## Wersja do druku

Finalny PDF ma być gotowy do druku od razu, bez ręcznego poprawiania:

- **Białe tło stron.** Żadnych pełnostronicowych tint, gradientów ani ciemnych okładek — to oszczędza toner i czas druku.
- **Okładka ascetyczna.** Biała, cienka ramka, tytuł, podtytuł, meta, delikatny ornament. Bez dużych ciemnych plam.
- **Strona tytułowa lekka.** Tytuł, meta, logline, dwie krótkie noty, spis treści, kolofon. Bez siatki boxów i listy „co przygotować”.
- **Jasne nagłówki tabel.** `th` na jasnym tle z ciemnym tekstem; zebra bardzo delikatna.
- **Wyraźny oddech wokół tabel.** `margin: 4.5mm 0 5mm` — tabela nie może dotykać akapitu ani nagłówka.
- **Diagramy w kolumnie.** `.flow` to siatka 2×2 wewnątrz kolumny; bez `column-span: all`, bo Chrome potrafi przenieść cały blok kolumn i zostawić puste miejsce.
- **Mapy poza kolumnami.** `.map-figure` umieszczaj w osobnym bloku/sekcji, nie w `.columns`; nie używaj `column-span: all` na mapach.
- **Boksy** (Czytaj na głos, DM, skarb, skalowanie) mogą mieć delikatne obramowanie, ale białe tło.
- **Handouty** na białym papierze; bez cieni i pełnych tint.

## Rytm sesji (4 godziny)

| Czas | Scena | Cel |
|---|---|---|
| 0:00–0:20 | Otwarcie | zaczepka, wybór drogi, pierwsze wrażenie |
| 0:20–1:10 | Scena 1 | śledztwo / eksploracja / pierwsza potyczka |
| 1:10–1:20 | Przerwa / krótki odpoczynek | oddech, decyzja |
| 1:20–2:30 | Scena 2 | główny konflikt, mapa 2, wybór |
| 2:30–2:40 | Krótki odpoczynek | zasoby, plan |
| 2:40–3:40 | Scena 3 / finał | boss, rytuał, wybór |
| 3:40–4:00 | Zakończenie | konsekwencje, nagrody, epilog |

Wersja 3-godzinna: pomiń jedną potyczkę i jedną scenę śledczą. Wersja 5-godzinna: dodaj scenę z NPC i komplikację z tabeli.

## Skalowanie

Dla 3 graczy:

- usuń 1–2 miniony,
- obniż HP bossa o 20–25%,
- daj dodatkowy przedmiot konsumowalny,
- skróć zegar o 1 krok, jeśli drużyna jest wolna.

Dla 5 graczy:

- dodaj 1–2 miniony,
- podnieś HP bossa o 20–30%,
- dodaj jedną przeszkodę terenową,
- nie podnoś AC — to wydłuża walkę bez emocji.

Dla poziomu ±1:

- zmień liczbę potworów, nie ich CR,
- dostosuj DC o ±2,
- dodaj/usuń legendarną akcję,
- zmień nagrodę, nie strukturę.

## Checklista formatu

- [ ] Okładka ma tytuł, podtytuł, poziom, drużynę, czas.
- [ ] Strona tytułowa ma logline, filary, bezpieczeństwo, spis treści.
- [ ] Tło ma trzy akapity i jedną „prawdę za sceną”.
- [ ] Są 3 zaczepki.
- [ ] Jest zegar 4–6 kroków.
- [ ] Obsada ma 3–5 NPC z pragnieniem i sekretem.
- [ ] Każda scena ma cel, konflikt i wybór.
- [ ] Każda walka ma taktykę, terrain, skalowanie i alternatywę.
- [ ] Każda wskazówka występuje w trzech miejscach.
- [ ] Finał ma fazy, słabość i 2+ rozwiązania.
- [ ] Zakończenie ma 2–3 warianty i konsekwencje.
- [ ] Jest 1 przedmiot magiczny i tabela skarbów.
- [ ] Jest 2–4 statblocki.
- [ ] Jest 6–8 tabel losowych.
- [ ] Jest 1–2 handouty.
- [ ] Jest 5 pregenów i ich karty.
- [ ] Jest ściąga DM.
