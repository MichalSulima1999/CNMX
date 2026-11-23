# HANDOFF-2026-10-28-fix-crash-ladowania-zapisu.md

## Stan
Crash `AV: READ @ 0x00000000` przy ładowaniu zapisu gry — naprawiony przez hook w cnmod_hook.dll na `FUN_004a15ce (0x4A15CE)` z null-checkiem na `DAT_005116d4`.

## Co było przyczyną
Funkcja `FUN_004a15ce` (wywoływana z głównego cyklu gry `FUN_00402471`):
```
0x4a15ce: CALL 0x00405a79     ; czy gra w toku?
0x4a15d3: TEST AL, AL
0x4a15d5: JZ 0x004a15da       ; jeśli nie w toku (np. przy ladowaniu zapisu) ->
0x4a15da: MOV EAX, [0x005116d4]   ; EAX = DAT_005116d4 = NULL (0x00000000)
0x4a15df: CMP byte ptr [EAX], 0x0  ; <-- CRASH: odczyt z adresu 0x0
```
Przy ładowaniu zapisu `FUN_00405a79()` zwraca `false` (gra nie jest jeszcze w pełni uruchomiona), a globalna zmienna `DAT_005116d4` jest `NULL`. Oryginalny kod próbuje odczytać `*EAX` gdzie `EAX = 0` → Access Violation.

## Co zostało zrobione
- `cnmod_hook/src/main.cpp`:
  - Dodano `VA_FUN_4A15CE = 0x4A15CE`
  - Dodano `hook_fun_4a15ce()` — detour z null-checkiem:
    - Wywołuje `FUN_00405a79()`; jeśli `true` → zwraca `true` (jak oryginał)
    - Jeśli `false` → sprawdza `DAT_005116d4`; jeśli `NULL` → zwraca `false` (bez crashu)
    - W przeciwnym razie → wywołuje oryginalny `FUN_004a15ce` przez trampolinę MinHook
  - Zarejestrowano hook w `install_hooks()` jako `"fun4a15ce(4A15CE)"`
- `cnmod_hook.dll` odbudowane i skopiowane do roota gry

## Zmiany w plikach
- `cnmod_hook/src/main.cpp` — dodany hook `hook_fun_4a15ce` + rejestracja
- `cnmod_hook.dll` — odbudowane

## Kryteria akceptacji
- Gra ładuje zapis bez crashu `AV: READ @ 0x00000000` na `0x4A15DF`
- `logs/cnmod_hook.log` zawiera komunikat `[fun4a15ce] DAT_005116d4 == NULL, zwracam false` przy próbie ładowania (jeśli DAT nadal NULL)
- W normalnymaniu (gra w toku, DAT != NULL) zachowanie jest identyczne z oryginałem

## Następny krok
Użytkownik testuje w grze. Jeśli crash zniknął, można zamknąć temat i wpisać w INDEX.md.
