# RE — Analiza partia 69 (szczegolowa bramka 0x42da65 dla wegla ID 66)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x42da65 | FUN_0042da65 | Bramka produkcji: sprawdza param_1 != 0, can_produce[param_1] (unit+0x195), FUN_0042db20 (obecność w prodmap); potem stan budynku (this+0xb34): jesli -1 -> house_type+0x83 == 0; jesli +0x84 == 0 lub typ budynku == 3 -> proboje FUN_004316f3 (dwukrotnie) | 0x42db20, 0x4316f3, +0x195, +0xb34, DAT_00511180, DAT_00510bd0 |
| 0x42db20 | FUN_0042db20 | Warunek przypisania pracy: sprawdza param_1 != 0, can_produce[param_1] (unit+0x195), iteruje po prodmap (0x6928) szukajac param_1; zwraca 1 jesli param_1 jest w prodmap | 0x6928, +0x195, +0x1ae08, +0x400, +0xd8 |

## Wniosek dla wegla (ID 66)
- Wegiel jest produkowany na mapie (harvest, atomicForHarvesting 24), nie w budynku.
- Bramka 0x42da65 sprawdza stan budynku (this+0xb34) i house_type+0x83/+0x84.
- Jesli węgiel nie ma wpisu w prodmap lub can_produce[66] == 0, 0x42db20 zwraca false -> produkcja nie wystartuje.
- Rekomendacja: sprawdzic can_produce[66] i prodmap dla 66; ewentualnie dodac węgiel do prodmap lub ustawic can_produce.

Pelny pseudokod: `.ai/re_out_batch20/functions/0x42da65.c`, `.ai/re_out_batch20/functions/0x42db20.c`.