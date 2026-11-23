# HANDOFF 2026-11-14 — transport węgla (good 66) przez tragarza (job 24)

## Status: **WDROŻONE (build 14.11.2026), czeka na test w grze**

Poprzedni handoff (`HANDOFF-2026-11-12-TRANSPORT-HQ.md`) wskazywał `unit+0xB44`.
**Trop był błędny** — `unit+0xB44` obsługuje handlarza (job 25), nie tragarza.
Pełna analiza: [`RE-HQ-TRANSPORT-2026-11-12.md`](RE-HQ-TRANSPORT-2026-11-12.md) (wersja 2).

## Root cause (zweryfikowany disasmem)

1. Ścieżka tragarza: `0x46BAD7` (job 24 → case 12) → `0x46CAAD` → stany `unit+0xACC`
   → `0x46D0AC` / `0x46CFD2` / `0x46CBCB` / `0x46CD54`.
2. Kontener logistyczny: `[0x510BE0] + [unit+0xB48]*0x54C` (tablica 200 × 0x54C),
   pole `+0x1E8` wybiera rekord **`Data/logic/vehicletypes.ini`** (`0x511310`, stride `0x1DC`).
3. `0x44B9BD(kontener, good)` = `[vt+0x78+good*4]` = slot. `revmap` ma **66 wpisów
   (0..65)** zerowanych na `-1` w `0x414F19` (`push 0x42`), a parser `logicgood`
   (`0x415149`: `cmp eax,0x37`) przyjmuje tylko good 1..55.
   **Good 66 nie ma slotu** → `0x44B9BD(66)` czyta `passengerslots` (`vt+0x180`) lub śmieci.
   Log 11.11: `job=24 good=66 -> 206679808 listCount=0 canprod[66]=1`.
4. Trzy limity pętli odcinały good 66:
   `0x46D176` (`0x42`), `0x46D07C` (`0x42`), `0x45FAFA` (`0x35A0` = 66×0xD0).
5. Dane: `Data/logic/vehicletypes.ini` — 5 typów, po **49** wpisów `logicgood`, bez 66.

## Co wdrożono (wariant A)

| Zmiana | Plik | Opis |
|---|---|---|
| hook `0x44B9BD` | `cnmod_hook/src/main.cpp` | dla `good >= 66` zwraca **slot = liczba `logicgood` rekordu** (`vt+0x28`), o ile `0 < slot < 66`; inaczej `-1`. Rekord vehicletype czytany bezpośrednio przez `0x4374F0` (bez hooka). Log `[slot66]` (limit 200 linii). |
| patch `0x6D176` | `etapa_gen/patches_ext.h` | `0x42 → 0x43` — limit skanu dóbr w `0x46D0AC` (stan 0) |
| patch `0x6D07C` | `etapa_gen/patches_ext.h` | `0x42 → 0x43` — limit pobierania w `0x46CFD2` (stan 5) |

Świadomie **nie** ruszono:
- `0x45FAFA` (`0x35A0 → 0x3670`) — `0x45FA5C` ma na stosie dwie tablice po 66 dwordów;
  ewentualny etap 2 po teście.
- `Data/logic/vehicletypes.ini` — brak override z `CN.PLMOD`, a `revmap[66]` koliduje
  z `passengerslots` (`+0x180`), flaga `[0x2C+66]` z dwordem `+0x6C`.
- `jobEnablesGood`/`jobDefaultGood` (poprzednia próba) — to warstwa produkcji.

Build: `build_all.bat` OK — `EtapC.dll` 98 304 B, `cnmod_hook.dll` 272 896 B (14.11.2026 **15:47**,
po dodaniu zabezpieczenia `vtIdx >= 8`). W obu DLL potwierdzono obecność nowych stringów
(`[slot66]`, opisy patchy). Tabela patchy: 694 wpisy.

Zabezpieczenie w hooku: przed odczytem rekordu sprawdzane jest pole `+0x1E8` (indeks
vehicletypes, sensowne 0..6). Wartość `>= 8` = obiekt nie jest kontenerem transportu →
hook zwraca `-1` (jak oryginał dla dobra bez slotu) i nie dotyka pamięci rekordu.

## Test w grze (do wykonania)

1. Uruchomić `modlauncher.exe`, sprawdzić `logs/cnmod_hook.log`:
   `[init] hook slot(44B9BD) @0x44B9BD OK`.
2. Smolarnia produkuje węgiel, tragarz w HQ ma podjąć zlecenie i wnieść węgiel.
3. W logu szukać `[slot66] ... good=66 -> slot=49` (49 = liczba `logicgood` handcarta/oxcarta).
   - brak wpisów `[slot66]` → `0x44B9BD` nie jest wołane z good 66 (problem wcześniej:
     wybór zlecenia / `unit+0xB48`),
   - `-> -1 (logicgood=0)` → kontener ma rekord typu 0 (pusty) — trzeba ustalić, kto
     przypisuje `+0x1E8`.
4. Sprawdzić `logs/etapc.log`: oba nowe wpisy `patch ... ok`.

## Stan repo (przed commitem)

- `cnmod_hook/src/main.cpp` — +63 linie (hook `slot(44B9BD)`, stałe `VA_VT_GET_4374F0`,
  `VA_SLOT_44B9BD`, `VT_GOOD_COUNT`, typy `FnVtGetRaw`/`FnSlotGet`, liczniki `g_nSlot66`).
- `etapa_gen/patches_ext.h` — +2 wpisy (694 łącznie) + komentarz; plik miał już wcześniejsze
  niezacommitowane wpisy (`0x3194E`, `0x67608`, `0x9E65`, `0x9E82`, poprawka tablicy 67 slotów).
- `.ai/docs/RE-HQ-TRANSPORT-2026-11-12.md` — wersja 2 (pełny łańcuch + status wdrożenia).
- `.ai/docs/HANDOFF-2026-11-12-TRANSPORT-HQ.md` — oznaczony jako nieaktualny.
- `.ai/docs/INDEX.md` — nowy wpis na górze sekcji 1.
- Brak zmian w `Data/` i `CN.PLMOD/`.

## Następny krok

Test w grze → jeśli tragarz nadal nie nosi węgla, wrócić do `unit+0xB48`/`+0x1E8`
(pytanie: który kontener widzi tragarz w HQ) i ewentualnie do `0x45FAFA`.
---

# Aktualizacja 2026-11-16 — negatywny test wariantu A, poprawka pętli wyboru dobra

## Test w grze (14.11) — wynik negatywny

Log `logs/cnmod_hook.log` (przebieg 27 MB, jedyny z `[init] hook slot(44B9BD)`):

- `[slot66]` = **0** — `FUN_0044B9BD` ani razu nie zostało wywołane z good 66.
- `[c23e] ad4=66 -> ret=1` x4 — jednostka **podniosła** węgiel z ziemi i ustawiła
  stan niesienia (`+0xA68 = 6`), więc sama ścieżka podnoszenia działa.
- `[frames] job=24 ad4=66` = 0 — tragarz nigdy nie animuje niesienia węgla.
- `[stockWrite] good=66`: 234 wpisy, ale zapisy w budynkach `htype=1/7/9` mają
  `amount=0`; realne ilości (`amount=1/2/5`) tylko pojedyncze.
- `[gate 4316F3 REVMap] htype=1 good=66 flag=1 -> 1` x28333 — bramka budynku
  przepuszcza węgiel, więc problem jest po stronie **generowania zlecenia**.

Wniosek: wariant A (hook `0x44B9BD` + 2 patche `0x42->0x43`) nie wystarcza, bo
`FUN_0045FA5C` (lista kandydatów do transportu) w ogóle nie iteruje dobra 66.

## Analiza tablic w FUN_0045FA5C (dlaczego wcześniej „nie ruszamy")

`FUN_0045FA5C` (`sub esp,0x2A4`) trzyma na stosie strukturę sterującą skanem
(`ctx` = `&[ebp-0x2A4]`, przekazywana do callbacku jako `arg5`):

| offset | rola |
|---|---|
| `ctx+0x000` = `[ebp-0x2A4]` | licznik kandydatów |
| `ctx+0x004` = `[ebp-0x2A0]` | tablica 66 dwordów — numery dóbr |
| `ctx+0x10C` = `[ebp-0x198]` | tablica 66 dwordów — `landscapetype` dobra |
| `ctx+0x214/0x218/0x21C/0x220/0x274/0x288` | pola skanu (callback `0x45F352`) |

Obie tablice są indeksowane **licznikiem kandydatów** (`[ebp+ecx*4-0x2A0]`,
`[ebp+ecx*4-0x198]`), a nie numerem dobra. 67. kandydat zapisałby więc
`ctx+0x004+66*4 = ctx+0x10C` = `landscapetype[0]`, a callback `0x45F352` czyta tę
tablicę (`lea edx,[esi+0x10c]`). Stąd wcześniejsza nota „NIE ruszamy 0x45FAFA".

**Dlaczego to jednak bezpieczne:** kandydatem może zostać tylko dobro, dla którego
`FUN_0044B9AB(container, good)` = prawda, czyli dobro **mające slot** w rekordzie
`vehicletypes`. Liczba slotów `[vt+0x28]` w `Data/logic/vehicletypes.ini` wynosi
najwyżej **49** (typy 1/2/3/4/6 po 49 wpisów, typ 5 = 0). Maksymalny licznik
kandydatów = 49 < 66, czyli zapas 17 wpisów — przepełnienie tablic jest niemożliwe.

## Wdrożone 2026-11-16 (build OK)

`etapa_gen/patches_ext.h`, sekcja „TRANSPORT WEGLA (2026-11-14)":

| RVA | off/size | old -> new | funkcja |
|---|---|---|---|
| `0x0005FAF7` | `3`/`4` | `0x35A0` -> `0x3670` | `FUN_0045FA5C` — pętla `goodtypes` 66 -> 67 rekordów |
| `0x0006D386` | `3`/`1` | `0x37` -> `0x42` | `FUN_0046D265` gałąź 2 — wybór dobra 1..66 (wywóz z budynku) |
| `0x0003194C` | `2`/`1` | `0x42` -> `0x43` | `FUN_00431944` — guard „dobro w zakresie" |

Razem z wcześniejszymi `0x0006D176`/`0x0006D07C` (`0x42->0x43`) daje to pełne
pokrycie limitów na ścieżce: wybór kandydata -> pobranie z kontenera -> wywóz z budynku.

Weryfikacja bajtów przed patchem (`CN.PLMOD.exe`):

- `0x45FAF7`: `81 7D FC A0 35 00 00` -> imm32 @ `+3` = `0x35A0` OK
- `0x46D386`: `83 7D FC 37 7E B9` -> imm8 @ `+3` = `0x37` OK
- `0x43194C`: `83 F9 42 7D 76` -> imm8 @ `+2` = `0x42` OK

Build: `EtapC.dll` **98 816 B** (16.11.2026 19:31), tabela patchy **697** wpisów.
`CN.PLMOD.exe` nie był uruchomiony w trakcie podmiany DLL.

## Test w grze (do wykonania)

1. Uruchomić `modlauncher.exe`; w `logs/etapc.log` szukać
   `0x5FAF7`, `0x6D386`, `0x3194C` (oczekiwane `patches applied: 697/697 ok`).
2. Smolarnia produkuje węgiel -> tragarz z HQ ma podjąć zlecenie.
3. Kryteria w `logs/cnmod_hook.log`:
   - `[slot66] ... good=66 -> slot=49` różne od 0 -> dobro ma slot w kontenerze,
   - `[frames] ... job=24 ... ad4=66` różne od 0 -> tragarz animuje niesienie węgla,
   - `[stockWrite] ... good=66 amount>0` w HQ.
4. Jeśli `[slot66]` nadal 0 — następny krok: hook diagnostyczny na
   `FUN_0044B683`/`FUN_0044B6A3` logujący `(ad0, ad4, [unit+0xA68], [unit+0xACC])`
   dla good 66, żeby ustalić, czy jednostka w ogóle wchodzi w stan 6 z ad0=66.

## Stan repo

- `etapa_gen/patches_ext.h` — +3 wpisy (697 łącznie), poprawiony komentarz sekcji.
- `cnmod_hook/src/main.cpp` — bez zmian w tej sesji (hook `0x44B9BD` z 14.11).
- Brak zmian w `Data/` i `CN.PLMOD/` -> `ini_normalize.py` nie dotyczy.
