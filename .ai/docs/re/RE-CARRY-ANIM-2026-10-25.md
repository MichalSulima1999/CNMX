# RE: Animacja niesienia węgla — runda 2 (2026-10-25)

Dokument zastępuje wcześniejsze hipotezy z `RE-CARRY-WAREHOUSE-2026-10-23.md`
(część o „pętli akcji” była błędna — patrz §5).

---

## 1. Przyczyna crashów przy starcie gry (ROZWIĄZANA)

Crash nie był spowodowany logiką hooków, tylko **rozjechaniem stosu** przez złe
sygnatury. Weryfikacja prologów i epilogów w `CN.PLMOD.exe` (objdump):

| Funkcja | Adres | Prolog | Epilog | Wniosek |
|---|---|---|---|---|
| `FUN_004760BF` (pickup) | 0x4760BF | `push ebp; mov ebp,esp; sub esp,0x14; push esi; mov ecx,esi` | `ret` (0x4762D3) | thiscall, **0 arg. stosu** |
| `FUN_0042CEA6` (klatki niesienia) | 0x42CEA6 | `push esi; push edi; mov ecx,edi` | `ret` (0x42CF26) | thiscall, **0 arg. stosu** |
| `FUN_0045D14F` (lookup animacji) | 0x45D14F | thiscall | `ret 8` | thiscall, **2 arg. stosu** |
| `FUN_0045C23E` (setup animacji) | 0x45C23E | thiscall | `ret 8` | thiscall, **2 arg. stosu** |
| `FUN_0042D575` (carry render) | 0x42D575 | `mov 0xc(%esp),%edi` = 1 arg. | `ret` | 1 arg. stosu, **sprząta wywołujący** |
| `FUN_0046B696` | 0x46B696 | — | — | **leży WEWNĄTRZ `FUN_0046B621`** |

Błąd, który crashował grę: hook `hook_pickup_4760bf` zadeklarowany jako
`__thiscall(void*, int, int, int, int)`. MinGW dla `__thiscall` sprząta argumenty
(`ret N`), a oryginał kończy się `ret` → 4 dwordy zostawały na stosie → uszkodzenie
stosu → crash natychmiast po `MH_EnableHook`.

**Zasada:** przed każdym hookiem sprawdzić prolog (`mov ecx,esi` = thiscall) i
epilog (`ret` vs `ret N`). Funkcji z `ret` i argumentami stosu **nie hookować**
(0x42D575) — chyba że przez naked-thunk.

## 2. Prawdziwa ścieżka animacji niesienia

```
FUN_004760BF (pickup)                     [0x4760BF, thiscall, 0 arg.]
  ├─ [unit+0xAD4] != 0  →  FUN_00444C6E   ← jednostka JUŻ niesie (droga właściwa!)
  │     ├─ FUN_0042CCC4 (czy może dostarczyć)
  │     ├─ FUN_00442CEA6 → para klatek animacji niesienia  ★ TU DECYDUJE SIĘ WSZYSTKO
  │     ├─ FUN_0045D14F(this,&f0,&f1)  → szuka wariantów animacji
  │     │     └─ FUN_004493D5(..., tabela 0x45D0F8, 0x28 wpisów, klucz = {good,0})
  │     │        jeśli lista pusta ([ebp-0xC]==0) → zwraca 0 → BRAK ANIMACJI
  │     ├─ FUN_0045C23E(this,&f0,&f1)  → właściwy setup sprite'a
  │     │     ├─ FUN_0045C66E (precheck)
  │     │     ├─ porównuje parę klatek z FUN_0042CEA6
  │     │     ├─ FUN_004238DC (walidacja), FUN_0045C6C0, FUN_0042C69E
  │     │     └─ FUN_00438E95 (utworzenie obiektu animacji)
  │     └─ [unit+0x368] = 0x17   (stan „niesie”)
  └─ [unit+0xAD4] == 0  → normalna ścieżka wyboru dobra (0x1C → 0xAD0)
```

Wcześniejsza hipoteza, że animację ustawia ścieżka „kategoria 5” w
`FUN_0046B621`, jest **błędna**: przy `+0xAD4 != 0` ta funkcja natychmiast
przechodzi do dostawy (akcja 0x17) i wraca. Dlatego hooki `0x45C94B`
(carry_lookup) i `0x46B621` nigdy nie były wywoływane w istotnym stanie
(`carry_lookup calls=0` w logach).

## 3. `FUN_0042CEA6` — źródło pary klatek animacji niesienia

Deasemblacja (0x42CEA6–0x42CF26):

```c
int* FUN_0042cea6(unit* this) {
    if (this->b51 == 0) goto domyslne;              // poza budynkiem
    bldg = [0x510BE0] + this->b48 * 0x54C;          // rekord budynku
    if (*(char*)bldg == 0) goto domyslne;
    if (bldg->f8 != this->b4c) goto domyslne;
    idx = FUN_0044BBC2(bldg, this->f4);
    if (*(char*)(bldg + (idx*3+0x7E)*4) == 0) goto domyslne;
    if (bldg->f1e8 == 4 || bldg->f1e8 == 3) {
        if (bldg->f1d0) return FUN_00437851(bldg);
    }
    return FUN_004411CA(bldg);

domyslne:
    return (int*)([0x510BF0] + this->f0C * 0x58 + 0x12);   // ← para short!
}
```

- `[0x510BF0]` + `[unit+0x0C] * 0x58` — tablica rekordów 0x58 B, indeksowana polem
  `unit+0x0C` (atomic/typ animacji jednostki).
- `+0x12` to **para `short`** (4 bajty) = klatki animacji niesienia.
- Dla jednostki w budynku para pochodzi z rekordu budynku.

**Hipoteza do sprawdzenia w grze (hook tylko-log):** dla Smolarza (zawód 56,
`atomic` z `baseatomics 6` / `allowatomic 46,56,52,53`) para pod `+0x12` może być
zerowa → `FUN_0045D14F` nie znajduje wariantu → brak animacji. Jeśli tak, poprawka
jest **czysto danych** (atomik/typ animacji), bez hooków runtime.

## 4. Co jest aktywne w `cnmod_hook.dll` (2026-10-25)

Tylko dwa hooki diagnostyczne, **zero modyfikacji stanu gry**:

| Hook | Adres | Sygnatura | Co loguje |
|---|---|---|---|
| `pickup(4760BF)` | 0x4760BF | `thiscall(void*)` | `[pickup] unit sel job atomic ad0 ad4` przed/po |
| `carry_frames(42CEA6)` | 0x42CEA6 | `thiscall(int*)` | `[frames] ... v0 v1` + ostrzeżenie `<<< PUSTE` |

Wyłączone (z powodu crashu lub błędnej sygnatury): `carry_render(42D575)`,
`gate_46B696`, `carry_lookup(45C94B)`, `action_loop(46B621)`.

## 5. Hipotezy: status

| Hipoteza | Status |
|---|---|
| „Kategoria 5 w `FUN_0046B621` ustawia animację” | ❌ ODRZUCONA — przy `+0xAD4!=0` funkcja idzie do dostawy i wraca |
| „Slot carry `+0xAF4/+0xAF8` potrzebny do animacji” | ❌ ODRZUCONA — to inna ścieżka (podnoszenie z ziemi) |
| „Para klatek z `atomic+0x12` jest pusta dla Smolarza” | 🔬 W TRAKCIE WERYFIKACJI (hook `carry_frames`) |
| „Crash = złe sygnatury hooków” | ✅ POTWIERDZONA (objdump + log `[init]`) |
| „Tabela 0x512750 (typ 19) pusta” | ✅ POTWIERDZONA — dotyczy ikony na mapie, nie animacji jednostki |

## 6. Pliki i narzędzia

- `cnmod_hook/src/main.cpp` — hooki diagnostyczne (niezacommitowane).
- `.ai/tmp/dis_*.txt` — zrzuty objdump użyte do weryfikacji sygnatur.
- `.ai/tmp/atomicanimations.txt` — zdekodowany `atomicanimations.cif` (890 animacji,
  pola: `name`, `length`, `event`, `startdirection`, `interruptable`, `eventx`).
- `mapper tools/cif2txt.exe` — składnia: `cif2txt.exe C in.cif out.txt`.

## 7. Runda 3 (2026-10-26) — tabela carry render + f08/f0C

### Odkrycia

1. Tabela 0x512750 type 19 (coal pile) była pusta (first=0, good=0) — blokowała rysowanie niesionego węgla.
2. FIX zastosowany: type 19 wypełniony: first=1, f04=2, f08=19, f0C=133, good10=66 (wzorem typów 5-16).
3. Weryfikacja Frida: base=0x1DB523B0, type19: first=1, f04=2, f08=0, f0C=0, good10=66 — fix zastosowany, ale f08 i f0C nie były ustawione (poprzednia wersja). Nowa wersja ustawia f08=19, f0C=133.
4. Animacja pipeline DZIAŁA: FUN_0045C23E zwraca 1 dla węgla, klatki (75,74) istnieją. Animacja jest ustawiana.
5. FUN_00444C23 (0x444C23) dekompilowana: ustawia +0xA90 = goodtypes[carried_good].landscapetype (19 dla węgla), +0xA94 = carried_good (66).
6. FUN_004619F8 — sprawdza czy cel dostawy akceptuje niesione dobro.
7. FUN_0045C23E — setup sprite'a: FUN_0045C66E (precheck) → FUN_0042CEA6 (klatki) → FUN_00438E95 (tworzenie obiektu animacji). Zwraca 1 = sukces.

### Otwarte

- Czy fix f08=19, f0C=133 rozwiązuje problem widoczności węgla? (test w toku)
- Jeśli nie — render może używać innej tabeli lub innego mechanizmu dla niesionych przedmiotów
- Kolejny krok: magazyn (węgiel widoczny w tooltipie, ale nie w zakładkach)

### Runda 4 (2026-10-26) — tabela nie wystarcza

1. FIX z f08=19, f0C=133 zastosowany i przetestowany — węgiel nadal niewidoczny.
2. Odkrycia dekompilacyjne (REA):
   - FUN_00444C23 (0x444C23): ustawia +0xA90 = goodtypes[carried_good].landscapetype, +0xA94 = carried_good
   - FUN_0045C23E (0x45C23E): setup sprite'a — precheck (FUN_0045C66E) → klatki (FUN_0042CEA6) → tworzenie obiektu (FUN_00438E95). Zwraca 1 = sukces.
   - FUN_00445E37 (0x445E37): gdy niesie → FUN_0043BE61 (slot 0x12) + FUN_00444C23 (+0xA90/+0xA94)
   - FUN_004619F8 (0x4619F8): sprawdza czy cel dostawy akceptuje niesione dobro
3. Wniosek: animacja jest ustawiana (c23e ret=1), tabela patched (first=1, good=66), ale węgiel nadal niewidoczny. Render musi używać innego mechanizmu lub innego pola tabeli.
4. Hipoteza: maybe good10 powinno być 721 (702+19, jak wzór dla typów 0-16) zamiast 66. Lub render sprawdza inne pole.
5. Następny krok: RE magazynu (węgiel widoczny w tooltipie, ale nie w zakładkach).

### Runda 5 (2026-10-26) — landscapetype 19 unikalny

1. **goodtypes.ini**: tylko węgiel (good 66) ma landscapetype 19. Żaden inny dobro nie używa tego typu krajobrazu.
2. **Duplikat węgla**: good 59 to też "coal" ale z landscapetype 1 (typ 59). Good 66 to nowy węgiel z landscapetype 19.
3. **Hipoteza**: render niesionego dobra może używać tabeli indeksowanej przez landscapetype (19). Jeśli brak wpisu dla typu 19, węgiel nie jest rysowany.
4. **Następny krok**: znaleźć tabelę renderu indeksowaną przez landscapetype lub +0xA90. Sprawdzić czy good 59 (landscapetype 1) renderuje się gdy niesiony.

### Runda 6 (2026-10-26) — render path znaleziony

#### FUN_004B5B8E (0x4B5B8E) — case 8 (carrying state)

Render niesionego dobra w stanie 8:

`c
case 8:
    pcVar1 = table[*(this+0xA90)]  // table 0x512750, index = landscapetype (19 dla węgla)
    if (table.first != 0 && table.good == *(this+0xA94)) {  // entry exists && carried good matches
        iVar2 = table.f04;  // f04 (2 dla typów 5-16)
        if (iVar2 == *DAT_00569274) return;  // f04 == current tribe → keep rendering
    }
    // fall through: cleanup + reset to state 0
    FUN_004B5A5E(this);
    FUN_004B37D6(this, 0);
`

**Warunki renderu (wszystkie muszą być spełnione):**
1. 	able[landscapetype].first != 0 → ustawione (patch)
2. 	able[landscapetype].good == carried_good (0xA94) → 66 == 66 ✓
3. 	able[landscapetype].f04 == *DAT_00569274 (aktualne plemię) → 2 == ? (NIEZWERYFIKOWANE)

**Hipoteza:** Jeśli aktualne plemię gracza != 2, render się resetuje i węgiel znika. Dla innych dóbr (wood, type 1, landscapetype 1) f04 też = 2, więc jeśli one renderują się, plemię = 2.

**Alternatywna hipoteza:** f04 nie jest plemieniem ale czymś innym. DAT_00569274 to globalna zmienna ustawiana w runtime.

#### FUN_004B5530 (0x4B5530) — setup carrying state

`c
iVar3 = param_1 * 0x184 + DAT_00512750;  // table lookup
if (state==8 && landscapetype==param_1 && carried_good==table.good) {
    return (carried_good & 0xFFFFFF00);  // already set → 0 dla dóbr < 256!
} else {
    // setup: cleanup, state=8, landscapetype=param_1, carried_good=table.good
    return 1;  // success
}
`

**Uwaga:** w gałęzi "already set" zwraca (good & 0xFFFFFF00) = 0 dla dóbr < 256. Może to być traktowane jako "niepowodzenie" przez caller.

#### Następny krok

1. Hook FUN_004B5530 i logowanie param_1, state, return value
2. Hook FUN_004B5B8E i logowanie case 8: table.first, table.good, table.f04, *DAT_00569274
3. Sprawdzić czy f04=2 pasuje do aktualnego plemienia
4. Jeśli nie — zmienić f04 na właściwą wartość (może 0 lub 1)

### Runda 7 (2026-10-26) — DAT_00569274 i render context

1. **DAT_00569274** to wskaźnik na obiekt render context. *DAT_00569274 = offset 0 tego obiektu (prawdopodobnie aktualne plemię/indeks gracza).
2. **DAT_00569274 + 4** to tryb renderu (switch 1-11), używany w FUN_004A009D do wyboru klasy renderera.
3. **DAT_00569274 + 0xe1** to flaga char (używana w FUN_004B8FDD: *(char*)(DAT_00569274+0xe1) == '\0').
4. **FUN_004A009D** (0x4A009D) — inicjalizuje renderer na podstawie trybu (1-11), tworzy odpowiedni obiekt.
5. **FUN_004B37D6** (0x4B37D6) — maszyna stanów renderu. Stany: 0=idle, 1=single unit, 2=multiple, 3=building, 4=unit group, 5=multiple groups, 6=?, 7=?, 8=carrying, 9=?, 10=?, 11=?, etc.
6. **FUN_004B5530** (0x4B5530) — setup stanu 8 (niesienie). Sprawdza: state==8 && landscapetype==param_1 && carried_good==table.good. Jeśli tak → "already set" (zwraca good & 0xFFFFFF00). Jeśli nie → setup (czyści, state=8, ustawia pola, zwraca 1).
7. **FUN_004B5B8E** (0x4B5B8E) — walidacja renderu. Case 8: sprawdza table.first, table.good==carried, table.f04==*DAT_00569274. Jeśli wszystkie OK → return (keep). Jeśli nie → cleanup + reset do state 0.

### Kluczowe pytanie (niezweryfikowane)

Czy *DAT_00569274 (aktualne plemię) == 2? Jeśli nie, render węgla (f04=2) się resetuje.

Dla dóbr które renderują się (wood, stone itp.), ich f04 też = 2, więc albo plemię = 2, albo f04 oznacza coś innego.

### Następny krok

Hook runtime: zalogować *DAT_00569274 w momencie gdy smolarz niesie węgiel. Porównać z f04=2.

Alternatywnie: zmienić f04 z 2 na 0 lub 1 i przetestować — jeśli węgiel się pojawi, aktualne plemię = 0 lub 1.

### Runda 8 (2026-10-26) — hooki i diagnostyka

#### Istniejące hooki w cnmod_hook.dll

1. **hook_carry_render_42d575** (0x42D575) — loguje carry render. Wywoływany gdy [unit+0xAD4]==0 (nie niesie).
2. **hook_gate_46b696** (0x46B696) — brama: if ad4==0 call carry render.
3. **hook_carry_lookup_45c94b** (0x45C94B) — lookup carry animation slot (thiscall, 2 arg).
4. **dump_carry_table_once()** — dump + patch tabeli 0x512750 type 19.

#### Wyłączone hooki (ryzykowne)

- 0x42D575 (carry render) — disabled (crash risk)
- 0x46B696 (gate) — disabled
- 0x45C94B (carry lookup) — disabled
- 0x46B621 — disabled

#### Aktywne hooki diagnostyczne

- pickup, carry_frames, anim_lookup, anim_setup

#### Następny krok diagnostyczny

Hook FUN_004B5B8E (0x4B5B8E) w case 8 i logowanie:
- *(this+0xA90) = landscapetype (19 dla węgla)
- table.first, table.f04, table.good (z 0x512750)
- *(this+0xA94) = carried_good (66)
- *DAT_00569274 = aktualne plemię/parametr

To potwierdzi czy f04=2 pasuje i gdzie render się resetuje.

Alternatywnie: hook FUN_004B5530 (0x4B5530) i logowanie param_1 (landscapetype), state, return value.

### Podsumowanie RE carry (rundy 1-8)

| Element | Status | Wartość |
|---|---|---|
| Animacja pipeline | ✓ Działa | c23e ret=1, klatki (75,74) |
| Tabela 0x512750 type 19 | ✓ Patched | first=1, f04=2, f08=19, f0C=133, good=66 |
| +0xA90 (landscapetype) | ✓ Ustawiane | 19 (z goodtypes.ini) |
| +0xA94 (carried_good) | ✓ Ustawiane | 66 (z +0xAD4) |
| Render case 8 | ⚠ Niezweryfikowane | wymaga f04 == *DAT_00569274 |
| Magazyn (FUN_00497BC8) | ✓ Patched | cmp 0x42→0x43 (RVA 0x97D63) |

### Hipoteza główna

Render niesionego dobra (FUN_004B5B8E, case 8) wymaga 	able.f04 == *DAT_00569274. Jeśli aktualne plemię ≠ 2, render się resetuje. Dla dóbr które renderują się (wood, stone), f04=2 i plemię=2. Jeśli węgiel (f04=2) nadal nie renderuje się, przyczyna jest inna (może *DAT_00569274 zmienia się per-unit lub f04 ma inne znaczenie).

### Następny krok

Runtime hook na FUN_004B5B8E case 8 + FUN_004B5530. Wymaga uruchomienia gry i smolarza z węglem.

### Runda 9 (2026-10-26) — tribe = 0, f04 fix

#### Odkrycie kluczowe

Z logów runtime:
`
[table] type 19: f00=1 f04=1 f08=0 f0C=4294967295 good10=66
[diag] DAT_00569274 = 0x14E9FF98
[diag] *rc (tribe?) = 0, rc+4 (mode?) = 441122696, rc+0xe1 = 0
`

1. **Aktualne plemię (*DAT_00569274) = 0** (nie 2!)
2. **Type 1 (wood) ma f04=2** — ale wood renderuje się. To oznacza, że albo tribe jest 2 gdy wood jest niesiony, albo f04 ma inne znaczenie.
3. **Type 19 miał f04=1** (nie nasze 2) — patch był pomijany ("juz wypelniony"). Zmieniono warunek na if (true) żeby force patch.
4. **Nowy fix:** f04=0 dla type 19 (dopasowanie do tribe=0).

#### Zmiany

- cnmod_hook/src/main.cpp: type 19 force patch z f04=0 (było 2)
- Warunek if (first == 0) → if (true) (force overwrite)

#### Test

Uruchom grę, smolarz z węglem. Sprawdź czy węgiel jest widoczny w rękach.
