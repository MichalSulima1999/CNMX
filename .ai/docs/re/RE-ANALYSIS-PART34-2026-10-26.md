# RE — Analiza partia 34 (przełom: bramka produkcji 0x42da65)

Wybrane funkcje z `.ai/re_out_batch20/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x42da65 | FUN_0042da65 | **Bramka produkcji** (root cause węgla): sprawdza (1) param_1 != 0, (2) can_produce[param_1] (unit+0x195), (3) FUN_0042db20 (obecność w prodmap); potem sprawdza stan budynku (this+0xb34): jeśli -1 → house_type+0x83 == 0; jeśli stan 0x84 == 0 lub typ budynku == 3 → próbuje FUN_004316f3 (dwukrotnie, z 1 i 0) | 0x42db20, 0x4316f3, +0x195, +0xb34, DAT_00511180, DAT_00510bd0 |

## Przełom
- **0x42da65** to bramka produkcji wymieniona w AGENTS.md ("bramka 0x42DA65, root cause produkcji węgla").
- Łączy: can_produce, prodmap (0x42db20), stan budynku (0x83/0x84), i FUN_004316f3 (sprawdzenie zasobów?).
- To kluczowe miejsce dla mechanizmu produkcji i transportu.

Pełny pseudokod: `.ai/re_out_batch20/functions/0x42da65.c`.