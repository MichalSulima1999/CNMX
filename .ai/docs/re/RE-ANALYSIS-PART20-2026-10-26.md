# RE — Analiza partia 20 (rect normalize, 0x41056f)

Wybrane funkcje z `.ai/re_out_batch19/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x41056f | FUN_0041056f | Normalizacja prostokąta (rect): jeśli width<0 → x+=width, width=-width; jeśli height<0 → y+=height, height=-height | param_1[0..3] = x,y,width,height |

Uwagi:
- 0x41056f to helper normalizujący prostokąt (zapewnia dodatnie width/height).
- Pełny pseudokod: `.ai/re_out_batch19/functions/`.

Następny krok: partia 21 lub zakończenie.