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

1. ~~**Strażnik `GetGoodString`**~~ — **WDROŻONY 15.12** (użytkownik: „możemy
   zostawić te strażniki '?'"), szczegóły i dowody w **§9**. Realizacja trafiła do
   **`EtapC`** (a nie `cnmod_hook`) — obok już istniejącego strażnika `GetJobString`.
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

---

## 9. Strażnik `GetGoodString` — WDROŻONY 15.12 (decyzja użytkownika: „zostawić '?'")

### 9.1 Moduł: `EtapC`, **nie** `cnmod_hook` — uzasadnienie

W `etapc/src/EtapC.cpp` istnieje już zweryfikowany strażnik o identycznej
semantyce dla nazw **zawodów**: `hook_GetJobString` (RVA `0x2F754`, manager
`0x5116A0` = `jobs.ini`). Getter nazw **dóbr** (`GetGoodString`, RVA `0x2F710`,
manager `0x511698` = `goods.ini`) jest jego rodzeństwem. Oba strażniki:

* dotyczą warstwy **tekstowych danych** (`goods.ini` / `jobs.ini`) — ta sama
  klasa zadań co patche danych w EtapC,
* dają **jeden** log (`logs/etapc.log`) i jeden wzorzec kodu,
* kosztują **1** rebuild DLL zamiast dwóch modułów z rozproszonymi logami.

`cnmod_hook.dll` **nietknięty** (17 hooków bez zmian) — ta sama zmiana nie jest
zaimplementowana w obu warstwach (AGENTS §3).

### 9.2 Kod

`etapc/src/EtapC.cpp`:

```c
typedef const char* (__cdecl *t_GetGoodString)(int good, int plural);
static t_GetGoodString p_GetGoodString = NULL;
static unsigned g_good_null = 0;

static const char* __cdecl hook_GetGoodString(int good, int plural)
{
    const char* r = p_GetGoodString ? p_GetGoodString(good, plural) : NULL;
    if (r == NULL) {
        if (g_good_null < 8 || (g_good_null % 5000) == 0) {
            etapc_log("[EtapC] GetGoodString(good=%d,plural=%d)==NULL -> fallback \"?\" (wystapienie %u)\n",
                      good, plural, g_good_null + 1);
        }
        ++g_good_null;
        r = "?";
    }
    return r;
}
```

Instalacja w `etapc_install_hooks()` — oba hooki niezależnie (błąd jednego nie
wyłącza drugiego; wcześniej był `return` po pierwszym błędzie).

### 9.3 Dowód, że NULL nie jest sygnałem „brak nazwy" (falsyfikacja)

| Poziom | Metoda | Wynik |
|---|---|---|
| disasm | skan 6 instrukcji po **77** bezpośrednich `call 0x42F710` (induktywnych brak — tylko sam `0x42F710` wskazuje siebie) | 2 trafienia `test %eax,%eax` — **oba fałszywe**: test dotyczy wyniku `call 0x4E23CA` (porównanie nazw), nie wskaźnika nazwy (`0x4A855C`, `0x4AA5D6`) |
| decomp | 21 funkcji przypisujących `FUN_0042f710` do zmiennej → szukaj porównań z NULL | 4 trafienia → **wszystkie aliasy, nie nazwa**: `0x4a693b:129` (`pcVar15` = `FUN_004a765f()`; nazwa dobra jest w innej gałęzi, linie 379/418), `0x4d0c76:382/395/411` (`puVar7` = `FUN_0040a28f()`, nie nazwa) |
| semantyka | co caller robi z wynikiem | nazwa trafia do `FUN_004e5410` (tekst UI) albo `FUN_004e23ca` (porównanie) — obie **dereferencują** argumenty: `_strchr(chars, *param_1)` (`0x4E23CA`), `mov al,(%esi)` (`0x43967D`) |

Wniosek: **NULL zawsze prowadził do awarii** — „?" nie zmienia logiki, tylko
zamienia crash na tekst zastępczy. (Wniosek podważany, gdyby któryś caller
porównywał wskaźnik nazwy z 0 — takiego nie ma.)

### 9.4 Efekty uboczne (pozytywne)

* `FUN_004e23ca` — sortowanie nazw dóbr (`0x4A847A`, `0x4AA543`) przy NULL
  crashował w `0x4E23E5`; teraz dostaje „?" i sortuje normalnie.
* Każde dobro bez wpisu w `goods.ini` (68..126, każde przyszłe wycofanie dobra)
  przestaje być bombą NULL-deref.

### 9.5 Build i artefakty

| Pozycja | Wartość |
|---|---|
| `EtapC.dll` | **115 200 B**, SHA256 `88C77E2D4D3926E704F99321FF2F062D3E408B0359F47F95277585288D96DF81` |
| build | `etapc\build.bat` (MinGW i686 + MinHook z `.tools`) — bez błędów i ostrzeżeń |
| patche | `patches_ext.h` **903 wpisów, bez zmian** (`gen_phase2_s4a.py --verify` → OK, `audit_good_bounds.py` → exit 0) |
| kolizja z hookiem | brak wpisów na RVA `0x2F710` / `0x2F754` (tylko komentarze w pliku) |
| poprzedni DLL | `G:\Games\CnMod-backups\EtapC-20261215-231011-pre-goodstring-guard.dll` (113 664 B, SHA `357F4BC9…`) |
| nowy DLL | `G:\Games\CnMod-backups\EtapC-20261215-231111-goodstring-guard.dll` |
| `cnmod_hook.dll` | **nietknięty** (281 600 B, SHA `EC6B10B1…`) |

### 9.6 Test w grze (kryteria + obalenie)

| # | Kryterium | Obalenie |
|---|---|---|
| 1 | w `logs/etapc.log` po starcie: `hook GetGoodString (0x2F710) zainstalowany` | brak wpisu albo `MH_CreateHook(GetGoodString) failed` |
| 2 | `hook GetJobString (0x2F754) zainstalowany` nadal działa (regresja) | brak wpisu |
| 3 | klik smolarza → **brak `crash.txt`** | `crash.txt` ≠ 0 B |
| 4 | przy dobro bez nazwy: wpis `GetGoodString(good=NN,plural=1)==NULL -> fallback "?"` | brak wpisu mimo brakującej nazwy |
| 5 | w UI nazwa brakującego dobra = `?` (nie pusty tekst, nie crash) | pusty tekst / crash |

### 9.7 Rollback strażnika

```bat
copy "G:\Games\CnMod-backups\EtapC-20261215-231011-pre-goodstring-guard.dll" EtapC.dll
```
(gra zamknięta; bez zmiany `goods.ini` — naprawa danych z §3 działa niezależnie).

---

## 10. Handel — pytanie użytkownika 15.12: „czy handel tymi nowymi dobrami będzie działał?”

### 10.1 Odpowiedź: **NIE** — handel zna wyłącznie dobra **1..55**

Panel handlu/ładowania pojazdu (klasa dialogu vtable `PTR_FUN_004f6718`, inicjalizacja
`FUN_004a8851`, obsługa zdarzeń `FUN_004a8a1e`) buduje listy w `FUN_004aa3d8`
(kandydaci) i `FUN_004aa543` (załadowane dobra + ilości z kontenera przez
`FUN_0044B634` → slot `FUN_0044B9BD` → bajt `+0x338+slot`).

**Trzy niezależne bariery** — każda z osobna wystarczy do zablokowania:

| # | bariera | adres | fakt |
|---|---|---|---|
| 1 | tabela kandydatów | `.rdata 0x4F6590` (7 grup × 14 dwordów) | zawiera **dokładnie dobra 1..55** (zrzut: `.ai/scripts/analyze_trade_limits.py`); **43 wolne sloty** (0); grupa = **typ pojazdu** (7 typów: `cmp $0x7,%eax` @ `0x414F04`) |
| 2 | flaga `logicgood` | `vehicletype+0x2C+good` | parser `0x415149` (`cmp eax,0x37; jg`) przyjmuje **1..55**; w `vehicletypes.ini` 6 typów, 245 wpisów, max ID **55** |
| 3 | pętle UI | `0x4AA4AB` (`cmp edi,0x37`), `0x4AA58B` (`cmp esi,0x37`) | lista kandydatów i lista „załadowanych" kończą się na **55** |

### 10.2 Dlaczego transport węgla 66 działa, a handel nie

Transport (tragarz → Kwatera Główna) **nie korzysta** z tabeli `0x4F6590` i nie
sprawdza flagi `logicgood`: slot kontenera dla dobra ≥ 66 daje hook `0x44B9BD`
(syntetyczny slot = liczba wpisów `logicgood` w rekordzie). Panel handlu sprawdza
flagę i tabelę **bezpośrednio** — żadnego obejścia tam nie ma.

### 10.3 Ograniczenia nawet po rozszerzeniu limitów

* `revmap` w rekordzie pojazdu = **66 dwordów** `+0x78` (wypełnianych −1: `push 0x42`
  + `rep stos` @ `0x414F19`, obszar `0x78..0x17C`); dobro 66 wypadłoby na `+0x180`
  (pole „tlsl") — dokładnie ten konflikt, który ominął hook.
* Hook `0x44B9BD` daje **wszystkim** dobrom ≥ 66 **ten sam** slot → w jednym pojeździe
  mieści się **tylko jeden** rodzaj nowego dobra.
* Ilości w kontenerze: 3 tablice po 66 B (`+0x338`/`+0x37A`/`+0x3BC`) ⇒ slot < 66.
* Każdy typ pojazdu handlowego ma **49** wpisów `logicgood` (handcart, oxcart×2,
  ship small, ship big; catapult: 0) ⇒ sloty 0..48, a na nowe dobra zostaje
  **17 miejsc** (49..65) w tablicach ilości.
* UI: 14 miejsc na grupę + 14 miejsc „wolnych" → nowe dobra muszą zmieścić się
  w 43 wolnych slotach tabeli.

### 10.4 Co by trzeba

1. **S2a (wariant tani, ~15–25 patchów + 1 zmiana hooka):** wpisanie nowych dóbr do
   wolnych slotów tabeli `0x4F6590`; parser `logicgood` przez code cave (dla good ≥ 56:
   flaga w wolnym miejscu rekordu + pominięcie zapisu `revmap`); patch pętli UI
   `0x4AA4AB` / `0x4AA58B` (`cmp 0x37` → `cmp 0x7E`); rozszerzenie hooka `0x44B9BD`
   na 56..126 z **różnymi** slotami (obecnie jeden wspólny).
2. **S2 (pełny, 40–60 patchów):** powiększenie rekordu `vehicletype` (stride `0x1DC`)
   dla 127 flag `logicgood`, 127 slotów `revmap` i drugiej flagi `+0x184`, plus tabela
   i pętle UI.

**Rekomendacja kolejności:** najpierw testy w grze (S1, S4a, S3-B1), potem **S2a**
dla zakresu 56..66 (11 dóbr — mieści się w 43 wolnych slotach i w 17 slotach
kontenera). Handel dla 67..126 wymaga pełnego S2.

**Narzędzie (read-only):** `.ai/scripts/analyze_trade_limits.py` — zrzut tabeli
`0x4F6590` + parsowanie `vehicletypes.ini` + lista limitów w kodzie.
