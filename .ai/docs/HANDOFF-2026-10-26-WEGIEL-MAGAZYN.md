# HANDOFF 2026-10-26 — WĘGIEL: MAGAZYN (stan końcowy)

## 1. Stan obecny

**Problem:** Węgiel (dobro 66) nie pojawia się w magazynie (panel budynku, zakładka "Zapasy" i "Szczegóły zapasów"), mimo że:
- Smolarnia (chaty typu 57, zawód 56) działa poprawnie — po najechaniu myszką pojawia się napis "Węgiel" i ramka wokół surowca
- EtapC.dll zawiera 4 patchy funkcji wejściowej zmieniające `CMP reg,0x37` na `CMP reg,0x42`
- Logi: `patches applied: 683/683 ok`

**Przyczyna:** Funkcja `FUN_004a693b` (panel budynku/magazyn) ma **dwa** filtrowanie blokujące dobre > 0x37 (55):
1. **Filtrowanie na wejściu funkcji** — 4 patchy ESP `0x37 → 0x42` (RVAs: `0x000A7333`, `0x000A7434`, `0x000A7EF7`, `0x000A7FB3`) — **zastosowane**
2. **Filtrowanie wewnątrz pętli ciała** — `if (iVar7 < 0x38)` — **nie zastosowane** (to jest brakujący element!)

**Dlaczego smolarnia działa, a magazyn nie:**
- Smolarnia korzysta z mechanizmu `cnmod_hook` (hook `0x44A0D9`, `can_produce[66]=1`, `revmap[66]`), który jest całkowicie niezależny od patchów EtapC w panelu budynku
- Magazyn korzysta wyłącznie z patchów EtapC w `FUN_004a693b`

**Dlaczego wcześniejsze patchy (0x37→0x42) nie wystarczały:**
Zmiana `CMP reg,0x37` na `CMP reg,0x42` na wejściu funkcji pozwala dobrom 0..66 przejść przez **pierwszy** filtr, ale wewnątrz pętli działa niezależny filtr `iVar7 < 0x38`, który nadal blokuje dobro 66.

**Rozwanie wymaga dodania 4 patchi wewnętrznych:**
- RVA: `0x000A8022` — FUN_004a693b zakładka 5: wewnętrzny filtr iVar7<0x38→0x43
- RVA: `0x000A80FC` — FUN_004a693b zakładka 6: wewnętrzny filtr iVar7<0x38→0x43
- RVA: `0x000A81FA` — FUN_004a76fd zakładka 5: wewnętrzny filtr iVar7<0x38→0x43
- RVA: `0x000A82C6` — FUN_004a76fd zakładka 6: wewnętrzny filtr iVar7<0x38→0x43
- Każdy patch zmienia byte `0x38` na `0x43` w kodzie assemblera (CMP EAX,0x38 → CMP EAX,0x43)
- Pozwala to dobremu 66 przejść przez filtr (limit 0..66 zamiast 0..55)

**Pliki źródłowe dokumentacji:**
- `.ai/docs/re/RE-ANALYSIS-PART89-2026-10-26.md` — pełna analiza odcinka 89
- `.ai/docs/re/RE-ANALYSIS-CONSOLIDATED-2026-10-26.md` — konsolidacja wszystkich analiz
- `.ai/docs/HANDOFF-2026-10-24-WEGIEL-OBRAZEK-I-MAGAZYN.md` — poprzednie handoff (ikona i pierwszy etap)