# Etap D - stan obecny i plan dopracowania

## Status
Etap D (wsparcie Edytora map) został zainicjowany. Stworzyliśmy **oddzielną runtime nakładkę** `EtapD.dll` + `launcher_editor.exe` dla obu edytorów (`Edytor podstawowy.exe` i `Remik's Editor.exe`).

**Aktualizacja 17.12.2026:** wykonany **audyt read-only** (REA/Ghidra 12.2, pełny eksport pseudokodu
5879 funkcji edytora) — pełna macierz limitów osi „dobra" i „budynki" w edytorze:
[`AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md`](AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md).

## Aktualizacja 26.12.2026 — D-f (budynki 55..126) WDROŻONY

- **Kod:** `.ai/scripts/gen_editor_df.py` → `etapd/src/patches.h` **343 wpisy**
  (`--verify` OK): aktor/pula/osie, rekord plemienia, `house_type` (pula
  `0x151BC→0x30BDC`, mapy bajtowe `revmap`/`prodmap`, cave `0x4DE800..`),
  parser `houses.ini` (ramka `0x108→0x1FC`, zapisy bajtowe), guardy `0x37/0x42`
  na osi budynków/dóbr, `humanjobexperiencetypes.ini` 56→127 rekordów
  (`0x47B060`: `0x9A0→0x15D4`, naprawa OOB `0x47B2BB`).
- **Build:** `EtapD.dll` 82 944 B SHA `7D4729FC…A42CD2`, `launcher_editor.exe`
  44 544 B SHA `0F6BE94F…ABACCB0`; `logs/etapd.log`: `343/343 ok`.
  Backup: `G:\Games\CnMod-backups\EtapD_D-f_20261224-094709\` (poprzednie) i
  `EtapD_launcher_20261226-200240\` (sprzed przebudowy 26.12).
- **Uruchamianie edytorów (26.12):** `edytor.bat` (menu 1 = Edytor podstawowy,
  2 = Remik's Editor; argumenty `podstawowy`/`remik`) albo `launcher_editor.exe`
  (bez argumentu domyślnie `Edytor podstawowy.exe` — nie gra). Źródła `etapd/`
  i `edytor.bat` są w repo; `etapd\build.bat` kopiuje binaria do roota.
  Gra nadal przez `modlauncher.exe` (`EtapD` tylko dla edytorów).
- **Test edytorów zdany:** „Wstawianie budynków” — 38 pozycji, w tym
  `Chata smolarza` [2] i `Studnia EtapC` [27]; wstawienie, zapis `sethouse`
  po nazwie (`df_test.c2m/.c2e`) i ponowne otwarcie w Edytorze podstawowym;
  Remik otwiera mapę z nowymi budynkami i pokazuje je na liście (naprawa
  danych: `Data\text\pol\strings\gameobjects\houses.ini` + 3 `[GfxHouse]` w
  `EdytorByRemik\ejkfhsnkjehbhouses.ini`). Przywrócone `Data\Edit` (56 plików).
- **Do zrobienia:** pakiety D-b (limit wpisów `logicstock` `0x456B1D`), D-c, D-d
  i pełne D-e pozostają otwarte.
- **Aktualizacja 26.12.2026 — D-a (identyfikatory dóbr 0..126) WDROŻONY:** 6 nowych wpisów
  w `.ai/scripts/gen_editor_df.py` / `etapd/src/patches.h` (343 → **349**, `--verify` OK):
  E1 `0x449D8B` (`0x108→0x1FC`), E1b `0x43CAB2` (`0x42→0x7F`, crash-fix NULL-deref),
  E2 `0x449E4B` (`0x42→0x7F`), E3a `0x47AAC4` (`0x35A0→0x6730`), E3b `0x47AB55` (`0x42→0x7F`),
  E4 `0x455E78` (`0x35A0→0x6730`). `EtapD.dll` 83 456 B SHA `54791AF8…75FA`, backup
  `EtapD_D-a_20261226-205104\`. Test żywego RAM obu edytorów: `349/349 ok`, `goodtypes`
  ładuje `coal` (66) i `tar`/`test68..70` (67..70), `goodgraphics` `slots[66]=92`.
  Handoff: [`HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md`](HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md).
- Szczegóły i dowody: [`HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md`](HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md),
  [`HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md`](HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md).

## Co już zrobiliśmy
- [x] Rekonesans adresów: 0x41DF9C, 0x41EDF4, 0x40A648
- [x] `etapd/` – projekt bazujący na EtapC (MinHook + log); źródła i `build.bat` w repo
- [x] `edytor.bat` + `launcher_editor.exe` (domyślnie Edytor podstawowy; menu/argumenty)
- [x] Patches w RAM: 
  - `0x41DF9C: cmp esi, 0x37 → 0x40`
  - `0x41EDF4: cmp esi, 0x37 → 0x40`
  - `0x40A648: cmp eax, 0x38 → 0x40`
- [x] Build i test uruchomienia – oba edytory startują z nakładką, logi: `patches applied: 3/3 ok`

## Co wymaga dopracowania

### Oś „budynki" (priorytet 1 — **D-f wdrożony 26.12.2026**, [`HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md`](HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md))
- [x] **Parser `cn.plmod\types\houses.ini`** — `logictype` (id budynku) podniesiony do 0..126
      (`0x4567ED` guard `0x7F`, pula `0x151BC→0x30BDC`, pętle 127, ramka `0x108→0x1FC`,
      `rep stosb`, zapisy bajtowe `revmap`/`prodmap`).
- [x] **Inwentarzacja `tribehouseLinkData`** — rekord plemienia `0x1AE08→0x282F0`, koniec puli
      `0x468D50→0x697B60`, per-house `0x14B38/0x14B3C/0x14B40/0x14C08→0x1B87F/…/0x1B94F`,
      aktor stride `0x4A80→0x7430` + pula `0x5D200/0x5D204→0x913C0/0x913C4`, osie/formy domu.
- [x] **Test w edytorach** — wczytanie nowych budynków (`Chata smolarza`, `Studnia EtapC`)
      na liście „Wstawianie budynków”, wstawienie, zapis `sethouse` i ponowne otwarcie mapy
      w Edytorze podstawowym; Remik otwiera mapę z nowymi budynkami (po dodaniu
      `Data\text\pol\strings\gameobjects\houses.ini` i 3 `[GfxHouse]`).
- [x] **Test w grze** — ZALICZONY 26.12.2026 (potwierdzenie użytkownika: „Działa.
      Są nowe budynki w edytorze i widać je w zmodyfikowanej mapie w grze”).

### Oś „dobra" (priorytet 2–5, 13 miejsc — macierz w audycie)
- [x] **D-a. Identyfikatory dóbr (26.12.2026, `349/349 ok` w obu edytorach)** — `goodgraphics.ini`
      (`0x449E4B` `cmp ebx,0x42→0x7F`, tabela ikon `0x108→0x1FC` @ `0x449D8B`, plus crash-fix
      odczytu ikon `0x43CAB2` `0x42→0x7F`), `goodtypes.ini` (`0x47AAC4` `0x35A0→0x6730`,
      `0x47AB55` `cmp eax,0x42→0x7F`), rozwiązywacz nazwa→id (`0x455E78` `cmp esi,0x35A0→0x6730`).
      Zweryfikowane w żywym RAM obu edytorów (`coal` 66, `tar`/`test68..70` 67..70, `slots[66]=92`).
      Szczegóły: [`HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md`](HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md).
- [ ] **D-b. Magazyny budynków** — `logicstock` (`0x456B1D` limit 66 wpisów, `0x456B4D`
      dobro ≤ 66), `logicproduction` (`0x456BF2` dobro ≤ 65), `revmap` 66 dwordów
      (`0x456804`) → mapa bajtowa 127 jak w grze (S1).
- [ ] **D-c. Pojazdy** — `vehicletypes.ini` `logicgood` (`0x45FCC3` `cmp eax,0x37`),
      66 slotów (`0x45FA93`), pętla zapisu `staticobjects.inc` (`0x46AA70` `cmp ebx,0x37`),
      etykiety ładunku (`0x44D2E1` `cmp ebx,0x42`).
- [ ] **D-d. Handel** — zapis `tradeagreement` (`0x430CF0`, `0x430CFC` `cmp …,0x37`):
      oba dobra muszą być ≤ 55. **Priorytet najniższy** — handel da się przetestować
      bez edytora (mapa jest tekstowa, a parser gry `FUN_0041CAAC` nie limituje numeru dobra).
- [ ] **D-e. Plemię/zawody** — `tribetypes.ini` (`FUN_0045FE97`, 10 granic `0x37`/`0x42`
      pod `0x4602A5`–`0x4604DA`): job 56 („smolarz") i dobra 66+ odpadają.

## Rationale
Pełne UI wymaga nie tylko granic pętli, ale też powiększenia tablic stałego rozmiaru.
Obecne 3 patche są wystarczające technicznie (edytor startuje), ale **dotyczą wyłącznie
osy budynków i nie obejmują osi dobra w ogóle**.

**Rekomendacja 17.12.2026:** Etap D **nie jest bramką dla testu handlu** (patrz audyt
§7.1). Kolejność: D-f (budynki 55+) → D-a → D-b → D-e → D-c → D-d. Równolegle: testy
w grze (15.12, S4a, S1, S3-B1) i **S2a w grze** (parser `logicgood 0x415149`, tabela
`.rdata 0x4F6590`, pętle UI `0x4AA4AB`/`0x4AA58B`) — bo to one, nie edytor, blokują handel.
