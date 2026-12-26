# HANDOFF 2026-12-26 — Etap D / D-f: budynki 55..126 w edytorach

## 1. Cel i wynik

**D-f (Etap D, pakiet „budynki 55+”) — WDROŻONE i przetestowane w edytorach.**

Nakładka edytora `EtapD.dll` + `launcher_editor.exe` obsługuje budynki i dobra
0..126 w obu edytorach: `Edytor podstawowy.exe` oraz `Remik's Editor.exe`.
Edytor ładuje dane nowych budynków 55..57 z `CN.PLMOD\types\houses.ini`
(`test55`, `studnia etapc`, `work charcoal burner`), pokazuje je na liście
„Wstawianie budynków”, pozwala wstawić, zapisać `sethouse` po `EditName`
i ponownie wczytać mapę.

- **Kod:** `.ai/scripts/gen_editor_df.py` (`--verify` OK) → `etapd/src/patches.h`
  **343 wpisy** (blok `PATCHES_ED`).
- **`EtapD.dll`:** 82 944 B, SHA256
  `7D4729FC18E01E5651AAE8796996C11B80FBD7A92AC9A2ACB090DFC8B4A42CD2`
  (kopia w katalogu gry identyczna; przebudowany 26.12 — patrz
  `HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md`).
- **`launcher_editor.exe`:** 44 544 B, SHA256
  `0F6BE94F3529219153D117F831619CA93C48B3BC2B371DD19E83E8EABABACCB0`
  (kopia w katalogu gry identyczna; domyślnie startuje `Edytor podstawowy.exe`).
- **Runtime:** `logs/etapd.log` → `[EtapD.dll] patches applied: 343/343 ok`,
  `MinHook initialized`.
- **Nietknięte:** `EtapC.dll` (1235 wpisów, SHA `C593051E…6CD05`),
  `cnmod_hook.dll` (`3B80C0EE…AEE8`), dane `CN.PLMOD/types/houses.ini`,
  `tribetypes.ini`; WIP użytkownika `cnmod_hook/src/hooks/hook_category.*`
  nie był dotykany.
- **Test mapy w grze (`CN.PLMOD.exe`):** **ZALICZONY 26.12.2026** — użytkownik
  potwierdził: „Działa. Są nowe budynki w edytorze i widać je w zmodyfikowanej
  mapie w grze”. Edytory sprawdzone; gra uruchamiana przez `modlauncher.exe`
  (procedura w §7 pozostaje jako dokumentacja).

## 2. Zakres patchy D-f (343 wpisy)

Generator: `.ai\scripts\gen_editor_df.py` (`--list`, `--write`, `--verify`).
Tabela wynikowa: `etapd\src\patches.h`. Generator sprawdza dokładne bajty
źródłowe, brak nakładania wpisów, limity mechaniczne oraz cave w `.text`.

Główne grupy (szczegóły w komentarzach `patches.h` i `--verify`):

- **Aktor:** stride `0x4A80 → 0x7430` (180 miejsc), pula
  `0x5D200/0x5D204 → 0x913C0/0x913C4` (28 + 5), osie domów
  `0x2820 → 0x4A80` (9), `0x3126 → 0x5F56` (7), formy z bazą `+0x18`
  `0x2808 → 0x4A68` (1), `0x310E → 0x5F3E` (2).
- **Plemię / per-house:** rekord `0x1AE08 → 0x282F0` (25), koniec puli
  `0x468D50 → 0x697B60` (2), `allowhouse 0x515C → 0x1AE08` (2),
  `needforhouse 0x5B24 → 0x1AE87` (2), per-house
  `0x14B38/0x14B3C/0x14B40/0x14C08` → `0x1B87F/0x1B883/0x1B887/0x1B94F`.
- **`house_type`:** pula `0x151BC → 0x30BDC` (6 referencji), `revmap`
  (`+0x37C`) i `prodmap` (`+0x4D8`) jako **mapy bajtowe 127**; odczyty
  `revmap` przez stuby `movsx` w cave: `0x4DE800`, `0x4DE810`, `0x4DE820`,
  `0x4DE828` (mostki z `0x457C9A`, `0x457CBF`, `0x457CC7`, `0x4867DF`,
  `0x486823`); `rep stosd → rep stosb` @`0x456810`; zapisy
  `revmap`/`prodmap` bajtowe (`0x456B72`, `0x456C0A`).
- **Parser `houses.ini`:** ramka/tablica `0x108 → 0x1FC`
  (`FUN_00456CEF`/`FUN_00471FBF`, `memset 0x108→0x1FC`), guardy i pętle
  `0x37 → 0x7F`/`0x7E`, guardy dóbr `0x42 → 0x7F`/`0x7E` w parserze
  i wrapperach; `0x456B1D` (maks. 66 wpisów `logicstock`) **zostaje**.
- **`humanjobexperiencetypes.ini`:** tabela per-job 56 → 127 rekordów
  (`0x2c`), imm32 @`0x47B060`: `0x9A0 → 0x15D4` — naprawia OOB
  `0x47B2BB` przy typie 71 / zawodzie 56.
- **Dotychczasowe wpisy Etap D (finalne):** `0x41DF9C → 0x7E`,
  `0x41EDF4 → 0x7E`, `0x40A648 → 0x7F` (zastępują tymczasowe `0x40`).
- **Wrapper/tribetypes:** guardy dóbr `0x42 → 0x7F`
  (`0x457664`, `0x4576F7`, `0x4577A8`, `0x4579D0`, `0x457CD0`,
  `0x457CF7`, `0x457D1E`, `0x4602AE`, `0x46038B`, `0x4604DA`) oraz
  guardy osi budynków `0x37 → 0x7F` w `tribetypes`/`houses`.

Backup przed D-f: `G:\Games\CnMod-backups\EtapD_D-f_20261224-094709\`
(`EtapD.dll` 55 808 B, `launcher_editor.exe` 44 544 B).

## 3. Diagnoza — co próbowano wcześniej i co obalono

1. **Bezpośrednie uruchomienie `Remik's Editor.exe` bez nakładki** kończyło się
   natychmiast `0xC0000005` pod offsetem `0x7B2BB` — to znany OOB
   `humanjobexperiencetypes.ini` (`0x47B2BB`), naprawiony przez D-f wpis
   `0x47B060`. To nie był poprawny stan kontrolny dla testu Remika.
2. **Okna CRT „abnormal program termination”** przy starcie/otwieraniu mapy
   **nie były błędem patchy D-f**. Brakowało plików `Data\Edit`
   (m.in. `Data\Edit\Misc\pal.pcx`), a `NXBasics::CFile::OpenForReading`
   (`0x4201B0`/`0x4202FB`, `FUN_00421914`) przy brakującym pliku wywołuje
   `FATAL_ERROR` i abort. Przywrócono `Data\Edit` z kopii
   `G:\Games\CnMod 1.2 — kopia\Data\Edit` (56/56 plików, porównanie SHA
   treści zgodne). Próby „przesuwania” funkcji `CPicture`/`CFile` okazały się
   niepotrzebne.
3. **Crash Remika na mapie z nowymi budynkami przed poprawką danych**
   (po załataniu `0x47B2BB`): `0xC0000005`, `EIP=0x425F84` (`mov al,[esi]`,
   `ESI=0`) w `FUN_00425F77` (pomiar szerokości tekstu), wywołanie z
   `FUN_0044B5AE @0x44B5D3` z `param_5 = FUN_00456090(*(int*)(pcVar3+0x14),1)`
   (nazwa budynku), łańcuch
   `FUN_0044A764 @0x44AEF4 → FUN_0044B489 @0x44B53C → FUN_0044B5AE @0x44B5D3 → FUN_00425F77`.
   `FUN_00456090` korzysta z menedżera `DAT_00558294` (tabela `.rdata 0x4F76B4`,
   indeks [4] = `houses.ini`). W Remiku ścieżka to
   `data\text\%s\strings\gameobjects\houses.ini`; plik **nie istniał**,
   a `Data\text\pol\strings\gameobjects\houses.cif` miał tylko nazwy 0..54.
   Nowe budynki mają identyfikatory tekstu 55..57. **Po skopiowaniu**
   `CN.PLMOD\stringstext\gameobjects\houses.ini` do
   `Data\text\pol\strings\gameobjects\houses.ini` crash zniknął, a nazwy
   „Chata smolarza” i „Studnia EtapC” są wyświetlane.
   `Data\logic\housetypes.ini` (ścieżka używana przez Remika) jest nieobecny,
   ale nie zablokował otwierania/listy — nie tworzono go.
4. **Remik nie widział nowych budynków na liście**, dopóki nie uzupełniono
   jego bazy `[GfxHouse]` `EdytorByRemik\ejkfhsnkjehbhouses.ini`. Dopisano
   na końcu 3 sekcje z `CN.PLMOD\budynki12\houses\houses.ini` (offset
   816 260, 8 737 B): `Studnia EtapC`, `Test55`, `Chata smolarza`.
   `Test55` ma `EditGroups "none"` i nie pojawia się na liście dla domyślnego
   plemienia (to oczekiwane, nie błąd).
5. **Uwaga środowiskowa (naprawiona 26.12):** `launcher_editor.exe` jest **tylko
   dla edytorów** — gra przez `modlauncher.exe`. Od przebudowy 26.12 bez argumentu
   startuje `Edytor podstawowy.exe` (bezpieczny domyślny), a do wygody jest
   `edytor.bat` (menu/argumenty); szczegóły:
   `HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md`. Wcześniejsza wersja bez argumentu
   uruchamiała `CN.PLMOD.exe` z `EtapD.dll` i kończyła się `0xC0000005`.

## 4. Zmiany w danych gry (poza gitem) i backupy

| Plik / katalog | Zmiana | Rozmiar / SHA256 | Backup |
|---|---|---|---|
| `Data\Edit\*` | przywrócone brakujące 56 plików edytora z `G:\Games\CnMod 1.2 — kopia\Data\Edit` (nazwa katalogu zawiera U+2014) | 56/56 plików, treść zgodna z kopią | brak (oryginalnie brakowało) |
| `Data\text\pol\strings\gameobjects\houses.ini` | utworzony przez kopię z `CN.PLMOD\stringstext\gameobjects\houses.ini` (nazwy domów 55/56/57/62) | 2 949 B, SHA `2742D0A114DED0B8D714DEEE840BD3D01FA96C03BD8E28C8797EB002792B0B5B` | plik nie istniał |
| `EdytorByRemik\ejkfhsnkjehbhouses.ini` | dopisane 3 sekcje `[GfxHouse]` (`Studnia EtapC`, `Test55`, `Chata smolarza`) | 825 016 B, SHA `92C47D32EB74A3899A527154EBBD807ED57060EF9F01DEFE596F5F0CD86BA834` | `EdytorByRemik\ejkfhsnkjehbhouses.ini.bak_df_20261226_192858` (816 279 B) |

`ini_normalize.py` (dry-run): **0 plików zmienionych** (28 `.cif` + 27 `.ini`, 900 wolnych).

## 5. Testy w edytorach — wyniki

### Edytor podstawowy (`Edytor podstawowy.exe` przez `launcher_editor.exe`)

- `[EtapD.dll] patches applied: 343/343 ok`.
- Lista „Wstawianie budynków”: **38 pozycji**; w tym `[0] 8-y Cud`,
  `[1] Browar`, `[2] Chata smolarza`, `[27] Studnia EtapC`, `[26] Studnia`;
  podglądy graficzne się rysują.
- Wstawiono „Chata smolarza” i 2 × „Studnia EtapC”, zapisano mapę:
  - `.ai\tmp\etapd\df_test.c2e` 10 577 B, SHA
    `B2D38A4DBE73EBDE08C7C853A4AADD67F2C2512B3E481C9B6AA8A02451A17879`;
  - `.ai\tmp\etapd\df_test.c2m` 90 862 B, SHA
    `F95A7DA69F7DB19FD6ED820417D39F10E94EEE3CC917DB5757FFEC2645AC0242`.
- `map.cif` w `.c2m` (187 linii po `cif2txt`, rc 0) zawiera m.in.:
  - `%02%sethouse 0 "Chata smolarza" 0 1 15 18 0`
  - `%02%sethouse 0 "Studnia EtapC" 0 1 22 28 0`
  - `%02%sethouse 0 "Studnia EtapC" 0 1 29 30 0`
- Ponowne otwarcie `df_test.c2e` w Edytorze podstawowym: oba nowe budynki
  widoczne z podpisami (zrzut `.ai\tmp\etapd\basic_reopen.png`).
- `.ai\tmp\etapd\df_test.c2e/.c2m` są kopią testową; oryginalne
  `usermaps\trade-test.c2e/.c2m` nietknięte.

### Remik's Editor (`Remik's Editor.exe` przez `launcher_editor.exe`)

- `remik_orig.c2e` (mapa bez nowych budynków): otwiera się bez crashu;
  ListBox „Wstawianie budynków” ma **38 pozycji**, w tym
  `[2] Chata smolarza`, `[27] Studnia EtapC`.
- `remik_test.c2e` (kopia mapy z chatą smolarza i studniami): otwiera się
  bez crashu, na mapie rysują się i są podpisane „Chata smolarza” oraz
  2 × „Studnia EtapC” (zrzut `.ai\tmp\etapd\remik_after_fix.png`).
- Lista Remika dla domyślnego plemienia „Wiking” pokazuje obie nowe pozycje
  (`[2] Chata smolarza`, `[27] Studnia EtapC`).

## 6. Weryfikacja narzędziowa

| Kontrola | Wynik |
|---|---|
| `python .ai\scripts\gen_editor_df.py --verify` | **OK** — 343 wpisy, liczniki mechaniczne i cave zgodne |
| `logs/etapd.log` po uruchomieniu edytorów | `343/343 ok`, `MinHook initialized` |
| `python .ai\scripts\audit_good_bounds.py` | exit 0 |
| `python .ai\scripts\ini_normalize.py` (dry-run) | 0 plików zmienionych |
| `Data\Edit` vs `G:\Games\CnMod 1.2 — kopia\Data\Edit` | 56/56 plików, treść zgodna |
| `EtapD.dll` / `launcher_editor.exe` w `etapd\\` i w katalogu gry | identyczne SHA256 |

Pliki śledzone/nowe w repo: `.ai/scripts/gen_editor_df.py` (nowy),
`.ai/docs/HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md` (ten plik),
`.ai/docs/INDEX.md`, `.ai/docs/etap-d-doprocowanie.md`,
`.ai/docs/edytor-etap-d.md`, `.ai/docs/LIMIT-DOBR.md`, `AGENTS.md`.
`etapd/` i `Data/`, `CN.PLMOD/`, `EdytorByRemik/` są poza gitem.

## 7. Test w grze — ZALICZONY 26.12.2026 (potwierdzenie użytkownika)

**Wynik:** użytkownik potwierdził: „Działa. Są nowe budynki w edytorze i widać
je w zmodyfikowanej mapie w grze.” Poniższa procedura i kryteria zostają jako
dokumentacja (gra przez `modlauncher.exe`, nie `launcher_editor.exe`).

Kryteria i procedura (gra ma być zamknięta przed podmianą plików/DLL):

1. Skopiować `.ai\tmp\etapd\df_test.c2m` (opcjonalnie `.c2e`) do
   `usermaps\df_test.c2m` (albo podmienić kopię `trade-test`); nie nadpisywać
   oryginału `trade-test`.
2. Uruchomić grę przez **`modlauncher.exe`** (nie `edytor.bat` ani
   `launcher_editor.exe` — te są tylko dla edytorów).
   W `logs/etapc.log` ma być `patches applied: 1235/1235 ok`.
3. Wczytać mapę `df_test`: brak crasha, budynki „Chata smolarza” i
   „Studnia EtapC” widoczne na mapie, nazwy poprawne, `logs/crash.txt` 0 B.
4. Zapisać i wczytać grę: brak crasha; ponownie sprawdzić mapę.
5. **Kryteria obalenia:** crash/AV przy wczytaniu mapy lub zapisie, brak
   budynków, `crash.txt` > 0 B. Wtedy sprawdzić `logs/crash.txt`
   (`EIP`, stos) oraz nazwy `sethouse` w `map.cif`; rollback nakładki
   edytora nie dotyczy gry (gra nie ładuje `EtapD.dll`), a mapę można
   wycofać usuwając kopię z `usermaps\`.
6. `Data\text\pol\strings\gameobjects\houses.ini` jest wymagane przez
   Remika i bezpieczne dla istniejących nazw (to kopia pliku CN); przy
   problemach usunąć ten nowy plik (nie istniał wcześniej).

## 8. Otwarte / następne kroki

- **D-f zamknięte** — edytory zdane, test w grze potwierdzony przez użytkownika
  26.12 (nowe budynki widoczne na zmodyfikowanej mapie w grze).
- Nadal otwarte pakiety Etapu D: **D-a** (ikony/`goodtypes.ini`/rozwiązywacz
  nazw), **D-b** (m.in. limit wpisów `logicstock` `0x456B1D`), **D-c**
  (pojazdy), **D-d** (handel), pełne **D-e** (`tribetypes.ini` poza
  zakresem potrzebnym budynkom).
- Zadatki z poprzednich sesji: test migracji starego zapisu S2-2
  (`0x54C → 0x6D0`), S2-4 (wycofanie danych testowych 67..70), testy w grze
  S1, S4a, S3-B1, strażnik 15.12, czyszczenie starych zapisów
  (`selgood`/`stan[]`) i przeliczanie `stan[]` po wczytaniu.
- Przed kolejną sesją: nie commitować WIP `cnmod_hook/src/hooks/hook_category.*`.

## 9. Rollback

- Edytor: skopiować `EtapD.dll` i `launcher_editor.exe` z
  `G:\Games\CnMod-backups\EtapD_D-f_20261224-094709\` do katalogu gry
  (gra/edytory zamknięte). Stare pliki: `EtapD.dll` 55 808 B,
  `launcher_editor.exe` 44 544 B.
- Remik: przywrócić
  `EdytorByRemik\ejkfhsnkjehbhouses.ini` z
  `EdytorByRemik\ejkfhsnkjehbhouses.ini.bak_df_20261226_192858`.
- Dane stringów: usunąć `Data\text\pol\strings\gameobjects\houses.ini`
  (wcześniej nie istniał). `Data\Edit` zostawić przywrócone — bez niego
  edytor nie startuje.
