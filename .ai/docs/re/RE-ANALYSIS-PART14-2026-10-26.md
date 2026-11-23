# RE — Analiza partia 14 (bit-packing / kolor, 0x40ffea)

Wybrane funkcje z `.ai/re_out_batch18/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x40ffea | FUN_0040ffea | Bit-packing: łączy param_1/2/3 (przesunięcia i maski z +0x14/+0x18/+0x1c, +0x20/+0x24/+0x28) w jeden uint (prawdopodobnie konwersja koloru RGB) | — |
| 0x410029 | FUN_00410029 | Wrapper: wywołuje 0x40ffea z param_1[2], param_1[1], param_1[0] | — |

Uwagi:
- 0x40ffea to konwersja 3 wartości (RGB?) w jeden uint z konfigurowalnymi przesunięciami/maskami.
- Pełny pseudokod: `.ai/re_out_batch18/functions/`.

Następny krok: partia 15 lub zakończenie.