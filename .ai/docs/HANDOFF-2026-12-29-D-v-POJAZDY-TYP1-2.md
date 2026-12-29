# Handoff — Etap D / D-v: pojazdy typ 1 „Wózek Ręczny” i typ 2 „Zaprzęg” w edytorze map (29.12.2026)

## 1. Cel

Dwa pytania użytkownika:

1. „Czy w edytorze map możemy postawić wózek ręczny dla kupca? W vehicle widzę tylko drakkar i katapulta”.
2. „Czy możemy też dodać wóz ciągnięty przez woła?”.

Odpowiedź: tak. Okno „Wstawianie pojazdów” (DLG 152) w obu edytorach miało filtr
`{3,5}` (Drakkar, Katapulta). D-v odblokowuje **typ 1 „Wózek Ręczny”** (handcart)
i **typ 2 „Zaprzęg”** (wewnętrznie `oxcart` — to jest właśnie wóz z wołem używany
przez mapy gry). Zaimplementowane w `EtapD.dll` (nakładka edytorów, **nigdy** w grze).

## 2. Analiza (statyczna, dekompilacja + dane)

- Lista pojazdów: `FUN_0041F4D0` (`0x41F4D0`) iteruje typy `0..FUN_0040C650()` (=7
  rekordów vehicletype) i dodaje tylko te, dla których `FUN_0040C670` (ważność)
  zwróci true **i** filtr `lParam == 5 || lParam == 3` (`0x41F550`) przepuści.
- Ważność typu: `FUN_0042CE1A` (`0x42CE1A`) zwraca false dla typów **1/2/4/6**
  (wczesne porównania `0x42CE1E..0x42CE30` kończą się `xor al,al`); tylko 3/5
  przechodzą do lookupu jobgraphics (`FUN_0043B682`).
- Walidacja postawienia: `FUN_0042CE92` (`0x42CE92`) → `FUN_0042CED2`
  (`0x42CED2`) akceptuje tylko typ 3/4 (woda, `FUN_0045AE55==2`) i typ 5 (ląd,
  footprint `DAT_00553D70+0x96c`). Typy z `logicsize 0` (handcart, oxcart) bez
  footprintu były odrzucane — dlatego trzeba było cave.
- Nazwy wewnętrzne (`Data\logic\vehicletypes.ini`): 1 „handcart”, 2 „oxcart”,
  **6 „oxcart” (duplikat!)**, 3 „ship small”, 4 „ship big”, 5 „catapult”.
- **Typ 6 celowo niewystawiony**: ma `logicdragginganimaltribe 10` +
  `logictransformvehicleType 2`, czyli jest stanem przejściowym przed
  transformacją w typ 2; zapis `setvehicle` nie rozróżnia typów 2/6 (obie mają
  name „oxcart”), a loader `FUN_00455E0E` zwraca **pierwsze** trafienie
  (indeks 2 < 6) — czyli zawsze typ 2. Wystawienie typu 6 dałoby pojazd, który po
  zapisie/wczytaniu zamienia się w typ 2.
- **Typ 2 to właściwy „wóz z wołem”**: jobgraphics dla typu 2 ma paletę `oxcart`
  (`CN.PLMOD\types\vehiclestype\jobgraphics.ini`, pary logicvehicle 2 dla plemion
  1/2/3/4), a mapy gry (`CN.PLMAPS\2Forty`, `BLEKINY_NURT`, `Francja`, …) już
  używają `setvehicle … "oxcart"` — wczytuje się z nich typ 2. Zapis z edytora w
  tym samym formacie = pełna kompatybilność z grą.

## 3. Implementacja

4 wpisy strony + 2 cave w ogonie `.text` (`0xDE7F4..0xDF000`, zero-refowy):

| VA | zmiana | opis |
|---|---|---|
| `0x42CE21` | `74 23` → `90 90` | typ 1 nie odrzucany w `FUN_0042CE1A` (przechodzi do lookupu jobgraphics) |
| `0x42CE2B` | `74 19` → `90 90` | typ 2 nie odrzucany (jw.) |
| `0x41F550` | `E9` → cave `0xDE900` | filtr listy `{3,5}` → `{1,2,3,5}` |
| `0x42CEAE` | `E8` → cave `0xDE920` | walidacja postawienia dla typów 1/2 |

- **Cave 0xDE900 (30 B)**: `cmp ebx,5 / 3 / 1 / 2; je allow` → `jmp 0x41F5A2`
  (skip), `allow: jmp 0x41F55A`.
- **Cave 0xDE920 (48 B)**: `mov eax,[esp+8]` (typ); typ 1 lub 2 →
  `push [esp+4]` (tile), `call 0x4537C9` (tile→komórka), `pop ecx`, `mov ecx,eax`,
  `call 0x45AE55` (teren), `sete al`, `movzx eax,al`, `ret 8`; inne typy →
  `jmp 0x42CED2` (oryginalna walidacja). Teren == 1 = ląd (jak katapulta);
  brak pętli footprintu, bo `logicsize 0`.

Generator + weryfikator: `.ai/scripts/gen_editor_df.py` (sekcja D-v),
tabela `etapd/src/patches.h`: 585 → **599 wpisów** (`--verify` OK).

## 4. Build i backupy

- Gra i edytory zamknięte przy nadpisywaniu DLL/EXE.
- `cmd /c etapd\build.bat` OK:
  - `EtapD.dll` **94 720 B**, SHA256 `EAD73998E9A72338AB30851170E46C2956B2279E42B74ADE152ECF8043BD3720`
  - `launcher_editor.exe` **44 544 B**, SHA256 `E5AE7CD0E031907C2F76729088217CA6B87DBB4211928597A5D3E6EA8AC6E9E2`
- Backupy: `G:\Games\CnMod-backups\EtapD_Dv_20261229-190605\` (przed D-v),
  `G:\Games\CnMod-backups\EtapD_Dv2_20261229-220430\` (między D-v a D-v2).
- `EtapC`/`cnmod_hook`/`patches_ext.h` nietknięte; WIP `hook_category.*` nietknięte.

## 5. Weryfikacja

- `python .ai\scripts\gen_editor_df.py --verify` — OK (599/599, disasm cave OK,
  ogon `.text` zera, brak nakładania wpisów).
- Logi: `logs/etapd.log` → `patches applied: 599/599 ok`; `logs/crash.txt` 0 B.
- **Lista pojazdów** (odczyt live listboxa DLG 152): 4 pozycje —
  `Wózek Ręczny` (itemdata 1), `Zaprzęg` (2), `Drakkar` (3), `Katapulta` (5).
- **Stawianie**: klik na mapie z wybranym typem stawia pojazd. Użytkownik:
  „Zaprzęgi już można postawić - przetestowałem”.
- **Zapis**: `Zapisz jako` → `.ai/tmp/etapd/dv_oxcart.c2m.c2m`; w CIF:
  2× `setvehicle 0 "viking" "handcart" …` + 4× `setvehicle 0 "viking" "oxcart" …`
  — format identyczny z mapami CN.PLMAPS.
- **Wczytanie zapisanej mapy**: użytkownik — „Sam wczytałem taką mapę i działa”.
- `Remik's Editor.exe`: `.text` bajt w bajt identyczny z Edytorem podstawowym
  (zweryfikowane w D-f/D-a/D-c), nakładka wspólna — nie testowano osobno w tej
  sesji (użytkownik potwierdził w Edytorze podstawowym).

## 6. Ograniczenia / otwarte

- **Postawienie pojazdu ≠ kupiec.** „Dla kupca” wymaga `sethuman … "trader"` +
  `attachtovehicle` — to skrypty map, edytor nie ma takiej funkcji UI. Pojazd z
  listy to statyczny obiekt z ładownią (dobra 1..70 wg `logicgood`), który gra
  obsłuży jak każdy inny `setvehicle`.
- Typ 6 „Wóz” celowo niewystawiony (duplikat nazwy z typem 2, stan przejściowy).
- Okno pojazdów otwierają przyciski paska narzędzi o komendach
  `0x8027/0x8028/0x800C/0x802A` (tryb pojazdów) — przydatne do testów.
- Do zrobienia (następna sesja): osobny test Remika (lista + stawianie + zapis).
