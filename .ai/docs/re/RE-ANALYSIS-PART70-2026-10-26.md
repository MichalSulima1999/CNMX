# RE — Analiza partia 70 (0x435554, 0x44b226, 0x44b2fa — can_produce / prodmap)

Wybrane funkcje z `.ai/re_out_batch3/` i `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x435554 | FUN_00435554 | Sprawdza flagę +0xb84 (bit 5), +0x10 w tribe house (DAT_00510bf0), wywołuje 0x42cea6, 0x4238dc, 0x434e95, switch po *param_1 (1→0x402111+0x42c628, ...) | 0x42cea6, 0x4238dc, 0x434e95, 0x402111, 0x42c628, +0xb84, +0x10, DAT_00510bf0 |
| 0x44b226 | FUN_0044b226 | Iteruje po goods 1..0x41: jeśli can_produce[g]==0 → stan[g]=0xc; jeśli 0x42db20==0 → 0xd; jeśli 0x42da65 → stan[g]=0xe lub 0x2 (0xb?); potem sprawdza prodmap+0x330: jeśli 0x42da65 → stan[g]=0xb | 0x42db20, 0x42da65, +0x195, +0x21c, +0x330, 0x6928 |
| 0x44b2fa | FUN_0044b2fa | Iteruje po prodmap (0x6928): jeśli can_produce[g]!=0 → 0x42da65 → stan[g]=0 (sukces) lub 0xe (porażka); sprawdza prodmap+0x330: jeśli 0x42da65 → stan[g]=0 lub 0xe | 0x42da65, +0x195, +0x21c, 0x6928, +0x330 |

## Wniosek dla wegla (ID 66)
- 0x44b226 i 0x44b2fa używają 0x42da65 (bramka house_type) i 0x42db20 (prodmap).
- Jeśli węgiel (66) nie ma wpisu w prodmap lub can_produce[66]==0, 0x42db20 zwraca false → stan[66] = 0xd (brak produkcji).
- 0x42da65 sprawdza house_type+0x83/+0x84 — węgiel (harvest) może nie spełniać tego warunku.
- Rekomendacja: dodać węgiel do prodmap lub ustawić can_produce[66]=1, albo zmienić 0x42da65, żeby nie wymagał house_type dla harvest goods.

Pelny pseudokod: `.ai/re_out_batch3/functions/0x435554.c`, `.ai/re_out_batch4/functions/0x44b226.c`, `.ai/re_out_batch4/functions/0x44b2fa.c`.