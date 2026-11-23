# RE-ANALYSIS-PART99-2026-10-27-HQ-WĘGIEL-PROBLEM-7.md

## Problem
Węgiel (dobro 66) nadal nie pojawia się w magazynie Kwatery Głównej (HQ), pomimo:
- Zmiany flagi `logicstock 66 150 0` → `150 1` w `CN.PLMOD/types/houses.ini` (linia 58) i `Data/logic/houses.ini` (linia 59)
- Restartu gry
- Usunięcia hooka goodcategories.ini
- Odbudowania cnmod_hook.dll
- Weryfikacji że gra czyta z `CN.PLMOD/types/houses.ini`

## 1. Analiza kodu FUN_004a693b (panel budynku) — tab 5 (magazyn)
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

## 2. Możliwe przyczyny

### A. HQ nie używa FUN_004a693b
HQ może używać innego konstruktora panelu (nie FUN_004a60a2). Sprawdzam konstruktory paneli:
- FUN_004a50ec (PTR_FUN_004f6xxx)
- FUN_004a60a2 (PTR_FUN_004f6470) — wywołuje FUN_004a693b
- FUN_004a8851 (PTR_FUN_004f6718)
- FUN_004aa849 (PTR_FUN_004f6a98)
- FUN_004adf5e
- FUN_004aef9b
- FUN_004b074d
- FUN_004b0bc7

HQ (logictype 1) może używać jednego z tych konstruktorów. Jeśli nie FUN_004a60a2, to FUN_004a693b nie jest wywoływana dla HQ.

### B. Tab 5 nie jest włączony dla HQ
W FUN_004a60a2, flaga 0x75 (tab 5) jest ustawiana na 1 gdy:
- Budynek jest null, LUB
- Typ budynku == 0x27 (39)

HQ ma typ 1, nie 0x27. Więc flaga 0x75 NIE jest ustawiona w FUN_004a60a2 dla HQ.

ALE: użytkownik mówi "W HQ są kategorie surowców" — HQ ma kategorie surowców. To musi być w innej zakładce.

### C. Inny filtr
Może jest inny warunek który blokuje węgiel. Sprawdzam czy FUN_00431a83 (zwraca ilość) wpływa na rysowanie — nie, wynik jest odrzucony.

### D. HQ używa innej funkcji
Może HQ używa innej funkcji do wyświetlania magazynu, która filtruje po kategorii.

## 3. Kategorie w HQ

Nazwy kategorii pochodzą z `ingameguihousewindow.cif` (text group 8):
- "Żywność", "Materiały Budowlane", "Surowce", "Bronie", "Dodatkowe Przedmioty", "Różne"

Przyciski kategorii (0x2711-0x2715) są tworzone w `FUN_004a9a4f`. Są to 5 przycisków.

Goods are NOT filtered by category in `FUN_004a693b` — tab 5 iterates over `logicstock` entries and shows them based on flag.

## 4. Następne kroki

1. Znaleźć który konstruktor panelu jest używany dla HQ (logictype 1)
2. Sprawdzić czy HQ ma włączoną zakładkę magazynu
3. Znaleźć jak goods są filtrowane po kategorii w HQ
4. Zaimplementować rozwiązanie (patch lub hook)

## 5. Pliki do analizy
- `.ai/re_out_batch10/functions/0x4a60a2.c` — konstruktor panelu budynku
- `.ai/re_out_batch10/functions/0x4a693b.c` — renderer panelu budynku
- `.ai/re_out_batch10/functions/0x4a76fd.c` — budowa zawartości zakładek
- `.ai/re_out_batch10/functions/0x4a9a4f.c` — renderer okna domu (przyciski kategorii)
- `.ai/re_out_batch7/functions/0x4b0fba.c` — tworzenie przycisków kategorii
- `CN.PLMOD/types/houses.ini` — dane budynków
