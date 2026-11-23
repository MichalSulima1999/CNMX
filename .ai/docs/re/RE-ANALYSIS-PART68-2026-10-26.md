# RE — Analiza partia 68 (wegiel / bramka produkcji 0x42da65)

Wybrane funkcje z `.ai/re_out_batch20/` i dane `.ini`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x42da65 | FUN_0042da65 | Bramka produkcji: sprawdza param_1 != 0, can_produce[param_1] (unit+0x195), FUN_0042db20 (obecnosc w prodmap); potem stan budynku (this+0xb34): jesli -1 -> house_type+0x83 == 0; jesli +0x84 == 0 lub typ budynku == 3 -> proboje FUN_004316f3 (dwukrotnie) | 0x42db20, 0x4316f3, +0x195, +0xb34, DAT_00511180, DAT_00510bd0 |

## Dane (goodtypes.ini)
- Wpis dla "coal": type 66, landscapetype 19, isInputGoodFlag 1, isProducedInHouseFlag 1, isProducedOnMapFlag 0, atomicForHarvesting 24, landscapeToHarvest 19.
- Wegiel jest produkowany na mapie (harvest), nie w budynku -- dlatego bramka 0x42da65 (house_type) moze nie byc spelniona.

## Wniosek
- Brak wegla w magazynie: prawdopodobnie `can_produce[66]` nie jest ustawione lub prodmap nie zawiera wpisu dla 66 (0x42db20 zwraca false).
- Brak obrazka: asset dla dobra 66 moze byc nieprzypisany lub nazwa assetu uszkodzona ("wonder semiramis schr..." -- uszkodzona we wszystkich backupach).

Pelny pseudokod: `.ai/re_out_batch20/functions/0x42da65.c`, `.ai/re_out_batch20/functions/0x42db20.c`.