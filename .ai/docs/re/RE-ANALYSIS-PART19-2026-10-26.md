# RE — Analiza partia 19 (init helper, 0x404816)

Wybrane funkcje z `.ai/re_out_batch17/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x404816 | FUN_00404816 | Init helper: jeśli param_1[4] != 0 → pętla 1000× 0x40504e, potem 0x405208 i 0x404c99; zeruje DAT_0050f87c | DAT_0050f87c |

Uwagi:
- 0x404816 to inicjalizator (pętla 1000 iteracji — prawdopodobnie tablica 1000 elementów).
- Pełny pseudokod: `.ai/re_out_batch17/functions/`.

Następny krok: partia 20 lub zakończenie.