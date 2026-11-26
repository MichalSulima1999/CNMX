# HANDOFF 2026-11-26 — etap P-B: planista dóbr 1..126 + akcesory budynku

**Status: KOD WDROŻONY, `EtapC.dll` zbudowany. Czeka na test w grze (R + N).**

Powiązane: `PLAN-2026-11-26-PLANISTA-BUDYNEK.md` (plan z dowodami),
`LIMIT-DOBR.md` §3/§4.2/§7, `PHASE2-REV2-PLAN.md` §6.

---

## 1. Co zostało zmienione

**8 lokacji / 10 wpisów** w `etapa_gen/patches_ext.h` — **wszystkie to istniejące
wpisy**, zmieniony tylko bajt (lub 4 bajty) wartości; zero nowych wpisów, tabela
nadal **786** pozycji.

| # | RVA | VA | instrukcja | stare | nowe |
|---|---|---|---|---|---|
| 1 | `0x3194E` | `0x43194E` | `cmp ecx,0x43` | `43` | `7F` |
| 2 | `0x319E1` | `0x4319E1` | `cmp ecx,0x43` | `43` | `7F` |
| 3 | `0x31A92` | `0x431A92` | `cmp ecx,0x43` | `43` | `7F` |
| 4 | `0x31C84` | `0x431C84` | `cmp [esp+4],0x43` | `43` | `7F` |
| 5 | `0x31F84` | `0x431F84` | `cmp [esp+4],0x43` | `43` | `7F` |
| 6 | `0x31FAB` | `0x431FAB` | `cmp [esp+4],0x43` | `43` | `7F` |
| 7 | `0x31FD2` | `0x431FD2` | `cmp [esp+4],0x43` | `43` | `7F` |
| 8 | `0x5FD14` | `0x45FD14` | `cmp [ebp-4],0x35A0` | `A0 35 00 00` | `20 67 00 00` |

Uwaga: dla `0x43194E` istnieją **dwa** wpisy (`0x0003194E off=0` oraz
`0x0003194C off=2`) — późniejszy nadpisuje wcześniejszy, więc oba dostały `0x7F`.

**Build:** `etapc\build.bat` OK (gra zamknięta, brak procesu `CN.PLMOD`).
`EtapC.dll` **105 984 B**, SHA256 `AC1038CFADEE6775D5042141C038FE04E3D6AEDD46F43FFDCF3135AB724B5DA9`.
`cnmod_hook.dll` **nietknięty**.

**Weryfikacja:** `python .ai\scripts\gen_phase2_pb.py --verify` → **8/8** punktów
kontrolnych (disasm po nałożeniu tabeli: `cmp ecx,0x7f`, `cmp [esp+4],0x7f`,
`cmp [ebp-4],0x6720`). Audyt: `0x43` w `.text` 51 → 44, wpisy `0x7F` 98 → 108.

---

## 2. Dlaczego to wystarcza (i czego NIE trzeba robić)

Poprzedni szkic (25.11) przewidywał powiększenie tablic kandydatów `A`/`B`
z 66 do 127 dwordów i przesunięcie bazy ramki `0x2A0` → `0x488` (12+ patchy).
**Szkic obalony**:

1. `0x45F87E` (wariant planisty dla `[bld+0x2C] != 3`) **nie iteruje numerów dóbr** —
   chodzi po wpisach magazynu budynku (`bld+0x38`, krok `0x14`), a numer dobra
   czyta z wpisu (`mov eax,[edx-8]`). Dobra 67+ już tam przechodzą. **Zero zmian.**
2. `0x45FC5A` (`[bld+0x2C] == 3`) iteruje numery dóbr, ale **oba predykaty**
   (`0x4316F3`, `0x43179D`) wymagają slotu z `revmap` (`0x431F37`); przy 66 slotach
   magazynu **liczba trafień ≤ 66**. Tablice `A`/`B` (66) wystarczają.
3. Guard `0x0005FD04` (`cmp count,0x42`) **zostaje** — chroni `A[66]`/`B[66]`
   (nadpisanie z 10.11). **Zakaz z AGENTS.md nie został naruszony.**
4. Tabela dóbr `0x511420` jest od początku alokowana na **127 rekordów**
   (`mov esi,0x6730` @ `0x41595E`), a loader przyjmuje `< 0x7F` (`0x4159EF`).
   `0x6720 + 0xD0 = 0x6730` — zakres domyka się dokładnie w tabeli.

---

## 3. Zakres: co odblokowane, co nadal blokuje

**Odblokowane (kod):** budynek-instancja (`house_type` + akcesory `+0x118`,
`+0x328`, `+0x430`, `+0x538`) i pętla planisty transportu dla dóbr **1..126**.
Teoretycznie dobro 67+ może być produkowane w chacie, leżeć w magazynie budynku
i być transportowane do HQ.

**Nadal blokuje (poza tym etapem):**

| warstwa | etap |
|---|---|
| `vehicletype` (3 tablice per-dobro + tabela `.rdata` `0x4F6590`) | S2 |
| `unit+0x21C` `stan[]` (67 dwordów) i `unit+0x195` `can_produce` (66 B) | S3 |
| pętle `0x37` (55) — krajobraz, parser `logicgood`, AI tragarza | S4 |
| tabela `0x510C60` (tylko dobra 0..55) + lokalna tablica 67 dword w `0x4310xx` | S4 (patrz §5) |

---

## 4. Test w grze (do wykonania)

**Test R — regresja (obowiązkowy, najpierw):** wczytać istniejący zapis z węglem.
Oczekiwany łańcuch jak 23.11:
`[fc5a] htype=1 good=66` → `[act5] ad0=66` → `[stockWrite] htype=57 good=66 -1` →
`[frames] ad4=66` → `[stockWrite] htype=1 good=66 +1`. Zero `crash.txt`.

**Test N — nowe dobro 67 (dane tymczasowe, poza commitem):**
`goodtypes.ini` wpis `type 67`, `logicstock 67` w HQ, `logicproduction 67` w chacie.
Oczekiwane: ten sam łańcuch z `good=67`; zapis i wczytanie bez crashu.
Po teście **usunąć dane testowe** i sprawdzić, że gra wczytuje stary zapis.

**Kryterium obalenia zmiany #8:** brak `[fc5a] good=67` przy poprawnym rekordzie
`0x511420 + 67*0xD0` → szukać innej granicy w `0x45FCxx`, nie „naprawiać" tej.
**Kryterium obalenia #1–#7:** stan dobra 67+ niezerowy w magazynie, a akcesor
zwraca 0 → sprawdzić `hook_gate_431f37` (slot != -1 → wina danych, nie strażnika).

---

## 5. Pułapki na przyszłość (zapisane, NIE naprawiane teraz)

1. **`0x412B98`** (`cmp ecx,0x37` = 55) wypełnia tabelę `0x510C60[tag] = good`.
   Tabela jest zerowana na `0x2C0` B (176 dwordów), a **`0x452C34` zeruje tylko
   `0x10C` B (67 dwordów)** lokalnej tablicy w `0x4310xx`; indeks pochodzi właśnie
   z `0x510C60`. Rozszerzenie pętli `0x37` bez powiększenia tej tablicy →
   **przepełnienie stosu**. Kolejność dla S4: najpierw tablica, potem pętla.
2. **`0x4311AE`** (`cmp ebx,0x43`) czyta lokalną tablicę 67 dword
   (`[ebp-0x10c]`) w konstruktorze/inicjalizacji budynku — rozszerzenie wymaga
   analizy ramki (poza P-B).
3. **Domy typu 2** mają dodatkowe traktowanie dóbr 15/28/29 niezależne od `revmap`
   (do 69 trafień); guard `0x42` i tak utnie na 66 — zachowanie bez zmian.
4. **`0x46D079` / `0x46D173`** (`0x43`) to liczniki **slotów ładunku**, nie granice
   numeru dobra — nie ruszać.
5. **AGENTS.md** podaje nieaktualną granicę walidatora dóbr (`0x42`); faktycznie
   loader dóbr ma `cmp eax,0x7F` (`0x4159EF`), a tabela ma 127 rekordów.

---

## 6. Pliki zmienione w tej sesji

| plik | zmiana |
|---|---|
| `etapa_gen/patches_ext.h` | 10 wpisów: `0x43`→`0x7F` (7 lokacji) + `0x5FD14` `0x35A0`→`0x6720` |
| `EtapC.dll` | przebudowany (105 984 B, SHA256 `AC1038CF…5DA9`) |
| `.ai/scripts/gen_phase2_pb.py` | **nowy** generator/weryfikator etapu P-B |
| `.ai/docs/PLAN-2026-11-26-PLANISTA-BUDYNEK.md` | **nowy** plan z dowodami i kryteriami obalenia |
| `.ai/docs/LIMIT-DOBR.md` | §3 (wiersze 6/7/9, wniosek), §4.2 (`0x0005FD04`), §7 (P6), §8 (narzędzia), §9 (zasady 1–2) |
| `.ai/docs/PHASE2-REV2-PLAN.md` | status + wiersz etapu P-B w tabeli §6 |
| `.ai/docs/INDEX.md` | wpis tego handoffu |

---

## 7. Następny krok

1. Test R i test N w grze (użytkownik).
2. Jeśli zielone: zamknąć etap P-B w `PHASE2-REV2-PLAN.md` (status „TEST OK")
   i przejść do decyzji o S2/S3/S4.
3. Jeśli test N wykaże problem poza warstwą budynku/planisty — najpierw log
   `hook_gate_431f37` + `stockWrite`, potem dopiero kod.
