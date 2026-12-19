# HANDOFF 2026-12-19 (popołudzie) — S2a-b: free-barter 56..66 w oknie handlu + handel krajowy AI

**Status: TEST W GRZE 19.12 (15:25) — ZALICZONY (użytkownik: „Działa").**
Kod: 6 patchów (`patches_ext.h` 925 → 931), `EtapC.dll` 117 248 B. Zakres: domknięcie
handlu dla dóbr **56..66** po S2a (panel zakładek + transport już działały —
potwierdzone testem węglem 19.12 rano). Zgoda użytkownika: „Tak, wszystkie 6 patchy".

## 1. Cel i wyniki analizy read-only

Po S2a (panel zakładek 1..66 + transport kontenerem) na 55 zostawiały dwa podsystemy:

**(A) Okno free-barter** — `FUN_004CB396` gałąź else (handlarz ma dwóch partnerów
krajowych, brak zagranicznego): lista dóbr `1..55`, wiersze „daje" (`this+0x78+good*4`)
i „bierze" (`this+0x180+good*4`), odświeżanie msg `0x7EE` w handlerze `FUN_004CBE7A`.
Dla good 66: `give[66] = +0x180` (slot 0 receive — nieczytany, szkodzi nie), ale
**`receive[66] = +0x288` kolizjuje z polem scrolla** okna.

**(B) Handel krajowy AI** — stanomata handlarza `FUN_0046D53A` (z dispatchera
`0x46BAD7`) woła dwie wyszukiwarki ofert barteru:
- `FUN_0046733F` (A) — pętla `0x467608` **już spatchowana `0..66`** (wpis
  `0x00067608` z 23.11 „carrier FUN_004673xx") — **bez zmian**;
- `FUN_00467617` (B) — `cmp [ebp-8],0x37` @ `0x467939` — nadal `0..55`.
  Stary bloker z `LIMIT-DOBR.md` §4.4 („nie podnosić przed S2", bo `0x44B9BD`
  czytało `vehicletype+0x78+good*4` poza tablicą dla good ≥ 56) **został zniesiony
  przez S2a** (mapa bajtowa 127 + cave `movsx` `0x4F26A0`) → wystarczy 1 bajt.

Walidacja `FUN_0046E52E` (pętla 1..0x42, wpis `0x0006E59C`) i wykonanie barteru
(msg 0x32/0x33 w `FUN_0043C24E` → `FUN_0041C787`/`FUN_0041CA07`, bez granic dob) — OK.

## 2. Dowody (disasm `CN.PLMOD.exe`, 19.12; skan vtable)

| VA | bajty | znaczenie |
|---|---|---|
| `0x4CB6B3` | `83 F8 37` | builder: init listy dóbr `1..55` (imm8 @ `0x4CB6B5`) |
| `0x4CB4CA` | `89 86 88 02 00 00` | **jedyny** store pola scrolla `+0x288` (disp32 @ `0x4CB4CC`) |
| `0x4CB90D` | `8D 6C BE 78` | `lea ebp,[esi+edi*4+0x78]` — wiersz give |
| `0x4CBAB9` | `8D AC BE 80 01 00 00` | `lea ebp,[esi+edi*4+0x180]` — wiersz receive |
| `0x4CC09C` | `8D B3 84 01 00 00` | handler: `lea esi,[ebx+0x184]` (receive[1]) |
| `0x4CC0A2` | `8D BE F8 FE FF FF` | handler: `lea edi,[esi-0x108]` (give[1]) |
| `0x4CC0DB` | `83 7D 14 37` | handler msg 0x7EE: pętla `1..55` (imm8 @ `0x4CC0DE`) |
| `0x4A8ED7` / `0x4AADF3` | `68 B4 02 00 00` | `push 0x2b4` — alokacje okna (jedyne 2 `call 0x4cb396` w `.text`: `0x4A8EEE`, `0x4AAE0A`) |
| `0x467939` | `83 7D F8 37` | wyszukiwarka krajowa B: `0..55` (imm8 @ `0x46793C`) |
| `0x4CB39B` | `81 EC 4C 02 00 00` | prolog buildera: `sub esp,0x24c` |

**Skan vtable okna (`0x4F7A70`, 19 wpisów) + grep decomp:** pole `+0x288` jest
**write-only** (jedyne odwołanie = store @ `0x4CB4CA`); vtable[13] `0x4B745A` =
`xor al,al; ret 4`, vtable[15] `0x4BE6BF` = `mov al,1; ret`; vtable[18] `0x4CC1DD`
czyta `+0x28C` (pole gałęzi umów — nietknięte); destructor `0x4CBE26/0x4CBE42`
czyta tylko `+0x70/+0x74`. Jedynym czytelnikiem `+0x78/+0x180` jest pętla 0x7EE
w handlerze. Zapis `+0x288` w całym decompie (inne klasy: `0x4568FA`, `0x460823`,
`0x48DBA4`, `0x4A41A3`, `0x4A430F`) — inne obiekty, nie okno handlu.

**Ramka listy dóbr:** lista na stosie `[esp+0x130]`, **75 dwordów** (ramka
`sub esp,0x24c` + 4 pushi = `0x25C`; decomp: `local_12c[75]`). 66 wpisów = `0x108` B
→ mieści się, 9 dwordów zapasu. Sortowanie `qsort` (komparator `0x497EA5` →
`GetGoodString`): nazwy 56..66 istnieją w `goods.ini`, strażnik „?" (EtapC 15.12)
domyka 67+.

**Pułapka (NIE patchować):** `cmp edi,0x38` @ `0x4CB711`/`0x4CB82E`/`0x4CB9CD` to
**membership dóbr „specjalnych"** `{0x10..0x17, 0x38}` (`FUN_0042CF8F`), gdzie
`0x38` = dobro 56 (waniliowa zwierzyna) mapowane na grupę `0x10` — to nie granica pętli.

## 3. Patche (EtapC, 6 wpisów, blok `/* === PHASE2-S2a-B === */`)

Generator `.ai/scripts/gen_phase2_s2a_b.py` (`--verify` / `--write`, idempotentny).

| RVA | orig | new | co |
|---|---|---|---|
| `0x000CB6B5` | `37` | `42` | init listy okna free-barter `1..66` |
| `0x000A8ED8` | `b4 02 00 00` | `b8 02 00 00` | alokacja okna `0x2b4→0x2b8` (FUN_004A8A1E) |
| `0x000AADF4` | `b4 02 00 00` | `b8 02 00 00` | alokacja okna `0x2b4→0x2b8` (FUN_004AAA8B) |
| `0x000CB4CC` | `88 02 00 00` | `b4 02 00 00` | pole scrolla `+0x288 → +0x2B4` |
| `0x000CC0DE` | `37` | `42` | refresh msg 0x7EE `1..66` |
| `0x0006793C` | `37` | `42` | wyszukiwarka krajowa B `0..66` (FUN_00467617) |

## 4. Układ okna po patchach (symulacja w generatorze, krok 4)

- `give[1..66]` = `+0x7C..+0x180` (give[66] = `+0x180` = slot 0 receive — nieczytany),
- `receive[1..66]` = `+0x184..+0x28C` (receive[66] = `+0x288` — dawne pole scrolla),
- scroll = `+0x2B4`, obiekt `0x2B8` (destrukcja przez listę dzieci + `operator delete`
  — rozmiar niezależny),
- pola gałęzi umów `+0x28C..+0x2B4` nietknięte (gałęzie wykluczające się),
- memset buildera `+0x70..+0x2B4` bez zmian — nowe pole scrolla zapisywane przed
  pierwszym odczytem,
- handler: `give[good] = (this+0x184+(good-1)*4)−0x108 = this+0x78+good*4` — zgodne
  z builderem dla good = 1, 55, 66.

## 5. Artefakty

| plik | rozmiar | SHA256 |
|---|---|---|
| `EtapC.dll` | 117 248 B | `5BC12B566306EB38EA00AA3579249DC09148F424DEA48406CE5B29248D3A8BC2` |
| `cnmod_hook.dll` | 281 600 B | `EC084A52D036D66FA55C090B0B49030370BA0AAAFFF28CDA795530134AE3E0C0` |
| `patches_ext.h` | 931 wpisów | (+6 wobec 925) |

**Uwaga o hashu `cnmod_hook.dll`:** rebuild dał różnicę **7 bajtów vs `CC3BE9A6...`**
(19.12 12:08) — wyłącznie PE TimeDateStamp (bajty 136-137, 216-218, 267780-267781);
kod identyczny (źródła od canenter-fix nietknięte). Nowy SHA to `EC084A52...`.

Skan DLL: 6 × tekst „S2a-b:", każdy z 6 RVA dokładnie 1×; `[slot66]`/`(S2a)`/`unitIdx=%u`
w hooku obecne. Backup przed buildem: `G:\Games\CnMod-backups\S2a-b_20261219_150528\`
(EtapC.dll, cnmod_hook.dll, patches_ext.h).

## 6. Weryfikacja automatyczna (wykonana)

| sprawdzenie | wynik |
|---|---|
| `python .ai\scripts\gen_phase2_s2a_b.py --verify` | **OK** — 6 miejsc (bajty orig.), 9 sygnatur strukturalnych, 3 membership (nie-patchować), 2 call sites z `push 0x2b4`, symulacja układu, 0 kolizji z 925 wpisami |
| `python .ai\scripts\gen_phase2_s2a.py --verify` | OK (S2a nietknięte) |
| `python .ai\scripts\gen_phase2_s4a.py --verify` | OK (S4a nietknięte) |
| `python .ai\scripts\audit_good_bounds.py` | exit 0 |
| `python .ai\scripts\test_phase2_s2a_layout.py` | OK |
| `build_all.bat` | OK (gra zamknięta — sprawdzone procesy przed buildem) |

## 7. Kryteria testu w grze (do zrobienia)

Uwaga danych: magazyny AI (typy 1/7/8/9 w `CN.PLMOD/types/houses.ini`) mają
`logicstock` **1..55 + 66** — brak 56..65 (decyzja użytkownika 19.12: „tylko dobro 66").
Dlatego w oknie free-barter **jedynym nowym wierszem powinno być dobro 66 (Węgiel)**;
57..65 pojawi się tylko po dopisaniu `logicstock` do magazynów (osobna decyzja).

1. **Okno free-barter:** handlarz (job 25) z **dwoma partnerami krajowymi**
   (np. magazyn gracza + magazyn AI `1001` na mapie `trade-test`); otwarcie okna
   handlu → wiersz **„Węgiel"** po obu stronach (jeśli oba magazyny mają `logicstock 66`),
   scroll działa, okno zamyka się bez crasha.
2. **Barter krajowy (gracz):** klik wiersza Węgiel → handlarz wozi węgiel między
   magazynami; logi `[slot66] ... (S2a)`/roszczenia kontenera; `crash.txt` 0 B.
3. **Handel krajowy AI:** AI handlarz między swoimi magazynami barteruje węgiem
   (wyszukiwarka B `FUN_00467617` = patch #6); obserwacja w grze lub logi.
4. **Regresja umów:** handel zagraniczny z `trade-test.c2m` (umowa Woda→Węgiel)
   nadal działa (gałąź umów nietknięta; scroll wspólny — sprawdź okno umów).
5. **Regresja waniliowa:** free-barter dla dóbr 1..55 działa jak przed (wiersze,
   checkmarks, sortowanie); dobra specjalne 16..23 i 56 (mapowanie na grupy) bez zmian.
6. **Zapis → wczytanie** bez crasha (okno jest UI-transient, ale standard).

Kryteria obalenia:
- crash/przycięty scroll w oknie handlu ⇒ nieznany czytelnik `+0x288` lub zły rozmiar
  obiektu — przywrócić patche #2/#3/#4 (rollback §8),
- brak wiersza Węgiel w free-barter ⇒ sprawdź `logicstock 66` obu magazynów partnera
  (`FUN_004316F3` = bramka slotu, S1) oraz czy handlarz ma **dwóch** partnerów
  (`FUN_004CC538`);
- AI nie barteruje węglem ⇒ log `[slot66]`/`[act5]` + czy wyszukiwarka B zwraca dobro
  (patch #6 na miejscu: bajt `0x42` pod `0x46793C` w obrazie).

## 8. Rollback

1. Zamknij grę. 2. Przywróć `G:\Games\CnMod-backups\S2a-b_20261219_150528\EtapC.dll`
do katalogu gry. 3. (Źródła) `git revert <commit S2a-b>` — blok `PHASE2-S2a-B` w
`patches_ext.h` jest samodzielny (6 wpisów, brak cave'ów, brak zmian hooków).

## 9. Pliki dotknięte

- `etapa_gen/patches_ext.h` (+6 wpisów, blok `PHASE2-S2a-B`)
- `.ai/scripts/gen_phase2_s2a_b.py` (nowy generator + weryfikacja + symulacja układu)
- `.ai/docs/LIMIT-DOBR.md` (§3b.2, wiersze 4c/8/10 tabeli warstw, §7 P5)
- `.ai/docs/HANDOFF-2026-12-19-S2a-B-FREE-BARTER.md`, `.ai/docs/INDEX.md`
- DLL w katalogu gry: `EtapC.dll` (nowy), `cnmod_hook.dll` (rebuild, kod identyczny)
- **Nietknięte** (WIP użytkownika): `cnmod_hook/src/hooks/hook_category.cpp/.h`
- Dane (`houses.ini`, `vehicletypes.ini`, `goods.ini`): **bez zmian** w tej sesji

## 10. Otwarte / ryzyka

1. **Dobra 56 w free-barter** to waniliowo dobro „specjalne" (`FUN_0042CF8F` =
   {16..23, **56**}) — wiersz 56 mapuje się na grupę `0x10` (mięso/żywność). W modzie
   56 = „textile/clothing" (placeholder) — rozbieżność semantyki wanilia vs mod,
   niebloker; rozstrzygnięcie przy porządkowaniu nazw dóbr 56..65.
2. **Wiersze 57..65 w oknie free-barter** wymagają `logicstock` w magazynach
   (dane, nie kod) — decision pending użytkownika (19.12: „tylko dobro 66").
3. **S2 (67..126)** nadal otwarty: flagi `+0x2C`/`lgps +0x184` poza rekordem lub
   powiększenie rekordu `vehicletype`; tabela `.rdata 0x4F6590` ma po S2a **32 wolne
   sloty**; po S2 odblokowuje się S4b w pełnym zakresie.
4. **PE TimeDateStamp** zmienia SHA `cnmod_hook.dll` przy każdym rebuildie bez zmian
   w kodzie — porównywać hash tylko z buildu tego samego dnia/kommitu.
5. Testy w grze z poprzednich sesji nadal czekają: S3-B1, S4a, strażnik 15.12,
   kryteria 2/3/4/7 S2a (panel 56..65, +/–, sumy, zapis/wczytanie).

## 11. Wynik testu w grze (19.12, 15:25) — ZALICZONY

- **Potwierdzenie użytkownika:** „Działa" (po teście S2a-b; handlarz `job=25` aktywny
  w logu: `[frames] unit=... job=25 atomic=1 ...`).
- **Logi sesji:** `logs\crash.txt` **0 B** (utworzony 15:25 przy starcie, brak wpisów
  przez całą sesję); `logs\etapc.log`: **`patches applied: 931/931 ok`** + oba strażniki
  tekstu; `logs\cnmod_hook.log`: sesja pełna (limit linii osiągnięty), `[frames]` dla
  job 25/24/8, brak crashu przy zamknięciu.
- **Kryteria §7:** 1 (okno free-barter + wiersz Węgiel/scroll/zamknięcie) ✔,
  2 (barter krajowy wozem handlarza) ✔ — conforme potwierdzeniu użytkownika;
  3 (AI barteruje węglem), 4 (regresja umów `trade-test`), 5 (regresja 1..55),
  6 (zapis/wczytanie) — brak osobnych zgłoszeń anomalii, sesja zakończona czysto.
- **Następny krok (kolejność z 19.12):** S2 (67..126) — analiza read-only:
  (a) czy pula rekordu `vehicletype` (`0x511310`, stride `0x1DC`) jest zapisywana
  (jeśli nie — powiększenie rekordu jest save-safe), (b) tablice ilości kontenera
  (`+0x338/+0x37A/+0x3BC`, 66 B, rekord instancji pojazdu `0x54C` — zapisywany!)
  i miejsce na rozszerzenie, (c) flagi `+0x2C` dla 67..126 (60 B poza `0x6F`),
  (d) `lgps +0x184` (55 B przed `logiccommander +0x1BC`), (e) wolne sloty tabeli
  `.rdata 0x4F6590` (32 po S2a).
