# Edytor map — Etap D (osobny)

**Cel:** sprawić, by nowe typy (budynki/surowce) były widoczne i wybieralne w `Edytor podstawowy.exe` / `Remik's Editor.exe`. Nie jest wymagane dla grywalności nowych typów w `CN.PLMOD.exe`.

**Aktualizacja 26.12.2026 — D-f (budynki 55..126) WDROŻONY i przetestowany w edytorach:** nakładka `EtapD.dll` (343 wpisy z `.ai/scripts/gen_editor_df.py`) obsługuje budynki 55..126 w obu edytorach; nowe budynki (`Chata smolarza`, `Studnia EtapC`) są na liście, można je wstawiać i zapisywać `sethouse`, a mapa otwiera się ponownie. Wymagane dane poza gitem: przywrócone `Data\Edit` (56 plików), `Data\text\pol\strings\gameobjects\houses.ini` (kopia CN — naprawia crash Remika `0x425F84` przy braku nazw domów) oraz dopisane 3 `[GfxHouse]` w `EdytorByRemik\ejkfhsnkjehbhouses.ini` (backup `.bak_df_20261226_192858`). **Uwaga:** `launcher_editor.exe` i `edytor.bat` są tylko dla edytorów — gra przez `modlauncher.exe` (`EtapD` nigdy nie jest ładowany do gry). Uruchamianie: `edytor.bat` (menu/`podstawowy`/`remik`); od 26.12 `launcher_editor.exe` bez argumentu startuje `Edytor podstawowy.exe` (bezpieczny domyślny), źródła `etapd/` są w repo. Pełny opis, dowody i test mapy w grze do wykonania: [`HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md`](HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md), [`HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md`](HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md), [`etap-d-doprocowanie.md`](etap-d-doprocowanie.md), `LIMIT-DOBR.md` §3c.1. Pozostałe pakiety D-b..D-d/pełne D-e nadal otwarte.

**Aktualizacja 26.12.2026 — D-a + D-b (zamknięte) + D-c (pojazdy 0..126) + D-d (`tradeagreement` 1..126) WDROŻONE:** `EtapD.dll` 343 → 349 → **379 wpisów** (`EtapD.dll` 86 016 B SHA `FE60A065…D96C`, backup `EtapD_D-cd_20261226-210406\`). Zweryfikowane w żywym RAM obu edytorów (`379/379 ok`, `goodtypes` 66..70, `goodgraphics` `slots[66]=92`, `vt 1..4,6` `slots=64`, `rev[66..70]=59..63`, `f67..70=[1,1,1,1]`, `0x430CF0/CFC=83fa7e/83f87e`). W Etapie D zostało tylko pełne **D-e** (`tribetypes.ini`). Szczegóły: [`HANDOFF-2026-12-26-D-b-D-c-D-d-MAGAZYNY-POJAZDY-HANDEL.md`](HANDOFF-2026-12-26-D-b-D-c-D-d-MAGAZYNY-POJAZDY-HANDEL.md), [`HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md`](HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md).

---

## Krótka diagnoza

- Edytor czyta te same pliki: `cn.plmod\budynki12\houses\houses.ini` (`[GfxHouse]`, `EditName`, `EditGroups`), `tribetypes.ini`, stringi PL. 
- `[GfxHouse]` ładowany dynamicznie — rekord ma rozmiar `0x8BC` (2236 B), alokacja `imul eax, liczba_sekcji, 0x8BC` — **brak twardego limitu 55**. Nowe typy trafiają do pamięci.
- **Bariery:** pętle ograniczone do 0x37 (55) i mapowanie **plemię → dozwolone domy** (`tribehouseLinkData` o stałym rozmiarze 55 na plemię).
- Zapis mapy przez `sethouse "<EditName>" ...` w `staticobjects.inc` — używa nazwy, więc mapa (tekstowa) jest **kompatybilna** z grą, gdyż gra mapę czyta przez parser `sethouse` + nazwy.

---

## Stan po audycie 17.12.2026

Pełna macierz limitów edytora (13 miejsc na osi dobra + oś budynków, z adresami VA)
i odpowiedź na pytanie „czy handel da się przetestować bez edytora":
[`AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md`](AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md).
Stan prac i kolejność pakietów: [`etap-d-doprocowanie.md`](etap-d-doprocowanie.md).

**Najważniejsze ustalenia:**
- edytor zapisuje mapę jako **pliki tekstowe** (`.inc`), **nie** jako `.sav` ⇒ zmiana
  stride'u puli stosów w S4a (`0x184 → 0x278`) **nie dotyczy** wyjścia edytora;
- loader `[GfxHouse]` jest **dynamiczny** (bez limitu 55) — potwierdza plan;
- **brakuje** obsługi osi dobra: `goodgraphics.ini` / `goodtypes.ini` / `vehicletypes.ini`
  przyjmują dobra ≤ 65 (a `logicgood` w pojeździe ≤ 55), a `tradeagreement` w edytorze
  wymaga obu dóbr ≤ 55;
- **brakuje** obsługi budynków ≥ 55: parser `cn.plmod\types\houses.ini` odrzuca
  `logictype ≥ 55` (`0x4567ED`) ⇒ edytor nie widzi chaty smolarza (htype 57).

---

## Znane miejsca (z rekonesu)

- `0x41DF9C`: `inc esi; cmp esi,0x37; jle 0x41DF83` — inicjalizacja/listowanie linków plemię–domy
- `0x41EDF4`: `inc esi; cmp esi,0x37; jle 0x41ED99` — druga pętla (per-plemienne filtry)
- `0x40A648`: `cmp eax,0x38; jge ...` — setter limitu

Wszystkie to **iteracje po tablicach stałego rozmiaru** (55 na plemię). Nowy max = np. `0x3F` (63) / `0x40` (64) — po podniesieniu tych stałych trzeba też powiększyć tablice `tribehouseLinkData`.

---

## Zadania

- [ ] Inwentarzacja: potwierdzić ile dokładnie tablic per-plemię używa rozmiaru 55, czy są inicjalizowane przez te pętle, gdzie jest alokacja `tribehouseLinkData`.
- [ ] Podniesienie limitów w pamięci (runtime-nakładka DLL dla edytora, lub statyczny patch `.orig` + copy przy użyciu).
- [ ] Rozszerzenie struktur (tablice houseLinks) pod nowy `MAX_HOUSES`.
- [ ] Testy: edytor ładuje nowe `[GfxHouse]`, pokazuje w drzewie „Budynki”, pozwala ustawić, zapisuje poprawny `sethouse` z `EditName`, mapa wczytuje się bez błędów w grze.
- [ ] Dokumentacja: uruchamianie edytora z nakładką (oddzielny `cnmod_editor_runtime.dll` / launcher). 

---

## Wskazówki

- Nie ruszać switch-case (`cmp eax, 5/7/8/...`), tylko **granice iteracji/pętli** (jak w Etapie C).
- Zapis po nazwie = bezpieczny — nie trzeba modyfikować formatu `staticobjects.inc`.
- Można **odroczyć** ten etap i testować nowe typy wyłącznie przez ręczną edycję `.inc` aż do momentu, gdy edytor stanie się potrzebny.