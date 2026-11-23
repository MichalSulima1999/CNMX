# RE — Analiza partia 30 (job assignment, 0x43e8a7)

Wybrane funkcje z `.ai/re_out_batch3/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x43e8a7 | FUN_0043e8a7 | Job assignment: wywołuje 0x42db20 (sprawdza warunek), jeśli sukces → iteruje po prodmap (0x6928 + tribe*0x1ae08 + job*0x400), dla każdego wpisu wywołuje 0x44b5d9 (sprawdza slot < 0xc i > 0) i 0x44b5e7 (resetuje slot na 0); potem ustawia this+0x38c=0, this+0x218=param_1, this+0x1c=param_1 | 0x42db20, 0x44b5d9, 0x44b5e7, 0x6928 |

Uwagi:
- 0x43e8a7 to kluczowa funkcja przypisania pracy: czyści stare sloty prodmap i ustawia nowy job (param_1).
- this+0x18 = job, this+0x14 = tribe, this+0x1c/+0x218 = param_1 (nowy job?).
- Pełny pseudokod: `.ai/re_out_batch3/functions/0x43e8a7.c`.

Następny krok: analiza 0x42db20 (warunek) lub 0x44b5e7 (reset slotu).