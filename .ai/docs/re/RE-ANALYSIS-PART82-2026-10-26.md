# RE — Analiza partia 82 (grupowanie dóbr w magazynie)

Wybrane funkcje z `.ai/re_out_batch10/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4a39a0 | FUN_004a39a0 | Okno magazynu (UI): tworzy CRect (500x420), ustawia DAT_00569354/58/5c (kontrolki), wywołuje 0x4a41a3 | 0x4b7b13, 0x4a41a3, 0x40f6e4, 0x40c634, DAT_00569264, DAT_00569268, DAT_0056926c |

Uwagi:
- Pełny pseudokod: `.ai/re_out_batch10/functions/0x4a39a0.c`.
- Grupowanie dóbr w magazynie odbywa się przez stock_count (0x118) i logicstock (0x60 w house_type), ale dokładna logika kategorii wymaga dalszej analizy UI (0x4axxxx).