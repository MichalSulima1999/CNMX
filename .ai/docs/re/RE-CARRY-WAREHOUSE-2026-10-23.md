# RE: Animacja niesienia i magazyn (2026-10-25)

## Cel
Zrozumieć, dlaczego węgiel (dobro 66) nie ma:
1. ikony w magazynie (zakładki z grupami surowców) — **częściowo rozwiązane** (tabela carry 0x512750 załatana)
2. animacji niesienia (pracownik idzie, ale nie pokazuje niesionego przedmiotu) — **otwarte**

## Funkcje przeanalizowane (deasemblacja objdump + REA Ghidra)

### FUN_004760BF (0x4760BF) — inicjacja podniesienia dobra
Pseudokod (Ghidra):
- `param_1+0xAD0 = param_1+0x1C` (wybrane dobro → niesione)
- czyta `goodtypes[sel]`: +0x38 (landscapeToPickup), +0x34 (landscapeToHarvest), +0x40, +0x44, +0x48
- `FUN_0042CCC4` (czy jednostka ma budynek?) → jeśli nie: `FUN_0045E79B` (z landscapeToHarvest)
- `FUN_0042D202` (stan jednostki) → jeśli == landscapeToHarvest: animacja z landscapeToPickup
- `FUN_0045C17B(unit, actionId, param)` startuje akcję (actionId 6 lub 0x16=22, param 6)

Dla węgla: landscapeToHarvest=19, landscapeToPickup=19 (ustawione). `FUN_0042D202` zwraca wartość zależną od stanu jednostki — dla węgla prawdopodobnie inna niż 19 → wpada w else-branch, gdzie `FUN_0045C17B` wywoływane jest z parametrami, które nie produkują animacji.

**Uwaga:** `+0xAD4` (carried good flag) jest ustawiane przez `FUN_0042DBCB` (0x42DBCB) — jedyny zapis do `+0xAD4` w exe. Przy pickupu węgla: `+0xAD4 = 66`.

### FUN_0046B621 (0x46B621) — główna pętla akcji jednostki (Kluczowe!)
Pseudokod (Ghidra):
```c
uVar4 = FUN_0042CCC4((int)this);   // czy jednostka może dostarczyć? (smolarz: 1)
if ((char)uVar4 != '\0') {
    if ((*(int *)((int)this + 0xad4) != 0) ||   // ad4 != 0 → już niesie coś (węgiel=66!)
       (FUN_0042d575(this,param_1), *(int *)((int)this + 0xad4) != 0)) {
        FUN_0045c17b(this,0x17,-1);     // action 23 = dostawa
        *(undefined4 *)((int)this + 0x36c) = 1;
        return;                          // ← NIKDY nie dochodzi do animacji kat 5!
    }
    goto LAB_0046b734;
}
iVar3 = FUN_0045cbbe(*(int *)((int)this + 0xad0));  // kategoria carried good
if (iVar3 == 3) { ... }                 // jedzenie
else {
    if (iVar3 != 4) {
        if (iVar3 != 5) { ... }         // kat != 5 → nie dochodzi do animacji
        // KAT 5 (dobra 43-66 po patchu):
        iVar3 = FUN_0043554b(this);     // [unit+0xA5C] + 2
        if (((((0x49 < iVar3) && (iVar3 < 0x4f)) || ((0x37 < iVar3 && (iVar3 < 0x3d)))) &&
            (uVar4 = *(uint *)((int)this + *(int *)((int)this + 0xa5c) * 0x14 + 0x3a0),
            uVar4 != 0xffffffff)) ||
           (uVar4 = FUN_0045c94b(this,*(int *)((int)this + 0xad0)), uVar4 != 0xffffffff)) {
            uVar5 = FUN_0045caa8(this,uVar4);  // sprawdza count==100 w slocie
            if ((char)uVar5 != '\0') goto LAB_0046b7a4;  // slot gotowy → animacja
            FUN_0045c92f(this,uVar4);  // wyczyść slot
        }
        goto LAB_0046b734;
    }
    ...
}
```

**Główny problem:** smolarz ma `+0xAD4 = 66` (węgiel), więc przy wejściu do `FUN_0046B621` warunek `+0xAD4 != 0` jest spełniony → idzie do dostawy (action 23) i return. **Nigdy nie dochodzi do ścieżki kat 5**, która wywołuje `FUN_0045C94B` → `FUN_0045CAA8` → `FUN_0045C62B` (animacja).

### FUN_0045C94B (0x45C94B) — lookup slotu carry
```c
uVar1 = 0;
piVar2 = (int *)((int)this + 0xaf8);   // +0xAF4 = good0, +0xAF8 = count0, stride 8
while ((param_1 != piVar2[-1] || (*piVar2 < 1))) {
    uVar1 = uVar1 + 1;
    piVar2 = piVar2 + 2;
    if (3 < uVar1) return 0xffffffff;  // nie znaleziono
}
return uVar1;   // indeks slotu 0-3
```
Dla węgla: wszystkie sloty carry są puste (good=0) → zwraca -1 → brak animacji.

### FUN_0045CAA8 (0x45CAA8) — sprawdza czy slot gotowy do animacji
```c
if (param_1 == -1) return 0xffffff00;
else if ((*(int *)((int)this + param_1 * 8 + 0xaf4) == 0) ||
        (*(int *)((int)this + param_1 * 8 + 0xaf8) != 100)) {
    return 0;
}
else return 1;   // wymaga good!=0 I count==100
```

### FUN_0045C62B (0x45C62B) — start animacji niesienia
Wywołuje `FUN_0045C23E` (setup sprite/animacji) → jeśli sukces, `FUN_00431D2A` (przygotowanie grafiki).

### FUN_0042DBCB (0x42DBCB) — ustawia `+0xAD4 = good_id`
```c
mov [ecx+0xad4], eax   // eax = good_id z argumentu
```
Jedyne miejsce w exe, gdzie zapisuje się `+0xAD4`. Wywoływane z 8 miejsc (0x42D604, 0x42D62B, 0x42D644, 0x42D695, 0x468489, 0x4684A8, 0x46912B, 0x46F280).

### FUN_0045CBBE (0x45CBBE) — kategoryzacja dobra
- 37-42: return 1
- 33-36: return 2
- 31-32: return 3
- 30: return 4
- 43+ (default): return 5
- 0x37 (55): return 0 — **wyjątek naprawany patch 677 (0x45CBF8 cmp 0x37→0x43)**

### FUN_00444C46 (0x444C46) — ustawia `+0xA90` = landscapetype niesionego dobra
```c
mov eax, [ebx+0xad4]           // eax = carried good id
mov ecx, [ecx+eax*0xd0+0x20]   // goodtypes[id].landscapetype (+0x20)
mov [ebx+0xa90], ecx           // +0xA90 = landscapetype (19 dla węgla)
mov [ebx+0xa94], eax           // +0xA94 = carried good (backup)
```

### Tabela carry render (0x512750)
Indeksowana przez `landscapetype * 0x184`:
- entry[0] = valid flag (0 = pusty)
- entry[0x10] = good_id

Typ 19 (coal pile) był **pusty** (first=0) — załatany ręcznie przez hook (kopiowanie z typu 0: first=1, good=66, +0x04=2).
Typ 20 (iron pile) też pusty — tabela nie jest wypełniana domyślnie dla typów landscape.

## Niezałatane boundy
- 25 miejsc `cmp ...,0x42` (wszystkie załatane, bez efektu na ikonę)
- 23 miejsca `cmp ...,0x37` (niezałatane — mogą być istotne)

## Hipotezy (zweryfikowane/odrzucone)

| Hipoteza | Status | Uwagi |
|---|---|---|
| `FUN_0045CBBE` zwraca 0 dla goods 56+ | ✅ Potwierdzone | Patch 677 (0x45CBF8 cmp 0x37→0x43) naprawia kategoryzację na 5 |
| `+0xAD4 != 0` blokuje ścieżkę kat 5 | ✅ Potwierdzone | Smolarz ma ad4=66 → idzie do dostawy, nigdy nie dochodzi do animacji |
| Sloty carry (+0xAF4/+0xAF8) puste dla węgla | ✅ Potwierdzone | FUN_0045C94B zwraca -1 dla good=66 |
| Tabela 0x512750 typ 19 pusty | ✅ Potwierdzone | first=0 — załatane ręcznie przez hook |
| Bezpośrednie wywołanie 0x42D575 crashuje | ✅ Potwierdzone | Przyczyna: brak walidacji self=nullptr i wywołanie przez adres direkte zamiast trampoliny MinHook |

## Rozwiązanie — animacja niesienia węgla

Dwa kroki:

**Krok 1 — Wypełnij slot carry dla węgla (w `FUN_004760BF` pickup):**
Po oryginalnym pickupu, dla `selgood == 66` i `+0xAD4 == 0`:
- Znajdź pierwszy pusty slot carry: `+0xAF4 + i*8 == 0`
- Ustaw `+0xAF4 + i*8 = 66` (good), `+0xAF8 + i*8 = 100` (count)
- Wywołaj `FUN_0042D575` przez MinHook trampolinę (`o_carry_render_42d575`), nie przez adres direkte

**Krok 2 — Odblokuj ścieżkę kat 5 w `FUN_0046B621`:**
Dla smolarza z `+0xAD0 == 66` lub `+0xAD4 == 66`:
- Zapisz `+0xAD4`, tymczasowo ustaw `+0xAD4 = 0` (żeby kod doszedł do ścieżki kat 5)
- Wywołaj oryginał `FUN_0046B621` przez trampolinę MinHook (`o_action_loop_46b621`)
- Przywróć `+0xAD4 = 66` (dostawa musi działać dalej)

**Krok 3 — Zabezpieczenia:**
- Walidacja `self == nullptr` na początku każdego haka (przyczyna crashu przy starcie gry)
- Wywołanie `0x42D575` przez MinHook trampolinę `o_carry_render_42d575`, nie przez adres direkte (przyczyna crashu)

## Magazyn — otwarte
Węgiel widoczny w tooltipie, ale nie w zakładkach. Grupowanie/filtrowanie zakładek nie w builderze listy (0x497BC8). Może być filtrowane po `FUN_0045CBBE` (kategoria) lub po `isProducedOnMapFlag`/`isProducedInHouseFlag`. Wymaga dalszego RE.

## Pliki
- `.ai/docs/RE-CARRY-WAREHOUSE-2026-10-23.md` (ten plik — zaktualizowany)
- Logi: `logs/cnmod_hook.log` (hooki), `logs/etapc.log` (patche)

## Niezacommitowane zmiany
- `cnmod_hook/src/main.cpp` — hooki diagnostyczne (niezacommitowane)
- Brak commitów — użytkownik musi przetestować i potwierdzić przed commitowaniem

## Runda 3 (2026-10-26) — magazyn: patch cmp 0x42→0x43

### Odkrycia

1. **FUN_00497BC8 (0x497BC8)** dekompilowana — iteruje goods 0..65 (cmp , jl @ 0x497D61). Good 66 (węgiel) wykluczony.
2. **Patch zastosowany**: RVA 0x97D63 (adres 0x497D63, immediate byte of cmp , %ebx): 0x42 → 0x43. EtapC.dll przebudowany.
3. **Disassembly**: 497d61: 83 fb 42 cmp , %ebx; 497d64: 89 5d fc mov %ebx,-0x4(%ebp); 497d67: 7c 9d jl 0x497d06 — pętla inkrementuje ebx od 0 do 65.
4. Funkcja wywoływana z FUN_00498114 (0x498114) gdy magazyn jest renderowany.
5. Wywołanie: FUN_00497BC8(this, unit_ptr, param2, local_c, local_8) — iteruje goods i rysuje ikony w zakładkach.
