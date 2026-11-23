# RE — Analiza partia 71 (przełom: can_produce nie jest ustawiane dla wegla)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x44a0d9 | FUN_0044a0d9 | Dispatcher produkcji: ustawia can_produce[g]=1 tylko dla g==0x38 (gdy local_18==0xf) lub g==0x39/0x3a (gdy local_18==0x10); dla wegla (66=0x42) warunek nie jest spelniony | 0x42d848, 0x42d9a3, 0x42c597, 0x42c676, 0x42c680, +0x195, +0x1d4c, +0x1278, 0x6928 |
| 0x44a98a | FUN_0044a98a | Scheduler produkcji: ustawia can_produce[g]=1 tylko dla g==0x38 (gdy local_18==0xf) lub g==0x39/0x3a (gdy local_18==0x10); dla wegla (66=0x42) warunek nie jest spelniony | 0x42d848, 0x42d9a3, 0x42c597, 0x42c676, 0x42c680, +0x195, +0x1d4c, +0x1278, 0x6928 |

## Przełom
- W 0x44a0d9 i 0x44a98a can_produce[g] jest ustawiane na 1 tylko dla g==0x38 (gdy local_18==0xf) lub g==0x39/0x3a (gdy local_18==0x10).
- Wegiel ma ID 66 (0x42) — nie pasuje do tych warunkow, wiec can_produce[66] pozostaje 0.
- To wyjaśnia brak wegla w magazynie: bramka 0x42da65/0x42db20 wymaga can_produce[66]==1, ktorego nigdy nie ustawiono.

## Rekomendacja
- Dodać warunek dla g==0x42 (66) w 0x44a0d9 i 0x44a98a, albo ustawic can_produce[66]=1 w innym miejscu.
- Alternatywnie: patch EtapC, żeby can_produce[66] byl zawsze 1.

Pelny pseudokod: `.ai/re_out_batch4/functions/0x44a0d9.c`, `.ai/re_out_batch4/functions/0x44a98a.c`.