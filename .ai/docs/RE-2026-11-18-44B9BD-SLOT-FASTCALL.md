# RE 2026-11-18 — 0x44B9BD (slot dobra w kontenerze) — sygnatura i helpery

**Status:** notatka referencyjna (nie root cause, nie patch). Zapisaną, aby w przyszłości nie analizować tych funkcji na nowo.

## 1. 0x4374F0 — FnVtGetRaw(self)

```
  4374f0: mov eax,DWORD PTR [ecx+0x1e8]   ; eax = vtIndex (unit+0x1E8 / container+0x1E8)
  4374f6: imul eax,eax,0x1dc              ; eax *= 0x1DC (stride rekordu vehicletypes)
  4374fc: add eax,DWORD PTR ds:0x511310   ; eax += baza tablicy vehicletypes
  437502: ret
```

- Konwencja: `__thiscall`, `this` = `ecx`, **zero argumentów na stosie**, zwraca `char* vt`.
- Rekord `vehicletypes` = `[vtIndex * 0x1DC + 0x511310]`, pola:
  - `+0x28` = liczba wpisów `logicgood` (używana przez nasz hook jako `n`)
  - `+0x78 + good*4` = `revmap[good]` (slot dobra, oryginał `0x44B9BD`)
  - `+0x180` = `passengerslots` (fallback gdy `revmap[good] == -1` i good ∈ {0x12,0x13,0x14,0x15,0x16})
  - `+0xB8` / `+0xBC` = alternatywne pola dla dobrych 18/19/20/21/22
- **Bezpieczne do wywołania z detouru** — nie modyfikuje stanu, tylko odczytuje.

## 2. 0x44B9BD — oryginał (slot dobra)

```
  44b9bd: call 0x4374f0                 ; eax = vt
  44b9c2: mov ecx,DWORD PTR [esp+0x4]   ; ecx = good  (ARGUMENT NA STOSIE!)
  44b9c6: mov edx,DWORD PTR [eax+ecx*4+0x78]   ; edx = revmap[good]
  44b9ca: cmp edx,0xffffffff
  44b9cd: jne 0x44b9f8                  ; jeśli revmap[good] != -1 -> zwróć edx
  ; revmap[good] == -1:
  44b9cf: cmp ecx,0x12                  ; good == 18?
  44b9d2: je 0x44b9f0                   ;   -> eax = [eax+0xB8]
  44b9d4: cmp ecx,0x13                  ; good == 19?
  44b9d7: je 0x44b9f0
  44b9d9: cmp ecx,0x15                  ; good == 21?
  44b9dc: je 0x44b9f0
  44b9de: cmp ecx,0x16                  ; good == 22?
  44b9e1: je 0x44b9f0
  44b9e3: cmp ecx,0x14                  ; good == 20?
  44b9e6: jne 0x44b9f8                  ;   -> eax = edx (-1)
  44b9e8: mov eax,DWORD PTR [eax+0xBC]  ;   -> eax = [eax+0xBC]
  44b9ee: jmp 0x44b9fa
  44b9f0: mov eax,DWORD PTR [eax+0xB8]
  44b9f6: jmp 0x44b9fa
  44b9f8: mov eax,edx                   ; eax = -1 (lub revmap[good])
  44b9fa: ret 0x4
```

- Konwencja: **`__thiscall(self)`**, `good` przekazywany **na stosie** (`[esp+4]`), nie w rejestrze.
- Zwraca: slot (`revmap[good]`), `-1` jeśli brak slotu, lub pole `+0xB8/+0xBC` dla dobrych 18–22.
- `ret 0x4` — sprząta `good` ze stosu po stronie wywoływanej (callee cleanup), typowe dla `__thiscall`/`__stdcall` z argumentami.

## 3. Nasz detour `hook_slot_44b9bd` — potencjalna niezgodność konwencji

Zadeklarowany w `cnmod_hook/src/main.cpp:1861` jako:

```cpp
static int32_t __fastcall hook_slot_44b9bd(void* self, void* edx, int32_t good)
```

- `__fastcall`: arg1 (`self`) → `ECX`, arg2 (`edx`) → `EDX`, arg3 (`good`) → **stos**.
- Oryginał `0x44B9BD`: `__thiscall(self)`, `good` na stosie.

**Problem:** gdy MinHook przechwytuje `call 0x44B9BD` z oryginalnego kodu (`push good; mov ecx,self; call`), na wejściu do detouru na stosie leży `good` (bez adresu powrotu, bo MinHook używa jmp/trampoliny, nie call). W konwencji `__fastcall` trzeci argument powinien być na stosie **nad adresem powrotu** (`[ESP+4]` po `call`), ale skoro nie ma adresu powrotu, `good` leży pod `[ESP]`, nie `[ESP+4]`.

Czytając `good` z nieprawidłowego offsetu na stosie, detour może widzieć **śmieć zamiast prawdziwego dobra** — co wyjaśnia brak `[slot66]` w logu mimo że planista iteruje do good=66.

**To jest hipoteza do weryfikacji**, nie potwierdzony fakt. Jeśli się potwierdzi, naprawa to zmiana sygnatury detouru na `__thiscall(void* self, int32_t good)` lub odczyt `good` z `[ESP]` zamiast przez parametr.

**Uwaga poboczna:** nazwa parametru `void* edx` jest myląca — w rzeczywistości `good` nie jest w `edx`, tylko na stosie.

## 4. Helpery kontenera (otaczające 0x44B9BD)

| Adres | Nazwa | Rola |
|---|---|---|
| `0x44B9AB` | `slot != -1` | wrapper: wywołuje `0x44B9BD(good)`, testuje `al != 0` |
| `0x44B8BC` | rezerwacja | `movzx eax, BYTE [eax+esi+0x3BC]` po `0x44B9BD` |
| `0x44B746` | popyt | `movzx eax, BYTE [eax+esi+0x37A]` po `0x44B9BD` |
| `0x44B67B` | suma stock | suma `+0x338[0..n)` |
| `0x44B6A3` / `0x44B7B5` | dodaj stock | woła `0x44B910` (`stockWrite`) |
| `0x44B83D` | suma rezerwacji | suma `+0x3BC[0..n)` |

Tablice `+0x338`, `+0x37A`, `+0x3BC` mają **po 66 bajtów** — indeks slotu < 66 jest bezpieczny.

## 5. Planista tragarza `0x45FA5C` (stan 0 → wybór dobra)

```
  45fa7a: mov esi,[esi+0xB48]          ; esi = container indeks
  45fa80: imul esi,esi,0x54C
  45fa86: add esi,ds:0x510BE0           ; esi = &kontener
  45fa8e: call 0x44B660                 ; suma stock (czy container ma cokolwiek?)
  45fa93: test al,al
  45fa95: jne 0x45FC13                  ; jeśli ma stock -> skip (już coś niesie?)
  45fa9b: xor edi,edi                   ; edi = good = 0
  45fa9d: mov [ebp-0x4],edi             ; [ebp-0x4] = offset w goodtypes (0)
  45faa1: push edi                      ; good
  45faa2: mov ecx,esi                   ; self = container
  45faa4: call 0x44B9AB                 ; slot != -1 dla good?
  45faab: je 0x45faef                   ; jeśli slot == -1 -> pomiń dobry
  45faad: push edi                      ; good
  45fab0: call 0x44B8BC                 ; rezerwacja[slot]
  45fab8: mov ebx,eax                   ; ebx = rezerwacja
  45faba: call 0x44B746                 ; popyt[slot]
  45fabf: cmp ebx,eax                   ; rezerwacja <= popyt?
  45fac1: jbe 0x45faef                  ; jeśli nie -> pomiń
  45facc: mov [ebp+ecx*4-0x2A0],edi     ; zapisz good do listy kandydatów
  45fae9: inc [ebp-0x4]                 ; kolejny indeks goodtypes
  45faef: add [ebp-0x4],0xD0            ; przesuń offset o sizeof(goodtype) = 208
  45faf6: inc edi                       ; good++
  45faf7: cmp [ebp-0x4],0x35A0          ; granica (patch: 0x3670 -> 67 rekordów)
  45fafe: jl 0x45faa1
```

- Iteruje po `goodtypes` (0..granica), dla każdego dobra woła `0x44B9AB(good)` → wewnętrznie `0x44B9BD(good)`.
- Dla good=66 (po naszym patchu planisty `0x35A0→0x3670`) powinno być wołane `hook_slot_44b9bd(66)`.
- Jeśli `slot != -1` i `rezerwacja < popyt`, dobry trafia na listę kandydatów tragarza.

## 6. `0x475860` — gałąź tragarza `sel == 0x41`

```
  475821: mov eax,[edi+0xAD0]           ; edi = tragarz, [edi+0xAD0] = wybrane dobro
  475827: cmp eax,ebx                   ; ebx = 0
  475829: je 0x475832                   ; jeśli ad0 == 0 -> szukaj nowego dobra
  47582b: mov esi,eax                   ; ad0 = wybrane dobro
  47582d: jmp 0x475970                  ; idź do dostawy/produkcji
  475832: ...                           ; szukanie nowego dobra (call 0x46073E itd.)
  47585B: push [ebp-0xC]                ; ilość
  47585E: mov ecx,edi
  475860: call 0x42DA65                 ; gate: can_produce[good] && good ∈ jobEnablesGood[job]
```

- `0x475860` woła bramkę `0x42DA65` — to jest `can_produce[good] && good ∈ lista B prodmap` (wypełniana wyłącznie przez `jobEnablesGood`).
- Job 24 nie ma linii `jobEnablesGood` → `al=0` dla good=66 → tragarz nie podejmuje transportu węgla.
- Job 56 ma `jobEnablesGood 56 66` → `al=1` → działa.

## 7. Wnioski i co można pominąć w przyszłej analizie

**Funkcje, które są ZDEKODOWANE i nie wymagają ponownej analizy:**

1. `0x4374F0` — `FnVtGetRaw`, czysty odczyt rekordu `vehicletypes`, bezpieczny.
2. `0x44B9BD` — oryginał slotu, `__thiscall(self)`, `good` na stosie.
3. `0x44B9AB` / `0x44B8BC` / `0x44B746` — helpery kontenera (slot/rezerwacja/popyt).
4. `0x44B660` / `0x44B67B` / `0x44B6A3` / `0x44B7B5` / `0x44B83D` — operacje na stocku kontenera.
5. `0x45FA5C` — planista tragarza, iteruje goodtypes, woła `0x44B9AB`.
6. `0x475860` — gałąź `sel==0x41`, woła `0x42DA65` (gate produkcji).
7. `0x42DA65` / `0x42DB20` — bramka `can_produce && jobEnablesGood`.

**Otwarte pytania (do weryfikacji, nie do zgadywania):**

1. Czy `hook_slot_44b9bd` w ogóle widzi `good=66` (hipoteza: nieprawidłowy odczyt ze stosu przez `__fastcall`)?
2. Czy planista `0x45FA5C` dochodzi do good=66 (po patchu `0x35A0→0x3670`)?
3. Czy kontenery (HQ htype=1, smolarnia htype=57) mają `vtIdx < 8` w naszym hooku (czy przechodzą przez zabezpieczenie `vtIdx >= 8 → return -1`)?

**Pliki źródłowe:** `cnmod_hook/src/main.cpp` (hook_slot_44b9bd: 1861–1893, instalacja: 1976), `etapc/etapa_gen/patches_ext.h` (wpisy 848, 849, 922–925, 924 planista).