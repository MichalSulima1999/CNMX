# RE — Analiza partia 64 (tick jednostki, 0x44193d)

Wybrane funkcje z \.ai/re_out_batch4/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |\n|---|---|---|---|\n| 0x44193d | FUN_0044193d | Tick jednostki: jeśli param_1+0xab8 != 1 → wywołuje 0x45c6b1, 0x442fc7, ustawia +0xa61=1, +0xa60=1, wywołuje 0x462c70 (produkcja), ustawia *(DAT_00510bf0 + tribe*0x58 + 0x20) = 2 (tribe house good = 2); na końcu +0xb50=0 | 0x45c6b1, 0x442fc7, 0x462c70, DAT_00510bf0, +0xab8, +0xa61, +0xa60, +0xb50 |\n

## Przełom
- 0x44193d to tick jednostki (tribe house good = 2) — potwierdza powiązanie jednostki z produkcją.
- Wywołuje 0x462c70 (produkcja) i ustawia flagi +0xa60/+0xa61.
- Pełny pseudokod: \.ai/re_out_batch4/functions/0x44193d.c\.

