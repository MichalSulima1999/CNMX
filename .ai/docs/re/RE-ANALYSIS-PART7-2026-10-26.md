# RE — Analiza partia 7 (rdzeń budynków/jobów, 0x43xxxx)

Wybrane funkcje z `.ai/re_out_batch3/` (zakres 0x430000–0x43FFFF). Cel: zrozumienie
ticku budynku, przypisania pracy i stanu jednostki.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x43127a | FUN_0043127a | Iteracja po jednostkach budynku; wywołuje 0x434160, 0x432170 | — |
| 0x431ff5 | FUN_00431ff5 | Building unit logic; deleguje do 0x43230a (worker dispatcher) | — |
| 0x43230a | FUN_0043230a | Worker dispatcher (param_2 == 1 → 0x43234d) | — |
| 0x43242c | FUN_0043242c | Przypisanie job z house_type (this, param_1) | — |
| 0x43263e | FUN_0043263e | Helper: zwraca param_1 + 0x24 | — |
| 0x433662 | FUN_00433662 | Tick budynku: jeśli param_1[2000]==0 i brak pracy → 0x419c1d + 0x43127a; potem liczniki 0x7d2/0x7d4, wywołania 0x43a807/0x43acd5/0x43aa7c (szukanie jednostek w zasięgu); deleguje do 0x433a61 | param_1[2000], +0x7c8, +0x7d2, +0x7d4 |
| 0x434160 | (zakres 0x434xxx) | Helper wywoływany przez 0x43127a | — |
| 0x432170 | (zakres 0x432xxx) | Helper wywoływany przez 0x43127a | — |

Uwagi:
- 0x433662 to główny tick budynku: najpierw próbuje uruchomić pracę (0x419c1d + 0x43127a),
  potem przy stanie 3 (produkcja?) szuka jednostek w zasięgu przez serię 0x43a807/0x43acd5/0x43aa7c
  i rejestruje je przez 0x433a61. To miejsce kluczowe dla „transportu” (job 24, Kwatera Główna).
- 0x43242c to przypisanie job z house_type — kluczowe dla limitu zawodów (job 56 Smolarz).
- Pełny pseudokod: `.ai/re_out_batch3/functions/`.

Następny krok: partia 8 — zakres 0x440000–0x44FFFF (jednostki, tick stanu).