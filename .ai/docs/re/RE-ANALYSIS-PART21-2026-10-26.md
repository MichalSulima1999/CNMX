# RE — Analiza partia 21 (parser, 0x42445c)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x42445c | FUN_0042445c | Parser: zeruje param_2[0..5], wywołuje 0x424206 z param_1 i indeksami 1,3,5 → param_2[0], param_2[2], param_2[4]; zwraca 1 jeśli wszystkie sukces | 0x424206 |

Uwagi:
- 0x42445c to parser 3 par wartości (wywołuje 0x424206 trzy razy).
- Pełny pseudokod: `.ai/re_out_batch20/functions/`.

Następny krok: partia 22 lub zakończenie.