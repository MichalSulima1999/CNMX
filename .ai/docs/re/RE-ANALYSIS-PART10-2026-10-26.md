# RE — Analiza partia 10 (worker logic dispatcher, 0x4Cxxxx)

Wybrane funkcje z `.ai/re_out_batch6/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4c8f14 | FUN_004c8f14 | Worker logic dispatcher: przyjmuje short* param_1, int param_2; deleguje do innych | — |
| 0x4c8919 | FUN_004c8919 | Dispatcher case 5: switch po *(int*)this (case 1 → 0x4c8aca, case 5 → ...) | — |

Uwagi:
- 0x4c8919 to switch po wartości *(int*)this — typowy dispatcher przypadków (job type?).
- Pełny pseudokod: `.ai/re_out_batch6/functions/`.

Następny krok: partia 11 — zakres 0x4Bxxxx (pathfinding) lub zakończenie.