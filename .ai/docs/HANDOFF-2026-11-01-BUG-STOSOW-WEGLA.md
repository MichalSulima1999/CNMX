# HANDOFF-2026-11-01-BUG-STOSOW-WEGLA — opis błędu dla następnej sesji

## Objaw

Wokół istniejących budynków oraz przy stawianiu planu budowy pojawiają się stosy węgla (po 5 sztuk). Dotyczy też nowych budynków zainicjalizowanych na nowej mapie.

## Diagnostyka (zrobione)

1. **Wersja z rejestrem INI (commit 4e58e0d)** — bug występuje.
2. **Wersja sprzed rejestru INI (commit e6903a3)** — bug **również występuje** (po wybraniu `git checkout e6903a3 -- cnmod_hook/src/main.cpp` i rebuild DLL).
3. **Wyłączenie pliku `CN.PLMOD\types\cnmx_goods.ini`** (przemianowanie na `.disabled`) — bug **nie znika**.
4. Wszystkie hooki modyfikujące stan gry (`action_loop`, `carry_lookup`, `carry_render`, `good_icon`) są **zakomentowane** w `install_hooks()` — nie modyfikują stanu.
5. Dla samej wartości `good=66` wszystkie aktywne hooki działają identycznie jak przed commit `4e58e0d`.

**Wniosek:** bug **nie jest spowodowany** moimi zmianami z rejestrem dóbr (commit `4e58e0d`). Występuje już na starszym komicie, więc leży gdzie indziej (dane gry lub patchy EtapC).

## Podejrzane źródła (do sprawdzenia)

### 1. `CN.PLMOD\types\landscape_good_map.ini` — `88 = 66`
Ten plik mapuje `landscapetype 88` (sterta węgla) na `good 66`. Jeśli gra używa tej tabeli nie tylko do tooltipów, ale też do **tworzenia obiektów krajobrazu** przy inicjalizacji budynku/pola budowy, to każdy nowy budynek mógłby dostawać stertę węgla obok siebie.

**Akcja:** sprawdź czy plik zawiera tylko `88 = 66`, czy nie ma dodatkowych wpisów. Jeśli gra używa tej tabeli do tworzenia obiektów, tymczasowo zakomentuj wpis `88 = 66` i przetestuj.

### 2. Patchy EtapC w `etapa_gen\patches_ext.h` — `0x42 → 0x43`
Wszystkie patche bound-checków (`cmp eax,0x42` → `cmp eax,0x43`) rozszerzają akceptowalny zakres dóbr na 67 (0..66). Przed tym patchem good 66 był odrzucany w wielu miejscach; po patchem jest akceptowany. Może to powodować, że gra zaczyna traktować węgiel jako poprawny towar w miejscach, gdzie wcześniej był ignorowany — np. przy tworzeniu stert na mapie.

**Akcja:** przejrzyj wszystkie 47 patchów `0x42→0x43` w `patches_ext.h` i zidentyfikuj te, które dotyczą inicjalizacji krajobrazu/stert wokół budynków. Sprawdź czy któryś z nich dotyczy tworzenia obiektów przy planie budowy.

### 3. `CN.PLMOD\budynki12\houses\houses.ini` — `logicstock` dla good 66
Jeśli budynki mają wpisy `logicstock 66 ...` (dostęp do węgla w stocku), gra może tworzyć sterty węgla przy inicjalizacji budynku.

**Akcja:** wyszukaj `logicstock 66` w `houses.ini` i sprawdź czy dotyczą one budynków, przy których pojawiają się sterty. Tymczasowo zakomentuj i przetestuj.

### 4. `Data\logic\goodtypes.ini` — definicja dobra 66
Dobro 66 (węgiel) ma `landscapetype 88` i pewne flagi. Jeśli flaga `isProducedOnMapFlag = 1`, gra może tworzyć sterty węgla na mapie automatycznie.

**Akcja:** sprawdź blok `[goodtype] type 66` w `goodtypes.ini` — zwłaszcza `isProducedOnMapFlag` i `landscapeToStore`.

## Bieżący stan repo

- Branch: `main`, commit `4e58e0d` (rejestr INI włączony, DLL zbudowana i działa).
- Plik `CN.PLMOD\types\cnmx_goods.ini` istnieje i jest wczytywany przez DLL.
- DLL `cnmod_hook.dll` zbudowana z commita `4e58e0d` i skopiowana do roota gry.
- Temp skrypty usunięte (`_chk.py`, `_fix_lgm.py`, `_hole.py`, `_ids.py`, `_rng.py`, `_sites.py`, `_sites.txt`, `_sites.err`, `_srch.py`).

## Kolejne kroki (nowa sesja)

1. Uruchom grę na aktualnej DLL (commit `4e58e0d`) i potwierdź że bug nadal występuje (bazeline).
2. Sprawdź `houses.ini` pod kątem `logicstock 66` — tymczasowo zakomentuj i przetestuj.
3. Sprawdź `landscape_good_map.ini` — czy tylko `88 = 66`. Tymczasowo zakomentuj i przetestuj.
4. Sprawdź `goodtypes.ini` type 66 — czy `isProducedOnMapFlag = 1`.
5. Przejrzyj patche `0x42→0x43` w `patches_ext.h` — zidentyfikuj te dotyczące tworzenia obiektów krajobrazu.

## Ważne

- Nie usuwaj commitów `4e58e0d` ani `e6903a3` — są potrzebne do porównania.
- Jeśli bug zniknie po wyłączeniu któregoś z powyższych plików danych, to przyczyna została znaleziona — trzeba będzie poprawić dane, nie kod DLL.
- Jeśli bug utrzymuje się po wyłączeniu wszystkich podejrzanych plików danych, problem leży w patchach EtapC lub w samym exe — wtedy trzeba będzie przejrzeć `etapa_gen\patches_ext.h` w poszukiwaniu patchów tworzenia stert.
