# RE-ANALYSIS-PART93-2026-10-27-HQ-WĘGIEL-PROBLEM.md

## Problem
Węgiel (dobro 66) nie pojawia się w magazynie Kwatery Głównej (HQ), pomimo:
- Zmiany flagi `logicstock 66 150 0` → `150 1` w `CN.PLMOD/types/houses.ini` (linia 58) i `Data/logic/houses.ini` (linia 59)
- Restartu gry

## 1. Analiza kodu

### FUN_004a693b (panel budynku) — tab 5 (magazyn)
```c
if (*(int *)(local_24 + 0x60) != 0) {  // if stock has entries
    local_c = (byte *)(local_24 + 0x6c);  // first entry
    do {
        iVar7 = *(int *)(local_c + -8);  // good ID
        if (iVar7 < 0x38) {  // filter: good < 56 (patched to 0x42 = 66)
            // ... check house type
            FUN_00431a83(this_00, iVar7, cVar2);  // get amount (result discarded)
            if (*local_c == 0) {  // if flag == 0
                local_20 = local_20 + 0x12;  // skip (don't draw)
            } else {
                // draw icon + name
            }
        }
        local_c = local_c + 0xc;  // next entry (12 bytes)
    } while (local_8 < *(uint **)(local_24 + 0x60));  // while more entries
}
```

Dla węgla (good 66):
- `iVar7 = 66`
- `66 < 0x38` → po patchu `66 < 0x43` → true (przechodzi)
- `FUN_00431a83` → zwraca 0.0 (wynik odrzucony)
- `*local_c` = flaga = 1 (po zmianie)
- `1 == 0` → false → rysuj

Więc węgiel POWINIEN być rysowany. Ale użytkownik mówi że nie jest.

### Możliwe przyczyny

1. **HQ nie używa FUN_004a693b** — może HQ używa innej funkcji
2. **Tab 5 nie jest włączony dla HQ** — flaga 0x75 może nie być ustawiona
3. **Gra czyta z innego pliku** — może czyta z Data/logic/houses.ini
4. **Inny filtr** — może jest inny warunek który blokuje węgiel

### Sprawdzenie: czy HQ używa FUN_004a693b?

FUN_004a693b jest wywoływana TYLKO z FUN_004a60a2 (konstruktor panelu budynku). HQ może używać innego konstruktora.

Konstruktory paneli budynków:
- FUN_004a50ec (PTR_FUN_004f6xxx)
- FUN_004a60a2 (PTR_FUN_004f6470) — wywołuje FUN_004a693b
- FUN_004a8851 (PTR_FUN_004f6718)
- FUN_004aa849 (PTR_FUN_004f6a98)
- FUN_004adf5e
- FUN_004aef9b
- FUN_004b074d
- FUN_004b0bc7

HQ (logictype 1) może używać jednego z tych konstruktorów. Jeśli nie FUN_004a60a2, to FUN_004a693b nie jest wywoływana dla HQ.

### Sprawdzenie: czy gra czyta z Data/logic/houses.ini?

Z analizy: gra czyta `cn.plmod\types\houses.ini` (RVA 0x10055C). Nie ma innych referencji do `Data/logic/houses.ini` w dekompilacji.

### Sprawdzenie: czy tab 5 jest włączony dla HQ?

W FUN_004a60a2, flaga 0x75 (tab 5) jest ustawiana na 1 gdy:
- Budynek jest null, LUB
- Typ budynku == 0x27 (39)

HQ ma typ 1, nie 0x27. Więc flaga 0x75 NIE jest ustawiona w FUN_004a60a2 dla HQ.

ALE: użytkownik mówi "W HQ są kategorie surowców" — HQ ma kategorie surowców. Więc tab 5 MUSI być włączony.

Może tab 5 jest włączany przez inną funkcję. Lub może flaga 0x75 nie jest tab 5.

## 2. Potencjalne przyczyny

1. **HQ używa innego konstruktora panelu** — nie FUN_004a60a2
2. **Tab 5 nie jest włączony dla HQ** — flaga 0x75 nie ustawiona
3. **Gra czyta z innego pliku** — może z Data/logic/houses.ini
4. **Inny filtr** — może jest inny warunek który blokuje węgiel

## 3. Następne kroki

1. Znaleźć który konstruktor panelu jest używany dla HQ (logictype 1)
2. Sprawdzić czy ten konstruktor włącza tab 5 (magazyn)
3. Sprawdzić czy HQ ma włączoną zakładkę magazynu
4. Znaleźć jak goods są filtrowane po kategorii w HQ
5. Zaimplementować rozwiązanie
