# RE — Analiza partia 31 (przełom: warunek przypisania pracy, 0x42db20)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x42db20 | FUN_0042db20 | Warunek przypisania pracy: sprawdza (1) param_1 != 0, (2) `*(char *)(param_1 + 0x195 + this)` — to **can_produce[good] @ unit+0x195** (per AGENTS.md), (3) iteruje po prodmap (0x6928 + tribe*0x1ae08 + job*0x400) szukając param_1 w tablicy (offset +0xd8, count at +4); zwraca 1 jeśli param_1 już jest w prodmap | 0x6928, +0x195, +0x1ae08, +0x400, +0xd8 |

## Przełom
- **0x42db20** to warunek: czy jednostka może produkować dobro `param_1` (can_produce) ORAZ czy dobro jest już w prodmap.
- Wywoływana z **0x43e8a7** (job assignment): jeśli warunek spełniony → czyści stare sloty i przypisuje nowy job.
- `+0x195` = `can_produce[good]` (potwierdzone z AGENTS.md).
- To kluczowy punkt dla mechanizmu produkcji i transportu (job 24).

Pełny pseudokod: `.ai/re_out_batch20/functions/0x42db20.c`.