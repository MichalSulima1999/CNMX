# HANDOFF 2026-12-15 — Crash po wyborze smolarza: brak nazwy dobra 67 w tabeli tekstów

## 1. Objaw

15.12.2026 ~00:03 — po kliknięciu **smolarza** (job 56, chata htype 57) w grze:

```
=== CRASH #1 code=0xC0000005 flags=0x0 addr_va=0x0043968a addr_rva=0x0003968A (pid=6380)
  AV: READ @ 0x00000000
  bajty@EIP: 8A 06 3C 09 88 45 08 74 09 3C
  EAX=0x00000034 EBX=0x0D4CE908 ECX=0x0D4CE908 EDX=0x0000002D
  ESI=0x00000000 EDI=0x00000000 EBP=0x0019F758 ESP=0x0019F74C
  stack: 0x4AC7C4 -> 0x4AA9BD -> 0x4A0107 -> 0x4B9585 -> 0x47781A -> ...
```

`0x43968A` = `mov al,(%esi)` w `FUN_0043967d` — **pomiar szerokości tekstu** z
argumentem `NULL` (`ESI=0`).

## 2. Root cause (dowód zamknięty)

### 2.1 Łańcuch wywołań (z `logs/crash.txt` + disasm `.ai/tmp/s4a/exe.disasm.txt`)

| Krok | Adres | Co robi |
|---|---|---|
| 1 | `0x4AC5DD..0x4AC6EF` | pętla panelu pracownika po dobrach **1..126** (`cmp edi,0x7F` — patch S3-B2 `0x000AC6E9`) |
| 2 | `0x4AC612` | `call 0x42F710` = **GetGoodString(good, 1)** → wynik `-0x14(%ebp)` |
| 3 | `0x4AC773` | `call 0x44B576` = `stan[good] == 0x0B`? (gałąź „wiersz wybranego produktu") |
| 4 | `0x4AC7BC` | `push -0x14(%ebp)` → `call 0x43967D` → **NULL-deref** |

Stan `0x0B`/`0x0E` to jedyne wartości, dla których nazwa dobra jest **używana**;
`0x0C`/`0x0D` (braki) wiersz pomijają (`0x4AC5E1`/`0x4AC5F4`).

### 2.2 `0x42F710` to Get**Good**String (nie JobString!)

Tablica 11 managerów tekstów @ `0x50098C` (loader `0x417194..0x4171C8`,
global `0x511694 + 4*i`):

| i | global | plik |
|---|---|---|
| **1** | **`0x511698`** | **`data\text\%s\strings\gameobjects\goods.ini`** |
| 3 | `0x5116A0` | `...jobs.ini` (to hookuje EtapC — `GetJobString`) |

`FUN_0042f710` czyta **`0x511698`** → to **getter nazw dóbr**, a `FUN_0042f754`
(`0x5116A0`) to getter nazw zawodów. Id = `good*2 + (plural>1)` (`FUN_0042bcae`
→ lookup `-1` ⇒ **NULL**).

### 2.3 Id dobra 67 nie ma w `goods.ini`

`FUN_0042be0f` (loader `.ini`): `stringidmultiplier 2` ⇒ `stringn N` → id `2N`,
kolejne `string` → id `2N+1`. Stan pliku przed naprawą: `stringn`/`string`
**0..66** ⇒ id **0..133** ⇒ id **134** (dobro 67) = `-1` ⇒ **NULL**.

### 2.4 Skąd wziął się „dobro 67" w stanie zapisu

`logs/cnmod_hook.log` (ta sama sesja, ten sam wskaźnik jednostki co w crash dumpie):

```
[case46BDC1] SMOLARZ unit=1c9a7528 htype=57 selgood=67 timer=0 acc=0 (wywolanie 2)
```

`selgood=67` (smoła) — **stan zapisany w czasie testu smoły** (06–14.12), bo
`FUN_0044B226` ustawia `stan[selgood] = 0x0B`, a `stan[]` jest częścią rekordu
`unit` (stride `0xC58`, zapisywany surowym blatem).

**Stan `stan[]` nie jest przeliczany po wczytaniu zapisu** — to otwarte pytanie
z [`AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md`](AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md) §10.

### 2.5 Dlaczego crash dopiero teraz

| Data | Stan | Efekt |
|---|---|---|
| do 24.11 | pętla panelu `cmp edi,0x42` (dobra 1..65) | dobro 67 **nigdy** nie odpytywane |
| 06.12 | dodano `stringn 67 "Smoła"` (`goods.ini`) | nazwa istnieje ⇒ brak crashu |
| 08.12 | S3-B2: pętla panelu `0x42 → 0x7F` (dobra 1..126) | pętla sięga dobra 67 |
| **14.12** | **wycofanie smoły: usunięto `stringn 67 "Smoła"`** | nazwa zniknęła, a stary zapis nadal ma `selgood=67`/`stan[67]=0x0B` ⇒ **NULL-deref** |

**To ta sama klasa defektu co 06.12** ([`HANDOFF-2026-12-06-CRASH-UI-DOBRA-67.md`](HANDOFF-2026-12-06-CRASH-UI-DOBRA-67.md),
`0x497EA5` → `FUN_0042F710` → NULL). Wtedy naprawą było właśnie **dodanie nazwy**;
wycofanie smoły 14.12 usunęło tę naprawę, nie rozpoznając zależności od stanu
zapisu. **Patch wcześniej próbowany: tak** — dodanie `stringn 67` (06.12),
skasowane 14.12 w ramach wycofania.

## 3. Naprawa (dane — właściwa warstwa)

`Data\text\pol\strings\gameobjects\goods.ini` (poza gitem):

* dodano `stringn 67 "Dobra 67"` + `string "Dobra 67"` (id **134/135**),
* nagłówek CIF `0x89 → 0x8B` (liczba stringów + 3 = **139** — identycznie jak w
  pliku przed wycofaniem smoły: 136 stringów → `0x8B`),
* rozmiar 3214 → 3256 B, cp1250, CRLF, bez BOM,
* backup: `goods.ini.bak_goodsname_20261215_224143`.

`EtapC.dll`, `cnmod_hook.dll`, `patches_ext.h` (903 wpisów) i EXE — **nietknięte**
(brak zmiany kodu → brak rebuilda).

### 3.1 Narzędzia (nowe, w gicie)

| Skrypt | Co robi |
|---|---|
| `.ai/scripts/ensure_goods_names.py` | pilnuje, żeby `goods.ini` miał `stringn` dla dóbr 0..N (domyślnie 67); `--write` + backup, idempotentny |
| `.ai/scripts/verify_goods_text_ids.py` | odwzorowuje id-przypisanie loadera i sprawdza pokrycie nazw (0..66 obowiązkowo) |

Weryfikacja: `ensure_goods_names.py` → „brakujace nazwy: brak";  
`verify_goods_text_ids.py` → **OK** (dobra 0..67 mają nazwę, 68..126 świadomie nie);
`ini_normalize.py` → **0 plików zmienionych**.

## 4. Co zostaje w zapisie (stan stary) i jak to dokończyć

Po naprawie **panel nie craszuje**, ale zapis nadal ma stan z testu smoły:

* `selgood = 67` (smolarz nie produkuje węgla, bo produktem jest nieistniejące dobro 67),
* `stan[67] = 0x0B` (wiersz „Dobra 67" w panelu),
* `can_produce[67] = 1` (zapisany w czasie testu).

**Odblokowanie bez zmian w kodzie (zalecane):**

1. otworzyć panel smolarza → kliknąć pozycję **„Węgiel"** (lista produktów
   `FUN_004c6a05` buduje wiersze dla dóbr 1..66, `id = 10000+good`, klik → `0x4C6C8A`
   ustawia `selgood`),
2. **zapisać grę** — `selgood`/`stan[]`/`can_produce[]` zapisują się w rekordzie
   `unit` (stride `0xC58`), więc stan testowy znika z zapisu.

## 5. Test w grze (kryteria + obalenie)

| # | Kryterium | Obalenie |
|---|---|---|
| 1 | klik smolarza → **brak `crash.txt`** (0 B), brak `AV` w logach | `crash.txt` ≠ 0 B |
| 2 | panel otwiera się; wiersz „Dobra 67" nie wywala gry | crash w `0x43968A` lub `0x4E23E5` |
| 3 | klik „Węgiel" → `selgood=66` w logu `[case46BDC1] SMOLARZ … selgood=66` | nadal `selgood=67` |
| 4 | smolarz produkuje węgiel: `[stockWrite] htype=57 good=66 -1` | brak wpisów `good=66` |
| 5 | po zapisie i przeładowaniu: `selgood=66`, brak wiersza „Dobra 67" | `selgood=67` po wczytaniu |
| 6 | `goods.ini` wczytany bez błędu (nazwy dóbr 0..66 widoczne, brak „?" w UI) | brakujące nazwy w UI |

## 6. Otwarte tematy (do decyzji użytkownika — zmiany behawioralne!)

1. **Strażnik `GetGoodString` w `cnmod_hook`** (hook `0x42F710` → przy NULL zwraca
   placeholder, np. `"?"`, z logiem). Zabezpiecza **każde** dobro bez nazwy
   (68..126, każde przyszłe wycofanie dobra) — bo `FUN_0042f710` ma ~30 wywołujących,
   a większość nie sprawdza NULL. **Pytać przed wdrożeniem** (zachowanie).
2. **Czyszczenie starych zapisów** (migracja `selgood`/`stan[]` dla dóbr bez nazwy)
   — alternatywa do ręcznego kliknięcia z §4; dotyczy 5 zapisów
   `user_001..005.sav` (poza gitem).
3. **Przeliczanie `stan[]` po wczytaniu zapisu** (otwarte pytanie z audytu §10) —
   usunęłoby wiersze „duchów" (dobra bez nazwy) w całym UI, nie tylko w panelu
   pracownika. Wymaga ustalenia, kiedy `FUN_0044B226` jest wołane.
4. **Decyzja o nazwie dobra 67:** wpis to placeholder („Dobra 67"). Alternatywy:
   przywrócić „Smoła"/„Smoły" (jak 06.12) albo usunąć placeholder i czyścić zapisy.

## 7. Pliki

| Plik | Zmiana |
|---|---|
| `Data/text/pol/strings/gameobjects/goods.ini` | **dane (poza gitem)**: +`stringn 67`, nagłówek `0x8B` |
| `Data/text/pol/strings/gameobjects/goods.ini.bak_goodsname_20261215_224143` | backup |
| `.ai/scripts/ensure_goods_names.py` | nowy |
| `.ai/scripts/verify_goods_text_ids.py` | nowy |
| `.ai/docs/HANDOFF-2026-12-15-CRASH-SMOLARZ.md` | nowy |
| `.ai/docs/INDEX.md` | wpis |
| `.ai/docs/LIMIT-DOBR.md` | inwariant: nazwa dobra w `goods.ini` |
| `AGENTS.md` | stan na 15.12 |
| `EtapC.dll`, `cnmod_hook.dll`, `etapa_gen/patches_ext.h` | **nietknięte** |

## 8. Rollback

```bat
copy Data\text\pol\strings\gameobjects\goods.ini.bak_goodsname_20261215_224143 Data\text\pol\strings\gameobjects\goods.ini
```
(bez restartu gry — plik tekstowy czytany przy starcie).
