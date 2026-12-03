# Goods Mechanism Analysis - CN.PLMOD.exe

> **UWAGA (2026-12-03): częściowo OBALONY.** Sekcje §2.3, §3.2–§3.5, §7, §9 i §10
> opisują model „`tribe_house+8` → potter handler", który **nie jest** ścieżką produkcji
> w tym exe. Obowiązujący model (pracownik + `selgood`, rola `logicproduction` vs
> `logicstock`, bramki runtime) jest w
> [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md). Sekcje oznaczone
> **[OBALONE]** zostawiono wyłącznie jako zapis historii; nie wracać do nich bez nowego dowodu.

## Executive Summary

After extensive reverse engineering, the goods system in CN.PLMOD.exe is **extensible but requires patching at multiple layers**. The engine loads goods from `Data/logic/goodtypes.ini` (override for `goodtypes.cif`), but runtime production and UI loops have hardcoded 66-goods limits that must be patched. Produkcję realizuje **pracownik** (jedno `selgood` na cykl), a `logicproduction` służy tylko do panelu UI — pełny, zweryfikowany model jest w [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md).

---

## 1. Data Layer - Goods Definition

### 1.1 File Format
- **Source**: `Data/logic/goodtypes.ini` (overrides `goodtypes.cif`)
- **Format**: `<CULTURES_CIF_BEGIN><03FD><NNNNNNNN>` header + `[goodtype]` blocks + `<CULTURES_CIF_END>`
- **Encoding**: CP1250, CRLF
- **Transform**: `%01%goodtype` → `[goodtype]`, `%02%` stripped

### 1.2 Good Record Structure (stride 0xD0)
| Offset | Field | Description |
|--------|-------|-------------|
| +0x00 | name | string (e.g., "coal") |
| +0x20 | landscapetype | terrain type for map generation |
| +0x30 | isProducedOnMapFlag | 1 = generated on map |
| +0x31 | isProducedInHouseFlag | 1 = produced in buildings |
| +0x32 | isBioLandscapeFlag | 1 = biological |
| +0x50 | 4 | liczba **wystąpień** `productionInputGoods` (z powtórzeniami) |
| +0x54 | 4 | liczba **różnych** dóbr wejściowych |
| +0x58 | 4×n | lista różnych dóbr wejściowych |
| +0x80 | 4×n | wymagana ilość każdego z dóbr `+0x58` |
| +0xA8 | 4×m | lista wystąpień (używana przy zużyciu w `0x4689xx`) |

### 1.3 Loader (VA 0x41592E)
- Alloc: `mov esi, 0x35A0` → patched to 0x6730 (127 goods)
- Validator: `cmp eax, 0x42; jge` → patched to 0x7F
- **Record index = good type** (type 66 → record 66)

---

## 2. Runtime Data Structures

### 2.1 Global House Type Table
- Base: `[0x5113A0]`
- Stride: 0x624 bytes
- Extended count: 127 (validator 0x37→0x7F)

### 2.2 House Record Layout (0x624 bytes)
| Offset | Size | Description |
|--------|------|-------------|
| +0x60 | 4 | stock entry count (max **66**, parser @ `0x41575C`) |
| +0x64 | 12*66 | stock entries {good, qty, flag}; `flag 0` = output slot, `flag 1` = input slot |
| +0x37C | **127 B** | stock reverse map (good → slot), **byte map since S1** (`0xFF` = none) |
| +0x484 | 4 | production count (max 20) |
| +0x488 | 4*20 | production list (good IDs) — read **only** by UI panel `0x4C227C` |
| +0x4D8 | **127 B** | production reverse map (good → list index), **byte map since S1** — written, never read |
| +0x8 | 4 | „output good” written by logicproduction patch (`0x415843`); used only by hardcoded htype 38/39 paths — **not** the general production path |

### 2.3 Tribe House Array (per tribe) — **[OBALONE]**
- Base: `[0x510BE0]`, stride 0x54C
- Teza „`+0x8` = output good czytany przez potter handler dla job 56" jest **fałszywa**.
  Jaskinia `0x30D4F`/`0xF2340`, która to implementowała, została **usunięta 2026-10-21**
  (powód: crash `0xC000001D`; wpis w `patches_ext.h`). Produkcję realizuje pracownik
  przez `selgood` — patrz [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md) §4.

### 2.4 Critical Collisions for Good 66 — **nieaktualne od S1**
Po S1 `revmap` (`+0x37C`) i `prodmap` (`+0x4D8`) są mapami **bajtowymi 127**, więc
kolizje z `+0x484` (przy wpisie 66) i `+0x5E0` zniknęły. Układ sprawdza
`.ai/scripts/test_phase2_s1_layout.py`.

---

## 3. Production Pipeline

### 3.1 Loader Phase (houses.ini parsing) — aktualne
```
logicproduction 66
  → house+0x488[count] = 66
  → house+0x4D8[66] = count      (mapa zapisywana, nigdzie nie czytana)
  → house+0x484++
  → PATCH 0x15843: house+0x8 = 66  (używane tylko przez gałęzie htype 38/39)
```
Lista `logicproduction` **nie steruje produkcją** — jest czytana wyłącznie przez panel
(`0x4C227C`). Szczegóły i dowód skanem: [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md) §5.

### 3.2 Build Phase (tribe house initialization) — **[OBALONE]**
Jaskinia kopiująca `global_house+8 → tribe_house+8` została **usunięta 2026-10-21**
(crash `0xC000001D`). Nie ma takiej ścieżki w działającym DLL.

### 3.3 Runtime Production Loop (VA 0x4C23D8) — **[OBALONE]**
To nie jest pętla produkcji. `0x4C23D8` leży w metodzie panelu `0x4C227C`
(vtable `0x4F7504`, obiekt `0x4F74F8`) i rysuje listę pozycji produkcji. Brak `call`
z pętli gry do tej metody; jedyny odczyt `house_type+0x484/0x488`.

### 3.4 Job Dispatcher (VA 0x46BD2F) — poprawione
```
switch (job - 1):
  case 0..0x2E → tabela 0x46BEBE
  domyślnie (>0x2E): 0x46BE1B
```
`job 56` nie trafia do `0x46E1BE`. Patch `0x6BD36` kieruje zawody >47 do gałęzi
case 7 = `0x46BDC1`, a ta wywołuje **`0x473695`** — czyli normalny tick produkcji
(bramka `0x42DA65`, slot wyjściowy `0x4316F3`, miejsce `0x431DDF`, `selgood`).
Zawody 11–21, 19–21 itd. wchodzą tą samą gałęzią.

### 3.5 „Potter Handler" (VA 0x46E1BE) — **[OBALONE]**
`0x46E1BE` nie jest handlerem produkcji job 56. Nie ma tu odczytu
`output_good = tribe_house+8`. Wyjście produkcji pochodzi z `unit+0x1C` (`selgood`)
i jest dodawane w `0x468BAE` przez `0x431B53(bld, selgood, ...)`.

---

## 4. Goods-Table Iteration Loops (all patched)

| VA | RVA | Function | Bound | Status |
|----|-----|----------|-------|--------|
| 0x40B02C | 0xB02C | name search | 0x35A0→0x6730 | ✓ patched |
| 0x415E8E | 0x15E8E | goods init/UI | 0x2CB0 (55) | **CRASH if patched** |
| 0x435CD7 | 0x35CD7 | active goods | 0x35A0→0x6730 | ✓ patched |
| 0x456168 | 0x56168 | production calc | 0x35A0→0x6730 | ✓ patched |
| 0x45FAFA | 0x5FAFA | local arrays | 0x35A0 | **UNSAFE** (stack overflow) |

---

## 5. Loader Guards (all patched)

| VA | RVA | Guard | Patch |
|----|-----|-------|-------|
| 0x415831 | 0x15833 | `cmp eax,0x42` (logicproduction) | 0x42→0x7F |
| 0x4159EF | 0x159F1 | `cmp eax,0x42` (goodtypes) | 0x42→0x7F |
| 0x414292 | 0x14292 | `cmp edi,0x42` (toProduceGoodNeedHouse) | 0x42→0x7F |

---

## 6. Data Files

| File | Purpose |
|------|---------|
| `Data/logic/goodtypes.ini` | 66 goods (1-66), good 66 = coal |
| `Data/logic/jobtypes.ini` | 57 jobs, job 56 = Smolarz |
| `Data/logic/vehicletypes.ini` | vehicle types |
| `Data/text/pol/strings/gameobjects/goods.ini` | good 66 name = "Węgiel" |

### houses.ini - Smolarz (logictype 57)
```ini
[logichousetype]
debugname "work charcoal burner"
logictype 57
logicmaintype 3
logicworker 56 1
logicstock 5 1 1        ; input: wood (good 5)
logicproduction 66      ; output: coal (good 66)
logicstock 66 15 0      ; output stock: coal, cap 15
debugcolor 0 0 100
```

### houses.ini - Storehouse (logictype 1)
```ini
logicstock 66 150 0     ; coal storage in HQ
```

### tribetypes.ini (per tribe, 5 tribes)
```
allowgood 66
allowhouse 57
jobEnablesGood 56 66
jobDefaultGood 56 66
toProduceGoodNeedHouse 66 57
```

---

## 6. Patch Summary (stan 2026-12-03: **889 wpisów** w `patches_ext.h`)

### Critical Patches for Good 66 / Job 56
| RVA | Patch | Purpose / status |
|-----|-------|------------------|
| 0x15833 | 0x42→0x7F | logicproduction good guard (S1: `0x7F`) |
| 0x159F1 | 0x42→0x7F | goodtypes validator |
| 0x14292 | 0x42→0x7F | toProduceGoodNeedHouse guard |
| 0x0B02C | 0x35A0→0x6730 | name search loop |
| 0x35CD7 | 0x35A0→0x6730 | active goods loop |
| 0x56168 | 0x35A0→0x6730 | production calc loop |
| 0x15843 | `mov [esi+8],eax` | logicproduction zapisuje do `house_type+0x8`; realnie używane tylko przez htype 38/39 — **nie inicjuje ścieżki produkcji** |
| 0x5C6FC | `mov al,1` | force actor flag pass (job 56 deposit) — **aktywny** |
| 0x6BD36 | dispatcher fix | job >47 → gałąź case 7 `0x46BDC1` → `0x473695` (tick produkcji), **nie** potter handler |
| ~~0x30D4F~~ | ~~JMP to cave~~ | **USUNIĘTE 2026-10-21** (crash `0xC000001D`) |
| ~~0xF2340..~~ | ~~cave code~~ | **USUNIĘTE 2026-10-21** (8 wpisów) |

---

## 7. Root Cause Analysis - Why Coal Still Didn't Work — **[OBALONE]**

Diagnoza „brak inicjalizacji `tribe_house+8`" była **błędna**. Przyczyna działania węgla 66
jest inna i potwierdzona logiem:

- produkcję wykonuje **pracownik** (job 56), nie budynek;
- wybór dobra to `unit+0x1C` (`selgood`), ustawiany przez `0x44A0D9` (domyślne
  `jobDefaultGood 56 66`, fallback z `jobEnablesGood`);
- zakończenie cyklu `0x468BAE` dodaje **`selgood`** do magazynu przez
  `0x431B53(bld, selgood, ...)`;
- slot `logicstock 66 15 0` (flag 0) jest warunkiem przejścia bramki `0x4316F3`.

Ścieżka „tribe_house+8 → potter handler" nie istnieje w tym exe. Dokładny model:
[`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md) §4. Jaskinia `0xF2340`
została usunięta 2026-10-21 (crash), a patch `0x15843` pozostał jako zapis do
`house_type+0x8` używany wyłącznie przez gałęzie htype 38/39.

---

## 8. Verification Checklist (model obowiązujący od 2026-12-03)

If coal still doesn't work, check in order:

1. **Game launches without crash** ✓
2. **Smolarz hut builds** (job 56, logictype 57) ✓
3. **Building info panel shows "Węgiel"**
   - Requires: `logicproduction 66` (tylko UI) + `goodtypes.ini` loaded
4. **HQ storage UI shows coal**
   - Requires: storehouse has `logicstock 66 150 0`, goods-table loops patched
5. **Smolarz consumes wood**
   - Requires: `logicstock 5 1 1` (flag 1 = input), recipe `productionInputGoods 5`
6. **Smolarz produces coal**
   - Requires: `selgood = 66` (`0x44A0D9`; `jobDefaultGood 56 66`) oraz przejście
     bramki `0x42DA65` (can_produce + jobEnablesGood + slot wyjściowy `logicstock 66 15 0`)
7. **Coal accumulates in Smolarz output stock**
   - Requires: `logicstock 66 15 0` (flag 0 = output) + miejsce w magazynie (`0x431DDF`)
8. **Coal accumulates in HQ stockpile**
   - Requires: storehouse `logicstock 66 150 0`; transport robi tragarz HQ
     (pętla planisty `0x45FC5A`, patch `0x5FD14`)

---

## 9. If Still Failing - Next Investigation Targets — **[OBALONE / zastąpione]**

| Stary trop | Status |
|---|---|
| 9.1 „Potter handler 0x46E1BE hardkoduje dobro 24" | **Obalone** — `0x46E1BE` nie jest handlerem produkcji; job 56 wchodzi przez `0x46BDC1 → 0x473695` |
| 9.2 Kolizja `prodmap` przy `+0x5E0` | **Nieaktualne od S1** — `prodmap` jest mapą bajtową 127 (`+0x4D8..+0x556`) |
| 9.3 Mapa `toProduceGoodNeedHouse` (66 wpisów) | Nadal osobny temat AI/planowania budowy; **nie** wpływa na samą produkcję |
| 9.4 Pętla dóbr `0x415E8E` | Zmapowana i obsłużona patchem `0x15EB2` (`0x66F0`); nie jest pętlą produkcji |
| 9.5 Dystrybucja do skarbca plemienia | Realizowana przez tragarzy; dla 66 potwierdzona logiem `[stockWrite] htype=1 good=66 +1` |

Aktualne otwarte pytania i kryteria ich rozstrzygnięcia:
[`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md) §10.

---

## 10. Conclusion (skorygowana 2026-12-03)

System dóbr jest rozszerzalny, ale działa inaczej, niż zakładał pierwotny dokument:

1. **Dane** — `goodtypes.ini` (dobro ≤ 126), `houses.ini`:
   `logicstock <good> <cap> 0` (slot wyjściowy) + `logicstock <input> <cap> 1`,
   `logicproduction <good>` **tylko dla UI** (max 20),
2. **Limity loaderów** — walidatory `0x7F`, `logicstock` ≤ 66 wpisów, `revmap`/`prodmap`
   jako mapy bajtowe 127 (S1),
3. **Pętle runtime** — trzy bezpieczne pętle dóbr rozszerzone; `0x415E8E` obsłużona
   patchem `0x15EB2`; `0x45FAFA` pozostaje niebezpieczna,
4. **Wybór dobra** — `0x44A0D9` (`jobDefaultGood` → `jobEnablesGood`) i bramki
   `0x42DA65` / `0x4316F3` / `0x431DDF`,
5. **Dispatcher** — patch `0x6BD36` kieruje job >47 do `0x46BDC1 → 0x473695`.

Nie ma „inicjalizacji `tribe_house+8`" ani „potter handlera" w ścieżce produkcji.
Aktualny, zweryfikowany model: [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md).