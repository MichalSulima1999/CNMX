# RE — Analiza partia 33 (scheduler produkcji, 0x44a98a)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x44a98a | FUN_0044a98a | Scheduler produkcji: iteruje po prodmap (0x6928), sprawdza warunki (0x42d803, 0x42d97d, 0x42c597), ustawia flagi +0x15c, +0x195, +0x1d4c, +0x948; deleguje do 0x45bc03, 0x42da65, 0x44b5e7; druga pętla czyści wpisy (0x42d848, 0x42d9a3, 0x42c676, 0x42c680) | 0x6928, +0x15c, +0x195, +0x1d4c, +0x948, 0x45bc03, 0x42da65, 0x44b5e7 |

Uwagi:
- 0x44a98a to główny scheduler produkcji — bardzo złożona funkcja (~1KB pseudokodu).
- Zarządza alokacją zleceń produkcyjnych (can_produce, prodmap, stan magazynu).
- Pełny pseudokod: `.ai/re_out_batch4/functions/0x44a98a.c`.

Następny krok: zakończenie sesji.