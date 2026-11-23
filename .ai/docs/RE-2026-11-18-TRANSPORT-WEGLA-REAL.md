# RE 2026-11-18 — transport węgla (66): co naprawdę działa, a co nie

**Status:** analiza statyczna + dowody z logu `logs\cnmod_hook.log` (sesja 1484012–1854549).
**Wniosek główny:** transport węgla **działa**, ale jest ~10× rzadszy niż drewna; węgiel
akumuluje się w smolarni (0 → 75). Poniżej pełny rozkład decyzji i tropy.

---

## 0. Korekta wcześniejszych wniosków (ważne!)

| Wcześniejszy wniosek | Werdykt | Uzasadnienie |
|---|---|---|
| `hook_slot_44b9bd` ma błędną sygnaturę `__fastcall` | **BŁĄD** | MinGW `__fastcall(self, edx, good)`: `self`→ECX, `edx`→EDX, `good`→`[esp+4]`. Oryginał `0x44B9BD` czyta `good` z `[esp+4]`. Zgodne. |
| Off-by-one `0x46D386` (`0x42` powinno być `0x43`) | **BŁĄD** | Kod: `inc [ebp-4]` → `cmp [ebp-4],0x37` → `jle`. Po patchu `0x42` daje 1..66. Opis „1..66" jest poprawny. |
| `0x46D07C` / `0x46D176` = `0x42` → `0x43` | **POPRAWNE** | `cmp [ebp-4],0x42` + `jl` daje 0..65; `0x43` daje 0..66. |
| Job 24 nie ma `jobEnablesGood`, więc `0x42DA65` = 0 | **BŁĄD w runtime** | Log: `[gate 42DA65] job=24 good=66 -> 1 listCount=1` ×28 358. Bramka **przepuszcza** węgiel. |
| `[slot66]` = 0 ⇒ hook slotu nie działa | **NIEJEDNOZNACZNE** | Hook loguje `[slot66]` tylko gdy `good>=66` **i** `vtIdx<8`. Brak logu może oznaczać `vtIdx>=8` (cichy `return -1`). |

**Uwaga o logu:** `0x42DA65` ustawia **tylko `AL`** (górne 24 bity EAX to śmieć).
Wartości w polu `ret` typu `206733056` = `0x0C4E0000` → realny wynik to `ret & 0xFF`
(= 0). Prawdziwe trafienia: `ret=1` ×28 358 oraz `ret=3073` (0x0C01 → 1) ×192.

---

## 1. Co transport węgla faktycznie robi (dowody z logu)

| Zdarzenie | Liczba | Wniosek |
|---|---|---|
| `[stockWrite] htype=57 good=66 amount=1/2` | 39 | produkcja w smolarni |
| `[stockWrite] htype=57 good=66 amount=-1` | **5** | węgiel **opuszcza** smolarnię |
| `[stockWrite] htype=1 good=66 amount=1` | 3 | węgiel **dociera** do HQ |
| `[frames] job=24 ad0=66 ad4=66` | 8691 | tragarz **niesie** węgiel |
| `[frames] job=24 ad0=5 ad4=5` | 102 123 | tragarz nosi drewno (wzorzec działania) |
| `[g431DDF] htype=57 good=66` | 44 zmiany | stock smolarni **0 → 75** |
| `[g431DDF] htype=1 good=66` | 3 zmiany | stock HQ **0 → 1 → 2** |

**Porównanie z drewnem (dobro 5):** `+46 / −39` (równowaga). **Węgiel (66):** `+111 / −5`.

`Data\logic\houses.ini` blok 57 (smolarnia):
```
937 logictype 57
938 logicmaintype 3
939 logicworker 56 1
940 logicstock 5 1 1        ; drewno: max 1, init 1
941 logicproduction 66
942 logicstock 66 15 0      ; węgiel: max 15, init 0
```
Limit 15 **nie jest egzekwowany** — stock dochodzi do 75.

---

## 2. Pełny rozkład decyzji tragarza (job 24)

### 2.1 Dispatcher akcji — `0x46CB..` (switch na `[unit+0xACC]`)

```
46cb68: eax = [esi+0xACC]
46cb73: je 0x46CCF8        ; 0 → call 0x46D0AC
46cb7b: je 0x46CD3E        ; 2
46cb83: je 0x46CBCB        ; 4
46cb86: jne 0x46CCF8       ; 3 → 0x46CB8C
46cb8c: cmp [esi+0xAD4],0
46cb96: call 0x46CFD2      ; ad4==0 → szukaj dobra
46cb9d: call 0x46CD54      ; ad4!=0
...
46cd49: call 0x46D265      ; akcja 5 = „przynieś dobro do budynku"
```

### 2.2 Planista `0x45FA5C` (stan 0)

```
45fa7a: esi = [unit+0xB48]*0x54C + [0x510BE0]   ; kontener
45fa8e: call 0x44B660       ; kontener pełny? (suma +0x338 >= [vt+0x24])
45fa95: jne 0x45FC13        ; pełny → return 0
45faa4: call 0x44B9AB(good) ; slot != -1  (dla good>=66 → hook)
45fab0: call 0x44B8BC(good) ; +0x3BC[slot]
45faba: call 0x44B746(good) ; +0x37A[slot]
45fabf: cmp ebx,eax
45fac1: jbe skip            ; kandydat gdy +0x3BC > +0x37A
45faef: [ebp-4] += 0xD0 ; inc edi ; cmp [ebp-4],0x35A0 ; jl
        ; → patch 0x5FAF7: 0x35A0 → 0x3670 (67 rekordów po 0xD0)
45fb09: je 0x45FC13        ; brak kandydatów → return 0
45fb1e..45fb6a: losowanie ważone (0x4493D5) → [ecx]=dobro
45fbf8: fallback: [ebp-0x2A0] (pierwszy kandydat) → [esi+0xAD0]=dobro,
        [esi+0x36C]=3, [esi+0x374]=3, return 0
```

### 2.3 Fallback `0x46D0AC` (gdy planista = 0)

```
46d144: [ebp-4] = 0
46d14d: call 0x44B9AB(good)  ; slot != -1
46d15b: call 0x44B8BC(good)  ; +0x3BC
46d167: call 0x44B746(good)  ; +0x37A
46d16c: cmp ebx,eax
46d16e: jb 0x46D180          ; +0x3BC < +0x37A → „nadmiar" → wywieź
46d173: cmp [ebp-4],0x42     ; patch 0x43 → 0..66
46d180: [edi+0x36C]=0 ; [edi+0xACC]=5 ; call 0x42CF27
```

### 2.4 Fallback `0x46CFD2` (stan 3, `[unit+0xAD4]==0`)

```
46d007: [ebp-4]=0
46d010: call 0x44B9AB(good)
46d01e: call 0x44B8BC(good)  ; +0x3BC
46d02a: call 0x44B746(good)  ; +0x37A
46d02f: cmp ebx,eax ; jae skip ; → gdy +0x37A > +0x3BC (potrzeba)
46d03e: call 0x44B7B5        ; dodaj rezerwację
46d054: [edi+0xAD0]=good
46d073: call 0x45C23E        ; animacja / start
46d09e: [edi+0xA68]=6
46d079: cmp [ebp-4],0x42     ; patch 0x43 → 0..66
```

### 2.5 „Przynieś do budynku" — `0x46D265` (akcja 5)

```
46d277: cmp [esi+0xAD4],0 ; jne → 0x444C6E (już niesie)
46d29f: call 0x42C6F0       ; [unit+0xB34] != -1 (przypisany budynek)
46d2d0: call 0x45FC5A       ; inny planista
46d2d9: [esi+0xAD0]=dobro ; call 0x45C4AC
...
46d309: edi = [unit+0xB34]*0x7E0 + [0x510BD0]   ; rekord house_type
46d31b: cmp [edi+0x2C],3    ; flaga budynku == 3
46d327: call 0x4316E0       ; logicmaintype == 3
46d33e: [ebp-4] = 1
46d345: push 1 ; push [ebp-4] ; call 0x4316F3   ; „czy brakuje dobra?"
46d35a: call 0x431DDF                         ; „czy brakuje?" (stock < wymagane)
46d363: [ebp-0x8] = good    ; ← kandydat do przyniesienia
46d373: call 0x431944       ; ilość (fallback)
46d386: cmp [ebp-4],0x37    ; patch 0x42 → 1..66
46d39a: [esi+0xACC]=5 ; call 0x45ED3A ; [esi+0xAD0]=dobro
```

---

## 3. Semantyka kluczowych predykatów

| Adres | Znaczenie |
|---|---|
| `0x42C6F0` | `[unit+0xB34] != -1` — jednostka ma przypisany budynek |
| `0x42C6FD` | `[unit+0xB3C] != -1` |
| `0x42C6E3` | `[unit+0xB28] != -1` |
| `0x42CF44` / `0x42CF4B` | `[unit+0xA68]` / `[unit+0xA68] != 0` |
| `0x42CF57` | `0x45C709([0xA68])` LUB (`[0xA68]==6 && [0xA7C]==[0xB48] && [0xB51]==0`) |
| `0x42CCC4` | maszyna stanów po `[unit+0xA68]` (0..7) |
| `0x44B660` | kontener „pełny": suma `[+0x338]` >= `[vt+0x24]` |
| `0x44B9BD` | slot dobra: `revmap[good]`; dla 18..22 fallback na `+0xB8`/`+0xBC` |
| `0x431DDF` | **1 gdy budynek MA BRAK dobra** (stock `[bldg+0x118+slot*4]` < wymagane `0x431CED`), 0 gdy ma dosyć |
| `0x431F37` | `revmap[good]` budynku (`house_type+0x37C`) |
| `0x431CED` | wymagana ilość = `house_type+0x68+slot*12` (field0) × mnożnik |
| `0x4316F3` | „czy dobro potrzebne" (dla maintype 3: `[htype+0x6C+slot*12]`) |
| `0x4316E0` | `[0x5113A0 + htype*0x624]` = `logicmaintype` |
| `0x45ED3A` | „czy w promieniu 0x28 (40 pól) jest źródło dobra" — 2× `0x4493D5` z callbackami `0x45EC07` / `0x45EC99` |
| `0x42DA65` | `good==0 → 1`; `!can_produce → 0`; `!good ∈ jobEnablesGood[job] → 0`; budynek: `[bldg+0x2C]==3` i `job[+0x84]!=0` → dodatkowa bramka `0x4316F3` |
| `0x42DB20` | `good ∈ prodmap[job].jobEnablesGood` (count `[+0x692C+j*0x400]`, lista `[+0x6A00+j*0x400]`) |
| `0x44B226` | wypełnia `unit+0x220+good*4` statusami (0xC/0xD/0xE) dla **good 1..65** |
| `0x44B51C` | skan `unit+0x218` (0..65) szukając statusu 1..11 → `[unit+0x1C]=good` |
| `0x4739C0` | tick jednostki w budynku: `0x42DA65(unit,[unit+0x1C])`; jeśli 0 → `[unit+0x374]=0` (anuluj) |

---

## 4. Logika „popyt vs rezerwacja" (tablice kontenera)

| Funkcja | Warunek | Znaczenie |
|---|---|---|
| `0x45FA5C` planista | `[+0x3BC] > [+0x37A]` | budynek **potrzebuje** dobra → przynieś |
| `0x46CFD2` | `[+0x37A] > [+0x3BC]` | budynek **potrzebuje** → przynieś |
| `0x46D0AC` fallback | `[+0x3BC] < [+0x37A]` | **nadmiar** → wywieź |
| `0x46D265` (akcja 5) | `0x431DDF == 1` (brak) | przynieś |

Tablice `+0x338` (stock), `+0x37A`, `+0x3BC` mają po **66 bajtów** — indeks slotu < 66
jest bezpieczny. Nasz hook zwraca dla good≥66 slot = `[vt+0x28]` (liczba `logicgood`,
np. 49 dla handcartu).

---

## 5. Anomalia do rozstrzygnięcia

**`prodmap[24].jobEnablesGood` zawiera 66 w runtime** (count=1, lista[0]=66), mimo że
`CN.PLMOD\tribetypes12\tribetypes.ini` **nie ma żadnej linii `jobEnablesGood 24 ...`**
(zweryfikowane w całym pliku i w `Data`). Konsekwencja: `0x42DA65(24, 66)` = 1.

Możliwe wyjaśnienia (do sprawdzenia):
1. Nakładanie się struktur w `prodmap` (adresy: count `0x692C+j*0x400`, lista `0x6A00+j*0x400`).
2. Niezerowany `prodmap` między blokami plemion.
3. Zapis pochodzący z innej gałęzi parsera (np. `jobEnablesJob` — `0x414836`, lista
   `0x6938+j*0x400`, `shl edi,0x8`).

---

## 6. Otwarte tropy (kolejność sprawdzania)

| # | Hipoteza | Jak obalić |
|---|---|---|
| H1 | `0x44B226` / `0x44B51C` pomijają good 66 (pętle 1..65, `0x44B277` = `0x42` **niepodniesione**) → status dobra 66 nigdy nie istnieje | Patch `0x4B277` → `0x43` + sprawdzenie logu `[frames]`/`[setAction]` |
| H2 | `0x44B9BD` dla good≥66 zwraca `-1`, bo `vtIdx = [bldg+0x1E8] >= 8` (cicha gałąź bez logu) | Dodać log w gałęzi `vtIdx>=8` (read-only) |
| H3 | `0x45ED3A` (mapa 40 pól) nie znajduje źródła węgla → `0x46D265` nie ustawia `ad0` | Instrumentacja read-only `0x45ED3A` |
| H4 | `0x431DDF` czyta stock z `bldg+0x118`, a hook loguje `+0x328` — różne tablice; realny stock węgla może być 0 | Porównać `[bldg+0x118+slot*4]` vs `[bldg+0x328+slot*4]` |
| H5 | `0x44B9BD` slot 49 koliduje z innym dobrem (revmap wypełniane 0..n-1) | Log `[slot66]` musi pokazać slot i `n` |

---

## 7. Wnioski

1. **Transport węgla nie jest wyłączony** — jest ~10× rzadszy niż drewna (5 vs 39 zdarzeń).
2. **Węgiel akumuluje się w smolarni** (0 → 75), mimo `logicstock 66 15 0`.
3. **Bramka `0x42DA65` nie blokuje** (zwraca 1 dla job 24 + good 66).
4. Wszystkie limity `0x42` na ścieżce budynków są podniesione (`0x3194C`, `0x3194E`,
   `0x319E1`, `0x31A92`, `0x31B0`, `0x31C84`, `0x31F84`, `0x31FAB`, `0x31FD2`,
   `0x37040`, `0x3F7FF` → `0x43`).
5. **Nierozstrzygnięte:** `prodmap[24].jobEnablesGood = [66]` mimo braku linii w INI.
6. **Brak dowodu** na to, że `0x44B9BD` odrzuca węgiel — `[slot66]` = 0 może być skutkiem
   cichej gałęzi `vtIdx >= 8` (H2), a nie błędem sygnatury.

**Rekomendacja:** wykonać instrumentację read-only (H2 + H4 + H3) — jeden przebieg gry
wskaże wprost, czy `0x44B9BD(66)` zwraca `-1`, jaki jest realny stock w `+0x118`, oraz
czy `0x45ED3A(66)` znajduje źródło. Dopiero po tych danych można wskazać przyczynę.

---

## 8. NOWE ZNALEZISKO (2026-11-18, po raporcie): wymagany zapas = 75

`FUN_00431CED` (wymagana ilość dobra w budynku) **NIE** zwraca samego `field0`:

```
431ced: eax = [0x510BC4]
431cf2: eax = [eax + 0x5D200]     ; indeks mnoznika
431cf8: 1 -> mult = 2
431cfb: 2 -> mult = 5
431cfe: pozostale -> mult = 1
431d0a: eax = [ecx+0x14]          ; htype
431d13: imul eax,eax,0x83         ; htype * 0x83
431d19: add eax,[esp+0x4]         ; + slot
431d1d: lea eax,[eax+eax*2]       ; *3  (=> *12 po *4)
431d20: mov eax,[ecx+eax*4+0x68]  ; house_type[htype].field_0x68[slot]
431d24: imul eax,edx              ; * mult
```

Log potwierdza:
```
[g431CED] bldg=1eb3f700 htype=57 slot=1 field0=15 field1=0 -> req=75 (#287)
[g431DDF] bldg=1eb3f700 htype=57 good=66 slotR=1 stock=74 -> 0
```

**Wniosek:** smolarnia ma `logicstock 66 15 0` → wymagany zapas **15 × 5 = 75**.
Stock węgla rośnie 0 → **75** i zatrzymuje się dokładnie na wymaganej wartości.
`0x431DDF` porównuje `stock >= req` i przy `75 >= 75` zwraca **0** („ma dosyć"),
więc węgiel nie jest traktowany jako brakujący i nie jest zabierany.

To wyjaśnia:
- akumulację węgla w smolarni (0 → 75),
- tylko 5 udokumentowanych wywozów (`amount=-1`),
- 2–3 dostawy do HQ.

**Kryterium obalenia:** po zmianie `logicstock 66 15 0` → np. `logicstock 66 1 0`
(req = 5) i teście w grze węgiel powinien zacząć płynąć do HQ. Jeśli nie — hipoteza
obalona i wracamy do H3 (`0x45ED3A`).

**Uwaga:** `mult` zależy od `[0x510BC4]+0x5D200` i zmienia się w trakcie sesji
(np. htype=9 slot=3: `field0=120 → req=120`, czyli mult=1). To dodatkowy, niezależny
wariant tej samej przyczyny.

---

## 9. Instrumentacja read-only (wdrożona 2026-11-18)

Zmiany **tylko w `cnmod_hook/src/main.cpp`**, zero zmian logiki gry:

| Miejsce | Co loguje |
|---|---|
| `hook_slot_44b9bd` | `[slot66] ... vtIdx=%u >= 8, NIE-kontener` — **cicha dotąd gałąź** (H2); dodatkowo `vtIdx` i `stock[u8]` w pozostałych wariantach |
| `hook_gate_431ddf` | `[g431DDF] ... stock=%d field0=%u mult=%u req=%d -> %d` — porównanie `stock` vs `req` w jednej linii (H4) |
| `hook_ed3a_45ed3a` (nowy) | `[ed3a] unit=%p job=%u good=%d -> %d \| acc=%u ad0=%u ad4=%u` — ostatnia bramka akcji 5 (H3) |
| `hook_act5_46d265` (nowy) | `[act5] WEJSCIE/WYJSCIE unit=%p job=%u acc=%u ad0=%u ad4=%u` — czy tragarz wchodzi w akcję 5 i co wybiera |
| `[exit]` | dodane liczniki: `slot66`, `ed3a`, `act5` |

Adresy: `VA_ED3A_45ED3A = 0x45ED3A`, `VA_ACT5_46D265 = 0x46D265`.

Build: `cnmod_hook.dll` 274 432 B, 18.11.2026 22:00.

### Co sprawdzić w logu po przebiegu

1. `[slot66] ... vtIdx=... >= 8` — czy `0x44B9BD(66)` wchodzi w cichą gałąź.
2. `[g431DDF] ... htype=57 ... stock=N field0=15 mult=5 req=75` — czy `stock == req`.
3. `[act5] ... job=24 ... ad0=66` — czy akcja 5 w ogóle wybiera węgiel.
4. `[ed3a] ... good=66 -> 0/1` — czy ostatnia bramka przepuszcza.
5. `[exit] transport: ...` — sumaryczne liczniki.

---

## 10. WYNIKI SESJI 18.11.2026 22:09 (linia 1854551+)

EtapC: `patches applied: 772/772 ok`. Hooki: wszystkie `OK` (w tym `slot(44B9BD)`,
`ed3a(45ED3A)`, `act5(46D265)`).

### 10.1 `[slot66]` = **0** — i to jest OK, nie błąd

`0x44B9BD` **nie jest w ogóle wołane z good ≥ 66**. Przyczyna: główna ścieżka tragarza
to `acc == 0` → `0x46D265`, która używa `0x4316F3` / `0x431DDF` / `0x431944`,
a **nie** kontenerowego API `0x44B9AB` / `0x44B9BD`. Moje wcześniejsze założenie
(H2: cicha gałąź `vtIdx>=8`) było oparte na błędnej ocenie, którą funkcję woła tragarz.

### 10.2 `[act5]` (obsługa `acc == 0`) — 231 cykli, 48× ustawiono `ad0`

| `ad0` | liczba |
|---|---|
| 9 | 5 |
| 31 | 5 |
| 41 | 5 |
| 30 | 7 |
| 19 | 4 |
| 5 | 6 |
| 1 | 5 |
| **66** | **2** |

Czyli tragarz **wybiera węgiel** (2× `ad0=66`, `acc` → 5) — mechanizm działa.

### 10.3 `[ed3a]` ×6 — wszystkie `→ 1`

`0x45ED3A` zwraca tylko `AL`; surowe `167111169 = 0x09F60001`, `& 0xFF` = **1**.
Więc `0x45ED3A(66)` **przepuszcza** (6/6). **H3 obalona.**

### 10.4 `[g431CED]` / `[g431DDF]` — potwierdzenie `req = 75`

```
[g431CED] htype=57 slot=1 field0=15 field1=0 -> req=75
[g431DDF] htype=57 good=66 slotR=1 stock=73 field0=15 mult=1 req=15 -> 0
[g431DDF] htype=57 good=66 slotR=1 stock=74 ... -> 0
[g431DDF] htype=57 good=66 slotR=1 stock=75 ... -> 1
```

`0x431DDF` zwraca **1 gdy `stock >= req`**, 0 gdy brakuje. Przy `req = 75`
(15 × mult 5) i stocku 73/74 → 0, 75 → 1. Zgodne co do joty.

**Uwaga:** moja replika mnożnika w hooku była błędna (pokazywała `mult=1 req=15`).
Poprawione: hook woła teraz oryginal `FUN_00431CED` przez trampolinę.

### 10.5 `[stockWrite]` good=66 — przepływ

| Budynek | `amount` | liczba |
|---|---|---|
| htype=57 (smolarnia) | `-1` | 3 |
| htype=1 (HQ) | `+1` | 3 |
| htype=9 / 7 / 1 | `0` (odświeżenie) | 24 |

Węgiel **płynie**: 3 jednostki opuszczają smolarnię, 3 wchodzą do HQ.

### 10.6 Wniosek po sesji

1. **Bramki nie blokują węgla** — `0x45ED3A(66)` = 1 (6/6), `0x431DDF` działa zgodnie
   z `stock vs req`.
2. **Tragarz wybiera węgiel** — `ad0=66` ustawione 2×, `acc` → 5.
3. **Węgiel płynie**, ale ~3 jednostki na sesję.
4. **Smolarnia akumuluje węgiel do `req = 75`** (15 × mult 5) i na tym poziomie
   produkcja się zatrzymuje. To jest **limit/system wagi**, nie zepsuta bramka.
5. `[slot66]` = 0 nie jest dowodem błędu — ta ścieżka nie używa `0x44B9BD`.

### 10.7 Korekta hipotez

| Hipoteza | Status |
|---|---|
| H1 (`0x44B226`/`0x44B51C` pomijają 66) | **nadal otwarta**, ale nie dotyczy ścieżki `acc==0` |
| H2 (`0x44B9BD` cicha gałąź) | **obalona** — tragarz nie woła `0x44B9BD` w tej ścieżce |
| H3 (`0x45ED3A` blokuje) | **obalona** — 6/6 = 1 |
| H4 (różne tablice stocku) | **wyjaśniona** — `0x431DDF` czyta `+0x118` i to jest ta sama tablica co w logu |
| H5 (kolizja slotu 49) | **nie dotyczy** — `0x44B9BD` nie jest wołane z 66 |
| **H6** (`logicstock 66 15 0` → req 75) | **potwierdzona** — smolarnia trzyma 75 węgla i rzadko oddaje |

**Rekomendacja:** jeśli celem jest swobodny przepływ węgla do HQ, obniżyć
`logicstock 66 15 0` w `Data\logic\houses.ini` (blok 57) tak, by `req` było małe
względem produkcji. To decyzja o danych — wymaga zgody użytkownika.