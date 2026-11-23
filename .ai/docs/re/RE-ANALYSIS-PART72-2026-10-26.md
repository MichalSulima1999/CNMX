# RE — Analiza partia 72 (0x435554 — produkcja w budynku)

Wybrane funkcje z `.ai/re_out_batch3/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x435554 | FUN_00435554 | Produkcja w budynku: sprawdza flagę +0xb84 (bit 5), +0x10 w tribe house (DAT_00510bf0), wywołuje 0x42cea6, 0x4238dc, 0x434e95, switch po *param_1; case 1 → 0x402111 + 0x42c628 | 0x42cea6, 0x4238dc, 0x434e95, 0x402111, 0x42c628, +0xb84, +0x10, DAT_00510bf0 |

Uwagi:
- Pełny pseudokod: `.ai/re_out_batch3/functions/0x435554.c`.
- Funkcja zarządza produkcją w budynku (house_type), nie na mapie (harvest). Węgiel (harvest) może nie być obsługiwany przez ten kod.