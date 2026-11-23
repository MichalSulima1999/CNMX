# RE-HQ-TRANSPORT (wersja 2, 2026-11-14) — dlaczego tragarz (job 24) nie nosi węgla (good 66)

> Wersja 1 tego dokumentu (2026-11-12) wskazywała na `unit+0xB44` i brak przypisanego
> budynku źródłowego. **To był błędny trop** — `unit+0xB44` należy do ścieżki handlarza
> (job 25), nie do tragarza. Poniżej pełny, zweryfikowany disasmem łańcuch.

## 1. Ścieżka tragarza (job 24)

| Krok | Adres | Co robi |
|---|---|---|
| dispatcher | `0x46BAD7` | job 24 → case 12 → `0x46CAAD` |
| AI tragarza | `0x46CAAD` | `idx = [unit+0xB48]`; `kontener = [0x510BE0] + idx*0x54C`; sprawdza `[kontener+0x1E8]` ∈ {3,4} (statek) i `BYTE [kontener+0x1D0]` (dostęp do wody) |
| maszyna stanów | `unit+0xACC` | `0` → `0x46D0AC`, `2` → `0x46CD3E`, `4` → `0x46CBCB`, `5` → `0x46CB8C` |
| stan 0 (szukaj pracy) | `0x46D0AC` | `0x44B660` (czy pełny) → `0x45FA5C` (szukaj zapotrzebowania) → `0x45C4AC`; **fallback: pętla good 0..0x41** |
| stan 5, brak dobra | `0x46CFD2` | **pętla good 0..0x41**: `0x44B9AB`, `0x44B8BC` vs `0x44B746`, `0x44B7B5(good, -1, flag)` = pobierz 1 szt., `0x45C23E` = trasa |
| stan 4 (przy celu) | `0x46CBCB` | `0x44B7B5(good, +1, flag)` = dołóż do celu, `[unit+0xA7C]/[+0xA80]` = źródło/cel |
| stan 2 | `0x46CD54` | wybór celu i trasy (`0x42CCC4`, `0x42CFCE`, `0x40AE9A`, `0x4316F3`, `0x43179D`, `0x45C17B(6,0x17)`) |

Kontener (`[0x510BE0] + idx*0x54C`) to tablica **200 × 0x54C**, alokowana w
`0x40B640–0x40B699` (`push 0xC8`, `push 0x54C`, ctor `0x41A0C7`). Pole `+0x1E8` wybiera
rekord z `Data/logic/vehicletypes.ini`, więc **układ slotów magazynowych kontenera bierze
się z `vehicletypes.ini`, a nie z `houses.ini`**.

## 2. API kontenera (rodzina `0x44B9AB` … `0x44Cxxx`)

| Adres | Rola |
|---|---|
| `0x4374F0(self)` | `[0x511310] + [self+0x1E8]*0x1DC` = rekord vehicletype |
| `0x44B9BD(self, good)` | **`[vt+0x78+good*4]` = slot**; `-1` → specjalne 0x12..0x16 (`+0xB8`/`+0xBC`); **brak kontroli zakresu `good`** |
| `0x44B9AB` | `slot != -1` |
| `0x44B8BC(good)` | `BYTE [kontener+0x3BC+slot]` |
| `0x44B746(good)` | `BYTE [kontener+0x37A+slot]` |
| `0x44B660` / `0x44B67B` | „pełny": suma `+0x338` po slotach `0..count-1` vs `[vt+0x24]` (`stockslots`) |
| `0x44B772` / `0x44B79A` | to samo dla `+0x37A` |
| `0x44B83D` | suma `+0x3BC` |
| `0x44B865(good, qty)` | ustaw ilość z limitem `stockslots` |
| `0x44B7B5(good, delta, flag)` | `delta<0` → zabierz (wymaga `-delta <= 0x44B746`), `delta>0` → dołóż; potem kolejka zleceń `0x44B910` (21 wpisów × 12 B @ `+0xC8`: flaga/good/ilość) |
| `0x44BCF3` / `0x44BEAC` | bramka „czy kontener przyjmuje towar" (flaga `BYTE [+0x2EC]`) |

Trzy tablice ilości na kontenerze — **każda dokładnie 66 bajtów, indeksowana slotem**:

| Offset | Zakres | Znaczenie |
|---|---|---|
| `+0x338` | `0x338..0x379` | suma kontrolna pojemności |
| `+0x37A` | `0x37A..0x3BB` | stan (z rezerwacjami) |
| `+0x3BC` | `0x3BC..0x3FD` | stan „do zabrania" / pojazdu |

## 3. Rekord vehicletype (`0x511310`, stride `0x1DC`, 7 wpisów)

| Offset | Pole |
|---|---|
| `+0x20` | `logicsize` |
| `+0x24` | `stockslots` (pojemność) |
| `+0x28` | licznik `logicgood` |
| `+0x2C` | flagi `[good]` (bajt, zapisywane przez parser) |
| `+0x70` / `+0x74` | para intów (jeden z kluczy INI) |
| `+0x78` | **`revmap[66]`** = good → slot (`0x78..0x17F`) |
| `+0x180` | `passengerslots` (klucz `tlsp`) |

`revmap` jest zerowana na `-1` w `0x414F19` (`push 0x42` + `rep stosd`) — **dokładnie 66
wpisów, good 0..65**.

## 4. Defekt (root cause)

1. **`revmap` ma 66 wpisów, a parser `logicgood` przyjmuje tylko `1..0x37` (55).**
   `0x415149`: `cmp eax,0x37` / `jg` → odrzuca good 56..66.
   Zapis: `BYTE [eax+esi+0x2C]=1`, `[esi+eax*4+0x78]=[esi+0x28]`, `inc [esi+0x28]`.
2. Dlatego **good 66 nie ma slotu w żadnym rekordzie** — `0x44B9BD(66)` czyta
   `vt+0x180` (`passengerslots`) albo dane poza rekordem. Log z 11.11:
   `[gate 42DA65] job=24 good=66 -> 206679808 listCount=0 canprod[66]=1`.
3. **Trzy limity pętli** na ścieżce tragarza odcinają good 66:

| VA | Rozkaz | Limit |
|---|---|---|
| `0x46D173` (imm `0x46D176`) | `cmp [ebp-4],0x42` | skan nadwyżki (stan 0) |
| `0x46D079` (imm `0x46D07C`) | `cmp [ebp-4],0x42` | pobranie z kontenera (stan 5) |
| `0x45FAF7` (imm `0x45FAFA`) | `cmp [ebp-4],0x35A0` | zapotrzebowanie (`66 × 0xD0`) |

4. **Dane:** `Data/logic/vehicletypes.ini` — 5 typów (handcart, 2× oxcart, ship small,
   ship big) po **49 wpisów `logicgood`**, bez good 66; lista jest identyczna z
   `logicstock` HQ **bez** węgla. HQ (i smolarnia) nie mają pola `logicvehicletype`.

## 5. Dlaczego poprzednia poprawka (`jobEnablesGood 24 66`) nie mogła działać

`jobEnablesGood`/`jobDefaultGood` + patch parsera `0x14416` dotyczyły warstwy
**produkcji** (`can_produce`/`prodmap`). Transport czyta zupełnie inne tablice
(`vehicletypes.revmap`), więc dopisanie węglowi uprawnień produkcji dla tragarza
dawało efekt uboczny („tragarz może wytwarzać węgiel") bez naprawy transportu.

## 6. Warianty poprawki

### A. Hook `0x44B9BD` — **WDROŻONY 2026-11-14** (build `cnmod_hook.dll` 272 896 B, `EtapC.dll` 98 304 B)

```c
if (good >= 66) {
    vt = 0x4374F0(self);            // rekord vehicletypes
    n  = *(uint32_t*)(vt + 0x28);   // liczba logicgood
    if (n > 0 && n < 66) return n;  // wolny slot (tablice ilości mają 66 B)
    return -1;                      // rekord pusty (np. typ 0) -> bez zmian
}
return original(self, good);
```

- `slot = n` jest zawsze wolny (revmap wypełniana gęsto `0..n-1`), a `n < 66` mieści się
  w tablicach `+0x338/+0x37A/+0x3BC`.
- Gdy `n == 0` (rekord niezainicjalizowany) → `-1`, czyli zachowanie oryginału.
- Zero zmian w danych i w parserze; zero kolizji.

Do tego 2 patche EtapC (limity pętli): `0x46D176` `0x42→0x43`, `0x46D07C` `0x42→0x43`.

**Stan wdrożenia (2026-11-14):**

| Element | Gdzie | Stan |
|---|---|---|
| `hook_slot_44b9bd` (0x44B9BD) + log `[slot66]` | `cnmod_hook/src/main.cpp` | wdrożony |
| `{ 0x0006D176, 0, 1, {0x43} }` | `etapa_gen/patches_ext.h` | wdrożony |
| `{ 0x0006D07C, 0, 1, {0x43} }` | `etapa_gen/patches_ext.h` | wdrożony |
| 0x4374F0 | wołane bezpośrednio z detouru (`FnVtGetRaw`) | bez hooka |

Oczekiwany log po starcie: `[init] hook slot(44B9BD) @0x44B9BD OK` oraz — przy pracy tragarza
— `[slot66] container=... vt=... good=66 -> slot=49`.

### B. Dane: `logicgood 66` w `vehicletypes.ini` + patch parsera `0x41514B` (`0x37→0x42`)

Odrzucone jako ryzykowne:
- `vehicletypes.ini` **nie ma override z `CN.PLMOD`** (exe ma string
  `data\logic\vehicletypes.ini`, brak `cn.plmod\types\vehicletypes.ini`) → edycja pliku
  bazowego w `Data/logic`.
- `revmap[66]` = `vt+0x180` = **`passengerslots`** → wpis `logicgood 66` nadpisuje
  pojemność pasażerów; `0x44BD3F` iteruje `0..[vt+0x180]` po slotach `+0x1F0`, więc
  handcart dostałby 49 slotów pasażerskich.
- flaga `[vt+0x2C+good]` przy good 66 trafia w `0x6E`, czyli w dword `+0x6C`.

### C. Pełne (B + 3 limity pętli)

`0x45FAFA` (`0x35A0→0x3670`) jest ryzykowne: `0x45FA5C` ma na stosie **dwie tablice po
66 dwordów** (`-0x2A0`, `-0x198`); 67. iteracja pisze 4 B w `-0x198` (nadpisywane w tej
samej iteracji) i 4 B w `-0x90` (wolne miejsce ramki `0x2A4`), ale to nie zostało
zweryfikowane runtime. Do rozważenia dopiero po teście wariantu A.

## 7. Plan testu (po wdrożeniu A)

1. `logs/cnmod_hook.log`: nowy log hooka `[slot66]` przy `good=66` — sprawdzić, że zwraca
   `49` (dla rekordu z 49 wpisami) i że nie ma `-1`.
2. W grze: smolarnia produkuje węgiel, tragarz w HQ podejmuje zlecenie i wnosi węgiel.
3. Jeśli tragarz nadal nie rusza: sprawdzić w logu `[slot66]` czy `0x44B9BD` jest w ogóle
   wołane z `good=66` (jeśli nie — problem jest wcześniej, w wyborze zlecenia/`+0xB48`).
