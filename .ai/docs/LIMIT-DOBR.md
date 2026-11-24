# LIMIT DÓBR — stan na 23.11.2026 i plan powiększenia

Dokument referencyjny: **ile surowców (dóbr) może obsłużyć silnik CNMX, co dokładnie to
ogranicza i co trzeba zmienić, jeśli kiedyś trzeba będzie dodać dobro 67+**.
Aktualizowany przy każdej zmianie granic. Powiązany handoff: `HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md`
(sekcja 10 = skrót tego dokumentu).

---

## 1. TL;DR

| pytanie | odpowiedź |
|---|---|
| Ile dóbr działa **dziś**? | indeksy **0..66** (67 pozycji) — aktywnie używane 1..66 |
| Ile wynosił limit **przed CNMX**? | `0x42` = 66 → indeksy 0..65 |
| O ile podnieśliśmy limit? | **+1** (granica `0x42` → `0x43`), tyle było trzeba na węgiel 66 |
| Czy nowy surowiec ≤ 66 wymaga zmian w kodzie? | **Nie** — wystarczą dane (`logicstock` + `logicproduction`) |
| Czy nowy surowiec 67+ zadziała? | **Nie** — potrzebna relokacja tablic + ~50 granic (plan poniżej) |
| Czy struktury są przygotowane na 127? | Częściowo: walidatory i stride już `0x7F`, ale **pętle runtime nie** |

**Zasada nadrzędna:** `0x7F` (127) jest **zakazane** dopóki Phase 2 nie jest zrobiony i
przetestowany. Granica `0x43` (67) to maksimum dla obecnej puli dóbr.

---

## 2. Skąd biorą się liczby

| symbol | wartość | znaczenie w silniku |
|---|---|---|
| `0x37` | 55 | limit **budynków** i **dóbr** w oryginalnym silniku CnMod 1.2 |
| `0x42` | 66 | limit **dóbr** w exech (`cmp eax,0x42` → dobra 0..65) |
| `0x43` | 67 | obecna granica aktywna — dobra 0..66 (węgiel) |
| `0x7F` | 127 | pojemność strukturalna (walidatory, `NEW_GOOD_MAX`, `NEW_STRIDE`, `NEW_ELEM_SIZE`) |

Granica walidatorów jest już `0x7F`, ale **to nie znaczy**, że silnik obsługuje 127 dóbr —
liczniki w runtime nadal sięgają 66 (`0x43`). To najczęstsze nieporozumienie przy tym projekcie.

---

## 3. Warstwy limitu (stan 23.11.2026)

| # | warstwa | pojemność | stan | uwagi |
|---|---|---|---|---|
| 1 | walidator `goodtypes` (`0x4159F1`) | 127 | **OK** (`0x42`→`0x7F`) | `Data/logic/goodtypes.ini` może mieć rekordy 0..126 |
| 2 | walidatory `house_type` (`0x41542C`), `jobs_type` (`0x4163FA`) | 127 | **OK** (`0x7F`) | nie dotyczy dóbr, ale struktury są szerokie |
| 3 | struktura rekordu plemienia | `NEW_STRIDE 0x7F`, `NEW_ELEM_SIZE 0xB2B0` | **OK** | tablice per-plemień przeniesione w ogon |
| 4 | `revmap[]` w `house_type` (`+0x37C`) i `vehicletype` (`+0x78`) | **66** | **limit** | `house`: `0x37C + 0x108 = 0x484` = licznik `logicproduction` → indeks 66 wchodzi na licznik; omijane strażnikiem `hook_gate_431f37`. `vehicle`: 66 wpisów wypełnianych w `0x414F24` |
| 4b | `prodmap[]` w `house_type` (`+0x4D8`) | **66** | **limit (martwy)** | **tylko zapis** (`0x415849`), **zero odczytów**; indeks 66 trafia w `+0x5E0` (bajt flagi). Nie ma wypełniacza. Pominięte w starszym planie Phase 2 |
| 5 | `unit+0x21C` `stan[good]` | **66** dwordów (0x108, do +0x324) | **limit** | dobro 67 → `+0x328` = licznik produkcji → kolizja |
| 6 | `unit+0x328` (liczniki produkcji) i `unit+0x430` (liczniki zużycia) | **66** każdy | **limit** | pętle `0x433E13` / `0x433E36` |
| 7 | granice indeksu dobra w runtime (`cmp …,0x42` → `0x43`) | **67** | **OK dla 1..66** | 44 wpisy jednobajtowe `0x43` w `patches_ext.h` |
| 8 | pętle `0x37` (55) — rejestracja krajobrazu, parser `logicgood`, AI tragarza | **55** | **limit dla 56+** | patrz §5 |
| 9 | tablica kandydatów w `0x45FC5A` (2 × 66 dword na stosie) | **66** | **limit** | guard `0x0005FD04` (`0x42`) — świadomie przywrócony 10.11 |

> **Poprawka 24.11 (inwentarz P1):** lista zapasów `house_type` ma **66** slotów, nie 15:
> wpisy 12 B od `+0x64` zajmują `+0x64…+0x37B` (66 × 12 = `0x318`, dokładnie do `revmap`),
> ilości `+0x118` (66 × 4), frakcje `+0x220`. Parser (`0x41575C`) dopuszcza 67 wpisów
> (`cmp [esi+0x60], 0x43`) — wpis 67 nadpisałby `revmap[0..2]`.
> Szacunek kosztu powiększenia: `PHASE2-REV2-PLAN.md`.
| 10 | `vehicletypes` `logicgood` (dopuszczone dobra w pojeździe) | **55** | obejście | hook `0x44B9BD` (licznik `logicgood`) |
| 11 | format zapisu gry | layout 66 | **limit** | zmiana rozmiaru tablic = konflikt z istniejącymi save'ami |
| 12 | dane (`houses.ini`, `goodtypes.ini`) | dowolne | **OK** | `logicstock`/`logicproduction` — brak limitu 66 w formacie |

Wniosek: **dobra 1..66** przechodzą przez wszystkie warstwy; **67+** blokuje warstwa 4/5/6/8/9/11.

---

## 4. Zweryfikowane miejsca limitu (disasm, 23.11.2026)

Punkty potwierdzone instrukcjami (nie zgadywanką). Stan: `patches_ext.h` = 773 wpisy.
W tabeli podany jest **adres bajtu natychmiastowej** (imm) — instrukcję zawsze poprzedza o 1–3 B.

| VA (imm) | instrukcja | co ogranicza | stan |
|---|---|---|---|
| `0x414F19` | `push 0x42` | wypełnienie `revmap[]` (-1) w rekordzie **vehicletype** (`0x511310`, stride `0x1DC`), tablica `+0x78` → 66 wpisów | nietknięty |
| `0x415443` | `push 0x42` | wypełnienie `revmap[]` (-1) w rekordzie **house_type** (`0x5113A0`, stride `0x624`), tablica `+0x37C` → 66 wpisów | nietknięty |
| `0x415849` | `mov [esi+eax*4+0x4D8], ecx` | zapis `prodmap[good] = indeks produkcji`; indeks 66 → `+0x5E0` (kolizja z flagą) | nietknięty |
| `0x412B98` | `cmp ecx,0x37` / `jle` | rejestracja landscape type'ów: pętla po `good_types` (`0x511420`, stride `0xD0`) → dobra **0..55** | nietknięty |
| `0x415149` | `cmp eax,0x37` / `jg` | parser `logicgood`: flaga „dopuszczone dobro" w rekordzie **pojazdu** (`esi+0x2C`) → dobra **1..55** | nietknięty (obchód: hook `0x44B9BD`) |
| `0x433E13` | `push 0x42` | bilans stanów: 66 iteracji po `unit+0x328` (liczniki produkcji) | nietknięty |
| `0x433E36` | `push 0x42` | 66 iteracji po `unit+0x430` (liczniki zużycia) | nietknięty |
| `0x438B95` | `push 0x42` | tablica 66 wpisów w rekordzie budynku (`esi+1`) | nietknięty |
| `0x4568DF`, `0x456908` | `push 0x42` | pętla po 66 wpisach tablicy (krok `0x50`) w strukturze jednostki | nietknięty |
| `0x456D18` | `push 0x42` | 66 wpisów listy dóbr jednostki (krok 8 B) | nietknięty |
| `0x457486` | `push 0x42` | 66 wpisów flag dóbr (krok 8 B) | nietknięty |
| `0x467939` | `cmp [ebp-8],0x37` / `jle` | **AI tragarza (druga funkcja)**: pętla 0..55 | nietknięty |

> **Uwaga do planu Phase 2:** stary plan wskazywał „Carrier AI `0x467617`". W obecnym obrazie
> pętla `0x37` w AI tragarza jest pod **`0x467939`**; `0x467608` to *inna* pętla (już zpatchowana
> `0x37`→`0x43`, wpis `0x00067608`).

### 4.1. Granice już podniesione do `0x43` (przykłady z 44 wpisów jednobajtowych)

`0x4319E1`, `0x431A92`, `0x43194E` (odczyt ilości dobra), `0x431F84`, `0x431FAB`, `0x431FD2`
(helper/setter `revmap`), `0x497D63` (lista dóbr magazynu), `0x44B279`, `0x42C93E`, `0x4B52F`
(statusy i skan slotów), `0x4C6BF7`, `0x4AC6E9` (panele UI), `0x7E7D0`, `0x8A254` (ikony/loader),
`0x467608` (AI tragarza: instrukcja `0x467605`, `cmp [ebp-8],0x37`→`0x43`, pętla 0..66),
`0x45FAF7` (instrukcja `0x45FAF7`: `cmp [ebp-4],0x35A0`→`0x3670` — pętla po rekordach
`good_types` krokiem `0xD0`: **55 → 66 rekordów**, czyli dobra 0..65),
`0x46D386` (instrukcja `0x46D386`: `cmp [ebp-4],0x37`→`0x42` — planista transportu gałąź 2,
dobra 1..66), **`0x45FD14`** (instrukcja `0x45FD11`: `cmp [ebp-4],0x2CB0`→`0x35A0` — planista
HQ 55→66, dodany 23.11).

### 4.2. Granice `0x42` przywrócone świadomie (nie wolno ich ruszać)

| wpis | adres w obrazie | powód |
|---|---|---|
| `0x0005FD04` | imm `0x45FD04` (instrukcja `0x45FCFE`: `cmp [ebp-0x2A0],0x42` / `je`) | `0x45FC5A` ma dwie równoległe tablice 66 dword na stosie — przy `0x43` `array1[66]` nadpisuje `array2[0]`, a `array2[66]` pole struktury `+0x214` (poprawka 10.11) |
| `0x000BC03B` | imm `0x4BC03B` (instrukcja `0x4BC039`: `cmp edi,0x42` / `je`) | fałszywy traf: łańcuch równości id, nie limit pętli (10.11) |
| `0x000A7333`, `0x000A7434`, `0x000A7EF7`, `0x000A7FB3` | panel magazynu | filtr `good <= 0x42` (1..66) — tu `0x42` jest **pożądany** |
| `0x000A8501` | panel HQ | filtr listy max surowców `good <= 0x42` — **pożądany** |
| `0x0006D386` | instrukcja `0x46D386` (imm `0x46D389`) | planista transportu gałąź 2: `0x37`→`0x42` (1..66) — **pożądany** |

### 4.3. Fałszywe trafienia `0x42` (NIE są limitami dóbr)

Audyt wykrywa też `0x42` jako zwykłą stałą: `0x4A1C08` (wybór zakładki UI 0x40/0x41/0x42),
`0x4ACD2E` (id panelu), `0x4D8956`, `0x4DCF13` (UI), `0x42B1xx` (bajty danych, nie kod).
**Nie patchować na ślepo** — każde trafienie trzeba potwierdzić kontekstem (§7).

---

## 5. Stan danych (23.11.2026)

- `Data/logic/goodtypes.ini`: 70 rekordów `[goodtype]`, **65 unikalnych `type`**, zakres 1..67.
  Duplikaty `type`: 27 (`beer`/`wine`), 49 (`cannon`/`ammunition`/`gunpowder`),
  59 (`iron ore`/`coal`), 60 (`gold ore`/`gems ore`). Brak 50 i 51.
  `type 66` = `coal`, `type 67` = `tar` (**bez slotu w budynkach — martwe**).
- `CN.PLMOD/types/houses.ini`: 57 bloków `[logichousetype]`, 408 `logicstock` (max good 66),
  66 `logicproduction` (max good 66).
- `CN.PLMOD/types/cnmx_goods.ini`: rejestr dóbr modowanych (`good`, `landscapetype`, `job`,
  `house`, `carry_type`, `carry_source`, `icon_fallback`) — patrz `HANDOFF-2026-11-01-REJESTR-DOBR-INI.md`.
- `CN.PLMOD/types/goodcategories.ini`: mapa `good → kategoria` (węgiel 66 → 3).
- Odtwórz stan: `python .ai\scripts\report_goods_pool.py`.

---

## 6. Jak dodać nowy surowiec o indeksie ≤ 66 (bez zmian w kodzie)

1. `Data/logic/goodtypes.ini`: nowy blok `[goodtype]` z `name`, `type <N>`, `landscapetype`,
   flagami `isInputGoodFlag` / `isProducedInHouseFlag` / `isProducedOnMapFlag`.
2. `CN.PLMOD/types/houses.ini`: w bloku producenta `logicproduction <N>`; w bloku odbiorcy
   (HQ / magazyn / chata) `logicstock <N> <maks> <1|0>`.
3. `CN.PLMOD/types/cnmx_goods.ini`: wpis `[modded_good]` (ikona, job, house, carry_type/carry_source).
4. `CN.PLMOD/types/goodcategories.ini`: `good <N> = <kategoria>` (opcjonalnie).
5. Grafika/sprite: `goodgraphics.cif` + `logicgood <N>` → paleta (`good_stone` itd.).
6. Zawód: `CN.PLMOD/tribetypes12/tribetypes.ini` → `jobDefaultGood <job> <N>` /
   `jobEnablesGood <job> <N>` (tylko gdy zawód ma wytwarzać to dobro).
7. Normalizacja danych: `python .ai\scripts\ini_normalize.py` → `plikow zmienionych 0`.
8. Test w grze + sprawdzenie logu: `logs/cnmod_hook.log` (sonda `[g431F37]`, `[stockWrite]`,
   `[fc5a]`), brak `logs/crash.txt`.

Uwagi: `jobDefaultGood 56 66` **nie wolno** zmieniać na `5` (odrzucona teoria `selgood`).
Wolne indeksy w danych to obecnie 50 i 51 (brak rekordów `goodtypes`) — ale przed użyciem
trzeba sprawdzić, czy nie są zajęte w `houses.ini`/`cnmx_goods.ini`.

---

## 7. Jak powiększyć limit do 67..126 (Phase 2) — plan i kryteria odbioru

Kolejność (każdy krok z osobnym testem; **nie robić wszystkiego naraz**):

| krok | co | kryterium odbioru |
|---|---|---|
| P1 | audyt: skrypt `.ai\scripts\audit_good_bounds.py` po każdym patchu | lista trafień 0x42/0x37/0x38 maleje, każde zmienione miejsce opisane w tym dokumencie |
| P2 | `unit+0x21C` 66 → 127 dwordów (+ przesunięcie `+0x328`, `+0x430` i wszystkich pól za nimi) | `stan[good]` dla 67..126 nie wchodzi w sąsiednie pola; **zmiana layoutu → stare save'y niekompatybilne** |
| P3 | `house_type+0x37C` `revmap[]` 66 → 127 (+ `logicproduction` przesunięty) | `revmap[126]` nie wchodzi w `logicproduction`; strażnik `hook_gate_431f37` aktualizowany (`REVMAP_COUNT`) |
| P4 | granice `0x43` → `0x7F` (~44 wpisy) | audyt: 0 z 44 pozostało na `0x43` tam, gdzie trzeba `0x7F` |
| P5 | pętle `0x37` → `0x7F` (`0x412B98`, `0x415149`, `0x467939`, kategoria `0x45CB72`/`0x45CC7B`) | krajobraz dobra 67 rejestrowany; `logicgood` pojazdu akceptuje 67; AI tragarza widzi 67..126 |
| P6 | tablica kandydatów `0x45FC5A` (2 × 66 → 2 × 127 dword na stosie) + guard | brak nadpisania `array2[0]` / pola `+0x214` (guard `0x0005FD04` zmienić świadomie) |
| P7 | hooki `cnmod_hook`: offsety `unit+0x21C`, `+0x328`, `+0x430`, `revmap`, `REVMAP_COUNT` | logi sond nie pokazują OOB |
| P8 | dane: `goodtypes.ini` do 127 rekordów, `houses.ini` `logicstock`/`logicproduction` dla nowych dóbr | `ini_normalize.py` → 0 zmian |
| P9 | test w grze: zapis/wczytanie, produkcja, transport, HUD, magazyny, targ | brak `crash.txt`, wszystkie funkcje dla dobra 66 **i** nowego 67 |

Ryzyka (najważniejsze): **format zapisu** (P2/P3 zmieniają rozmiar rekordów → stare save'y),
kolejność P2/P3 (przesunięcia offsetów), hooki CNMX (`main.cpp`) ze sztywnymi offsetami,
`revmap` przy 0x484 (`logicproduction`), brak testu na 127 dóbr (trzeba dodać tymczasowe
dane testowe i je usunąć).

Pełny starszy plan: `PHASE2-LIMIT-EXPANSION-PLAN.md` (uwaga: zawiera **błędny adres**
AI tragarza — poprawiony w §4 tego dokumentu).

**Plan aktualny (24.11.2026): [`PHASE2-REV2-PLAN.md`](PHASE2-REV2-PLAN.md)** — po inwentarzu
P1: twarde liczby odwołań (unit stride `0xC58` = 449, house `0x624` = 57), dwie mapy
w `house_type` (`revmap` i pominięte wcześniej `prodmap`), lista zapasów 66 slotów
(nie 15), warianty rozszerzenia z kosztem oraz etapy S1–S5 z kryteriami odbioru.

---

## 8. Narzędzia

| skrypt | co robi |
|---|---|
| `python .ai\scripts\audit_good_bounds.py` | audyt granic w `.text` po nałożeniu patchów: `0x42`/`0x43`/`0x37`/`0x38`, ile zpatchowanych; `--list` = lista, `--context` = 8 instrukcji kontekstu |
| `python .ai\scripts\phase2_inventory.py --samples` | inwentarz Phase 2: displacementy pól rekordów (`unit`, `house_type`) + stałe rozmiarów (`0xC58`, `0x624`, …) |
| `python .ai\scripts\phase2_maps.py` | mapy `good→indeks`: wypełniacze `push N`+`rep stos(d/b)`, odczyty/zapisy z rejestrem indeksu |
| `python .ai\scripts\phase2_imm_scan.py` | kompletność: czy tablice są adresowane przez `add reg, imm` |
| `python .ai\scripts\phase2_stride_forms.py` | formy odwołań do stałych rozmiaru rekordu (`imul/add/push/mov/cmp`) — triage fałszywych trafień |
| `python .ai\scripts\report_goods_pool.py` | stan puli dóbr w `goodtypes.ini` + `houses.ini` (duplikaty, luki, max indeks) |
| `python .ai\scripts\verify_patch_5fd14.py` | statyczna kontrola patcha `0x5FD14` w binarce (przed/po, kolizje) |
| `python .ai\scripts\check_hq55.py` | weryfikacja transportu węgla w logu (`logs/cnmod_hook.log`, ostatnia sesja) |

---

## 9. Zasady (nie łamać)

1. `0x7F` dla dóbr — zakazane do czasu zrobienia i przetestowania Phase 2.
2. `0x0005FD04` (guard `0x42`) — nie ruszać bez powiększenia tablic `0x45FC5A`.
3. `revmap[]` ma 66 wpisów — pilnuje tego strażnik `hook_gate_431f37`; nie usuwać.
4. `jobDefaultGood 56 66` — nie zmieniać na `5`.
5. Każda zmiana granicy = wpis w `etapa_gen/patches_ext.h` + test w grze + wpis w tym dokumencie.

---

## 10. Powiązane

- [`HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md`](HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md) — §10: skrót zakresu (działa 1..66), dowód z logu.
- [`PHASE2-LIMIT-EXPANSION-PLAN.md`](PHASE2-LIMIT-EXPANSION-PLAN.md) — plan 66 → 127 (historyczny, z błędnym adresem AI tragarza).
- [`HANDOFF-2026-11-01-REJESTR-DOBR-INI.md`](HANDOFF-2026-11-01-REJESTR-DOBR-INI.md) — rejestr dóbr modowanych w INI, uzasadnienie limitu 66.
- [`RE-2026-11-16-CENSUS-DOBR.md`](RE-2026-11-16-CENSUS-DOBR.md) — limity `0x37`/`0x42` w kontekście (krajobraz, `revmap`, `vehicletypes`).
- [`jak-dodac-budynek-lub-surowiec.md`](jak-dodac-budynek-lub-surowiec.md) — procedura dodania dobra/budynku.
- [`../re/re_structures.md`](../re/re_structures.md) — offsety `house_type`, `unit`, `tribe`, `good_type`.
