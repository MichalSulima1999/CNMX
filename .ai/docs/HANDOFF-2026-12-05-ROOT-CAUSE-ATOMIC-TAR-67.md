# HANDOFF 2026-12-05 — Root cause braku produkcji taru (dobro 67): atomic 38 niedozwolony dla zawodu 56

**Data:** 2026-12-05
**Status:** przyczyna **potwierdzona dowodem runtime** (log) + disasem; poprawka **wdrożona
w danych** (`atomicForProduction 38 → 46` dla dobra 67); **test w grze do wykonania**.

---

## 1. Cel sesji

Domknięcie łańcucha dowodowego po teście N (04.12): pracownik smolarza z `selgood=67`
swoił drewno do chaty w nieskończoność, ale **nie wyprodukował taru** (dobro 67).
Pytanie: brak task setu produkcyjnego — dlaczego?

---

## 2. ROOT CAUSE (potwierdzony)

**Zawód 56 („smolarz") nie dopuszcza atomic 38, a `atomicForProduction` dobra 67 (= tar)
wskazywało właśnie na atomic 38.**

Skoro `atomicForProduction` dobra 66 (węgiel) zostało ręcznie zmienione z 38 na **46**
(21.10) — i węgiel działa — a tar (67) zachował waniliowe 38, to tar przegrywał
tę samą bramkę co węgiel przed 21.10.

### 2.1 Łańcuch bramek (dysasm `CN.PLMOD.exe`)

| Krok | Adres | Co robi |
|---|---|---|
| 1 | `0x47571E` (start produkcji w budynku) | `push -1; push dword ptr [ebp-0xc]`, gdzie `[ebp-0xc] = good_rec+0x4C` = **`atomicForProduction`**; `call 0x45C17B` |
| 2 | `0x45C17B` (wybór task setu) | `edi = atomic`; `esi = unit`; `eax = [esi+0x18]` = **job**; `ecx = pJobs + job*0x88` |
| 3 | **`0x45C1A6`** | `cmp byte ptr [edi + ecx + 0x24], 0` → **bitmapa `allowatomic` zawodu**; `je 0x45C1D5` → `xor al,al` → **fail** |
| 4 | `0x45C1C5` | `mov eax, [pTribe + (job*0x5C + tribe*0x6B82 + atomic)*4 + 0x20]` → id task setu; `-1` → iteracja po łańcuchu `baseatomics` (`job_rec+0x20`) |
| 5 | `0x45C1EC` | `mov [esi+0xAC0], eax` → task set trafia do jednostki |

### 2.2 Dane (bitmapa `allow[]`)

`Data/logic/jobtypes.ini`:

```
[jobtype] type 56 / name "smolarz"
    baseatomics 6
    allowatomic 46      <-- DODANE 20.10 (dla wegla)
    allowatomic 56
    allowatomic 52
    allowatomic 53
```

* Atomic **46** → dozwolony dla joba 56 (dodany 20.10 razem z `allowatomic 46`).
* Atomic **38** → dozwolony **tylko** dla joba **22** („fisher", `allowatomic …,38`).
  Krzyżówka `baseatomics 6 + allowatomic` potwierdza: job 56 nie ma 38.

### 2.3 Dowód runtime (log `logs/cnmod_hook.log`, sesja testu N)

```
[setAction] SMOLARZ unit=1d76add8 actionId=38 allow=0 param=-1 -> 0    | ab8=1  abc=0 ac0=51 ac8=39 ad0=0
[setAction] SMOLARZ unit=1db73f38 actionId=46 allow=1 param=-1 -> -255 | ab8=46 abc=1 ac0=88 ac8=37 ad0=0
```

* `actionId` w logu = `atomicForProduction` dobra `selgood` (**38** dla taru, **46** dla węgla).
* `allow=0` → `0x45C17B` zwróciło 0 (**fail**) → **`abc=0`** (flaga nie ustawiona).
  Dla węgla `abc=1` (sukces). `-> -255` to `AL=1` przy śmieciowych górnych bajtach EAX
  (funkcja ustawia tylko `AL`).
* `ac0` po failu = **51** (stary task set) — patrz 2.4.

### 2.4 Dlaczego pracownik „swoił drewno w nieskończoność"

**Kod przy `0x47571E` ignoruje wynik `0x45C17B`** i czyta `unit+0xAC0` (`0x475729`).
Przy failu `unit+0xAC0` **nie zostaje nadpisany** → jednostka wykonuje **stary** task set
(ten od dostawy drewna) → zapętla dostawę drewna zamiast produkować.

To wyjaśnia cały obraz z 04.12: `selgood=67`, bramka `0x42DA65` przepuszcza
(`AL=1`), drewno przychodzi do chaty, ale `prodFinish` dla 67 = 0 i brak
`0x431DDF` z `caller=00468a25` dla 67 — bo stan produkcji nigdy nie był osiągnięty.

### 2.5 Dobro i receptura biorą się z `selgood`, nie z task setu

| Fakt | Adres |
|---|---|
| Rekord dobra = `selgood`: `mov esi,[ebx+0x1c]; imul esi,esi,0xD0; add esi,[0x511420]` | `0x4689B8`–`0x4689C7` |
| Produkt = `selgood`: `push dword ptr [esi+0x1c]` → `call 0x431B53` | `0x468BDC`–`0x468BE2` |
| Receptura (wejścia) z rekordu dobra: `good_rec+0x54` (liczba par), `+0x58+4k` (dobra), `+0x80+4k` (ilości) | `0x4689DD`, `0x468A43` |

⇒ **Atomic/task set decyduje tylko o animacji i krokach**, nie o dobru ani o ilości.
Dlatego ten sam atomic 46 może obsłużyć i węgiel, i tar.

### 2.6 Precedens historyczny (potwierdzony porównaniem backupów)

```
=== goodtypes.ini.bak_20261020_232318   (przed zmianą)
  type=66 "coal"  atomicForProduction 38
  type=67 "tar"   atomicForProduction 38
=== goodtypes.ini.bak_20261021_200119   (po zmianie 21.10)
  type=66 "coal"  atomicForProduction 46
  type=67 "tar"   atomicForProduction 38
```

Tego samego dnia do `jobtypes.ini` doszło `allowatomic 46` dla joba 56
(`HANDOFF-2026-10-20-PRODUKCJA-ROOT-CAUSE.md` §3.2). Węgiel zadziałał, tar został z 38.

### 2.7 Granice dobra w ścieżce produkcji — już OK (bez zmian)

| Adres | Stan |
|---|---|
| `0x319E1` (`0x4319D7` — ilość dobra w slocie) | patch `0x42 → 0x7F` (P-B 26.11) |
| `0x3194E`, `0x31C84`, `0x31A92`, `0x31F84`, `0x31FAB`, `0x31FD2` | patch `0x42 → 0x7F` (P-B 26.11) |
| `0x45C1A6` (bramka `allow[]`) | **brak patcha — świadomie** (to właśnie brama, którą naprawiamy danymi) |
| `0x45C1C5` (lookup task setu) | **brak patcha** |
| `0x431DDF` (miejsce w slocie wyjściowym) | brak limitu dobra; `0x431F37` → slot 67 w chacie = 1 (potwierdzone w logu 04.12) |

Drugi odczyt `good_rec+0x4C` — `0x45605A` (`cmp byte [eax+edx+0x24], 0`) — sprawdza tę samą
bitmapę `allow[]`, więc po zmianie oba miejsca są spójne.

---

## 3. Decyzja użytkownika i wdrożenie

**Wybrany wariant (zgoda użytkownika 05.12): A — `atomicForProduction 38 → 46` dla dobra 67.**

| Wariant | Treść | Ocena |
|---|---|---|
| **A (wybrany)** | `Data/logic/goodtypes.ini`: dobr 67 → `atomicForProduction 46` | 1 linia; identyczny mechanizm jak węgiel (dowód runtime); wszystko inne już gotowe (`allow[56][46]`, `setatomic 56 46` w 5 plemionach, task set 88) |
| B (odrzucony) | `allowatomic 38` w job 56 + `setatomic 56 38` w 5 plemionach | 2 pliki, 6 linii; tar zachowuje waniliowy atomic, ale tworzy nową parę (job, atomic) → nowy task set (ryzyko kolizji) |
| C (odrzucony) | EtapC: neutralizacja `0x45C1A6` | sama nie wystarczy — lookup task setu dla (56, 38) = `-1`, a łańcuch `baseatomics` (job 6) też nie ma 38 |

### 3.1 Zmiana w danych

* Plik: `Data/logic/goodtypes.ini` (cp1250, CRLF, bez BOM — weryfikowane po zmianie)
* Rekord: `[goodtype] name "tar" / type 67`
* Zmiana: `atomicForProduction 38` → **`atomicForProduction 46`**
* Backup: **`Data/logic/goodtypes.ini.bak_atomic67_20261205_233247`** (stan przed zmianą: 38)
* Skrypt (śledzony, do ponownego użycia / odwrócenia): **`.ai/scripts/fix_atomic67.py`**
  (`--revert` przywraca `46 → 38`; round-trip 38→46→38→46 przetestowany)
* `python .ai\scripts\ini_normalize.py` → **dry-run: plików zmienionych 0, odtworzonych
  znaków 0, linii mojibake 0**; CRLF 646/646, bez BOM, rozmiar bez zmian (12 265 B)

### 3.2 Bez zmian w kodzie

* `etapa_gen/patches_ext.h` — **889 wpisów, nietknięty**; `EtapC.dll` nietknięty
* `cnmod_hook/src/main.cpp` — nietknięty; **sonda `good == 67` w `hook_gate_42da65`
  zostaje aktywna** do czasu zielonego testu (licznik 300)
* **Rebuild DLL nie jest potrzebny** — zmiana jest wyłącznie w danych

### 3.3 Dane testowe — kompletne i aktywne (test N)

`CN.PLMOD/types/houses.ini`, chata **htype 57** („work charcoal burner"):

```
logicworker 56 1
logicworker 24 1
logicstock 5 1 1        <-- wejscie: drewno
logicproduction 66
logicproduction 67
logicstock 67 15 0      <-- wyjscie: tar
(bez `logicstock 66 15 0`  <- celowo przerwany lancuch wegla w chacie)
```

`CN.PLMOD/tribetypes12/tribetypes.ini` (5 plemion): `allowgood 67`,
`jobEnablesGood 56 66` + `jobEnablesGood 56 67`, `toProduceGoodNeedHouse 67 57`,
`setatomic 56 46 "viking_miller_produce_flour"`.

---

## 4. Instrukcja testu w grze

1. **Zamknąć grę** (pliki INI czytane są tylko przy starcie) → uruchomić przez `modlauncher`.
2. Chata htype 57: upewnić się, że slot `logicstock 66 15 0` jest **nieobecny**
   (celowo), a `logicstock 67 15 0` **obecny**; do chaty musi być dostarczone drewno.
3. **Nowy pracownik smolarz** (job 56) — stary ma `selgood=66` i sam się nie zmieni.
4. Logi: `logs/cnmod_hook.log`, `logs/crash.txt`.

### 4.1 Kryteria sukcesu

| # | Kryterium | Sygnał w logu |
|---|---|---|
| 1 | Task set produkcyjny przyznany dla 67 | `[setAction] … actionId=46 allow=1 param=-1 -> … \| abc=1 ac0=88` (dla unitu z `selgood=67`) |
| 2 | **Brak** nieudanego wywołania dla taru | brak `actionId=38 allow=0` |
| 3 | Produkcja zakończona | `[prodFinish] SMOLARZ unit=… selgood=67` |
| 4 | Tar w magazynie chaty | `[stockWrite] bldg=… htype=57 good=67 amount=1` |
| 5 | Brak zapętlenia dostawy drewna | `case46BDC1 selgood=67` → `ad4` nie utrzymuje wartości 5 w nieskończoność |
| 6 | Brak crashu | `logs/crash.txt` = 0 B |
| 7 | Wiersz „Praca" dla 67 **nadal nieobecny** | oczekiwane (S3-B2 — brak polskiego stringu dla dobra 67) |

### 4.2 Kryteria obalenia

* `actionId=46 allow=1`, ale brak `prodFinish` dla 67 → problem w recepturze / slocie wyjściowym.
* `prodFinish selgood=67`, ale brak `stockWrite good=67` → problem w zapisie do magazynu.
* Nadal `actionId=38 allow=0` → nie wczytano nowego `goodtypes.ini` (restart / ścieżka pliku).

---

## 5. Sprzątanie po zielonym teście

1. `python .ai\tmp\block_coal_in_chata.py --revert` (przywrócenie `logicstock 66 15 0` w chacie)
2. `python .ai\tmp\apply_test_data_67.py --revert` (pozostałe dane testowe 67)
3. `python .ai\scripts\ini_normalize.py` → dry-run **0 zmienionych**
4. Usunąć sondę `good == 67` z `cnmod_hook/src/main.cpp` (`hook_gate_42da65`) →
   przebudować `cnmod_hook.dll` (backup w `G:\Games\CnMod-backups\`)
5. Uzupełnić ten handoff o wynik testu + commit po polsku

---

## 6. Narzędzia dodane w tej sesji (`.ai/tmp/`)

| Plik | Do czego |
|---|---|
| `atomic_cross.py` | krzyżówka `goodtypes.ini` × `jobtypes.ini` (`atomicForProduction` vs `allowatomic`/`baseatomics`) |
| `cmpjobs2.py` | porównanie wybranych typów joba między plikami `jobtypes.ini` (w tym backupami) |
| `cmp_atomic_hist.py` | historia `atomicForProduction` dla dóbr 65–67 po backupach `goodtypes.ini` |
| `taskset_tab.py` | disasm zakresu + skan odwołań do `0x511200` / mnożnika `0x6B82` (tabela task setów) |
| `callers.py` | skan `call`ów (E8 rel32) do podanych adresów w `.text` |
| `scan_4c.py` | wszystkie odczyty `good_rec+0x4C` (`atomicForProduction`) w kontekście rekordu dobra |
| `scan_ac0.py` | zapis/odczyty `unit+0xAC0` (task set jednostki) |
| `cmp42.py` | szukanie granic `0x37/0x38/0x42/0x43` w zadanym zakresie `.text` |
| `logunit.py` | wszystkie linie logu dotyczące wskazanego `unit`-a (od offsetu testu N) |
| `fix_atomic67.py` (`.ai/tmp/`) | robocza wersja skryptu zmiany; **wersja śledzona: `.ai/scripts/fix_atomic67.py`** |
| `dbg67.py`, `dbg67b.py` | diagnostyka podziału `goodtypes.ini` na sekcje (bajty) |

---

## 7. Otwarte / poza zakresem tej sesji

* **S3-B2** — wiersz „Praca" dla dobra 67 (brak polskiego stringu w `Data/text/pol/strings/gameobjects/goods.ini`).
* **Sonda `good == 67`** w `cnmod_hook` — do usunięcia po zielonym teście.
* **Opcjonalne**: dobra 66 i 67 mają teraz ten sam atomic 46 ⇒ ta sama animacja
  („viking_miller_produce_flour"). To kosmetyka, ale do rozważenia przy porządkowaniu.
* **`atomicForProduction` dobra 65 („pitch")** = 38 (wanilia, `fisher`) — nietknięte,
  świadomie (nie jest produkowany przez smolarza).
