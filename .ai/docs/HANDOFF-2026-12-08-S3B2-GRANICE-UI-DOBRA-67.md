# HANDOFF 2026-12-08 — S3-B2: granice UI dobra 67 (smoła) podniesione do `0x7F`

## 1. Zgłoszenie użytkownika (08.12) i decyzje

Po naprawie crashu UI dobra 67 (handoff 06.12, commit `a2aecba`) test w grze potwierdził,
że **smoła się produkuje i tragarz ją nosi**, ale użytkownik zgłosił dwa problemy:

| # | Objaw | Decyzja użytkownika (08.12) | Stan |
|---|---|---|---|
| 1 | Smolarz nie ma w UI wyboru produkcji smoły (lista oferuje tylko węgiel) | **Tak, ale podnieść granice od razu do `0x7F`** (dobra 0..126) | **WDROŻONE (ten handoff)** |
| 2 | Upuszczenie smoły z tragarza zamienia ją w drewno | **Nie — to surowiec testowy** | **UDOKUMENTOWANE ograniczenie (§5)** |

Dane testowe N (chata htype 57: `logicstock 5 1 1` + `logicstock 67 15 0`, bez slotu 66)
**zostają aktywne** — decyzja użytkownika.

---

## 2. Błąd 1 — diagnoza: dwie granice pętli w UI (dowód z disasm)

### 2.1 Panel wyboru dobra do produkcji — `FUN_004C6A05`

```
0x4C6B5B  mov  ecx, [ebp-8]      ; unit
0x4C6B5E  push edi               ; good
0x4C6B5F  call 0x42DB20          ; can_produce[good] && good w prodmap[job]
0x4C6B64  test al,al
0x4C6B66  je   0x4C6BF6          ; -> pomiń dobro
0x4C6B6C  ...
0x4C6B6F  push edi
0x4C6B70  call 0x42DA65          ; czy budynek pozwala na to dobro
0x4C6B75  test al,al
0x4C6B77  je   0x4C6BB5          ; -> pomiń dobro
0x4C6B92  lea  eax,[edi+0x2710]  ; id przycisku = 0x2710+good
0x4C6BF6  inc  edi
0x4C6BF7  cmp  edi, 0x42          ; <<< GRANICA: g = 1..65 (było 0x43 -> 1..66)
0x4C6BFA  jb   0x4C6B5B
```

Smoła (67) nigdy nie trafiała na listę — **dane były poprawne** (`jobEnablesGood 56 67`,
`allowgood 67`, `toProduceGoodNeedHouse 67 57`, `logicproduction 66/67` w chacie htype 57).

### 2.2 Okno człowieka, sekcja „Praca" — pętla wierszy produkcji

```
0x4AC5C8  xor  edi,edi
0x4AC5CA  inc  edi                ; g = 1
0x4AC5DD  mov  ecx, [ebp-4]       ; unit
0x4AC5E1  call 0x44B59D           ; stan[g] == 0x0C ? -> wiersz POMIJANY
0x4AC5F4  call 0x44B5B1           ; stan[g] == 0x0D ? -> wiersz POMIJANY
0x4AC612  call 0x42F710           ; nazwa dobra  <-- TUTAJ dopiero
0x4AC622  call 0x44B5C5           ; stan[g] == 0x0E ? -> wiersz "nazwa + ikona"
0x4AC6E8  inc  edi
0x4AC6E9  cmp  edi, 0x42           ; <<< GRANICA: g = 1..65 (było 0x43 -> 1..66)
0x4AC6EF  jl   0x4AC5DD
```

### 2.3 Skąd bierze się `can_produce[good]` (bramka listy)

`FUN_0044A0D9` (zmiana zawodu) iteruje listę `prodmap[job]` i ustawia
`can_produce[good] = 1` (`0x44A2AF: mov byte ptr [ebx+esi+0x195],1`) dla dóbr dopuszczonych
przez `jobEnablesGood` (bajtowa macierz tribe `tribe*0x7F + good`, offset `+0x4A80`).
⇒ Po podniesieniu granicy pętli **smoła pojawi się na liście automatycznie** —
bez zmian w danych.

---

## 3. Analiza bezpieczeństwa `0x7F` (warunek: „zero strzelania")

Podniesienie granicy do `0x7F` oznacza iterowanie po dobrach **68..126, które nie mają
ani nazwy w `goods.ini`, ani ikony**. To samo w sobie grozi NULL-deref, bo nazwa dobra
bez wpisu to NULL:

```
0x42F710  FUN_0042F710(good, flag): indeks = good*2 + (flag>1)
0x42BCAE  cmp eax,[ecx+0x10] ; jae -> xor eax,eax (NULL)      ; brak wpisu -> NULL
0x4AC612  push 1 / push g / call 0x42F710   ; nazwa (może NULL)
0x4AC7DE  push [ebp-0x14]                   ; nazwa do "%s [%d]"
0x4AC806  call 0x40EDC8 -> 0x4E6DDA (vsnprintf)  ; NULL w "%s" = crash
```

**Trzy fakty przesądzają o bezpieczeństwie:**

1. **Panel `0x4C6A05`** — obie bramki (`0x42DB20` = `can_produce` + `prodmap[job]`,
   `0x42DA65` = „czy budynek pozwala”) są czysto-danych. Dla dóbr 68..126 nie ma
   wpisów w `prodmap` ani w macierzy tribe ⇒ obie zwracają FALSE ⇒ wiersz nie powstaje,
   **nazwa nie jest pobierana**.
2. **Okno człowieka `0x4AC5DD`** — nazwa jest pobierana **po** bramkach `0x0C`/`0x0D`.
   Stan dóbr 67..126 ustawia cave S3-B1 `st_refresh_tail` (`0x4F25D3`, wywoływana
   z `FUN_0044B226` przy tworzeniu/zmianie zawodu):

   ```
   0x4F25D3  mov esi,ecx
   0x4F25D5  mov edi,0x43          ; g = 67
   0x4F25DA  movzx eax,byte ptr [esi+edi+0x195]   ; can_produce[g]
   0x4F25E4  jne 0x4F25F4
   0x4F25E6  mov dl,0x0C / call 0x4F25C5           ; stan[g] = 0x0C  (POMIJANY)
   0x4F25F4  push edi / call 0x42DB20             ; g w prodmap[job]?
   0x4F25FE  jne 0x4F260E
   0x4F2600  mov dl,0x0D / call 0x4F25C5           ; stan[g] = 0x0D  (POMIJANY)
   0x4F260E  push edi / call 0x42DA65             ; budynek pozwala?
   0x4F261A  mov dl,0x0E ...                      ; stan[g] = 0x0E / 0x00
   0x4F2632  cmp edi,0x7F / jl                    ; g = 67..126
   ```

   Dobre 68..126 nie mają wpisów w `prodmap` ⇒ `stan[g] = 0x0C` (lub `0x0D`) ⇒ **wiersz
   POMIJANY**, a nazwa (NULL) **nigdy nie jest pobierana**. Stan `0x0C`/`0x0D` to dokładnie
   te wartości, które wanilia nadaje dobrom nieprodukowanym przez zawód.
3. **Dobre 67 (smoła)** ma nazwę (`goods.ini`, 06.12) i ikonę (tablica `DAT_00568740`
   rozszerzona do 127 wpisów, 06.12) ⇒ dla niego ścieżka `%s` jest bezpieczna.

**Kryterium obalenia analizy (gdyby coś było nie tak):** crash `0xC0000005` przy
otwieraniu okna pracownika lub panelu produkcji, ze śladem `0x40EDC8/0x4E6DDA`
(vsnprintf) — wtedy wracamy do granicy `0x44` (g ≤ 67) i szukamy innego rozwiązania.

---

## 4. Co wdrożono

`etapa_gen/patches_ext.h` — **dwa wpisy** (liczba wpisów bez zmian: **889**):

| RVA | off | size | wartość | opis |
|---|---|---|---|---|
| `0x000C6BF7` | 2 | 1 | `0x42` → **`0x7F`** | `FUN_004C6A05` panel produkcji pracownika (granica `cmp edi`) |
| `0x000AC6E9` | 2 | 1 | `0x42` → **`0x7F`** | okno człowieka, pętla wierszy produkcji (granica `cmp edi`) |

`0x7F` jest **górną granicą** (`good < 0x7F`, czyli dobra 1..126) — **nie** indeksem dobra.
Indeks dobra 127 pozostaje zakazany (AGENTS.md §4).

Zmieniony też **nieaktualny komentarz** w `.ai/scripts/gen_phase2_s3b.py` (mówił, że
granic UI „nie wolno podnieść z powodu NULL-deref") — zastąpiony aktualnym uzasadnieniem
z §3 i odsyłaczem do tego handoffu. Blok S3b generatora **nie zawiera** tych wpisów,
więc `gen_phase2_s3b.py --write` ich nie nadpisuje.

**Build:**

| Element | Wartość |
|---|---|
| `EtapC.dll` | 112 128 B, SHA256 `9D3C2A2671EFDA57B32F47C7FC5AA0BE8794023FD6F88691ECB5BC9CC635138A` |
| `cnmod_hook.dll` | nietknięty (280 064 B) |
| tabela patchów | 889 wpisów (bez zmian) |
| `gen_phase2_s3b.py --verify` | **OK** (wszystkie punkty kontrolne) |
| kontrola binarki | oba wpisy w DLL mają bajt `0x7F` (skan struktury `{rva,off,size,bytes[8]}`) |
| gra przed podmianą | **zamknięta** (brak procesu `CN.PLMOD`) |

**Backupy** (`G:\Games\CnMod-backups\`):

- `EtapC-20261208-231830-pre-ui67.dll` — stan przed zmianą (SHA `B40F687C…9505`)
- `EtapC-20261208-231857-ui67-bounds.dll` + `.zip` — nowy build
- `patches_ext-20261208-231857-ui67-bounds.h` — tabela patchów

---

## 5. Błąd 2 — „smoła zamienia się w drewno" (znane ograniczenie, nie naprawiane)

**Root cause (dane, nie kod):** `Data/logic/goodtypes.ini`, dobr 67:

```
[goodtype]
name "tar"
type 67
landscapetype 7          ; <-- typ krajobrazu DREWNA
isInputGoodFlag 1
isProducedInHouseFlag 1
isProducedOnMapFlag 0
productionInputGoods 5
atomicForProduction 46
```

brak `landscapeToHarvest` / `landscapeToPickup` / `landscapeToStore`.
`Data/logic/landscapetypes.cif`, typ 7 = `"wood"` z `transition 3 7 2 -1 5` ⇒ obiekt
z odłożonego dobra zamienia się w **drewno (5)**. Węgiel ma własny typ 88 `"coal"`
(`transition 3 88 2 -1 66`) + obiekt `"coal pile 01"` — stąd działa poprawnie.

**Decyzja użytkownika (08.12):** smoła zostaje **surowcem testowym**, zamiana na drewno
jest **udokumentowanym ograniczeniem**, nie jest naprawiana w tym etapie.

**Jak naprawić, gdyby smoła miała stać się surowcem docelowym** (analogia węgla, 30.10):
własny typ krajobrazu (np. 89 `"tar"`) w `landscapetypes.cif` z
`transition 3 89 2 -1 67`, obiekt `"tar pile 01"` w `landscapes.cif`,
`goodtypes.ini` dobr 67 → `landscapetype 89` (+ `landscapeToHarvest/Pickup/Store`),
paleta może reuse `goods_coal` (antracyt pasuje do smoły) — **bez nowego `.pcx`**.

---

## 6. Test w grze — do wykonania

Build: `EtapC.dll` 08.12 23:18 (SHA `9D3C2A26…`), `cnmod_hook.dll` z 03.12 (280 064 B),
dane N aktywne. Grać na **nowym zapisie** ( stare zapisy mają `selgood=66`).

| # | Kryterium | Oczekiwany wynik |
|---|---|---|
| T1 | Start gry, `logs/crash.txt` | pusty (0 B) |
| T2 | Smolarz → okno pracownika → sekcja **„Praca"** | wiersz **„Smoła"** (forma `Smoła [0]` lub ze statusem) |
| T3 | Smolarz → panel wyboru produkcji | lista zawiera **„Smoła"** (obok węgla) |
| T4 | Wybranie smoły jako produkcji | smolarz produkuje smołę (log: `[prodFinish] … selgood=67`, `[stockWrite] htype=57 good=67`) |
| T5 | Tragarz z chaty htype 57 | zabiera smołę (`[stockWrite] htype=57 good=67 −1` → `[frames] ad4=67`) |
| T6 | Regresja: węgiel (66) | wiersz „Węgiel ∞" nadal widoczny, produkcja węgla bez zmian |
| T7 | Regresja: inni pracownicy (np. chata, kowal) | ich okna bez zmian, brak śmieciowych wierszy |
| T8 | Upuszczenie smoły na ziemię | **drewno** — znane ograniczenie (§5), nie błąd tego etapu |

**Kryteria obalenia (gdyby patch był zły):**

- crash `0xC0000005` przy otwieraniu okna pracownika (śladem `0x40EDC8`/`0x4E6DDA`
  = vsnprintf) ⇒ zbyt wczesne pobranie nazwy dla dobra bez nazwy ⇒ wrócić do `0x44`.
- wiersze typu `"" [0]` albo „Smoła" u pracowników, którzy nie mogą jej produkować
  ⇒ ogon `stan[]` nie został zainicjalizowany na `0x0C`/`0x0D` (sprawdzić `0x4F25D3`).
- panel produkcji pusty (brak węgla) ⇒ zepsuta bramka `0x42DB20`/`0x42DA65`.

---

## 7. Pozostałe granice `0x42`/`0x43` dla dóbr (do S3-B2, nietknięte)

| RVA | Miejsce | Stan |
|---|---|---|
| `0x00097D63` | `FUN_00497BC8` — lista dóbr ze stockiem (magazyn budynku) | `0x43` (dobra 0..66) — **smoła może być niewidoczna w magazynie chaty** |
| `0x000A8501` | `FUN_004A847A` — panel HQ „maks. ilość surowców" | `0x42` (0..65) |
| `0x00067608` | `FUN_004673xx` — pętla dóbr tragarza | `0x43` (0..66) |

Do rozstrzygnięcia z użytkownikiem, czy rozszerzać je w tym samym etapie (wzrost ryzyka
każdego miejsca wymaga osobnego audytu bramek — np. `0x97D63` rysuje ikonę dobra, więc
dla 67..126 potrzebna ikona lub warunek `qty > 0`).

---

## 8. Pliki i komendy

- zmienione: `etapa_gen/patches_ext.h` (2 wpisy + komentarze), `.ai/scripts/gen_phase2_s3b.py` (komentarz)
- nowy: `.ai/docs/HANDOFF-2026-12-08-S3B2-GRANICE-UI-DOBRA-67.md`, wpis w `.ai/docs/INDEX.md`
- skrypty analityczne (tymczasowe, poza commitem): `.ai/tmp/patched_ui_7f.py`, `.ai/tmp/ui_safe_7f*.py`, `.ai/tmp/tail_refresh.py`, `.ai/tmp/status_init.py`, `.ai/tmp/verify_dll_bounds.py`
- weryfikacja: `python .ai\scripts\gen_phase2_s3b.py --verify` → OK
- build: `etapc\build.bat` (wymaga zamkniętej gry)
- logi runtime: `logs/etapc.log` (patche), `logs/cnmod_hook.log` (produkcja/transport), `logs/crash.txt`

**Nietknięte (zgodnie z AGENTS.md):** `jobDefaultGood 56 66`, strażnik `hook_gate_431f37`,
guard `0x0005FD04`, nazwy DLL/katalogu/logów, indeks dobra `0x7F`.
