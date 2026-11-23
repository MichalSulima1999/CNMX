# RE — Analiza partia 11 (pathfinding / unit init, 0x4Bxxxx)

Wybrane funkcje z `.ai/re_out_batch7/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4b64a6 | FUN_004b64a6 | Unit init / pathfinding: zapisuje param_1 do +0xab6, wywołuje 0x42adee, rozgałęzia po *(int*)this | +0xab6 |

Uwagi:
- 0x4b64a6 to inicjalizacja jednostki (pathfinding start), zapisuje param_1 do +0xab6.
- Pełny pseudokod: `.ai/re_out_batch7/functions/`.

Następny krok: zakończenie sesji lub partia 12 (0x4Dxxxx UI/dispatcher).