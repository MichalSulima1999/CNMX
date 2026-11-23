# RE — Analiza partia 63 (przełom: główna pętla gry, 0x4078c8)

Wybrane funkcje z \.ai/re_out_batch18/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |\n|---|---|---|---|\n| 0x4078c8 | FUN_004078c8 | **Główna pętla gry**: inkrementuje tick (DAT_00510a10), co 0x2d0 (720) ticków wywołuje 0x41ad50; wywołuje 0x40bd39 (DAT_00510bf4), 0x40ad0a (DAT_00510bd4), co 0xc (12) ticków 0x40ad41 + 0x42866f + 0x4279d4; potem 0x42720e, 0x42706b, 0x426ba0, 0x41a10c, 0x409c4d, 0x4075bf, 0x4127ef | DAT_00510a10, DAT_00510a18, DAT_00510a28, DAT_00510bf4, DAT_00510bd4, DAT_00512764, DAT_00512760, DAT_0051275c, DAT_00512758, DAT_005116e4, DAT_00510bc4, DAT_00510c0c |\n

## Przełom
- 0x4078c8 to centralna pętla gry: inkrementuje globalny tick (DAT_00510a10).
- Wywołuje **0x40bd39** (DAT_00510bf4) — punkt wejścia do łańcucha produkcji (0x438f34 → 0x438f82 → 0x462c53 → 0x442f0b → 0x462c70 → 0x4435a0 → 0x445b14 → 0x44193d → 0x44a98a → 0x44a0d9).
- Co 12 ticków (0xc) wywołuje 0x40ad41, 0x42866f, 0x4279d4 (aktualizacja stanu).
- Pełny pseudokod: \.ai/re_out_batch18/functions/0x4078c8.c\.

