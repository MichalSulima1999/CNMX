# RE — Analiza partia 88 (PRZEŁOM: parser houses.ini i lista magazynu)

Wybrane funkcje z `.ai/re_out_batch19/` i `.ai/re_out_batch9/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x41531d | FUN_0041531d | Parser houses.ini: alokuje 0x151bc, iteruje po logichousetype, sprawdza `uVar3 < 0x37` (tylko typy < 55!), parsuje logicstock/logicproduction | 0x424ef8, 0x42516c, 0x425202, 0x425378, 0x4250ed, 0x425250, +0x5ec, +0x620, 0x151bc, 0x37 |
| 0x497bc8 | FUN_00497bc8 | Lista dóbr ze stockiem (magazyn UI): rysuje dobra, używa DAT_00510bf0 (tribe house), +0x2c/+0x39/+0x30/+0x34/+0x38 | 0x40ad78, 0x4817d9, 0x42acb9, 0x42c6cf, 0x42f754, 0x4a2a38, DAT_00510bf0 |

## Przełom
- **0x41531d** (parser houses.ini) ma warunek `uVar3 < 0x37` — parsuje tylko typy domów < 55. Charcoal burner ma type 57 (0x39), więc **jego wpisy logicstock/logicproduction nie są wczytywane**.
- To wyjaśnia, dlaczego węgiel nie pojawia się w magazynie: mimo wpisu `logicstock 66 15 0` w houses.ini, parser go pomija.
- Patch 0x00158D5 („HOUSE_TYPE iterator1 0x37->0x7F") powinien to naprawiać, ale jeśli nie jest aplikowany, type 57 jest pomijany.
- **0x497bc8** to lista dóbr w magazynie UI — sprawdza stock i rysuje wpisy.

## Rekomendacja
- Sprawdzić, czy patch 0x00158D5 jest aplikowany (EtapC log: patches applied).
- Ewentualnie dodać patch 0x00158D5/0x0015923 (0x37->0x7F) i 0x00097D63 (0x42->0x43 dla listy magazynu).
- Po patchu parser wczyta type 57 i logicstock 66, a magazyn powinien pokazać węgiel.