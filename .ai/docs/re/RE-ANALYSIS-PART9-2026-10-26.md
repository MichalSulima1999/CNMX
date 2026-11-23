# RE — Analiza partia 9 (produkcja, 0x46xxxx)

Wybrane funkcje z `.ai/re_out_batch5/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x46d53a | FUN_0046d53a | Potter handler: zarządza stanem produkcji (param_1), wywołuje 0x46f661, 0x46f57a, 0x46f333, 0x46ef7b (z 0x44319a) | — |
| 0x46e02b | FUN_0046e02b | Ustawia stan produkcji: param_2 ∈ {0x10,0x12,0x13,0x15,0x16,0x17,0x38}; iteruje po 0x10 | +0xad0 (selected good) |
| 0x46e117 | FUN_0046e117 | Ustawia selected good: zapisuje param_1 do +0xad0, używa +0xb48 (tribe*0x54c + DAT_00510be0) | +0xad0, +0xb48 |
| 0x46e52e | FUN_0046e52e | Logika produkcji: sprawdza warunki (this, param_1, param_2, param_3), deleguje do innych | — |

Uwagi:
- 0x46e117 i 0x46e02b to kluczowe punkty ustawiania stanu produkcji i wybranego dobra.
- 0x46d53a (potter handler) to duży blok (0x46d53a–0x46e02a) zarządzający stanem.
- Pełny pseudokod: `.ai/re_out_batch5/functions/`.

Następny krok: partia 10 — zakres 0x4Cxxxx (worker logic dispatcher).