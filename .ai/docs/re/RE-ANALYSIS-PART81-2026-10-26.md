# RE — Analiza partia 81 (0x43179d — sprawdzenie stanu magazynu)

Wybrane funkcje z `.ai/re_out_batch3/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x43179d | FUN_0043179d | Sprawdzenie stanu magazynu: jeśli house_type==2 i param_1==0xf/0x1c/0x1d → sprawdza flagi i progi (3000/100/100); w przeciwnym razie FUN_00431f37 (revmap good→slot) i FUN_00431ced (wymagana ilość) → zwraca (stan[slot] < wymagana) | 0x431f37, 0x431ced, +0x118, +0x790, +0x788, +0x780, +0x794, +0x78c, +0x784, DAT_005113a0 |

Uwagi:
- Pełny pseudokod: `.ai/re_out_batch3/functions/0x43179d.c`.
- Funkcja używa 0x118 (stock_count) i revmap (0x37C) do sprawdzenia, czy magazyn ma wystarczająco dóbr.