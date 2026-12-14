# HANDOFF 2026-12-14 — wycofanie dobra testowego 67 (smoła/tar) i przywrócenie węgla 66

## 1. Zgłoszenie

Użytkownik (14.12, po naprawie crasha zapisu): *„Działa. Możemy przywrócić węgiel zamiast
smoły, a smołę usunąć?"*

**Decyzja:** tak — smoła (good 67) to było **dobro testowe** wprowadzone w sesji 02–06.12
(stąd rusztowanie „TEST N" w hooku). Wycofujemy **wszystkie dane smoły** i przywracamy
**węgiel 66** wszędzie, gdzie smoła go zastąpiła.

**Co zostaje (świadomie):** kod Phase 2 — S4a (limit dóbr 126, rekord stosu `0x278`) i hook
migracji starych zapisów. To fundament Phase 2, niezależny od tego, czy dobr 67 ma dane;
migracja zapisów jest potrzebna, bo S4a zmienił stride rekordu zapisywanego do pliku.

---

## 2. Inwentaryzacja: gdzie była smoła

Skan `.ini` (CP1250) w `CN.PLMOD` + `Data\logic` + `Data\text` pod kątem samodzielnego `67`
(bez komentarzy) — **9 miejsc**, wszystkie usunięte:

| plik | wpis smoły | co zrobiono | backup |
|---|---|---|---|
| `CN.PLMOD\tribetypes12\tribetypes.ini` | `allowgood 67` ×5, `jobEnablesGood 56 67` ×5, `toProduceGoodNeedHouse 67 57` ×5 | **usunięte** (15 linii) | `*.bak_notar_20261214_233124` |
| `CN.PLMOD\types\houses.ini` | `logicstock 67 150 1` (HQ), `logicproduction 67` + `logicstock 67 15 0` (smolarz) | **usunięte**, przywrócony węgiel 66 | `*.bak_notar_20261214_231943` |
| `CN.PLMOD\types\goodcategories.ini` | `67 = 3` (zakładka UI) | **usunięty** (zostaje `66 = 3`) | `*.bak_notar_20261214_233124` |
| `CN.PLMOD\types\landscape_good_map.ini` | `91 = 67` (tooltip UI) | **usunięty** | `*.bak_notar_20261214_231943` |
| `Data\logic\goodtypes.ini` | `landscapetype 91`, `landscapeToHarvest 91`, `landscapeToPickup 91`, `landscapeToStore 91`, `atomicForHarvesting 24` | **usunięte**, `landscapetype 91 → 1` (§3) | `*.bak_notar_20261214_231943` |
| `Data\logic\landscapetypes.cif` | blok `%02%type 91` (`name "tar"`, `transition 3 91 2 -1 67`) | **usunięty blok** (9 linii) | `*.bak_notar_20261214_232108` |
| `Data\engine2d\inis\landscapes\landscapes.cif` | obiekt `EditName "tar pile 01"` (`LogicType 91`) | **usunięty blok** (23 linie) | `*.bak_notar_20261214_232108` |
| `Data\text\pol\strings\gameobjects\goods.ini` | `stringn 67 "Smoła"` + `string "Smoły"` | **usunięte** (zostaje `stringn 66 "Węgiel"`), nagłówek CIF `0x8B → 0x89` | `*.bak_notar_20261214_233207` |
| `cnmod_hook\src\main.cpp` | gałąź testowa „TEST N": `g_nG42DA65Log67`, `bool is67` | **usunięta** (tylko logowanie, bez zmiany zachowania) | w commicie |

Nie ruszone (to **atomic**, nie dobro): `Data\logic\jobtypes.ini` `allowatomic 67` (job „joiner"),
`Data\logic\humanjobexperiencetypes.ini` `type 67` („scout general", job 27),
`Data\logic\goodtypes.ini` `atomicForProduction 67` (id atomicu).

### 2.1. Dowód, że wycofanie jest kompletne

- `CN.PLMOD\tribetypes12\tribetypes.ini` po zmianie jest **bajt w bajt identyczny** z
  `CN.PLMOD2\tribetypes12\tribetypes.ini` (20.10, stan sprzed sesji testowej) —
  `160956 B` = `160956 B`, `sha` równy. Diff obu plików **przed** zmianą pokazywał
  dokładnie 15 dodanych linii (5 plemion × 3) i **zero** usuniętych.
- `CN.PLMOD\types\houses.ini` po zmianie jest **bajt w bajt identyczny** z
  `houses.ini.bak_test67_20261202-174859` (backup sprzed testu 67) — diff = 0 różnic.
- `Data\logic\goodtypes.ini` — blok `type 67` wrócił do postaci waniliowej z **jednym**
  wyjątkiem: `landscapetype 1` zamiast waniliowego `7` (§3).

---

## 3. Decyzja techniczna: `landscapetype` dobra 67 = **1**, nie 7

Waniliowe `goodtypes.ini` ma dla dobra 67 `landscapetype 7` — **kolizja** z drewnem
(good 5, `landscapetype 7`). W wanilii nie było to groźne, bo pętla mapy krajobrazu
kończyła się na rekordzie 55 (`cmp 0x37` @ `0x412B98`). Po S4a pętla idzie **0..126**
(cave `0x4F2680`):

```
mov  (%eax),%edx                  ; edx = record[0] = landscapetype
cmp  $0x2,%edx
jb   .skip                        ; tagi 0 i 1 POMIJANE
mov  %ecx,0x510C60(,%edx,4)       ; map[landscapetype] = good
.skip:
inc  %ecx                         ; ecx = numer dobra (slot rekordu)
add  $0xD0,%eax
cmp  $0x7F,%ecx
jl   loop
```

Zatem przy `landscapetype 7` dobr 67 zapisałby `map[7] = 67` — **sterty drewna
oddawałyby smołę** (dobre 5 zapisuje `map[7] = 5` wcześniej, więc smoła by je
nadpisała). To dokładnie ta kolizja, którą S4a rozwiązał tagami 89/90/91.

**Rozwiązanie:** dobr 67 dostaje `landscapetype 1` — tag „void", **pomijany** przez cave
(`cmp $0x2; jb .skip`). To dokładnie wzorzec dóbr waniliowych nieosiągalnych
(57 `clothing`, 58 `salt`, 59/60 `… ore`, 61 `clay`, 62 `marble`, 63 `sulfur`, 65 `pitch` —
wszystkie mają `landscapetype 1`). Pole `landscapeTo*` i `atomicForHarvesting` usunięte
→ dobr 67 jest całkowicie martwe (jak w wanilii).

**Dowód po zmianie** (`.ai/scripts/check_landscape_map.py`, symulacja obu pętli):
mapa `0x510C60` różni się od waniliowej **tylko** o trzy wpisy zamierzone —
`map[88]=66` (węgiel), `map[89]=56` (textile), `map[90]=64` (saltpeter).
`map[7]` = 5 (drewno) — bez zmian. `map[91]` zniknął. **Brak kolizji tagów.**

---

## 4. Zmiany w kodzie (repo)

| plik | zmiana |
|---|---|
| `cnmod_hook/src/main.cpp` | usunięta gałąź testowa „TEST N" dla dobra 67 (`g_nG42DA65Log67`, `bool is67`) w `hook_gate_42da65` — **tylko logowanie**, zachowanie nietknięte |
| `.ai/scripts/gen_s4a_landscape_data.py` | `NEW` bez typu 91 (smoły); `WITHDRAWN = [(91, "tar (smoła)", 67, "tar pile 01")]` — verify **bleduje**, jeśli typ 91 wróci; **idempotencja `--write`** (bloki już obecne są pomijane — wcześniej powtórne uruchomienie duplikowało 89/90/91) |
| `.ai/scripts/check_landscape_map.py` | **nowy** — kontrola spójności: różnice mapy vs wanilia, kolizje `landscapetype`, typy w `landscapetypes.cif`, sterty w `landscapes.cif`, spójność `landscape_good_map.ini`, martwe dobra testowe, `houses.ini` |

`cnmod_hook.dll` przebudowany (gra zamknięta): **281 600 B**,
SHA256 `EC6B10B14DAF010DCC20E701BD880F2D4741C147CACADF1F900A637B741B9540`,
backup `G:\Games\CnMod-backups\cnmod_hook-20261214-232539-final-notar.dll`.
`EtapC.dll` **nietknięty** (113 664 B, SHA `357F4BC9…6B7858`), tabela 903 wpisów.

---

## 5. Weryfikacja

| co | wynik |
|---|---|
| `.ai/scripts/check_landscape_map.py` | **OK** — mapa: tylko `88/89/90`; kolizje: brak; typ 91 w `.cif`: **nie**; sterty `tar`: **brak**; `landscape_good_map.ini`: `88/89/90` → 66/56/64; `houses.ini`: węgiel 66 tak, slot 67 nie |
| `python .ai/scripts/gen_phase2_s4a.py --verify` | **OK** (903/903 — tabela nietknięta) |
| `python .ai/scripts/gen_s4a_landscape_data.py --verify` | **OK** (round-trip C→T→C identyczny, 89/90 są, 91 nie ma) |
| `python .ai/scripts/audit_good_bounds.py` | exit 0 |
| `python .ai/scripts/test_save_migration.py` | **OK** (5 zapisów — migracja starego formatu) |
| `python .ai/scripts/ini_normalize.py` | **0 plików zmienionych** (CP1250/CRLF/BOM w porządku) |
| `cif2txt` round-trip `.cif` | identyczny bajt w bajt (po usunięciu bloków przeliczono nagłówek CIF) |
| `tribetypes.ini` vs `CN.PLMOD2` | **identyczne bajt w bajt** |
| `houses.ini` vs backup sprzed testu | **identyczne bajt w bajt** |
| zapis `.sav` z smołą | **brak** — wszystkie 5 zapisów ma stary format (`0x184`/`0x188`) i 0 sztuk dobra 67 ⇒ usunięcie nazwy „Smoła" nie psuje żadnego istniejącego zapisu |

---

## 6. Test w grze (do zrobienia)

1. Nowa gra albo wczytanie dowolnego zapisu — brak crashu, `logs/crash.txt` pusty.
2. W panelu **Praca** nadal jest wiersz **„Węgiel ∞"** (zawód 56, smolarz).
3. Chaty smolarza **produkują węgiel 66** (nie smołę): `logicproduction 66`,
   magazyn chaty `logicstock 66 15 0`.
4. HQ: zakładka towarów pokazuje **„Węgiel"**, **bez** pozycji „Smoła".
5. Węgiel ze ziemi do HQ nadal działa: `[stockWrite] htype=1 good=66 +1`.
6. Regresja: drewno, żywność, stosy na mapie bez zmian (**drewno NIE zamienia się
   w smołę** — to główne ryzyko tej zmiany).
7. W `logs/cnmod_hook.log` nie ma wpisów `good=67`.

### Kryteria obalenia

- smolarz produkuje smołę / w UI jest „Smoła" ⇒ zostały dane dobra 67
  (przeszukać `CN.PLMOD` i `Data` pod `67`);
- drewno zamienia się w smołę ⇒ zły `landscapetype` dobra 67 (musi być 1, nie 7);
  sprawdzić `python .ai\scripts\check_landscape_map.py`;
- crash przy wczytaniu ⇒ sprawdzić, czy `cnmod_hook.dll` to build z 14.12 23:25
  (SHA `EC6B10B1…9540`) i czy w logu jest `[save] pula stosow: MIGRACJA …`.

---

## 7. Świadomie nietknięte

| co | dlaczego |
|---|---|
| `EtapC.dll`, `etapa_gen/patches_ext.h` (903 wpisów) | kod Phase 2 (limit 126, rekord `0x278`, mapa krajobrazu) — fundament, niezależny od dóbr testowych |
| hook migracji zapisów (`0x42688A`) | S4a zmienił stride rekordu zapisywanego do pliku → migracja wymagana dla starych zapisów (handoff 14.12 CRASH-SAVE) |
| `jobDefaultGood 56 66` | AGENTS.md: nie wolno ruszać |
| typy krajobrazu 89/90 (textile/saltpeter) | naprawa kolizji tagów, niezależna od smoły |
| `landscape_good_map.ini` `88 = 66` | węgiel zostaje w mapie UI |
| `hook_gate_431f37` | AGENTS.md: zostaje |

---

## 8. Pliki

| plik | status |
|---|---|
| `cnmod_hook/src/main.cpp` | zmieniony (usunięte „TEST N") |
| `.ai/scripts/gen_s4a_landscape_data.py` | zmieniony (bez typu 91 + idempotencja) |
| `.ai/scripts/check_landscape_map.py` | **nowy** |
| `.ai/docs/HANDOFF-2026-12-14-WYCOFANIE-SMOLY-PRZYWRACENIE-WEGLA.md` | **nowy** — ten dokument |
| `.ai/docs/INDEX.md` | wpis w sekcji 1 |
| `.ai/docs/LIMIT-DOBR.md` | §4.4a.2 — stan dóbr po wycofaniu smoły |
| `AGENTS.md` | §9 — stan projektu (smoła wycofana) |
| dane gry (`Data\`, `CN.PLMOD\`) | **poza gitem** — 8 plików, backupy `*.bak_notar_20261214_*` obok plików |

---

## 9. Nadal otwarte (bez zmian)

- test w grze **S4a** (8 kryteriów w handoffie 13.12 §7) i **S1**,
- **S3-B1** (`unit+0x21C`) — test pending,
- **S2** (`vehicletype`, 3 tablice per-dobro + `.rdata 0x4F6590`, 40–60 patchów),
- **S4b** (druga AI tragarza `0x467939`) — zablokowana przez S2,
- M1 narzędzia GUI (`cnmx-toolkit`) — czeka na zielone światło użytkownika.
