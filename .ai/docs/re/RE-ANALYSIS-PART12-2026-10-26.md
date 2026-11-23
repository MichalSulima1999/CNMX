# RE — Analiza partia 12 (pathfinding grid, 0x45xxxx)

Wybrane funkcje z `.ai/re_out_batch21/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x450027 | FUN_00450027 | Pathfinding grid search: używa DAT_00551048/38/40/44 (mapa kosztów), iteruje po 8 kierunkach, sprawdza param_3 <= *local_18 (koszt), deleguje do 0x457fa3, 0x45803a, 0x453ec3 | DAT_00551048, DAT_00551038, DAT_00551040, DAT_00551044 |

Uwagi:
- 0x450027 to algorytm wyszukiwania ścieżki na siatce (8 sąsiadów, koszty).
- Pełny pseudokod: `.ai/re_out_batch21/functions/`.

Następny krok: zakończenie sesji (dekomplikacja 100% zakończona).