# HANDOFF 2026-12-13 — S4a: stosy/pule dóbr 67+ (rekord `0x512750` 0x184→0x278, mapa krajobrazu do 126, ramka konstruktora budynku do 127 slotów) + dane typów krajobrazu 89/90/91

## 1. Cel i decyzje

**Cel:** usunąć twardą granicę „dobra 0..66” w warstwie **stosów na ziemi** i **mapy
krajobrazu**, tak aby dobro 67+ (smoła) mogło utworzyć stertę, być widoczne w UI
i zostać podniesione z ziemi.

**Decyzje użytkownika (13.12.2026):**

| # | decyzja | konsekwencja w kodzie |
|---|---|---|
| D1 | wdrożyć **pełne S4a dla 67+** (kod + potem dane) | 94 nowe wpisy w `etapa_gen/patches_ext.h` |
| D2 | pętla mapy `0x412B98` — **code cave, zapis tylko dla `tag >= 2`** | cave `0x4F2680`; `map[0]`/`map[1]` nie są nadpisywane |
| D3 | grafika: **zapożyczyć istniejące palety**, zero nowych assetów | `goods_leather` / `goods_stone` / `goods_wood`, kadry z `ls_goods.bmd` |

**Granice twarde (nietknięte):** `0x7F` tylko jako górna granica (indeks dobra 127
zakazany), `jobDefaultGood 56 66` nietknięty, strażnik `hook_gate_431f37` nietknięty,
guard `0x0005FD04` nietknięty, nazwy DLL/katalogu/logów bez zmian.

---

## 2. Dowody (co było i skąd to wiadomo)

### 2.1 Rekord stosu dobra `0x512750` (pula 400 rekordów)

| fakt | adres | źródło |
|---|---|---|
| `malloc(0x25E40)` = 400 × `0x184` | `0x4267A9` | `RE-2026-11-16-CENSUS-DOBR.md` |
| `mov ebp,0x184` — stride rejestracji puli | `0x4267B9` | jw. |
| 66 × `imul r,r,0x184` + 3 × `add r,0x184` | lista w `PROPOZYCJA-2026-11-17-STRIDE-0x188.md` | jw. |
| `push 0x184` — `memset` całego rekordu | `0x44723C` | jw. |
| `push 0x108` + `lea +0x7C` — `memset` **spisu dobr** (66 dwordów) | `0x4473BB` | jw. |
| **2 × `imul r,r,0x61`** — stride liczony **w dwordach** (`0x184/4 = 0x61`) | `0x41BC35`, `0x41BCB0` | jw. (pułapka: `imm8`) |

Stan po 17.11.2026: rekord `0x188` (spis 67 dwordów `0x10C`) — dobro 66 działało,
**67+ wypadało poza spis** (`0x7C + 67*4 = 0x188` = początek następnego rekordu).

### 2.2 Mapa krajobrazu `0x510C60`

`FUN_00412b62` (decomp `.ai/tmp/s4a/decomp/functions/0x412b62.c`):

```c
_memset(&DAT_00510c60,0,0x2c0);            // 176 dwordów -> tagi 0..126 mieszczą się
iVar2 = 0;
piVar1 = (int *)(DAT_00511420 + 0x20);      // pole +0x20 = landscapetype rekordu dobra
do {
  (&DAT_00510c60)[*piVar1] = iVar2;         // map[landscapetype] = numer slotu dobra
  iVar2++;
  piVar1 += 0x34;                           // +0xD0 = następny slot typu
} while (iVar2 < 0x38);                     // <-- koniec na dobrze 55
```

* Parser typów dóbr `FUN_0041592e` (`0x41592e.c`) trzyma rekord **pod numerem type**
  (`DAT_00511420 + type*0xD0`) ⇒ **numer slotu = ID dobra** (mapa zwraca ID dobra).
* Duplikaty `type` w `goodtypes.ini` → ostatni blok `[goodtype]` wygrywa.
* Tabela ma **176 dwordów** (zerowanych `0x2C0` B) ⇒ podniesienie pętli do 126
  **nie wymaga** powiększania tabeli.

### 2.3 Ramka konstruktora budynku `FUN_00430FDA`

| fakt | adres |
|---|---|
| `sub esp,0x108` (66 dwordów) | `0x430FDF` |
| 3 × baza tablicy `-0x108(%ebp)` | `0x4310CF`, `0x43111D`, `0x431182` |
| `cmp ebx,0x42; jl` (dobra 0..66) | `0x4311AE` (imm `0x4311B0`) |
| `FUN_00452C34` — `push 0x108` (`memset` tablicy ilości per dobro), **1 caller** (`0x4310DC`) | `0x452C3C` |

Audyt stosu funkcji (`0x430FDA..0x431250`): **jedyne** odwołania do lokalnych poniżej
`ebp` to `-0x108` (ta sama tablica) — brak innych zmiennych, które powiększenie ramki
mogłoby nadpisać.

### 2.4 Parser `landscapetypes.cif` — tabela typów już 127

`FUN_004162e5` (`0x4162e5.c`): `operator_new(0x35A0)` → **patch `0x416316`** → `0x4D74`
(= 127 × `0x9C`), licznik `0x58 → 0x7F` (`0x416330`), walidator `type < 0x58 → 0x7F`
(`0x4163FA`). **Typy 89/90/91 są więc parsowalne** — patche z 30.10 (obsługa typu 88).

### 2.5 15 czytelników mapy `0x510C60` — audyt ryzyka OOB

| adres | co robi z wartością mapy | ryzyko dla dobra 67 |
|---|---|---|
| `0x41B288` | `cmp $0, map[lt]` | brak |
| `0x41B2B0` | `map[lt]` → `rec+0x7C+good*4` (spis stosu) | **rozwiązano**: rekord `0x278` (S4a) |
| `0x41B500` | `map[lt]` porównanie | brak |
| `0x435CF4` | `map[lt]` → `FUN_0042DB76(unit,good,1)` | `unit+0x1E0+good` — bajt, istnieje od S1d |
| `0x436286` | jw. | jw. |
| `0x43B758` | `map[lt]` porównanie | brak |
| `0x43BB4B` | `map[lt]` porównanie | brak |
| `0x44740C` | `cmp $0, map[lt]` | brak |
| `0x44741E` | `map[lt]` → `rec+0x7C+good*4` | **rozwiązano**: rekord `0x278` (S4a) |
| `0x452CB4` | `map[lt]` → tablica per-dobro w `FUN_00452C34` | **rozwiązano**: `memset 0x1FC` (S4a) |
| `0x462CEE` | `map[lt]` → zapis do pola struktury | brak |
| `0x4BD28F` | `map[lt]` → `FUN_0042F710(good,1)` (nazwa) | nazwa 67 istnieje (`goods.ini`, 06.12) |
| `0x4310F8` | `map[lt]` → tablica lokalna `-0x108(%ebp)` | **rozwiązano**: `-0x1FC` (S4a) |
| `0x412B8B` | sam writer mapy | patrz §3.2 |

`FUN_0042F710(good,flag)` liczy indeks `good*2+(flag>1)` w tablicy nazw `DAT_00511698`
— dla 67 to 134/135, a `goods.ini` ma `stringn 67` (06.12) ⇒ bez NULL-a.
Ikona dobra 67: granica `0x7F` + tablica 127 dwordów (`DAT_00568740`) już S3-B2/06.12.

---

## 3. Implementacja — EtapC (`etapa_gen/patches_ext.h`)

Tabela: **889 → 903 wpisów** (stary blok P-A 75 wpisów i stary blok ramki 5 wpisów
zastąpione; **94 nowe wpisy**).

### 3.1 Rekord stosu: `0x184 → 0x278` (spis 66 → 127 dwordów)

| co | wartość | miejsca |
|---|---|---|
| `imul r,r,0x184` → `imul r,r,0x278` | 66 × | `0x411DEB` … `0x4CD2D8` |
| `add r,0x184` → `add r,0x278` | 3 × | `0x426908`, `0x42DD30`, `0x447060` |
| `mov ebp,0x184` → `0x278` | 1 × | `0x4267BA` |
| `push 0x184` (`memset` rekordu) → `0x278` | 1 × | `0x44723C` |
| `push 0x108` (`memset` spisu) → `push 0x1FC` | 1 × | `0x4473BB` |
| `malloc(0x25E40)` → `malloc(0x62800)` (400 × `0x278`) | 1 × | `0x4267AA` |

**`0x9E` nie mieści się w `imm8`** (ze znakiem) ⇒ dwa miejsca liczące stride
w dwordach wymagają code cave:

| miejsce | oryginał | patch | cave |
|---|---|---|---|
| `0x41BC35` (11 B) | `imul esi,esi,0x61` + `add 0x4(%edi),%esi` + `andl $0,0x7C(%eax,%esi,4)` | `E9 rel32` + 6 × `NOP` | `0x4F2650` (19 B): `imul esi,esi,0x9E` / `add 0x4(%edi),%esi` / `andl $0,0x7C(%eax,%esi,4)` / `jmp 0x41BC40` |
| `0x41BCB0` (6 B) | `imul eax,eax,0x61` + `lea 0x4(%esi),%ecx` | `E9 rel32` + `NOP` | `0x4F2670` (14 B): `imul eax,eax,0x9E` / `lea 0x4(%esi),%ecx` / `jmp 0x41BCB6` |

### 3.2 Mapa krajobrazu: pętla `0x412B98` → cave `0x4F2680`

Oryginał (20 B, `0x412B89..0x412B9C`):

```
mov (%eax),%edx ; mov %ecx,0x510c60(,%edx,4) ; inc %ecx ; add $0xD0,%eax
cmp $0x37,%ecx ; jle 0x412B89
```

Nowa wersja (cave, 30 B) — **zapis tylko dla `tag >= 2`** (decyzja D2):

```
mov  (%eax),%edx
cmp  $0x2,%edx
jb   .skip                 ; tagi 0 i 1 pomijane (puste sloty + "void")
mov  %ecx,0x510c60(,%edx,4)
inc  %ecx                  ; licznik slotu rośnie ZAWSZE (tak jak w oryginale)
add  $0xD0,%eax
cmp  $0x7F,%ecx
jl   .start
jmp  0x412B9D              ; powrót do oryginalnego kodu
```

**Skutek dla mapy (wyliczone na danych, `.ai/tmp/s4a/map_compare.py`):**

| tag | przed | po |
|---|---|---|
| 0 | 51 (artefakt: „bread” ma `landscapetype 0`) | 0 (z `memset`) |
| 1 | 0 | 0 (bez zmian) |
| 88 (węgiel) | 0 (ustawiane hookiem z INI) | **66** (silnik) |
| 89 (textile) | 0 | **56** |
| 90 (saltpeter) | 0 | **64** |
| 91 (smoła) | 0 | **67** |
| pozostałe tagi 2..87 | bez zmian | bez zmian |

`map[0]` zmienia się z 51 na 0 — 51 było artefaktem rekordu „bread” z
`landscapetype 0`; żaden obiekt krajobrazu nie ma typu 0.
Hook `hook_init_landscape_table` nadal dopisuje `88→66`, `89→56`, `90→64`, `91→67`
(`CN.PLMOD/types/landscape_good_map.ini`) — wartości zgodne z silnikiem.

### 3.3 Ramka konstruktora budynku (`FUN_00430FDA`)

| adres | było | jest | znaczenie |
|---|---|---|---|
| `0x430FDF` | `sub esp,0x108` | `sub esp,0x1FC` | 127 dwordów |
| `0x4310D1` | `lea -0x108(%ebp)` | `lea -0x1FC(%ebp)` | baza (arg `0x452C34`) |
| `0x431120` | `lea -0x108(%ebp)` | `lea -0x1FC(%ebp)` | baza (walencja) |
| `0x431185` | `lea -0x108(%ebp)` | `lea -0x1FC(%ebp)` | baza (pętla drop) |
| `0x4311B0` | `cmp ebx,0x42` | `cmp ebx,0x7F` | dobra 0..126 |
| `0x452C3C` | `push 0x108` | `push 0x1FC` | `memset` tablicy per dobro |

Wpis `0x000311B0` w sekcji „WĘGIEL 66” (był `0x43`) przestawiony na `0x7F` —
obecnie **oba** wpisy (`0x311B0`) mają tę samą wartość (bez konfliktu zapisów).

---

## 4. Dane (poza gitem — `Data/` i `CN.PLMOD/`)

### 4.1 `Data/logic/goodtypes.ini` (cp1250, CRLF, bez BOM)

| dobro | było | jest | dodatkowo |
|---|---|---|---|
| 56 textile | `landscapetype 80` (`cadaver_meat`!) | `landscapetype 89` | — |
| 64 saltpeter | `landscapetype 85` (`chest_wooden`!) | `landscapetype 90` | — |
| 67 tar | `landscapetype 7` (**drewno**!) | `landscapetype 91` | + `landscapeToHarvest 91`, `landscapeToPickup 91`, `landscapeToStore 91`, `atomicForHarvesting 24` |

Bez tej zmiany podniesiona pętla mapy przemapowałaby tag 7 na smołę (drewno przestałoby
działać), a tagi 80/85 nadpisałyby `cadaver_meat` / `chest_wooden`.

### 4.2 `CN.PLMOD/types/landscape_good_map.ini` (cp1250, CRLF)

```
88 = 66
89 = 56
90 = 64
91 = 67
```

### 4.3 `Data/logic/landscapetypes.cif` — typy 89/90/91

Kopia wzorca typu 88 (węgiel, potwierdzony w grze 30.10); `transition 3 <typ> 2 -1 <good>`
= podniesienie sterty zwraca dobro `<good>`:

```
%01%landscapetype
%02%type 89
%02%name "textile"
%02%allowedonland 1
%02%maximumValency 6
%02%transition 3 89 2 -1 56
%02%transition 4 89 2 +1 0
%02%debugcolor 120 90 60
```
(analogicznie 90 `saltpeter` → 64, 91 `tar` → 67)

Nagłówek CIF: licznik linii body `0x2C7 → 0x2DF` (+24). Plik: 15 850 → 16 383 B.

### 4.4 `Data/engine2d/inis/landscapes/landscapes.cif` — sterty

Trzy obiekty `GfxLandscape` (wzorzec `coal pile 01`), **zero nowych assetów**:

| obiekt | `LogicType` | paleta | kadry (`GfxFrames`) |
|---|---|---|---|
| `textile pile 01` | 89 | `goods_leather` | 5→79, 4→78, 3→77, 2→76, 1→75 |
| `saltpeter pile 01` | 90 | `goods_stone` | 5→19, 4→18, 3→17, 2→16, 1→15 |
| `tar pile 01` | 91 | `goods_wood` | 5→4, 4→3, 3→2, 2→1, 1→0 |

Boby: `ls_goods.bmd` / `ls_goods_s.bmd` (jak waniliowe sterty).
Nagłówek CIF: `0x548D → 0x54D2` (+69). Plik: 683 839 → 685 884 B.

**Backupy danych** (obok plików):
`Data/logic/landscapetypes.cif.bak_s4a_20261213_225228`,
`Data/engine2d/inis/landscapes/landscapes.cif.bak_s4a_20261213_225228`.
(Backupy `goodtypes.ini` / `landscape_good_map.ini` — patrz §6.)

---

## 5. Weryfikacja statyczna (przed testem w grze)

| krok | wynik |
|---|---|
| `python .ai/scripts/gen_phase2_s4a.py --verify` | **OK** — 79 miejsc skalarnych zgodnych z `CN.PLMOD.exe` (0 rozbieżności), 3 regiony pod `E9` zgodne, 3 cave'y w zerach, brak kolizji z tabelą |
| `python .ai/scripts/gen_phase2_s4a.py --write` (2×) | **idempotentny** (SHA256 tabeli bez zmian) |
| `python .ai/scripts/audit_good_bounds.py` | 903 wpisów; `0x7F` = 115, `0x43` = 26, `0x42` przywracane = 4; niezpatchowane `0x42`/`0x43` = fałszywe trafienia (UI/parsery) |
| objdump obrazu po patchach | cave 1/2/map poprawne; `sub esp,0x1FC`; `cmp ebx,0x7F`; `push 0x1FC` |
| skrypt pokrycia `.ai/tmp/s4a/check_coverage.py` | stary blok P-A (75 adresów) ⊂ nowy zestaw; jedyne 2 różnice to bajty `imm8` w `0x41BC37`/`0x41BCB2` (zastąpione skokiem do cave) |
| skrypt celów `.ai/tmp/s4a/check_targets.py` | **0** branch/call w środek zastępowanych regionów (`0x412B89..0x412B9C`, `0x41BC35..0x41BC3F`, `0x41BCB0..0x41BCB5`) |
| `python .ai/scripts/ini_normalize.py` (dry-run) | **plików zmienionych 0**, 0×U+FFFD, CRLF ✓ |
| `python .ai/scripts/gen_s4a_landscape_data.py --verify` | round-trip `C→T→C` **bajt w bajt** dla obu plików `.cif` |
| diff tekstu `.cif` po zapisie | **tylko** 3 nowe bloki + nagłówek (żadna inna linia) |
| build `etapc\build.bat` (gra zamknięta) | OK — `EtapC.dll` **113 664 B**, SHA256 `357F4BC9AD2CE32F11158E107D9D65722B79957502692B52433F37EDE46B7858` |
| skan DLL | 94× `"S4a"` w opisach patchy = 94 nowe wpisy ✓ |
| `cnmod_hook.dll` | **nietknięty** (280 064 B) |

**Backupy DLL:** `G:\Games\CnMod-backups\EtapC_903-S4a_20261213-223301\EtapC_przedS4a.dll`
(112 128 B, przed S4a) oraz `EtapC-20261213-230121-S4a-stosy-final.dll` + `.zip`
+ `patches_ext-20261213-230121-S4a-stosy-final.h`.

---

## 6. Zmiany w plikach gry (poza gitem) — lista i backupy

| plik | zmiana | backup |
|---|---|---|
| `Data/logic/goodtypes.ini` | 3 × `landscapetype`, +4 pola dla 67 | `goodtypes.ini.bak_s4a_20261213_230351` (12 265 B) |
| `Data/logic/landscapetypes.cif` | +3 typy (89/90/91) | `landscapetypes.cif.bak_s4a_20261213_225228` (15 850 B) |
| `Data/engine2d/inis/landscapes/landscapes.cif` | +3 sterty | `landscapes.cif.bak_s4a_20261213_225228` (683 839 B) |
| `CN.PLMOD/types/landscape_good_map.ini` | +3 wpisy (89/90/91) | `landscape_good_map.ini.bak_s4a_20261213_230351` (282 B) |
| `EtapC.dll` | rebuild (903 wpisów) | `G:\Games\CnMod-backups\*` |

Kopia `goodtypes.ini` i `landscape_good_map.ini` z 13.12 odtworzona **co do bajtu**
z zapisanych zmian (skrypt `.ai/tmp/s4a/make_backups.py`); dla `goodtypes.ini` różnica
względem backupu z 30.10 to dokładnie znane zmiany z 30.10/31.10 (`landscapetype 20→88`,
`landscapeToPickup/Store`) i z 05.12 (`atomicForProduction 38→46`) — czyli stan sprzed S4a.

---

## 7. Test w grze — DO WYKONANIA

### 7.1 Start

1. Gra zamknięta ✅ (build + podmiana DLL zrobione przy zamkniętej grze).
2. Start gry → `logs/etapc.log`: **`patches applied: 903/903 ok`**.
3. `logs/crash.txt` = **0 B**.

### 7.2 Kryteria odbioru

| # | czynność | oczekiwanie |
|---|---|---|
| K1 | **drewno** (good 5) — sterta na mapie, podnieś | działa jak przed S4a (regresja) |
| K2 | **węgiel** (good 66) — sterta, podnieś | działa (dowód działania `0x188` z 17.11) |
| K3 | **smoła** (good 67) — sterta na mapie, podnieś | sterta typu 91 znika, wraca **smoła** (nie drewno!) |
| K4 | **textile** (56) / **saltpeter** (64) — sterta | widoczna, podniesienie daje właściwe dobro |
| K5 | UI: tooltip/etykieta sterty smoły | nazwa „Smoła”, brak crashu sortowania listy |
| K6 | log `cnmod_hook.log` | `[lgm] table[88] = 66 / table[89] = 56 / table[90] = 64 / table[91] = 67` |
| K7 | zapis + wczytanie gry | bez crashu, `crash.txt` = 0 B |
| K8 | `logs/etapc.log` po restarcie | `903/903 ok` |

### 7.3 Kryteria obalenia (gdyby coś nie działało)

| objaw | co oznacza |
|---|---|
| `crash.txt` ≠ 0 B po K1–K4 | S4a (ramka/rekord) uszkadza stosy ⇒ cofnąć `etapa_gen/patches_ext.h` (backup `patches_ext-20261213-230121-S4a-stosy-final.h`) i `EtapC.dll` |
| drewno znika po podniesieniu (zamiast drewna — smoła) | pętla mapy nadal nadpisuje tag 7 ⇒ sprawdzić, czy `goodtypes.ini` ma `landscapetype 91` dla typu 67 (i/lub cave `0x4F2680`) |
| sterta smoły nie pojawia się | `landscapetype 91` / `landscapeToPickup 91` w `goodtypes.ini` lub brak obiektu `tar pile 01` w `landscapes.cif` |
| `patches applied: < 903/903` | konflikt adresów w tabeli (patrz `apply_patches.py`) |

### 7.4 Znane ograniczenie (nie jest defektem S4a)

Podniesienie smoły **z ziemi do jednostki** zależy od **S3-B1** (`unit+0x21C`,
`stan[]` 66→127) — test w grze S3-B1 jest wciąż **pending** (§9). S4a przygotowuje
infrastrukturę stert; samo przemieszczenie smoły do magazynu może nie zadziałać, dopóki
S3-B1 nie przejdzie testu.

---

## 8. Ryzyka i świadome decyzje

1. **Pula stosów rośnie** `0x25E40 (152 064 B) → 0x62800 (403 456 B)` — +251 392 B RAM.
   Rekord 400 × `0x278`; zero zmian w formacie zapisu (pula jest tworzona runtime).
2. **`0x7F` jako granica** — `cmp ebx,0x7F` / `cmp ecx,0x7F` oznaczają „dobra 0..126”;
   indeks 127 pozostaje zakazany (AGENTS.md).
3. **`map[0]`: 51 → 0** — artefakt rekordu „bread”; typ krajobrazu 0 nie istnieje.
4. **Ikona smoły nadal brak** (`logicgood 67` nie ma w `goodgraphics.cif`) — świadomie
   (decyzja 08.12): wiersz bez ikony, bez crashu.
5. **Smoła→drewno przy upuszczaniu** (znane od 08.12) — **nie naprawiane** w S4a;
   S4a naprawia *stertę i podnoszenie*, nie ścieżkę upuszczania z tragarza.
6. **Duplikaty wpisów w tabeli (pre-existing, poza S4a):** `0x0001575F` i `0x0001578E`
   występują w sekcji „WĘGIEL 66” (0x43) **i** w sekcji S1 (0x42 / 0x7E) — ostatni wpis
   wygrywa; to stan z 24.11 (S1), nie zmiana S4a.

---

## 9. Co zostało (niezrobione)

| etap | stan |
|---|---|
| **S3-B1** (`unit+0x21C`, `stan[]` 66→127) | kod gotowy, **test w grze pending** — blokuje transport smoły |
| **S2** (`vehicletype`: 3 tablice per-dobro + `.rdata 0x4F6590`) | nie wdrożony (40–60 patchy) |
| **S4b** (druga AI tragarza `0x467939`) | zablokowane przez S2 (`0x44B9BD` czyta `vehicletype+0x78+good*4`) |
| **M0 `cnmx-toolkit`** | gotowy, czysty (commit `8049065`), read-only |
| **M1 `cnmx-toolkit` (edycja)** | czeka na zielone światło użytkownika |

---

## 10. Narzędzia (nowe w tej sesji)

| skrypt | co robi |
|---|---|
| `.ai/scripts/gen_phase2_s4a.py` | generator patchy S4a (`--verify` / `--write`, idempotentny) |
| `.ai/scripts/gen_s4a_landscape_data.py` | generator danych `.cif` (typ 89/90/91 + sterty), `--verify` / `--write`, z backupem i aktualizacją nagłówka CIF |
| `.ai/tmp/s4a/check_coverage.py` | pokrycie adresów: stary blok P-A vs nowy zestaw S4a |
| `.ai/tmp/s4a/check_targets.py` | 0 branch/call w środek zastępowanych regionów + audyt lokalnych `f430FDA` |
| `.ai/tmp/s4a/map_compare.py` | tabela: mapa `0x510C60` przed vs po (z danych) |
| `.ai/tmp/s4a/apply_patches.py` | nakłada tabelę na kopię `CN.PLMOD.exe` → `.ai/tmp/s4a/patched.exe` + raport kolizji (do objdump) |

---

## 11. Stan repo

- **Zmienione:** `etapa_gen/patches_ext.h` (903 wpisy), `.ai/scripts/gen_phase2_s4a.py`
  (nowy), `.ai/scripts/gen_s4a_landscape_data.py` (nowy), `.ai/docs/LIMIT-DOBR.md`,
  `.ai/docs/INDEX.md`, ten handoff.
- **Poza gitem (dane gry):** `goodtypes.ini`, `landscapetypes.cif`, `landscapes.cif`,
  `landscape_good_map.ini`, `EtapC.dll` — wersje z backupami w §6.
- **Niezwiązane, niecommitowane pliki cudzej pracy (nie ruszać):**
  `cnmod_hook/src/hooks/hook_category.cpp`, `cnmod_hook/src/hooks/hook_category.h`.
- `cnmod_hook.dll` **nietknięty**.
