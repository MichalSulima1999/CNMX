# RE — Analiza partia 67 (0x40bd39, wejście z głównej pętli)

Wybrane funkcje z \.ai/re_out_batch18/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |\n|---|---|---|---|\n| 0x40bd39 | FUN_0040bd39 | Iteruje po tribe house (param_1+0x14..+0x18, stride 0x58, DAT_00510bf0): jeśli *pcVar1 != 0 → wywołuje 0x438f34(pcVar1); jeśli pcVar1[0xc] != 0 → 0x40adf2(iVar2) | 0x438f34, 0x40adf2, DAT_00510bf0, +0x14, +0x18, stride 0x58, +0xc |\n

Uwagi:
- Pełny pseudokod: \.ai/re_out_batch18/functions/0x40bd39.c\.

