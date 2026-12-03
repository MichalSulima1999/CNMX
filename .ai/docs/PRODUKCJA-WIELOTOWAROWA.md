# Produkcja wielotowarowa w budynkach — model silnika (CNMX / modkit)

**Data:** 2026-12-03
**Zakres:** analiza `CN.PLMOD.exe` (32-bit, ImageBase `0x400000`) — **bez zmian w kodzie i danych**.
**Cel:** ustalić, jak silnik naprawdę realizuje produkcję, gdy budynek ma kilka `logicproduction`,
i zapisać to jako wiedzę wejściową dla przyszłego modkita (`cnmx-toolkit`).

> Ten dokument **prostuje** stare tropy z [`goods-mechanism-analysis.md`](goods-mechanism-analysis.md)
> §3.2–§3.5, §7 i §10 („tribe_house+8”, „potter handler”, „pętla produkcji `0x4C23D8`”).
> Te fragmenty opisują **obalony** model — patrz §9.

---

## 1. TL;DR (5 faktów)

1. **Produkuje jednostka (pracownik), nie budynek.** Każdy pracownik ma **jedno** `selgood`
   (`unit+0x1C`) i kończy cykl produkcji **jednym** dobrem. Budynek „wielotowarowy” = wiele
   slotów pracowników (`logicworker <job> <n>`), z których każdy wybiera dobro **niezależnie**.
2. **`logicproduction` nie steruje produkcją.** Ta lista (max 20) jest czytana **wyłącznie**
   przez metodę okna/panelu (`0x4C227C`, vtable `0x4F7504`). Mapa `house_type+0x4D8`
   jest zapisywana przez parser i **nigdzie nie czytana**.
3. O tym, czy dobro *może* być produkowane, decydują: `can_produce[good]`
   (scheduler `0x44A98A`), lista `jobEnablesGood` (`0x42DB20`) i slot `logicstock`
   budynku (`0x4316F3`/`0x431F37`).
4. **Przepis (inputy) jest własnością dobra**, nie budynku ani zawodu:
   `goodtypes.ini` → `productionInputGoods` (rekord dobra `+0x50/+0x54/+0x58/+0x80/+0xA8`).
5. **`logicstock` ma twardy limit 66 wpisów** (12 B każdy, `+0x64..+0x37B`). To limit
   strukturalny — nie da się dać jednemu budynkowi slotu na wszystkie 127 dóbr.

---

## 2. Struktury danych

### 2.1 Tabele globalne

| Co | Wskaźnik | Stride | Uwagi |
|---|---|---|---|
| dobra (`good_type`) | `[0x511420]` | `0xD0` | alokacja `0x35A0` → `0x6730` (127 rekordów) |
| typy budynków (`house_type`) | `[0x5113A0]` | `0x624` | licznik `0x37` → `0x7F` |
| instancje budynków (`pBld`) | `[0x510BD0]` | `0x7E0` | `+0x14` = indeks `house_type` |
| plemiona (`pTribe`) | `[0x511200]` | `0x1AE08` | `+0x6740/+0x6820` = timery technologii |

`prodmap` (per plemię × zawód):
`[0x511200] + tribe*0x1AE08 + job*0x400 + 0x6928`

| Offset | Znaczenie |
|---|---|
| `+0x00` / `+0x10` | licznik / lista `jobEnablesJob` |
| `+0x04` / `+0xD8` | licznik / lista `jobEnablesGood` |
| `+0x08` / `+0x1A0` | licznik / lista pomocnicza (kandydaci technologii) |
| `+0x330` | `jobDefaultGood` |

### 2.2 Rekord `house_type` (0x624 B) — tylko pola istotne dla produkcji

| Offset | Rozmiar | Znaczenie |
|---|---|---|
| `+0x08` | 4 | „output good” — ustawiany **patchem** `0x415843` (dla handlerów htype 38/39); nie jest „ostatnim logicproduction” w sensie runtime |
| `+0x60` | 4 | liczba wpisów `logicstock` (max **66**) |
| `+0x64` | 12×66 | wpisy `{good, qty, flag}` |
| `+0x37C` | 127 B | `revmap[good] → slot` — **mapa bajtowa** od S1 (`0xFF` = brak) |
| `+0x38C` / `+0x38D` | 1 B | `revmap[16]` / `revmap[17]` — aliasy dóbr specjalnych 18–22 |
| `+0x484` | 4 | liczba `logicproduction` (max **20**) |
| `+0x488` | 4×20 | lista dóbr `logicproduction` |
| `+0x4D8` | 127 B | mapa `good → indeks logicproduction` (**zapis tylko**, S1: bajtowa) |
| `+0x780/+0x788/+0x790` | 4 | specjalne magazyny dóbr 15/16/17 |
| `+0x794` | 4 | specjalny licznik dla dobra 15 |

Flaga wpisu `logicstock` leży pod `house_type + 0x6C + slot*12`:
`flag = 0` → slot **wyjściowy**, `flag = 1` → slot **wejściowy**.

### 2.3 Rekord dobra (0xD0 B) — przepis produkcji

Parser `goodtypes.ini` (`0x415CAF`) wypełnia dla każdego dobra:

| Offset | Znaczenie |
|---|---|
| `+0x50` | liczba **wystąpień** w `productionInputGoods` (z powtórzeniami) |
| `+0xA8` | lista wystąpień (good ID, z powtórzeniami) — używana do **zużycia** |
| `+0x54` | liczba **różnych** dóbr wejściowych |
| `+0x58` | lista różnych dóbr wejściowych |
| `+0x80` | wymagana ilość dla każdego dobra z `+0x58` |

Przykład: `productionInputGoods 2 5 2` → `+0xA8 = [2,5,2]`, `+0x58 = [2,5]`,
`+0x80 = [2,1]` (dobro 2 ×2, dobro 5 ×1). Powtórzenie liczy się jako ilość.

**To jest przepis produkcji.** Nie ma go w `houses.ini` ani w `jobtypes.ini`.

---

## 3. Parsery danych

### 3.1 `logicstock` (parser @ `0x41575C`)

```
if (ht->stock_count == 0x42) return;         // 0x41575C; finalnie 0x42 = max 66 wpisów
                                               //   (wcześniejszy patch 0x43 nadpisany przez S1)
good = read_int();
if (good > 0x42) return;                     // 0x41578C; imm @0x41578E -> 0x7E (0..126)
qty  = read_int();                           // 0x41578C..0x41578F (max 1000: cmp ebx,0x3E8)
flag = read_int();
e = &ht->stock[ht->stock_count];             // 0x41579C: ht + 0x64 + count*12
e->good = good; e->qty = qty; e->flag = flag;
ht->revmap[good] = ht->stock_count;          // 0x4157B1, patch S1: zapis bajtowy
ht->stock_count++;
```

Konsekwencje:
- **max 66 wpisów** — wpis nr 66 zaczynałby się pod `+0x37C` (czyli w `revmap`).
- dobra 67..126 mają slot, o ile łączna liczba wpisów ≤ 66.
- kolejność wpisów nie ma znaczenia; `revmap` jest mapą `good → slot`.
- **pojemność `qty` jest przycinana do 1000** (`0x415796`: `cmp ebx,0x3E8`).

### 3.2 `logicproduction` (parser @ `0x41581D`)

```
if (ht->prod_count == 0x14) return;          // max 20 (0x41581D)
good = read_int();
if (good >= 0x42) return;                    // 0x415831 (raw); imm @0x415833 -> 0x7F
ht->prod_list[ht->prod_count] = good;        // 0x41583C: ht + 0x488 + count*4
/* PATCH 0x415843: mov [esi+8], eax  — dodatkowy zapis good do house_type+0x8 */
ht->prod_map[good] = ht->prod_count;         // 0x415849; patch S1: zapis bajtowy (cl)
ht->prod_count++;
```

Konsekwencje:
- **max 20 pozycji** — więcej się nie zmieści (i nie jest potrzebne, patrz §5).
- lista i mapa nie wpływają na runtime produkcji.

---

## 4. Ścieżka runtime — kto naprawdę decyduje

### 4.1 Scheduler: `can_produce[good]` (`0x44A98A`)

`0x44A98A(unit)` iteruje listy `prodmap` i dla każdego dobra sprawdza:

1. czy dobro nie było już policzone w tym cyklu (`unit+good+0x15C == 0`),
2. bramki technologiczne `0x42D803` (lub `0x42D848`) i `0x42D97D` (lub `0x42D9A3`)
   oraz `0x42C597() == 2`,
3. tablicę dostępności `allowgood`:
   `byte [0x510BC4 + [unit+0x10]*0x4A80 + [unit+0x14]*0x38 + 0x18 + good] != 0`
   (`0x44AA4D`).

Dopiero wtedy ustawia:

```
unit[0x15C + good] = 1     // „sprawdzone w tym cyklu” (0x44AA5B)
unit[0x195 + good] = 1     // can_produce[good]  (0x44AB37)
// dodatkowo: lokalna lista kandydatów na stosie funkcji (nie pole unit)
```

`can_produce[]` to **latch** — raz ustawione nie jest zerowane bezpośrednio w tym kodzie.
Dobra 0x0F/0x10 (15/16) mają osobne gałęzie (`0x44AB13`–`0x44AB35`).

> **Uwaga:** dokładne znaczenie indeksów `[unit+0x10]`/`[unit+0x14]` w tablicy `0x510BC4`
> nie jest jeszcze potwierdzone (patrz §10). Faktem jest sam **warunek** i to, że bez
> niezerowego bajtu dobro nie dostaje `can_produce`.

### 4.2 Wybór dobra: `0x44A0D9`

```
if (selgood != 0 && !0x42DB20(unit, selgood)) {     // brak dobra na liście zawodu
    unit+0x218 = 0; unit+0x1C = 0; unit+0x38C = 0;
}
if ((selgood == 0 || can_produce[selgood] == 0) && prodmap->jobDefaultGood != 0) {
    if (0x42DA65(unit, prodmap->jobDefaultGood)) {          // prodmap+0x330
        set_selgood(jobDefaultGood);                        // 0x43E09A → 0x43E1B1
    } else {
        for (g in prodmap->jobEnablesGood)                  // lista prodmap+0xD8, licznik prodmap+0x04
            if (0x42DA65(unit, g)) { set_selgood(g); break; }
    }
}
```

**Skutek:** `jobDefaultGood` ma **pierwszeństwo absolutne**. Lista `jobEnablesGood`
jest tylko fallbackiem, do którego gra dochodzi, gdy default nie przejdzie bramki
(brak `can_produce`, brak slotu, brak miejsca w magazynie). To jest bezpośrednia
przyczyna „smolarz zawsze wybiera 66, nigdy 67".

Uwaga: `0x42DB20` (membership w `jobEnablesGood`) jest **osobną, słabszą** bramką niż
`0x42DA65` — samo wyczyszczenie `selgood` przy utracie członkostwa nie gwarantuje,
że AI wybierze inne dobro; wybór nowego dobra wymaga jeszcze `can_produce` i `0x42DA65`.

### 4.3 Bramka dobra: `0x42DA65(unit, good)`

```
if (good == 0) return true;
if (!unit->can_produce[good]) return false;              // unit+0x195+good
if (!0x42DB20(unit, good)) return false;                 // membership w jobEnablesGood
job = unit->job;                                         // unit+0x18
bldIndex = unit->bld;                                    // unit+0xB34
if (bldIndex == -1)                                      // praca bez budynku
    return pJobs[job].f83 == 0;                          // pJobs = [0x511180], stride 0x88
if (pJobs[job].f84 == 0 || pBuilding[bldIndex].maintype == 3) {
    if (0x4316F3(bld, good, 1)) return true;             // slot WYJŚCIOWY (flag 0)
    if (0x4316F3(bld, good, 0)) return true;             // slot WEJŚCIOWY (flag 1)
}
```

`0x42DB20` dodatkowo wymaga `can_produce[good]` i szuka dobra na liście
`prodmap + 0xD8` (licznik `prodmap + 4`).

**Bramka budynku (`0x4316F3`) dla `maintype == 3`:**
- `flag = 1`: prawda, gdy `revmap[good]` istnieje **i** flaga slotu `== 0` (wyjście),
- `flag = 0`: prawda, gdy `revmap[good]` istnieje **i** flaga slotu `!= 0` (wejście).

Dla `maintype != 3` liczy się **samo istnienie slotu** w `revmap` (z wyjątkiem dóbr
15/16/17, które mają twarde pola `+0x780/+0x788/+0x790`).

> **Ważne:** ponieważ bramka to `output || input`, dobro obecne w budynku wyłącznie
> jako **input** też przejdzie `0x42DA65`. Nie wystarczy to jednak do produkcji:
> ścieżka pracy sprawdza dodatkowo slot wyjściowy (§4.4).

### 4.4 Praca i zakończenie cyklu

- `0x473695` (wariant obsługi dla zawodów domowych) sprawdza bramkę `0x42DA65(selgood)`,
  slot wyjściowy (`0x4316F3(bld, selgood, 1)`) i **miejsce w magazynie**
  (`0x431DDF(bld, selgood)` = „ilość w slocie < pojemność”), po czym ustawia
  `unit+0xAD0 = selgood`, `unit+0xACC = 5` i wchodzi w stan pracy (`0x475190`).
- Wejście do budynku (`0x4755F9`) sprawdza przepis **produkowanego dobra**:
  dla każdego dobra z `goodRec+0x58` (count `+0x54`) woła `0x4319D7(bld, good, 0)`
  i porównuje ze stanem z `goodRec+0x80`. Brak surowca → stan „czekaj” (`unit+0x374=0xA`,
  `0x475777`).
- Zakończenie (`0x4689xx` → `0x468BAE`) **najpierw zużywa przepis**, potem dodaje
  wyjście:
  - najpierw `0x431DDF(bld, selgood)` — czy jest miejsce na wyjście (`0x468A20`),
  - zużycie: pętla po `goodRec+0xA8` (count `+0x50`), `0x431B3D(bld, good, -1, 0)`
    (odjęcie 1 sztuki; `0x468A43`–`0x468A5C`),
  - dodanie: `0x431B53(bld, selgood, ilość, frac, 0)` w `0x468BE2` — `frac` to reszta
    z dzielenia ilości przez 10 (`idiv 0xA`).
- Dla `selgood == 57` lub `58` zakończenie ma **osobną gałąź**: zamiast `0x468BAE`
  woła funkcję `0x468A99` (inny atomic: 19 dla dobra 57, 10 dla dobra 58; własny zapis
  przez `0x433A5D`).

**Wniosek:** jeden cykl = jedno `selgood`. Nie ma pętli „wyprodukuj wszystkie
`logicproduction`”.

---

## 5. Co naprawdę robi `logicproduction` (dowód skanem)

Skan całego `.text` (Capstone, `skipdata=True`, `0x401000..0x540000`) po literałach
`+0x484`, `+0x488`, `+0x4D8` daje **wyłącznie**:

| Offset | Miejsce | Rola |
|---|---|---|
| `0x41581D`, `0x415836`, `0x415843`, `0x415850` | parser `logicproduction` | zapis licznika/listy |
| `0x415849` | parser | zapis `prod_map[good]` (bajt od S1) |
| `0x4C23FD` | metoda panelu `0x4C227C` (vtable `0x4F7504`) | **jedyny odczyt** `+0x484`/`+0x488` |

Metoda `0x4C227C` rysuje listę pozycji produkcji i **filtruje je po `logicproduction`**
(`0x4C23D8`–`0x4C2446`: dla każdego wpisu bierze jego `house_type` i sprawdza, czy
wybrane dobro jest na liście `+0x488`). To okno **wyboru/podglądu produkcji** —
nie pętla produkcji.

`house_type+0x4D8` (mapa `good → indeks`) jest **zapisywana i nigdzie nie czytana**
(0 odczytów w całym `.text`). Od S1 jest bajtowa, bo dwordowy zapis dla dobra 66
wchodził w `+0x5E0`.

### Co z tego wynika dla modkita

- Brak wpisu w `logicproduction` **nie blokuje** AI ani silnika — blokuje tylko
  **widoczność pozycji w oknie produkcji** (gracz nie wybierze dobra).
- Dodanie samego `logicproduction 67` **nic nie da** — potrzeba `logicstock 67 ... 0`
  i wpisów w `tribetypes.ini`.
- Mapa `+0x4D8` jest martwa — nie warto jej rozszerzać ani „naprawiać”.

---

## 6. Jak działa waniliowy budynek wielotowarowy

Przykłady z `CN.PLMOD/types/houses.ini`:

| htype | Budynek | `logicproduction` | Pracownicy |
|---|---|---|---|
| 15 | work bakery 01 | 19, 20 | job 20 ×2, job 24 ×1 |
| 17 | work animal farm | 4, 21, 10, 9, 57, 58 | job 16 ×2, job 18 ×2, job 24 ×1 |
| 21 | work pottery 01 | 24, 25, 28 | job 11 ×2, job 8 ×2, job 24 ×1 |
| 28 | work armory 01 | 37, 38, 63 | job 10 ×2, job 8 ×2, job 24 ×1 |

Mechanizm:
1. Każdy slot `logicworker` to osobna jednostka z własnym `selgood`.
2. Dobra dostępne dla danego pracownika wynikają z **jego zawodu**
   (`jobDefaultGood` + `jobEnablesGood`), a nie z listy budynku.
3. Budynek dopuszcza dobro tylko wtedy, gdy ma dla niego **slot `logicstock` flag 0**.
4. `logicproduction` służy do tego, by pozycje pojawiły się w oknie produkcji.

Dlatego zwierzęca farma (6 pozycji, 3 zawody) może produkować kilka dóbr **równolegle**
— ale każde z nich robi inny pracownik. Ten sam pracownik w danej chwili robi **jedno**.

**Fallback, nie menu:** dla job 20 (`jobDefaultGood 20 19`, `jobEnablesGood 20 19 20`)
pierwszy piekarz zawsze wybierze 19; dobro 20 jest wybierane tylko wtedy, gdy 19 nie
przejdzie bramki (np. brak slotu, brak miejsca, brak technologii). Gracz może ustawić
`selgood` ręcznie akcją `0x43C4FB → 0x43E1B1` (walidacja: `0x42DB20`).

---

## 7. Przepis dla modkita: nowe dobro w budynku wielotowarowym

Kolejność ma znaczenie:

1. **`goodtypes.ini`** — rekord dobra `≤ 126`:
   - `productionInputGoods ...` = przepis (powtórzenia = ilość),
   - `isProducedInHouseFlag 1`, `atomicForProduction`, `landscapetype`.
2. **`houses.ini` (producent)**:
   - `logicstock <good> <cap> 0` — **slot wyjściowy** (bez tego produkcja nie ruszy),
   - `logicproduction <good>` — **tylko UI** (max 20 pozycji),
   - `logicstock <input> <cap> 1` — magazyn surowca (jeśli przepis go wymaga).
3. **`tribetypes.ini`** (dla każdego plemienia):
   - `jobEnablesGood <job> <good>` — **warunek konieczny** (`0x42DB20`),
   - `jobDefaultGood <job> <good>` — tylko jeśli to ma być wybór domyślny,
   - `allowgood <good>` — dostępność w tablicy `0x510BC4`,
   - `toProduceGoodNeedHouse <good> <htype>` — jeśli AI ma planować budowę.
4. **Technologia** — `can_produce` ustawia scheduler `0x44A98A` tylko po przejściu
   `0x42D803`/`0x42D97D`/`0x42C597`. Dobro „od startu” musi przechodzić te bramki
   (w praktyce: wpis w odpowiednim poziomie technologii plemienia).
5. **Wiele dóbr w jednym budynku**:
   - dodaj **osobny slot pracownika** (`logicworker <job> <n>`) na każdy równoległy strumień,
   - każdemu slotowi nadaj zawód, którego lista dóbr zawiera właściwe dobro,
   - jeśli dwa strumienie mają ten sam zawód, AI wybierze ten sam default — rozdzielenie
     wymaga ręcznego ustawienia `selgood` (do potwierdzenia testem, §10).

**Czego NIE robić:** nie licz na `logicproduction` jako na „kolejkę produkcji”;
nie czytaj `+0x4D8`; nie zakładaj, że jeden pracownik zrobi dwa dobra w jednym cyklu.

---

## 8. Ograniczenia i pułapki

| # | Ograniczenie | Gdzie | Skutek |
|---|---|---|---|
| 1 | `logicproduction` max **20** | `0x41581D` (`cmp ...,0x14`) | dalsze wpisy ignorowane |
| 2 | `logicstock` max **66 wpisów** | `0x41575C` (`cmp [esi+0x60],0x42`) | 67. wpis wszedłby w `revmap` |
| 3 | dobro `≤ 126` w `logicstock` | `0x41578E` → `0x7E` (S1) | 127+ odrzucone |
| 4 | dobro `< 0x7F` w `logicproduction` | `0x415833` → `0x7F` | 127+ odrzucone |
| 5 | `jobDefaultGood` wygrywa zawsze | `0x44A0D9` | brak rotacji dóbr |
| 6 | slot wyjściowy (`flag 0`) konieczny | `0x4316F3` | samo `logicproduction` nie wystarcza |
| 7 | dobra **15–22** mają twarde gałęzie | `0x4316F3`, `0x431DDF`, `0x4319D7`, `0x431F37` | nie używaj ich do testów wielotowarowości |
| 8 | `revmap` bajtowa od S1 | `+0x37C` | dwordowe odczyty `+0x3BC/+0x3C0` wymagały S1b |
| 9 | `+0x4D8` martwe | cały `.text` | nie ma sensu rozszerzać |
| 10 | przepis jest per dobro | `goodtypes.ini` | ten sam budynek może mieć różne receptury dla różnych dóbr |

Dodatkowo: `logicproduction` i `logicstock` to **osobne listy** — kolejność wpisów
w pliku nie ma znaczenia, ale liczba wpisów `logicstock` jest limitowana.

---

## 9. Obalone tropy (nie wracać bez nowego dowodu)

| Trop | Skąd | Dlaczego obalony |
|---|---|---|
| Pętla produkcji `0x4C23D8` czyta `logicproduction` i produkuje | stary `goods-mechanism-analysis.md` §3.3 | `0x4C23D8` leży w metodzie panelu (`0x4C227C`, vtable `0x4F7504`), rysuje listę; brak jakiegokolwiek call do niej z pętli gry |
| `tribe_house+0x8` = wyjście produkcji; potrzebna jaskinia `0x430D4F` | j.w. §3.2/§7 | jaskinia usunięta 2026-10-21 (komentarz w `patches_ext.h`); model „potter handler czyta tribe_house+8” nie jest ścieżką produkcji |
| Job 56 → „potter handler” (`0x46E1BE`) | j.w. §3.4 | dispatcher `0x46BD2F` obsługuje tylko job 1..47; job 56 nie wchodzi do `0x46E1BE`; zakończenie produkcji potwierdzone hookiem `0x468BAE` (`[prodFinish] selgood=66`) |
| `productionInputGoods` nieistotne / inputy z `jobtypes.ini` | pośrednio | przepis jest w rekordzie **dobra** (`+0x50/+0x54/+0x58/+0x80/+0xA8`) i jest sprawdzany/zużywany w `0x4755F9`/`0x4689xx` |

---

## 10. Otwarte pytania (z kryteriami rozstrzygnięcia)

1. **Czy dwa pracownicy tego samego zawodu mogą mieć różne `selgood` jednocześnie?**
   - Hipoteza: tak (wybór jest per unit), ale AI ustawi oba na default.
   - Test: budynek z `logicworker 20 2`, ręcznie ustawić jednemu 20, drugiemu 19;
     w logu `[prodFinish]` mają pojawić się oba dobra w tej samej sesji.
2. **Dokładne indeksy tablicy `allowgood` `0x510BC4`** (`[unit+0x10]`, `[unit+0x14]`,
   krok `0x4A80`/`0x38`). Hipoteza: gracz/plemię × zawód. Rozstrzygnięcie: odczyt
   tabeli w pamięci dla znanego plemienia i zawodu + porównanie z `allowgood` w INI.
3. **Czy usunięcie `logicproduction 67` zmienia cokolwiek poza UI?**
   - Hipoteza: nie. Test: chata bez `logicproduction 67`, ale z `logicstock 67 15 0`
     i `jobEnablesGood 56 67` → czy AI wyprodukuje 67 (log `[prodFinish] selgood=67`).
4. **Czy `needforgood` (tribetypes.ini) wpływa na produkcję dóbr, czy tylko na
   szkolenie/zawody?** Osobny parser, osobna tabela — do sprawdzenia przy modkicie
   zawodów.

---

## 11. Jak zweryfikować ten dokument (kryteria obalenia)

- **Skan pól:** jeśli znajdziesz odczyt `house_type+0x488` lub `+0x4D8` poza
  `0x4C227C`, teza „`logicproduction` to tylko UI” upada.
- **Skan bramki:** jeśli `0x42DA65`/`0x4316F3` okaże się czytać `+0x4D8` lub `+0x488`,
  teza „slot `logicstock` + lista zawodu wystarczą” upada.
- **Test w grze:** budynek z `logicstock 67 ... 0`, `jobDefaultGood 56 67`
  (bez 66) i `logicproduction 67` powinien wyprodukować 67; log:
  `[prodFinish] selgood=67`, `[stockWrite] htype=<chata> good=67 +N`.
- **Kontrola negatywna:** ten sam budynek **bez** slotu `logicstock 67` nie może
  wyprodukować 67 (mimo `logicproduction 67`).

Skrypt pomocniczy do skanów: `.ai/tmp/re_multi_prod.py` (sesja 2026-12-03).
