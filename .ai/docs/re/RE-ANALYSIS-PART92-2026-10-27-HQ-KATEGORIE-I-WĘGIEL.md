# RE-ANALYSIS-PART92-2026-10-27-HQ-KATEGORIE-I-WĘGIEL.md

## Cel
Zrozumienie dlaczego węgiel (dobro 66) nie pojawia się w magazynie Kwatery Głównej (HQ),
pomimo zmiany flagi `logicstock 66 150 0` → `150 1` w obu plikach houses.ini.

## 1. Co zostało zrobione
- Flaga `logicstock 66` zmieniona z 0 na 1 w `CN.PLMOD/types/houses.ini` (linia 58) i `Data/logic/houses.ini` (linia 59)
- 4 patche JE/JNE (odwracające warunek rysowania wiersza magazynu) cofnięte
- Hook `goodcategories.ini` usunięty z `cnmod_hook`
- `EtapC.dll` i `cnmod_hook.dll` odbudowane
- Gra uruchomiona przez modlauncher.exe — węgiel nadal nie pojawia się w HQ

## 2. Struktura panelu budynku
Panel budynku (`FUN_004a693b`) ma 10 zakładek (0-9), kontrolowanych przez flagi `+0x70` do `+0x79`:

| Zakładka | Flaga | Co robi | Kiedy włączona |
|----------|-------|---------|----------------|
| 0 | `+0x70` | Nazwa/info budynku | zawsze (jeśli budynek istnieje) |
| 1 | `+0x71` | ? | ? |
| 2 | `+0x72` | Produkcja | budynku typ != 3 |
| 3 | `+0x73` | ? | budynku typ == 2 |
| 4 | `+0x74` | ? | ? |
| 5 | `+0x75` | Magazyn (warehouse) | budynku null LUB typ == 0x27 (39) |
| 6 | `+0x76` | Szczegóły zapasów | budynku typ == 0x27 (39) |
| 7-9 | `+0x77-79` | ? | ? |

## 3. Kluczowe odkrycie: HQ (logictype 1) NIE ma włączonej zakładki 5 (magazyn)

W `FUN_004a60a2` (konstruktor panelu budynku), flaga `+0x75` (zakładka 5, magazyn) jest ustawiana na 1 TYLKO gdy:
- Budynek jest null, LUB
- Typ budynku == 0x27 (39)

HQ ma typ 1, nie 0x27 (39). Więc zakładka 5 (magazyn) NIE jest włączona dla HQ!

Ale użytkownik mówi "W HQ są kategorie surowców" — HQ ma kategorie surowców. To musi być w innej zakładce.

## 4. Gdzie są kategorie "Surowce/Bronie" w HQ?

Nazwy kategorii pochodzą z `ingameguihousewindow.cif` (text group 8):
- "Żywność", "Materiały Budowlane", "Surowce", "Bronie", "Dodatkowe Przedmioty", "Różne"

Przyciski kategorii (0x2711-0x2715) są tworzone w `FUN_004a9a4f` (renderer panelu domu). Są to 5 przycisków.

Goods are NOT filtered by category in `FUN_004a693b` (panel budynku) — tab 5 iterates over `logicstock` entries and shows them based on flag (0=skip, 1=draw).

## 5. Co to oznacza

HQ (logictype 1) nie ma włączonej zakładki 5 (magazyn) w `FUN_004a60a2`. Dlatego węgiel nie jest rysowany w zakładce 5, nawet z flagą 1.

Ale HQ ma kategorie surowców ("Surowce", "Bronie") — to musi być w innej zakładce lub innym panelu.

## 6. Potencjalne rozwiązania

### A. Włączenie zakładki 5 dla HQ
Patch w `FUN_004a60a2`: ustaw flagę `+0x75 = 1` gdy typ budynku == 1 (HQ). To włączy zakładkę magazynu dla HQ.

### B. Znalezienie właściwej zakładki
Może HQ używa innej zakładki (nie 5) do wyświetlania magazynu. Trzeba sprawdzić które zakładki są włączone dla HQ.

### C. Znalezienie funkcji filtrującej po kategorii
Może jest inna funkcja, która filtruje dobra po kategorii "Surowce/Bronie" dla HQ.

## 7. Następne kroki

1. Sprawdzić które zakładki (0-9) są włączone dla HQ (logictype 1) w `FUN_004a60a2`
2. Sprawdzić czy HQ używa `FUN_004a693b` czy innej funkcji
3. Znaleźć jak goods są przypisane do kategorii "Surowce/Bronie"
4. Zaimplementować rozwiązanie (patch lub hook)

## 8. Pliki do analizy
- `.ai/re_out_batch10/functions/0x4a60a2.c` — konstruktor panelu budynku
- `.ai/re_out_batch10/functions/0x4a693b.c` — renderer panelu budynku
- `.ai/re_out_batch10/functions/0x4a76fd.c` — budowa zawartości zakładek
- `.ai/re_out_batch10/functions/0x4a9a4f.c` — renderer okna domu (przyciski kategorii)
- `.ai/re_out_batch7/functions/0x4b0fba.c` — tworzenie przycisków kategorii
- `CN.PLMOD/types/houses.ini` — dane budynków
