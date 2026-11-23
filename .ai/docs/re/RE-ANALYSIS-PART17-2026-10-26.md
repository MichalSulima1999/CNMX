# RE — Analiza partia 17 (init, 0x4e0246)

Wybrane funkcje z `.ai/re_out_batch13/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4e0246 | FUN_004e0246 | Init struktury: ustawia param_1[0]=0xb, zeruje +0x04..+0x14 i +0x18..+0x117 (memset 0x100) | — |

Uwagi:
- 0x4e0246 to inicjalizator struktury (typ 0xb = 11?), zeruje pola.
- Pełny pseudokod: `.ai/re_out_batch13/functions/`.

Następny krok: partia 18 lub zakończenie.