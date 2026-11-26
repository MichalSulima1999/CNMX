# Plan etapu P-B (26.11.2026) — pętla planisty `0x45FC5A` + akcesory budynku

**Status: PROJEKT DO ZATWIERDZENIA.** Zero zmian w kodzie i danych w tej sesji.
Dokument opisuje *co* zmienić, *dlaczego* i *czym obalić* — zanim powstaną patche.

Powiązane: `LIMIT-DOBR.md` (§3, §3a), `PHASE2-REV2-PLAN.md` (S1–S5),
`HANDOFF-2026-11-24-PHASE2-S1-REVMAP-BAJTOWA.md`, `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md`.

---

## 0. Wniosek w jednym akapicie

Wcześniejszy szkic (z 25.11) zakładał przebudowę planisty: powiększenie tablic
kandydatów `A`/`B` z 66 do 127 dwordów i przesunięcie bazy ramki `0x2A0` → `0x488`
(12+ patchy). **Ten szkic jest obalony przez nowy odczyt kodu** — patrz §1.
Wystarczą **dwie zmiany, łącznie 8 wpisów w `patches_ext.h`**:

1. **7 strażników `0x43` → `0x7F`** w akcesorach ilości dobra w budynku
   (`0x4319xx`, `0x431Axx`, `0x431Cxx`, `0x431Fxx`) — bez tego dobro 67+ jest
   dla budynku „niewidzialne" (zwraca 0).
2. **jedna granica pętli**: `0x0005FD14` `0x35A0` → `0x6720` (dobra 1..66 → 1..126).

Guard `0x0005FD04` (`0x42` = 66 kandydatów) **zostaje nietknięty** — nie ma potrzeby
zdejmować zakazu z tego adresu. Tablice `A`/`B` (po 66 dwordów) **zostają**.
`0x45F87E` (drugi wariant planisty) **nie wymaga żadnej zmiany**.

---

## 1. Co obala poprzedni szkic (i dlaczego to ważne)

Poprzedni szkic opierał się na założeniu: „A i B to listy dóbr, więc przy 127 dobrach
trzeba 127 wpisów". To założenie jest **fałszywe** dla obu funkcji planisty:

| funkcja | co iteruje | górna granica liczby trafień |
|---|---|---|
| `0x45FC5A` (gałąź `[bld+0x2C]==3`) | **numery dóbr** 1..66 po tabeli `0x511420` | ≤ 66, bo oba predykaty wymagają slotu z `revmap` |
| `0x45F87E` (gałąź `[bld+0x2C]!=3`) | **wpisy magazynu budynku** (`bld+0x38`, krok `0x14`) | = liczba wpisów magazynu ≤ 66 |

Czyli `A`/`B` przechowują **kandydatów do transportu**, a nie „stan per dobro".
Liczba kandydatów jest ograniczona pojemnością magazynu (66 slotów), nie liczbą dóbr.

---

## 2. Dowody

### 2.1 `0x45F87E` — drugi wariant planisty nie wymaga zmian

```
0045F8B1  3939              cmp  dword ptr [ecx], edi        ; ecx = bld+0x38 (wpisy magazynu)
0045F8B6  7e5b              jle  0x45f913
0045F8B8  8d510c            lea  edx, [ecx + 0xc]
0045F8BC  8b4204            mov  eax, [edx + 4]
0045F8BF  0302              add  eax, [edx]
0045F8C1  3942fc            cmp  [edx - 4], eax
0045F8C4  763f              jbe  0x45f905
0045F8C6  8b42f8            mov  eax, [edx - 8]        ; <-- numer dobra z wpisu magazynu
0045F8D5  8984bd64fdffff    mov  [ebp + edi*4 - 0x29c], eax   ; A[count]
0045F8F6  89bc056cfeffff    mov  [ebp + eax - 0x194], edi      ; B[count]
0045F905  ff45fc            inc  dword ptr [ebp - 4]
0045F90E  3b01              cmp  eax, dword ptr [ecx]          ; koniec = liczba wpisów
0045F910  7caa              jl   0x45f8bc
```

Pętla chodzi po **wpisach magazynu**, nie po numerach dóbr. Numer dobra jest
*odczytywany* z wpisu (`[edx-8]`) i może już dziś wynosić 67+ (S1 zapisuje `revmap`
jako bajt 0..126). **Brak granicy dobra w tej funkcji = brak roboty.** Jedyne
ograniczenie to liczba wpisów magazynu (`[ecx]`), która pozostaje ≤ 66.

### 2.2 `0x45FC5A` — potrzebna tylko granica zakresu

```
0045FCAA  c745fcd0000000    mov  dword ptr [ebp - 4], 0xd0     ; offset = dobro 1
0045FCB8  e8361afdff        call 0x4316f3                      ; can_request(bld, good, 0)
0045FCC6  e8d21afdff        call 0x43179d                      ; can_supply(bld, good)
0045FCD8  898c8564fdffff    mov  [ebp + eax*4 - 0x29c], ecx    ; A[count] = good
0045FCF1  89848d6cfeffff    mov  [ebp + ecx*4 - 0x194], eax    ; B[count] = tag
0045FCF8  ff8560fdffff      inc  dword ptr [ebp - 0x2a0]       ; count++
0045FCFE  83bd60fdffff42    cmp  dword ptr [ebp - 0x2a0], 0x42  ; <-- guard 0x0005FD04
0045FD05  7413              je   0x45fd1a
0045FD11  817dfca0350000    cmp  dword ptr [ebp - 4], 0x35a0   ; <-- granica: dobro 66
0045FD18  7e97              jle  0x45fcb1
```

Zmiana **tylko** w `0x45FD14`: `0x35A0` (66·0xD0) → `0x6720` (126·0xD0).
Przy `jle` ostatnie iterowane dobro to **126**, a `0x6720 + 0xD0 = 0x6730` =
dokładnie rozmiar tabeli `0x511420` (127 × `0xD0`, alokacja `mov esi,0x6730` @ `0x41595E`).
Dobro 127 (`0x7F`) pozostaje poza zakresem — zgodnie z zakazem.

### 2.3 Oba predykaty są ograniczone slotem z `revmap` → count ≤ 66

```
004316F3  ...  call 0x431f37        ; revmap[good] -> slot
00431772  83f8ff  cmp eax, -1
00431775  7422    je  0x431799      ; slot == -1  =>  return 0
0043177A  7510    jne 0x43178c      ; slot istnieje => return 1
```

```
0043179D  ...  call 0x431f37        ; revmap[good] -> slot
0043183E  741c    je  0x43185c      ; slot == -1  =>  return 0
00431868  39849f18010000  cmp [edi + ebx*4 + 0x118], eax   ; stan[slot] vs pojemnosc
```

Skoro budynek ma **66 slotów**, a każdy slot odpowiada jednemu dobru, to liczba dóbr
spełniających oba predykaty wynosi **co najwyżej 66**. Dlatego:

- `A` i `B` (66 dwordów) **wystarczają** — także po rozszerzeniu zakresu na 1..126;
- guard `0x42` **musi zostać** — jest zabezpieczeniem przed nadpisaniem `A[66]`/`B[66]`
  (dokładnie ten błąd z 10.11). Zostawiamy go świadomie, więc **zakaz z `0x0005FD04`
  nie jest naruszany**.

**Wyjątek (znany, akceptowany):** domy typu 2 mają dodatkowe traktowanie dóbr
15/28/29 (`+0x780`, `+0x788`, `+0x790`), niezależne od `revmap`. To może dać do 69
trafień, ale guard `0x42` i tak utnie na 66 — zachowanie **identyczne jak dziś**,
nie pogarsza się.

### 2.4 Akcesory ilości dobra w budynku — 7 strażników `0x43`

Te funkcje przyjmują **numer dobra**, robią `cmp good, 0x43; jge -> return 0`,
a dopiero potem wołają `0x431F37` (slot). Czyli dla dóbr 67+ **zawsze zwracają 0**,
mimo że tablice są slotowe i S1 je obsługuje. Podniesienie granicy na `0x7F`
(0..126) jest bezpieczne: dla dobra bez slotu `0x431F37` zwraca `-1`, a funkcja
zwraca 0 — bez zmiany zachowania dla dóbr 0..66.

| VA instrukcji | imm (RVA) | funkcja / rola | wpis w `patches_ext.h` (dziś) |
|---|---|---|---|
| `0x43194C` | `0x3194E` | `FUN_00431944` — ilość dobra w budynku (int) | `0x0003194E` = `0x43` |
| `0x4319DF` | `0x319E1` | `FUN_004319D7` — wariant (int) | `0x00319E1` = `0x43` |
| `0x431A90` | `0x31A92` | `FUN_00431A83` — wariant (float) | `0x00031A92` = `0x43` |
| `0x431C80` | `0x31C84` | akcesor ilości (slot -> `+0x118`) | `0x00031C84` = `0x43` |
| `0x431F80` | `0x31F84` | odczyt `+0x430` (licznik/timer slotu) | `0x00031F84` = `0x43` |
| `0x431FA7` | `0x31FAB` | odczyt `+0x538` (ostatnia znana ilość) | `0x00031FAB` = `0x43` |
| `0x431FCE` | `0x31FD2` | zapis `+0x538` | `0x00031FD2` = `0x43` |

Wszystkie 7 wpisów **już istnieje** — to patche z etapu „WĘGIEL 66" (`0x42` → `0x43`).
Ten etap zmienia w nich **jeden bajt**: `0x43` → `0x7F`. Nic nowego nie dokładamy
w tych miejscach, więc nie ma ryzyka podwójnego nałożenia.

---

## 3. Zakres zmian — 8 wpisów (wszystkie modyfikują istniejące wpisy)

| # | RVA | VA | instrukcja | stare | nowe | uzasadnienie |
|---|---|---|---|---|---|---|
| 1 | `0x03194E` | `0x43194E` | `cmp ecx,0x43` | `43` | `7F` | ilość dobra 0..126 |
| 2 | `0x0319E1` | `0x4319E1` | `cmp ecx,0x43` | `43` | `7F` | jw. |
| 3 | `0x031A92` | `0x431A92` | `cmp ecx,0x43` | `43` | `7F` | jw. |
| 4 | `0x031C84` | `0x431C84` | `cmp [esp+4],0x43` | `43` | `7F` | jw. |
| 5 | `0x031F84` | `0x431F84` | `cmp [esp+4],0x43` | `43` | `7F` | jw. |
| 6 | `0x031FAB` | `0x431FAB` | `cmp [esp+4],0x43` | `43` | `7F` | jw. |
| 7 | `0x031FD2` | `0x431FD2` | `cmp [esp+4],0x43` | `43` | `7F` | jw. |
| 8 | `0x05FD14` | `0x45FD14` | `cmp [ebp-4],0x35a0` | `A0 35 00 00` | `20 67 00 00` | pętla dóbr 1..66 → 1..126 |

Wszystkie zmiany są **tej samej długości** co oryginał (1 B i 4 B) — żadnych
przesunięć kodu, żadnych code cave, zero zmian w danych gry.

---

## 4. Czego świadomie NIE zmieniamy

| miejsce | dlaczego zostaje |
|---|---|
| `0x0005FD04` (guard `0x42`) | zabezpiecza `A[66]`/`B[66]`; przy 66 slotach nigdy nie ucina realnego kandydata. **Zakaz z AGENTS.md pozostaje w mocy.** |
| `A`/`B` i ramka `0x2A0` | 66 wpisów wystarcza (dowód §2.3); brak przebudowy ramki = brak ryzyka dla stosu. |
| `0x45F87E` | iteruje wpisy magazynu, nie numery dóbr (§2.1). |
| `0x46D079`, `0x46D173` (`0x43`) | to liczniki **slotów ładunku** (pętle po `0x44b9ab`/`0x44b746`), nie granice numeru dobra. |
| `0x45FAF7` (`0x3670`) | planista **pojazdów** (`0x45FA5C`) — należy do S2/S3, nie do warstwy budynku. |
| `0x4758C6` (`0x2CB0`) | osobny planista AI/handlu (iteruje 1..55); nie jest na ścieżce transportu (węgiel 66 działa bez niego). |
| `0x412B98` (`0x37`) | tabela `0x510C60[tag] -> indeks dobra`, wypełniana tylko dla 0..55. **Uwaga na przyszłość (S4):** rozszerzenie tej pętli bez powiększenia lokalnej tablicy 67 dword w `0x4310xx` (`0x452C34` zeruje `0x10C` B) da przepełnienie stosu. |
| `0x4311AE` (`cmp ebx,0x43`) | pętla po **lokalnej tablicy 67 dword** (`[ebp-0x10c]`) w konstruktorze budynku. Rozszerzenie wymaga analizy ramki — poza tym etapem. |
| `unit+0x195` `can_produce` (66 B) i `unit+0x21C` `stan[]` | to warstwa `unit` = etap S3, nie budynek/planista. |

---

## 5. Kryteria odbioru i obalenia

**Test R (regresja, obowiązkowy):** istniejąca gra z węglem 66 — chata smolarza
produkuje, tragarz z HQ wynosi. Log musi pokazać ten sam łańcuch co 23.11:
`[fc5a] htype=1 good=66` → `[act5] ad0=66` → `[stockWrite] htype=57 good=66 -1` →
`[frames] ad4=66` → `[stockWrite] htype=1 good=66 +1`.

**Test N (nowe dobro 67):** dane testowe (poza commitem):
`goodtypes.ini` wpis `type 67`, `logicstock 67` w HQ, `logicproduction 67` w chatce.
Oczekiwane: pełny łańcuch z `good=67`, bez crashu, zapis/wczytanie OK.
Po teście dane usunąć.

**Kryterium obalenia zmiany #8:** jeśli po patchu dobro 67 nie pojawia się w pętli
(`[fc5a]` brak), a ręczne sprawdzenie `0x511420 + 67*0xD0` pokazuje poprawny rekord —
winna jest inna granica (szukać `cmp ...,0x42` w `0x45FCxx`), nie ta zmiana.

**Kryterium obalenia zmian #1–#7:** jeśli dobro 67+ ma niezerowy stan w magazynie,
a akcesor nadal zwraca 0 — sprawdzić, czy `0x431F37` zwraca slot (log `hook_gate_431f37`).
Jeśli zwraca `-1`, problem jest w danych `logicstock`/`revmap`, nie w strażniku.

**Rollback:** `git revert` commita z patchami + przebudowa `EtapC.dll`; dane gry
nietknięte (zero zmian w `Data/`).

---

## 6. Ryzyka i otwarte punkty

1. **Domy typu 2 + guard 66** — patrz §2.3; zachowanie bez zmian względem dziś.
2. **`0x4311AE`** — po dopuszczeniu dóbr 67+ do magazynu budynku pętla czyszcząca
   (0..66) nie obejmie nowych dóbr. Do audytu przed S4; nie blokuje transportu.
3. **Tabela `0x510C60`** — tylko dobra 0..55; UI kosztów budowy nie pokaże 67+
   (S4, z zastrzeżeniem z §4).
4. **`unit+0x195`** — `can_produce` ma 66 bajtów; jeśli kiedyś jednostka ma
   produkować dobro 67+, to S3.
5. **Test S1 w grze** nadal niezrobiony — ten etap go nie zastępuje, tylko dokłada.

---

## 7. Kolejność wdrożenia (po zatwierdzeniu)

1. Skrypt `.ai/scripts/gen_phase2_pb.py` — generuje/modyfikuje 8 wpisów, `--verify`
   nakłada tabelę i sprawdza, że w `.text` są dokładnie oczekiwane bajty (8/8).
2. `etapc\build.bat` (gra zamknięta), SHA256 DLL do handoffu.
3. Test R + test N w grze.
4. Aktualizacja `LIMIT-DOBR.md`, `PHASE2-REV2-PLAN.md`, `INDEX.md`,
   `HANDOFF-2026-11-26-PLANISTA-BUDYNEK.md`.
5. Commit po polsku („Phase 2 / P-B: planista dóbr 1..126 + akcesory budynku 0x7F").
