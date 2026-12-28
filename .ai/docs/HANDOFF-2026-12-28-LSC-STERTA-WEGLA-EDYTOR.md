# HANDOFF 2026-12-28 — sterta węgla w oknie „Wstawianie elementów otoczenia” (Lsc, Etap D)

## 1. Wynik

**Cel użytkownika:** móc postawić **stertę węgla** („coal pile 01”, LogicType 88) w edytorze map
w oknie `Wstawianie elementów otoczenia` (DLG 135, toolbar/komenda `0x8022`).

**Wynik:** WDROŻONE i zweryfikowane w żywym edytorze (`Edytor podstawowy.exe`):
- paleta otoczenia ma grupę **Coal** (68 pozycji zamiast 67),
- po wyborze `Goods` → przewinięciu → `Coal` można kliknąć mapę i **sterta rysuje się na mapie**,
- zapis pełnej mapy (`0xE104`) tworzy parę `.c2m`/`.c2e` z zachowaną stertą; po ponownym
  otwarciu `coal_persist_out.c2m` w nowym procesie edytora **sterta nadal jest widoczna**
  (dowód: `logs/etapd.log` `382/382 ok`, `logs/crash.txt` 0 B).

## 2. Root cause — dwie niezależne warstwy

### 2.1. Dane: brak wpisu w palecie edytora

Paleta okna „Lsc” pochodzi z `random_groups_landscapes_edit_external.cif`
(sekcje `rndGfxLandscapeCategoryNames` + `rndGfxLandscapes`), w dwóch kopiach:
`Data\Edit\randomgroups\` oraz `Data\randomgroups\`. Obiekt `coal pile 01` istniał
w `landscapes.cif` (LogicType 88), ale **nie miał wpisu w palecie** — brakowało grupy
`Coal` z pozycjami `coal pile 01` 1..5. Analogiczne sterty towarów (Mead/Food/Shoes) mają
wpis: `CategoryMain 2` (Goods), `CategorySub 4`, `GroupName`, 5 × `GroupItem ... 1..5 1`.

### 2.2. Kod: tabela `landscapetypes` edytora tylko 88 rekordów

Edytor trzyma typy krajobrazu w tabeli `DAT_005542a0` (rekord `0x9C` B). W `FUN_004742df`:
- `0x474311` (off 1 w `0x474310`): `mov esi, 0x35A0` = alokacja/memset pod **88 × 0x9C**,
- `0x47432D` (off 3 w `0x47432A`): init pętli `0x58` = **88 rekordów**,
- `0x4743F6` (off 2 w `0x4743F4`): guard parsera `uVar4 < 0x58`.

Pliki `landscapetypes.cif` / `landscapes.cif` mają typy do 91 (`coal` = 88, `textile` = 89,
`saltpeter` = 90, plus typy `cnmx_void` 91..94), ale edytor wczytywał tylko 0..87 —
sterty z LT ≥ 88 były niewidoczne i nie dały się postawić. Waniliowe sterty kończą się
na LT ≤ 66, więc problem ujawnił się dopiero przy modowych stertach.

## 3. Zmiany

### 3.1. Dane (poza gitem; `.cif`)

Nowy skrypt **`.ai/scripts/add_coal_pile.py`** (dry-run domyślnie, `--write` zapisuje,
idempotentny — sprawdza `coal pile 01` w zdekodowanym pliku):
- dokłada 9 linii body:
  ```
  %01%rndGfxLandscapes
  %02%CategoryMain 2
  %02%CategorySub 4
  %02%GroupName "Coal"
  %02%GroupItem "coal pile 01" 1 1
  ...
  %02%GroupItem "coal pile 01" 5 1
  ```
- nagłówek `.cif`: licznik `0x627 → 0x630` (+9 linii body),
- dekoduje/koduje przez `mapper tools\cif2txt.exe` (round-trip przed edycją bajt w bajt),
- podmienia **obie kopie** palety z backupem `*.bak_coalpalette_20261227_232944`.

Stan po zmianie: oba pliki **45 004 B**, MD5 **`D7F656E4D2637FA8655B997B7073695F`**;
`ini_normalize.py` (dry-run) = 0 zmian.

### 3.2. Kod (Etap D — `.ai/scripts/gen_editor_df.py` → `etapd/src/patches.h`)

3 wpisy w `RAW_SITES` (pola `offset/size` jak w patchach tabeli):

| VA stalej (imm) | offset | rozmiar | przed | po | znaczenie |
|---|---:|---:|---|---|---|
| `0x474311` (w `0x474310`) | 1 | 4 | `a0 35 00 00` (`0x35A0`) | `64 4d 00 00` (`0x4D64`) | alloc/memset 127 × `0x9C` |
| `0x47432D` (w `0x47432A`) | 3 | 4 | `58 00 00 00` (`0x58`) | `7f 00 00 00` (`0x7F`) | init pętli 127 rekordów |
| `0x4743F6` (w `0x4743F4`) | 2 | 1 | `58` | `7f` | guard parsera `< 0x7F` |

`gen_editor_df.py --verify` zaktualizowano o nowe oczekiwane instrukcje
(`mov esi, 0x4d64`, `mov dword ptr [ebp - 4], 0x7f`, `cmp eax, 0x7f`).
Generator jest źródłem prawdy: `--write` → `etapd/src/patches.h` **379 → 382 wpisy**.

### 3.3. Build i binaria

- `cmd /c etapd\build.bat` OK.
- **`EtapD.dll` 86 528 B**, SHA256 **`4921A34058429B10F2F97686B7A0AFB0118C06C7682C7F708B590C0E44A96E46`**.
- **`launcher_editor.exe` 44 544 B**, SHA256 **`0D76D46A512D642D4304A2609920CEDA90BF6317631811DB8DD0091212C030B9`**
  (przebudowany razem z DLL; źródło launcha bez zmian).
- Backup przed Lsc: **`G:\Games\CnMod-backups\EtapD_Lsc_20261228-213013\`** —
  `EtapD.dll` 86 016 B (SHA `FE60A065…D96C`), `launcher_editor.exe` 44 544 B
  (SHA `FA4EC175…C2FE`), `patches.h` (379 wpisów).

## 4. Weryfikacja

### 4.1. Statyczna

- `python .ai\scripts\gen_editor_df.py --verify` → `=== wpisy D-f: 382 ===`,
  `WYNIK: OK - wszystkie kontrole spelnione`.
- `python .ai\scripts\add_coal_pile.py` (dry-run) → `coal pile 01 juz w palecie - nic do dodania`.
- `python .ai\scripts\ini_normalize.py` (dry-run) → `plikow zmienionych 0`, `linii mojibake 0`.
- `logs\etapd.log` po uruchomieniu edytora → `[EtapD.dll] patches applied: 382/382 ok`.

### 4.2. Żywy RAM i paleta (`Edytor podstawowy.exe`)

- `DAT_005542a0 = 0x25d9560` (przykład z sesji) → **127 rekordów**; rekordy 86..92 zawierają
  m.in. `coal`, `textile`, `saltpeter`, `cnmx_void`. Rekord 88 (`coal`):
  `land=1 water=0 every=0 maxval=6 actions=2 flags=00000018`.
- Okno `Wstawianie elementów otoczenia` (DLG 135) po `0x8022`:
  combo 1073 `Goods`, combo 1074 `All Groups`; po ustawieniu `CategoryMain=2`,
  `CategorySub=0` lista ma **68 pozycji** (było 67).
- Przewinięcie na pozycję 13 (`BM_SCROLL`) i klik przycisku 1016 (OK):
  wybrany rekord **194 = `Coal`** (`verify_coal_selected.py`: `selected name: Coal`,
  lista `count 68`, ogon `(184, 185, 186, 194)`).
- Po kliknięciu mapy w punkcie screen `(350, 850)` sterta węgla zostaje narysowana
  (zrzut: `coal_final_placed.png`; okno z listą: `coal_final_open.png`).
- Uwaga testowa: `cap_scenery.ps1` trzeba wywołać z `-Cat 2 -Sub 0` po otwarciu `0x8022`
  (albo użyć `lsc_scroll.py`), inaczej combo startuje z 195 pozycjami i wybór trafia w złą
  pozycję.

### 4.3. Zapis i ponowne otwarcie

- Pełny zapis mapy przez `WM_COMMAND 0xE104` (Save As) na kopii `remik_test.c2m`:
  przed: `.c2m` 90 862 B (SHA `F95A7DA6…`), po: **para**
  `coal_persist_out.c2m` **137 834 B** (SHA `15C3B706F82EA8CD793B2E38FA8BA6914E24FBE1B659FFAF6BACA9D517966164`)
  + `coal_persist_out.c2e` 12 639 B; `.c2m` zapisany bez sterty (baseline)
  ma 137 819 B (SHA `78FE7BAB…ED9`), `map.dat` 84 670 B.
- Po postawieniu sterty i zamknięciu okna Lsc (`WM_CLOSE`): `map.dat` 84 670 → **84 684 B**
  (różnice w danych krajobrazu), a po ponownym otwarciu `coal_persist_out.c2m`
  w świeżym procesie edytora sterta jest widoczna w tym samym miejscu
  (zrzut: `cp_reopened_c2m.png`). `logs/crash.txt` = 0 B.

### 4.4. Wyjaśnienie wcześniejszej „anomalii zapisu 12 639 B”

Wcześniejszy test zapisu przez `WM_COMMAND 0xE103` (Save) na dokumencie otwartym jako
`.c2m` dawał plik 12 639 B (nagłówek w stylu `.c2e`: `currentusermap…`) i nie dał się
ponownie otworzyć. Sprawdzone kontrolnie:
- ten sam efekt na **starym EtapD** (379/379) i na nowym DLL — identyczny SHA256
  `AADE736A33CE329C2CFBBE6384C38712FD9CF93E3B83A0B36A7ACC528B68BA35`,
- poprawny pełny zapis idzie przez `0xE104` (para `.c2m` + `.c2e`) i daje otwieralną mapę
  z zachowaną stertą (wyżej).
⇒ To zachowanie niezwiązane z Lsc, prawdopodobnie artefakt naszego testowego otwierania
`.c2m` bez pary / ścieżki Save; **nie regresja patcha**. Testowe mapy z tego wątku:
`.ai\tmp\etapd\` (m.in. `remik_test.c2m` 90 862 B nadal nietknięty; `df_test.c2m` został
nadpisany przez wcześniejszy test `0xE103` do 12 639 B).

### 4.5. Testy kontrolne (obalenie)

- nowy `EtapD.dll` + **stara** paleta → lista **67 pozycji**, rekordu 194 brak
  (potrzebna zmiana danych),
- stary `EtapD.dll` (379/379) + stara paleta → lista **67 pozycji**; w starym DLL tabela
  tylko 88 typów — sterty LT 88 nie da się załadować (potrzebna zmiana kodu),
- po testach przywrócono stan docelowy: nowy `EtapD.dll` (SHA `4921A340…A96E46`)
  + obie nowe palety (MD5 `D7F656…3695F`), `etapd.log` pokazuje `382/382 ok`.

## 5. Pliki i artefakty

- Repo (do commita): `.ai/scripts/add_coal_pile.py`, `.ai/scripts/gen_editor_df.py`,
  `etapd/src/patches.h`, dokumentacja (`HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md`,
  `INDEX.md`, `AGENTS.md`, `LIMIT-DOBR.md` §3c.5, `etap-d-doprocowanie.md`, `edytor-etap-d.md`).
- Poza gitem: `EtapD.dll`, `launcher_editor.exe`, obie kopie palety i ich backupy
  `*.bak_coalpalette_20261227_232944`.
- Backup binariów: `G:\Games\CnMod-backups\EtapD_Lsc_20261228-213013\`.
- Zrzuty dowodowe (temp): `C:\Users\Michael1099\AppData\Local\Temp\opencode\coal_final_open.png`,
  `coal_final_placed.png`, `cp_reopened_c2m.png`.
- `EtapC.dll` i `cnmod_hook.dll` **nietknięte**; WIP `cnmod_hook/src/hooks/hook_category.*`
  nietknięty.

## 6. Co zostało / uwagi

- **D-e** (`tribetypes.ini`, 10 granic `0x37`/`0x42` w `FUN_0045FE97`) nadal do zrobienia
  w Etapie D.
- `DAT_005582b8` / `FUN_0047b958` (mapa odwrotna stert, pętla `0x38` = 56) **nie była
  ruszana** — osobny temat (zliczanie stert dobrami > 55 na mapie); ocenić dopiero, jeśli
  zachowanie mapy/placementu tego wymaga. Uwaga: sprawdzić `FUN_0047b958` przed testami
  dużych liczb stert.
- W tabeli są też LT 89 (`textile`) i 90 (`saltpeter`) — dodanie ich do palety to analogiczna
  zmiana danych (paleta), do decyzji użytkownika.
- Test w żywym edytorze wykonano na `Edytor podstawowy.exe`; `Remik's Editor.exe` ma
  identyczną sekcję `.text` i czyta tę samą paletę (wcześniejsze testy D-* obu edytorów),
  ale pełny test Lsc w Remiku nie był powtarzany.
- Nadal otwarte w grze: S2-4 (wycofanie danych testowych 67..70), test migracji S2-2
  (`0x54C→0x6D0`), zaległe testy S1/S4a/S3-B1 i czyszczenie starych zapisów.

## 7. Następny krok

1. Ewentualny test Lsc w `Remik's Editor.exe` (ta sama paleta/`.text`, jeśli wymagane).
2. Powrót do kolejki gry: **S2-4** + test migracji S2-2, potem zaległe testy; w Etapie D
   pozostaje pełne **D-e**.
