# HANDOFF 2026-12-19 — S2a: handel dobrami 56..66

**Status: TEST W GRZE 19.12 (wieczór) — ZALICZONY dla handlu węglem 66**
(`usermaps\trade-test.c2m`, umowa `tradeagreement 1001 1 1 66 1` + `addgoods 66 10`
na magazynie AI; potwierdzenie użytkownika „działa handel węglem"; logi: `[slot66] ...
good=66 -> revmap slot=59 (S2a)` ×280 861, zero crashy). Szczegóły testu, mapa-fixture
i naprawa `hook_canenter_44b9fd`: [`HANDOFF-2026-12-19-S2a-TEST-MAPA-CANENTER.md`](HANDOFF-2026-12-19-S2a-TEST-MAPA-CANENTER.md).
Pozostałe kryteria §7 (panel 56..65, +/–, sumy, zapis/wczytanie) **nieskoordowane
jawnie** — handel 66 działa, reszta dóbr 56..65 nie była klikana.
Zakres świadomie wąski: **dobra 56..66** (nie 67..126).

## 1. Cel

Panel handlu (`FUN_004AA3D8`) miał trzy niezależne bariery na 55 (audyt 15.12,
`LIMIT-DOBR.md` §3b): parser `logicgood` (`cmp eax,0x37`), obie pętle UI
(`cmp edi,0x37`, `cmp esi,0x37`) oraz statyczna tabela kandydatów `.rdata 0x4F6590`.
Do tego `revmap[]` rekordu `vehicletype` (`+0x78`) było 66 **dwordami**, więc dobro 66
wypadało na `+0x180` (pole „tlsl"), a dobra ≥ 56 nie mieściły się w tablicach.
S2a zdejmuje te bariery dla dóbr **56..66**, wzorcem S1 (`revmap` → mapa **bajtowa**
127 wpisów, czytelnik przez `movsx` w code cave), **bez powiększania rekordu**.

## 2. Dowody z disasm (oryginalny `CN.PLMOD.exe`, `.ai/tmp/s4a/dis_s2a.py`)

| VA | oryginał | znaczenie |
|---|---|---|
| `0x414F19` | `6A 42` | `push 0x42` — init `revmap` = 66 dwordów |
| `0x414F24` | `F3 AB` | `rep stosd` (`0xFFFFFFFF`) |
| `0x415140` | `83 F8 01` / `jl` | parser: `good >= 1` |
| `0x415149` | `83 F8 37` / `jg` | parser: `good <= 0x37` (55) |
| `0x415152` | `C6 44 30 2C 01` | flaga `vt+0x2C+good = 1` |
| `0x415157` | `8B 4E 28` | `ecx = [vt+0x28]` (licznik slotów) |
| `0x41515A` | `89 4C 86 78` | `revmap[good] = ecx` jako **dword** (`vt+eax*4+0x78`) |
| `0x44B9BD` | `E8 2E BB FE FF` | `call 0x4374F0` (pobierz rekord vt) |
| `0x44B9C2` | `8B 4C 24 04` | `mov ecx,[esp+4]` (arg `good`) — **4 B** |
| `0x44B9C6` | `8B 54 88 78` | `mov edx,[eax+ecx*4+0x78]` — **4 B** (disp8!) |
| `0x44B9CA` | `83 FA FF` | `cmp edx,-1` |
| `0x44B9E8` | `8B 80 BC 00 00 00` | fallback `good 0x14` → `[vt+0xBC]` = `revmap[17]` |
| `0x44B9F0` | `8B 80 B8 00 00 00` | fallback `0x12/13/15/16` → `[vt+0xB8]` = `revmap[16]` |
| `0x4AA4AB` | `83 FF 37` / `jle` | pętla „extra” panelu 1..55 |
| `0x4AA58B` | `83 FE 37` / `jle` | lista „załadowane” 1..55 |
| `0x4F6590` | 7 × 14 dword | tabela kandydatów, dobra 1..55, 43 wolne sloty |

Skan 4836 funkcji (`.ai/tmp/s4a/scan_vt_revmap_sites.py`): **jedyny** czytelnik
`revmap` rekordu `vehicletype` to `FUN_0044B9BD`. Pozostałe trafienia `+0x78` to inne
struktury: `0x4119c4` (stride innej tablicy `×0x78`), `0x4b0fba`/`0x4c2ace` (wskaźnik
listy w obiekcie UI, `0x1DC` tylko jako rozmiar elementu w `FUN_004CEACF`).

Skan rekordu (`.ai/tmp/s4a/scan_vt_record_gap.py`): **zero** funkcji używających rekordu
`vehicletype` sięga do bajtów `0x64..0x72` ⇒ flagi `logicgood` dla dóbr 56..67
(`vt+0x2C+good` → `0x64..0x6F`) mieszczą się w wolnym obszarze przed `stockvector` (`+0x70`).

## 3. Zmiany w kodzie — EtapC (22 wpisy, `patches_ext.h` 903 → **925**)

Blok `/* === PHASE2-S2a === */` w `etapa_gen/patches_ext.h`, generator
`.ai/scripts/gen_phase2_s2a.py` (`--verify` / `--write`, idempotentny).

| VA | nowe bajty | co robi |
|---|---|---|
| `0x414F19` | `6A 7F` | `push 0x7F` — init 127 wpisów |
| `0x414F24` | `F3 AA` | `rep stosb` (127 × `0xFF`) |
| `0x41514B` | `42` | parser `good <= 0x42` (66) |
| `0x41515A` | `88 4C 06 78` | `mov [esi+eax+0x78],cl` — slot bajtem (slot ≤ 59) |
| `0x44B9C2` | `E9 D9 6C 0A 00 90 90 90` | `jmp 0x4F26A0` (8 B) |
| `0x4F26A0` | `8B 4C 24 04 0F BE 54 08 78 E9 1C 93 F5 FF` | cave: `mov ecx,[esp+4]`; `movsx edx,byte [eax+ecx+0x78]`; `jmp 0x44B9CA` |
| `0x44B9E8` | `0F BE 40 89 90 90` | `movsx eax,byte [eax+0x89]` — fallback `0x14` → `revmap[17]` |
| `0x44B9F0` | `0F BE 40 88 90 90` | `movsx eax,byte [eax+0x88]` — fallback `0x12/13/15/16` → `revmap[16]` |
| `0x4AA4AD` | `42` | pętla „extra” `good <= 66` |
| `0x4AA58D` | `42` | lista „załadowane” `good <= 66` |
| tabela `0x4F6590` | 11 dwordów | przypisanie dóbr 56..66 do wolnych slotów |

Przypisanie w tabeli (grupa\[indeks]): g1\[13]=57, g3\[8]=66, g3\[9]=58, g4\[10]=61,
g4\[11]=62, g4\[12]=63, g4\[13]=56, g5\[11]=59, g5\[12]=60, g6\[6]=64, g6\[7]=65.
Dobra bez własnego slotu w grupie trafiają do wiersza 6 przez pętlę „extra”.

Dlaczego cave: `mov edx,[eax+ecx*4+0x78]` to **4 bajty** (disp8), a `movsx edx,byte
[eax+ecx+0x78]` to 5 B — nie mieści się na miejscu. Trampolina MinHook dla `0x44B9BD`
kopiuje tylko 5 B `call 0x4374F0` i wraca pod `0x44B9C2`, więc skok do cave się wykonuje.
Cave `0x4F26A0..0x4F26AD` leży w zerach za S4a (ostatni wpis S4a kończy się `0x4F269E`).

## 4. Zmiany w kodzie — `cnmod_hook` (`hook_slot_44b9bd`)

Nowa gałąź (dotyczy tylko `good >= 66`): jeśli `good <= 67` i flaga `vt+0x2C+good != 0`,
hook **deleguje do oryginału** (`o_slot_44b9bd`) — oryginał przez cave zwraca
`revmap[good]` (49..59). W przeciwnym razie zostaje stary slot syntetyczny (`count`).

Dlaczego to **wymagane**: sumy kontenera (`FUN_0044B67B`) iterują `0..count-1`
(count = `[vt+0x28]` = 60), więc każde z dóbr 56..66 musi mieć **własny** slot < 60;
stary slot syntetyczny (`count` = 60) wypadłby poza zakres sum. Dla dóbr 1..55 nic się
nie zmienia (wracają do oryginału bez zmiany). Nowy log: `[slot66] ... -> revmap slot=N (S2a)`.

## 5. Zmiany w danych

`Data/logic/vehicletypes.ini` — dopisane `logicgood 56..66` w typach **1, 2, 3, 4, 6**
(49 → **60** wpisów; typ 5 „catapult” ma `stockslots 0` i zero dóbr — nietknięty).
Nagłówek CIF `0x1A0 → 0x1D7` (418 → 473 linii). Sloty: dobra 56..66 → **49..59**
(dobro 66 = slot 59). `lgps` **nietknięte** — parser `0x415128` nie ma limitu, więc wpis
≥ 56 nadpisałby `logiccommander` (`+0x1BC`).

- Backup: `Data/logic/vehicletypes.ini.bak_s2a_20261219_105816` (obok pliku).
- Generator: `.ai/scripts/add_s2a_vehiclegoods.py` (dry-run / `--write`, idempotentny).
- `ini_normalize.py`: **0 plików zmienionych**, 0 odtworzonych znaków, 0 linii mojibake.
- Silnik ładuje `data\logic\vehicletypes.ini` (string w EXE `0x10046B`); `.cif` to fallback.

Bezpieczeństwo układu rekordu (`stride 0x1DC`, bez powiększania):

| zapis | offset | zakres | kolizja |
|---|---|---|---|
| flagi `+0x2C+good` | `0x2C` | 56..66 → `0x64..0x6E` | brak — wolne (skan 0x64..0x72 = 0) |
| `revmap[good]` | `0x78` | 0..126 → `0x78..0xF6` | brak — przed `+0x180` |
| sloty kontenera | `+0x338`/`+0x37A`/`+0x3BC` | 60 slotów < 66 B | brak |

**Uwaga:** `revmap` po S2a wypełnia tylko `0x78..0xF6` (127 B) zamiast dawnych
`0x78..0x17F` (264 B). Strefa `0xF7..0x17F` nie ma żadnego czytelnika (skan wyżej),
więc ewentualne stare bajty są nieszkodliwe.

## 6. Weryfikacja automatyczna (wykonana)

| sprawdzenie | wynik |
|---|---|
| `python .ai\scripts\gen_phase2_s2a.py --verify` | WYNIK OK — 8 miejsc kodu + skok, 14 B zer w cave, 11 wolnych slotów tabeli, brak duplikatów, brak kolizji z 903 wpisami |
| `python .ai\scripts\test_phase2_s2a_layout.py` | WYNIK OK — 60 slotów w 5 typach, `revmap[56..66]` = 49..59, flagi ustawione, `lgps` ≤ 55, wiersze panelu `[0, 8, 7, 10, 14, 13, 8]` bez duplikatów, nazwy `goods.ini` i `goodtypes.ini` na miejscu |
| `python .ai\scripts\add_s2a_vehiclegoods.py` (dry-run po zapisie) | nic do zrobienia (idempotentny) |
| `python .ai\scripts\ini_normalize.py` | 0 zmian |
| `python .ai\scripts\audit_good_bounds.py` | exit 0 |
| `python .ai\scripts\gen_phase2_s4a.py --verify` | WYNIK OK (S4a nietknięte) |
| `build_all.bat` | OK (oba DLL) |
| `check_dll_s2a.py` | teksty/wpisy S2a obecne w obu DLL |

Artefakty (po buildzie):

| plik | rozmiar | SHA256 |
|---|---|---|
| `EtapC.dll` | 116 736 B | `52C6E9C65ECFBC81F928C9398B8FA7CF43F054AC672766F3E795D01D13A1FA86` |
| `cnmod_hook.dll` | 281 600 B | `5A4CFF2DA72663697A6DD9E8C9B7F7842B241ADC46163C146D92316C801E67CE` |
| `patches_ext.h` | 925 wpisów | (+22 wobec 903) |

Backup pełny: `G:\Games\CnMod-backups\S2a_<stamp>\` (EtapC.dll, cnmod_hook.dll,
CN.PLMOD.exe, patches_ext.h, vehicletypes.ini — stan sprzed builda).

## 7. Kryteria testu w grze (do zrobienia)

1. **Start bez crasha** — `logs\crash.txt` 0 B; `logs\etapc.log` pokazuje aplikację
   wpisów (925) bez błędów `VirtualProtect`/`mismatch`.
2. **Panel handlu** (statek/kontener): zakładki 1..6 pokazują dobra 56..66 pod nazwami
   z `goods.ini`: 56 Zdobycz, 57 Owca, 58 Wół, 59 Wózek ręczny, 60 Zaprzęg,
   61 Drakkar, 62 Karvi, 63 Katapulta, 64 Skrzynia, 65 Wszystko (66 Węgiel).
   (Nazwy 56..65 to **placeholdery waniliowe** — patrz §10 punkt 1.)
3. **Załadowane / +/–**: załadowanie dobra 66 (Węgiel) i 57 (Owca) do **jednego**
   kontenera — oba naraz, ilości osobne, po odjęciu jednego drugie nie znika.
4. **Sumy kontenera** (zajęte/wolne) zmieniają się o poprawną ilość po każdym +/–.
5. **Log `logs\cnmod_hook.log`**: linie `[slot66] ... good=66 -> revmap slot=59 (S2a)`
   (dla 56..66: 49..59). Brak `-> slot=60` dla 66.
6. **Handel/barter** z osadą: dobro 56..66 przechodzi (w transakcji i transporcie).
7. **Zapis gry → wczytanie** bez crasha; stare zapisy nadal się otwierają
   (layout rekordu i stride nietknięte → format zapisu bez zmian).

Kryterium obalenia (gdy test padnie): jeśli panel pokaże tylko część dóbr lub slot
w logu ≠ 49..59 — sprawdź `logicgood` w INI (parser wczytuje 60 wpisów; jeśli mniej,
`vehicletypes.ini` nie jest tym, który wczytuje gra) oraz czy `EtapC` (925) w ogóle
wstrzyknął się (`logs\etapc.log`).

## 8. Rollback

1. Zamknij grę. 2. Przywróć `G:\Games\CnMod-backups\S2a_<stamp>\{EtapC.dll,cnmod_hook.dll}`
do katalogu gry i `Data\logic\vehicletypes.ini.bak_s2a_20261219_105816` na
`Data\logic\vehicletypes.ini`. 3. (Źródła) `git revert <commit S2a>` — blok
`PHASE2-S2a` w `patches_ext.h` i gałąź S2a w `hook_slot_44b9bd` są samodzielne.

## 9. Pliki dotknięte

- `etapa_gen/patches_ext.h` (+22 wpisy, blok `PHASE2-S2a`)
- `cnmod_hook/src/main.cpp` (`VT_GOOD_FLAG`, `VT_FLAG_MAX`, gałąź S2a w `hook_slot_44b9bd`)
- `.ai/scripts/gen_phase2_s2a.py` (nowy generator + weryfikacja)
- `.ai/scripts/add_s2a_vehiclegoods.py` (nowy; dane + backup)
- `.ai/scripts/test_phase2_s2a_layout.py` (nowy test układu)
- `.ai/tmp/s4a/dis_s2a.py`, `check_s2a_cave2.py`, `check_dll_s2a.py`,
  `list_vt_goods.py`, `scan_vehicletype_loader.py`, `check_enc.py` (dowody/narzędzia)
- `.ai/docs/LIMIT-DOBR.md` (§3b.1), `.ai/docs/HANDOFF-2026-12-19-S2a-HANDEL-56-66.md`,
  `.ai/docs/INDEX.md`
- Poza gitem: `Data/logic/vehicletypes.ini` (+ backup `*.bak_s2a_20261219_105816`)
- DLL w katalogu gry: `EtapC.dll`, `cnmod_hook.dll` (po buildzie)
- **Nietknięte** (WIP użytkownika): `cnmod_hook/src/hooks/hook_category.cpp/.h`

## 10. Otwarte / ryzyka

1. **Nazwy 56..65** (`Data/text/.../goods.ini`): nadal waniliowe placeholdery
   (Zdobycz/Owca/Wół/…), a `goodtypes.ini` (live) nazywa je textile/clothing/salt/iron
   ore/coal/… — **rozbieżność danych, nie kodu**. S2a tylko pokazuje te dobra w panelu;
   popsucie nazw wymaga decyzji użytkownika (goods.ini + `goodtypes.ini` razem).
2. **Dobra 67..126** — poza S2a. Nadal blokują: flagi `+0x2C` (brak miejsca poza 0x6F),
   `lgps` `+0x184` (55 B) oraz decyzje o powiększeniu rekordu (S2). Dobro 67 nie ma
   `logicgood` — w panelu się nie pojawi.
3. **Slot syntetyczny** (`count`) dla dóbr ≥ 67 nadal istnieje w `hook_slot_44b9bd` —
   działa jak przed S2a (jeden dodatkowy slot; nadal nie można wieźć dwóch różnych
   dóbr ≥ 67 naraz).
4. **Edytor map** (Etap D) — `logicgood` pojazdu w edytorze nadal ≤ 55; S2a dotyczy
   wyłącznie silnika gry (`CN.PLMOD.exe`). Mapy `.inc` i zapis gry bez zmian.
5. Testy w grze z poprzednich sesji nadal czekają na wykonanie: strażnik `GetGoodString`
   (15.12), S4a, S1, S3-B1.
6. Dalszy krok po zielonym teście S2a: decyzja co do **S2 (67..126)** — wymaga
   powiększenia rekordu `vehicletype` lub osobnej mapy flag poza rekordem.

## 11. Wynik testu w grze (19.12, wieczór) — ZALICZONY dla handlu węglem

- **Mapa testowa:** `usermaps\trade-test.c2m` (mapa użytkownika, edytor) — umowa
  `tradeagreement 1001 1 1 66 1` (1 Woda → 1 Węgiel) na magazynie AI `1001`
  (`sethouse 1 "viking stock" 2 1 46 52 1001`), `addgoods 66 10` dopisane do
  magazynu. Patch pliku: `.ai/scripts/patch_trade_test_c2m.py` (map.dat bajt w bajt,
  backup `trade-test.c2m.bak_s2a_20261219_123048`).
- **Wynik:** użytkownik potwierdza: **„działa handel węglem"**.
- **Logi sesji po naprawie `cnmod_hook`:** `[slot66] ... good=66 -> revmap slot=59 (S2a)`
  (280 861 wywołań, slot 59 zgodny z przewidywaniem), `[canenter] ... unitIdx=... caller=0041dba4`
  (naprawiona sygnatura `ret 4`), `[exit]` bez błędów, `logs\crash.txt` bez nowych wpisów
  (ostatni wpis = crash sprzed naprawy `canenter`, 12:06).
- **Kryteria §7:** 1 (start bez crasha) ✔, 5 (log slot=59) ✔, 6 (handel/barter 66) ✔;
  2/3/4/7 (panel 56..65, +/– dwóch dóbr, sumy, zapis/wczytanie) — niepotwierdzone jawnie.
- **Naprawa towarzysząca:** `hook_canenter_44b9fd` w `cnmod_hook` miał błędną sygnaturę
  (`ret 8`, 2 argi) — crash `0xC0000096` przy pierwszym `attachtovehicle` na mapie z
  wózkiem. Naprawione na `ret 4` (1 arg `unitIdx`); szczegóły i dowody w
  [`HANDOFF-2026-12-19-S2a-TEST-MAPA-CANENTER.md`](HANDOFF-2026-12-19-S2a-TEST-MAPA-CANENTER.md).
- **Fixture `CN.PLMAPS\S2A_HANDEL`** (generator `.ai/scripts/make_s2a_trade_map.py`):
  utworzony, ale **niewykorzystany** (użytkownik zrobił własną mapę w edytorze).
  Znana usterka: umowy `... 4 2` zamiast `5 2` (4 = pszenica, nie drewno) — do poprawy,
  jeśli fixture będzie kiedyś użyty.
