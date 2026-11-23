# PLAN — Konfiguracja kategorii dóbr przez INI (CNMX)

## Cel
Umożliwić modderowi przypisanie dowolnego dobra do kategorii HQ (0–6)
bez modyfikacji kodu, przez plik `CN.PLMOD/types/goodcategories.ini`.
Po wdrożeniu usunąć statyczny hook `hook_catbuild` (duplikat logiki).

## Stan wyjściowy
- `cnmod_hook/src/hooks/hook_category.{cpp,h}` już istnieje i ładuje INI,
  nadpisuje `FUN_0045CBBE`. Ale `main.cpp` nadal ma `hook_categorize` (statyczne
  `good==66 -> 2`) i `hook_catbuild` (statyczne dodanie 66 do slotów).
- `hook_catbuild` dodaje węgiel do listy goods kategorii 2 w panelu HQ.
- Problem: `FUN_0045CBBE` nie jest wywoływany w ścieżce UI, więc
  `hook_categorize` nic nie robi; kategoria węgla pozostaje "Materiały budowlane".

## Kroki

1. **Zweryfikować ścieżkę UI** — ustalić, gdzie budowana jest lista goods
   kategorii (FUN_004A82BB i ewent. FUN_004E1B04). Sprawdzić, czy wywołuje
   FUN_0045CBBE. Jeśli nie, rozszerzyć `hook_catbuild` o dynamiczne czytanie INI
   (zamiast statycznego 66).

2. **Zunifikować logikę w hook_category.cpp**:
   - Ładowanie INI już jest — zostawić.
   - Dodać funkcję `GetCategoryForGood(good)` zwracającą kategorię z mapy
     lub -1 (brak wpisu).
   - `hook_catbuild` (jeśli zostanie) ma iterować mapę i dodawać dobra do
     odpowiednich slotów kategorii, nie tylko 66.

3. **Usunąć duplikat statyczny**:
   - Usunąć `hook_categorize` z `main.cpp` (zastąpiony przez `HookedGoodCategory`).
   - Usunąć `hook_catbuild` (lub zostawić wersję dynamiczną zależną od INI).
   - Zarejestrować `InstallHookGoodCategory()` w `install_hooks()` zamiast
     `install_one("categorize...", VA_CATEGORIZE, ...)`.

4. **Tab 5 (magazyn)** — odrębne zadanie: włączyć tab 5 w HQ. Wymaga
   analizy dispatchera panelu. Na razie poza zakresem tego planu (osobny handoff).

5. **Dane**:
   - Utworzyć `CN.PLMOD/types/goodcategories.ini` z sekcją `[goodcategories]`
     i wpisem `66 = 2` (Surowce), jeśli nie istnieje.
   - Znormalizować plik (cp1250, CRLF, bez BOM).

6. **Build i test**:
   - `cnmod_hook\build.bat`, sprawdzić rozmiar DLL i logi.
   - Uruchomić grę, sprawdzić `logs/cnmod_hook.log`: wczytanie INI i kategorie.
   - Zweryfikować, że węgiel trafia do "Surowce" (tab 4).

7. **Dokumentacja**:
   - HANDOFF-<data>-konfiguracja-kategorii-ini.md + wpis w INDEX.md.
   - Commit po polsku.

## Ryzyka
- `FUN_0045CBBE` może nie być wywoływany w UI → hook sam w sobie nie wystarczy;
  konieczne pozostawienie dynamicznego `hook_catbuild`.
- Sloty kategorii mają limit 14; przy wielu modach może zabraknąć miejsca
  → log ostrzegawczy.

## Kryteria akceptacji
- Modder może dodać `67 = 3` w INI i zobaczyć dobro 67 w kategorii 3 bez
  rekompilacji.
- Brak statycznego `good==66` w kodzie.
- Build przechodzi, gra nie crashuje.
