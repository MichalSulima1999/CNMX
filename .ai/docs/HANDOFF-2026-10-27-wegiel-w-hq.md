# HANDOFF-2026-10-27-wegiel-w-hq.md

## Stan
Węgiel (dobro 66) widoczny w HQ w kategorii "Materiały budowlane". Crash naprawiony.

## Co zostało zrobione
- Hook `hook_catbuild` w cnmod_hook.dll dodaje węgiel (66) do listy goods dla kategorii 2 (Surowce) w HQ
- Hook `hook_categorize` zwraca 2 dla węgla (kategoria "Surowce")
- Patch 0xA8357 cofnięty (przepełnienie tablicy)
- EtapC.dll odbudowane bez patcha 0xA8357

## Otwarte
- Konfiguracja kategorii przez ini (modder może dodać nowy surowiec i przypisać do kategorii)
- Węgiel jest w "Materiały budowlane" zamiast "Surowce" — hook kategoryzacji (FUN_0045CBBE) nie jest wywoływany, więc kategoria zwracana przez hook nie jest używana
- Tab 5 (magazyn) w HQ nie jest włączona — węgiel widoczny tylko w tab 4 (kategorie)

## Następny krok
Zaimplementować konfigurację kategorii przez ini, żeby modder mógł dodać nowy surowiec i przypisać do kategorii bez modyfikacji kodu.

**Uwaga:** Po dodaniu możliwości konfiguracji przez ini, należy usunąć ostatni patch (hook_catbuild w cnmod_hook.dll), bo będzie duplikatem logiki — hook dodaje węgiel do kategorii "Surowce" statycznie, a ini powinno to robić dynamicznie.
","path">
G:\Games\CnMod 1.2\.ai\docs\HANDOFF-2026-10-27-wegiel-w-hq.md