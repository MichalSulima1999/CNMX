# HANDOFF 2026-12-19 (wieczór) — S2a: test w grze ZALICZONY + naprawa `hook_canenter_44b9fd` + mapa-fixture handlu

**Status: test handlu węglem (dobro 66) w grze — ZALICZONY (potwierdzenie użytkownika
„działa handel węglem"). Po drodze: crash `0xC0000096` przy ładowaniu mapy z
`attachtovehicle` zdiagnozowany i naprawiony w `cnmod_hook`; dwa narzędzia map
testowych; korekta audytu edytora (§6.2).** Zakres kodu: wyłącznie sygnatura hooka
diagnostycznego — zero zmian w `EtapC`, `patches_ext.h` (925) i danych.

## 1. Test S2a w grze — przebieg

1. Fixture `CN.PLMAPS\S2A_HANDEL` (z donora `Dreamway`, skrypt
   `.ai/scripts/make_s2a_trade_map.py`) — **uruchomił się crashem** `0xC0000096`
   (§2 niżej). Użytkownik zrobił w międzyczasie własną mapę `usermaps\trade-test.c2m`
   (edytor, 50×50, 2 graczy viking).
2. Crash naprawiony (§2). `CN.PLMAPS\S2A_HANDEL` nie był ponownie testowany —
   użytkownik testował na `trade-test`.
3. Patch `trade-test.c2m` (`.ai/scripts/patch_trade_test_c2m.py`): umowa
   `tradeagreement 1001 1 1 2 1` (Woda→Glina) → **`1001 1 1 66 1`** (Woda→Węgiel)
   + `addgoods 66 10` na magazynie AI `1001`; `map.dat` bajt w bajt bez zmian;
   backup `trade-test.c2m.bak_s2a_20261219_123048`; nagłówek CIF `0xB6→0xB7`
   (183 wpisy = faktyczna liczba); weryfikacja round-trip `cif2txt.exe C` OK.
4. **Wynik: „działa handel węglem"** — umowa 1 Woda → 1 Węgiel na magazynie AI
   (`htype=7/9`, `slot=49` w logu) wykonuje się, transport idzie.

### Dowody z logów (sesja po naprawie, ~12:08+)

| log | fakt |
|---|---|
| `logs\etapc.log` | `patches applied: 925/925 ok`, oba strażniki tekstu zainstalowane |
| `logs\cnmod_hook.log` | `[slot66] container=... good=66 -> revmap slot=59 (S2a)` — **280 861** wywołań, slot **59** (zgodnie z S2a: dobro 66 = slot 59) |
| `logs\cnmod_hook.log` | `[canenter] container=... unitIdx=0 -> ... caller=0041dba4` / `0043d4da` — nowe, poprawne logi naprawionego hooka |
| `logs\cnmod_hook.log` | `[g431F37] universal: ... htype=7/9 good=66 -> slot=49` — magazyny AI przyjmują węgiel |
| `logs\cnmod_hook.log` | `[exit] transport: slot66=280861 ed3a=89 act5=574 canenter=1`, `save: migracje=0` |
| `logs\crash.txt` | brak nowych wpisów (ostatni = crash sprzed naprawy, 12:06:59) |

### Kryteria testu S2a (§7 handoffu S2a)

| # | kryterium | stan |
|---|---|---|
| 1 | start bez crasha | ✔ (po naprawie `canenter`; wcześniejszy crash nie był wina S2a) |
| 2 | panel handlu pokazuje 56..66 | niepotwierdzone jawnie (testowano umowę, nie panel) |
| 3 | +/– dwóch dóbr w jednym kontenerze | niepotwierdzone |
| 4 | sumy kontenera | niepotwierdzone jawnie (`stock_write=3018` w logu) |
| 5 | `[slot66] ... slot=59 (S2a)` w logu | ✔ (280 861×, zero `slot=60`) |
| 6 | handel/barter dobrzem 56..66 | ✔ dla **66** (umowa Woda→Węgiel działa) |
| 7 | zapis → wczytanie bez crasha | niepotwierdzone jawnie |

## 2. Crash `0xC0000096` przy ładowaniu `S2A_HANDEL` — root cause i naprawa

**Objaw:** `logs\crash.txt` `CRASH #1 code=0xC0000096 addr_va=0x0019F990` (wykonanie
ze stosu), `ESI` = string `"$maproot$\map.ini"`, stack wskaźniki `0041D281`/`0041D0FA`
(parser mapy `FUN_0041D290`), ostatni log hooka:
`[canenter] container=1ab28db0 vtIdx=1 arg1=4316068 arg2=0 -> 447909633 caller=0019f98c (#1)`.
`4316068 = 0x41DBA4` = adres powrotu z `call 0x44B9FD` w gałęzi `attachtovehicle`
(`0x41DB9F`) — czyli **pierwsze w historii logów trafienie w hook `0x44B9FD`**
(wcześniejsze mapy nie łączyły jeźdźców z pojazdami przez `attachtovehicle`, a hook
logował tylko `canenter=1` w całości poprzedniej sesji).

W całym 161 MB logu są **tylko 4 linie `[canenter]`**: jedna ze sesji crashu (stary
format, zniszczony `caller=0019f98c`) i trzy po naprawie (`0041dba4`, `0043d4da` ×2) —
hook istniał od 18.11 (diagnostyka transportu), ale wcześniejsze mapy nie łączyły
jeźdźców z pojazdami, więc `0x44B9FD` nie było wywoływane.

**Root cause (dowód zamknięty, disasm `CN.PLMOD.exe`):**

```
44b9fd: push ebp; mov ebp,esp; ... 
44ba0a: call 0x44bb55          ; (this=ecx=KONTENER, arg=[ebp+8]=jednostka)
44ba83: ret 0x4                ; <- 1 argument na stosie
```

Oba wywołania: `0x41DB96 push [eax+4]; call 0x44b9fd` i `0x43D4D2 push [esi+4];
call 0x44b9fd` — **jeden** argument (`unitIdx`). Hook `hook_canenter_44b9fd` w
`cnmod_hook` miał błędną sygnaturę: `typedef int32_t (__fastcall *FnCanEnter)(void*,
void*, int32_t a, int32_t b)` + `hook(void*, void*, int32_t a, int32_t b)` — GCC
zwracał przez `ret 8`, psując stos wywołującego (ESP +8 zamiast +4) ⇒ skok w
niezainicjalizowaną pamięć stosu (`0x19F990`) ⇒ `0xC0000096`. **Patch próbowany
wcześniej: nie** — defekt istniał od wdrożenia hooka (2026-11-18, diagnostyka
transportu), ale pierwszy (i jedyny) realny call w logach to właśnie sesja crashu
19.12 z mapy `S2A_HANDEL` (`attachtovehicle` przy wózku handlarza).

**Naprawa (tylko `cnmod_hook/src/main.cpp`, logika bez zmian — hook nadal tylko loguje):**

- `typedef int32_t (__fastcall *FnCanEnter)(void* self, void* edx, uint32_t unitIdx);`
- `hook_canenter_44b9fd(void* self, void* edx, uint32_t unitIdx)` + log `unitIdx=%u`.
- Weryfikacja `objdump cnmod_hook\build\main.o`: `hook_canenter_44b9fd` kończy się
  `13d3: c2 04 00 ret 0x4` ✔.

**Artefakty:**

| plik | rozmiar | SHA256 |
|---|---|---|
| `cnmod_hook.dll` (po naprawie) | 281 600 B | `CC3BE9A64279F2FBBBD262DD881CDCE604785BCA40D3B0CBA9841D897F04FD85` |
| backup przed naprawą | 281 600 B | `5A4CFF2DA72663697A6DD9E8C9B7F7842B241ADC46163C146D92316C801E67CE` (`G:\Games\CnMod-backups\cnmod_hook_canenter_20261219_120822\`) |

`EtapC.dll` **nietknięty** (116 736 B, `52C6E9C6...A86`), `patches_ext.h` 925 bez zmian.
Po naprawie: mapa `trade-test` ładuje się i handel działa (sesja z §1).

**Lekcja do `AGENTS.md`/konwencji:** każdy hook MinHook musi mieć zweryfikowaną konwencję
i `ret N` z **disasma oryginalu** (`objdump`), nie z komentarza w typedefie — trzy
wcześniejsze hooki miały to wpisane w komentarzach, ten jeden nie miał.

## 3. Mapa-fixture `CN.PLMAPS\S2A_HANDEL` (generator, nierozstrzygnięty donor)

- Skrypt: `.ai/scripts/make_s2a_trade_map.py` (build + `--verify`; donor `Dreamway`,
  cp1250/CRLF/bez BOM, unikalny `mapguid`, umowy `1002 66 1 4 2` + `1002 4 2 66 1`,
  magazyn gracza `2000`, `handcart` + `trader` + `attachtovehicle`, `ExploreArea`).
- **Fakt z decomp (`0x41086a.c` / `FUN_00410b58`):** gra skanuje `CN.PLMAPS\` jako
  **rozpakowane podkatalogi z `map.ini`**, a `UserMaps\` tylko jako **spakowane `.c2m`** —
  dlatego fixture leży w `CN.PLMAPS\`, nie w `usermaps\`.
- Fixture **nie był testowany po naprawie** (użytkownik wybrał własną mapę). Znane
  usterki do poprawienia przed użyciem: w umowach `4` (pszenica) zamiast `5` (drewno);
  handlarz `trader` (job 25) przy wózku `handcart` — do zweryfikowania w grze, czy
  `attachtovehicle 102 117` (bez `moveintovehicle`) wystarcza.
- **Format `.c2m` (rozszyfrowany przy patchu `trade-test`):** nagłówek `5 × uint32`
  (`ver=1, dir_cnt, file_cnt, root_id, table_len`), tabela wpisów od `0x14`
  (`len8 + "currentusermap\\map.dat" + off + sz` itd.), dane po tabeli; `map.cif`
  dekoduje `mapper tools\cif2txt.exe C`, `%01%`/`%02%` = poziomy sekcji/wpisu,
  nagłówek `<CULTURES_CIF_BEGIN><size><count>` musi zgadzać się z liczbą linii `%01%`+`%02%`.

## 4. Korekta `AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md` §6.2

Poprzedni zapis „`tradeagreement <plemię> <dobro1> <dobro2> <ilość1> <ilość2>`" był
**błędny**. Poprawny format (dowody: `0x41caac.c`, `0x4cb396.c`, `0x46d53a.c`, mapy
`Dreamway`/`cn_0`/`trade-test`): **`tradeagreement <houseID> <good1> <qty1> <good2> <qty2>`**,
gdzie `<houseID>` = `*(int*)(bld+0x7cc)` (ostatni argument `sethouse`); umowy akceptują
**wyłącznie budynki AI** (`FUN_0041CAAC` odrzuca właściciela ≥ 0x14 i gracza-human);
maks. **60 umów łącznie** (`0x3C`, nie „na plemię"). Dopisane też: `sethouse`/`sethuman`/
`setvehicle`/`addgoods`/`setproducedgood` (granica 0..65!) z `0x41d290.c`, rola handlarza
(job 25/26, slot `unit+0xB44`, `FUN_00449F2F`), ścieżki `FUN_004CB396` (umowy bez limitu
0x37; free-barter z limit 1..55 i kolidującymi tablicami `+0x78/+0x180/+0x288`),
`FUN_0046D53A` (transport zagraniczny — bez pętli 0x37), `FUN_0046733F`/`FUN_00467617`
(AI domestic — pętle 0..0x37, poza S2a).

## 5. Pliki dotknięte (sesja)

- `cnmod_hook/src/main.cpp` — naprawa sygnatury `FnCanEnter`/`hook_canenter_44b9fd`
  (`ret 8` → `ret 4`); **commit**
- `.ai/scripts/make_s2a_trade_map.py` — nowy (fixture `CN.PLMAPS\S2A_HANDEL`); **commit**
- `.ai/scripts/patch_trade_test_c2m.py` — nowy (patch `trade-test.c2m`); **commit**
- `.ai/docs/AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md` — korekta §6.2; **commit**
- `.ai/docs/LIMIT-DOBR.md` — §3b.1: status testu + nowa nazwa DLL; **commit**
- `.ai/docs/HANDOFF-2026-12-19-S2a-HANDEL-56-66.md` — status + §11 (wynik testu); **commit**
- `.ai/docs/INDEX.md` — wpis tej sesji; **commit**
- Poza gitem: `CN.PLMAPS\S2A_HANDEL\` (fixture), `usermaps\trade-test.c2m` (+backup),
  `cnmod_hook.dll` (nowy build), `G:\Games\CnMod-backups\cnmod_hook_canenter_20261219_120822\`
- **Nietknięte** (WIP użytkownika): `cnmod_hook/src/hooks/hook_category.cpp/.h`

## 6. Co dalej (kolejność uzgodniona z użytkownikiem 19.12)

1. ~~Porządek dokumentacyjny + commit~~ — **ta sesja**.
2. **Domknięcie handlu 56..66**: free-barter w oknie handlu (`FUN_004CB396` gałąź
   `1..0x37`, kolidujące tablice `+0x78/+0x180/+0x288`) + AI domestic barter
   (`FUN_0046733F`/`FUN_00467617`/`0x467939`) — najpierw analiza read-only, potem
   plan patchy do zatwierdzenia.
3. **S2 (67..126)**: flagi `+0x2C`/`lgps +0x184` poza rekordem lub powiększenie rekordu
   `vehicletype` (40–60 patchów), tabela `.rdata 0x4F6590` (zostało 32 wolne sloty),
   potem S4b (`0x467939`).
4. Równolegle: testy w grze S3-B1, S4a, strażnik 15.12; Etap D (edytor) jeśli zajdzie
   potrzeba GUI.

## 7. Kryteria obalenia (gdyby handel 66 przestał działać)

- `[slot66]` w logu znika lub pokazuje `slot=60` ⇒ `logicgood` w `Data\logic\vehicletypes.ini`
  nie zostało wczytane (60 wpisów w typach 1,2,3,4,6) albo `EtapC` nie wstrzyknął 925.
- Crash przy `attachtovehicle` ⇒ sprawdź, czy `cnmod_hook.dll` to build `CC3BE9A6...`
  (`ret 4`); backup poprzedniego: `cnmod_hook_canenter_20261219_120822`.
- Umowa niewidoczna w panelu ⇒ dobro po drugiej stronie umowy musi mieć `stringn` w
  `goods.ini` (inwariant 15.12; 66 ma „Węgiel").
