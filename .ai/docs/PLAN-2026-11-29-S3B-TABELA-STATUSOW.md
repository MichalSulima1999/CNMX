# PLAN — S3-B: tabela statusów dóbr 0..126 w rekordzie `unit`

**Data:** 2026-11-29 (aktualizacja 03.12.2026)
**Status:** **S3-B1 WDROŻONE W KODZIE (02.12)** — `EtapC.dll` 112 128 B,
SHA256 `6935…E56D`, 889 wpisów w `patches_ext.h`; **test w grze do wykonania** (§8).
S3-B2 (granice `0x43` + panel) — osobny etap. Decyzje użytkownika z 29.11: wariant S3-B
zatwierdzony, zakres S3-B1 teraz / S3-B2 później, dane testowe 67 dozwolone na czas testu.

**Cel etapu:** otworzyć dobrę 67 (i ogólnie 67..126) w warstwie statusów
jednostki, żeby można było przejść pełny łańcuch produkcyjno-transportowy
(„test N" z `HANDOFF-2026-11-26-PLANISTA-BUDYNEK.md`).

---

## 1. Co zostało obalone 29.11 (dowody)

### 1.1 Ogon `unit+0xB8C..+0xC57` — **OBALONY** (to był „pełny wariant B" z 28.11)

| dowód | treść |
|---|---|
| konstruktor | `0x440498` — obiekt osadzony w `+0xB88..+0xC57` (rozmiar **0xD0 B**) |
| destruktor | `0x430CBD` |
| żywa flaga | `0x4936FC  cmp byte [esi+0xB8C], 0` — `+0xB8C` jest używane przez kod |

Wniosek: „204 B zawsze-zero" z `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` §7
było fałszywym wnioskiem (zapis zeruje nieużywane pola, ale kod ich używa).
**Opcja wybrana przez użytkownika 28.11 nie może być wdrożona w tej postaci.**

### 1.2 Blok `unit+0x328..+0x367` — **OBALONY**

To nie wolne miejsce, tylko trzy tablice per-dobro (indeksowane **slotem**, nie
numerem dobra): `+0x338` (rozstaw 0x42 = 66 wpisów, mapowanie good→slot
w `0x44B9BD  mov edx,[eax+ecx*4+0x78]`), kolejne `+0x37A` i `+0x3BC`.

### 1.3 Blok `unit+0x03C..+0x0D7` — **OBALONY**

`+0x03C` to żywe pole: `0x40C855  mov byte [esi+0x3C], 1`.

### 1.4 Wzrost stride'u `0xC58` → `0xF34` — **odrzucony wcześniej** (zgodność zapisów)

Loader czyta stride z pliku (`0x430D1B`) → stare zapisy wczytałyby się pod
złe adresy. Użytkownik odrzucił ten wariant 28.11.

**Wniosek wspólny:** „zawsze zero w zapisach" ≠ „wolne miejsce". Wszystkie
trzy kandydaty na ogonek rekordu zostały obalone.

---

## 2. Nowa lokalizacja: zapasowe bajty **wewnątrz** `stan[]`

### 2.1 Layout (bez zmiany dla dóbr 0..66)

`stan[g]` = dword @ `unit+0x21C + 4·g`, g = 0..66 → zakres `+0x21C..+0x327`.
Wartości statusów to `0x00, 0x0B, 0x0C, 0x0D, 0x0E` — **mieszczą się w bajcie**.

### 2.2 Dowód, że bajty 1..3 dwordów `stan[]` są wolne

`.ai/tmp/check_stan_spare.py` → `.ai/tmp/out_spare.txt`:

```
rekordow: 1298                (3 zapisy gry)
histogram bajtu 0 (status) w stan[0..66]:
   0x00  1551
   0x0B    71
   0x0C 83833
   0x0D  1385
   0x0E   126
naruszenia "bajty 1..3 != 0": 0
wartosci > 0x0E: 0
```

### 2.3 Nowy mapping

| dobro | adres bajtu statusu | uwagi |
|---|---|---|
| 0..66 | `unit + 0x21C + 4·g` (bajt 0 dworda) | **bez zmian** — stare zapisy działają |
| 67..126 | `unit + 0x21D + 4·(g−67)` (bajt 1 dworda `g−67`) | zakres `+0x21D..+0x309` = **60 B** |
| pojemność zapasu | bajt 1 dwordów 0..66 = **67 B** | 7 B zostaje w rezerwie (dobra 127+ poza zakresem) |

* `can_produce[good]` @ `unit+0x195` (127 B, `+0x195..+0x213`) — **nie koliduje** ✓
* `unit+0x218` (kursor) i `unit+0x1C` (selgood) to dwordy z numerem dobra —
  mieszczą 67..126 ✓
* **zapis**: rekord `unit` jest zapisywany surowym blatem (stride `0xC58`,
  `AUDYT…` §2) → ogon jest persystowany bez migracji; w starych zapisach te
  bajty są zerami (status = 0 = „brak statusu”, przeliczany przy pierwszym
  użyciu) ✓

---

## 3. KRYTYCZNE ZASTRZEŻENIE (nowe, 29.11): wanilia obsługuje `stan[]` jako **DWORODY**

To nie jest uwaga kosmetyczna — to **warunek wykonalności** wariantu ogona.

**9 zapisów dword + 11 odczytów dword + 2 RMW** (inwentarz 22 miejsc, §5):

```
0x44B243  mov dword [ebx], 0xC            ; zapis dword
0x44B257  mov dword [ebx], 0xD            ; zapis dword
0x44B271  mov dword [ebx], eax            ; zapis dword (eax = 0xC albo 0xE)
0x44B2EA  mov dword [esi+eax*4+0x21C],0xB ; zapis dword
0x44B356  and  dword [esi+eax*4+0x21C],0  ; zapis dword
0x44B360  mov  dword [esi+eax*4+0x21C],0xE
0x44B3D3  and  dword [esi+eax*4+0x21C],0
0x44B41A  mov  dword [esi+eax*4+0x21C],0xB
0x44B471  mov  dword [esi+eax*4+0x21C],0xB
0x44B3EC / 0x44B4AD / 0x44B4D4 / 0x44B53F / 0x44B57C / 0x44B590 /
0x44B5A3 / 0x44B5B7 / 0x44B5CB / 0x44B5DD / 0x42C927   ; odczyty dword
0x44B60E+0x44B613 / 0x44B627+0x44B62C                 ; inc/dec dword
```

Konsekwencje:

1. **zapis dword** do `stan[g]` zeruje bajty 1..3 → zniszczyłby ogon dobra `67+g`;
2. **odczyt dword** z `stan[g]` zwróciłby `status | (ogon << 8)` → każde
   `cmp …,0xB` przestałoby działać (cichy błąd: gorszy statusy jednostek).

→ **Wariant z ogonem w zapasowych bajtach wymaga konwersji WSZYSTKICH 22
dostępów na bajtowe + dispatcher.** Dopiero wtedy w `.text` nie zostaje ani
jedno dwordowe odwołanie do `stan[]` i ogon jest bezpieczny. To zarazem
zamyka ryzyko pominiętego miejsca: pominięcie → skan statyczny to wykryje.

---

## 4. Mechanizm: dispatcher w code cave

### 4.1 Adres statusu

```
st_addr(unit, g):
    g <= 66      -> unit + 0x21C + 4*g
    67 <= g <=126-> unit + 0x21D + 4*(g-67)
    g > 126      -> 1 B "null" zarezerwowane w cavie (odrzut, bez crashu)
```

### 4.2 Code cave

`.text` kończy się na `0x4F3000`; ostatni niezerowy bajt `0x4F241A`;
wolne **3046 B** od `0x4F21E9` (S1 zajmuje `0x4F21D0` / `0x4F21E0`).
Planowany budżet S3-B: **~200–260 B** (stuby + pętla ogona).

### 4.3 Stuby

| stub | wejście | wyjście | użycie |
|---|---|---|---|
| `st_addr` | ecx=unit, eax=good | eax=adres bajtu | wewnętrzny |
| `st_get` | ecx=unit, eax=good | eax=status (0..0x0E) | getter, `0x44B53F`, `0x42C927` |
| `st_set` | ecx=unit, stack: good, value | — | zapisy 0xB/0xE |
| `st_clear` | ecx=unit, stack: good | — | `and dword,0` |
| `st_cmp0 / st_cmpB / st_cmpC / st_cmpD / st_cmpE` | ecx=unit, stack: good | **flagi jak po `cmp`** | predykaty (kolejny `jcc` musi działać) |
| `st_rmw` | ecx=unit, stack: good, delta | — | `0x44B5F9` inc/dec (bajtowo) |
| `st_refresh_tail` | ecx=unit | — | przeliczenie statusów 67..126 |
| `st_scan` | ecx=unit | al=1 jeśli dokładnie jedno dobro ma status 1..0xB | `0x42C91C` |

**Krytyczne:** stuby `cmp` muszą zostawić **flagi** ustawione tak, jak po
oryginalnym `cmp` (bo następujące `jcc` w kodzie waniliowym ma zostać).

---

## 5. Lista miejsc do patchu (22) + budżet bajtowy

Bajty poniżej = stan **po** nałożeniu aktywnych patchów EtapC
(`.ai/tmp/gen_s3b_budget.py`).

| # | VA | instrukcja | bajty | propozycja | mieści się? |
|---|---|---|---|---|---|
| 1 | `0x44B243` | `mov dword [ebx],0xC` | 6 | `mov byte [ebx],0xC` + 3×NOP | ✓ |
| 2 | `0x44B257` | `mov dword [ebx],0xD` | 6 | `mov byte [ebx],0xD` + 3×NOP | ✓ |
| 3 | `0x44B271` | `mov dword [ebx],eax` | 2 | `mov byte [ebx],al` | ✓ |
| 4 | `0x44B2EA` | `mov dword [esi+eax*4+0x21C],0xB` | 11 | `push eax; push 0xB; mov ecx,esi; call st_set` (10) + NOP | ✓ |
| 5 | `0x44B356` | `and dword […+0x21C],0` | **8** | `push eax; mov ecx,esi; call st_clear` (8) | ✓ |
| 6 | `0x44B360` | `mov dword […+0x21C],0xE` | 11 | `push eax; push 0xE; mov ecx,esi; call st_set` (10) + NOP | ✓ |
| 7 | `0x44B3D3` | `and dword […+0x21C],0` | **8** | `push eax; mov ecx,esi; call st_clear` (8) | ✓ |
| 8 | `0x44B3EC` | `cmp dword […+0x21C],0` | 8 | `push eax; mov ecx,esi; call st_cmp0` (8, flagi w stubie) | ✓ |
| 9 | `0x44B41A` | `mov dword […+0x21C],0xB` | 11 | `push eax; push 0xB; mov ecx,esi; call st_set` (10) + NOP | ✓ |
| 10 | `0x44B471` | `mov dword […+0x21C],0xB` | 11 | `push eax; push 0xB; mov ecx,esi; call st_set` (10) + NOP | ✓ |
| 11 | `0x44B4AD` | `cmp dword […+0x21C],0xB` | 8 | `push eax; mov ecx,esi; call st_cmpB` (8) | ✓ |
| 12 | `0x44B4D4` | `cmp dword […+0x21C],0` | 8 | `push eax; mov ecx,esi; call st_cmp0` (8) | ✓ |
| 13 | `0x44B53F` | `mov edx,dword [ecx+eax*4+0x21C]` | 7 | `call st_get_edx` (5) + 2×NOP; stub zwraca `edx`=status, `eax`=dobro | ✓ |
| 14 | `0x44B576` | start `FUN_0044B576` (predykat `==0xB`) | 5 | `jmp cave_st_eqB` | ✓ |
| 15 | `0x44B58A` | start `FUN_0044B58A` (`==0`) | 5 | `jmp cave_st_eq0` | ✓ |
| 16 | `0x44B59D` | start `FUN_0044B59D` (`==0xC`) | 5 | `jmp cave_st_eqC` | ✓ |
| 17 | `0x44B5B1` | start `FUN_0044B5B1` (`==0xD`) | 5 | `jmp cave_st_eqD` | ✓ |
| 18 | `0x44B5C5` | start `FUN_0044B5C5` (`==0xE`) | 5 | `jmp cave_st_eqE` | ✓ |
| 19 | `0x44B5D9` | start `FUN_0044B5D9` (getter) | 5 | `jmp cave_st_get` | ✓ |
| 20 | `0x44B5E7` | start `FUN_0044B5E7` (setter) | 5 | `jmp cave_st_set` | ✓ |
| 21 | `0x44B5F9` | start `FUN_0044B5F9` (inc/dec) | 5 | `jmp cave_st_rmw` | ✓ |
| 22 | `0x42C91C` | cała funkcja `FUN_0042C91C` (45 B, `push esi`…`ret`) | 45 | `call cave_st_scan` (5) + 39×NOP + `ret`; cave odtwarza pętlę 0..126 bajtowo | ✓ |

Dodatkowo (nie w powyższych 22, bo to nie odwołanie do `stan[]`):

| # | VA | zmiana | powód |
|---|---|---|---|
| 23 | `0x44B22E` | `call cave_st_refresh_tail` + NOP (6 B) | przeliczenie statusów 67..126; cave odtwarza `mov esi,ecx; xor edi,edi; inc edi` |

**Uwaga o kolizji:** wpis `0x0002C93E` (`cmp esi,0x42 → 0x43`, skan) staje się
nieaktualny, bo pętla skanu idzie do cave. Podobnie wariant „cała pętla 1..66
w cave” zlikwidowałaby wpis `0x0004B279`. Wariant rekomendowany (§4.4) tego
nie wymaga.

### 5.1 Dlaczego pętla 1..66 zostaje waniliowa

Zamiast przepisywać całą pętlę przeliczania statusów (ryzyko rozbieżności
z wanilią dla dóbr 1..66), pozostawiamy ją jak jest — zmieniając **tylko**
3 zapisy na bajtowe (poz. 1–3) — a dla dóbr 67..126 dokładamy **osobną**
pętlę w cavie o identycznej logice:

```
dla g = 67..126:
    jeśli can_produce[unit+0x195+g] == 0:  status[g] = 0xC
    elif 0x42DB20(unit,g):                   status[g] = 0xD
    else:                                    status[g] = 0x42DA65(unit,g) ? 0xE : 0xC
```

Bramki **nie** mają wewnętrznego limitu numeru dobra (sprawdzone 29.11,
`.ai/tmp/ctx_gates.py`):

* `0x42DA65`: `can_produce[good]` @ `unit+0x195+good` (127 B ✓) + `0x42DB20`
  + flaga zawodu `pJobs[job*0x88+0x83/0x84]` + `0x4316F3(budynek, good, …)`
  (S1/P-B: `revmap`/`prodmap` jako mapy bajtowe 127 ✓).
* `0x42DB20`: `can_produce[good]` + skan listy dóbr bloku zawodu
  (`prodmap+0xD8`, licznik `prodmap+4`) — **sterowane danymi**, nie numerem dobra ✓.

### 5.2 Stan wdrożenia (02.12.2026)

* generator `.ai/scripts/gen_phase2_s3b.py`: 100 rekordów tabeli (32 miejsca +
  68 chunków cave), cave **543 B** `0x4F241C..0x4F263A`; `--verify` → OK;
  `.ai/scripts/test_phase2_s3b_layout.py` → OK.
* **kontrola granicy instrukcji** (`check_site_boundaries`, dodana 02.12):
  miejsce patchu musi kończyć się dokładnie na granicy instrukcji w surowym EXE;
  wyjątek tylko dla 8 wejść funkcji z `jmp` (cały ogon wanilii jest wtedy martwy).
  Powód: `0x44B356`/`0x44B3D3` mają **8 B**, nie 9 — 9 B zostawiało osierocony
  bajt `0x0B`, dekodowany jako śmieciowa instrukcja.
* relacja `call` w miejscach liczona od **adresu instrukcji** (`call_rel_at()`),
  nie od początku miejsca — wcześniej cele były przesunięte o 3–5 B.
* `patches_ext.h`: **889 wpisów**; usunięty wpis `0x0002C93E`; `0x004B52F` =
  `0x7F`; `0x000C6BF7` i `0x000AC6E9` bez zmian (S3-B2).
* `EtapC.dll` **112 128 B**, SHA256 `693553106012D01CC2EB5917C93FE87B0568303ECA19F450EB0F42924040E56D`;
  backup `G:\Games\CnMod-backups\EtapC-20261202-174501-pre-s3b.dll`.
* dane testowe 67 nałożone (`*.bak_test67_20261202-174859`), `ini_normalize.py`
  dry-run: 0 zmienionych.
* **test w grze: do wykonania** (§8).

---

## 6. Granice `0x43` → `0x7F` (34 wpisy w `patches_ext.h`)

Nie robimy ślepego „wszystkie 0x43 → 0x7F". Podział:

| kategoria | miejsca | decyzja |
|---|---|---|
| klastr `stan[]` | `0x44B279` (pętla statusów), `0x42C93E` (skan), `0x44B52F` (zawijanie kursora) | `0x44B52F` → `0x7F`; pozostałe dwa załatwia cave (§5) |
| **liczniki slotów ładunku** | `0x46D07C`, `0x46D176` | **nie ruszać** — to liczniki, nie numery dóbr (`HANDOFF-2026-11-26-PLANISTA-BUDYNEK.md` §5.4) |
| panel produkcji / okno człowieka | `0x4C6BF7`, `0x4AC6E9` | `0x7F` — potrzebne, żeby wiersz dobra 67 pojawił się w „Praca" |
| ikony / loader / magazyn / kategorie / carrier | `0x47E7D0`, `0x48A254`, `0x497D63`, `0x45CBF8`, `0x467608` | **triage pojedynczo** — dla każdego: jaka tablica jest indeksowana i czy ma 127 wpisów |
| pozostałe 24× „węgiel 66" | `0x414955`, `0x41575F`, `0x41578E`, `0x41DF81`, `0x428FB1`, `0x429134`, `0x4311B0`, `0x437040`, `0x43F7FF`, `0x456A4C`, `0x456AEA`, `0x456E59`, `0x456E95`, `0x457109`, `0x467BFC`, `0x46E59C`, `0x470CB3`, `0x4A99D1`, `0x4BD6C4` (+ duplikaty `0x497D63`, `0x46D07C`, `0x46D176`) | **triage pojedynczo** |

**Nietknięte (zgodnie z AGENTS.md i ustaleniami):**

* `0x0005FD04` — guard liczby kandydatów w planiście (`0x42`) — **nietknięty**;
* `jobDefaultGood 56 66` — **nietknięte**;
* strażnik `hook_gate_431f37` — **nietknięty**;
* `0x7F` używane **wyłącznie** jako górna granica (`good < 0x7F`), nigdy jako
  indeks dobra (wzór już zastosowany w P-B: 7 × `cmp good,0x43 → 0x7F`).

### 6.1 Otwarte punkty triage (do rozstrzygnięcia przy wdrożeniu)

* `0x42C909` — `selgood ∈ [0x3B,0x3F]` (59..63): czy to bramka „jednostka
  specjalna"? Dla dobra 67 zwraca fałsz — trzeba sprawdzić, czy blokuje
  produkcję dobra 67.
* `0x4311AE` (`cmp ebx,0x43`) czyta lokalną tablicę 67 dword — poza S3-B,
  ale blokuje pełne 0..126.
* `0x412B98` / `0x467939` (S4) — poza S3-B.

---

## 7. Dane testowe (test N) — poza commitem

Przepis z 26.11 (`HANDOFF-2026-11-26-PLANISTA-BUDYNEK.md` §4), do potwierdzenia
przy wdrożeniu:

* `CN.PLMOD\types\houses.ini`
  * smolarnia (l. 934–943): `logicproduction 67` + `logicstock 67 15 0`
  * Kwatera Główna (l. 58): `logicstock 67 150 1`
* `CN.PLMOD\tribetypes12\tribetypes.ini` — 5 bloków:
  `allowgood 67`, `jobEnablesGood 56 67`, `toProduceGoodNeedHouse 67 57`

Warunki: kopie `*.bak_testN_<stamp>` obok plików, cp1250, CRLF, bez BOM,
0 × U+FFFD, `python .ai\scripts\ini_normalize.py` → dry-run **0 zmienionych**.
Po teście dane testowe przywrócić.

---

## 8. Test w grze i kryteria

### 8.1 Test R — regresja (najpierw, obowiązkowy)

Łańcuch jak 23.11: `[fc5a] htype=1 good=66` → `[act5] ad0=66` →
`[stockWrite] htype=57 good=66 −1` → `[frames] ad4=66` →
`[stockWrite] htype=1 good=66 +1`; zero `crash.txt`; zapis + wczytanie OK.

### 8.2 Test N — dobro 67

Oczekiwany łańcuch: `[fc5a] htype=1 good=67` → `[act5] ad0=67` →
`[stockWrite] htype=57 good=67 −1` → `[frames] ad4=67` →
`[stockWrite] htype=1 good=67 +1`; zapis/wczytanie bez crashu;
`crash.txt` = 0 B.

**Wiersz „Praca" dla dobra 67 nie jest kryterium S3-B1** — wymaga S3-B2
(UI: granice `0x4C6BF7`/`0x4AC6E9` + dane `ls_goods.bmd`, `goodgraphics.cif`,
tabela `0x568740`). W S3-B1 panel „Praca" ma wyglądać **tak samo jak przed
zmianą** (dobra 1..66).

### 8.3 Kryteria obalenia (każdej zmiany osobno)

| zmiana | kryterium obalenia |
|---|---|
| dispatcher / bajtowość `stan[]` | skan `.text` po patchach: **0** pozostałych dwordowych odwołań do `+0x21C` w klastrze jednostki → wariant odrzucony (pominięte miejsce) |
| ogon w bajtach 1..3 | zapis gry pokazuje bajt ≠ 0 pod `unit+0x21D+4·(g−67)` dla aktywnego dobra 67 → ogon nie jest persystowany → wariant odrzucony |
| pętla ogona 67..126 | status dobra 67 ≠ wartości z wanilii dla tego samego dobra w lustrzanym zapisie (0xC/0xD/0xE) → logika pętli wadliwa |
| `0x44B52F 0x43→0x7F` | kursor `unit+0x218` przekracza 66 i nie wraca / zawiesza skan → bound wadliwy |
| `0x4C6BF7`, `0x4AC6E9 0x43→0x7F` | brak wiersza dobra 67 w „Praca" mimo poprawnego statusu → bound nie tamuje; a jeśli wiersz jest, ale UI się sypie → cofnąć ten wpis |
| każdy wpis triage z §6 | crash / dziwne zachowanie → cofnąć **ten** wpis (nie cały S3-B) |
| dane testowe | brak zmian w `houses.ini`/`tribetypes.ini` w commicie |

### 8.4 Kryteria odbioru etapu

1. Test R zielony (węgiel 66 bez regresji).
2. Test N zielony (łańcuch dla dobra 67; bez wiersza w „Praca" — ten jest
   kryterium S3-B2).
3. `crash.txt` = 0 B; zapis i wczytanie OK; stary zapis (sprzed S3-B) wczytuje
   się bez crashu i bez zmian w zachowaniu dóbr 1..66.
4. Skan statyczny: 0 dwordowych odwołań do `stan[]` w klastrze jednostki.
5. Panel „Praca" dla dóbr 1..66 wygląda tak samo jak przed zmianą.

---

## 9. Ryzyka i wycofanie

| ryzyko | zabezpieczenie |
|---|---|
| pominięte dwordowe odwołanie do `stan[]` → cichy błąd statusów | skan statyczny po patchach (kryterium obalenia 1) + test R |
| zapis dword w kodzie, którego nie znamy | inwentarz 22 miejsc potwierdzony wyczerpującym skanem `0x210..0x340` (`md.skipdata = True`) |
| miejsce patchu kończy się w środku instrukcji (osierocony bajt) | `check_site_boundaries` w generatorze + kontrola 2b w `test_phase2_s3b_layout.py` (dokładna granica instrukcji, wyjątek tylko martwe ogony po `jmp`) |
| konflikt z cave S1 (`0x4F21D0/0x4F21E0`) | nowy kod od `0x4F21E9`; 3046 B wolne |
| rozjazd statusów dla dóbr 1..66 | waniliowa pętla zostaje nietknięta poza 3 zapisami (dword→bajt, wartości ≤ 0x0E) |
| ubytek w UI „Praca" | test R + porównanie wierszy |
| zapis gry | `unit` surowy blok → ogon persystowany; brak zmiany stride'u |

**Wycofanie:** `git revert` commita S3-B + przywrócenie backupu DLL
(`G:\Games\CnMod-backups\EtapC_<stamp>-pre-s3b.dll`). Gra musi być zamknięta
przed podmianą DLL (najpierw zapis gry).

---

## 10. Co było próbowane wcześniej (do informacji użytkownika)

| zmiana | status |
|---|---|
| `0x43 → 0x7F` w 7 akcesorach ilości budynku (P-B, 26.11) | **wdrożone, działa** |
| `0x0005FD14` (`0x35A0 → 0x6720`, planista, 23.11) | **wdrożone, działa** |
| `0x000C634E` (`0x38 → 0x7F`) | **cofnięte 27.11** — zapis poza bufor stosu |
| `0x4C6BF7 0x43 → 0x7F` | **nigdy nie próbowane** (istnieje tylko `0x42 → 0x43`) |
| `0x0004B279 0x43 → 0x7F` (pętla statusów) | **nigdy nie próbowane** — w tym planie załatwia go cave |
| ogon `+0xB8C` (wariant B z 28.11) | **obalony 29.11** (§1.1) |
| ogon `+0x328..+0x367` | **obalony 29.11** (§1.2) |
| ogon `+0x03C..+0x0D7` | **obalony 29.11** (§1.3) |
| wzrost stride `0xC58 → 0xF34` | **odrzucony 28.11** (zgodność zapisów) |

---

## 11. Decyzje użytkownika (rozstrzygnięte 29.11.2026)

1. **Wariant S3-B zatwierdzony** — ogon w zapasowych bajtach `stan[]`
   + dispatcher + konwersja 22 dostępów na bajtowe.
2. **Zakres:** S3-B1 = klastr `stan[]` + `0x44B52F`; panel
   `0x4C6BF7`/`0x4AC6E9` i reszta granic `0x43` → osobny **S3-B2**.
3. **Dane testowe 67 dozwolone** na czas testu N; po teście przywrócić z backupów
   (`*.bak_test67_20261202-174859`) i sprawdzić `ini_normalize.py` (dry-run: 0).

Pozostaje wyłącznie **wykonanie testu N w grze** (§8.2) — na życzenie użytkownika,
przy zamkniętej grze i po zapisaniu stanu.
