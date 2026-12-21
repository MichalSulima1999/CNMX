# HANDOFF 2026-12-21 — S2-2: rekord instancji pojazdu `0x54C → 0x6D0` + migracja starego zapisu

## 1. Cel i decyzje

**Cel:** powiększyć zapisywany rekord instancji pojazdu (pula `DAT_00510BE0`,
baza `DAT_00510BE4` = menedżer) z `0x54C` do `0x6D0` i przenieść trzy tablice
ilości na slot z 66 B do 127 B, tak aby pojazdy mogły obsłużyć dobra 67..126
(sloty z `revmap` 127 po S2a/S2-1). Etap S2-2 wg
[`PLAN-2026-12-19-S2-PROJEKCJA.md`](PLAN-2026-12-19-S2-PROJEKCJA.md),
decyzja S2-0 = **opcja B** (powiększenie rekordu + migracja loadera,
wzorzec S4a `FUN_0042688A`).

**Layout (pakowany):**

| obszar | offset | rozmiar | uwaga |
|---|---|---|---|
| prefiks | `+0x000..+0x337` | `0x338` B | bez zmian |
| stare tablice | `+0x338..+0x3FF` | `0xC8` B | po S2-2 **padding zerowy** (T1+T2+T3 = `0xC6` B + 2 B zapasu) |
| manifest | `+0x400..+0x4FC` | `0xFC` B | **bez zmian** (21 × 12 B; sub-obiekt ma bazę `instance+0x338`, pola `+0xC8/+0xCC/+0xD0` → `+0x400/+0x404/+0x408`) |
| stary ogon | `+0x4FC..+0x54C` | `0x50` B | kopiowany bez zmian |
| **T1** | `+0x54C..+0x5CA` | `0x7F` B | dawniej `+0x338`, 66 B → 127 B |
| **T2** | `+0x5CB..+0x649` | `0x7F` B | dawniej `+0x37A`, 66 B → 127 B |
| **T3** | `+0x64A..+0x6C8` | `0x7F` B | dawniej `+0x3BC`, 66 B → 127 B |
| wyrównanie | `+0x6C9..+0x6CF` | `7` B | zero |
| **stride** | | **`0x6D0`** | 200 rekordów = `0x55280` B |

**Decyzja o pakowaniu (odstępstwo od notatki w planie):** planowa notatka
przewidywała offsety `+0x54C/+0x5CD/+0x64E`; zaimplementowano układ **pakowany
bez luk**: T1 `+0x54C` (127 B → koniec `+0x5CA`), T2 `+0x5CB`, T3 `+0x64A`,
koniec `+0x6C8`, 7 B wyrównania do `0x6D0`. Wszystkie odczyty/zapisy tablic
idą przez offsety patchowane w `EtapC`, więc układ jest wewnętrznie spójny;
manifest i baza sub-obiektu `+0x338` zostały nietknięte.

**Twarde ograniczenia:** `0x7F` tylko jako górna granica (nigdy indeks),
`jobDefaultGood 56 66`, strażnik `hook_gate_431f37`, guard `0x0005FD04`,
nazwy DLL/katalogów/logów — nietknięte. Nie dotykano WIP użytkownika
`cnmod_hook/src/hooks/hook_category.cpp/.h`. Brak zmian w danych gry
(`Data/`, `CN.PLMOD/`).

---

## 2. Dowody

### 2.1 Skan stride `0x54C` w `.text` (capstone)

259 surowych trafień stałej `0x54C`:

- **246 × `imul ...,0x54C`** i **7 × `add ...,0x54C`** (m.in. krok pętli init
  `0x40B65C`) — 253 stron,
- **2 × `push 0x54C`**: `0x40B687` (argument stride dla `FUN_00430CC1`),
  `0x436A86` (`memset` w konstruktorze `FUN_00436A75`),
- **1 × `mov reg,0x42360`** @ `0x40B633` — rozmiar puli nowej gry w
  `FUN_0040B608` (`200 × 0x54C = 0x42360`; służy też jako rozmiar
  `operator_new` i `memset` całej puli),
- **4 fałszywe trafienia UI** (pole `+0x54C` struktury okna, NIE stride):
  `0x4C1F3D`, `0x4C2153`, `0x4C2DFB`, `0x4C2E60`.

Po wykluczeniu UI: **256 stron stride/puli** (246 + 7 + 2 + 1).

### 2.2 Offsety trzech tablic kontenera (11 stron)

| tablica | dawne offsety (strony) | nowe |
|---|---|---|
| T1 | `0x44B650`, `0x44B68F`, `0x44B6EC`, `0x44B70A` (`+0x338`) | `+0x54C` |
| T2 | `0x44B762`, `0x44B786`, `0x44B7FE`, `0x44B81C` (`+0x37A`) | `+0x5CB` |
| T3 | `0x44B851`, `0x44B892`, `0x44B8D8` (`+0x3BC`) | `+0x64A` |

Semantyka (pseudo-decomp w
`C:\Users\Michael1099\AppData\Local\Temp\opencode\game_pseudo_all\functions\`):

- `FUN_0044B634/B67B/B6A3` = T1 (odczyt/suma/zapis);
- `FUN_0044B746/B772/B7B5` = T2;
- `FUN_0044B8BC/B83D/B865` = T3;
- sumy iterują dynamicznie po `vt+0x28` (licznik wpisów `logicgood`),
  a nie po stałej 66 — bez zmian;
- manifest: `FUN_0044B8E8/B910/B96E` dostają bazę `instance+0x338` i sięgają
  wyłącznie `+0xC8/+0xCC/+0xD0` (czyli `+0x400/+0x404/+0x408`) — dlatego
  wyzerowanie `+0x338..+0x3FF` jest bezpieczne; wywołania `0x44B72F`
  i `0x44B829` przekazujące `this+0x338` **nie są patchowane**.
- wyjątki dysplajsmentów (NIE patchowane): `0x41A276` (`sub esp`),
  `0x4C4FD8` (`push`/memset UI), `0x44A771`/`0x44AF35` (listy UI).

### 2.3 Format zapisu i loader/saver puli

- Menedżer: `this+0x04` = liczba rekordów, `this+0x08` = **stride z pliku**,
  `this+0x10` = liczba zapisanych rekordów (`m10`), `this+0x1C` = baza puli.
- Loader `FUN_0040B7B1` (`thiscall(reader)`, `ret 4`, zwraca `this` w EAX):
  czyta nagłówek bloku `ahax` (0x18 B = `[count, stride, …]`), alokuje
  `count * stride` (patch `0x40B7F2` daje `*0x6D0`) i zeruje cały bufor,
  następnie `FUN_00430D1B` czyta rekordy pod `i * stride_z_pliku`.
- Saver `FUN_0040B77D` → `FUN_00430DD0` zapisuje `this+0x08`, więc po migracji
  kolejny zapis jest już z `0x6D0`.
- Skan 7 zapisów w `Saves/singleplayer/savegames/*.sav`: wszystkie mają blok
  `hoix ahax` puli pojazdów `count=200`, `stride=0x54C`, `m10` = 1, 1, 0, 1, 1,
  3, 2 (kolejno `user_001..007`). Żaden plik nie był modyfikowany.

---

## 3. Implementacja — EtapC (`etapa_gen/patches_ext.h`)

Blok `PHASE2-S2-2` (linie 1309–1585): **267 nowych wpisów**, tabela
`PATCHES[]` **946 → 1213**:

| grupa | liczba | miejsca | zmiana |
|---|---:|---|---|
| `imul` stride | 246 | lista w `.ai/scripts/gen_phase2_s2_2_sites.py` | `0x54C → 0x6D0` |
| `add` stride | 7 | m.in. `0x40A4E1`, `0x40B65C`, `0x40B81D`, `0x440D75`, `0x449864`, `0x48FE34`, `0x48FEC0` | `0x54C → 0x6D0` |
| `push` stride | 2 | `0x40B687`, `0x436A86` | `0x54C → 0x6D0` |
| pula nowej gry | 1 | `0x40B633` (`mov ebx,0x42360`) | `200 × 0x6D0 = 0x55280` |
| tablice T1/T2/T3 | 11 | patrz §2.2 | `+0x338→+0x54C`, `+0x37A→+0x5CB`, `+0x3BC→+0x64A` |

Wszystkie wpisy to edycje 4-bajtowych pól w miejscu — **zero code cave'ów**,
brak kolizji z istniejącymi 946 wpisami. Uwaga: przy pierwszej wersji
generatora wpis dla puli miał błędnie `0x55400` (zamiast `0x55280`);
poprawiono na `0x55280 = 200 × 0x6D0` i przebudowano `EtapC.dll` przed
zamknięciem tego etapu.

Generator: `.ai/scripts/gen_phase2_s2_2.py` (`--verify` / `--write`, idempotentny),
listy stron: `.ai/scripts/gen_phase2_s2_2_sites.py`.

---

## 4. Implementacja — `cnmod_hook` (`cnmod_hook/src/main.cpp`)

Dodano stałą `VA_VEHICLE_POOL_LOAD = 0x40B7B1`, typ
`FnVehiclePoolLoad` (`__thiscall(void* self, void* reader)`, zwrot `void*`,
`ret 4` — zgodne z oryginałem i wzorcem `hook_stack_pool_load`) oraz hook
`hook_vehicle_pool_load` rejestrowany przez
`install_one("vehicle_pool_load(40B7B1)", …)` bezpośrednio po
`stack_pool_load(42688A)`. Liczba wywołań `install_one` w `main.cpp`:
41 → **42**.

Po wywołaniu oryginału hook sprawdza `mgr[2]` (`this+0x08` = stride z pliku):

- `0` → log `[save] pula pojazdow: brak bloku w zapisie (stride=0) - pomijam`;
- `0x6D0` → log `[save] pula pojazdow: stride 0x6D0 (zapis aktualny) - bez migracji`;
- inny niż `0x54C` → log błędu i brak migracji;
- `pool == NULL && count != 0` lub `count > 200` → log błędu i brak migracji;
- `0x54C` → migracja od końca (`i = count-1 … 0`):
  1. `memmove(dst, src, 0x54C)` (`i*0x54C → i*0x6D0`),
  2. `memcpy(dst+0x54C, dst+0x338, 66)`, `memcpy(dst+0x5CB, dst+0x37A, 66)`,
     `memcpy(dst+0x64A, dst+0x3BC, 66)`,
  3. zerowanie `61 B` ogonów każdej nowej tablicy (bajty 66..126),
  4. zerowanie `7 B` wyrównania `+0x6C9..+0x6D0`,
  5. zerowanie starych tablic i zapasu `+0x338..+0x400` (`0xC8` B),
  6. `mgr[2] = 0x6D0` oraz log
     `[save] pula pojazdow: MIGRACJA stride 0x54C -> 0x6D0 (%u rekordow)`.

Kolejność od końca jest bezpieczna: `dst_i = i*0x6D0` nie nadpisuje źródeł
rekordów `j < i`, a rekordy `j > i` są już przeniesione pod większe offsety.

---

## 5. Weryfikacja statyczna

| krok | wynik |
|---|---|
| `python .ai/scripts/gen_phase2_s2_2.py --verify` | **OK** — 255 stride + 1 pula + 11 tablic = 267 wpisów; opcody i unikalność wzorców OK, 0 kolizji z 946 wpisami, geometria OK, markery `begin=1 end=1` |
| `python .ai/scripts/test_phase2_s2_2_layout.py` | **OK** — geometria (T1/T2/T3, manifest, pad 7 B), pula `0x42360 → 0x55280`, 267 wpisów; symulacja migracji na wszystkich 7 zapisach (`user_001..007.sav`): prefiks, manifest, stary ogon, 3 tablice i zerowanie starego obszaru zgodne |
| `python .ai/scripts/audit_good_bounds.py` | `PATCHES[]`: **1213** wpisów, exit 0 |
| `python .ai/scripts/ini_normalize.py` (dry-run) | **0** zmienionych plików (brak edycji danych) |
| build `etapc\build.bat` (gra zamknięta — brak procesu gry) | **OK** — `EtapC.dll` **124 416 B**, SHA256 `C325802B61039ABFF4680757B4BF841D90025582A8C156BA1F0B8ECFD2DEB690` |
| build `build_all.bat` wcześniej (przed poprawką puli; `cnmod_hook` bez zmian) | `cnmod_hook.dll` **283 136 B**, SHA256 `3B80C0EE28739BA46A2BFD5B53BD9AFEEBDD8C26C64523285A68026753F0AEE8` |
| `python .ai/scripts/verify_s22_dll.py` | **OK** — 7 unikalnych opisów `S2-2:` w `EtapC.dll` (scalane przez kompilator); w `cnmod_hook.dll` obecne instalacja hooka i wszystkie komunikaty logu |
| objdump `hook_vehicle_pool_load` | epilog `ret $0x4`, `cmp $0x54c/%0x6d0` i `imul $0x6d0` — zgodne z `thiscall(reader) ret 4` |

**Backupy DLL:**

- przed S2-2 (20261221-213054):
  `G:\Games\CnMod-backups\EtapC-20261221-213054-pre-S2-2.dll` (118 272 B),
  `G:\Games\CnMod-backups\cnmod_hook-20261221-213054-pre-S2-2.dll` (281 600 B),
  `G:\Games\CnMod-backups\patches_ext-20261221-213054-pre-S2-2.h`;
- finalny komplet po S2-2:
  `G:\Games\CnMod-backups\S2-2_20261221-213348\` (`EtapC.dll`, `cnmod_hook.dll`,
  `patches_ext.h`).

---

## 6. Test w grze — DO WYKONANIA

### 6.1 Start

1. Gra zamknięta ✅ (build i podmiana DLL zrobione przy zamkniętej grze).
2. Start gry → `logs/etapc.log`: **`patches applied: 1213/1213 ok`**.
3. `logs/crash.txt` = **0 B**.

### 6.2 Kryteria odbioru

| # | czynność | oczekiwanie |
|---|---|---|
| K1 | wczytaj **stary zapis** z pulą `0x54C` (np. `user_001..007.sav`) | gra wczytuje się bez crashu; w `logs/cnmod_hook.log` jest `[save] pula pojazdow: MIGRACJA stride 0x54C -> 0x6D0 (200 rekordow)` |
| K2 | sprawdź pojazdy/kontenery z wczytanego zapisu (ładunek, handel, transport) | zawartość i ilości ładunku bez zmian (regresja) |
| K3 | zapisz grę, odczytaj plik `.sav` skanem (`.ai/scripts/inspect_s22_saves.py` lub parser `test_phase2_s2_2_layout.py`) | blok `ahax` puli pojazdów ma `stride=0x6D0`; nowe zapisy nie powiększają się poza ~388 B na zapisany pojazd |
| K4 | wczytaj nowy zapis i ponownie zapisz | w logu `[save] pula pojazdow: stride 0x6D0 (zapis aktualny) - bez migracji`; brak drugiej migracji |
| K5 | handel/transport dóbr testowych 67..70 (S2-1) na nowym i starym zapisie | działa jak dotąd; brak ślizgania/zawieszki, `crash.txt` = 0 B |
| K6 | regresja: węgiel 66, inne dobra ≤ 66, start nowej gry | bez zmian, `patches applied: 1213/1213 ok` |
| K7 | test slotu ≥ 66 (dobro 73+) po dodaniu danych testowych lub realnego dobra | pojazd przyjmuje ładunek w slocie 66+, ilości przetrwają zapis/wczytanie bez crashu |

### 6.3 Kryteria obalenia

| objaw | co oznacza |
|---|---|
| `crash.txt` ≠ 0 B po wczytaniu starego zapisu (K1) | błąd migracji/offsetów lub stride — wrócić do `EtapC.dll` 118 272 B (`D43D6D67…D18E`) i `cnmod_hook.dll` 281 600 B (`DA96EA26…64CF`) z backupu `…-pre-S2-2` oraz tabeli `patches_ext-…-pre-S2-2.h` |
| `patches applied: < 1213/1213` | konflikt wpisów w `EtapC` (sprawdzić log `etapc.log`) |
| ładunek w pojeździe ginie/przesuwa się po wczytaniu starego zapisu | błąd remapowania tablic lub zerowania starego obszaru (sprawdzić kolejność `memmove`/`memcpy` i offsety T1/T2/T3) |
| w logu `nieznany stride` | zapis ma inny format niż `0x54C`/`0x6D0` — nie migrować na ślepo; zbadać plik |
| po zapisie `ahax` nadal ma `stride=0x54C` | saver nie zapisał `this+8` — sprawdzić, czy hook zdążył ustawić `mgr[2]` |

### 6.4 Ograniczenie testu

Dane testowe S2-1 to dobra 67..70 (sloty 60..63), więc K7 (slot ≥ 66)
wymaga chwilowego dodania dobra testowego 73+ (albo późniejszego S2-4/realnego
surowca). Migracja i układ rekordu są natomiast w pełni sprawdzalne na
istniejących zapisach (K1–K4) i symulacji `test_phase2_s2_2_layout.py`.

---

## 7. Ryzyka i uwagi

1. **Pamięć:** pula 200 rekordów rośnie z `0x42360` (271 200 B) do `0x55280`
   (348 800 B), czyli +77 600 B RAM.
2. **Pliki zapisu:** każdy zapisany rekord pojazdu ma +388 B (`0x184`);
   liczba rekordów w bloku `ahax` (`m10`) jest mała (0–3 w istniejących
   zapisach), więc przyrost pliku jest niewielki.
3. **Manifest** pozostaje pod `+0x400..+0x4FC`; baza sub-obiektu `+0x338`
   nadal obowiązuje (pola względne `+0xC8/+0xCC/+0xD0` nie zmienione).
4. **Stare obszary `+0x338..+0x3FF`** są zerowane w migracji; kod po
   S2-2 czyta tablice tylko z nowych offsetów `+0x54C/+0x5CB/+0x64A`.
5. **Hook `vehicle_pool_load`** działa po oryginalnym loaderze; jeśli w pliku
   nie ma bloku puli (`stride=0`) lub stride jest już `0x6D0`, nic nie zmienia.

---

## 8. Co dalej

- **Test w grze S2-2** wg §6 (stary zapis → migracja → zapis → nowy stride).
- **S2-3:** free-barter 127 + pętle krajowe → `0x7E` (osobny etap wg planu).
- **S2-4:** wycofanie danych testowych 67..70 (lub decyzja o realnych
  surowcach) po testach.
- Zaległe testy w grze: S1, S4a, S3-B1, strażnik `GetGoodString` 15.12,
  kryteria 2/3/4/7 S2a; M1 `cnmx-toolkit` po zielonym świetle użytkownika.
