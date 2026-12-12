# HANDOFF 2026-12-12 — S3-B2: granice UI magazynu i HQ dobra 67 (smoła)

## 1. Zgłoszenie użytkownika i decyzje

09.12 (po wdrożeniu S3-B2 z 08.12, commit `a2a0504`) użytkownik zgłosił:

> smoła (dobro 67) jest widoczna w UI smolarza, ale **nie w UI smolarni ani w UI HQ** —
> są tylko tooltipy.

Diagnoza (§2) wykazała **6 jednobajtowych granic `imm8`** w kodzie UI, które odrzucają
dobro 67 (węgiel 66 przechodził, smoła 67 nie). Decyzje użytkownika (12.12):

| # | Pytanie | Decyzja | Stan |
|---|---|---|---|
| 1 | Zakres podniesienia granic | **6 granic** — 5 w UI magazynu/HQ + etykieta produkcji nad budynkiem na mapie | **WDROŻONE (ten handoff)** |
| 2 | Ikona smoły (67) w wierszach zapasów | **Bez ikony** — wiersz „Smoła" + ilość, bez zmian w danych gry | **UDOKUMENTOWANE ograniczenie (§6.1)** |

Dane testowe N (chata smolarza, htype 57) **zostają aktywne** — bez zmian.

---

## 2. Diagnoza — 6 granic (dowód z disasm na obrazie PO patchach)

### 2.1 Lista granic

Wszystkie porównania to `cmp r32, imm8` (`83 /r ib`) — **jeden bajt**, brak zmiany
długości kodu, brak nowych cave'ów.

| # | RVA (bajt `imm8`) | Instrukcja | Skok | Funkcja / UI | Zakres po patchu |
|---|---|---|---|---|---|
| A | `0x00097D63` | `0x497D61 cmp ebx,0x43` | `jl 0x497D06` | `FUN_00497BC8` — etykieta produkcji nad budynkiem na mapie | `good < 0x7F` → 0..126 |
| B | `0x000A7333` | `0x4A7331 cmp ebx,0x42` | `jg 0x4A73C2` | `FUN_004A693B` — zakładka 5 (lista zapasów, **rysuje gdy flaga ≠ 0**) | `good ≤ 0x7E` → 0..126 |
| C | `0x000A7434` | `0x4A7432 cmp eax,0x42` | `jg 0x4A74CB` | `FUN_004A693B` — zakładka 6 (ta sama lista) | `good ≤ 0x7E` → 0..126 |
| D | `0x000A7EF7` | `0x4A7EF5 cmp ecx,0x42` | `jg 0x4A7F5C` | `FUN_004A76FD` — zakładka 5 (siatka zapasów, **rysuje gdy flaga = 0**) | `good ≤ 0x7E` → 0..126 |
| E | `0x000A7FB3` | `0x4A7FB1 cmp eax,0x42` | `jg 0x4A8026` | `FUN_004A76FD` — zakładka 6 | `good ≤ 0x7E` → 0..126 |
| F | `0x000A8501` | `0x4A84FF cmp ebx,0x42` | `jle 0x4A8499` | `FUN_004A847A` — grupa 0 „największa ilość surowców" (HQ) | `good ≤ 0x7E` → 1..126 |

Bajty w **surowym `CN.PLMOD.exe`**: `0x37` (B–F, wanilia = dobra ≤ 55) i `0x42` (A).
Wartości po patchach CNMX przed 12.12: `0x42` (B–F, węgiel 66) i `0x43` (A).

**Dobór wartości:** `jg`/`jle` odrzucają `good > X` ⇒ `X = 0x7E` (ostatnie dobre = 126).
`jl` odrzuca `good ≥ X` ⇒ `X = 0x7F` (dobre `< 0x7F` = 0..126).
**Indeks dobra 127 (`0x7F`) pozostaje zakazany** (AGENTS.md §4) — `0x7F` występuje
wyłącznie jako górna granica w A.

### 2.2 Dlaczego to dokładnie ten objaw

Dane były poprawne — **żaden wpis `logicstock` smoły nie był odrzucany przez bramkę
danych, tylko przez powyższe granice `imm8`**:

| Budynek | Wpis `logicstock` | flaga (bajt wpisu +8) | Węgiel 66 | Smoła 67 |
|---|---|---|---|---|
| Kwatera Główna (htype 1) | `logicstock 66 150 1`, `logicstock 67 150 1` | 1 | przechodził | odrzucana (`67 > 66`) |
| Chata smolarza (htype 57) | `logicstock 5 1 1` (drewno), `logicstock 67 15 0` | 0 | brak wpisu (dane N) | odrzucana (`67 > 66`) |

### 2.3 Polarność flagi `logicstock` (rozstrzygnięta na disasm + danych)

Trzecia liczba w `logicstock <good> <limit> <N>` to **bajt flagi** wpisu (offset `+8`
w wpisie 12 B: `good@+0`, `limit@+4`, `flaga@+8`; parser `FUN_0041531D`, `0x41575C`).
Semantyka z danych: `N = 1` = towar **przyjmowany** (wejście budynku),
`N = 0` = towar **wytwarzany/wyprowadzany** (wyjście budynku) — porównanie
„work mill 00" (`logicproduction 11`, `logicstock 4 150 1` + `logicstock 11 15 0`),
„work bakery 00" (`logicproduction 19`, wejścia `1`,`11` z flagą 1, wyjście `19` z flagą 0).

W kodzie UI polarność **jest odwrotna w dwóch funkcjach**:

```
FUN_004A693B zakładka 5:  0x4A7362 cmp byte [eax],0 ; 0x4A7365 je  skip  -> rysuje gdy flaga != 0
FUN_004A693B zakładka 6:  0x4A7468 cmp byte [eax],0 ; 0x4A746B je  skip  -> rysuje gdy flaga == 0
FUN_004A76FD zakładka 5:  0x4A7EFD cmp byte [eax],0 ; 0x4A7F00 jne skip  -> rysuje gdy flaga == 0
FUN_004A76FD zakładka 6:  0x4A7FB9 cmp byte [ecx],0 ; 0x4A7FBC jne skip  -> rysuje gdy flaga == 0
```

Stąd wniosek: **smoła w HQ (flaga 1) rysowana jest w panelu budynku (`FUN_004A693B`
zakładka 5), a smoła w smolarni (flaga 0) w siatce zapasów (`FUN_004A76FD` zakładki 5/6)
oraz w `FUN_004A693B` zakładce 6** — czyli **oba zgłoszone UI objęte są patchem**.

### 2.4 Grupa 0 „największa ilość surowców" (F)

`FUN_004A847A` skanuje dobra `1..X`, szuka ich w `logicstock` budynku i dodaje do
posortowanej malejąco listy **tylko gdy `qty != 0`** (limit 14 pozycji, nadpisywa
grupę 0 w `FUN_004A82BB`). Smoła w HQ startuje z `qty = 0` ⇒ **do listy „największa
ilość" wejdzie dopiero po dostarczeniu smoły do HQ** (tragarz). To ograniczenie
jest **udokumentowanym zachowaniem silnika**, nie błędem patcha (§6.2).

---

## 3. Co wdrożono

`etapa_gen/patches_ext.h` — **6 wartości** w istniejących wpisach (liczba wpisów
**bez zmian: 889**):

| RVA | off | size | było | jest | opis |
|---|---|---|---|---|---|
| `0x00097D63` | 0 | 1 | `0x43` | **`0x7F`** | `FUN_00497BC8` — etykieta produkcji nad budynkiem (dobra 0..126) |
| `0x000A7333` | 0 | 1 | `0x42` | **`0x7E`** | `FUN_004A693B` zakładka 5 — lista zapasów (dobra ≤ 126) |
| `0x000A7434` | 0 | 1 | `0x42` | **`0x7E`** | `FUN_004A693B` zakładka 6 — lista zapasów (dobra ≤ 126) |
| `0x000A7EF7` | 0 | 1 | `0x42` | **`0x7E`** | `FUN_004A76FD` zakładka 5 — siatka zapasów (dobra ≤ 126) |
| `0x000A7FB3` | 0 | 1 | `0x42` | **`0x7E`** | `FUN_004A76FD` zakładka 6 — siatka zapasów (dobra ≤ 126) |
| `0x000A8501` | 0 | 1 | `0x42` | **`0x7E`** | `FUN_004A847A` — grupa 0 „największa ilość" (dobra 1..126) |

Uwaga: `0x00097D63` występuje w tabeli **2×** (dwa wpisy o tym samym RVA, oba `0x43`) —
zaktualizowano oba, wartość identyczna, kolejność nie ma znaczenia (ostatni wpis wygrywa).

**Build:**

| Element | Wartość |
|---|---|
| `EtapC.dll` | 112 128 B, SHA256 `79D3E3A35086D35F175753DF6F0FD67431FEF831ED53799ACD5965DA9BDA6C2B` |
| `cnmod_hook.dll` | nietknięty (280 064 B) |
| tabela patchów | 889 wpisów (bez zmian) |
| `gen_phase2_s3b.py --verify` | **OK** (wszystkie punkty kontrolne) |
| `test_phase2_s3b_layout.py` | **OK** (układ S3-B1 spełniony, 889 wpisów) |
| kontrola binarki | 6/6 nowych bajtów obecnych w DLL (skan struktury `{rva,off,size,bytes[8]}`), 889/889 wpisów odnalezionych |
| gra przed podmianą | **zamknięta** (brak procesu `CN.PLMOD` / `modlauncher`) |

**Backupy** (`G:\Games\CnMod-backups\`):

- `EtapC-20261212-204350-pre-ui6-store.dll` — stan przed zmianą (112 128 B)
- `patches_ext-20261212-204350-pre-ui6-store.h` — tabela patchów przed zmianą
- `EtapC-20261212-204511-ui6-store.dll` + `.zip` — nowy build
- `patches_ext-20261212-204511-ui6-store.h` — tabela patchów po zmianie

Dane gry: **bez zmian** (ikona smoły świadomie zostaje bez ikony — decyzja §1).

---

## 4. Analiza bezpieczeństwa (warunek: „zero strzelania")

Podniesienie granic do 126 oznacza, że **gdyby** w danych pojawił się wpis
`logicstock` dla dobra 68..126, zostałby wyrenderowany. Ryzyko:

1. **Nazwa dobra** — `FUN_0042F710(good, flag)` → `FUN_0042BCAE` → `NULL` dla brakującego
   wpisu w `goods.ini`; `NULL` trafia do `"%s"` (`0x40EDC8` → `0x4E6DDA` = vsnprintf) ⇒ NULL-deref.
   **Obecnie takich wpisów nie ma** — żaden `logicstock` w `CN.PLMOD/types/houses.ini`
   ani `Data/logic/houses.ini` nie odwołuje się do dobra > 67. Dobra 68..126 mają też
   zerowy `qty` i nie istnieją w `prodmap`.
2. **Ikona dobra** — brak wpisu `logicgood 67` w `goodgraphics.cif` ⇒ `offsets[67] = -1`
   ⇒ ikona pomijana **bez crashu** (dowód: handoff 06.12, `FUN_0048A162`/`0x48A254`
   ma już granicę `0x7F`, tablica `DAT_00568740` ma 127 dwordów od 06.12).
3. **Ilość dobra** — `FUN_00431A83` ma już granicę `good < 0x7F` (`0x431A90`), a
   `FUN_00431F37` → cave `0x4F21E0` czyta `revmap` jako **bajt** (S1, 127 wpisów) ⇒
   dla dobra 67 slot jest znajdowany poprawnie (potwierdzone logiem 06.12:
   `[g431F37] bldg=… htype=57 good=67 -> slot=1`).
4. **Etykieta na mapie (A)** — `FUN_00497BC8` pobiera nazwę dopiero po dwóch
   bramkach: `FUN_0044B9AB(unit, good)` (czy zawód jednostki zna to dobro — slot
   `+0x78` w strukturze pracy, `-1` = nie) i `FUN_0044B634(unit, good)` (status ≠ 0).
   Dla dóbr 68..126 slot jest `-1` ⇒ nazwa **nie jest pobierana**.

**Kryterium obalenia analizy (gdyby coś było nie tak):** crash `0xC0000005` przy
otwieraniu panelu budynku / HQ ze śladem `0x40EDC8`/`0x4E6DDA` (vsnprintf) albo
`0x4E23E5` (sortowanie nazw) ⇒ wrócić do `0x42`/`0x43` i szukać innego rozwiązania.

---

## 5. Test w grze — do wykonania

Build: `EtapC.dll` 12.12 20:43 (SHA `79D3E3A3…6C2B`), `cnmod_hook.dll` z 03.12
(280 064 B), dane N aktywne. Grać na **nowym zapisie**.

| # | Kryterium | Oczekiwany wynik |
|---|---|---|
| T1 | Start gry, `logs/crash.txt` | pusty (0 B) |
| T2 | Smolarnia (htype 57) → zakładka zapasów | wiersz **„Smoła"** (bez ikony) + ilość (stan zapasu 15 szt.) |
| T3 | HQ (Kwatera Główna) → zakładka zapasów | wiersz **„Smoła"** (bez ikony), ilość 0 (lub > 0 po dostawie) |
| T4 | HQ → zakładka „największa ilość surowców" | smoła **pojawia się dopiero po dostarczeniu** smoły do HQ (warunek `qty != 0`); przy 0 jej nie ma — to zachowanie silnika (§2.4) |
| T5 | Etykieta na mapie nad smolarnią | po produkcji smoły etykieta zawiera **„Smoła"** (dobro 67 w pętli `FUN_00497BC8`) |
| T6 | Regresja: węgiel (66) | wiersz „Węgiel" nadal widoczny w magazynie i w HQ, ilości bez zmian |
| T7 | Regresja: inne budynki (chata, kuźnia, młyn) | listy zapasów bez śmieciowych wierszy, brak zmian w kolejności/sortowaniu |
| T8 | Upuszczenie smoły na ziemię | **drewno** — znane ograniczenie (handoff 08.12 §5), nie błąd tego etapu |
| T9 | Zapis/wczytanie gry | bez zmian (S3-B1 nie rusza stride'u `unit`) |

**Kryteria obalenia:**

- `logs/crash.txt` ≠ 0 B po otwarciu panelu smolarni/HQ ⇒ zbyt wczesne pobranie nazwy
  (dla dobra bez wpisu) ⇒ wrócić do `0x42`/`0x43`.
- wiersz „Smoła" w budynku, który **nie ma** `logicstock 67` ⇒ pętla iteruje po
  wszystkich dobrach zamiast po wpisach `logicstock` ⇒ sprawdzić `0x4A7333`/`0x4A7EF7`.
- puste listy zapasów w innych budynkach ⇒ zepsuta bramka ilości (`0x431A83`/`0x431F37`).

---

## 6. Poza zakresem / znane ograniczenia

### 6.1 Ikona smoły (67) — świadomie bez ikony

`Data/engine2d/inis/goods/goodgraphics.cif` nie ma wpisu `logicgood 67` ⇒
`offsets[67] = -1` ⇒ wiersz rysuje się **bez ikony** (bez crashu). Decyzja użytkownika
(12.12): **zostawić bez ikony**. Wykonanie ikony (wzór węgla) wymagałoby dopisania
`logicgood 67 → "good_coal"` do `goodgraphics.cif` (backup + konwersja CIF przez
`mapper tools/cif2txt.exe`) — **nie zrobione**.

### 6.2 Grupa „Różne" (dobra spoza 7 kategorii)

`FUN_004A82BB` wrzuca do grupy „Różne" dobra `1..0x37` (1..55) spoza tabeli kategorii
`DAT_004F62E8` — **granica `0x38` nietknięta** (nie jest granicą `imm8` przy
`cmp 0x42/0x43`, więc nie wyszła w audycie). Smoła (67) i węgiel (66) trafiają
natomiast do **grupy 0** („największa ilość"), a tam warunkiem wejścia jest `qty != 0`.

### 6.3 Inne granice dobra nietknięte (świadomie)

| RVA | Miejsce | Stan |
|---|---|---|
| `0x00067608` | pętla dóbr tragarza | `0x43` (0..66) — nietknięta, transport dóbr 67+ to Phase 2 (S2/S3) |
| `0x000A99D1` | `FUN_004A998F` — **suma** statusów dobr (0..65, poza 18..23) | nietknięta: to suma gameplayowa, nie filtr UI |
| `0x0005FD04` | guard `0x42` | nietknięty (zakaz AGENTS.md) |
| `0x000BC03B` | łańcuch równości id | nietknięty (to nie limit pętli) |

### 6.4 Bezpieczeństwo `0x7F`

`0x7F` w tym etapie występuje **wyłącznie jako górna granica** (`good < 0x7F` = 0..126)
w lokalizacji A. Indeks dobra 127 pozostaje zakazany (AGENTS.md §4).

---

## 7. Pliki i komendy

- zmieniony: `etapa_gen/patches_ext.h` (6 wartości + 2 bloki komentarzy)
- nowy: `.ai/docs/HANDOFF-2026-12-12-S3B2-GRANICE-UI-MAGAZYN-HQ.md`, wpis w `.ai/docs/INDEX.md`
- skrypty analityczne (tymczasowe, poza commitem): `.ai/tmp/scan_cmp42.py` (skan wszystkich
  `cmp` z `0x42`/`0x43` w `.text` — 39 trafień), `.ai/tmp/ui6_windows.py` (disasm 6 okolic),
  `.ai/tmp/verify_ui6.py` (wartości + sensowność skoków), `.ai/tmp/verify_dll_ui6.py`
  (kontrola binarki), `.ai/tmp/fn497bc8.py`, `.ai/tmp/find_callers.py`, `.ai/tmp/amt_dis.py`,
  `.ai/tmp/prod_gate.py`, `.ai/tmp/flag_sem2.py`
- weryfikacja: `python .ai\scripts\gen_phase2_s3b.py --verify` → OK;
  `python .ai\scripts\test_phase2_s3b_layout.py` → OK
- build: `etapc\build.bat` (wymaga zamkniętej gry)
- logi runtime: `logs/etapc.log` (patche), `logs/cnmod_hook.log` (produkcja/transport), `logs/crash.txt`

**Nietknięte (zgodnie z AGENTS.md):** `jobDefaultGood 56 66`, strażnik `hook_gate_431f37`,
guard `0x0005FD04`, nazwy DLL/katalogu/logów, indeks dobra `0x7F`.

---

## 8. Wynik testu w grze (12.12, sesja 23:29–23:30)

**Potwierdzone przez użytkownika:** w UI smolarni (i/lub HQ) **pojawił się wiersz ze smołą**
(T2/T3 — do potwierdzenia, który dokładnie panel i jaka ilość).

| Dowód | Wartość |
|---|---|
| `logs/crash.txt` | **0 B** (brak crashu) |
| `logs/etapc.log` | **7/7 wpisów** z 12.12 nałożonych: „patch 651/679 ok … 0x00097D63", „680/681 ok … 0x000A7333/0x000A7434", „682/683 ok … 0x000A7EF7/0x000A7FB3", „685 ok … 0x000A8501" |
| `logs/cnmod_hook.log` | slot dobra 67 w smolarni: `[g431F37] universal: htype=57 good=67 -> slot=1` (×32 030) i `-> slot=2` (×7 736); w HQ: `[g431F37] universal: htype=1 good=67 -> slot=50` (×13 948); pozostałe typy budynków → `NOT FOUND` (brak slotu — poprawne, smoła jest tylko w HQ i smolarni) |
| transport | `[fc5a] unit=… job=24 b34=0 htype=1 bld2c=3 -> 1 good=67` — **planista (tragarz, job 24) wybrał smołę na transport do HQ**; bramka `[cmp-gate] caller=0045fcbd htype=1 good=67 flag=0 -> 1` |

**Znaczenie:** dla dobra 67 działają dziś: nazwa, produkcja, slot magazynu, transport
przez planistę i (od 12.12) **widoczność w UI**. Nadal otwarte dla smoły: ikona
(świadomie), `landscapetype` (upuszczanie → drewno, świadomie).
**To nie oznacza odblokowania puli 1..126** — patrz `LIMIT-DOBR.md` §3 (warstwy 4c/8/11:
S2 `vehicletype`, S4 pętle `0x37`, format zapisu).

