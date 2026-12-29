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
- **Do zrobienia (stan 26.12):** pełne **D-e** (`tribetypes.ini`) — zrobione 29.12, patrz niżej.
- **Aktualizacja 26.12.2026 — D-b (zamknięte), D-c (pojazdy 0..126), D-d (`tradeagreement` 1..126) WDROŻONE:**
  `gen_editor_df.py` / `etapd/src/patches.h` 349 → **379 wpisów** (`--verify` OK). D-b było już pokryte przez D-f
  (`0x456B1D` celowe `0x42`, max w danych 51). D-c (28 wpisów, cave `0x4DE840..0x4DE8C7`): `vehicletype` `revmap`
  bajtowa 127 B, flagi 67..126 w `+0xF7..+0x132`, E7/E7b zapis `staticobjects.inc`, E9 guard 66. D-d (2 wpisy):
  `0x430CF0`/`0x430CFC` `0x37→0x7E`. `EtapD.dll` 86 016 B SHA `FE60A065…D96C`, backup `EtapD_D-cd_20261226-210406\`.
  Test żywego RAM obu edytorów: `379/379 ok`, `vt 1..4,6` `slots=64`, `rev[66..70]=59..63`, `f66=1`, `f67..70=[1,1,1,1]`.
  Handoff: [`HANDOFF-2026-12-26-D-b-D-c-D-d-MAGAZYNY-POJAZDY-HANDEL.md`](HANDOFF-2026-12-26-D-b-D-c-D-d-MAGAZYNY-POJAZDY-HANDEL.md).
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

## Aktualizacja 28.12.2026 — Lsc (sterta węgla w oknie „Wstawianie elementów otoczenia”) WDROŻONY

- **Dwie przyczyny:** (1) **dane** — paleta `random_groups_landscapes_edit_external.cif`
  (obie kopie) nie miała grupy `Coal` z `coal pile 01`; `.ai/scripts/add_coal_pile.py`
  dokłada 9 linii body (nagłówek `0x627→0x630`, 45 004 B, MD5
  `D7F656E4D2637FA8655B997B7073695F`, backup `.bak_coalpalette_20261227_232944`);
  (2) **kod** — `FUN_004742df` miał `landscapetypes` (`DAT_005542a0`) tylko 88 rekordów
  (`0x35A0`, init/guard `0x58`) ⇒ LT ≥ 88 (`coal` 88, `textile` 89, `saltpeter` 90) pomijane.
- **Patch:** 3 wpisy w `gen_editor_df.py` / `etapd/src/patches.h` (379 → **382**, `--verify` OK):
  `0x474311` `0x35A0→0x4D64`, `0x47432D` `0x58→0x7F`, `0x4743F6` `0x58→0x7F`.
  `EtapD.dll` 86 528 B SHA `4921A340…A96E46`, `launcher_editor.exe` 44 544 B SHA
  `0D76D46A…C030B9`; backup `G:\Games\CnMod-backups\EtapD_Lsc_20261228-213013\`;
  `logs/etapd.log`: `382/382 ok`.
- **Test żywy (Edytor podstawowy):** `DAT_005542a0` 127 rekordów, rekord 88 = `coal`
  (`land=1 maxval=6 actions=2 flags=0x18`); paleta `Goods`/`All Groups` = 68 pozycji,
  rekord 194 = `Coal`, klik mapy (350,850) rysuje stertę; zapis `0xE104` daje parę
  `coal_persist_out.c2m` (137 834 B) + `.c2e`, po ponownym otwarciu sterta widoczna.
  Kontrola: nowy DLL + stara paleta = 67; stary DLL + stara paleta = 67.
- **Uwaga:** wcześniejszy wynik 12 639 B przy `WM_COMMAND 0xE103` na `.c2m` to niezależne
  od Lsc zachowanie (identyczny SHA na starym i nowym DLL); pełny zapis przez `0xE104`.
- Szczegóły: [`HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md`](HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md),
  `LIMIT-DOBR.md` §3c.5.

## Aktualizacja 29.12.2026 - D-e (pełne `tribetypes.ini`: zawody 0..56, dobra 0..126) WDROŻONE

- **Kod:** `gen_editor_df.py` → `etapd/src/patches.h` **382→585 wpisów** (203 nowe D-e,
  `--verify` OK). Rekord plemienia `0x282F0→0x2A280` (pula `0x697B60→0x6EA900`, dword stride
  `0x6B82→0xA8A0`) z ogonem `allowjob` 57 B (`0x282F0`), `allowgood`/`allowequip` 127 B
  (`0x2832C`/`0x283AC`), `allowvehicle` 7 B (`0x2842C`), `needforjob` 57×`0x14` (`0x28434`),
  `needforgood`/`needforequip` 127×`0x14` (`0x288A8`/`0x29294`), `trainforgood` 127×4 (`0x29C80`),
  `prodmap` 127×8 (`0x29E7C`); `setatomic` init `0x1420→0x147C`. Aktor `0x7430→0xC790`
  (pula `0xF9740/0xF9744`, dword stride `0x12A0→0x31E4`, tablice `jobs B 0x7430`, `goods A 0x8906`,
  `goods A2 0x9DDC`, `goods B 0xB2B2`, wiersz `0x7F`). Parser/konsumenci: granice zawodów
  `0x38→0x39`, dóbr `0x42→0x7F`, `jobEnablesEquipment item` `0x37→0x38`, `0x45E168` `0x42→0x43`.
  Celowo bez zmian: `FUN_004A112B` (`0x4A130A`/`0x4A137D`, bufor 66 wpisów `this+0x71C`) i
  `DAT_005582b8`/`FUN_0047b958` (Lsc).
- **Build:** `EtapD.dll` 93 696 B SHA `88A837ED…901B`, `launcher_editor.exe` 44 544 B SHA
  `CF17AE9B…DE81`; backup `G:\Games\CnMod-backups\EtapD_De_20261228-231526\`.
- **Test:** `logs/etapd.log` `585/585 ok` w obu edytorach, `crash.txt` 0 B; żywy RAM
  (`Edytor podstawowy.exe`): plemiona 1..4 `allowjob[56]=1`, `allowgood[66]=1`, `allowhouse[57]=1`,
  `allowvehicle[6]=1`, `needforjob[56]=[10,1,8,0,0]`; zawód 56 `goodList=[66]`, `jobDefaultGood=66`,
  `trainforjob[56]=10`, `prodmap[66]=(56,57)`; `setatomic[56]` = `0x4C/0x4C/0x2F/0x33/0x58`.
  Otwarcie `coal_persist_out.c2m` (regresja Lsc) OK. Użytkownik: „przetestowałem i działało”.
- Szczegóły: [`HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md`](HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md),
  `LIMIT-DOBR.md` §3c.6. **Etap D zamknięty.**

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
- [x] **D-b. Magazyny budynków (26.12.2026 — zamknięte, już w D-f)** — `logicstock`
      (`0x456B4D` `0x7E`), `logicproduction` (`0x456BF2` `0x7F` + zapis bajtowy),
      `revmap` (`0x456804` → mapa bajtowa 127). `0x456B1D` celowo zostaje `0x42`
      (`66×12=0x318` do `+0x37C`, max w danych 51).
- [x] **D-c. Pojazdy (26.12.2026, `379/379 ok` w obu edytorach)** — `vehicletype`
      `revmap` bajtowa 127 B (E5/E5b `0x45FA93`/`0x45FA9E`, E6c..f `0x45FCD4`/`0x474A91`/`0x474AB3`/`0x474ABB`),
      `logicgood` 1..126 z flagami 67..126 w `+0xF7..+0x132` (E6a/b `0x45FCC3`/`0x45FCCC`),
      zapis `staticobjects.inc` (E7/E7b `0x46AA70`/`0x46AA35`), etykiety ładunku (E9 `0x44D2E0`, guard 66).
- [x] **D-d. Handel (26.12.2026, `379/379 ok` w obu edytorach)** — zapis `tradeagreement`
      (`0x430CF0`, `0x430CFC` `cmp …,0x37→0x7E`): oba dobra `1..126`.
- [x] **Lsc. Paleta otoczenia / sterta węgla (28.12.2026, `382/382 ok` w Edytorze podstawowym)** —
      dane: grupa `Coal` + `coal pile 01` w obu kopiach `random_groups_landscapes_edit_external.cif`
      (`add_coal_pile.py`); kod: `FUN_004742df` 88→127 rekordów `landscapetypes`
      (`0x474311`/`0x47432D`/`0x4743F6`). Szczegóły:
      [`HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md`](HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md).
- [x] **D-e. Plemię/zawody (29.12.2026, `585/585 ok` w obu edytorach)** —
      `tribetypes.ini` (`FUN_0045FE97`): zawody 0..56, dobra 0..126, domy 0..126;
      rekord plemienia `0x282F0→0x2A280` (pula `0x6EA900`, ogon `allowjob`/`allowgood`/
      `allowequip`/`needfor*`/`trainforgood`/`prodmap`), aktor `0x7430→0xC790`
      (pula `0xF9740`, tablice `jobs B`/`goods A`/`A2`/`B` na ogonie), granice
      zawodów `0x38→0x39`, dóbr `0x42→0x7F`; 203 wpisy (382→**585**). Test żywy RAM +
      test użytkownika. Szczegóły:
      [`HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md`](HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md).

## Rationale
Pełne UI wymaga nie tylko granic pętli, ale też powiększenia tablic stałego rozmiaru.
Obecne 3 patche są wystarczające technicznie (edytor startuje), ale **dotyczą wyłącznie
osy budynków i nie obejmują osi dobra w ogóle**.

**Rekomendacja 17.12.2026:** Etap D **nie jest bramką dla testu handlu** (patrz audyt
§7.1). Kolejność: D-f (budynki 55+) → D-a → D-b → D-e → D-c → D-d. Równolegle: testy
w grze (15.12, S4a, S1, S3-B1) i **S2a w grze** (parser `logicgood 0x415149`, tabela
`.rdata 0x4F6590`, pętle UI `0x4AA4AB`/`0x4AA58B`) — bo to one, nie edytor, blokują handel.
