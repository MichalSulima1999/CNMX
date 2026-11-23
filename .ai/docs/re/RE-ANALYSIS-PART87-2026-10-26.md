# RE — Analiza partia 87 (unit tick 0x473461 — sciezka produkcji)

Wybrane funkcje z `.ai/re_out_batch11/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x473461 | FUN_00473461 | Unit tick: dla house_type 0x26/0x27 pobiera good (uVar6/local_8), sprawdza timer +0x158, wywołuje 0x42d9d7, 0x45bbaa, 0x45bb51, 0x44a0d9, 0x44b2fa, 0x449f2f, 0x449bda, 0x42da65, 0x43e8a7 | 0x43267f, 0x42d4c8, 0x42d9d7, 0x45bbaa, 0x45bb51, 0x44a0d9, 0x44b2fa, 0x449f2f, 0x449bda, 0x42da65, 0x43e8a7, +0xb34, +0x158, +0x18 |

## Odkrycia
- 0x473461 obsługuje tylko house_type 0x26 i 0x27 (iVar3 == 0x26/0x27). Dla innych typów (w tym charcoal burner 57=0x39) zwraca natychmiast.
- To wyjaśnia, dlaczego węgiel (charcoal burner) nie przechodzi przez tę ścieżkę produkcji.
- Węgiel może wymagać innego mechanizmu (harvest na mapie) lub innego house_type.

## Wniosek
- Jeśli charcoal burner ma type 57 (0x39), 0x473461 go nie obsługuje. Produkcja węgla musi iść inną ścieżką (np. 0x435554 lub harvest).
- Następny krok: sprawdzić, który house_type obsługuje 0x435554 i czy 57 jest tam uwzględniony.