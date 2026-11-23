# HANDOFF — Ostateczne ustalenia: Węgiel jako węgiel (fizyka i ikona)

## Data
2026-10-30

## Co zostało ustalone
1. **Fizyka i upuszczanie na ziemię:** Węgiel musi mieć `landscapetype 19` w `Data/logic/goodtypes.ini`, żeby po upuszczeniu na ziemię pozostał węglem (a nie zamieniał się w kamień czy żelazo).
2. **Ikona w panelu HQ i smolarni:** Ponieważ `landscapetype 19` w oryginalnym silniku wskazuje na resource żelaza w `goodgraphics`, bez własnego wpisu dla `logicgood 66` gra pokazuje ikonę żelaza (lub brak ikony, gdy pętla w EtapC nie była rozszerzona).
3. **Stan obecny:** 
   - W EtapC mamy patch `0x0015EB2` (rozszerzenie pętli `FUN_00415e8a` do rekordu 126), który włącza rysowanie ikony dla węgla (good 66).
   - W `goodtypes.ini` węgiel ma `landscapetype 19`, co zapewnia poprawną fizykę (węgiel zostaje węglem po upuszczeniu).
   - Ograniczeniem pozostaje fakt, że silnik pobiera indeks grafiki z `good_types[66]+0x24` oparty na `landscapetype 19`.

## Następne kroki (jeśli chcemy idealną ikonę węgla bez ikony żelaza)
- Modyfikacja binarnego pliku `goodgraphics.cif` lub dodanie dedykowanego wpisu graficznego dla `logicgood 66`, aby `landscapetype 19` (lub dedykowany typ) wyświetlał grafikę węgla.
- Obecnie gra jest uruchomiona i gotowa do weryfikacji.
