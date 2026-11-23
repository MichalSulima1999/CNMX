# RE 2026-11-16 — dlaczego węgiel (good 66) z ziemi nie trafia do zlecenia transportu

Status: **ustalone z disasm** (analiza statyczna `CN.PLMOD.exe`). Bez zmian w kodzie i danych.
Powiązane: [`PLAN-RE-TRANSPORT-WEGLA-2026-11-16.md`](PLAN-RE-TRANSPORT-WEGLA-2026-11-16.md),
[`HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md`](HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md).

---

## 1. Wynik P0 (eksperyment kontrolny, gra)

Tragarz (job 24) **podnosi z ziemi dobra waniliowe** — żywność, drewno — i wynosi chleb
z piekarni, także gdy budynek nie był przepełniony. Czyli:

- mechanizm „weź z ziemi i zanieś" u tragarza **działa**,
- nie działa **wyłącznie dla dobra 66**.

To obala H6 („tragarz w ogóle nie zbiera z ziemi") i H1 („brak atomika 11 u tragarza")
jako samodzielne wyjaśnienie. Zostaje wina po stronie **dobra 66 / jego miejsca w tablicach**.

## 2. Gdzie silnik decyduje o „weź z ziemi"

`FUN_0045FA5C` (planer transportu kontenera) robi trzy rzeczy:

1. Buduje listę dóbr-kandydatów: dla `good = 0..N` sprawdza
   `FUN_0044B9AB(container, good)` (jest slot) i
   `FUN_0044B8BC(container, good) > FUN_0044B746(container, good)` (rezerwacja > plan).
   Kandydat zapisywany jest **jako numer dobra** `edi`:

   ```
   45facc: mov [ebp+eax*4-0x2a0],edi    ; goods[count] = numer dobra
   45fad8: mov eax,[ecx+0x511420+0x20]  ; good[edi].landscapetype
   45fae2: mov [ebp+ecx*4-0x198],eax    ; lts[count]   = landscapetype
   ```

2. Skan otoczenia (promień 0x28) przez `0x4493D5` z callbackiem `0x45F352`
   — dopasowuje **typy krajobrazu** (`lea edx,[esi+0x10c]`).

3. Zapytanie o **stos na ziemi** przez `0x41BBB0` → `FUN_0041BE28`
   (drugi wariant: `0x41BB96` → `FUN_0041BF85`), z listą kandydatów:

   ```
   41be33: imul esi,esi,0x184           ; rekord stosu
   41be39: add  esi,[0x512750]
   41be47: mov eax,[ecx]                ; liczba dobr w liscie
   41be50: mov ebx,[ecx]                ; numer dobra
   41be52: cmp DWORD PTR [esi+ebx*4+0x7c],0
   41be57: jne  0x41bf71                ; census[good] != 0  -> znaleziony
   ```

## 3. Twarda przyczyna: spis dóbr na ziemi ma dokładnie 66 wpisów

Rekord stosu (`0x512750`, pula `malloc(0x25E40)` = **400 rekordów po 0x184** bajtów,
inicjalizacja w `0x4267B9..0x4267DB`):

| offset | rozmiar | rola |
|---|---|---|
| `+0x00` | 1 | flaga „rekord zainicjalizowany" |
| `+0x14` | 8 | pozycja |
| `+0x3C` / `+0x78` | `+` | lista i liczba dzieci |
| **`+0x7C`** | **`0x108` = 66 × dword** | **spis dóbr (index = numer dobra)** |

Dowody rozmiaru:

- `447232: memset(rec, 0, 0x184)` — cały rekord ma 0x184 bajtów,
- `4473B9: push 0x108` → `memset(&rec[0x7c], 0, 0x108)` — spis ma 66 dwordów,
- `0x7C + 0x108 = 0x184` — **spis zajmuje rekord do samego końca, bez zapasu**,
- zapis: `41b2be: add [ecx+eax*4+0x7c],edx` oraz `44742f: add [eax],ecx`,
- odczyt: `41be52`, `41bef1`, `41bf9f`.

**Dla dobra 66:** `rec + 0x7C + 66*4 = rec + 0x184` = **pierwszy bajt następnego rekordu**,
czyli jego flaga „zainicjalizowany".

Skutki (oba naraz):

1. **Odczyt** `census[66]` zwraca flagę następnego rekordu (zwykle 0) → planer uważa,
   że w tym stosie/okolicy **nie ma węgla** → nie tworzy zlecenia „weź z ziemi".
2. **Zapis** `census[66] += ilość` **ustawia flagę następnego rekordu** na liczbę sztuk
   węgla → możliwe „widmo" rekordu o pozycji (0,0) i ciche psucie puli.

Dobra waniliowe mają numery 1..55 (drewno = 5, żywność = 16), więc mieszczą się w spisie
bez problemu. To dokładnie odpowiada obserwacji z P0.

## 4. Druga, niezależna brama: tablica „typ krajobrazu → dobro"

`FUN_00412B62` (hook `init_landscape_table`) buduje `0x510C60[typy krajobrazu] = numer dobra`:

```
412b63: push 0x2c0                     ; 704 B = 176 wpisow (typy krajobrazu 0..175)
412b6c: push 0x510c60                  ; memset
412b86: add  eax,0x20                  ; +0x20 = good[].landscapetype
412b8b: mov  [edx*4+0x510c60],ecx      ; table[lt] = numer dobra
412b98: cmp  ecx,0x37
412b9b: jle  0x412b89                  ; <-- tylko dobra 0..55 !
```

Silnik **sam z siebie nie rejestruje** typu krajobrazu 88 (należy do dobra 66 — poza pętlą).
Wpisu `table[88] = 66` dokłada dopiero nasz hook `0x412b62` (`[lgm] table[88] = 66`).
Bez tego hooka węgiel jest niewidoczny już na etapie skanu otoczenia; z hookiem — wpada
w błąd z punktu 3.

## 5. Skąd „66" i dlaczego tablica dóbr kończy się na 65

- Żywa tabela dóbr w pamięci (`0x511420`) ma wpisy **1..65** z `Data/logic/goodtypes.cif`
  (1 water, 2 mud, 3 stone, 4 wheat, **5 wood**, … **16 food_simple**, 65 anything).
  Potwierdzenie z logu: tragarz niesie `ad4=5` (drewno) ×255144 i `ad4=16` (żywność) ×134376
  — dokładnie dobra, które według użytkownika podnosi.
- `Data/logic/goodtypes.ini` ma **inną numerację** (1 mud, 4 wood, 16 tools) i jest to
  plik źródłowy CnMod, którego rekord `type 66` = **„tar"** (`landscapetype 88`,
  `landscapeToHarvest 18`, `landscapeToPickup 88`, `landscapeToStore 88`,
  `isProducedOnMapFlag 0`) — czyli zapasowy rekord, którym obsadziliśmy węgiel.
- Wniosek: nasz węgiel to **67. dobro w świecie zbudowanym na 66 slotach** — nie „jedno
  pole za daleko" przypadkiem, tylko systematycznie poza wszelkimi tablicami `[66]`.

## 6. Czego to NIE tłumaczy (i dlaczego reszta działa)

| ścieżka | używa spisu dóbr? | stan |
|---|---|---|
| transport budynek → HQ (`[stockWrite] htype=1 amount=1` ×24) | nie, kontener + `FUN_0044B9AB(slot)` | działa (dzięki hookowi slotu) |
| animacja niesienia (`[frames] job=24 ad4=66` ×22618) | nie | działa |
| podniesienie z ziemi (spis dóbr + rekord stosu) | **tak** | **nie działa** |
| wstawienie do budynku (`[gate 4316F3] ... -> 1` ×28333) | nie | działa |

## 7. Opcje naprawy

**WYBRANO I WDROŻONO 2026-11-17: opcja A** — szczegóły, pełna tabela 75 wpisów i weryfikacja:
[`PROPOZYCJA-2026-11-17-STRIDE-0x188.md`](PROPOZYCJA-2026-11-17-STRIDE-0x188.md).
Poniżej pierwotny opis opcji dla historii.

### A. Rozszerzyć rekord stosu `0x184 → 0x188` (spis 66 → 67 dwordów)
„Właściwe" zdjęcie limitu, zgodne z filozofią CNMX. Skala po dokładnym przeliczeniu z disasm:
**75 miejsc** (nie ~62) — 66 × `imul r,r,0x184`, 3 × `add r,0x184`, `mov ebp,0x184`,
`push 0x184`, **2 × `imul r,r,0x61`** (stride w dwordach, 97 → 98) + pula `0x25E40 → 0x26480`
+ `memset` spisu `0x108 → 0x10C`.
Pula rośnie o 0x1A0 B (400 × 4 B), liczba rekordów zostaje 400 — bez zmiany `0x190`.
Ryzyko: pominięte miejsce = dostęp do złego rekordu. Wysokie, ale weryfikowalne
(75/75 wpisów sprawdzonych względem `CN.PLMOD.exe`).

### B. Dane: węgiel nie może lądować na ziemi
Skoro transport budynek → HQ działa, wystarczy nie dopuszczać do przepełnienia
(smolarnia `logicstock 66 15 0` + HQ `logicstock 66 150 1`). Zero zmian w silniku,
ale nie rozwiązuje „podnieś węgiel, który już leży".

### C. Hook diagnostyczny (potwierdzenie przed naprawą)
Read-only hook na `FUN_0041BE28` / `FUN_0041BF85`: logować listę żądanych dóbr oraz
`census[65]`, `census[66]` (czyli flagę następnego rekordu) dla stosu przy węglu.
Jeden przebieg gry pokaże wprost: planer pyta o 66 i dostaje 0.

**Rekomendacja:** C (potwierdzenie) → potem A albo B, zależnie od tego, czy celem jest
„podnoszenie z ziemi" (A), czy tylko „węgiel dociera do HQ" (B).

## 8. Uwaga bezpieczeństwa

Hook `0x412b62` wpisuje `table[88] = 66`, więc **każda sterta węgla na mapie** powodowała
zapis poza spisem dóbr (flaga następnego rekordu). **Od 2026-11-17 to nie występuje** —
rekord rozszerzony do `0x188`, spis ma 67 dwordów (opcja A, patrz
[`PROPOZYCJA-2026-11-17-STRIDE-0x188.md`](PROPOZYCJA-2026-11-17-STRIDE-0x188.md)).
Gdyby A została wycofana, trzeba wrócić do wyłączenia wpisu `table[88] = 66`.
