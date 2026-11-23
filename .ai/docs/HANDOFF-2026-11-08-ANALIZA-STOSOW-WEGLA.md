# HANDOFF-2026-11-08 — ANALIZA BŁĘDU „STOSY WĘGLA PO 5 SZTUK"

Analiza zlecona na podstawie `.ai/docs/HANDOFF-2026-11-01-BUG-STOSOW-WEGLA.md`.
**Nic nie zmieniono w kodzie ani w danych** — to dokument śledczy + plan weryfikacji.

---

## 1. Streszczenie

Objaw: wokół budynków, przy stawianiu planu budowy i na nowych mapach pojawiają się
sterty węgla po 5 sztuk.

Ustalenia o najwyższej pewności:

1. **„Po 5 sztuk" nie jest wartością z moda.** `LogicMaximumValency 5` mają *wszystkie*
   waniliowe sterty (`wood pile 01`, `clay pile 01`, `stone pile 01`, `iron ore pile 01`).
   5 = jedna pełna sterta = jeden ładunek tragarza. Objaw trzeba czytać jako
   „pełna sterta węgla", nie „specjalna wartość z naszych danych".
2. **`landscape_good_map.ini` (`88 = 66`) NIE jest tooltipem.** Tablica `0x510C60` jest
   używana w 15 miejscach w logice gry (m.in. mapowanie zawartości pola na dobro,
   `FUN_0042DB76(budynek, dobro)`, rysowanie sprite'a). Komentarz `(tooltip)` w logu
   hooka jest **błędny**. To nie znaczy, że wpis tworzy sterty — znaczy, że bez niego
   sterta węgla jest dla silnika „pustym krajobrazem".
3. **Zapis `revmap[66]` jest realnym przepełnieniem** (66 wpisów, `+0x37C..+0x483`);
   `logicstock 66` pisze w `+0x484` = licznik `logicproduction`. Skutek: uszkodzona
   lista/prodmapa produkcji. **Konsument tej listy jest tylko jeden i jest UI-owy**
   (`FUN_004C23D8` — okno „które budynki produkują dobro X"). To *nie* jest przyczyna stert.
4. **Dane krajobrazu węgla są poprawne** i 1:1 odwzorowują wanilię: `landscapetypes.cif`
   typ 88 = kopia wzorca typów 14/17/19/20 (`maximumValency 6`, `transition 3 88 2 -1 66`,
   `transition 4 88 2 +1 0`), `landscapes.cif` ma **dokładnie jeden** obiekt `LogicType 88`
   (`coal pile 01`). Nie ma już duplikatu nazwy ani sieroty typu 19 z 2026-10-31.
5. **Log nie pokazuje ani jednego nieudanego zapisu do magazynu** (`[g431F37] -> slot=-1`
   nie wystąpiło nigdy; tylko `slot=49` i `slot=1`). Czyli w tej sesji węgiel trafiał
   wyłącznie do budynków, które go deklarują (HQ, stock 00/01/02, smolarnia).
   Hipoteza „upuszczanie, bo budynek nie przyjmuje" **nie jest potwierdzona logiem**.
6. **Nowy, niezbadany trop techniczny** (patrz §4): `landscapetype` z rekordu dobra jest
   przy starcie zamieniany na indeks do rejestru typów krajobrazu funkcją `FUN_0047FEF0`,
   **bez sprawdzenia wyniku `-1`**.

Wniosek roboczy: przyczyną jest **ścieżka „uwolnienia dobra na mapę"**, która dla węgla
używa `landscapeToStore 88` — a nie tablica `0x510C60` ani `logicstock`. Do rozstrzygnięcia
zostały 2 kandydaty (§5) i jest na to tania macierz eksperymentów (§6).

---

## 2. Fałszywy trop: bisect z 2026-11-01

W `HANDOFF-2026-11-01-BUG-STOSOW-WEGLA.md` napisano, że bug występuje już na `e6903a3`,
więc „nie jest spowodowany moimi zmianami". To **nie wyklucza zmian z 2026-10-30/31**:

```
4e58e0d  2026-11-01 21:05  Rejestr dobr modowanych w INI (koniec zaszytego GOOD_COAL)
e6903a3  2026-10-31 11:52  Wegiel: naprawa stackowania stert (zdublowana nazwa obiektu)
```

`e6903a3` to **commit naprawiający** prace z 2026-10-30 (własna grafika węgla,
`landscapetype 88`, `coal pile 01`). Oba commity zawierają więc cały krajobraz węgla.
Bisect porównuje „rejestr INI" vs „bez rejestru INI" — a nie „z krajobrazem węgla"
vs „bez krajobrazu węgla". **Zmiany z 30–31.10 pozostają pełnoprawnym podejrzanym.**

Dodatkowo dane gry (`Data/`, `CN.PLMOD/`) są poza gitem, więc `git checkout` nie
przywraca stanu danych — bisect na `main.cpp` nie może wykluczyć danych.

---

## 3. Co jest potwierdzone w silniku (dowody)

### 3.1 Układ rekordu dobra (`goodtypes.ini`, stride `0xD0`, baza `0x511420`)

Odczytane z parsera `FUN_0041592E` (tabela słów kluczowych budowana pod `0x511428`),
handler-y w `0x415C00-0x415E1C`:

| Offset | Pole | Adres handlera |
|---|---|---|
| `+0x20` | `landscapetype` | `0x415CA7` |
| `+0x24` | *(pochodna)* `FUN_0047FEF0(landscapetype, 1)` | `0x415EA7` (pętla `0x415E8A`) |
| `+0x28` | `weaponType` (tylko gdy 0) | `0x415DA4` |
| `+0x2C` | `armorType` (tylko gdy 0) | `0x415C77` |
| `+0x30` | `isInputGoodFlag` | `0x415DBE` |
| `+0x31` | `isProducedInHouseFlag` | `0x415DD3` |
| `+0x32` | `isProducedOnMapFlag` | `0x415DA9` |
| `+0x33` | `isBioLandscapeFlag` | `0x415D1B` |
| `+0x34` | `landscapeToHarvest` | `0x415D33` |
| `+0x38` | `landscapeToPickup` | `0x415E11` |
| `+0x3C` | `landscapeToStore` | `0x415E01` |
| `+0x40` | `atomicForHarvesting` | `0x415C3F` |
| `+0x44` | `atomicForCultivating` | `0x415C52` |

Węgiel (66): `landscapetype 88`, `+0x30=1`, `+0x31=1`, `+0x32=0`, `+0x33=0`
(zgodne z `[good66] flags=0x00000101`), `landscapeToHarvest 18`, `landscapeToPickup 88`,
`landscapeToStore 88`. To **kopia wzorca żelaza** (`iron`, dobro 6: `landscapetype 20`,
`landscapeToHarvest 18`, `landscapeToPickup 19`, `landscapeToStore 20`) z podmienionym
tylko pickup/store na nowy typ 88.

### 3.2 Tablica `0x510C60` — landscapetype → dobro (NIE tooltip)

```
FUN_00412B62:
  0x412B6C  memset(0x510C60, 0, 0x2C0)          ; 176 dwordów
  0x412B86  eax = goodRecord[0] + 0x20
  0x412B89  edx = *eax                          ; = landscapetype
  0x412B8B  table[edx] = ecx                    ; = indeks dobra
  0x412B98  cmp ecx, 0x37 / jle                 ; TYLKO dobra 0..55
```

Dobra 66 pętla **nie obejmuje** → natywnie `table[88] = 0`. Hook `[lgm]` dopisuje 66.
Mylący komentarz `(tooltip)` pochodzi z `cnmod_hook/src/main.cpp` i należy go poprawić.

Konsumenci (`xrefs` na `0x510C60`): `0x412B6C`, `0x412B8B`, `0x41B288`, `0x41B2B0`,
`0x41B500`, `0x4310F8`, `0x435CF4`, `0x436286`, `0x43B758`, `0x43BB4B`, `0x44740C`,
`0x44741E`, `0x452CB4`, `0x462CEE`, `0x4BD28F`.

Najważniejszy: `0x41B288` — rozwiązywanie **zawartości pola mapy na dobro**
(`[esi]=1` → typ krajobrazu `[esi+2]`, walencja `[esi+3]`; `table[typ] == 0` → pole
pomijane). Czyli: bez wpisu `88 = 66` sterta węgla jest dla logiki „niewidoczna".

### 3.3 `revmap[]` — potwierdzone przepełnienie

`house_type` (stride `0x624`): `+0x60` = liczba wpisów `logicstock`, `+0x64` = wpisy 12 B
(`good`, `amount`, `flag`/byte @ `+8`), `+0x37C` = `revmap[]` **66 wpisów** (`-1`),
`+0x484` = licznik `logicproduction`, `+0x488` = lista 20 dóbr, `+0x4D8` = `prodmap[]`.

Parser `logicstock` (`0x41579C-0x4157B8`) robi `revmap[good] = liczba_wpisów`.
Dla `good = 66` pisze w `+0x484`. W `CN.PLMOD\types\houses.ini`:

| idx | debugname | wpisów | `good 66` na slocie |
|---|---|---|---|
| 0 | headquarters | 50 | 49 |
| 6 | stock 00 | 50 | 49 |
| 7 | stock 01 | 50 | 49 |
| 8 | stock 02 | 50 | 49 |
| 56 | work charcoal burner | 2 | 1 |

(`htype` w logach jest 1-based → `htype 1/7/8/9/57` = idx `0/6/7/8/56` — zgodne z logiem.)

Skutek: dla tych 5 typów `+0x484` = 49 (albo 1), co kasuje/rozjeżdża listę
`logicproduction` i `prodmap`. Jedyny konsument `+0x484`/`+0x488` to `FUN_004C23D8`
(okno „gdzie produkowane") → **objaw UI, nie sterty**.

### 3.4 Ścieżka zapisu do magazynu

`FUN_00431B53(budynek, good, amount, frac, flag)`:

```
slot = FUN_00431F37(budynek, good)      ; hookowane jako [g431F37]
if (slot == -1) return 0                ; NIE upuszcza tu
[budynek + slot*4 + 0x118] += amount
[budynek + slot*4 + 0x220] += frac      ; clamp 1000
```

Log: 15 126 wywołań `[g431F37]` dla dobra 66, **wyłącznie** `slot=49` (7 358) i `slot=1`
(7 672). **Zero `-1`.** Czyli w zarejestrowanej sesji silnik nigdy nie próbował włożyć
węgla do budynku bez slotu na węgiel.

`[stockWrite]` (132 linie w logu): `htype=1/7/9 good=66 amount=5 flag=1` (dostawy po 5),
`htype=57 good=66 amount=1 frac=7 flag=0` (produkcja smolarni), `htype=1/7 good=66 amount=0`
(53× — wywołania „znacznikowe", nie zapis ilości).

### 3.5 Krajobraz węgla — dane poprawne

`landscapetypes.cif`:

```
typ 17 stone     : maximumValency 6, transition 3 17 2 -1 3, transition 4 17 2 1 0
typ 19 iron_ore  : maximumValency 6, transition 3 19 2 -1 6, transition 4 19 2 +1 0
typ 20 iron      : maximumValency 6, transition 3 20 2 -1 6, transition 4 20 2 +1 0
typ 88 coal      : maximumValency 6, transition 3 88 2 -1 66, transition 4 88 2 +1 0
```

`landscapes.cif`: `coal pile 01` = `LogicType 88`, `LogicMaximumValency 5`,
`LogicIsWorkable 1`, `logicispileableonmap 1`, grupy `"goods all" "good piles all"
"good piles build"` — dokładnie jak `wood/clay/stone pile 01`. Jeden obiekt na typ 88.

Brak duplikatu nazwy i brak obiektu `LogicType 19` o nazwie „coal…" (naprawione 10-31).

---

## 4. Nowy trop: `+0x24` = indeks rejestru typów krajobrazu

Po wczytaniu `goodtypes.ini` silnik robi dla każdego dobra:

```
0x415E96  eax = [good + 0x20]                    ; landscapetype
0x415E9D  push 1
0x415E9F  push eax
0x415EA0  call 0x47FEF0                          ; (typ, 1)
0x415EA7  [good + 0x24] = eax                    ; BEZ sprawdzenia -1
```

`FUN_0047FEF0` przeszukuje **rejestr typów krajobrazu**:

```
count = [0x568C20], tablica = [0x568C24], wpis 0x8C B
match: [wpis + 0x38] == typ     ; opcjonalnie: przy arg2 != 0 wymaga [wpis + 0x41] == 0
zwraca indeks albo -1 (0x47FF26)
```

Jeśli typ 88 nie jest zarejestrowany w momencie parsowania dóbr, `good66+0x24 = -1`.
Każdy konsument liczący `tablica + idx*0x8C` wyląduje wtedy `0x8C` bajtów **przed**
tablicą i odczyta śmieci jako typ krajobrazu → może utworzyć obiekt krajobrazu
złego typu w pobliżu budynku.

To pierwszy trop, który pasuje do wszystkich trzech objawów jednocześnie
(„wszędzie tam, gdzie silnik tworzy obiekt krajobrazu dla dobra 66").

**Do sprawdzenia jednym logiem:** dopisać do linii `[good66]` w `cnmod_hook` wartości
`+0x20`, `+0x24` oraz wynik `FUN_0047FEF0(88,1)` po wczytaniu dóbr.

---

## 5. Kandydaci na przyczynę (ranking)

**H1 — „uwolnienie ładunku na mapę" używa `landscapeToStore 88`.** (średnio-wysokie)
Każdy ładunek węgla (5 szt.), który nie trafi do magazynu — przerwany transport, przebudowa
budynku przy stawianiu planu, inicjalizacja nowej mapy — jest odkładany jako krajobraz
typu 88 (`+0x3C`). Pełna sterta = 5, bo taki jest `LogicMaximumValency` w wanilii.
Pasuje do „wokół budynków", „przy planie", „na nowej mapie". Brakuje dowodu, że w tej
sesji zdarzały się porzucone ładunki (log tego nie rejestruje).

**H2 — `good66+0x24 = -1` (nierozwiązany typ 88) i tworzenie obiektu ze śmieciowym typem.**
(średnie) Pasuje do wszystkich objawów, tanio sprawdzalne (§4, §6/E0). Wymaga, by rejestr
typów był budowany *po* parsowaniu dóbr albo by typ 88 był z niego wykluczony.

**H3 — inicjalizacja budynku (`logicstock 66`) wyrzuca stan początkowy na mapę.**
(średnie) Tłumaczy „nową mapę" i „plan budowy" najlepiej, ale nie „wokół istniejących
budynków" i nie jest widoczne w logu (`[stockWrite]` kończy się sukcesem).

**H4 — zapis `table[88] = 66` z hooka `[lgm]` sam tworzy sterty.** (niskie)
Wszystkie 15 odwołań do `0x510C60` to odczyty/resolvery; żadne nie tworzy obiektu.
Wpis raczej *umożliwia* rozpoznanie sterty, niż ją tworzy.

**H5 — `revmap[66]` OOB.** (odrzucone jako przyczyna stert) Konsument = `FUN_004C23D8` (UI).

---

## 6. Macierz eksperymentów (każdy ~5 min, po każdym `logs/cnmod_hook.log` na bok)

Wszystko na **kopii** plików, z backupem `*.bak_stosy5_<stamp>` obok (konwencja AGENTS §8).
Gra zamknięta przed podmianą DLL.

| # | Zmiana | Co potwierdza |
|---|---|---|
| **E0** | (diagnostyka) dopisać do `[good66]` wartości `+0x20`, `+0x24`, `FUN_0047FEF0(88,1)` | H2 — jeśli `+0x24 == -1`, przyczyna znaleziona |
| **E1** | `coal pile 01`: `LogicMaximumValency 5 → 1` | czy instancjonowany jest **ten** obiekt (sterty zmienią się z 5 na 1) |
| **E2** | `goodtypes.ini` dobro 66: `landscapeToStore 88 → 19` (typowo stary `iron ore pile`) | H1 — jeśli sterty znikną/zminią się, wina jest po stronie `landscapeToStore` |
| **E3** | `CN.PLMOD\types\landscape_good_map.ini`: zakomentować `88 = 66` | H4 — czy wpis tablicy cokolwiek zmienia (oczekiwane: nie znikną, ale przestaną być „węglem") |
| **E4** | `houses.ini`: zakomentować **wszystkie 5** `logicstock 66` | H3 — nowa mapa / plan budowy |
| **E5** | dobro 66: `landscapetype 88 → 19` (na czas testu) | H2/H3 — czy problem siedzi w nowym typie 88, czy w samym węglu |

Kolejność: **E1 → E0 → E2 → E4 → E3 → E5**. E1 jest najtańszy i najbardziej rozstrzygający.

Interpretacja E1: jeśli przy `LogicMaximumValency 1` nadal pojawiają się sterty po 5,
to znaczy, że sterty **nie** pochodzą z `coal pile 01` i cała gałąź H1/H3 do kosza.

Dodatkowo warto w tej samej sesji zrobić zrzut ekranu sterty **przed** i **po** wejściu
w panel budynku — różnica „znika po kliknięciu" wskazywałaby na artefakt rysowania,
a nie na obiekt w świecie.

---

## 7. Propozycje napraw (dopiero po rozstrzygnięciu §6, bez wdrażania teraz)

1. **`revmap[66]` (niezależnie od stert):** najczystszy minimalny fix to **patch EtapC**
   wycinający zapis `revmap[good]` dla `good >= 66` w parserze `logicstock` (`0x4157xx`),
   bo hook `hook_gate_431f37` i tak obsługuje `good >= 66` własnym skanem.
   Alternatywa (droższa, ryzykowna): rozszerzyć `revmap[]` do 67+ w `house_type`
   (zmiana stride/układu — **nie robić** bez osobnej decyzji).
2. **Komentarz w `cnmod_hook`:** `(tooltip)` przy `[lgm]` jest nieprawdziwy → poprawić opis,
   żeby kolejna sesja nie odrzuciła tego tropu.
3. **Jeśli H1:** `landscapeToStore`/`landscapeToPickup` dla dobra 66 ustawić na typ,
   który nie jest „pełnoprawną stertą" (albo 0 — do sprawdzenia, czy silnik to akceptuje),
   ewentualnie zablokować upuszczanie węgla hookiem (behavior → `cnmod_hook`).
4. **Jeśli H2:** dopilnować, by typ 88 był w rejestrze przed parsowaniem dóbr
   (kolejność ładowania) — to sprawa danych/EtapC, nie hooka.

---

## 8. Ograniczenia tej analizy

- Brak uruchomienia gry w tej sesji → żadna hipoteza nie jest potwierdzona empirycznie.
- Nie zlokalizowano **funkcji tworzącej obiekt krajobrazu** (kandydaci sprawdzeni
  i odrzuceni: `0x48FBE6`/`0x48FC43` = alokacja tablic danych, `0x494F46`/`0x495E1B` =
  rysowanie, `0x4759AD` = inicjalizacja jednostki z dobrem, `DAT_00568CA8` = baza
  tablicy danych obiektów). To główne zadanie na następną sesję, jeśli E1/E2 nie rozstrzygną.
- Log `logs/cnmod_hook.log` obejmuje sesję z 2026-11-01 21:58 (bug obecny), ale nie zawiera
  zdarzeń tworzenia krajobrazu — hooki ich nie obserwują.

---

## 9. Szybka ściąga adresów z tej sesji

| Co | Gdzie |
|---|---|
| Parser dóbr (`goodtypes.ini`) | `FUN_0041592E`, tabela słów `0x511428`, rekord `0xD0` |
| Tablica landscapetype→good | `0x510C60` (176 dwordów, `memset 0x2C0` w `FUN_00412B62`) |
| Pochodna `landscapetype` | `good+0x24 = FUN_0047FEF0(landscapetype, 1)` — **bez kontroli -1** |
| Rejestr typów krajobrazu | `count @0x568C20`, tablica `@0x568C24`, wpis `0x8C`, match `+0x38` |
| Slot dobra w budynku | `FUN_00431F37` (hook `[g431F37]`) |
| Zapis stanu | `FUN_00431B53` (hook `[stockWrite]`) |
| Pobranie dobra z mapy | `FUN_004760BF` — czyta `+0x38`, `+0x34`, `+0x40`, `+0x44`, `+0x48` |
| Lista „kto produkuje dobro" | `FUN_004C23D8` — jedyny konsument `+0x484`/`+0x488` |

---

## 10. Patch diagnostyczny w `cnmod_hook` (wdrozony 2026-11-08)

Cel: rozstrzygnac H2 bez kolejnego slepego RE - odczytac `good66+0x24` i porownac
z wlasna replika `FUN_0047FEF0(landscapetype, 1)`.

Zmiany w `cnmod_hook/src/main.cpp` (tylko log, zero zmian zachowania):

1. Nowe stale adresow/offsetow: `0x511420` + `0xD0` (rekord dobra), `+0x20/+0x24/
   +0x30/+0x34/+0x38/+0x3C`, rejestr typow krajobrazu `count @0x568C20`,
   wsk. tablicy `@0x568C24`, wpis `0x8C`, match `+0x38`.
2. `diag_readable()` - `VirtualQuery` przed kazdym odczytem (brak ryzyka AV,
   gdy rejestr jest jeszcze pusty albo wskaznik sie zmieni).
3. `diag_lt_lookup()` - replika `FUN_0047FEF0(type,1)`: zwraca indeks wpisu,
   `-1` = typu nie ma, `-2` = rejestr pusty/nieczytelny. Probuje `[0x568C24]`
   jako wskaznika, a gdy nieczytelny - samego adresu (bezpiecznik).
4. `diag_good_landscape(tag, good)` - jedna linia logu:
   `[good66] <tag>: landscapetype=88 entry(+0x24)=N lookup=M(base=...) isInput=0x..
   harvest=.. pickup=.. store=..`
5. Wola sie z dwoch miejsc: `[good66]` w bramce `0x431F37` (raz, jak dotad) oraz
   po wypelnieniu tabeli `0x510C60` (max 4 razy, licznik `g_landscapeDiagCalls`).
6. Poprawiona etykieta `[lgm] table[%u] = %u (tooltip)` -> `(landscapetype->good)`
   - to nie jest tooltip, tabela ma 15 xrefow logicznych.

Interpretacja logu:

| `entry(+0x24)` | `lookup` | Wniosek |
|---|---|---|
| `-1` | `-1` | **H2 potwierdzone** - typ 88 nie byl zarejestrowany w chwili parsowania dobr; konsumenci licza `array-0x8C` |
| `>= 0` | `>= 0` | H2 odpada - pole poprawne, szukac dalej w H1/H3 |
| `-1` | `>= 0` | sprzecznosc czasu: rejestr ma typ teraz, ale nie mial przy parsowaniu (kolejnosc ladowania) |
| `>= 0` | `-1` | rejestr zmienil sie po parsowaniu (przeladowanie typow) |

Build: `cnmod_hook\build.bat` - OK (2026-11-08 22:18), DLL skopiowany do roota
(gra byla zamknieta). Weryfikacja binarna: stringi `entry(+0x24)`,
`init_landscape_table`, `landscapetype->good`, `bramka431F37` sa w DLL.

Nastepny krok: uruchomic gre, wywolac bramke dla dobra 66 (smolarnia / HQ),
przyslac `logs/cnmod_hook.log` - interesuja linie `[good66]` i `[lgm]`.
Bez potwierdzenia H2 nie zmieniamy danych ani EtapC.

