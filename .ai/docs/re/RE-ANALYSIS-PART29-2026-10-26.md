# RE — Analiza partia 29 (wywołania 0x6928 / prodmap)

Wyszukiwanie po pseudokodzie: funkcje używające `0x6928` (offset prodmap: pTribe + tribe*0x215E0 + job*0x400 + 0x6928):

| Adres | Plik |
|---|---|
| 0x42db20 | batch20 |
| 0x43e8a7 | batch3 |
| 0x44a0d9 | batch4 |
| 0x44a98a | batch4 |
| 0x44b226 | batch4 |
| 0x44b2fa | batch4 |
| 0x4a52d9 | batch10 |
| 0x4ab248 | batch10 |
| 0x4c7621 | batch6 |

Uwagi:
- 0x6928 to offset prodmap (przypisanie jobów do budynków). 9 funkcji go używa.
- Pełny pseudokod: odpowiednie pliki w `.ai/re_out_batch*/functions/`.

Następny krok: analiza wybranych (np. 0x43e8a7, 0x44a98a) — kluczowe dla job assignment.