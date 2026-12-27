# HANDOFF 2026-12-27 — nazwy dóbr 71..126 w `goods.ini` (crash list dóbr w edytorze)

## 1. Wynik

**Problem zgłoszony przez użytkownika:** „Czyli już powinno być możliwe ustawianie węgla
w edytorze? Nigdzie go nie widzę”.

**Odpowiedź:** węgiel (66) **jest** w listach dóbr edytora, ale:
1. listy te są w oknach otwieranych z paska narzędzi `Editmodi`, nie z menu głównego:
   - **Warunki zwycięstwa** (DLG159, komenda `0x8013`) — zasoby: combo `1130`, `1131`, `1107`, `1108`, `1109`;
   - **Trybuty dla graczy** (DLG155, komenda `0x800D`) — combo `1103`, `1105`, `1107`, `1109`;
   - **Definiowanie ofert handlowych** (DLG158, komenda `0x800F`) — dobra combo `1109`, `1112`, `1110`, `1113`, `1111` (partnerzy: `1115..1119`);
   - **NIE** w „Wstawianiu postaci” (DLG151, combo `1079` = `{none, all, wood, mud, stone, mushroom}` — zbieracz nie zbiera węgla; to zamierzone).
   - Budynek produkujący węgiel to **Chata smolarza** (htype 57, lista „Wstawianie budynków” z D-f).
2. `Trybuty dla graczy` i `Definiowanie ofert handlowych` są **wyszarzone na mapie bez gracza AI** (`0x800D`/`0x800F` mają `state=0`). Po dodaniu gracza AI w `Właściwości graczy` (DLG156, `0x800B`, combo `1101` = `ai player`, OK) oba przyciski są aktywne.
3. **Crash przy otwieraniu `Warunki zwycięstwa`** (i każdego okna z listą dóbr) był skutkiem D-f: patch `0x41DF9C`/`0x41EDF4` (`cmp esi,0x37` → `0x7E`) zwiększył pętlę wypełniania combo w `FUN_0041DF50`/`FUN_0041ED90` do 127 pozycji, a `goods.ini` miał nazwy tylko **0..70** (nagłówek `0x91`, 142 stringi). Dla dobra 71 `FUN_0040B690(good,2)` → `FUN_0042EF28` → `FUN_0045602A` → `FUN_004267F6` zwracał **NULL**; `FUN_00413310` wołał `CB_ADDSTRING (0x143)` z NULL → crash w `USER32.dll+0x77745` (`mov ax, word ptr [esi]`), `0xC0000005` / `0xC000041D`. Reprodukcja przed naprawą: 27.12 12:49:48, edytor PID 16324, `df_test.c2m`, komenda `0x8013`.

**Naprawa (tylko dane, bez przebudowy DLL/EXE):** `Data\text\pol\strings\gameobjects\goods.ini`
uzupełniony nazwami `stringn 71..126` / `string ...` = `"Dobra 71"`..`"Dobra 126"`
(tool `.ai/scripts/ensure_goods_names.py --write --from 71 --to 126`).
Plik: **5815 B** (było 3382 B), nagłówek **`0x101`** (257 = 254 stringi + 3), 127 par dóbr,
cp1250/CRLF/BOM-free. Backup obok pliku: `goods.ini.bak_goodsname_20261227_125108`
(3382 B, SHA256 `B96D1E121AFEC1F90158B1803E5299A705E1F06E0CFD9808722B7C362E37DB14`),
kopia poza repo: `G:\Games\CnMod-backups\goods-20261227-125108\` (przed + po).
Nowy SHA256 `goods.ini`: `2CBA96B57D7EA43CBCC265BB7DF8EB0DF2BB89AD26DEEA0C1C4E2950227B83FD`.
`EtapD.dll`, `launcher_editor.exe`, `EtapC.dll`, `cnmod_hook.dll` i `patches.h`
(379 wpisów) **nietknięte**; WIP `cnmod_hook/src/hooks/hook_category.*` nietknięty.

## 2. Weryfikacja

1. `python .ai\scripts\verify_goods_text_ids.py --max-good 126 --require-upto 126`
   → `liczba wpisow 254 (id 0..253)`, `dobra z nazwa 127 (0..126)`, `bez nazwy []`, `WYNIK: OK`.
2. `python .ai\scripts\ini_normalize.py` (dry-run) → `plikow zmienionych 0`, `linii mojibake 0`.
3. **Test żywego edytora (`edytor.bat podstawowy`, PID 8728, `df_test.c2m`):**
   - `PostMessage(WM_COMMAND 0x8013)` → okno `Warunki zwycięstwa` **otwiera się bez crashu**;
     combo `1130`, `1131`, `1107`, `1108`, `1109` mają `n=127`, a `Węgiel` jest pod
     **indeksem 66** (sąsiedzi `items[64:68] = ['Skrzynie', 'Wszystko', 'Węgiel', 'Dobra 67']`);
   - wybór `66` w każdym z 5 combo (`CB_SETCURSEL`, `CBN_SELCHANGE`) → `CB_GETCURSEL=66`,
     tekst `'Węgiel'`; klik `OK` zamyka okno bez crashu, proces żyje.
4. **Test na nowej mapie (`Tworzenie nowej mapy` → `Moja mapa [100x100]`, PID 11580):**
   - otwarcie `Właściwości graczy` (`0x800B`), ustawienie drugiego gracza `1101=2` (`ai player`),
     OK → `Editmodi` `0x800D` i `0x800F` przeszły ze `state=0` na `state=4`;
   - `Trybuty dla graczy` (`0x800D`): combo `1103`, `1105`, `1107`, `1109` → `n=127`, `Węgiel` pod `[66]`;
   - `Definiowanie ofert handlowych` (`0x800F`): combo `1109`, `1112`, `1110`, `1113`, `1111`
     → `n=127`, `Węgiel` pod `[66]` (combo partnerów `10` pozycji bez zmian);
   - ponowne `Warunki zwycięstwa` (`0x8013`) bez crashu; oba dialogi zamknięte przyciskami Anuluj/OK.
   - Proces edytora zamknięty po teście.
   - Uwaga: `0x8013` na `df_test.c2m` przed naprawą crashował (`USER32+0x77745`), po naprawie
     ta sama sekwencja przechodzi. `Remik's Editor.exe` ma identyczną sekcję `.text` i czyta
     ten sam `goods.ini` — poprawka danych obowiązuje oba edytory.

## 3. Stan i następny krok

- **Etap D:** D-f, D-a, D-b (zamknięte w D-f), D-c, D-d oraz naprawa nazw dóbr 71..126 —
  gotowe. **Zostało tylko pełne D-e** (`tribetypes.ini`: przesunięcie tablic per-plemię
  `0x282F0`, tak aby zawód 56 i dobra 66+ nie kolidowały z `prodmap +0x14928`).
- **Gra:** bez zmian w DLL — nadal otwarte S2-4 (wycofanie danych testowych 67..70),
  test migracji starego zapisu S2-2 (`0x54C→0x6D0`) i zaległe testy S1/S4a/S3-B1.
- `LIMIT-DOBR.md` §3c.4 (nowy) + §3 wiersz 5b (nazwy dóbr 0..126).
