# HANDOFF 2026-12-17 — Audyt edytora map: oś „dobra", format zapisu, droga do handlu

**Sesja:** audyt **read-only** (bez zmian w kodzie, DLL-ach i danych). Wykonany na wyraźne
zielone światło użytkownika („Audyt edytora (read-only) — rekomendowane", zakres handlu
„Najpierw 56..66, potem rozszerzyć").

**Wynik:** edytor **nie jest bramką dla testu handlu**. Mapa to plik tekstowy, a parser gry
akceptuje w `tradeagreement` dowolne numery dóbr. Bramką jest **S2a w grze**. Edytor ma
13 zidentyfikowanych granic osi dobra — to realny koszt Etapu D, ale nie warunek testów.

---

## 1. Co zostało zrobione

| krok | narzędzie | wynik |
|---|---|---|
| Rekonesans lokalny | `.ai/tmp/s4a/scan_editor_limits.py` (capstone + pefile) | w `.text` edytora **4** trafienia `cmp` z granicami, wszystkie na osi budynków (`0x41DF9C`, `0x41EDF4`, `0x40A648`, `0x40CADF`) — **os dobra nie ma granic w formie `cmp`** (są ukryte w parserach) |
| Analiza REA/Ghidra 12.2 | `open_binary` → `decompile_all` | **5879** plików pseudokodu edytora (0 błędów, 396 funkcji zewnętrznych) + **4836** plików pseudokodu gry (`CN.PLMOD.exe`) |
| Macierz granic | `.ai/tmp/s4a/scan_editor_pseudo.py` + `editor_limits_asm.py` | 13 granic osi dobra + oś budynków, wszystkie z adresami VA i kontekstem |
| Kontrakt gry | pseudokód `CN.PLMOD.exe` | `tradeagreement` **bez granicy**; `addgoods` rozwiązuje dobro **po nazwie** |
| Dokumentacja | `AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md`, `etap-d-doprocowanie.md`, `edytor-etap-d.md`, `LIMIT-DOBR.md` §3c | macierz + plan + wnioski |

**Nic nie zmieniono w grze.** `patches_ext.h` = **903 wpisów** (bez zmian), `EtapC.dll` i
`cnmod_hook.dll` nietknięte, dane gry nietknięte, `Data/` i `CN.PLMOD/` nietknięte.
Niezmienione pozostały też nienastawione pliki użytkownika
`cnmod_hook/src/hooks/hook_category.cpp` i `.h` (nie dodane do commita).

---

## 2. Najważniejsze ustalenia

### 2.1. Format zapisu → **tekst**, więc S4a nie grozi edytorowi

Edytor zapisuje mapę jako pliki `.inc` (`misc`, `player`, `mission`, `ai`, `staticobjects`)
do `temp\edit\exportmap` i `usermaps`. **Nie zapisuje i nie czyta zapisów binarnych** —
pełny skan 5879 zdekompilowanych funkcji edytora pod kątem `agdx`/`ahax`/`.sav`/`user_00`
→ 0 trafień. Zmiana stride'u puli stosów (`0x184 → 0x278`, S4a) dotyczy wyłącznie zapisów
binarnych ⇒ **mapa z edytora wchodzi do gry bez migracji** (migracja `0x42688A` nietknięta).

### 2.2. Macierz osi dobra w edytorze (13 miejsc — skrót)

| obszar | granica | VA |
|---|---|---|
| `goodgraphics.ini` | good ≤ 65; tabela ikon 66 dwordów | `0x449E4B`, `0x449D8B` |
| `goodtypes.ini` | good ≤ 65 | `0x47AB55` |
| rozwiązywacz nazwa→id | pętla po 66 rekordach (`0x35A0`) ⇒ **nazwa dobra 66 nierozwiązywalna** | `0x455E78` |
| `vehicletypes.ini` `logicgood` | goody 1..55 | `0x45FCC3` |
| zapis `staticobjects.inc` (pojazd) | goods 0..55 | `0x46AA70` |
| zapis `tradeagreement` | oba dobra 1..55 | `0x430CF0`, `0x430CFC` |
| etykiety ładunku pojazdu | goods 0..65 | `0x44D2E1` |
| `houses.ini` `logicstock` | dobro ≤ 66; 66 wpisów; `revmap` 66 dwordów | `0x456B4D`, `0x456B1D`, `0x456804` |
| `houses.ini` `logicproduction` | dobro ≤ 65 | `0x456BF2` |
| `tribetypes.ini` (10 granic `0x37`/`0x42`) | job < 56, good < 66 | `0x4602A5`–`0x4604DA` |

W edytorze **brakuje** odpowiednika patcha gry `0x0005FAF7` (`0x35A0 → 0x3670`), który
w grze włącza dobro 66 w tabeli `goodtypes`.

### 2.3. Oś budynków — **nowa blokada, niepokryta przez EtapD**

Parser `cn.plmod\types\houses.ini` odrzuca `logictype ≥ 55` (`0x4567ED: cmp eax,0x37` / `jae`).
W `CN.PLMOD\types\houses.ini` są `logictype` **55, 56, 57** (`test55`, `studnia etapc`,
`work charcoal burner`) ⇒ **edytor nie ładuje chaty smolarza (htype 57)**.

### 2.4. Kontrakt gry (to, co znosi obawę o edytor)

| fakt | dowód |
|---|---|
| `tradeagreement` w mapie — **bez granicy numeru dobra** | `FUN_0041CB6C` → `FUN_0041CAAC` (5 liczb zapisanych surowo; jedyna granica w kodzie to **maks. 60 umów na plemię** (`0x3c`), nie numer dobra) |
| `addgoods "<nazwa>" <ilość>` — dobro po **nazwie** | `FUN_0041D290` (0x61676f64) → `FUN_0040B006` (limit `0x35A0`, w grze **załatany** patchem `0x0005FAF7` → 67 rekordów) |
| loader `[GfxHouse]` — **dynamiczny**, bez limitu 55 | `FUN_0044543D` (`0x44543D`): `count × 0x8BC` |

---

## 3. Decyzje i rekomendacja

1. **Test handlu da się zrobić bez edytora.** Potrzebne: (a) **S2a w grze** (parser
   `logicgood 0x415149`, tabela `.rdata 0x4F6590`, pętle UI `0x4AA4AB`/`0x4AA58B`),
   (b) mapa testowa z `tradeagreement` — **może być zapisana skryptem** (plik tekstowy),
   (c) `addgoods "<nazwa>" <ilość>` — działa dla dobra 66, dla 67+ dopiero po
   podniesieniu `0x35A0 → 0x3740` w grze.
2. **Kolejność prac (bez zmian w planie):** testy w grze (15.12, S4a, S1, S3-B1) →
   **S2a** → Etap D (D-f → D-a → D-b → D-e → D-c → D-d) → ewentualnie generator fixture.
3. **Etap D nie jest pilny.** Ale audyt dał mu **konkretny plan**: 13 miejsc + 6 na osi
   budynków, z adresami i typem zmiany (granica vs powiększenie tablicy).

## 4. Kryteria obalenia (do weryfikacji przy implementacji)

| # | twierdzenie | obalenie |
|---|---|---|
| R1 | edytor nie zapisuje `.sav` | znalezienie ścieżki zapisu binarnego w pseudokodzie edytora |
| R2 | `tradeagreement` w grze bez granicy dobra | porównanie z `0x37`/`0x38`/`0x42` w `FUN_0041CAAC` lub konsumentach umów |
| R2b | parser gry akceptuje numer dobra ≥ 56 | mapa testowa `tradeagreement <plemię> 56 66 5 5` wczytana bez błędu |
| R3 | edytor nie zapisze handlu dla dobra ≥ 56 | po `0x430CF0`/`0x430CFC → 0x7F` w `misc.inc` pojawia się `tradeagreement` z dobem 56 |
| R4 | edytor nie ładuje budynków ≥ 55 | `logictype 57` jest widoczne po podniesieniu `0x4567ED` |
| R5 | dobra 56..66 nie przechodzą przez warstwę gry | test w grze: `selgood`/`logicstock`/`vehicletypes` dla dobra 56 |

## 5. Otwarte / do zrobzenia

- [ ] **Testy w grze** (nadal): 15.12 (strażnik `GetGoodString` + nazwa dobra 67),
      S4a (8 kryteriów), S1, S3-B1 — szczegóły w handoffach 15.12 / 13.12 / 24.11.
- [ ] **S2a** (handel 56..66) — nie rozpoczęty; zakres i miejsca w `LIMIT-DOBR.md` §3b.
- [ ] **Etap D** — plan pakietów w `etap-d-doprocowanie.md`; do zgody użytkownika.
- [ ] **Generator fixture** (mapa testowa pisana skryptem) — alternatywa dla edytora;
      format potwierdzony: `tradeagreement %d %d %d %d %d` (plemię, dobro1, dobro2,
      ilość1, ilość2); w edytorze obie ilości muszą być `1..10` (`0 < x < 0xb`),
      a oba dobra `1..55` (E8) — w mapie pisanej ręcznie te ograniczenia edytora
      nie obowiązują (parser gry ich nie sprawdza).
- [ ] Do rozstrzygnięcia: `0x40CADF` (walidacja okna stawiania budynku — dopuszczone id
      `eax`, 65, 2–7, 14) — nie jest granicą dobra.
- [ ] Do rozstrzygnięcia: **nazwa dobra 67** („Dobra 67" vs „Smoła"/„Smoły") — decyzja
      użytkownika (obecnie w `goods.ini` jest „Dobra 67" jako placeholder).

## 6. Narzędzia dodane

| plik | opis |
|---|---|
| `.ai/scripts/scan_editor_pseudo.py` | korelacja „identyfikator dobra + granica" w wyeksportowanym pseudokodzie (katalog z `decompile_all` jako argument) |
| `.ai/scripts/editor_limits_asm.py` | asortyment granic w wybranych funkcjach edytora (capstone) |
| `.ai/tmp/s4a/*.py` | skrypty robocze sesji (sweep, dump pseudokodu, disasm zakresu, stringi, tabele wskaźników) |

Eksport pseudokodu (REA) leży poza repo:
`C:\Users\Michael1099\AppData\Local\Temp\opencode\editor_pseudo_all\functions`
i `...\game_pseudo_all\functions`.

## 7. Stan repo

`git status` przed commitem: zmodyfikowane dokumenty + 2 nowe skrypty + 2 nowe dokumenty;
nienastawione (użytkownika, nietknięte, nie w commicie):
`cnmod_hook/src/hooks/hook_category.cpp`, `cnmod_hook/src/hooks/hook_category.h`.

**Commity po polsku, bez pushu** (brak remote).
