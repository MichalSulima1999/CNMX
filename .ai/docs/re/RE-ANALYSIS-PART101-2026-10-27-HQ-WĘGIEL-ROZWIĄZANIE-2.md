# RE-ANALYSIS-PART101-2026-10-27-HQ-WĘGIEL-ROZWIĄZANIE-2.md

## Problem
Węgiel (dobro 66) nie pojawiał się w magazynie Kwatery Głównej (HQ), pomimo zmiany flagi logicstock 66 z 0 na 1.

## Root cause
Funkcja `FUN_004a82bb` (0x4a82bb) wypełnia tablicę goods dla kategorii w HQ. Pętla na linii 103 sprawdza tylko goods 1-55 (`iVar6 < 0x38`), więc goods 56-66 (w tym węgiel) nie są przypisywane do żadnej kategorii.

## Rozwiązanie
Dodano patch w `etapa_gen/patches_ext.h` na adres 0x000A8357, zmieniający `0x38` na `0x43`, żeby goods 56-66 były sprawdzane i przypisywane do kategorii.

## Zmiany
- `etapa_gen/patches_ext.h`: dodano patch `{ 0x000A8357, 0, 1, { 0x43, ... }, "..." }`
- `EtapC.dll` odbudowane i skopiowane do root

## Weryfikacja
Uruchom grę przez modlauncher.exe i sprawdź, czy węgiel pojawia się w HQ w kategorii "Surowce".
","path">
G:\Games\CnMod 1.2\.ai\docs\re\RE-ANALYSIS-PART101-2026-10-27-HQ-WĘGIEL-ROZWIĄZANIE-2.md