# HANDOFF 2026-10-24 — WĘGIEL: BRAK OBRAZKA I MAGAZYNU (good 66)

## 1. Objaw

Nowy surowiec węgiel (dobro 66, zawód 56 Smolarz):
- **Brak obrazka/ikony** w UI (crash 0xC0000005 @0x47E7E2 przy rysowaniu, potem puste pole)
- **Nie pokazuje się w magazynie** (lista dóbr ze stockiem pomija good 66)

## 2. Root cause

### 2.1 Brak obrazka — brak wpisu w `goodgraphics.cif`

Tablica ikon dóbr `DAT_00568740` (goodgraphics) miała tylko 66 wpisów (0..65). Dla dobra 66:
- `FUN_0047e381` case 0xA: `cmp eax,0x42` @0x47E7D0 → good >= 66 zwraca NULL → dereferencja NULL = crash
- Tablica `DAT_00568740` ma 0x108 B = 66 wpisów; brak miejsca na indeks 66
- Loader tablicy odrzucał good >= 0x42

Brak było też wpisu `logicgood 66` w pliku `Data\engine2d\inis\goods\goodgraphics.cif` — nawet po rozszerzeniu tablicy nie było pod quéj grafiki przypisać.

### 2.2 Magazyn — granica pętli 0x42 → 0x43

FUN_00497bc8 (lista dóbr ze stockiem / magazyn) iterowała po dobrych z bound 0x42 (0..65). Węgiel (66) nigdy nie trafiał na listę.

## 3. Co zmieniono

### 3.1 `Data\engine2d\inis\goods\goodgraphics.cif` (poprawa danych)

Dodano wpis `logicgood 66` z grafiką `good_stone` (przygotowane skryptem `.ai\tmp\fix_coal_icon.py`, uruchomiony z `--apply`):

```
%01%goodgraphics
%02%logicgood 66
%02%graphicshumanrandompalette "good_stone"
```

Nagłówek CIF zaktualizowany: 0x6F (111) → 0x72 (114 linii %), 37 → 38 wpisów, rozmiar 3066 → 3147 B.
Backup: `goodgraphics.cif.bak_coal_20261024_132909`.

### 3.2 Już istniejące patche EtapC (w EtapC.dll, 678/678 ok)

Wszystkie poniższe patche były już w `etapa_gen\patches_ext.h` i są zastosowane w runtime:

| Adres RVA | Opis |
|---|---|
| `0x007E7D0` | FUN_0047e381 goods-icon bound 0x42 → 0x43 (naprawa NULL-deref crash @0x47E7E2) |
| `0x008A193` | FUN_0048a162 goodgraphics array 0x108 → 0x10C (67 wpisów) |
| `0x008A254` | FUN_0048a162 goodgraphics loader bound 0x42 → 0x43 |
| `0x00097D63` | FUN_00497bc8: lista dóbr ze stockiem (magazyn) 0x42 → 0x43 |
| `0x000C6BF7` | FUN_004c6a05 panel produkcji pracownika: bound 0x42 → 0x43 |
| `0x000AC6E9` | Okno człowieka pętla wierszy produkcji 0x42 → 0x43 |
| `0x004B279`, `0x002C93E`, `0x00319E1`, `0x0031A92`, `0x004B52F` | Różne strażniki dobru 0x42 → 0x43 |

## 4. Stan danych (goodtypes.ini / houses.ini)

- `Data\logic\goodtypes.ini`: type 66 ma `landscapetype 19` ✅ (już ustawione przez wcześniejszą sesję)
- `Data\logic\houses.ini`:
  - Chata smolarza (logictype 57): `logicstock 66 15 0`, `logicproduction 66` ✅
  - Budynek magazynowy (ok. linii 59): `logicstock 66 150 0` ✅ — przyjmuje węgiel
- `Data\text\pol\strings\gameobjects\goods.ini`: `stringn 66 "Węgiel"` ✅

`ini_normalize.py` dry-run: `plikow zmienionych 0` — 0 U+FFFD, 0 BOM, 0 mieszane EOL.

## 5. Co pozostało (otwarte)

| Problem | Lokalizacja | Uwagi |
|---|---|---|
| Storage UI może nie pokazywać nowych dóbr | pętla `0x415E8E` | `re_ui_system.md` §6: crash jeśli bound extended, `sub esp,0x2A4` overflow — UNSAFE do patchowania. Nie ruszane. |
| Większość patchy w `patches_ext.h` używa `0x7F` zamiast wymaganego `0x43` | `etapa_gen\patches_ext.h` | Łamie AGENTS.md §4 "Granica dóbr: 0x42 → 0x43, nigdy 0x7F". Dotychczasowe patche węglowe poprawnie używają `0x43`. |

## 6. Jak zweryfikować

1. Uruchomić grę przez `modlauncher.exe` (gra musi być zamknięta przed ewentualnym nadpisaniem DLL, ale zmiana dotyczy tylko pliku danych `.cif` — restart gry wystarczy).
2. W oknie smalarza (job 56) sekcja „Praca" powinna pokazywać `> Węgiel <inf>`.
3. W panelu budynku / magazynie węgiel powinien mieć ikonę (grafika `good_stone`) i pojawiać się na liście stocku.
4. Logi: `logs\etapc.log` → `patches applied: 678/678 ok`; `logs\cnmod_hook.log` → `[stock] WEGL good=66`.

## 7. Pliki zmienione

| Plik | Zmiana | Typ |
|---|---|---|
| `Data\engine2d\inis\goods\goodgraphics.cif` | +`logicgood 66` / `good_stone`, nagłówek 0x72 | Dane (CIF) |
| `Data\engine2d\inis\goods\goodgraphics.cif.bak_coal_20261024_132909` | Backup przed zmianą | Backup |

## 8. Pliki niezmienione (kontekst)

- `etapa_gen\patches_ext.h` — już zawiera wszystkie potrzebne patche `0x43` dla węgla
- `etapc\src\patches.h` — nie jest kompilowany (build używa `-I"..\etapa_gen"`)
- `cnmod_hook\src\main.cpp` — ma strażnik `hook_gate_431f37` dla good >= 66
- `Data\logic\goodtypes.ini` — `landscapetype 19` dla type 66 (bez zmian)
- `Data\logic\houses.ini` — `logicstock 66` w magazynie i chatce smolarza (bez zmian)
