# HANDOFF 2026-11-23 — job 24 / HQ: planista `0x45FC5A` i limit 55

## 1. Wniosek (trzy zdania)

Tragarz **przypisany do HQ** wybiera dobro do przyniesienia w **`0x45FC5A`, gałąź B** — pętla po
dobrach **1..55** (`0x45FD11`, granica `0x2CB0 = 55 × 0xD0`). Węgiel (66) wypada **wyłącznie** na
tej granicy: HQ **ma** slot (`logicstock 66 150 1`, `houses.ini` l. 58), a `0x4316F3`/`0x43179D`
dla budynku nieprodukcyjnego (`logicmaintype != 3`) nie patrzą na flagę slotu — wszystkie pozostałe
bramki `0x42` na tej ścieżce są już podniesione do `0x43`.

**Wdrożone 23.11 (za zgodą użytkownika): jeden wpis patcha** — `0x0005FD14`, imm32
`0x2CB0` → `0x35A0` (55 → 66), tabela `772 → 773` wpisów. Patch **nigdy wcześniej nie był
zastosowany** (brak w `patches_ext.h`, brak w historii gita, brak w backupach).

## 2. Dowód, że HQ używa `0x45FC5A`, a nie gałęzi 2 `0x46D265`

`0x46D265` (act5, „przynieś dobro do budynku"), po sprawdzeniu `[unit+0xAD4]==0`:

```
0x46D29F  call 0x42C6F0          ; [unit+0xB34] != -1 (ma budynek pracy)
0x46D2A4  test al,al / je 0x46D2FA
0x46D2D0  call 0x45FC5A          ; ← PLANISTA 1: czego budynek potrzebuje
0x46D2D9  [unit+0xAD0] = dobro ; call 0x45C4AC
...
0x46D31B  cmp [bld+0x2C],3       ; ← GAŁĄŹ 2: tylko budynek produkcyjny
0x46D327  call 0x4316E0 / cmp eax,3   ; logicmaintype == 3
```

Gałąź 2 wymaga `logicmaintype == 3`, więc dla **HQ (maintype 1)** jest zawsze pomijana —
HQ korzysta **tylko** z `0x45FC5A`. Potwierdzenie z logu (sesja 22.11 22:45):

```
[fc5a] unit=1db732e0 job=24 b34=2 htype=1 bld2c=3 -> 1 good=1
[fc5a] unit=1dc224e8 job=24 b34=2 htype=1 bld2c=3 -> 1 good=19
[fc5a] unit=1db732e0 job=24 b34=2 htype=1 bld2c=3 -> 1 good=5
[act5] WYJSCIE job=24 ... ad0=1 / ad0=5 / ad0=19 / ad0=2
```

`b34=2` = HQ, `htype=1`, `bld2c=3` → gałąź B. Wybrane dobra (1 woda, 5 drewno, 19 chleb, 2 glina)
to dokładnie towary, które HQ ma w `logicstock` **i** dla których istnieje budynek-źródło.

## 3. Dlaczego gałąź B nie widzi węgla — limit 55

```
0x45FC79  cmp [bld+0x2C],3        ; budynek gotowy
0x45FC7D  je 0x45FC95
0x45FCAA  [ebp-0x4] = 0xD0        ; good = 1
0x45FCA3  [ebp+0x14] = 1
0x45FCB1  push 0 ; push good ; call 0x4316F3(bld, good, 0)   ; „slot istnieje"
0x45FCC6  call 0x43179D(bld, good)                            ; „stock < wymagane"
          ... dopisz do tablicy kandydatów (count = [ebp-0x2A0])
0x45FD07  [ebp-0x4] += 0xD0 ; inc good
0x45FD11  cmp [ebp-0x4], 0x2CB0   ; ← 0x2CB0 = 55 × 0xD0
0x45FD18  jle 0x45FCB1
```

Po pętli `0x4493D5` (z callbackiem `0x45FE0A` dla `logicmaintype == 1`, tj. HQ) sprawdza, czy
w promieniu jest **budynek produkcyjny** z tym dobrem jako **produktem**
(`0x4316F3(bld, good, 1)` + `0x4319D7(bld, good, 1) > 0`), i dopiero wtedy wybiera dobro.
Czyli HQ „zamawia" u siebie towar, a tragarz jedzie po niego do producenta — dokładnie ten
mechanizm, którego brakuje dla węgla.

Dla dobra 66 w HQ oba warunki pętli są spełnione:

| warunek | wynik dla HQ + 66 | dowód |
|---|---|---|
| `0x4316F3(HQ, 66, 0)` | `1` | `0x431F37(HQ,66) = slot 49` (`[g431F37] htype=1 good=66 -> slot=49`) i `logicmaintype 1 != 3` → `0x43177A jne 0x43178C` (al=1) |
| `0x43179D(HQ, 66)` | `1` (dopóki stock < 150) | `0x431860`: `0x431CED(HQ, slot 49)` = 150, `[HQ+49*4+0x118]` = stock |

## 4. Co na tej ścieżce jest już odblokowane dla dobra 66

Skan wszystkich `cmp ...,0x42` w obszarze transportu (`0x42A000–0x433000`, `0x449000–0x44C000`,
`0x45C000–0x460000`, `0x46C000–0x476000`; skrypt `.ai/tmp/guards42.py`, capstone):

| VA | instrukcja | stan |
|---|---|---|
| `0x4319DF` | `cmp ecx,0x42` — `0x4319D7` (ilość dobra w budynku-źródle) | **patch** `0x000319E1` (0x42→0x43) |
| `0x431A90` | `cmp ecx,0x42` — `0x431A83` | **patch** `0x00031A92` |
| `0x43194C` | `cmp ecx,0x42` — `0x431944` (ilość, fallback gałęzi 2) | **patch** `0x0003194E` |
| `0x431C80`, `0x431F80/FA7/FCE` | guardy `0x431CED` / `0x431F37` (revmap) | **patch** |
| `0x44B277` | `cmp edi,0x42` — `0x44B226` (statusy dóbr) | **patch** `0x004B279` |
| `0x46D079`, `0x46D173`, `0x46D386` | pętle skanu dóbr tragarza | **patch** |
| `0x45FCFE` | `cmp count,0x42` — zabezpieczenie tablic 66 dword | **zostaje 0x42** (`0x0005FD04`, celowo) |
| **`0x45FD11`** | **`cmp [ebp-0x4],0x2CB0` — pętla 1..55** | **BRAK — do naprawy** |
| `0x44B529` | `cmp [unit+0x218],0x42` — cykliczny skan `0x44B51C` (0..65) | brak; **nie dotyczy** HQ (selgood=0) |

Wniosek: **jedynym** twardym ograniczeniem dla dobra 66 na ścieżce HQ → producent jest granica
pętli `0x45FC5A`. Dobra 56..65 nie istnieją w `logicstock` HQ, więc `0x431F37` zwraca dla nich
`-1` i pętla je pomija — rozszerzenie granicy nie zmienia zachowania dla dóbr 1..55.

## 5. Patch (WDROŻONY 23.11)

```c
{ 0x0005FD14, 0, 4, { 0xA0, 0x35, 0x00, 0x00 }, "f45FC5A galaz B (budynek gotowy, maintype!=3): petla dobr 1..55 -> 1..66 (0x2CB0 -> 0x35A0), HQ/magazyn moze prosic o dobro 66" },
```

- VA `0x45FD11`, instrukcja `81 7D FC B0 2C 00 00` (`cmp dword [ebp-0x4],0x2CB0`), imm32 @ RVA `0x5FD14`.
- `0x35A0 = 66 × 0xD0 = 13728`; po sprawdzeniu dobra 66 pętla wychodzi (`0x3670 > 0x35A0`).
- Wpis wchodzi **na koniec** `PATCHES[]` w `etapa_gen/patches_ext.h` (obok bloku stride `0x188`,
  przed linią `};`). Uwaga: `EtapC.cpp` używa indeksów `i == 3` i `i == 4` (`patches.h`) — nie
  dotyczy to tabeli `patches_ext.h`, ale i tak nie ruszamy początku tabeli.
- Bez zmian danych: HQ ma już `logicstock 66 150 1`; `jobDefaultGood`/`jobEnablesGood`/`revmap[]`
  nietknięte. Zero zmian w `cnmod_hook` — istniejąca sonda `[gate 4316F3 REVMap]` loguje **każde**
  dobro modowane (66) razem z `caller`, więc dowód jest w obecnym buildzie.

### 5.1. Weryfikacja statyczna (`.ai/scripts/verify_patch_5fd14.py`)

```
wpisow w PATCHES[]: 773
kolizji (rozne wartosci): 0
wpis 0x5FD14: JEST 1 szt.  off= 0 size= 4 bytes= A0 35 00 00
PRZED @0x0045FD11: 81 7D FC B0 2C 00 00   ->  cmp dword ptr [ebp - 4], 0x2cb0
PO    @0x0045FD11: 81 7D FC A0 35 00 00   ->  cmp dword ptr [ebp - 4], 0x35a0
imm: 0x2CB0 = 11440 = 55 * 0xD0  ->  0x35A0 = 13728 = 66 * 0xD0
```

### 5.2. Build

- `etapc\build.bat` → **OK**, `EtapC.dll` 104 448 B, 23.11.2026 19:58:13, SHA256
  `7FAAABD8152C429B4A5A58039ACAF03328F13F985E34225CE041BCD3417053E1`.
- Kopia w rootcie identyczna z `etapc\EtapC.dll`; opis patcha obecny w binarce (1 × ASCII).
- Backup przed zmianą: `etapa_gen/patches_ext.h.bak_hq55_20261123-1957`,
  `EtapC.dll.bak_hq55_20261123-1957`.
- **Cofnięcie** (gdyby patch zaszkodził): usunąć wpis `0x0005FD14` z `PATCHES[]` i przebudować,
  albo natychmiast podmienić `EtapC.dll` z `EtapC.dll.bak_hq55_20261123-1957` (gra zamknięta).
- **Weryfikacja po sesji:** `python .ai\scripts\check_hq55.py` — wypisuje 6 kryteriów, kontrolę
  regresji (`good=1/5/19`), licznik crashy i werdykt. Log jest dopisywany między sesjami, więc
  skrypt analizuje **tylko ostatnią sesję** (od ostatniego markera `===== cnmod_hook.dll`);
  `--all` = cały plik.
  **Uwaga do baseline'u:** pierwsza wersja skryptu miała błędne regexpy dla `stockWrite`
  (brakowało `bldg=…` przed `htype=`) i `frames` (brakowało `atomic=…`), więc „0" dla punktów
  4a/4b/5 w logu z 22.11 było **artefaktem skryptu**, nie brakiem przepływu (w starej sesji
  `htype=57 good=66 amount=-1` występuje, m.in. l. 37662, a `frames` z `ad4=66` — 56 940 razy).
  Poprawny baseline dla punktów 1–3 (0 wystąpień w sesji 22.11) pozostaje w mocy.

## 6. Kryteria rozstrzygające (jedna sesja, gra zamknięta przy podmianie)

Sukces (wszystkie punkty):

| # | linia w `logs/cnmod_hook.log` | co dowodzi |
|---|---|---|
| 1 | `[gate 4316F3 REVMap] ... htype=1 good=66 flag=0 -> 1 caller=0x45FCBD` | pętla `0x45FC5A` **testuje** dobro 66 dla HQ |
| 2 | `[fc5a] ... job=24 b34=<HQ> htype=1 bld2c=3 -> 1 good=66` | planista HQ **wybrał** węgiel (znalazł źródło) |
| 3 | `[act5] WYJSCIE unit=... job=24 ... b34=<HQ> ad0=66` | tragarz **z HQ** rusza po węgiel |
| 4 | `[stockWrite] htype=57 good=66 amount=-1` + `[frames] job=24 ad4=66` | węgiel **zabrany z chaty** i **niesiony** |
| 5 | `[stockWrite] htype=1 good=66 amount=+1` | węgiel **dowieziony do HQ** |

Obalenie / cofnięcie patcha:

| obserwacja | wniosek |
|---|---|
| brak punktu 1, a `logs/etapc.log` **nie** ma `patch ... (rva 0005FD14 ...)` | patch się nie zaaplikował (sprawdzić `patches applied: N/N`) |
| punkt 1 jest, ale `-> 0` dla `htype=1` | HQ odrzuca dobro 66 już w `0x4316F3`/`0x431F37` → problem danych (slot/flag), patch cofnąć |
| punkt 1 `-> 1`, brak punktu 2 | callback `0x45FE0A` odrzuca chatę jako źródło → sondować `[bld+0x7D0]`, `[bld+0xC] == [ctx+0x214]`, `0x4319D7(hut,66,1)` |
| punkt 2 jest, brak punktu 3 | blokada w `0x45C4AC` (rezerwacja `0x431D2A`) — analizować osobno |
| punkty 1–3 są, brak 4 | tragarz nie dojeżdża / nie podnosi — analizować `0x475190`/`0x474B13` |
| crash / `logs/crash.txt` niepusty | natychmiast cofnąć patch |

Kontrola regresji: w tej samej sesji muszą nadal występować `[fc5a] htype=1 -> 1 good=1/5/19`
(dostawy waniliowe) — patch nie może ich wyciąć.

## 7. Czego NIE zmieniamy

`jobDefaultGood 56 66`, `revmap[]` i strażnik `hook_gate_431f37`, nazwy DLL/katalogów/logów,
granica dóbr 66, `0x0005FD04` (count guard `0x42` w `0x45FC5A` — celowo, chroni tablice 66 dword).
Bez commita (decyzja użytkownika 17.11).

## 8. Korekta wcześniejszej notatki

`RE-2026-11-18-TRANSPORT-WEGLA-REAL.md` (l. 150) podaje `0x431DDF` = „1 gdy budynek **ma brak**
dobra". Kod (`0x431E74`: `0x431CED(bld,slot)` → `cmp [bld+slot*4+0x118], eax` → `sbb`/`inc`) daje
`1` gdy **stock >= wymagane** (czyli „pełny / nie potrzebuje"), `0` przy braku. Potwierdza to log
`[g431DDF] htype=14 good=19 stock=0..2 req=100 -> 0` (pusty magazyn → 0). Wniosek: gałąź 2
`0x46D265` najpierw szuka produktu **pełnego**, a gdy takiego nie ma — produktu o **największej
ilości** (`0x431944`).

## 9. Wynik sesji testowej (23.11.2026, log 20:01) — **SUKCES**

Sesja: `logs/cnmod_hook.log`, 24 005 073 B / 219 829 linii (2 sesje w pliku; analizowany zakres
186122–219829), `EtapC.dll` 19:58:13 (z patchem), `cnmod_hook.dll` z 22.11.
Weryfikacja: `python .ai\scripts\check_hq55.py` → **WERDYKT: SUKCES** (6/6 kryteriów).

| # | kryterium | wystąpień | pierwszy dowód |
|---|---|---|---|
| 1 | `[gate 4316F3 REVMap] … htype=1 good=66 flag=0 -> 1` | 28 | l. 187133 `caller=0045fcbd` |
| 2 | `[fc5a] … b34=2 htype=1 bld2c=3 -> 1 good=66` | 3 | l. 187138 |
| 3 | `[act5] WYJSCIE … ad0=66` | 4 | l. 187142 |
| 4a | `[stockWrite] bldg=… htype=57 good=66 amount=-1` | 3 | l. 187439 |
| 4b | `[frames] … job=24 … ad4=66` | 2877 | l. 187440 |
| 5 | `[stockWrite] bldg=… htype=1 good=66 amount=1` | 3 | l. 192152 |

Pełny łańcuch jednej dostawy (numery linii):

```
187133  [gate 4316F3 REVMap] building=1cde9fe0 htype=1 good=66 flag=0 -> 1 caller=0045fcbd
187138  [fc5a] unit=1d80b2e0 job=24 b34=2 htype=1 bld2c=3 -> 1 good=66
187142  [act5] WYJSCIE unit=1d80b2e0 job=24 acc=2 ad0=66 ad4=0
187439  [stockWrite] bldg=1cdeb780 htype=57 good=66 amount=-1     ; zabrane z chaty
187440  [frames] unit=1d80b2e0 job=24 atomic=8 ad0=66 ad4=66      ; niesie węgiel
192152  [stockWrite] bldg=1cde9fe0 htype=1 good=66 amount=1        ; dowiezione do HQ
```

Trzy dostawy w jednej sesji (`192152`, `213508`, `218678`), trzy pobrania z chaty
(`187439`, `200125`, `218843`). `crash.txt` pusty, w logu 0 wpisów crash. Regresja OK:
`[fc5a] htype=1 -> 1 good=1/5/19` nadal występuje (2× w tej krótkiej sesji; w poprzedniej 19×).
Callerzy bramki dla dobra 66 przy `htype=1`: `0x45FCBD` 19×, `0x47487A` 3×, `0x45ECFF` 3×,
`0x4746E8` 2×, `0x4751EE` 1× — czyli po odblokowaniu pętli węgiel pytany jest też z innych
ścieżek (pickup/ekwipunek), bez błędu.

## 10. Zakres: pula dóbr i limity — czy to działa dla **wszystkich** nowych surowców?

**Tak dla całej dzisiejszej puli (dobra 1..66), nie dla 67..126.**

| element | przed CNMX | dziś | uwaga |
|---|---|---|---|
| aktywna granica indeksu dobra (runtime) | `0x42` = 66 → dobra 0..65 | `0x43` = 67 → dobra 0..66 | **+1 dobro** (66 = węgiel); ~40 miejsc `cmp …,0x42` → `0x43` |
| walidator `goodtypes` (`0x4159F1`) | `0x42` | `0x7F` = 127 | pojemność **ładujący**, nie aktywna pętla |
| struktura rekordu/stride (`NEW_GOOD_MAX`, `NEW_STRIDE`, `NEW_ELEM_SIZE`) | 66 | `0x7F` = 127 | przygotowane pod Phase 2 |
| `house_type+0x37C` `revmap[]` | 66 wpisów (0..65) | bez zmian | dobra ≥66 obsługuje strażnik `hook_gate_431f37` (`REVMAP_COUNT = 66`) skanem `logicstock` — **nie jest** blokerem |
| `unit+0x21C` `stan[]` | 66 dwordów (0x108, do +0x324) | bez zmian | dobro 67+ wchodzi na `+0x328` (licznik produkcji) — kolizja |
| tablica kandydatów w `0x45FC5A` | 66 dwordów × 2 | bez zmian | guard `0x0005FD04` (`0x42`) chroni przed przepełnieniem |

Dane (stan 23.11, `Data/logic/goodtypes.ini` + `CN.PLMOD/types/houses.ini`):

- 70 rekordów `[goodtype]`, **65 unikalnych `type`**, zakres 1..67; duplikaty `type`
  27 (`beer`/`wine`), 49 (`cannon`/`ammunition`/`gunpowder`), 59 (`iron ore`/`coal`),
  60 (`gold ore`/`gems ore`); brak 50 i 51.
- `type 66` = `coal`, `type 67` = `tar` (tar **nie ma** slotu w żadnym budynku — dziś martwy).
- `houses.ini`: 57 bloków `[logichousetype]`, 408 wpisów `logicstock` (max good 66),
  66 wpisów `logicproduction` (max good 66).

Co to znaczy praktycznie:

- Nowy surowiec o indeksie **≤ 66** działa w transporcie **bez żadnych zmian w kodzie** —
  wystarczą dane: `logicstock <good>` w budynku zamawiającym (HQ/magazyn) i
  `logicproduction <good>` u producenta. Pętla planisty (po patchu `0x5FD14`) sięga 66,
  `hook_gate_431f37` mapuje każde dobro ≥66 przez `logicstock`, granice `0x43` przepuszczają.
- Nowy surowiec o indeksie **≥ 67** **nie zadziała** — i nie chodzi o ten patch, tylko o Phase 2:
  `unit+0x21C` (66 dwordów) trzeba przenieść/rozszerzyć do 127 razem z `+0x328` i `+0x430`
  (to zmienia layout rekordu jednostki → wszystkie offsety w hookach), `house_type+0x37C`
  `revmap[]` 66 → 127, ~40 granic `0x43` → `0x7F`, tablica kandydatów w `0x45FC5A`
  i format zapisu gry. Plan: `.ai/docs/PHASE2-LIMIT-EXPANSION-PLAN.md` (ryzyko: stare zapisy).

Liczby z danych odtwarza `python .ai\scripts\report_goods_pool.py`; patch w binarce sprawdza
`python .ai\scripts\verify_patch_5fd14.py`.

## 11. Powiązane

- [`HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md`](HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md)
  — pomiar A/B, cofnięcie `jobEnablesGood 24 66`, sekcja 8.2 („gałąź 2 już obsługuje węgiel").
  **Uwaga:** tamtejszy wniosek „patch `0x45FD14` nie jest potrzebny" dotyczy tragarza
  **przypisanego do chaty**; dla tragarza **z HQ** gałąź B jest jedyną ścieżką (sekcja 2 wyżej).
- [`HANDOFF-2026-11-17-STRIDE-0x188.md`](HANDOFF-2026-11-17-STRIDE-0x188.md) — rekord stosów.
- [`RE-2026-11-18-TRANSPORT-WEGLA-REAL.md`](RE-2026-11-18-TRANSPORT-WEGLA-REAL.md) — rozkład
  decyzji tragarza (sekcja 2.5 = `0x46D265`).
