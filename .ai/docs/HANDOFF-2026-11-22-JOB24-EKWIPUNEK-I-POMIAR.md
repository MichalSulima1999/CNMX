# HANDOFF 2026-11-22 — job 24 / węgiel: gałąź ekwipunku, pomiar A/B i cofnięcie wpisu INI

## 1. Wniosek (dwa zdania)

**`jobEnablesGood 24 66` (wdrożone 21.11) jest hipotezą obaloną i szkodliwą** — nie odblokowuje
żadnego transportu, tylko otwiera gałąź ekwipunku (komunikat o zmianie ekwipunku). Tragarz
(job 24) **nosił węgiel już przed tą zmianą**, a węgiel realnie trafia do HQ i magazynów.
Rekomendacja: **cofnąć wpis** z `CN.PLMOD/tribetypes12/tribetypes.ini` (backup obok pliku).

## 2. Dowód A/B z jednego logu (`logs/cnmod_hook.log`, 46 sesji)

Sesje rozdzielone znacznikiem `[cnmod] ===== cnmod_hook.dll Faza 1.6`. Sesja **46**
(linie 2051052–2092464) to test z 21.11 10:32, **po** zmianie INI; sesje 1–45 są **przed** nią.

### 2.1. Bramka `0x42DA65` dla job 24

| sesje | `[gate 42DA65] job=24` | AL=1 | AL≠1 | `listCount>0` |
|---|---|---|---|---|
| 1–45 (przed wpisem) | **0** | 0 | 0 | 0 |
| 46 (po wpisie) | 1193 | **1193** | 0 | 1193 |

Przykład z sesji 46:

```
[gate 42DA65] unit=1d566180 job=24 good=66 AL=1 listCount=1 list=[66,0,0] \
    canprod[66]=1 jobflag=[0] caller=0044b267
```

- `caller=0044b267` = wnętrze `0x44B226` (przeliczanie statusu dóbr jednostki, pętla po dobrach
  1..66 po patchu `0x004B279`). **To nie jest** ścieżka podnoszenia ani transportu.
- `jobflag=[0]` — flaga „wymaga miejsca pracy" (`pJobs + job*0x88 + 0x83`) nie brała udziału.
- Skutek widoczny w grze: komunikat o zmianie ekwipunku.

**Wniosek:** wpis INI dodał 1193 wywołania bramki w jednej sesji i nic poza tym — nie ma
ani jednego dowodu, że odblokował transport.

### 2.2. Tragarz nosi węgiel — pomiar `[frames]` (hook `0x42CEA6`)

`[frames]` to policzone klatki sprite'a **niesionego** dobra: `ad4 = [unit+0xAD4]`,
`ad0 = [unit+0xAD0]`, `job = [unit+0x18]`.

| sesje | `[frames] job=24 ad4=66` |
|---|---|
| 1–36 | 0 |
| **37–45 (przed wpisem INI)** | **56 940** |
| 46 (po wpisie) | 5 621 |

Przykład (sesja 46, koniec zapisu):

```
[frames] unit=1c1a4dd8 job=24 atomic=5 ad0=66 ad4=66 -> ret=1aa3e1d2 v0=101 v1=299
```

Granica 36→37 pokazuje, że noszenie węgla przez job 24 odblokowało się **wcześniej**,
najpewniej po patchu stride `0x184 → 0x188` z 17.11 (sesje 1–36 mają `[frames]` zainstalowany,
ale zero `ad4=66`). To wymaga potwierdzenia datą sesji — log nie ma znaczników czasu.

### 2.3. Węgiel realnie dociera do budynków — `[stockWrite] good=66`

Liczby na sesję (hook `0x44B910`, tylko `amount > 0`, dobro 66):

| sesja | chata smolarza (htype 57) | HQ (1) | stock 00 (7) | stock 02 (9) |
|---|---|---|---|---|
| 37 | 48 | 168 | 144 | 3 |
| 38 | 39 | 93 | 90 | 2 |
| 39–45 | 1 każda | 8–16 | 6–12 | 2 |
| **46** | **1** | **15** | **12** | **2** |

Czyli: produkcja w chacie smolarza → magazyny i HQ. `[exit]` sesji 46 potwierdza brak błędów:
`bramki: 42DA65=8143 4316F3=38221`, `transport: slot66=0 … act5=281`, brak `crash.txt`.

## 3. Mapowanie `htype` w logach = **indeks bloku `houses.ini` + 1**

Ustalone i sprawdzone na pięciu przypadkach (log ↔ `CN.PLMOD/types/houses.ini`, plik, który
czyta gra wg `0x0050055C`):

| `htype` w logu | blok w `houses.ini` | `debugname` | `logicstock` | dowód |
|---|---|---|---|---|
| 1 | 0 | `headquarters` | 50 wpisów, **66 @ slot 49** | `[g431F37] htype=1 good=66 -> slot=49` |
| 7 | 6 | `stock 00` | 50, **66 @ 49** | `slot=49` |
| 9 | 8 | `stock 02` | 50, **66 @ 49** | `slot=49` |
| 57 | 56 | `work charcoal burner` | 2, **66 @ 1** | `htype=57 good=66 -> slot=1` |
| 31 | 30 | `work smithy 00` | 9, bez 66 | `good=66 -> NOT FOUND` (strażnik działa) |
| 14 | 13 | `work bakery 00` | `[1,11,19]` | `slot=2`, `good=19` |
| 16 | 15 | `work brewery` | m.in. woda | `[act5] htype=16 -> ad0=1` (woda) |

Uwaga: `slot=49` dla węgla w HQ/magazynie **jest poprawny** — to ostatni wpis `logicstock`
tych typów. `revmap[]` (66 wpisów) nie bierze w tym udziału; mapowanie idzie przez strażnik
`hook_gate_431f37` (skan `logicstock`).

## 4. Gałąź ekwipunku — pełny opis (na życzenie użytkownika, 21.11)

Wywołanie komendy gracza na obiekcie/ośrodku (`0x435554`, „wskaż przedmiot"):

```
0x435C1A  →  0x47FE3A(obj)                  ; typ obiektu
0x435C90  pętla idx = 0 .. 65:
             can_produce[idx]  (unit+0x195+idx)
             idx != [unit+0x1C]             ; nie to, co już wybrane
             0x42DA65(unit, idx)            ; bramka „zawód obsługuje dobro"
             [0x511420 + idx*0xD0 + 0x34] == *obj   ; typ obiektu = typ dobra
           trafienie → 0x435CC8 → 0x435D48:
             opcode 0x16                    ; „załóż do ekwipunku"
             + opcode 0x11 gdy [unit+0xB34] == -1   ; (brak budynku pracy)
             zwrot 0x19
```

To **jedyny** powód, dla którego wpis `jobEnablesGood 24 66` zmienił zachowanie w grze:
tragarz ma teraz węgiel „na liście zawodu", więc wskazanie obiektu „węgiel" daje akcję
„załóż do ekwipunku" zamiast „zanieś".

Fallback bez listy dóbr (`0x435CDD`):

```
0x4407DD(0x1A) → table[objType] (0x510C60) → 0x42DB76(unit, good, 1)
              → kategoria 0x45CBBE → opcode 0x4F/0x50/0x51/0x52/0x53 @ 0x435DFD, status 0x1A
```

Dla dobra 66 kategoria `0x45CBBE(66)` = **5** → opcode `0x53` (transport), nie ekwipunek.
To jest ścieżka poprawna.

## 5. Automat (bez komendy gracza) — stan wiedzy

| Adres | Rola |
|---|---|
| `0x46D265` (act5) | wybór dobra do transportu; `0x45FC5A` (dobro z budynku pracy), fallback skan `1..0x37` **już patchowany** `0x37→0x42` (`0x0006D386`) |
| `0x45C4AC` | `acc=1` (arg≠0), `acc=2` (budynek), `acc=3` (tylko job 5 + `[+0xB28]!=-1`, podniesienie z ziemi) |
| `0x45C59D` | `0x42D7D3(unit)` → budynek docelowy → `acc=4` (na miejscu) / `acc=5` (jedzie) |
| `0x46C822` | wykonanie: `[+0xB34]!=-1`, `[+0x1C]`, `0x42DA65`; `[+0xACC]`: 3→`0x4760BF`, 4/5→`0x474693`, 6→`0x46C8CB`, 0→`0x46C87E` |
| `0x474693` | wyładunek do budynku: `0x42CFCE` → `[bld+0x2c]==3`, `0x4316F3(bld, good, 0/1)`, `0x43179D`, `0x432D75` |

Pozostałe limity dobra w tych funkcjach są już zdjęte: `0x46D176` i `0x46D07C` (`0x42→0x43`),
`0x35CD7` (pętla dóbr aktywnych `0x35A0→0x6730`), `0x45FAF7` (`0x35A0→0x3670`).

## 6. Co jeszcze warto sprawdzić (z kryterium obalenia)

| Trop | Kryterium obalenia |
|---|---|
| Tragarz „utyka" z węglem w ręku (np. `unit=1c1a4dd8`, `ad0=ad4=66` od linii ~2 067 000 do końca sesji 46) | jeśli `unit+0xACC` w tym stanie = 5 i cel (`0x42D7D3`) nie zmienia się przez > N ticków → blokada w wyborze budynku docelowego |
| `[trans] Brak wolnego miejsca w wpisie typu 88 dla przejść` (1 raz w całym logu) | jeśli po zwiększeniu limitu przejść w `landscapetypes.cif` dla typu 88 komunikat zniknie — to błąd danych, nie transportu |
| `[owner] NULL!` — w sesji 46 `find_owner=1334 (NULL=1334)` | jeśli w sesji z działającym transportem odsetek NULL jest < 100 % → `0x43267F` gubi właściciela tylko dla niektórych typów |
| Brak zużycia węgla (`[exit] stock66: prod#=0 sum=0 \| zuż#=0 sum=0`) | jeśli po dodaniu `coal` jako `logicstock` w budynku produkcyjnym (np. kuźnia 31) `zuż# > 0` — problem jest po stronie konsumentów, nie tragarza |

## 7. Czego NIE zmieniano

`jobDefaultGood 56 66`, `revmap[]`, strażnik `hook_gate_431f37`, nazwy DLL/katalogów/logów,
granica dóbr `66`. Brak commita (decyzja użytkownika 17.11). W tej sesji **nie zmieniono
żadnego pliku gry** — wyłącznie dokumentacja.

## 8. Weryfikacja po cofnięciu wpisu: **tragarz jednak wynosi węgiel**

Stan buildów na 21.11 10:30: `EtapC.dll` 17.11 22:54 (stride `0x188`), `cnmod_hook.dll` 21.11 10:30
(tylko log). Ostatnia sesja logu (46) jest więc **na obecnym buildzie**.

### 8.1. Pełny łańcuch w sesji 46

| linia | zdarzenie |
|---|---|
| 2057027 | `[act5] WEJSCIE unit=1c1a4dd8 job=24 b34=71 htype=57` (tragarz **przypisany do chaty**) |
| 2057033 | `[g431DDF] htype=57 good=66 stock=74 field0=15 req=75 -> 0 caller=0046d35f` |
| 2057042 | `[ed3a] unit=1c1a4dd8 job=24 good=66 -> 171796993` |
| 2057045 | `[act5] WYJSCIE unit=1c1a4dd8 acc=5 ad0=66` ← **wybrał węgiel** |
| 2057186 | `[stockWrite] htype=57 good=66 amount=-1` ← **zabrane z chaty** |
| 2066401 | `[stockWrite] htype=1 good=66 amount=+1` ← **dowiezione do HQ** |
| 2064186 | `[stockWrite] htype=57 good=66 amount=+2` ← produkcja ruszyła dalej |

W sesji 46 są **3 takie cykle**: `2057186`, `2065188`, `2086592` (`-1` w chacie) i 3 dowozy
do HQ (`2052931`, `2066401`, `2081821` — `+1`). Dwa z nich to tragarz (`[ed3a] job=24`),
reszta smolarz. `[frames] job=24 ad4=66` = 5 621 klatek w tej sesji.

### 8.2. Skąd to działa — `0x46D265`, gałąź 2 (już rozszerzona na dobro 66)

`0x45FC5A` (pierwsza próba) ma w gałęzi B (`[bld+0x2c]==3`) pętlę **1..55** — węgla nie widzi.
Ale `0x46D265` po niepowodzeniu robi **własną pętlę** `0x46D31B..0x46D38A`:

```
if 0x42C6F0(unit) and [bld+0x2c]==3 and 0x4316E0(bld)==3:
    for good = 1 .. 0x37   ← patch 0x0006D386 już zmienia 0x37 -> 0x42 (66)
        0x4316F3(bld, good, 1)   ← 1 gdy slot logicstock ma flagę 0 (produkt, nie surowiec)
        ...
```

- `0x4316E0(bld)` = `[house_type+0]` = **`logicmaintype`** (`3` = budynek pracy). Chata smolarza
  ma `logicmaintype 3`, więc warunek przechodzi.
- `0x4316F3(bld, 66, 1)` → `1` (log: `htype=57 good=66 flag=1 -> 1`, 94 ×) — bo `logicstock 66 15 0`
  ma flagę `0` (produkt). Drewno (`logicstock 5 1 1`, flaga 1) jest poprawnie pomijane.
- Dlatego gałąź 2 **już obsługuje węgiel** — patch `0x45FD14` (55 → 66) **nie jest potrzebny**,
  żeby tragarz wziął węgiel; gałąź B i tak nie decyduje o węglu.

### 8.3. Kiedy tragarz **nie** weźmie węgla

| warunek | skutek | dowód |
|---|---|---|
| tragarz **nie jest przypisany** do chaty (`b34` ≠ chata) | `0x46D265` patrzy tylko na `[unit+0xB34]` — cudzego budynku nie obsługuje | `[act5] job=24`: htype 1 → 322, 7 → 287, 31 → 231, **57 → 16** |
| `[bld+0x2c] != 3` (produkcja niezakończona) | gałąź 2 pominięta → `0x46D3DC` (`[+0x36c]=3`), brak wyboru dobra | brak `[ed3a] good=66` w tym momencie |
| tragarz niesie już coś (`[unit+0xAD4] != 0`) | `0x444C6E` — najpierw donieś | `[act5]` z `ad4≠0` |

Czyli objaw „tylko smolarz wynosi węgiel" odpowiada sytuacji, w której **w chacie nie ma
tragarza** (slot `logicworker 24 1` jest wolny). Smolarz robi to sam, bo jego własny cykl pracy
przy pełnym magazynie oddaje produkt.

### 8.4. Czego jeszcze nie wiemy

Czy w scenariuszu użytkownika w chacie **był** tragarz i jaki był `[bld+0x2c]` w chwili, gdy
magazyn był pełny. To wymaga jednej rundy instrumentacji read-only (sekcja 9).

## 9. Instrumentacja 22.11 (build `cnmod_hook.dll` 279 040 B)

Cel: porównać **tę samą decyzję** dla piekarni (htype 14, dobro 19) i chaty smolarza
(htype 57, dobro 66). Wszystko read-only — hooki tylko wołają oryginał i logują.

| sonda | adres | co loguje |
|---|---|---|
| `[fc5a]` | `0x45FC5A` | `job`, `b34`, `htype`, **`bld2c` = `[bld+0x2C]`**, wynik `AL`, **wybrane dobro** |
| `[ee0c]` | `0x45EE0C` | `good`, `htype`, `bld2c`, wynik, `out1` (dobro), `out2` (budynek) |
| `[cmp-gate]` | `0x4316F3` | tylko callery `0x45FCBD` (pętla 1..55) i `0x46D351` (pętla 1..66) |
| `[ed3a]` | `0x45ED3A` | rozszerzone: **każde dobro dla job 24** (nie tylko `≥66`), + `b34`/`htype` |

Limity: `[fc5a]` 800 linii, `[ee0c]` 800, `[cmp-gate]` 1500, `[ed3a]` 1200 na sesję.

### 9.1. Przepis na jedną sesję

1. Gra **zamknięta** przy podmianie DLL (build już skopiował `cnmod_hook.dll` do roota).
2. Stary log można zostawić — nowe linie i tak zaczynają się od `[cnmod] =====`.
3. W grze: **piekarnia** (htype 14) + **chata smolarza** (htype 57), obie blisko HQ,
   **2 tragarzy przypisanych do HQ**, piekarz w piekarni, smolarz w chacie.
4. Poczekać, aż piekarnia ma chleb, a chata węgiel — i **niech poleżą** (nie klikać
   „zabierz"), żeby tragarz z HQ sam podjął decyzję.
5. Zapisać i zamknąć grę.

### 9.2. Kryteria rozstrzygające

| Obserwacja w logu | Wniosek |
|---|---|
| `[fc5a] htype=14 bld2c=3 -> 1 good=19` oraz `[fc5a] htype=57 bld2c=3 -> 0` | gałąź B **wybiera chleb, ale nie węgiel** → winny limit 1..55 (`0x45FD14`) |
| `[fc5a] htype=14 bld2c=3 -> 0` (piekarnia też nic) | gałąź B nie jest w ogóle ścieżką „wynoszenia z produkcji" → szukamy dalej, patch `0x45FD14` **nie** jest rozwiązaniem |
| `[cmp-gate] caller=0x45FCBD htype=57 good=66` (choć raz) | węgiel **jest** w pętli → limit 55 nie jest blokadą, problem gdzie indziej |
| `[ee0c] good=19 -> 1 out1=19` i brak `[ee0c] good=66 -> 1` | ścieżka „jedź po produkt" nie rozpoznaje węgla — analizujemy `0x45EF52` (callback) |

Kryterium obalenia samej instrumentacji: jeśli w logu nie ma **ani jednej** linii `[fc5a]`
przy piekarni z `bld2c=3`, to znaczy że tragarz z HQ w ogóle nie wchodzi w tę funkcję
i trzeba szukać wyżej (`0x46C822` → `acc`).

## 10. Powiązane

- [`HANDOFF-2026-11-21-JOB24-LISTA-DOBR.md`](HANDOFF-2026-11-21-JOB24-LISTA-DOBR.md) — hipoteza
  z 21.11 (tu obalona), backup `tribetypes.ini.bak_job24good_2026-11-21-1030`.
- [`HANDOFF-2026-11-17-STRIDE-0x188.md`](HANDOFF-2026-11-17-STRIDE-0x188.md) — rekord stosów
  `0x184 → 0x188`, prawdopodobna przyczyna odblokowania noszenia węgla.
- [`RE-2026-11-18-TRANSPORT-WEGLA-REAL.md`](RE-2026-11-18-TRANSPORT-WEGLA-REAL.md) — raport główny.
