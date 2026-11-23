# RE — Analiza partia 86 (bramki magazynu: 0x4316f3, 0x431ced, 0x431b53, 0x4139db)

Wybrane funkcje z `.ai/re_out_batch3/` i `.ai/re_out_batch19/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4316f3 | FUN_004316f3 | Revmap gate: dla house_type==2 sprawdza 0xf/0x1c/0x1d; w przeciwnym razie FUN_00431f37 (revmap good→slot), potem sprawdza piVar3[uVar2*3+0x1b] dla house_type==3 | 0x431f37, +0x14, +0x790, +0x788, +0x780, +0x20, DAT_005113a0 |
| 0x431ced | FUN_00431ced | Wymagana ilość: zwraca `*(int*)(DAT_005113a0 + 0x68 + (htype*0x83 + good)*0xc) * mnożnik` (mnożnik 1/2/5 zależnie od DAT_00510bc4+0x5d200) | DAT_005113a0, DAT_00510bc4, +0x68, 0x83, 0xc, 0x5d200 |
| 0x431b53 | FUN_00431b53 | **Jedyny zapis do magazynu**: `bldg + slot*4 + 0x118 += amount`, `bldg + slot*4 + 0x220 = frac` (clamp 1000); slot z 0x431f37 (revmap) | 0x431f37, 0x4333d2, 0x42cf8f, +0x118, +0x220 |
| 0x4139db | FUN_004139db | Parser .ini: dla klucza 0x6d687768 ustawia +0x83; dla 0x6e616d65 kopiuje nazwę; dla 0x75636177 ustawia +0x86 | 0x425378, 0x425315, +0x83, +0x86 |

## Odkrycia
- **0x431b53** to jedyne miejsce zapisu do magazynu (stock_count 0x118). Jeśli węgiel nie pojawia się, to 0x431b53 nie jest wywoływane dla 66.
- **0x4316f3** (revmap gate) sprawdza, czy good ma slot w revmap (0x37C) i czy jest dozwolony dla house_type.
- **0x431ced** oblicza wymaganą ilość z logicstock (0x68 + (htype*0x83+good)*0xc).
- **0x4139db** parsuje .ini i ustawia flagi +0x83/+0x84 (prawdopodobnie zezwolenie na produkcję/magazyn).

## Wniosek
- Węgiel ma logicstock 66 w houses.ini (charcoal burner type 57), więc magazyn powinien go znać.
- Jeśli nie pojawia się, problem może być w 0x4316f3 (revmap gate) — good 66 może nie mieć slotu w revmap dla type 57, lub 0x431b53 nie jest wywoływane.
- Następny krok: sprawdzić revmap (0x37C) dla type 57 i good 66 oraz wywołania 0x431b53 dla 66.