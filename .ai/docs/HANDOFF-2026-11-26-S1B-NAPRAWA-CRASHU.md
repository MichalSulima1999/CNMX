# HANDOFF 2026-11-26 — etap S1b: naprawa crashu `0x431D20` (dobra specjalne 18..22)

**Status: KOD WDROŻONY, oba DLL zbudowane. Czeka na test w grze (start + R + N).**

Powiązane: `LIMIT-DOBR.md` §3a.1, `PHASE2-REV2-PLAN.md` §6,
`HANDOFF-2026-11-24-PHASE2-S1-REVMAP-BAJTOWA.md`,
`HANDOFF-2026-11-26-PLANISTA-BUDYNEK.md`.

---

## 1. Objaw

Użytkownik zgłosił crash po włączeniu gry (26.11): `logs/crash.txt` —
`code=0xC0000005`, `EIP=0x00431D20`, `AV: READ @ 0x00B2D998`,
`EAX=0xFD960DCE`, `ECX=0x0A5AA1F8` (`[0x5113A0]`), `ESI=0xFF31FFFF`,
stos: `ret=0x431868`, argument `0xFF31FFFF`.

## 2. Przyczyna — defekt S1, nie P-B

1. `0x431D20` to `mov eax,[ecx+eax*4+0x68]` w `FUN_00431CED`; adres liczy się jako
   `pHt + (htype*131 + slot)*12 + 0x68`, więc **`slot` był śmieciem**.
2. Stos pokazuje wywołanie z `0x431863` (`call 0x431ced`) z argumentem `0xFF31FFFF`.
3. `FUN_00431F37` dla dóbr **specjalnych 18..22** ma **hardkodowane odczyty dword**
   starego `revmap`:
   - `0x431F6F  mov eax,[ecx+0x3C0]` — stary `revmap[17]` (dobro 20),
   - `0x431F77  mov eax,[ecx+0x3BC]` — stary `revmap[16]` (dobra 18/19/21/22).
4. S1 zamieniło `revmap` (`+0x37C`) na **mapę bajtową 127**. Bajty `+0x3BC..+0x3BF`
   to teraz `revmap[64..67]` = `FF FF 31 FF` (`revmap[66]=0x31=49`, potwierdzone
   logiem `[g431F37] good=66 -> slot=49`), więc dword = **`0xFF31FFFF`** —
   dokładnie wartość ze stosu.
5. Log kończy się na dobru 18 (`[cmp-gate] caller=0045fcbd htype=9 good=18 ... -> -13500671`,
   czyli `0xFF31FF01` w EAX), a `0x431F37` dla `revmap[18]=-1` wchodzi w tę gałąź.
6. Skan **331 316 instrukcji** `.text` (`.ai/tmp/scan_revmap.py`) pokazał **zero**
   pozostałych odczytów `[*4+0x37C]` — wszystkie indeksowane odczyty `revmap` są już
   na stubach S1; **jedyne** dwordowe odczyty to `0x431F6F`/`0x431F77`.

**Wniosek:** crash występowałby także bez P-B (dobro 18 jest w starym zakresie 1..66).
S1 nigdy nie był testowany w grze — defekt tkwił w nim od 24.11.

## 3. Zmiany

### 3a. EtapC — 4 nowe wpisy (tabela 786 → 790)

`revmap[16]` = bajt `+0x38C`, `revmap[17]` = bajt `+0x38D`. `movsx eax,byte [ecx+disp]`
ma 7 B i nie mieści się w 6 B oryginału → `call` do stuba w code cave + `nop`.

| # | RVA | VA | stare | nowe | rola |
|---|---|---|---|---|---|
| 1 | `0x031F6F` | `0x431F6F` | `8B 81 C0 03 00 00` | `E8 7C 02 0C 00 90` | `call 0x4F21F0` — `revmap[17]` (dobro 20) |
| 2 | `0x031F77` | `0x431F77` | `8B 81 BC 03 00 00` | `E8 7C 02 0C 00 90` | `call 0x4F21F8` — `revmap[16]` (dobra 18/19/21/22) |
| 3 | `0x0F21F0` | `0x4F21F0` | `00 × 8` | `0F BE 81 8D 03 00 00 C3` | stub C: `movsx eax,byte [ecx+0x38D]; ret` |
| 4 | `0x0F21F8` | `0x4F21F8` | `00 × 8` | `0F BE 81 8C 03 00 00 C3` | stub D: `movsx eax,byte [ecx+0x38C]; ret` |

Code cave `0xF21C0..0xF2300` w surowym EXE to same zera, **0 referencji** w pliku;
S1 używa `0xF21D0..0xF21E8`, S1b `0xF21F0..0xF21FF` — bez kolizji.
Rel32 liczone jako `cel_RVA − (RVA_instrukcji + 5)` = `0xC027C`.

### 3b. cnmod_hook — poprawka logu diagnostycznego (bez zmian logiki)

`hook_gate_431ddf` czytał `revmap[good]` jako **dword**
(`*(uint32_t*)(rec+0x37C+good*4)`) — po S1 dawałoby to śmieci w logu `slotR`.
Teraz odczyt **bajtu ze znakiem** i nowa stała `REVMAP_BYTES = 127`
(`REVMAP_COUNT = 66` zostaje jako próg „dobra ≥ 66 → skan `logicstock`").
To **wyłącznie log**; `hook_gate_431f37` (uniwersalny skan `logicstock`) **zostaje**
zgodnie z AGENTS.md — jest teraz zbędny, ale bezpieczny.

## 4. Dowód poprawności (dlaczego `-1` jest bezpieczne)

```
00431839  8BD8          mov ebx,eax        ; slot z FUN_00431F37
0043183B  83FBFF        cmp ebx,-1
0043183E  741C          je 0x43185C        ; brak wpisu -> zwroc 0, NIE wolaj 0x431CED
...
00431863  E885040000    call 0x431CED      ; tylko dla slotu != -1
```

Po S1b `movsx` zwraca `-1` (0xFF) albo `0..65`; dword `0xFF31FFFF` nie może już
powstać. Test `.ai/scripts/test_phase2_s1b_slots.py` odtwarza mapę bajtową,
sprawdza stan „przed" (`0xFF31FFFF` → adres `0xBF65837A0`) i „po" (`-1` → brak
wywołania `0x431CED`), oraz że każdy slot 0..65 mieści się w rekordzie
(offset ≤ `0x378`).

## 5. Build i sumy kontrolne

Gra zamknięta (brak procesu `CN.PLMOD`), `build_all.bat` OK:

| plik | rozmiar | SHA256 |
|---|---|---|
| `EtapC.dll` | 106 496 B | `559FF93565B56E34A556FB9779DBEC6D7DDC52F5B474B2307D886E25CD23355E` |
| `cnmod_hook.dll` | 279 040 B | `E31DC982200730482A8A7D4C5A53FD3AB9C70FAE898F24509D80F9CE2858395A` |

Backup: `G:\Games\CnMod-backups\EtapC-20261126-220014.dll`,
`cnmod_hook-20261126-220014.dll`, `patches_ext-20261126-220014.h`.

**Kontrola, że wpisy naprawdę są w DLL:** `0F BE 81 8D 03 00 00 C3` = 1,
`0F BE 81 8C 03 00 00 C3` = 1, `E8 7C 02 0C 00` = 2 wystąpienia.

**Kontrola poprawki w `cnmod_hook.dll`:** w kodzie jest sekwencja
`0F B6 94 30 7C 03 00 00` (`movzx edx,byte [eax+esi+0x37C]`), potem `test dl,dl` /
`js` (ujemne → slot `-1`) i `movsx ecx,dl` — czyli odczyt bajtu ze znakiem, nie dword.

## 6. Weryfikacja

- `python .ai\scripts\gen_phase2_s1b.py --verify` → **12/12** punktów kontrolnych
  (mostki, stuby, `[*4+0x37C]` = 0, dword `[ecx+0x3BC]/[ecx+0x3C0]` = 0,
  4 wpisy poza komentarzami).
- `python .ai\scripts\gen_phase2_s1.py --verify` → **13/13** (S1 nietknięty).
- `python .ai\scripts\test_phase2_s1_layout.py` → OK (układ rekordu bez zmian).
- `python .ai\scripts\audit_good_bounds.py` → 790 wpisów, `0x43` = 34,
  `0x7F` = 108, `0x42` przywracane = 9.

## 7. Wnioski (na przyszłość)

1. **Każdy hardkodowany offset starej tablicy trzeba znaleźć przed zmianą typu.**
   Skan po `disp`/skali znalazł 3 odczyty, ale `+0x3BC`/`+0x3C0` nie miały
   sygnatury `revmap` (skala 1, inny disp). Lekcja: skanować **stałe offsety
   wynikające z rozmiaru** (`+0x37C + n*4`), nie tylko formę `[baza+idx*4+0x37C]`.
2. **Komentarz `/*` w generatorze musi się zamknąć** — pierwsze `--write`
   wstawiło blok S1b do środka komentarza i kompilator go pominął (DLL miał
   105 984 B i zero wpisów S1b). Generator ma teraz `strip_comments()` +
   kontrolę „4 wpisy poza komentarzami" i robi ją także po `--write`.
3. **Test w grze jest częścią etapu.** S1 czekał na test od 24.11 i crash wyszedł
   dopiero przy pierwszym uruchomieniu.

## 8. Następny krok (test w grze)

1. Start gry i wczytanie zapisu — **brak `logs/crash.txt`** (kryterium główne).
2. **Test R:** węgiel 66 — produkcja → `[stockWrite]` → transport → HQ.
3. **Test N:** dobro 67 — czy P-B nadal przepuszcza (brak regresji).
4. W logu `[g431DDF]` `slotR` ma być zgodny z `[g431F37]` (bez `-1`/śmieci
   dla dóbr 18..22).
