# HANDOFF 2026-11-25 — audyt formatu zapisu pod etap S3 (rekord `unit`)

## 1. Co zostało zrobione

**Tylko analiza — zero zmian w kodzie i danych.** Nie zmieniono `patches_ext.h`, nie
przebudowano DLL, nie dotknięto `Data/` ani `CN.PLMOD/`.

Zamknięto otwarty punkt z 24.11 („audyt formatu zapisu → S3"):

1. Rekord `unit` w zapisie gry jest **surowym blatem**; `stride` jest w pliku i **czytany
   z pliku** przy wczytaniu.
2. Zmiana stride'u (`0xC58` → cokolwiek) **unieważnia wszystkie istniejące zapisy**.
3. `unit` ma per-dobro **tylko** `can_produce[]` (bajty, już 127 B) i `stan[]`
   (**67 dwordów** — dobro 66 zajmuje `+0x324`, starej „dziury" już nie ma).
4. Pola `+0x328` / `+0x430`, które plan S3 przypisywał jednostce, to **tablice budynku**
   (`pBld`, stride `0x7E0`).
5. `stan[]` to **status UI** (panel „Praca", licznik niesienia) — **nie występuje
   w ścieżce transportu**. Czyli **S3 nie blokuje transportu dóbr 67+**; blokuje go pętla
   planisty `0x45FC5A` z guardem `0x0005FD04` (objętym zakazem z `AGENTS.md` §4).
6. W rekordzie `unit` jest 204 B zawsze-zero w ogonie (`+0xB8C..+0xC57`) — wystarczy na
   save-safe wariant `stan[]` jako 127 bajtów.

Pełny raport z dowodami: [`AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md`](AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md).

## 2. Dowody (skrót)

| fakt | dowód |
|---|---|
| `unit` zapisywany blatem | `uhdx` (`0x3E41C6`) → `hoixahax` (`0x3E41EA`), deskryptor: `count=1000`, `stride=0xC58`, `written=236`; `24 + 236·(4+0xC58) = 746 728 B` = payload, `+4` prefiks = długość `uhdx`; `/8 B` za końcem = `hoixamdx` |
| brak własnego serializatora | konstruktor `0x430CC1` z `0x40B2FA`: 7. argument (custom serializer `+0x28`) = 0; zapis idzie gałęzią `0x430E30` (`0x42A3DD(base, stride)`) |
| stride z pliku | `0x430D1B`: `0x42A090` czyta 24 B deskryptora z pliku → `0x430D97 mov edx,[esi+8]` → `imul` → `base + stride*index` |
| pula = jeden `malloc` | `0x40B2AE mov ebx,0x3037C0` (=1000·0xC58) + `0x40B2B3 call 0x4E55BD` |
| koszt zmiany stride | 438 `imul reg,reg,0xC58`, 8 `add reg,0xC58`, 3 `push 0xC58`, 1 rozmiar puli |
| `+0x328`/`+0x430` = budynek | `0x433E13`/`0x433E36` działają na `esi`; `[esi+0x14]` porównywane z `1` (HQ) i `0x25`; w zapisie gry pod `+0x14` rekordu `ahdx` stoją typy 1/2/7/9/10/12/13/14/40/57 |
| `stan[]` poza transportem | inwentarz `+0x21C`: 8 funkcji w klastrze `0x42C91C`, `0x44B226`, `0x44B2FA`, `0x44B51C`, `0x44B5CB`, `0x44B5D9`, `0x44B5E7`, `0x44B5F9`; **zero** w `0x4316xx`/`0x45Cxxx` |
| limit transportu 67+ | `0x45FD11 cmp [ebp-4],0x35A0` (66·0xD0 = rekordy dóbr `[0x511420]`), `0x45FCFE cmp [ebp-0x2A0],0x42` (guard `0x0005FD04`), wyniki do 2 × 66 dwordów na stosie |
| wolne w `unit` | 236 rekordów: `+0xB8C..+0xC57` = 204 B zawsze zero (poza kolejką zadań `+0x390..+0xA5B`) |

## 3. Narzędzia dodane w tej sesji

| plik | rola |
|---|---|
| `.ai/scripts/sav_audit_unit.py` | parsuje `uhdx`/`ahax`, sprawdza matematykę payloadu, drukuje bloki „zawsze zero" w rekordzie 0xC58 |
| `.ai/scripts/scan_const_refs.py` | klasyfikuje wszystkie odwołania do dowolnej stałej (domyślnie `0xC58`) w `.text` |
| `.ai/scripts/scan_disp_refs.py` | inwentarz odwołań do `+0x218`/`+0x21C`/`+0x220` w zadanym zakresie |
| `.ai/scripts/sav_ahax_density.py` | mapa zajętości dla dowolnego chunka tablicy (`ahax`) o zadanym stride |
| `.ai/scripts/check_doc_encoding.py` | kontrola UTF-8 bez BOM i 0 × U+FFFD w plikach dokumentacji |
| `.ai/tmp/bld_idx.py` | indeksy per-dobro w rekordach budynków (test przypisania offsetów; plik roboczy) |

## 4. Decyzja do podjęcia (użytkownik)

| wariant | co robi | koszt | zapisy | ryzyko |
|---|---|---|---|---|
| **A** (plan z 24.11) | `unit` stride `0xC58` → `0xF34`, `stan[]` 127 dwordów | ~450 + ~28 miejsc | **stare niekompatybilne** | wysokie |
| **B** (save-safe) | `stan[]` → 127 **bajtów** w `+0xB8C`, stride bez zmian | ~30 miejsc + 2–3 stuby | stare i nowe OK | niskie, lokalne (status UI) |
| **C** (rekomendacja) | **odłożyć S3**; przygotować prawdziwe prerequisite: budynek `+0x118`/`+0x328`/`+0x430` + pętla `0x45FC5A` | osobny etap | — | — |

## 5. Następne kroki

1. **Test S1 w grze** (nadal otwarty z 24.11): węgiel 66 jak dotąd, brak `logs/crash.txt`,
   `logs/etapc.log` z 13 wpisami PHASE2-S1 „ok", zapis + wczytanie.
2. Po decyzji: albo wariant B (mały, save-safe), albo przepisanie S3 na warstwę budynku
   (osobny plan: `+0x118` indeksacja — numer dobra czy pozycja wpisu `logicstock`? —
   oraz `+0x3F0..+0x63F` jako kandydat na 592 B wolnego).
3. S2 (`vehicletype`) i tak czeka na decyzję — bez zmian.

## 6. Czego ten audyt nie rozstrzyga

* Indeksacji `+0x118` budynku (numer dobra vs pozycja wpisu `logicstock`).
* Czy `stan[]` jest przeliczane po wczytaniu zapisu **przed** otwarciem panelu „Praca"
  (przy wariancie B to jedyne realne ryzyko funkcjonalne).
* Czy tablice budynku zmieszczą się w 592 B wolnego (`+0x3F0..+0x63F`) bez powiększania
  rekordu `0x7E0` — 3 × 244 B = 732 B > 592 B.
