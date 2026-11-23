# Phase 2: Limit Expansion 66 → 127 (0x7F) — Implementation Plan

**Data:** 2026-11-11
**Cel:** Pełne wsparcie dla 127 dóbr (0..126) w narzędziu moderskim `cnmx-toolkit`.

---

## 1. Zmiany strukturalne (najbardziej inwazyjne)

### 1.1 `stan[]` w rekordzie jednostki (unit record)
- **Obecnie:** `unit + 0x21C` — 66 dwordów (0x108 B), kończy się na `0x324`
- **Cel:** 127 dwordów (0x1FC B), kończy się na `0x418`
- **Przesunięcie:** Wszystkie pola po `0x324` przesuwają się o **+0xF4** (0x1FC - 0x108)
- **Pola dotknięte (przykłady):**
  - `0x328` → `0x41C` (stock66 prod counter array, 66 entries)
  - `0x430` → `0x524` (stock66 consume counter array, 66 entries)
  - `0x538` → `0x62C` (FUN_00431FA7 stock fraction)
  - `0x430` → `0x524` (FUN_00431F80 stock fraction 2)
  - Wszystkie offsety w `FUN_00433F1E` (iteruje 0x42 razy od 0x328 i 0x430)
  - Offsety w `FUN_0044A0D9` (scheduler, local_328 * 0x4A80)

**Strategia:** Zamiast przesuwać ręcznie wszystkie offsety (ryzyko błędu), używamy **Etap 1 relokacji** — generator `gen_engine_ext.py` automatycznie przelicza offsety tablic per-plemienia/per-jednostkę przy zmianie `NEW_STRIDE` i `NEW_ELEM_SIZE`.

### 1.2 Revmap w `house_type`
- **Obecnie:** `house_type + 0x37C` — 66 wpisów (0..65), indeks 66 = OOB → `logicproduction` (+0x484)
- **Cel:** 127 wpisów (0..126)
- **Rozmiar:** 127 * 4 = 0x1FC B (zamiast 0x108 B)
- **Dostęp:** 3 miejsca w `FUN_00430FDA` (f430FDA) + `FUN_00431F37` + `FUN_00431CED` + `FUN_00431FA7` + `FUN_00431F80` + `FUN_00431944` + `FUN_0043179D` + `FUN_004316F3` + `FUN_00431DDF` + `FUN_00431B53`

---

## 2. Pętle z limit 0x42 (66) → 0x7F (127)

| Adres | Funkcja | Typ limitu | Patch |
|---|---|---|---|
| `0x467617` | Carrier AI (`FUN_00467617`) | `cmp local_c, 0x37` → `cmp local_c, 0x7F` | **KRYTYCZNE** |
| `0x431FA7` | GetStockFraction | `param_1 < 0x42` → `param_1 < 0x7F` | |
| `0x431F80` | GetStockFraction2 | `param_1 < 0x42` → `param_1 < 0x7F` | |
| `0x431944` | GetStockAmount | `param_1 < 0x42` → `param_1 < 0x7F` | |
| `0x433F1E` | Stock balancer | `iVar4 = 0x42` (2× pętle) → `0x7F` | |
| `0x44A0D9` | Scheduler | `local_18 = 0x624` loop limit, `local_4c8[0x66]` → `0x7F` | |
| `0x4316F3` | HQ Gate | Special cases only — **usuń, użyj revmap** | Hook |
| `0x431DDF` | HQ Gate | Special cases only — **usuń, użyj revmap** | Hook |
| `0x431B53` | HQ StockWrite | Special cases only — **usuń, użyj revmap** | Hook |
| `0x43179D` | HQ HasStock | Special cases only — **usuń, użyj revmap** | Hook |
| `0x431CED` | GetMaxStock | Używa revmap index — OK po rozszerzeniu | |
| `0x497BC8` | Warehouse draw | Loop `local_8 + 1 < 0x42` → `0x7F` | |
| `0x431F37` | Revmap lookup | Bounds check `param_1 < 0x7F` dodany w hooku | Hook |
| `0x4760BF` | Pickup | `local_8 + 1 < 0x42` → `0x7F` | |
| `0x45CBBE` | Category mapping | Returns 5 for >0x37 — **usuń/zmień** | Hook |
| `0x4328DC` | Revmap init | Loop `0x14` (20) — OK, to inicjalizacja | |
| `0x434D02` | Stock iterator | Uses `DAT_00510BF4 + 0x18` — dynamiczny limit | OK |
| `0x42CF8F` | IsSpecialGood | Tylko 0x10-0x17, 0x38 — **rozszerz na 0x7F?** | Nie, to flaga "specjalne" |

---

## 3. HQ Special Cases — usuwanie (przeniesienie do hooków)

Funkcje z hardcoded `param_1 == 0xF / 0x1C / 0x1D`:
1. `FUN_004316F3` (gate accept) — 3× `cmp`
2. `FUN_00431DDF` (gate stock) — 3× `cmp`
3. `FUN_00431B53` (stock write) — 3× `cmp`
4. `FUN_0043179D` (has stock) — 3× `cmp`
5. `FUN_00431944` (get amount) — 3× `cmp`
5. `FUN_00431FA7` / `FUN_00431F80` — limit `0x42`

**Rozwiązanie:** Hooki w `cnmod_hook` interceptujące te funkcje i delegujące do generycznej logiki revmap. Patchy EtapC **nie** zmieniają tych funkcji (zbyt skomplikowane).

---

## 4. Kolejność implementacji (bezpieczna)

### Krok 1: Generator Etap 1 — aktualizacja stałych
- `NEW_GOOD_MAX = 0x7F` (już jest)
- `NEW_STRIDE` / `NEW_ELEM_SIZE` — przeliczenie dla rozszerzonego `stan[]`
- Uruchomienie `gen_engine_ext.py` → wygenerowanie patches_ext.h z nowymi relokacjami

### Krok 2: Patchy EtapC — ręczne (dla pętli nieobsługiwanych przez generator)
- Carrier AI `0x467617`: `cmp 0x37` → `cmp 0x7F`
- Stock balancer `0x433F1E`: 2× `mov iVar4, 0x42` → `0x7F`
- Warehouse draw `0x497BC8`: `cmp 0x42` → `cmp 0x7F`
- Pickup `0x4760BF`: `cmp 0x42` → `cmp 0x7F`
- Scheduler `0x44A0D9`: lokalne tablice i pętle

### Krok 3: Revmap patches
- `FUN_00430FDA` stack array (już zrobione w Phase 1: 67 wpisów) → rozszerzyć do 127
- `FUN_00431F37` bounds check (hook)
- `FUN_00431CED` capacity table index (auto po rozszerzeniu revmap)

### Krok 4: Hooki cnmod_hook — HQ special cases + bounds
- `hook_gate_4316f3`, `hook_gate_431ddf`, `hook_gate_431b53`, `hook_gate_43179d`
- `hook_gate_431f37` (revmap bounds)
- `hook_gate_4316f3` deleguje do `FUN_00431F37` + `FUN_00431CED`

### Krok 5: Testy
- Nowy surowiec 67, 100, 126
- Produkcja, transport, HQ, save/load

---

## 5. Narzędzia pomocnicze

1. **Skrypt audytu offsetów** — porównanie starych vs nowych offsetów w unit record
2. **Symulacja patchy** — weryfikacja na kopii EXE przed buildem
3. **Logi runtime** — liczniki w hookach do weryfikacji pokrycia

---

## 6. Szacunkowy rozmiar zmian

| Komponent | Liczba patchy | Trudność |
|---|---|---|
| Generator Etap 1 (auto) | ~50 relokacji | Niska (jednorazowe uruchomienie) |
| Ręczne pętle (EtapC) | ~12 patchy | Średnia |
| Revmap (EtapC) | ~3 patchy | Niska |
| Hooki HQ (cnmod_hook) | 4 hooki | Średnia |
| **RAZEM** | **~70 patchy** | **Wysoka (inwazyjność)** |

---

## 7. Ryzyka i mitigacje

| Ryzyko | Prawdopodobieństwo | Mitigacja |
|---|---|---|
| Przesunięcie offsetów unit record zepsuje inne systemy | Wysokie | Generator Etap 1 robi to automatycznie; testy regresji |
| Zapomnienie jednej pętli 0x42 | Średnie | Audyt skryptowy (zrobiony) + capstone verification |
| Hooki HQ nie chwycą wszystkich wywołań | Niskie | Logowanie w hookach + porównanie z ETAPC_NOPATCH=1 |
| Save/load corruption przy zmienionym layoucie | Średnie | Test save/load z good 66 i 126 w HQ/stock |

---

## 8. Start: Krok 1 — Uruchomienie generatora Etap 1

```bash
cd G:\Games\CnMod 1.2
python .ai\scripts\gen_engine_ext.py --exe CN.PLMOD.exe --out etapa_gen\patches_ext.h
```

To wygeneruje nową tabelę patchy z poprawionymi relokacjami dla 127 dóbr.