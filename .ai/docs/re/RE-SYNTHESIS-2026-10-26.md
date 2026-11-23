# RE — Synteza końcowa (2026-10-26)

## Przepływ tick → produkcja
0x4078c8 (tick) → 0x40bd39 → 0x438f34 → 0x438f82 → 0x462c53 → 0x442f0b → 0x462c70 → 0x44193d (tick jednostki) → 0x44a98a (scheduler) → 0x44a0d9 (dispatcher)

## Kluczowe funkcje
- 0x42da65 — bramka produkcji (can_produce + prodmap + stan budynku).
- 0x42db20 — warunek przypisania pracy (can_produce + obecność w prodmap).
- 0x43e8a7 — job assignment (czyści stare sloty, ustawia nowy job).
- 0x44b5d9/0x44b5e7 — getter/setter stan[good] @ unit+0x21C+g*4.
- 0x44a98a — scheduler produkcji.
- 0x462c70 — produkcja jednostki (wybór dobra, 0x42cf4b/0x42cf57/0x42d202).
- 0x44193d — tick jednostki (tribe house good = 2, wywołuje 0x462c70).

## Wniosek: węgiel nie pojawia się w magazynie (PRZEŁOM)
- Węgiel (ID 66) jest produkowany na mapie (harvest, atomicForHarvesting 24), nie w budynku.
- Bramka 0x42da65 (house_type) wymaga stanu budynku (+0xb34, +0x83/+0x84).
- **can_produce[66] nie jest ustawiane** — warunki w 0x44a0d9 i 0x44a98a obejmują tylko g==0x38 (gdy local_18==0xf) lub g==0x39/0x3a (gdy local_18==0x10). Wegiel (66=0x42) nie pasuje.
- Rekomendacja: dodać warunek dla 0x42 w 0x44a0d9/0x44a98a lub ustawić can_produce[66]=1 w EtapC.

## Wniosek: brak obrazka
- Asset dla dobra 66 może być nieprzypisany lub nazwa assetu uszkodzona ("wonder semiramis schr..." — uszkodzona we wszystkich backupach).
- Rekomendacja: sprawdzić goodtypes.ini i assets dla ID 66.

## Dokumentacja
- Dekompilacja: 4858 funkcji (100%) w `.ai/re_out_batch1..21/`.
- Analizy partii: 80 plików `RE-ANALYSIS-PART*.md` + `RE-ANALYSIS-CONSOLIDATED-2026-10-26.md`.
- Wyszukiwania: 12 plików `RE-SEARCH-*.md`.