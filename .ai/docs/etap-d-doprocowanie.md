# Etap D - stan obecny i plan dopracowania

## Status
Etap D (wsparcie Edytora map) został zainicjowany. Stworzyliśmy **oddzielną runtime nakładkę** `EtapD.dll` + `launcher_editor.exe` dla obu edytorów (`Edytor podstawowy.exe` i `Remik's Editor.exe`).

**Aktualizacja 17.12.2026:** wykonany **audyt read-only** (REA/Ghidra 12.2, pełny eksport pseudokodu
5879 funkcji edytora) — pełna macierz limitów osi „dobra" i „budynki" w edytorze:
[`AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md`](AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md).

## Co już zrobiliśmy
- [x] Rekonesans adresów: 0x41DF9C, 0x41EDF4, 0x40A648
- [x] `etapd/` – projekt bazujący na EtapC (MinHook + log)
- [x] Patches w RAM: 
  - `0x41DF9C: cmp esi, 0x37 → 0x40`
  - `0x41EDF4: cmp esi, 0x37 → 0x40`
  - `0x40A648: cmp eax, 0x38 → 0x40`
- [x] Build i test uruchomienia – oba edytory startują z nakładką, logi: `patches applied: 3/3 ok`

## Co wymaga dopracowania

### Oś „budynki" (priorytet 1 — bez niej nie ma gdzie testować dóbr)
- [ ] **Parser `cn.plmod\types\houses.ini`** — `logictype` (id budynku) ograniczony do `< 55`
      (`0x4567ED: cmp eax,0x37` / `jae`). Dziś **odpadają** budynki 55, 56, 57
      (`test55`, `studnia etapc`, `work charcoal burner`).
      Do zmiany: `0x4567ED` (id), `0x456729` (liczba budynków 55), `0x456C96` + `0x456CE4`
      (pętle), `0x45670F` (pula `0x151BC`), `0x456EC3` (pętla slotów 66),
      `0x456CF2` (ramka `sub esp,0x108` → `0x1FC`).
- [ ] **Inwentarzacja `tribehouseLinkData`** – potwierdzić ile tablic per-plemię ma rozmiar 55,
      gdzie są inicjalizowane, gdzie jest alokacja `tribehouseLinkData` (3 patche zrobione
      podnoszą tylko granice pętli, nie rozmiar tablic).
- [ ] **Test funkcjonalny** – wczytanie `[GfxHouse] 56`, widoczność w drzewku "Budynki",
      ustawienie, zapis `sethouse`, wczytanie w CN.PLMOD.

### Oś „dobra" (priorytet 2–5, 13 miejsc — macierz w audycie)
- [ ] **D-a. Identyfikatory dóbr** — `goodgraphics.ini` (`0x449E4B` `cmp ebx,0x42`,
      tabela ikon `0x108` @ `0x449D8B`), `goodtypes.ini` (`0x47AB55` `cmp eax,0x42`),
      rozwiązywacz nazwa→id (`0x455E78` `cmp esi,0x35A0` → `0x3670` dla dobra 66;
      w grze odpowiednik już załatany patchem `0x0005FAF7`).
- [ ] **D-b. Magazyny budynków** — `logicstock` (`0x456B1D` limit 66 wpisów, `0x456B4D`
      dobro ≤ 66), `logicproduction` (`0x456BF2` dobro ≤ 65), `revmap` 66 dwordów
      (`0x456804`) → mapa bajtowa 127 jak w grze (S1).
- [ ] **D-c. Pojazdy** — `vehicletypes.ini` `logicgood` (`0x45FCC3` `cmp eax,0x37`),
      66 slotów (`0x45FA93`), pętla zapisu `staticobjects.inc` (`0x46AA70` `cmp ebx,0x37`),
      etykiety ładunku (`0x44D2E1` `cmp ebx,0x42`).
- [ ] **D-d. Handel** — zapis `tradeagreement` (`0x430CF0`, `0x430CFC` `cmp …,0x37`):
      oba dobra muszą być ≤ 55. **Priorytet najniższy** — handel da się przetestować
      bez edytora (mapa jest tekstowa, a parser gry `FUN_0041CAAC` nie limituje numeru dobra).
- [ ] **D-e. Plemię/zawody** — `tribetypes.ini` (`FUN_0045FE97`, 10 granic `0x37`/`0x42`
      pod `0x4602A5`–`0x4604DA`): job 56 („smolarz") i dobra 66+ odpadają.

## Rationale
Pełne UI wymaga nie tylko granic pętli, ale też powiększenia tablic stałego rozmiaru.
Obecne 3 patche są wystarczające technicznie (edytor startuje), ale **dotyczą wyłącznie
osy budynków i nie obejmują osi dobra w ogóle**.

**Rekomendacja 17.12.2026:** Etap D **nie jest bramką dla testu handlu** (patrz audyt
§7.1). Kolejność: D-f (budynki 55+) → D-a → D-b → D-e → D-c → D-d. Równolegle: testy
w grze (15.12, S4a, S1, S3-B1) i **S2a w grze** (parser `logicgood 0x415149`, tabela
`.rdata 0x4F6590`, pętle UI `0x4AA4AB`/`0x4AA58B`) — bo to one, nie edytor, blokują handel.
