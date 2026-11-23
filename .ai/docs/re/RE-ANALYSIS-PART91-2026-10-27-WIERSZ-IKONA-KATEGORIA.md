# RE-ANALYSIS-PART91-2026-10-27-WIERSZ-IKONA-KATEGORIA.md

## Cel
Wyjaśnienie trzech problemów z węglem (dobro 66):
1. Brak wiersza w Kwaterze Głównej (zakładka zapasów/magazyn)
2. Brak ikony w smolarni
3. Brak konfigurowalnej kategorii dóbr (użytkownik chce "Surowce", ini-configurable)

---

## 1. Brak wiersza w magazynie (Kwatera Główna, stock 00/01/02)

### Przyczyna: flaga w wpisie `logicstock` = 0

W obu funkcjach rysowania panelu magazynu (`FUN_004a693b` zakładka 5, `FUN_004a76fd` zakładka 5) logika jest identyczna:

```
if (*local_c == 0) {          // local_c = bajt flagi wpisu logicstock (+8)
    local_20 = local_20 + 0x12;   // TYLKO przesunięcie Y — wiersz POMIJANY
} else {
    // RYSUJ: ikona (FUN_004e2172 z gfxgood_...) + nazwa (FUN_0042f710)
}
```

Wszystkie wpisy `logicstock 66` w `CN.PLMOD/types/houses.ini` miały flagę **0**:

| Budynek | Wpis | Flaga | Efekt |
|---|---|---|---|
| headquarters | `logicstock 66 150 0` | 0 | brak wiersza |
| stock 00 | `logicstock 66 45 0` | 0 | brak wiersza |
| stock 01 | `logicstock 66 70 0` | 0 | brak wiersza |
| stock 02 | `logicstock 66 120 0` | 0 | brak wiersza |
| work charcoal burner | `logicstock 66 15 0` | 0 | brak wiersza |

Flaga `0` = wiersz niewidoczny. Flaga `1` = wiersz widoczny (ikona + nazwa).

**Uwaga:** `FUN_00431a83` (zwraca ilość dobra) dla good 66 zwraca `0.0` (`66 < 0x42` → false), ale jej wynik **nie decyduje** o rysowaniu wiersza — decyduje wyłącznie flaga. Węgiel może mieć ilość 0 i nadal się pojawi, jeśli flaga = 1.

W smolarni użytkownik widzi "wiersz" — to wiersz produkcji w sekcji „Praca” (`Węgiel ∞`), a nie wiersz w zakładce „Zapasy”. W zakładce zapasów nigdzie nie ma węgla, bo wszystkie flagi są 0.

### Zmiana danych
Wszystkie `logicstock 66 X 0` → `logicstock 66 X 1` w `CN.PLMOD/types/houses.ini`:
- `headquarters`: `logicstock 66 150 1`
- `stock 00`: `logicstock 66 45 1`
- `stock 01`: `logicstock 66 70 1`
- `stock 02`: `logicstock 66 120 1`
- `work charcoal burner`: `logicstock 66 15 1`

Backup: `CN.PLMOD/types/houses.ini.bak_logicstock_flag_20261027`
Plik znormalizowany: cp1250, CRLF, bez BOM, 0 U+FFFD (`ini_normalize.py` → `plikow zmienionych 0`).

---

## 2. Brak ikony w smolarni

Kiedy flaga w `logicstock` będzie `1`, kod wykona:
- `FUN_004e2172(...)` z format stringiem `gfxgood_%d_1__1f` (VA `0x507710`) — grafikę ikony
- `FUN_0042f710(66, 1)` — nazwę dobra z tabeli `DAT_00511698` (indeks `66*2+1 = 133`)

W `goodgraphics.cif` jest już `logicgood 66 / good_stone`, a plik `goods_stone.pcx` istnieje. Gdy flaga zostanie 1, ikona powinna się pojawić.

Jeśli ikona nadal nie będzie widoczna po zmianie flagi na 1, trzeba zbadać:
- Czy `FUN_0042f710(66, 1)` zwraca poprawną nazwę (czy `DAT_00511698` ma wpis pod indeksem 133)
- Czy zasób `gfxgood_66_1__1f` jest powiązany z `good_stone.pcx`
- Czy `FUN_004b8b04` (rysowanie na powierzchni `this + 0x308`) działa poprawnie dla good 66

---

## 3. Kategoria dóbr — ini-configurable

### Stan obecny
`FUN_0045cbbe @ 0x45CBBE` jest **hardcoded** — zwraca kategorię 5 dla dobra 66 (wszystko poza 0x1E-0x2A). Nazwy kategorii (IDs 0xdc–0xe2 w text group 5) **nie ma w żadnym pliku tekstowym** gry (sprawdzone wszystkie `.cif` w `Data/text/pol/strings/ingamegui/` — tylko string 220 "Żaden"). Kategorie są wyłącznie w kodzie.

### Rozwiązanie: hook w cnmod_hook

Zgodnie z zasadą podziału (zachowanie → cnmod_hook, dane/limity → EtapC), dodano hook nad `FUN_0045cbbe @ 0x45CBBE`:

**Plik:** `cnmod_hook/src/main.cpp` (dodane w tej sesji)
- `HookedGoodCategory(int good)` — detour: jeśli good jest w mappingu z INI, zwraca kategorię z INI; w przeciwnym razie oryginał
- `LoadGoodCategoryIni()` — wczytuje `CN.PLMOD/types/goodcategories.ini`, sekcja `[goodcategories]`
- Rejestracja przez MinHook w `install_hooks()` (hook #18)

**Plik:** `CN.PLMOD/types/goodcategories.ini` (utworzony wcześniej, cp1250/CRLF/bez BOM)
```
[goodcategories]
66 = 5
```

Użytkownik zmienia `5` na właściwe ID kategorii "Surowce" (0–6), gdy tylko je pozna.

**Build:** `cnmod_hook\build.bat` — zmiana dodana: `-std=c++17` (g++ 8.5 domyślnie używa gnu++14, który nie obsługuje `std::is_same_v` / `std::optional` / `if constexpr` z `ini_parser.h`; ostatecznie `ini_parser.h` nie został użyty — wczytanie INI zaimplementowane natywnie w C).

---

## Stan wdrożenia

| Zadanie | Status |
|---|---|
| Flagi logicstock 0→1 w houses.ini | ✅ Zrobione (5 wierszy) |
| cnmod_hook.dll z hookiem kategorii | ✅ Zbudowane, skopiowane do roota (264192 B) |
| goodcategories.ini | ✅ Utworzone |
| Test w grze | ⏸ Czeka na uruchomienie przez użytkownika |

### Co należy zweryfikować w grze
1. Uruchomić przez `modlauncher.exe`
2. `logs/cnmod_hook.log` — powinny pojawić się:
   ```
   [cat] INI: good=66 -> kategoria 5
   [cat] Wczytano 1 wpisów kategorii z CN.PLMOD\types\goodcategories.ini
   [cat] Hook kategorii zainstalowany @ 0x45CBBE
   ```
3. W grze: węgiel powinien pojawić się w zakładce „Zapasy” w HQ i stockach, z ikoną (jeśli zasób `good_stone` działa)
4. Zmienić `66 = X` w `goodcategories.ini` na właściwe ID kategorii "Surowce" i zrestartować

---

## Pliki zmienione w tej sesji
- `CN.PLMOD/types/houses.ini` — 5 wierszy `logicstock 66 X 0` → `1`
- `CN.PLMOD/types/houses.ini.bak_logicstock_flag_20261027` — backup
- `cnmod_hook/src/main.cpp` — dodany hook kategorii (detour + wczytywanie INI + rejestracja)
- `cnmod_hook/build.bat` — dodano `-std=c++17`
- `cnmod_hook.dll` — odbudowane i skopiowane do roota
