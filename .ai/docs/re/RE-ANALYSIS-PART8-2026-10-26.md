# RE — Analiza partia 8 (rdzeń jednostek, 0x44xxxx)

Wybrane funkcje z `.ai/re_out_batch4/`.

| Adres | Nazwa | Rola (robocza) | Kluczowe wywołania / stringi |
|---|---|---|---|
| 0x44193d | FUN_0044193d | Tick stanu jednostki: jeśli +0xab8 != 1 → 0x45c6b1 + 0x442fc7, ustawia flagi +0xa60/+0xa61, wywołuje pętlę stanu 0x462c70, ustawia tribe house good = 2 | +0xab8, +0xa60, +0xa61, 0x462c70 |
| 0x44319a | FUN_0044319a | Główny tick jednostki: sprawdza 0x45c66e (czy aktywny), rozgałęzia po +0x368 (0x0d–0x13), wywołuje dispatcher 0x46bad7 (kluczowy!), 0x46b1b3, 0x469f83, 0x445e37, 0x445f3c, 0x469b86 | 0x46bad7 (dispatcher), +0x368 |
| 0x44b7b5 | FUN_0044b7b5 | Worker logic: wywołuje 0x44b9bd, sprawdza wynik | — |

Uwagi:
- 0x44319a to centralny tick jednostki, który wywołuje dispatcher 0x46bad7 — ten sam, który
  EtapC patchuje i cnmod_hook może tylko obserwować. Tu widać, gdzie dispatcher jest wywoływany.
- 0x44193d ustawia tribe house good na 2 (magazyn?) — istotne dla mechaniki magazynu.
- Pełny pseudokod: `.ai/re_out_batch4/functions/`.

Następny krok: partia 9 — zakres 0x45xxxx lub 0x46xxxx (produkcja).