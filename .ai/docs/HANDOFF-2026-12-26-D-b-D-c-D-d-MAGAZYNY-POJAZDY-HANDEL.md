# HANDOFF 2026-12-26 — Etap D / D-b, D-c, D-d: magazyny (zamknięcie), pojazdy 0..126, `tradeagreement` 1..126

## 1. Wynik

**Wdrożone i zweryfikowane w żywym RAM obu edytorów (`Edytor podstawowy.exe` i `Remik's Editor.exe`):**

- **D-b (magazyny budynków):** **zamknięte — już pokryte przez D-f.**
  - `revmap` (`0x456804`: `push 0x7F` + `rep stosb` + zapis bajtowy + 4 stuby `movsx`), `logicstock` good guard (`0x456B4D`: `0x7E`), `logicproduction` good guard (`0x456BF2`: `0x7F` + zapis bajtowy) — wszystkie w D-f.
  - `0x456B1D` (`cmp [esi+0x60], 0x42`) **celowo zostaje `0x42`** (66 × 12 = `0x318` B, dokładnie do `revmap` `+0x37C` — ten sam inwariant co `S1` w grze `0x41575F`; w danych `CN.PLMOD\types\houses.ini` max **51** wpisów `logicstock` w `htype 7`).
- **D-c (pojazdy 0..126, 28 nowych wpisów):** `vehicletype` `revmap` bajtowa 127 B + flagi `logicgood` 67..126 w martwej strefie `+0xF7..+0x132` (dokładnie jak S2a + S2-1 w grze), zapis `staticobjects.inc` dla dóbr 0..126, etykiety ładunku pojazdu E9 z guardem max 66 wpisów w `local_39c`.
- **D-d (handel, 2 nowe wpisy):** `tradeagreement` `0x430CF0`/`0x430CFC` (`0x37 → 0x7E`, dobra 1..126).

`etapd/src/patches.h`: 349 → **379 wpisów** (343 D-f + 6 D-a + 28 D-c + 2 D-d).
- `EtapD.dll`: **86 016 B**, SHA256 `FE60A065924DC79AEAF2A64560B4730FDB48B9C381778AB149B7252425F0D96C`
- `launcher_editor.exe`: **44 544 B**, SHA256 `FA4EC1756900FCF997D52D781F25CB07FB0C2332ADF9A468312947778E2CC2FE`
- Backup przed podmianą: `G:\Games\CnMod-backups\EtapD_D-cd_20261226-210406\`
- `EtapC.dll`, `cnmod_hook.dll`, dane gry i WIP `cnmod_hook/src/hooks/hook_category.*` nietknięte.

## 2. Dowód: kompletny skan `vehicletype` (`DAT_00553D70`)

Przeskanowano wszystkie **14 funkcji** referencjonujących `DAT_00553D70` i **42 callery** `FUN_00466145` (`get_vehicletype`):
- **Jedyny** czytelnik `revmap` (`+0x78`, `+0xB8`, `+0xBC`) w całym edytorze to **`FUN_00474A88`** (odpowiednik `FUN_0044B9BD` w grze).
- **Jedyny** czytelnik flag `logicgood` (`+0x2C`) przez `FUN_00466145` to **`FUN_0046A87B` (`0x46AA35`, E7)**.
- `Data\logic\vehicletypes.ini`: typy 1, 2, 3, 4, 6 mają **64 wpisy `logicgood` (max 70)** ≤ 66 ⇒ mieszczą się w instancji pojazdu `0x54C` bez zmiany stride'u `0x54C`!

## 3. Lista zmian D-c / D-d (30 nowych wpisów w `gen_editor_df.py`)

| # | VA | zmiana | opis |
|---|---|---|---|
| **E5** | `0x45FA93` (off 1, 1 B) | `push 0x42 → 0x7F` | `revmap` init 127 B |
| **E5b** | `0x45FA9E` (2 B) | `rep stosd → rep stosb` | wypełnianie bajtowe `0xFF` (`+0x78..+0xF6`) |
| **E6a** | `0x45FCC3` (off 2, 1 B) | `cmp eax, 0x37 → 0x7E` | parser `logicgood` 1..126 |
| **E6b** | `0x45FCCC` (5 B) | `jmp 0x4DE840` | cave `SETFLAG` (`good<=66` → `[esi+eax+0x2c]`, `67..126` → `[esi+eax+0xb4]`) |
| **E6c** | `0x45FCD4` (4 B) | `mov byte [esi+eax+0x78], cl` | zapis bajtowy `revmap` (dokładnie 4 B) |
| **E6d** | `0x474A91` (7 B) | `jmp 0x4DE860 + 2×nop` | cave `REVMAP` (`movsx edx, byte [eax+ecx+0x78]; cmp edx,-1`) |
| **E6e** | `0x474AB3` (6 B) | `call 0x4DE870 + nop` | stub `revmap[17]` (`movsx eax, byte [eax+0x89]; ret`) |
| **E6f** | `0x474ABB` (6 B) | `call 0x4DE880 + nop` | stub `revmap[16]` (`movsx eax, byte [eax+0x88]; ret`) |
| **E7** | `0x46AA70` (off 2, 1 B) | `cmp ebx, 0x37 → 0x7E` | zapis `staticobjects.inc` dla dóbr pojazdu 0..126 |
| **E7b** | `0x46AA35` (5 B) | `jmp 0x4DE890` | cave `CHKFLAG` (`good<=66` → `+0x2c`, `67..126` → `+0xb4`; zachowuje `ZF`) |
| **E9** | `0x44D2E0` (7 B) | `jmp 0x4DE8B0 + 2×nop` | cave `E9GUARD` (pętla 0..126, guard `count < 66` przed zapisem do `local_39c[66]`) |
| **E8a/b** | `0x430CF0`, `0x430CFC` (off 2, 1 B) | `cmp …, 0x37 → 0x7E` | **D-d:** `tradeagreement` dobra 1..126 (`FUN_00430A89`) |

*Patch próbowany wcześniej w edytorze?* **Nie.** Cave'y `0x4DE840..0x4DE8C7` mieszczą się w ogonie `.text` (`0x4DE7F4..0x4DF000`).

## 4. Weryfikacja

1. `python .ai\scripts\gen_editor_df.py --verify` → **`WYNIK: OK`** (379 wpisów, 0 nakładań, wszystkie 4 cave'y D-c zdezasemblowane co do bajtu).
2. `etapd\build.bat` → OK.
3. **Test żywego RAM obu edytorów (`ReadProcessMemory`, read-only):**
   - `edytor.bat podstawowy` (PID `21000`, `Mapa - Edytor map`): **`patches applied: 379/379 ok`**
     - `vt 1..4, 6`: **`slots=64`**, `f66=1`, `f67..70=[1, 1, 1, 1]`, **`rev[65..71]={65: 58, 66: 59, 67: 60, 68: 61, 69: 62, 70: 63, 71: -1}`**, `rev[71+]_nonempty=[]`
     - `vt 5 'catapult'`: `slots=0`, wszystkie flagi 0, `rev[65..71]=-1`
     - **D-d:** `0x430CF0: 83fa7e`, `0x430CFC: 83f87e`
     - **Regresja D-a:** `good 66 'coal'`, `good 67 'tar'`, `goodgraphics slots[66]=92`
   - `edytor.bat remik` (PID `19304`, `Mapa - Edytor map`): **`patches applied: 379/379 ok`**, identyczne wyniki RAM.
   - Oba procesy zamknięte po teście.
4. `python .ai\scripts\ini_normalize.py` (dry-run) → `plikow zmienionych 0`.

## 5. Stan Etapu D i następny krok

- **Zrobione:** **D-f** (budynki 55..126, zdane w edytorach i w grze), **D-a** (identyfikatory dóbr 0..126), **D-b** (magazyny — domknięte w D-f, `0x456B1D` celowe `0x42`), **D-c** (pojazdy 0..126), **D-d** (`tradeagreement` 1..126).
- **Zostało w Etapie D:** wyłącznie **pełne D-e** (`tribetypes.ini`: przesunięcie tablic `allowjob`, `allowgood`, `allowequip`, `jobEnables*`, `jobDefaultGood` w rekordzie plemienia `0x282F0`, tak aby zawód 56 „Smolarz" i dobra 66+ nie kolidowały z `prodmap` `+0x14928` i sąsiednimi polami).
- **Otwarte po stronie gry:** S2-4 (wycofanie danych testowych 67..70), test migracji starego zapisu S2-2, zaległe testy S1/S4a/S3-B1.
