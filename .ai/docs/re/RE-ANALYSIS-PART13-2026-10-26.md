# RE — Analiza partia 13 (główna pętla gry, 0x4078c8)

Wybrane funkcje z `.ai/re_out_batch18/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4078c8 | FUN_004078c8 | Główna pętla gry: inkrementuje DAT_00510a10 (tick), wywołuje 0x428824, 0x4de32a, 0x4118f8, 0x41ad50; warunkowo 0x45c6b1/0x442fc7 (co 0x2d0 ticków) | DAT_00510a10, DAT_00510a18, DAT_00510a28 |

Uwagi:
- 0x4078c8 to centralna pętla gry, inkrementuje globalny tick (DAT_00510a10).
- Co 0x2d0 (720) ticków wywołuje 0x41ad50 (statystyki?).
- Pełny pseudokod: `.ai/re_out_batch18/functions/`.

Następny krok: partia 14 — zakres 0x40xxxx (helpery) lub zakończenie.