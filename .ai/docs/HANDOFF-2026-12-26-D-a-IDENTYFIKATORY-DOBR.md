# HANDOFF 2026-12-26 — Etap D / D-a: identyfikatory dóbr 0..126 w edytorach map

## 1. Cel i wynik

Rozszerzenie nakładki `EtapD.dll` o pakiet **D-a (identyfikatory dóbr 0..126)** dla obu edytorów (`Edytor podstawowy.exe` i `Remik's Editor.exe`).

**Wynik:** **WDROŻONE i zweryfikowane w obu edytorach w żywym RAM.**
- `etapd/src/patches.h`: 343 → **349 wpisów** (343 D-f + **6 D-a**), jeden generator `.ai/scripts/gen_editor_df.py` (`--verify` OK, 0 nakładań, 0 rozbieżności).
- `EtapD.dll`: **83 456 B**, SHA256 `54791AF856611F09EA3825CCE8BBADA4E45AFCA13290F34420C0CCD26F9075FA`.
- `launcher_editor.exe`: **44 544 B**, SHA256 `E0FA017561FC85D27FF13C289B4AD95D40E4842BEBDA76E6D5D05F60589816C2`.
- Backup przed podmianą: `G:\Games\CnMod-backups\EtapD_D-a_20261226-205104\`.
- **`EtapC.dll`, `cnmod_hook.dll`, dane gry i WIP `cnmod_hook/src/hooks/hook_category.*` nietknięte.**

## 2. Dowód: identyczność `.text` obu edytorów

| binarka | `.text` VA | `VirtualSize` | `SizeOfRawData` | cave (ogon `.text`) |
|---|---|---|---|---|
| `Edytor podstawowy.exe` | `0x401000` | `0xDD7F4` | `0xDE000` | `0xDE7F4..0xDF000` (2060 B, zera) |
| `Remik's Editor.exe` | `0x401000` | `0xDD7F4` | `0xDE000` | `0xDE7F4..0xDF000` (2060 B, zera) |

Sekcje `.text` obu edytorów są **bajt w bajt identyczne** (`b1 == b2` = `True`).

## 3. Wprowadzone patche (6 nowych wpisów D-a)

| # | VA (RVA, off, size) | przed → po | funkcja / dowód |
|---|---|---|---|
| **E1** | `0x449D8B` (`0x49D8B`, 1, 4 B) | `mov esi, 0x108` → `0x1FC` | `FUN_00449D5B` (`goodgraphics.ini`): alokacja, `memset` i pętla `-1` tablicy ikon `DAT_00513EE8` **66 → 127 dwordów**. Odpowiednik w grze: `0x008A193`. |
| **E1b** *(nowe, crash-fix)* | `0x43CAB2` (`0x3CAB2`, 2, 1 B) | `cmp eax, 0x42` → `0x7F` | `FUN_0043C663` case `0xA`: odczyt `DAT_00513EE8[param_5]`. Przy `0x42` dla dóbr 66..126 ustawia `eax=0` i natychmiast wykonuje `mov ecx, [eax]` (**gwarantowany NULL-deref**). |
| **E2** | `0x449E4B` (`0x49E4B`, 2, 1 B) | `cmp ebx, 0x42` → `0x7F` | `FUN_00449D5B`: guard `logicgood` w `goodgraphics.ini` **0..65 → 0..126**. Odpowiednik w grze: `0x008A254`. |
| **E3a** | `0x47AAC4` (`0x7AAC4`, 1, 4 B) | `mov esi, 0x35A0` → `0x6730` | `FUN_0047AA94` (`goodtypes.ini`): alokacja + `memset` tablicy `DAT_005581A0` **66×0xD0 → 127×0xD0** (`0x6730`). Odpowiednik w grze: `0x001595E`. |
| **E3b** | `0x47AB55` (`0x7AB55`, 2, 1 B) | `cmp eax, 0x42` → `0x7F` | `FUN_0047AA94`: guard id dobra **1..65 → 1..126**. Odpowiednik w grze: `0x00159F1`. |
| **E4** | `0x455E78` (`0x55E78`, 2, 4 B) | `cmp esi, 0x35A0` → `0x6730` | `FUN_00455E54`: rozwiązywacz nazwa→id dobra **66 → 127 rekordów** (`0x35A0→0x6730`). Odpowiednik w grze: `0x000B02C` (uwaga: wcześniejsza wzmianka audytu o `0x3670` dotyczyła tylko 67 rekordów sprzed S2-3). |

*Patch próbowany wcześniej w edytorze?* **Nie** — to pierwsze patche osi dobra w `EtapD`.

## 4. Świadomie pominięte (udokumentowane z dowodem)

Pełny skan referencji `.text` do `0x35A0`, `0x2CB0`, `0x513EE8`, `0x5581A0`, `0x5582B8` wykazał miejsca, których **nie wolno** ruszać w D-a:

| VA | funkcja | powód pominięcia |
|---|---|---|
| `0x474310` | `FUN_004742DF` (`landscapetypes.ini`) | `0x35A0` to `0x58 × 0x9C` (88 typów krajobrazu), **nie** `goodtypes`. |
| `0x4A130A` | `FUN_004A112B` | **Pułapka:** iteruje `allowgood` (`local_14*0x42 + 0x1278`, niepowiększone) i `this + 0x2FC + good*0x10` — przy dobrach ≥ 66 nadpisuje `this + 0x71C`! |
| `0x48AB1C` | `FUN_0048AA81` | Bufory stosowe `local_2a4[66]` / `auStack_19c[69]` bez `cmp == 0x42; break` + używa instancji pojazdu `0x54C` (D-c / S2-2). |
| `0x48AD2F` | `FUN_0048AC78` | Pętla AI `0x2CB0` (1..55) z guardem `cmp 0x42; je`. |
| `0x4A54F6` | `FUN_004A53CE` | Pętla AI `0x2CB0` (1..55). |
| `0x47B98E` | `FUN_0047B958` (`DAT_005582B8`) | Mapa `landscapetype → good` (`cmp ecx, 0x37; jle`, 176 dwordów). Dobra 63/65 mają `landscapetype 1` („void") — podniesienie wymagałoby cave `if (tag >= 2)` jak S4a `0x4F2680`. |
| `0x47B016` | `FUN_0047AFF0` | Rozwiązywanie `landscapetype → ls_idx` (`0x2CB0`); bez `landscapetypes` ≥ 88 bezpiecznie zostawia `ls_idx = -1`. |

## 5. Weryfikacja

1. **`python .ai\scripts\gen_editor_df.py --verify`:** `WYNIK: OK - wszystkie kontrole spelnione` (**349 wpisów**, 0 nakładań, cave `0xDE7F4..0xDF000` zera, weryfikacja że `0x474310` i `0x4A130A` pozostały `0x35A0`).
2. **Build `etapd\build.bat`:** OK, skopiowano `EtapD.dll` + `launcher_editor.exe` do roota.
3. **Test uruchomienia + odczyt żywego RAM (read-only `ReadProcessMemory`):**
   - `edytor.bat podstawowy` → PID `15812`, okno `'Mapa - Edytor map'`, `logs/etapd.log`: **`patches applied: 349/349 ok`**, `MinHook initialized`:
     - `goodtypes_ptr = 0x0258C620`:
       - `good 66: 'coal' landscapetype=88 ls_idx=-1`
       - `good 67: 'tar' landscapetype=91 ls_idx=-1`
       - `good 68..70: 'test68'..'test70' landscapetype=92..94 ls_idx=-1`
       - `good 71, 126: '' landscapetype=0 ls_idx=0` (alokacja 127×`0xD0` bez OOB)
     - `goodgraphics_ptr = 0x09FD7C60`: `populated count=37, max good id=66`, **`slots[66] = 92`**, `slots[67..71] = -1`, `slots[124..126] = -1`.
     - Wszystkie 6 patched sekwencji bajtów potwierdzone w żywym RAM.
   - `edytor.bat remik` → PID `8948`, okno `'Mapa - Edytor map'`, `logs/etapd.log`: **`patches applied: 349/349 ok`**, `MinHook initialized`:
     - `goodtypes_ptr = 0x0273BA48`: identycznie `coal` (66), `tar` (67), `test68..70` (68..70), `71`/`126` czyste.
     - `goodgraphics_ptr = 0x05476E98`: identycznie `populated count=37, max good id=66`, **`slots[66] = 92`**, `slots[124..126] = -1`.
     - Wszystkie 6 patched sekwencji bajtów potwierdzone w żywym RAM.
4. Oba procesy edytorów zamknięte po teście.

## 6. Kryterium obalenia i test ręczny (opcjonalny)

- **Obalenie:** crash przy ładowaniu mapy z dobrami 66..70 (`addgoods "coal" 5` itp.), albo `goodgraphics` / `goodtypes` z `slots[66] == -1` / pustą nazwą dobra 66..70 w RAM.
- W edytorze z D-a nie ma jeszcze pełnej obsługi `logicstock`/`logicproduction` w UI/magazynach (część **D-b** już weszła przez D-f, ale `0x456B1D` limit 66 wpisów został), `tribetypes.ini` (pełne **D-e**), pojazdów (**D-c**) ani `tradeagreement` (**D-d**).

## 7. Następny krok

- **D-e** (pełne `tribetypes.ini`: `jobEnablesGood`/`jobDefaultGood`/`allowgood`/`forbidgood`/wymagania budowy dla dóbr 66+ i zawodu 56), **D-c** (pojazdy `logicgood` + `staticobjects.inc` + etykiety ładunku), **D-d** (`tradeagreement`).
- Równolegle po stronie gry: **S2-4** (wycofanie danych testowych 67..70), test migracji starego zapisu **S2-2**, zaległe testy S1/S4a/S3-B1.
