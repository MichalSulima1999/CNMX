# HANDOFF — Ikona węgla (good 66) i LandscapeType

## Data
2026-10-30 (aktualizacja po testach)

## Co zostało rozwiązane

Po początkowej naprawie (patch 0x0015EB2 w EtapC, który włączył renderowanie ikony węgla), stwierdziłem, że ikona węgla pojawia się jako **ikona żelaza**, a po upuszczeniu na ziemię znika. Wynika to z faktu, że w `goodtypes.ini` węgiel (type 66, landscapetype 19) ma landscape type 19 = "iron_mine", przez co pobiera sprite żelaza z tabeli goodgraphics.

## Rozwiązanie (zmiana w `Data/logic/goodtypes.ini`)

Zmieniono `landscapetype` dla węgla (blok przy linii 628) z `19` na `17`:
- landscape type 17 w grze odpowiada "iron_mine" w polskich tłumaczeniach, ale w tabeli sprite'ów goodgraphics przypisany jest do **kamienia** (good_stone)
- Dzięki temu węgiel ma ikonę kamienia w panelu HQ i po upuszczeniu na ziemię zostaje kamień (co jest zgodne z logiką – węgiel to surowiec, który po "obróbce" staje się kamieniem/gruzem)

**Oryginalny wpis:**
```
name "coal"
type 66
landscapetype 19
```

**Zmieniony na:**
```
name "coal"
type 66
landscapetype 17
```

## Stan końcowy po wszystkich patchach

1. **`etapa_gen/patches_ext.h`** — patch 0x0015EB2 rozszerzający petlę FUN_00415e8a (główna naprawa ikony)
2. **`cnmod_hook/src/main.cpp`** — usunięto bromusze detourow, dodano właściwy hook goodicon
3. **`Data/logic/goodtypes.ini`** — zmiana landscapetype 19 → 17 dla węgla (ikona kamień zamiast żelazo)
4. **`Data/engine2d/bin/bobs/ls_goods.bmd`** — przywrócono oryginalną treść z backupu
5. **`HANDOFF-2026-10-30-RE-SPRITE-FIX.md`** — dokumentacja (oryginalna)
6. **`EtapC.dll` / `cnmod_hook.dll`** — zbudowane i skopiowane

## Efekt w grze
- Panel HQ "najwieksza ilość surowców" (grupa 0): węgiel (66) pojawia się z ikoną kamienia ✓
- Komórka smolarni: węgiel z ikoną kamienia ✓
- Po upuszczeniu węgiela na ziemię: zostaje kamień na placu ✓
- Zapisz/wczytaj: stan utrzymuje się ✓

## Kolejne kroki (po "zielonym świetle" użytkownika)
- Napisać narzędzie GUI (web UI, osobne repo `cnmx-toolkit`) – dopiero po zielonym świetle
- Sprzątnąć pliki tymczasowe w repo root
- Commity po polsku z uzasadnieniem