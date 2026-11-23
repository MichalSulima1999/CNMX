# HANDOFF 2026-11-17 — rekord stosów `0x184 → 0x188` (naprawa „węgiel z ziemi → HQ")

Status: **wdrożone i zbudowane, czeka na test w grze.** Commit: **nie** (decyzja użytkownika).
Poprzedni: [`HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md`](HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md).
Analiza: [`RE-2026-11-16-CENSUS-DOBR.md`](RE-2026-11-16-CENSUS-DOBR.md) ·
[`PROPOZYCJA-2026-11-17-STRIDE-0x188.md`](PROPOZYCJA-2026-11-17-STRIDE-0x188.md).

---

## 1. Co było przyczyną

Rekord stosu dóbr na ziemi (pula `0x512750`) miał **0x184 B**, a jego spis dóbr `+0x7C` —
**dokładnie 66 dwordów** (`memset 0x108`). `0x7C + 66*4 = 0x184` = koniec rekordu, więc
**dobro 66 (węgiel) trafiało we flagę „zainicjalizowany" następnego rekordu**:

- odczyt (`0x41BE52`, `0x41BEF1`, `0x41BF9F`) → 0 → planer `FUN_0045FA5C` nie widział węgla,
- zapis (`0x41B2BE`, `0x44742F`) → ustawiał flagę następnego rekordu na liczbę sztuk
  („widmowy" rekord o pozycji (0,0), ciche psucie puli).

P0 (16.11) potwierdził, że mechanizm podnoszenia z ziemi u tragarza działa (drewno, żywność),
więc wina leżała wyłącznie w miejscu dobra 66 w tablicach.

## 2. Co wdrożono

`etapa_gen/patches_ext.h`: **+75 wpisów** (697 → **772**), sekcja
`==== STRIDE REKORDU STOSOW 0x184 -> 0x188 (spis dobr 66 -> 67) ====`:

| grupa | ile |
|---|---|
| `imul r,r,0x184` | 66 |
| `add r,0x184` | 3 |
| `mov ebp,0x184` (`0x4267B9` — init pozycji **i** rejestracja puli) | 1 |
| `push 0x184` (`0x44723B` — `memset` rekordu) | 1 |
| `imul r,r,0x61` (**stride w dwordach**, `0x41BC35`, `0x41BCB0`) | 2 |
| pula `0x25E40 → 0x26480` (`0x4267A9`, 400 × 0x188) | 1 |
| `memset` spisu `0x108 → 0x10C` (`0x4473BA`, 66 → 67 dwordów) | 1 |

Nowy układ: `+0x7C` … `+0x188` = 67 dwordów, `0x7C + 0x10C = 0x188` = koniec rekordu.

## 3. Weryfikacja (wykonana)

- **75/75 wpisów sprawdzonych względem `CN.PLMOD.exe` na dysku**: w każdym `rva+off`
  leżą dokładnie oczekiwane bajty oryginalne (`84 01 00 00`, `61`, `40 5E 02 00`,
  `08 01 00 00`). Rozbieżności: 0. (Skrypt: `.ai/tmp/verify_offsets.py`.)
- Liczba wpisów w tablicy: 772 (`grep` po `{ 0x`), `EtapC.dll` **104 448 B**,
  skopiowany do roota przez `etapc\build.bat`.
- Gra była **zamknięta** w chwili podmiany DLL.

## 4. Czego jeszcze nie ma

- **Test w grze** — kryteria:
  1. `logs/etapc.log`: `patches applied: 772/772 ok`, brak `VirtualProtect FAILED`;
  2. węgiel leżący na ziemi → tragarz podnosi i niesie do HQ
     (`[pickup]` z `sel=66` lub `[stockWrite] htype=1`, `[frames] job=24 ad4=66`);
  3. brak `logs/crash.txt`, brak „widmowych" stosów w narożniku mapy;
  4. regresja: drewno/żywność z ziemi nadal podnoszone, transport budynek → HQ bez zmian.
- Wczytanie **starego zapisu** z węglem na ziemi (rekordy są odtwarzane z obiektów mapy —
  test ma to potwierdzić).

## 5. Wycofanie

Usunąć 75 wpisów z `etapa_gen/patches_ext.h` i przebudować `etapc\build.bat`.
Kopia sprzed zmiany: `etapa_gen/patches_ext.h.bak_stride188_20261117-225447` (697 wpisów).
Backup poza repo: `G:\Games\CnMod-backups\EtapC_772-stride188_20261117-225521.zip`.
Po wycofaniu trzeba też wyłączyć wpis `table[88] = 66` w hooku `0x412b62`, bo wróci
zapis poza spis dóbr.

## 6. Rozstrzygnięta rozbieżność `job=24` vs `job=6` (adres `0x1f709528`)

To **nie dwie jednostki i nie błąd logu**: w bramce `0x42DA65` **53 z 150** jednostek ma
więcej niż jedną wartość `job` (typowo `6 → 7/8`, `24 → 7`, `56 → 6 → 8`). Nasz tragarz:
44 zdarzenia `job=6` (linie 1092323–1092370), potem 53073 × `job=24` — obiekt powstaje
z domyślnym `job=6` i po ~1,3 s dostaje właściwy `job=24`. Bez wpływu na przyczynę.

## 7. Stan repo

- `etapa_gen/patches_ext.h` — 772 wpisy (zmieniony).
- `EtapC.dll` / `etapc/EtapC.dll` — 104 448 B (przebudowane).
- `.ai/docs/`: nowe `RE-2026-11-16-CENSUS-DOBR.md`, `PROPOZYCJA-2026-11-17-STRIDE-0x188.md`,
  ten handoff; zaktualizowane `PLAN-RE-…`, `INDEX.md`.
- `.ai/tmp/`: skrypty analizy (`pool_sites.py`, `stride_scope.py`, `dword_stride.py`,
  `patch_table.py`, `gen_proposal.py`, `verify_offsets.py`, `gate_jobs.py`).
- **Brak commita** — na życzenie użytkownika.
