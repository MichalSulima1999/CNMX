# RE-ANALYSIS-PART96-2026-10-27-HQ-WĘGIEL-PROBLEM-4.md

## Problem
Węgiel (dobro 66) nadal nie pojawia się w magazynie Kwatery Głównej (HQ), pomimo:
- Zmiany flagi `logicstock 66 150 0` → `150 1` w `CN.PLMOD/types/houses.ini` (linia 58) i `Data/logic/houses.ini` (linia 59)
- Restartu gry
- Usunięcia hooka goodcategories.ini
- Odbudowania cnmod_hook.dll

## 1. Analiza kodu

### FUN_004a693b (panel budynku) — tab 5 (magazyn)
Dla węgla (good 66):
- `iVar7 = 66`
- `66 < 0x38` → po patchu `66 < 0x43` → true (przechodzi)
- `FUN_00431a83` → zwraca 0.0 (wynik odrzucony)
- `*local_c` = flaga = 1 (po zmianie)
- `1 == 0` → false → rysuj

Więc węgiel POWINIEN być rysowany. Ale użytkownik mówi że nie jest.

### FUN_004a60a2 (konstruktor panelu budynku)
- Tab 5 (0x75) jest ustawiana na 1 TYLKO gdy:
  - Budynek jest null, LUB
  - Typ budynku == 0x27 (39)
- HQ ma typ 1, nie 0x27. Więc tab 5 NIE jest włączana dla HQ w tym kodzie.
- ALE: użytkownik mówi "W HQ są kategorie surowców" — HQ ma kategorie surowców.

### Możliwe przyczyny
1. HQ używa innego konstruktora panelu (nie FUN_004a60a2)
2. Tab 5 jest włączany przez inną funkcję
3. HQ używa innej funkcji do wyświetlania magazynu
4. Inny filtr blokuje węgiel

## 2. Co zostało zrobione
- Flaga logicstock 66 zmieniona na 1 w obu plikach houses.ini
- 4 patche JE/JNE cofnięte
- Hook goodcategories.ini usunięty z cnmod_hook
- EtapC.dll i cnmod_hook.dll odbudowane
- Gra uruchomiona przez modlauncher.exe — węgiel nadal nie pojawia się w HQ

## 3. Następne kroki
1. Znaleźć który konstruktor panelu jest używany dla HQ (logictype 1)
2. Sprawdzić czy HQ ma włączoną zakładkę magazynu
3. Znaleźć jak goods są filtrowane po kategorii w HQ
4. Zaimplementować rozwiązanie

## 4. Pliki do analizy
- `.ai/re_out_batch10/functions/0x4a60a2.c` — konstruktor panelu budynku
- `.ai/re_out_batch10/functions/0x4a693b.c` — renderer panelu budynku
- `.ai/re_out_batch10/functions/0x4a9a4f.c` — renderer okna domu
- `.ai/re_out_batch7/functions/0x4b0fba.c` — tworzenie przycisków kategorii
- `CN.PLMOD/types/houses.ini` — dane budynków
