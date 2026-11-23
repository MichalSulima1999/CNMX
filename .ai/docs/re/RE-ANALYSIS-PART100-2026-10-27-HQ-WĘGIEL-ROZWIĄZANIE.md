# RE-ANALYSIS-PART100-2026-10-27-HQ-WĘGIEL-ROZWIĄZANIE.md

## Problem
Węgiel (dobro 66) nie pojawiał się w magazynie Kwatery Głównej (HQ), pomimo zmiany flagi logicstock 66 z 0 na 1.

## Root cause
Funkcja `FUN_0045CBBE` (0x45CBBE) kategoryzuje dobra. Zwraca kategorię (0-5) na podstawie good ID:
- Goods 56-66 (0x38-0x42) trafiały do `return 0` (kategoria 0 = "Żywność") zamiast kategorii 2 ("Surowce")
- Patch 677 zmieniał warunek `0x37 < param_1` na `0x43 < param_1`, co sprawiało, że goods 56-66 trafiały do `return 5` ("Różne") zamiast 0

Węgiel powinien być w kategorii "Surowce" (kategoria 2), a nie "Żywność" (0) ani "Różne" (5).

## Rozwiązanie
Dodano hook `hook_categorize` w `cnmod_hook.dll`, który dla good 66 zwraca 2 ("Surowce") zamiast wyniku oryginalnej funkcji.

## Zmiany
- `cnmod_hook/src/main.cpp`: dodano VA_CATEGORIZE, typedef FnCategorize, o_categorize, hook_categorize, install_one
- `cnmod_hook.dll` odbudowane i skopiowane do root

## Weryfikacja
Uruchom grę przez modlauncher.exe i sprawdź, czy węgiel pojawia się w HQ w kategorii "Surowce".
","path":"G:\\Games\\CnMod 1.2\\.ai\\docs\\re\\RE-ANALYSIS-PART100-2026-10-27-HQ-WĘGIEL-ROZWIĄZANIE.md