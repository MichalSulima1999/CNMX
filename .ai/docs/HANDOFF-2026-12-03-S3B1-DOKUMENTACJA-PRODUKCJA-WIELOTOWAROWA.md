# HANDOFF 2026-12-03 — S3-B1 (kód gotowy) + dokumentacja produkcji wielotowarowej + przygotowanie testu N

**Data:** 2026-12-03
**Status:** S3-B1 **wdrożone w kodzie** (test w grze do wykonania), dokumentacja modelu
produkcji **spisana i zweryfikowana disasm-em**, test N (dobro 67) **przygotowany**
(dane + sonda), **nie wykonany**.

---

## 1. Co zrobiono w tej sesji

### 1.1 Dokumentacja: model produkcji wielotowarowej (nowy plik)

**[`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md)** — obowiązujący opis
produkcji w silniku (nie tylko opis danych). Każda teza ma adres i kryterium obalenia.

Najważniejsze ustalenia (wszystkie potwierdzone disasm-em 03.12):

| # | Ustalenie | Dowód |
|---|---|---|
| 1 | Produkuje **pracownik**, nie budynek; jeden cykl = **jedno** `selgood` (`unit+0x1C`) | `0x473695` (bramka + slot + miejsce), `0x468BAE` (`0x431B53(bld, selgood, …)`) |
| 2 | `logicproduction` **nie steruje produkcją** — czyta je wyłącznie panel `0x4C227C` (vtable `0x4F7504`) | skan `.text`: jedyne odczyty `+0x484/+0x488` = `0x4C23FD`; brak `call` do `0x4C227C` |
| 3 | Mapa `house_type+0x4D8` (`good → index logicproduction`) jest **zapisywana i nigdzie nie czytana** | 0 odczytów w całym `.text` |
| 4 | `logicstock` = sloty budynku (`{good, qty, flag}` 12 B), **max 66 wpisów** (`0x41575C`); flaga `0` = wyjście, `≠0` = wejście | `0x4316F3` / `0x431DDF` / `0x4319D7` |
| 5 | `logicproduction` = **max 20** pozycji (`0x41581D`) | disasm |
| 6 | **Przepis produkcji jest w rekordzie dobra**, nie w budynku: `productionInputGoods` → `goodRec+0x50/+0x54/+0x58/+0x80/+0xA8` | `0x4755F9` (weryfikacja), `0x468A43` (zużycie) |
| 7 | Wybór dobra: `jobDefaultGood` (`prodmap+0x330`) ma **pierwszeństwo absolutne**; `jobEnablesGood` (`prodmap+0xD8`) to fallback | `0x44A0D9` (pseudokod + disasm) |
| 8 | Bramki: `0x42DA65` (can_produce + `0x42DB20` + slot), `0x4316F3` (slot wyjściowy/wejściowy), `0x431DDF` (miejsce), `0x42DB20` (membership + can_produce) | disasm wszystkich czterech |
| 9 | `can_produce[]` ustawia scheduler `0x44A98A` (bramki technologii `0x42D803/0x42D97D/0x42C597` + tablica `allowgood` `0x510BC4`) | `0x44AA4D`, `0x44AB37` |

**Krytyczna nowa wiedza (03.12):** `0x44A0D9` **resetuje `selgood` tylko wtedy**, gdy
dobro zniknęło z `jobEnablesGood` (`0x42DB20` → 0). Samo `can_produce == 0` **nie**
resetuje `selgood` — warunek wyboru to `(selgood == 0 || can_produce[selgood] == 0)`.
Dodatkowo: `0x42DB20` wymaga **zarówno** członkostwa na liście, **jak i**
`can_produce[good]`.

### 1.2 Korekty starych dokumentów (wiele były nieaktualne lub obalone)

| Plik | Co poprawiono |
|---|---|
| `goods-mechanism-analysis.md` | **Częściowo obalony** — §2.2 (layout), §2.3/§3.2/§3.5 („tribe_house+8 → potter handler"), §3.3 (`0x4C23D8` to panel UI, nie pętla produkcji), §3.4 (dispatcher `0x46BD2F` → `0x46BDC1` → `0x473695`), §6 ( tabela patchy: jaskinia `0x30D4F/0xF2340` usunięta 21.10), §7–§10 + banner na początku |
| `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` | §7 („wolne miejsce” — trzy kandydatury obalone 29.11), §8 wariant B (prawdziwa lokalizacja: zapasowe bajty `stan[]`), §9/§10 |
| `LIMIT-DOBR.md` | wiersz 5 (`unit+0x21C` → 0..126, S3-B1), §3 wniosek, §4 liczba wpisów (889), §5 dane (dobro 67 = „smoła”, dane testowe), §6 krok 2 (**`logicstock` wyjściowy jest konieczny**, `logicproduction` tylko UI), P2 (zastąpione), ryzyka |
| `PLAN-2026-11-29-S3B-TABELA-STATUSOW.md` | nagłówek (status: wdrożone 02.12), §11 (decyzje użytkownika rozstrzygnięte 29.11) |
| `final-status.md`, `re-analysis-comprehensive.md`, `re-findings.md`, `raport-audyt-patchy-etapc-i-coal.md` | banner „[OBALONE]” z odsyłaczem do nowego dokumentu |

### 1.3 S3-B1 — stan kodu (bez zmian w tej sesji)

* `etapa_gen/patches_ext.h`: **889 wpisów** (32 miejsca + 68 chunków cave `0x4F241C..0x4F263A`).
* `.ai/scripts/gen_phase2_s3b.py` (`--write`/`--verify`), `.ai/scripts/test_phase2_s3b_layout.py` → **OK**.
* `EtapC.dll` **112 128 B**, SHA256 `693553106012D01CC2EB5917C93FE87B0568303ECA19F450EB0F42924040E56D`
  (build 02.12, gra zamknięta), backup `G:\Games\CnMod-backups\EtapC-20261202-174501-pre-s3b.dll`.
* **Test w grze: nadal do wykonania** (kryteria w `PLAN-2026-11-29-S3B-TABELA-STATUSOW.md` §8).

---

## 2. Test N (dobro 67) — przygotowanie

### 2.1 Dlaczego test nie działał (diagnoza 02–03.12)

* `[prodFinish] selgood=66` — 23/23 zdarzeń w ostatniej sesji logu, **zero** `selgood=67`.
* `[fc5a] good=67` = 0 trafień.
* Bramki dla 67 przechodzą (`[gate 4316F3 REVMap] htype=1 good=67 -> 1`,
  `[g431F37] htype=57 good=67 -> slot=2`), ale `0x44A0D9` **nigdy nie dochodzi** do fallbacku:
  `jobDefaultGood 56 66` ma pierwszeństwo i przechodzi bramkę, bo chata ma slot wyjściowy
  `logicstock 66 15 0`.
* Wniosek: **brak slotu wyjściowego dla 66 w chacie** = default 66 odpada → AI sięga po
  `jobEnablesGood 56 67`.

### 2.2 Co zmieniono (tymczasowe dane testowe — poza commitem)

`CN.PLMOD/types/houses.ini`, blok `[logichousetype]` z `logictype 57` (chata smolarza):

```
- logicstock 66 15 0      <-- USUNIĘTY (tylko na czas testu N)
  logicstock 67 15 0      <-- slot wyjściowy smoły (był już w danych testowych 02.12)
```

* Backup: `CN.PLMOD/types/houses.ini.bak_testN_20261203-213425`
* Skrypt: `.ai/tmp/block_coal_in_chata.py` (`--apply` / `--revert`) — przywraca z backupu.
* `python .ai\scripts\ini_normalize.py` (dry-run) → **plikow zmienionych 0**.

Stan pozostałych danych testowych 67 (z 02.12, nadal nałożone):
`tribetypes12/tribetypes.ini` — `allowgood 67`, `jobEnablesGood 56 67`, `toProduceGoodNeedHouse 67 57`
(5 plemion); `houses.ini` — HQ `logicstock 67 150 1`, chata `logicproduction 66/67`.
Backup: `*.bak_test67_20261202-174859`.

### 2.3 Sonda diagnostyczna w `cnmod_hook` (tymczasowa)

`hook_gate_42da65` logował tylko dobra „modowane” (66) — dla 67 nie było widać bramki.
Dodano **osobny licznik** `g_nG42DA65Log67` (limit 300) i warunek `good == 67`, żeby
`[gate 42DA65] … good=67 AL=… listCount=… canprod[67]=…` pojawiał się niezależnie od limitu 1200.

* `cnmod_hook.dll` przebudowany (gra zamknięta): **280 064 B**, SHA256
  `35C02F307096AB0AC827C4C2A6E4836129BBED25EC1C898263B9FFD516E0957E`.
* Backup poprzedniej wersji: `G:\Games\CnMod-backups\cnmod_hook-20261203-223400-pre-testN.dll`.
* `EtapC.dll` **nietknięty** (nadal build S3-B1 z 02.12).
* Offset logu przed testem: **102 403 290 B** (zapisany w `.ai/tmp/testN_log_offset.txt`).

### 2.4 Procedura testu (do wykonania przez użytkownika)

1. Uruchom grę przez launcher (CnMod 1.2).
2. Wczytaj zapis testowy `Saves\singleplayer\savegames\user_004.sav` (02.12).
3. **Kluczowe:** potrzebny jest **NOWY pracownik** (jednostka z `selgood = 0`) —
   dotychczasowy smolarz ma `selgood = 66` i **sam się nie zmieni** (§1.1, pkt 7).
   Wybór: **zbudować nową chatę smolarza** albo **zwolnić i przyjąć nowego pracownika**
   w istniejącej chacie.
4. Poczekaj na cykl produkcji (kilka minut) i zapisz grę.
5. Wyjdź z gry.

Oczekiwane w logu (po offsecie 102 403 290 B):

```
[gate 42DA65] … job=56 good=67 AL=1 … canprod[67]=1 …
[g431F37] … htype=57 good=67 -> slot=N
[gate 4316F3 REVMap] … htype=57 good=67 flag=1 -> 1
[prodFinish] SMOLARZ … selgood=67
[stockWrite] htype=57 good=67 +N
[fc5a] htype=1 good=67   (planista: smoła do HQ)
[stockWrite] htype=1 good=67 +M
```

### 2.5 Kryteria odbioru / obalenia

| # | Kryterium | Obalenie |
|---|---|---|
| 1 | `crash.txt` = 0 B | crash → S3-B1 do wycofania (`git revert` + stary DLL) |
| 2 | `etapc.log`: „patches applied: 889/889 ok” | inaczej → EtapC niekompletny |
| 3 | `[prodFinish] selgood=67` ≥ 1 | brak → nie wracać do S3-B1, tylko diagnozować dobór dobra |
| 4 | `[stockWrite] htype=57 good=67 +N` | brak → problem z zapisem do magazynu |
| 5 | `[fc5a] htype=1 good=67` → `[stockWrite] htype=1 good=67 +M` | brak → transport 67 nie działa (pętla planisty) |
| 6 | wiersz „Praca” dla 67 — **w S3-B1 nie podnoszono granic panelu** (`0x4C6BF7`, `0x4AC6E9`), więc **brak wiersza 67 jest oczekiwany** (S3-B2) | — |
| 7 | po teście: przywrócić dane (`--revert` ×2), `ini_normalize.py` → 0 | — |

### 2.6 Po teście — obowiązkowe sprzątanie

```bat
python .ai\tmp\block_coal_in_chata.py --revert   :: houses.ini (bak_testN_20261203-213425)
python .ai\tmp\apply_test_data_67.py --revert     :: houses.ini + tribetypes.ini (bak_test67_20261202-174859)
python .ai\scripts\ini_normalize.py               :: dry-run: plikow zmienionych 0
```

Po przywróceniu danych **nie wykonujemy testu N ponownie** — dobro 67 wraca do stanu
„martwego” (jest w `goodtypes.ini`, ale nie ma budynku, który je produkuje).

---

## 3. Zmienione pliki (do commita)

* `.ai/docs/PRODUKCJA-WIELOTOWAROWA.md` (nowy)
* `.ai/docs/goods-mechanism-analysis.md`, `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md`,
  `LIMIT-DOBR.md`, `PLAN-2026-11-29-S3B-TABELA-STATUSOW.md`, `final-status.md`,
  `re-analysis-comprehensive.md`, `re-findings.md`, `raport-audyt-patchy-etapc-i-coal.md`,
  `INDEX.md` (poprawki + nowy wpis), `HANDOFF-2026-12-03-*.md` (nowy)
* `.ai/scripts/gen_phase2_s3b.py` (nowy), `.ai/scripts/test_phase2_s3b_layout.py` (nowy)
* `etapa_gen/patches_ext.h` (889 wpisów — S3-B1)
* `cnmod_hook/src/main.cpp` (sonda `good == 67` w `hook_gate_42da65` — diagnostyka testu N)

Pliki pomocnicze (poza commitem, `.ai/tmp/` jest ignorowany): `block_coal_in_chata.py`,
`apply_test_data_67.py`, `check_chain_67.py` (dodany `--testn` + sprawdzanie
`[prodFinish]`), `grep_log_67.py`, `grep_log_pat.py`, `vtable_check.py`, `enc_check.py`.

---

## 4. Co było próbowane wcześniej (do informacji użytkownika)

| Zmiana | Status |
|---|---|
| `0x43 → 0x7F` w 7 akcesorach ilości budynku (P-B, 26.11) | **wdrożone, działa** |
| `0x0005FD14` (`0x35A0 → 0x6720`, planista, 23.11) | **wdrożone, działa** |
| `0x000C634E` (`0x38 → 0x7F`) | **cofnięte 27.11** — zapis poza bufor stosu |
| `0x15843` (zapis `logicproduction` → `house_type+0x8`) | **wdrożone**, ale realnie używane tylko przez gałęzie htype 38/39 — nie inicjuje produkcji |
| `0x6BD36` (dispatcher zawodów >47) | **wdrożone** — kieruje do `0x46BDC1` → `0x473695` (tick produkcji) |
| jaskinia `0x30D4F` / `0xF2340` („tribe_house init”) | **usunięta 21.10** (crash `0xC000001D`) — model był obalony |
| `0x4C6BF7`, `0x4AC6E9` (`0x43 → 0x7F`) | **nigdy nie próbowane** — S3-B2 |
| `0x0004B279 0x43 → 0x7F` (pętla statusów) | **nigdy nie próbowane** — w S3-B1 ogon obsługuje cave |

---

## 5. Otwarte pytania (z kryteriami rozstrzygnięcia)

1. **Czy dwóch pracowników tego samego zawodu może mieć różne `selgood` jednocześnie?**
   Hipoteza: tak (wybór jest per unit), ale AI ustawia obu na default.
   Test: budynek z `logicworker 20 2`, ustawić jednemu 20, drugiemu 19 → w logu
   `[prodFinish]` oba dobra.
2. **Dokładne indeksy tablicy `allowgood` `0x510BC4`** (`[unit+0x10]`, `[unit+0x14]`,
   krok `0x4A80`/`0x38`) — nadal niepotwierdzone (w [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md) §10).
3. **Brak polskiego stringu dla dobra 67** (`Data/text/pol/strings/gameobjects/goods.ini`
   kończy się na id 66 „Węgiel”) — UI może pokazać pustą nazwę; do rozstrzygnięcia przy
   pełnym wdrożeniu dobra 67 (ikony + nazwa + kategoria).
4. **Znaczenie wyjątku `0x468A99`** dla `selgood` 57/58 — inny atomic (19/10) i osobny
   zapis (`0x433A5D`); do pełnego opisu.

---

## 6. Stan git na koniec sesji

* Ostatni commit przed tą sesją: `e7802dc` (plan S3-B).
* Ten commit: **dokumentacja + kod S3-B1 + sonda testu N** (bez pushu).
* Niezacommitowane pozostają: dane testowe w `CN.PLMOD/` (ignorowane przez git),
  pliki `.ai/tmp/` (ignorowane).
* **Obca praca, nie ruszać:** `cnmod_hook/src/hooks/hook_category.cpp` i `.h`
  (untracked, nie kompilowane przez `build.bat` — buduje tylko `src/main.cpp`).
