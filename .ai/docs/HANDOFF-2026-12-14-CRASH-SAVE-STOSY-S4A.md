# HANDOFF 2026-12-14 — crash przy wczytaniu **starego zapisu** po S4a (rekord stosu `0x184/0x188` → `0x278`)

## 1. Zgłoszenie

Użytkownik: po dostarczeniu smoły (dobro 67) do HQ **na starym zapisie** gra się wywala.
`logs/crash.txt` — `CRASH #1 code=0xC0000005`, `EIP=0x00447333`, `AV: READ @ 0x7DD20EFC`,
`ESI=ECX=0x7DD20EF0`.

Status przed naprawą: **zdiagnozowane i naprawione (kod gotowy, test w grze do zrobienia)**.
Kod: `cnmod_hook.dll` (nowy hook) — **EtapC i tabela patchy nietknięte**.

---

## 2. Diagnoza — format zapisu niesie **rozmiar rekordu** (dowód zamknięty)

### 2.1. Co robi kod

| miejsce | rola |
|---|---|
| `FUN_00426856` (`0x426856`) | zapis puli stosów: blok `"agdx"` → `count`, potem `FUN_00430dd0` |
| `FUN_00430dd0` (`0x430dd0`) | blok `"ahax"` + nagłówek managera **0x18 B** (`this+4 … this+0x18`), potem per rekord: `index(4 B)` + **`this+0x08` bajtów** |
| `FUN_00430d1b` (`0x430d1b`) | **odczyt**: czyta nagłówek 0x18 B **z pliku** → `this+0x08` = *stride z pliku*; adres rekordu = `baza + stride*index`, czyta `stride` bajtów |
| `FUN_00430cc1` / `FUN_00430f2f` | init managera / zerowanie elementu (`this+0x08` bajtów pod `baza + stride*i`) |
| `FUN_0042688a` (`0x42688a`) | **loader puli stosów**: czyta blok `"agdx"`, `malloc(count*stride)`, `memset`, wywołuje `FUN_00430d1b` |

Struktura managera (0x30 B): `+0x04` count, `+0x08` **stride**, `+0x0C/+0x10` liczba rekordów
w pliku, `+0x1C` baza puli, `+0x20` callback zapisu.

**Wniosek A:** `this+0x08` managera jest nadpisywany wartością **z pliku**. Zmiana stride'u
rekordu w pamięci unieważnia wszystkie starsze zapisy — dokładnie tak, jak opisano to dla puli
`unit` w [`AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md`](AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md)
(„strona odczytu bierze stride z pliku i adresuje `baza + stride*index`”).

### 2.2. Co jest w plikach zapisu

Blok w pliku: `'hoix'` + tag (4 B) + `0x20` B nagłówka, dalej payload.

```
005CA8E8  hoix agdx 01 ...      <- blok "agdx"
005CA908  90 01 00 00           <- count = 400
005CA90C  hoix ahax 01 ...      <- blok "ahax"
005CA92C  90 01 00 00 88 01 00 00 36 00 00 00 36 00 00 00 00 00 00 00
          count=400  stride=0x188  this+0x0C=54  this+0x10=54 ...
```

| zapis | stride w pliku | rekordów |
|---|---|---|
| `user_001.sav` | `0x188` | 54 |
| `user_002.sav` | `0x184` | 54 |
| `user_003.sav` | `0x188` | 17 |
| `user_004.sav` | `0x188` | 54 |
| `user_005.sav` | `0x188` | 54 |

`0x278` (nowy stride S4a) **nie występuje w żadnym** zapisie. `0x184` = wanilia (spis 66 dwordów),
`0x188` = po P-A 17.11 (spis 67 dwordów).

### 2.3. Dlaczego to daje właśnie ten crash

Rekord stosu: **nagłówek 0x7C + spis dóbr na końcu** (`0x7C + 0x108 = 0x184`,
`0x7C + 0x10C = 0x188`, `0x7C + 0x1FC = 0x278`). Stary układ jest **prefiksem** nowego.

Loader wczytuje rekordy pod offsetem `i*0x188`, a kod gry (po S4a) czyta rekord `i` pod
offsetem `i*0x278` → rekord `i` w nowym układzie to **środek innego rekordu**.

Symulacja na `user_005.sav` (skrypt `.ai/tmp/s4a/simulate_layout.py`):

```
rekord 8: flag+0x0C=0  kidcnt+0x78=21  kid0+0x3C=2621909   <-- ŚMIECI
```

A `FUN_0044732F` liczy adres dziecka jako `baza + index*0x278` (`0x44734A`, `imul $0x278`):

```
baza + 2621909*0x278 = 0x7DD20EF0   == ESI z logs/crash.txt   (dokładnie)
```

Baza wyliczona z crashu: `0x1B0D8918` — to **najniższy** adres rekordu widoczny w stacku
crash-dumpu; wszystkie rekordy ze stacku mieszczą się w puli jako `baza + idx*0x278`
(`idx` = 0, 4, 5, 7, 8, 30 — wszystkie < 400), a `0x7DD20EF0 mod 0x278 = 0x1D0` = ta sama reszta
co poprawne rekordy → dziki wskaźnik **został obliczony przez własny `imul 0x278` gry**,
a nie jest „losowym" adresem.

**Wniosek B (root cause):** S4a zmienił stride rekordu stosu `0x184/0x188 → 0x278`, ale format
zapisu przechowuje stride w pliku. Stary zapis jest wczytywany pod starym stride'em, kod gry
czyta go pod nowym → śmieciowy indeks dziecka → AV w `FUN_0044732F`.
*(Ten sam mechanizm unieważniał zapisy przy P-A 17.11 — `user_002.sav` ma `0x184`.)*

### 2.4. Co **nie** jest przyczyną (obalone)

- **Nie** wada danych smoły 67 (zapis działa, `census` w rekordzie jest poprawny).
- **Nie** `S3-B1`/`unit+0x21C` — pula `unit` ma własny format (`stride 0xC58`, **niezmieniony**).
- **Nie** `S1`/`revmap` — `revmap` to mapa bajtowa 127 w `house_type`, format zapisu bez zmian.
- **Nie** `S2`/`vehicletype` — ten rekord ma własny format i nie był ruszany.
- **Nie** limit `0x7F`/`0x42` — w crashu nie ma granicy dóbr, jest dziki wskaźnik.

---

## 3. Naprawa — migracja zapisu przy wczytaniu (`cnmod_hook`)

**Podział obowiązków (AGENTS.md):** dane/limity → `EtapC`; logika zachowania → `cnmod_hook`.
Migracja formatu zapisu to logika → **`cnmod_hook`**, `EtapC` **nietknięty** (0 nowych patchów).

### 3.1. Hook

`FUN_0042688a` (`0x42688A`) — `thiscall(reader)`, kończy się `ret $0x4` (**sprząta sam**),
więc detour `__thiscall` jest zbalansowany (detour `ret 4` + oryginał `ret 4`).

`cnmod_hook/src/main.cpp`:

- `VA_STACK_POOL_LOAD = 0x42688A`,
- `hook_stack_pool_load(self, reader)` — po oryginale:
  1. `count = self[+0x04]`, `oldStride = self[+0x08]` (**z pliku**), `pool = self[+0x1C]`;
  2. `oldStride == 0x278` → zapis aktualny, bez migracji;
  3. `oldStride ∈ {0x184, 0x188}` → **migracja**;
  4. inny stride / brak puli / `count > 400` → log błędu, **bez zmian** (bezpieczne wycofanie);
  5. migracja: `i` od `count-1` do `0`: `memmove(pool + i*0x278, pool + i*old, old)` +
     `memset(pool + i*0x278 + old, 0, 0x278-old)`; potem `self[+0x08] = 0x278`.
- Kolejność malejąca jest konieczna: nowy offset `i*0x278 ≥ i*old`, więc źródło rekordu `i`
  nie jest niszczone przez rekordy o wyższych indeksach (sprawdzone algebraicznie).
- Po migracji `this+0x08 = 0x278` → **następny zapis jest już w nowym formacie** (self-healing).

### 3.2. Dlaczego migracja jest bezstratna

Stary rekord = nagłówek 0x7C + spis dóbr 0..65 (`0x184`) lub 0..66 (`0x188`).
Nowy rekord = nagłówek 0x7C + spis 0..126 (`0x278`). Stary rekord jest **prefiksem** nowego →
kopiujemy prefiks, resztę (nowe sloty spisu) zerujemy. Nagłówek i wartości spisu dóbr 0..66
zachowane bajt w bajt.

---

## 4. Weryfikacja (przed testem w grze)

| co | wynik |
|---|---|
| `.ai/scripts/test_save_migration.py` (5 zapisów) | **OK** — po migracji 0 śmieciowych indeksów dzieci (przed: rekord 8 → `kid0=2621909` w `user_001/004/005`), prefiksy bajt w bajt z plikiem, ogony zerowe, spis dóbr zachowany |
| `python .ai/scripts/gen_phase2_s4a.py --verify` | **OK** (903/903 wpisów; tabela nietknięta) |
| `python .ai/scripts/audit_good_bounds.py` | exit 0, 903 wpisów |
| `EtapC.dll` | **nietknięty**: 113 664 B, SHA256 `357F4BC9AD2CE32F11158E107D9D65722B79957502692B52433F37EDE46B7858` |
| `cnmod_hook.dll` | przebudowany: 281 600 B, SHA256 `FD094CDAC83561B32B334EF36FAADB17C73AFE539100FFCE32328668CC03352F` |
| build | `cnmod_hook\build.bat` OK (gra była zamknięta) |
| backupy | `G:\Games\CnMod-backups\cnmod_hook-20261214-220623-pre-save-migration.dll` (280 064 B, SHA `35C02F30…0957E`) i `…-221836-final-save-migration.dll` (281 600 B, SHA `FD094CDA…352F`) |

---

## 5. Test w grze — do zrobienia

1. Wczytać **stary zapis** (`user_005.sav`, 08.12) → w `logs/cnmod_hook.log` musi pojawić się
   `[save] pula stosow: MIGRACJA stride 0x188 -> 0x278 (400 rekordow)`.
2. `logs/crash.txt` — **pusty** (0 B) po wczytaniu i po dostarczeniu smoły do HQ.
3. Dostarczyć smołę (67) do HQ → `[stockWrite] htype=1 good=67 +1` (dziś brakło tego wpisu).
4. Zapisać grę i wczytać ponownie → w logu `[save] pula stosow: stride 0x278 (zapis aktualny)
   - bez migracji` (drugi zapis już jest w nowym formacie).
5. Regresja: węgiel 66 ze ziemi do HQ nadal działa (`[stockWrite] htype=1 good=66 +1`),
   drewno/żywność z ziemi bez zmian, stosy na mapie wyglądają tak samo.

### Kryteria obalenia (gdyby naprawa nie zadziałała)

- w logu **brak** `[save] pula stosow: MIGRACJA` przy wczytaniu starego zapisu → hook się nie
  wykonał (inna ścieżka wczytania) → wrócić do diagnozy ścieżki `0x42688A`;
- w logu `[save] BLAD pula stosow: nieznany stride 0x…` → plik ma jeszcze inny format
  (wtedy: rozpoznać ten format i dopisać krok migracji);
- crash powtarza się z **tym samym** `ESI` → przyczina jest inna niż format zapisu
  (wtedy wrócić do `logs/crash.txt` i sprawdzić, czy `ESI mod 0x278` nadal = `0x1D0`);
- po migracji znikają stosy z mapy (a nie było ich w starym zapisie) → spis dóbr nie jest
  prefiksem → sprawdzić `census` w rekordzie (`+0x7C`) dla `0x184` i `0x188`.

---

## 6. Ryzyka

| ryzyko | zabezpieczenie |
|---|---|
| `count` z pliku > faktyczny rozmiar puli → zapis poza pulą | `count` pochodzi z tego samego nagłówka, z którego loader liczy `malloc(count*0x278)`; dodatkowo twardy limit `count ≤ 400` (= rozmiar puli z S4a). Ryzyko identyczne z istniejącym kodem gry (init `FUN_00430f2f` też ufa `this+0x04`) |
| uszkodzony plik (nieznany stride) | brak zmian w pamięci, tylko log błędu → gra zachowuje się jak bez migracji |
| podwójna migracja przy ponownym wczytaniu tego samego pliku | `this+0x08` po migracji = `0x278` → drugi load jest zapisem aktualnym (bez migracji) |
| `EtapC` i tabela patchy | nietknięte (0 nowych wpisów, tabela 903) |

---

## 7. Pliki

| plik | zmiana |
|---|---|
| `cnmod_hook/src/main.cpp` | nowy hook `hook_stack_pool_load` + instalacja + liczniki w `[exit]` |
| `.ai/scripts/test_save_migration.py` | **nowy** — test statyczny migracji (5 zapisów) |
| `.ai/docs/HANDOFF-2026-12-14-CRASH-SAVE-STOSY-S4A.md` | **nowy** — ten dokument |
| `.ai/docs/INDEX.md` | wpis w sekcji 1 |
| `.ai/docs/LIMIT-DOBR.md` | §4.4a — dopisek o zgodności zapisów |
| `etapa_gen/patches_ext.h`, `EtapC.dll` | **nietknięte** |

Commit: `fix(cnmod_hook): migracja starych zapisow — rekord stosu 0x184/0x188 → 0x278`
(5 plików, +473/−1; **bez push** — zgodnie z AGENTS.md).

---

## 8. Nadal otwarte (bez zmian)

- test w grze **S4a** (8 kryteriów w handoffie 13.12 §7) i **S1**,
- **S3-B1** (`unit+0x21C`) — test pending; transport smoły 67 do HQ zależy od niego,
- **S2** (`vehicletype`, 3 tablice per-dobro + `.rdata 0x4F6590`, 40–60 patchów),
- **S4b** (druga AI tragarza `0x467939`) — zablokowana przez S2,
- M1 narzędzia GUI (`cnmx-toolkit`) — czeka na zielone światło użytkownika.
