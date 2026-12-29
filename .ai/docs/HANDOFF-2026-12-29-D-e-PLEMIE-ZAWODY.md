# HANDOFF 2026-12-29 - Etap D / D-e: plemię, zawody i dobra 0..126 w edytorach

## 1. Wynik

**Cel:** pełne **D-e** w `EtapD.dll` - edytory map (`Edytor podstawowy.exe` i
`Remik's Editor.exe`) mają przyjmować i zachowywać pełny zakres `tribetypes.ini`:
zawody **0..56** (w tym zawód 56 „Smolarz”), dobra **0..126** (w tym węgiel 66+)
oraz istniejące budynki 0..126 z D-f.

**Wynik:** WDROŻONE i zbudowane; **test użytkownika zaliczony** (potwierdzenie:
„przetestowałem i działało”, wcześniej: „Da się ustawić handel na węgiel i dalej
z tego co widzę”), potwierdzone też w żywym RAM edytora podstawowego i logach obu
edytorów:
- `logs/etapd.log`: `[EtapD.dll] patches applied: 585/585 ok` w `Edytor podstawowy.exe`
  i `Remik's Editor.exe`, `logs/crash.txt` 0 B,
- `gen_editor_df.py --verify`: 585/585, `WYNIK: OK - wszystkie kontrole spelnione`,
- w RAM `Edytor podstawowy.exe` (po wczytaniu `CN.PLMOD\tribetypes12\tribetypes.ini`)
  plemiona 1..4 mają poprawne wartości D-e dla zawodu 56 i dobra 66 (szczegóły §4.2),
- otwarcie zapisanej mapy Lsc `coal_persist_out.c2m` na nowym DLL bez crashu
  (regresja Lsc OK).

Pełny Etap D (D-f + D-a + D-b/D-c/D-d + Lsc + D-e) ma teraz **585 wpisów**
w `etapd/src/patches.h` (poprzednio 382, D-e dodaje **203 wpisy**).

## 2. Przyczyna i zakres D-e

Po D-f rekord plemienia miał stride `0x282F0`, a aktor `0x7430`, ale tablice
zawodów i dóbr nadal miały stare rozmiary/offsety i granice `0x38` (56 zawodów)
oraz `0x42` (66 dóbr). Dlatego `tribetypes.ini` odrzucał zawód 56 i dobra 66+,
a kopia plemię → aktor gubiła te wpisy. D-e rozszerza layout i wszystkie
konsumentów w edytorze.

### 2.1. Rekord plemienia (`DAT_00553e00`)

- stride rekordu: `0x282F0` → **`0x2A280`** (`NEW_REC_SIZE`),
- koniec puli (42 rekordy): `0x697B60` → **`0x6EA900`** (`NEW_REC_POOL`),
- dwordowy stride: `0x6B82` → **`0xA8A0`** (`NEW_REC_DWORD`),
- nowy ogon (wszystko po starym `0x282F0`, bez zmiany prefiksu D-f):

| Pole | Offset | Rozmiar |
|---|---:|---:|
| `allowjob` | `0x282F0` | 57 B |
| `allowgood` | `0x2832C` | 127 B |
| `allowequip` | `0x283AC` | 127 B |
| `allowvehicle` | `0x2842C` | 7 B |
| `needforjob` | `0x28434` | 57 × `0x14` |
| `needforgood` | `0x288A8` | 127 × `0x14` |
| `needforequip` | `0x29294` | 127 × `0x14` |
| `trainforgood` | `0x29C80` | 127 × 4 |
| `prodmap` | `0x29E7C` | 127 × 8 |

`setatomic` zostaje na `+0x20`, ale init obejmuje 57 zawodów × `0x5C` dwordów
(`0x1420` → `0x147C`). Pola `house` z D-f (`allowhouse` `0x1AE08`,
`needforhouse` `0x1AE87`, per-house `0x1B87F/0x1B883/0x1B887/0x1B94F`) bez zmian.

### 2.2. Rekord aktora (`DAT_00553f38`)

- stride: `0x7430` → **`0xC790`** (`NEW_ACTOR_SIZE`),
- pula (20 aktorów): `0x913C0/0x913C4` → **`0xF9740/0xF9744`**,
- dwordowy stride `0x12A0` → **`0x31E4`**; limit `4×` `0x12A00` → `0x31E40`;
  koniec pętli 20× `0x185EA` → `0x116A + 20×0x31E4` (`0x3F73A`),
- nowe tablice na ogonie po `0x7430` (wiersz `0x7F`, 42 wiersze = `0x14D6` B):

| Tablica | Offset |
|---|---:|
| `jobs B` | `0x7430` |
| `goods A` | `0x8906` |
| `goods A2` | `0x9DDC` |
| `goods B` | `0xB2B2` |

Osie domów z D-f (`0x4A80`/`0x5F56`, formy `0x4A68`/`0x5F3E`) pozostają bez zmian.

### 2.3. Parser i konsumenci

- Parser `tribetypes.ini` (`FUN_0045FE97`): granice zawodów `0x38` → `0x39`
  (0..56), granice dóbr `0x42` → `0x7F` (0..126), `jobEnablesEquipment item`
  `0x37` → `0x38`, wszystkie bazy pól przeniesione na ogon rekordu plemienia.
- `FUN_0046345A` (kopia plemię → aktor), ctor `FUN_004628DC`,
  `FUN_00463323`, `FUN_00456CEF`, `FUN_004586C1`, `FUN_0047BEF6`, pętle
  `0x42D...`, `0x463...`, `0x47B...`, `0x47C...`, `0x492...`, `0x4A1...`:
  stride wierszy `0x38`/`0x42` → `0x7F`, bazy `0x1278/0x1D4C/0x3C78/0x948`
  → `0x8906/0x9DDC/0xB2B2/0x7430`, `0x6B82` → `0xA8A0`, `0x12A0` → `0x31E4`
  oraz pochodne.
- `FUN_0045E168` (`stan[]` init): `0x42` → `0x43` (67 dwordów, 1..66 - bez 67+).
- `gen_editor_df.py` generuje D-e przez `build_de_specs()`/`expand_de_spec()`:
  każdy wpis jest sprawdzany dekoderem Capstone (dokładny operand, stare bajty,
  rozmiar), a `--verify` nakłada 585 wpisów na obraz i kontroluje m.in.
  nowe stride'y/bazy oraz brak starych wartości.

### 2.4. Celowo bez zmian / poza zakresem

- `FUN_004A112B` (`0x4A130A`/`0x4A137D`): pętla dóbr 0..65 zostaje, bo bufor
  `this+0x71C` ma 66 wpisów - pełne 127 byłoby OOB. To nie jest ścieżka
  `tribetypes.ini`; do ewentualnego osobnego etapu.
- `DAT_005582b8` / `FUN_0047b958` (mapa odwrotna stert, pętla `0x38` = 56) -
  poza D-e/Lsc, bez zmian.
- Reszta stałych `0x38/0x42` w funkcjach spoza osi plemię/aktor (np. bufory
  lokalne) przejrzana audytem `audit_post.py`; nie są to stare bazy/stride'y
  tablic przeniesionych w D-e.

## 3. Build i binaria

- `cmd /c etapd\build.bat` OK.
- **`EtapD.dll` 93 696 B**, SHA256
  **`88A837EDD11B9F97B592A8EA6CDE3E790F03966BF159D9DD9F878819DB57901B`**.
- **`launcher_editor.exe` 44 544 B**, SHA256
  **`CF17AE9BF2DECB82ACA3EB2F9BBA72086FFCDCE289BF57587FAF4C0FB8F3DE81`**.
- Backup przed D-e: **`G:\Games\CnMod-backups\EtapD_De_20261228-231526\`** -
  `EtapD.dll` 86 528 B (SHA `4921A340…A96E46`, Lsc) i `launcher_editor.exe`
  44 544 B (SHA `0D76D46A…C030B9`).

## 4. Weryfikacja

### 4.1. Statyczna

- `python .ai\scripts\gen_editor_df.py --verify` →
  `=== wpisy Etap D (D-f/D-a/D-c/D-d/Lsc/D-e): 585 ===`,
  `WYNIK: OK - wszystkie kontrole spelnione` (exit 0).
- `patches.h`: 585 wpisów, z czego 203 z opisem D-e i 3 Lsc.
- `python .ai\scripts\ini_normalize.py` (dry-run) → 0 zmian, 0 linii mojibake.
- Brak zmian danych gry; `EtapC.dll`, `cnmod_hook.dll` i WIP
  `cnmod_hook/src/hooks/hook_category.*` nietknięte.

### 4.2. Żywy edytor - start, logi i RAM

- `Edytor podstawowy.exe` przez `launcher_editor.exe`: proces odpowiada,
  `logs/etapd.log` → `[EtapD.dll] patches applied: 585/585 ok`, `crash.txt` 0 B.
- `Remik's Editor.exe` przez `launcher_editor.exe "Remik's Editor.exe"`:
  `Mapa - Edytor map`, `585/585 ok`, `crash.txt` 0 B.
- RAM `Edytor podstawowy.exe` (`tribe_ptr = 0x523a020`) po wczytaniu
  `CN.PLMOD\tribetypes12\tribetypes.ini`:
  - plemiona 1..4 (`viking`, `frank`, `byzantine`, `saracen`):
    `allowjob[56]=1`, `allowgood[66]=1`, `allowequip[66]=0`,
    `allowhouse[57]=1`, `allowvehicle[6]=1`,
    `needforjob[56]=[10,1,8,0,0]`, `needforgood[66]=[0,0,0,0,0]`,
  - zawód 56: `goodCount=1`, `goodList[0]=66`, `jobDefaultGood=66`,
    `trainforjob[56]=10`, `prodmap[66]=(56,57)`,
  - `setatomic[56]`: sloty 2,3,8,23,46 → `0x4C,0x4C,0x2F,0x33,0x58`
    (`76,76,47,51,88` indeksów atomów); plemię 5 ma puste pola (`0xFFFFFFFF`/0),
    zgodnie z danymi.
- Otwarcie `coal_persist_out.c2m` (mapa z Lsc) w nowym procesie: mapa wczytana,
  pula aktorów pod `0xed02020` z krokiem `0xC790` (kolejne wpisy co `0xC790`),
  brak crashu (`crash.txt` 0 B).

### 4.3. Test użytkownika

- Użytkownik potwierdził działanie: „Da się ustawić handel na węgiel i dalej
  z tego co widzę”, następnie: „Nie. Chodzi o to, że przetestowałem i działało”.
  Test uznany za **zaliczony**.

## 5. Pliki i artefakty

- Repo (commit): `.ai/scripts/gen_editor_df.py`, `etapd/src/patches.h`,
  dokumentacja (`HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md`, `INDEX.md`,
  `AGENTS.md`, `LIMIT-DOBR.md` §3c.6, `etap-d-doprocowanie.md`).
- Poza gitem: `EtapD.dll`, `launcher_editor.exe` (kopie w `etapd/` po buildzie).
- Backup binariów: `G:\Games\CnMod-backups\EtapD_De_20261228-231526\`.
- Audyt pomocniczy (temp): `C:\Users\Michael1099\AppData\Local\Temp\opencode\audit_post.py`
  i `audit_post_out.txt` - przegląd pozostałych stałych `0x38/0x42/0x37` w
  funkcjach aktora/plemienia po D-e.

## 6. Co zostało / uwagi

- `FUN_004A112B` (bufor 66 wpisów `this+0x71C`) nadal obsługuje dobra 0..65 -
  jeśli pełne 127 dóbr ma działać także w tej funkcji, potrzebny osobny etap
  z powiększeniem bufora (poza D-e).
- Lsc: `DAT_005582b8`/`FUN_0047b958` (mapa odwrotna stert, pętla `0x38`) i
  ewentualne palety dla `textile`/`saltpeter` (LT 89/90) - poza zakresem.
- Kolejka gry bez zmian: **S2-4** (wycofanie danych testowych 67..70), **test
  migracji starego zapisu S2-2**, zaległe testy S1/S4a/S3-B1; potem M1
  (`cnmx-toolkit`) po zielonym świetle użytkownika.

## 7. Następny krok

1. Ewentualne rozszerzenie `FUN_004A112B` (66→127) tylko jeśli testy wykażą
   potrzebę w UI edytora; obecnie D-e zamknięte.
2. Powrót do kolejki gry: **S2-4** + test migracji **S2-2** (kryteria w
   `HANDOFF-2026-12-21-S2-2-STRIDE-0x6D0.md` §6).
