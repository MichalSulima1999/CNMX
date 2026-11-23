# RE — Analiza partia 27 (wywołania 0x44A0D9)

Wyszukiwanie po pseudokodzie: funkcje wołające `0x44A0D9` (FUN_0044A0D9, własność EtapC):

| Adres | Plik | Rola |
|---|---|---|
| 0x4346a2 | batch3 | — |
| 0x441ee3 | batch4 | — |
| 0x449d11 | batch4 | — |
| 0x449f2f | batch4 | — |
| 0x44a0d9 | batch4 | sama funkcja |
| 0x44b085 | batch4 | — |
| 0x473461 | batch11 | — |
| 0x4762d4 | batch11 | — |

Uwagi:
- 0x44A0D9 to funkcja należąca do EtapC (per AGENTS.md). Wywoływana z 7 miejsc (poza samą sobą).
- Pełny pseudokod: odpowiednie pliki w `.ai/re_out_batch*/functions/`.

Następny krok: analiza wybranych wywołań.