# RE-ANALYSIS-PART98-2026-10-27-HQ-WĘGIEL-PROBLEM-6.md

## Problem
Węgiel (dobro 66) nadal nie pojawia się w magazynie Kwatery Głównej (HQ), pomimo:
- Zmiany flagi `logicstock 66 150 0` → `150 1` w `CN.PLMOD/types/houses.ini` (linia 58) i `Data/logic/houses.ini` (linia 59)
- Restartu gry
- Usunięcia hooka goodcategories.ini
- Odbudowania cnmod_hook.dll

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

### Sprawdzenie: czy gra czyta z Data/logic/houses.ini?

Z analizy: gra czyta `cn.plmod\types\houses.ini` (RVA 0x10055C). Nie ma innych referencji do `Data/logic/houses.ini` w dekompilacji.

### Sprawdzenie: czy tab 5 jest włączony dla HQ?

W FUN_004a60a2, flaga 0x75 (tab 5) jest ustawiana na 1 gdy:
- Budynek jest null, LUB
- Typ budynku == 0x27 (39)

HQ ma typ 1, nie 0x27. Więc flaga 0x75 NIE jest ustawiona w FUN_004a60a2 dla HQ.

ALE: użytkownik mówi "W HQ są kategorie surowców" — HQ ma kategorie surowców. To musi być w innej zakładce.

## 2. Co to oznacza

HQ (logictype 1) nie ma włączonej zakładki 5 (magazyn) w FUN_004a60a2. Dlatego węgiel nie jest rysowany w zakładce 5, nawet z flagą 1.

Ale HQ ma kategorie surowców ("Surowce", "Bronie") — to musi być w innej zakładce lub innym panelu.

## 3. Potencjalne rozwiązania

### A. Włączenie zakładki 5 dla HQ
Patch w FUN_004a60a2: ustaw flagę +0x75 = 1 gdy typ budynku == 1 (HQ). To włączy zakładkę magazynu dla HQ.

### B. Znalezienie właściwej zakładki
Może HQ używa innej zakładki (nie 5) do wyświetlania magazynu. Trzeba sprawdzić które zakładki są włączone dla HQ.

### C. Znalezienie funkcji filtrującej po kategorii
Może jest inna funkcja, która filtruje dobra po kategorii "Surowce/Bronie" dla HQ.

## 4. Następne kroki

1. Sprawdzić które zakładki (0-9) są włączone dla HQ (logictype 1) w FUN_004a60a2
2. Sprawdzić czy HQ używa FUN_004a693b czy innej funkcji
3. Znaleźć jak goods są przypisane do kategorii "Surowce/Bronie"
4. Zaimplementować rozwiązanie (patch lub hook)

## 5. Pliki do analizy
- `.ai/re_out_batch10/functions/0x4a60a2.c` — konstruktor panelu budynku
- `.ai/re_out_batch10/functions/0x4a693b.c` — renderer panelu budynku
- `.ai/re_out_batch10/functions/0x4a76fd.c` — budowa zawartości zakładek
- `.ai/re_out_batch10/functions/0x4a9a4f.c` — renderer okna domu (przyciski kategorii)
- `.ai/re_out_batch7/functions/0x4b0fba.c` — tworzenie przycisków kategorii
- `CN.PLMOD/types/houses.ini` — dane budynków
