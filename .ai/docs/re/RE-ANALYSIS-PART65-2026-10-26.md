# RE — Analiza partia 65 (produkcja jednostki, 0x462c70 / 0x45c6b1 / 0x442fc7)

Wybrane funkcje z \.ai/re_out_batch5/\, \.ai/re_out_batch21/\, \.ai/re_out_batch4/\.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |\n|---|---|---|---|\n| 0x462c70 | FUN_00462c70 | Produkcja jednostki: jeśli param_1+0xacc != 0 i 0x42cf4b i !0x42cf57 → sprawdza param_1+0xa68: 1→+0x374=1; 2→jeśli +0xad0==0 wywołuje 0x42d202 i ustawia +0xad0=DAT_00510c60[...], +0x36c=3, +0x374=3; <3→+0x374=0; <5→+0x374=7 | 0x42cf4b, 0x42cf57, 0x42d202, +0xacc, +0xa68, +0xad0, +0x36c, +0x374 |\n| 0x45c6b1 | FUN_0045c6b1 | Reset param_1: +0xab8=0, +0xabc=0 | — |\n| 0x442fc7 | FUN_00442fc7 | Aktualizacja stanu produkcji: jeśli 0x45c66e → czyści +0x37c/+0x378/+0x380; jeśli +0x368 < 0xc → 0xb: ustawia uVar9=0, uVar10=0, uVar1=+8, uVar7=+0x10, uVar8=+4, bVar6=0xf; 2→LAB_00443021: uVar1=+0xad0, kopiuje +0xa68→+0xa84 (7 intów) | 0x45c66e, +0x368, +0x37c, +0x378, +0x380, +0xad0, +0xa68, +0xa84 |\n

Uwagi:
- Pełny pseudokod: odpowiednie pliki w \.ai/re_out_batch*/functions/\.

