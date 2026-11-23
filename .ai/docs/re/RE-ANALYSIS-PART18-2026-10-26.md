# RE — Analiza partia 18 (konwersja float, 0x4f008b)

Wybrane funkcje z `.ai/re_out_batch14/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x4f008b | FUN_004f008b | Konwersja long double → float/double (param_3[4]==0x40 → double, 0x20 → float); używa 0x4effe3, 0x4effd7, 0x4effbc, 0x4eff30, 0x4efffe | param_3 (konfiguracja: [1]=iVar2, [2], [3], [4]=0x40/0x20, [5]) |

Uwagi:
- 0x4f008b to konwersja formatu zmiennoprzecinkowego (long double → float/double).
- Pełny pseudokod: `.ai/re_out_batch14/functions/`.

Następny krok: partia 19 lub zakończenie.