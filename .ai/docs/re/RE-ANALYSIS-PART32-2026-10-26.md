# RE — Analiza partia 32 (przełom: stan magazynu, 0x44b5d9/0x44b5e7)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x44b5d9 | FUN_0044b5d9 | Getter stanu magazynu: zwraca `*(undefined4 *)((int)this + param_1*4 + 0x21c)` = **stan[g] @ unit+0x21C + g*4** (per AGENTS.md) | — |
| 0x44b5e7 | FUN_0044b5e7 | Setter stanu magazynu: zapisuje param_2 do `*(this + param_1*4 + 0x21c)` | — |

## Przełom
- **0x44b5d9/0x44b5e7** to getter/setter `stan[good]` @ `unit+0x21C + good*4` (potwierdzone z AGENTS.md).
- W **0x43e8a7** (job assignment): iteruje po prodmap, i jeśli `stan[slot] < 0xc` i `> 0` → resetuje na 0 (czyści stare zlecenia). Potem ustawia `stan[param_1] = 0xb` (11) dla nowego joba.
- To kluczowy mechanizm alokacji zleceń produkcyjnych — powiązany z transportem i magazynem.

Pełny pseudokod: `.ai/re_out_batch4/functions/0x44b5d9.c` i `0x44b5e7.c`.