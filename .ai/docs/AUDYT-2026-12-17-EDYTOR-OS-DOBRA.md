# AUDYT 2026-12-17 — Edytor map: oś „dobra", format zapisu i droga do handlu

**Pytanie, na które odpowiadamy:** czy „dostosowany exe edytora map" jest bramką dla
przetestowania handlu nowymi dobrami (56..66, potem 67..126), i ile realnie kosztuje
dokończenie Etapu D.

**Wynik w jednym zdaniu:** **edytor NIE jest bramką dla testu handlu** — mapa to plik
tekstowy, a parser gry (`0x41CB6C` → `FUN_0041CAAC`) przyjmuje w `tradeagreement`
dowolne numery dóbr, bez żadnej granicy. Bramką jest **S2a w grze** (tabela kandydatów
`.rdata 0x4F6590` + pętle UI `0x4AA4AB`/`0x4AA58B` + parser `logicgood 0x415149`).
Edytor ma **13 zidentyfikowanych granic** na osi dobra (macierz w §4) — to realny koszt
Etapu D, ale nie bloker testów.

---

## 1. Metoda i identyfikatory

| co | wartość |
|---|---|
| edytor | `G:\Games\CnMod 1.2\Edytor podstawowy.exe` |
| SHA-256 edytora | `75afce6cd5610662ca716083e681bd6e3cc912d265af3bb1b37ee6d9a9e4c9f5` |
| ImageBase / rozmiar `.text` | `0x400000` / `0xDD7F4` (41888 instrukcji, sekcje `.text` `.rdata` `.data` `.rsrc`) |
| gra | `G:\Games\CnMod 1.2\CN.PLMOD.exe` |
| SHA-256 gry | `86dd6d1602a8c91563ce72550302b4e2e400477e398144d74451514ce5664ef6` |
| silnik analityczny | REA → **Ghidra 12.2**, `decompile_all` (layout `address`) |
| eksport pseudokodu | `C:\Users\Michael1099\AppData\Local\Temp\opencode\editor_pseudo_all\functions` (5879 plików `.c`, 0 błędów, 396 funkcji zewnętrznych) i `...\game_pseudo_all\functions` (4836 plików, 0 błędów) |
| pomocnicze skrypty (w repo) | `.ai/tmp/s4a/scan_editor_limits.py`, `scan_editor_pseudo.py`, `editor_limits_asm.py`, `dump_pseudo.py`, `disasm_range.py`, `find_strings.py`, `dump_strings_region.py`, `find_ptr_table.py` |

Granice podano jako **VA** (ImageBase `0x400000`); RVA = VA − `0x400000`.
Semantyka każdej granicy potwierdzona pseudokodem (Ghidra) **i** disasemblerem (capstone).

---

## 2. Format zapisu w edytorze — **pliki tekstowe, nie `.sav`**

Edytor zapisuje mapę jako zestaw plików `.inc` (dowody z pseudokodu):

| plik / katalog | string w edytorze | pseudokod |
|---|---|---|
| `misc.inc` | `s__s_misc_inc_004f2fd4` | `FUN_00430A89` linia 128 |
| `player.inc` | `s__s_player_inc_004f2f1c` | `FUN_00430A89` linia 178 |
| `mission.inc` | `s__s_mission_inc_004f2d58` | `FUN_00430A89` linia 609 |
| `ai.inc` | `s__s_ai_inc_004f2d4c` | `FUN_00430A89` linia 618 |
| `staticobjects.inc` | `s__s_staticobjects_inc_004f25b8` | `FUN_00430A89` linia 1006 |
| `text/s/briefings` | `s_text__s_briefings_004f2fe0` | `FUN_00430A89` linia 122 |
| katalog docelowy | `s_usermaps_004f2ffc`, `PTR_s_tempedit_exportmap_004f24b4` | `FUN_00430A89` linie 99, 117 |

**Edytor nie zapisuje i nie czyta zapisów binarnych.** Pełny skan eksportowanego
pseudokodu (5879 funkcji) pod kątem `.sav` / `agdx` / `ahax` / `savegame` / `user_00`
→ **0 trafień**. To ograniczone wyszukiwanie w całym zdekompilowanym zbiorze, nie
„dowód nieobecności", ale edytor nie ma ścieżki kodu dla zapisów binarnych.

**Konsekwencja (obalenie ryzyka):** zmiana stride'u puli stosów w S4a
(`0x184 → 0x278`, 13.12) **nie dotyczy wyjścia edytora** — mapa z edytora to tekst
i wchodzi do gry przez parser mapy, a nie przez loader zapisów. Migracja zapisów
`0x42688A` (`cnmod_hook`) pozostaje nietknięta i niepotrzebna dla map edytorskich.
Ryzyko „mapa z edytora nieczytelna po S4a" jest **obalone**.

---

## 3. Jak edytor zapisuje dobra — przez **nazwy**, nie przez numery

Edytor używa tabeli słów kluczowych mapy (`.rdata 0x4E4310`, baza `PTR_s_sethuman_004e4310`),
np. `sethuman`, `setvehicle`, `sethouse`, `setanimal`, `setguide`, `addgoods`,
`attachtohouse`, `attachtovehicle`, `setproducedgood`, `moveintovehicle`.

Zapis dóbr budynku (`FUN_0046A87B`, sekcja `// Houses`):

```c
FUN_00455e43(*local_8);                     // id dobra -> nazwa (goodtypes)
uVar7 = FUN_004218e8(&PTR_s_sethuman_004e4310, 0x61676f64);   // "addgoods"
FUN_0042064f(param_1, (byte *)s__s___s___d_004f709c, uVar7);  // "%s \"%s\" %d"
```

czyli `addgoods "<nazwa>" <ilość>`. **Nazwy, nie numery** → wyjście edytora jest
zgodne z grą tak długo, jak długo edytor potrafi rozwiązać nazwę (patrz §4, E4).

---

## 4. Macierz granic osi „dobra" w edytorze (13 miejsc)

Wszystkie granice potwierdzone pseudokodem + disasemblerem.

| # | VA (RVA) | Funkcja / plik | Granica | Co blokuje | Uwagi |
|---|---|---|---|---|---|
| **E1** | `0x449D8B` (`0x49D8B`) | `FUN_00449D5B` — parser `data\engine2d\inis\goods\goodgraphics.ini` | `mov esi, 0x108` | tablica ikon dóbr = **66 dwordów** (goods 0..65) | tak jak w grze (`0x8A193`: `0x10C → 0x1FC`) |
| **E2** | `0x449E4B` (`0x49E4B`) | j.w. | `cmp ebx, 0x42` | `logicgood` w `goodgraphics.ini` przyjmuje **good ≤ 65** | brak dobra 66 (węgiel) i 67 |
| **E3** | `0x47AB55` (`0x7AB55`) | `FUN_0047AA94` — parser `data\logic\goodtypes.ini` | `cmp eax, 0x42` | id dobra **≤ 65** | tabela 0x35A0 = 66 rekordów × 0xD0 |
| **E4** | `0x455E78` (`0x55E78`) | `FUN_00455E54` — rozwiązywacz **nazwa → id dobra** | `cmp esi, 0x35A0` | pętla po **66 rekordach** ⇒ nazwa dobra 66/67 **nierozwiązywalna** | w grze odpowiednik `FUN_0040B006` jest **załatany** patchem `0x0005FAF7` (`0x35A0 → 0x3670`, 67 rekordów) — **w edytorze brak tego patchu** |
| **E5** | `0x45FA93` (`0x5FA93`) | `FUN_0045F95A` — parser `data\logic\vehicletypes.ini` | `push 0x42` | 66 slotów `logicgood` w rekordzie pojazdu (stride `0x1DC`) | pula typów: `mov esi, 0xD04` @ `0x45F98B` |
| **E6** | `0x45FCC3` (`0x5FCC3`) | j.w. | `cmp eax, 0x37` / `jg` | `logicgood` w `vehicletypes.ini` przyjmuje **goody 1..55** | identycznie jak parser w grze (`0x415149`) |
| **E7** | `0x46AA70` (`0x6AA70`) | `FUN_0046A87B` — zapis `staticobjects.inc` | `cmp ebx, 0x37` / `jbe` | pętla po dóbrach **pojazdu**: goods **0..55** | dobra 56..66 w pojeździe **nie trafiają do mapy** |
| **E8** | `0x430CF0`, `0x430CFC` (`0x30CF0`, `0x30CFC`) | `FUN_00430A89` — zapis `misc.inc` / `tradeagreement` | `cmp edx, 0x37` / `cmp eax, 0x37` / `jle` | oba dobra w umowie handlowej muszą być **1..55** | **to jest najważniejsza granica dla handlu** |
| **E9** | `0x44D2E1` (`0x4D2E1`) | `FUN_0044D148` — rysowanie etykiet ładunku pojazdu | `cmp ebx, 0x42` | lista ładunku: goods **0..65** | |
| **E10** | `0x456804` (`0x56804`) | `FUN_00456 6DE` — parser `cn.plmod\types\houses.ini` | `push 0x42` | `revmap` budynku = **66 dwordów** @ `+0x37C` | w grze S1 zamieniło to na mapę bajtową 127 |
| **E11** | `0x456B1D` (`0x56B1D`) | j.w. | `cmp [esi+0x60], 0x42` | maks. **66 wpisów `logicstock`** w budynku | |
| **E12** | `0x456B4D` (`0x56B4D`) | j.w. | `cmp edi, 0x42` / `jg` | dobro w `logicstock` **≤ 66** (dobra 67+ odpadają) | |
| **E13** | `0x456BF2` (`0x56BF2`) | j.w. | `cmp eax, 0x42` / `jge` | dobro w `logicproduction` **≤ 65** (dobra 66+ odpadają) | |

Dodatkowo, na osi dobr, w parserze `cn.plmod\tribetypes12\tribetypes.ini`
(`FUN_0045FE97`, klucze `jobEnablesGood`, `jobDefaultGood`, `allowgood`, `forbidgood`,
`toBuildHouseNeedGood`, `toBuildVehicleNeedGood`, `toProduceGoodNeedHouse`):
granice `0x37` (job/typ budynku) i `0x42` (dobro) — adresy `0x4602A5`/`0x4602AE`,
`0x4602EF`, `0x460310`, `0x460331`, `0x460352`, `0x460375`/`0x46038B`,
`0x460427`/`0x460430`, `0x46047D`/`0x460486`, `0x4604D1`/`0x4604DA`.
Znaczenie: **job 56 („smolarz") i dobra 66+ nie wchodzą do tabeli tribetypes w edytorze**;
`jobDefaultGood 56 66` zostanie zignorowane (job ≥ 56, good ≥ 66).

### 4.1. Podsumowanie wg zakresu

| zakres dobr | co trzeba w edytorze | liczba miejsc |
|---|---|---|
| **dobra 56..66** | E1–E3 (granice id), E4 (limit pętli 0x35A0→0x3670), E5/E7/E8 (pojazdy + handel), E9, E12/E13 + tribetypes | **~13** |
| **dobra 67..126** | jak wyżej **plus** powiększenie tablic: `revmap` budynku 66→127 (E10), `logicstock` 66→127 (E11), `logicgood` pojazdu 66→127 (E5), ikony 66→127 (E1), `goodtypes` 66→127 (E3/E4) + pętla `0x37`/inne | **~20–25 + powiększenia struktur** |

---

## 5. Oś „budynki" w edytorze (kontekst, nie oś dobra)

| VA (RVA) | Znaczenie | Stan |
|---|---|---|
| `0x41DF9C` (`0x1DF9C`) | `cmp esi, 0x37` / `jle` — pętla linków dom–plemię (55 na plemię) | **już w EtapD** (`NEW_HOUSE_ED = 0x40`) |
| `0x41EDF4` (`0x1EDF4`) | `cmp esi, 0x37` / `jle` — druga pętla per-plemienna | **już w EtapD** |
| `0x40A648` (`0x0A648`) | `cmp eax, 0x38` / `jge` — setter limitu | **już w EtapD** |
| `0x4567ED` (`0x567ED`) | **parser `cn.plmod\types\houses.ini`: `logictype` (id budynku) < 55** | **NOWE — nie pokryte przez EtapD** |
| `0x456729` (`0x56729`) | `mov [ebp-4], 0x37` — liczba inicjalizowanych budynków (55); pula `mov esi, 0x151BC` @ `0x45670F` | **NOWE** |
| `0x456C96`, `0x456CE4` | pętle po 55 budynkach | **NOWE** |
| `0x456CF2` (`0x56CF2`) | `sub esp, 0x108` — ramka 66 dwordów w konstruktorze budynku (jak w grze: `0x108 → 0x1FC` w S4a) | **NOWE** |
| `0x456EC3` (`0x56EC3`) | `cmp ebx, 0x42` — pętla po 66 slotach | **NOWE** |
| `0x44543D` | loader `[GfxHouse]` z `cn.plmod\budynki12\houses\houses.ini` — **w pełni dynamiczny** (`count × 0x8BC`), bez limitu 55 | OK — potwierdza plan Etapu D |
| `0x40CADF` | walidacja w oknie stawiania budynku: dopuszczone id `eax`, 0x41 (65), 2,3,4,5,6,7,0xE | do rozstrzygnięcia (to nie jest oś dobra) |

**Konsekwencja dla naszych danych:** `CN.PLMOD\types\houses.ini` zawiera `logictype`
**55, 56, 57** (`test55`, `studnia etapc`, `work charcoal burner`), a parser edytora
odrzuca każde `logictype ≥ 55` (`0x4567ED`). **Edytor nie załaduje chaty smolarza
(htype 57) ani studni (56)** — to niezależny blokada równoległa do osi dobra.

---

## 6. Kontrakt po stronie gry — co gra akceptuje z mapy

Przeczytane z pseudokodu `CN.PLMOD.exe` (wyeksportowany lokalnie):

### 6.1. `addgoods` — dobro rozwiązywane **po nazwie**, bez granicy

`FUN_0041D290` (parser `[StaticObjects]`, 0x41D290–0x41E35F):

```c
else if (uVar14 == 0x61676f64) {          // "addgoods"
  if (local_14 == 4) {                    // kontekst budynku
    iVar13 = FUN_0042548a(param_1);      // czy argument w cudzysłowie?
    if (iVar13 == 2) {
      pbVar7 = (byte *)FUN_00425315((int)param_1);   // nazwa dobra
      iVar13 = FUN_0040b006(this, pbVar7);           // nazwa -> id dobra
    } else { iVar13 = FUN_00425378(param_1); }
    iVar9 = FUN_00425378(param_1);        // ilość
    FUN_00431b3d(pvVar11, iVar13, iVar9, cVar6);
  } else if (local_14 == 2) {             // kontekst pojazdu
    ...
    FUN_0044b7b5(local_8, iVar13, iVar9, -1);
  }
}
```

`FUN_0040B006` iteruje tabelę `goodtypes` (`DAT_00511420`, stride `0xD0`, limit
`0x35A0`) — **w grze limit podniesiony patchem `0x0005FAF7` do `0x3670` (67 rekordów)**,
więc nazwa dobra **66** (węgiel) rozwiązuje się poprawnie; dobra 67+ jeszcze nie.

### 6.2. `tradeagreement` — **w ogóle bez granicy na numer dobra**

`FUN_0041CB6C` (parser `[misc_tradeagreement]`):

```c
iVar6 = FUN_0042b75d(&PTR_s_tradeagreement_004f3898, ...);
if (iVar6 == 0x706e616d) {                       // "tradeagreement"
  iVar6 = FUN_00425378(param_1);  // 5 liczb
  ... FUN_0041caac(this, iVar6, uVar2, uVar3, uVar4, uVar5);
}
```

`FUN_0041CAAC` (0x41CAAC) zapisuje te liczby **surowo**, bez porównań z numerem dobra:

```c
puVar1[2] = param_2;  puVar1[3] = param_3;
puVar1[4] = param_4;  puVar1[5] = param_5;
```

**Jedyna granica w tym kodzie to łączna liczba umów w mapie, nie numer dobra:**

```c
iVar2 = *(int *)((int)this + 0x34);
if (iVar2 == 0x3c) { return; }          // maks. 60 umów (0x3c)
```

> **Korekta (2026-12-19, zweryfikowane w `0x41caac.c`, `0x4cb396.c`, `0x46d53a.c` i mapach `Dreamway`/`cn_0`):**
> Format linii to **`tradeagreement <houseID> <good1> <qty1> <good2> <qty2>`** — 5 liczb:
> - `<houseID>` — **ID budynku/magazynu** dopasowane do `*(int*)(bld+0x7cc)` (ostatni argument `sethouse`), **nie** plemię;
> - `puVar1[2]` (`+0x40`) = `good1`, `puVar1[3]` (`+0x44`) = `qty1`, `puVar1[4]` (`+0x48`) = `good2`, `puVar1[5]` (`+0x4c`) = `qty2`;
> - `FUN_0041CAAC` akceptuje **wyłącznie budynki AI** (odrzuca, gdy właściciel `bld+0xc >= 0x14` lub typ gracza `player[+4] == 1` = human);
> - przykład `Dreamway`: `sethouse 3 "viking stock" 1 1 120 192 1002` + `tradeagreement 1002 #GOOD_TYPE_STONE 4 #GOOD_TYPE_MUD 1`;
> - przykład `cn_0`: `sethouse 11 "viking stock" 1 1 335 418 769` + `tradeagreement 769 #GOOD_TYPE_MEAD 1 #GOOD_TYPE_ARMOR_LEATHER 4`.
>
> Edytor dodatkowo wymaga, by obie ilości były z przedziału `1..10` (`0 < x < 0xb`) i by oba dobra były `1..55` (E8) — ale to **ograniczenia edytora**, nie gry.
>
> **Dodatkowe fakty z decomp (2026-12-19):**
> - Ładowanie map (`FUN_00410b58` @ `0x41086a.c`): `CN.PLMAPS\` jest skanowany jako **podkatalogi z `map.ini`**, a `UserMaps\` tylko jako **spakowane pliki `.c2m`**.
> - `addgoods` na domu (`FUN_00431b53`) i na pojeździe (`FUN_0044b7b5`) przyjmuje surowe numery dóbr (unikamy duplikatów nazw w `goodtypes.ini`, np. `"coal"` = 59 i 66).
> - `setproducedgood` ma granicę `0..0x41` (`0..65`) — `66` zamienia na `0`.
> - Panel umów `FUN_004CB396` (gałąź umów z partnerem zagranicznym) i transport zagraniczny `FUN_0046D53A` (`FUN_0046E52E` spatchowana `0x42->0x43` @ `0x0006E59C`) **nie mają pętli `0x37`**; gałąź free-barter `FUN_004CB396` (`1..0x37`, kolidujące tablice `+0x78/+0x180/+0x288`) i AI domestic `FUN_0046733F`/`FUN_00467617` (`0..0x37`) są **poza zakresem S2a**.
> - Handlarz to jednostka `sethuman <player> "<tribe>" "trader" <x> <y> 0 0` (job 25; `FUN_00449F2F` przydziela slot `unit+0xB44` przez `FUN_0041C5C3`), z wózkiem `setvehicle` + `attachtovehicle`. Wybór partnera w `FUN_0041C8FF` wymaga neutralnej dyplomacji (`1`), typu budynku `{1,7,8,9}` i istniejącej umowy (`FUN_0041CB32 != -1`).

**Wniosek:** mapa z ręcznie dopisaną linią `tradeagreement <plemię> 56 66 5 5`
**wczytuje się do gry bez błędu** — parser nie odrzuci numerów dobra.
Nie ma tu analogu edytorskiej granicy E8.

**Uwaga precyzyjna (zero strzelania):** „parser przyjmuje" ≠ „barter się wykonuje".
Wykonanie wymaga, by dobro było **handlowe** (`logicgood` w `vehicletypes.ini` → S2a)
i by znalazło slot ładunku (→ S2/S2a). Dlatego sam test handlu **nie** obchodzi
edytora, ale **nie** obchodzi też S2a.

### 6.3. Co faktycznie blokuje handel (niezależnie od edytora)

| bariera | adres w grze | fakt |
|---|---|---|
| tabela kandydatów handlowych | `.rdata 0x4F6590` (7 grup × 14) | dobra **1..55**; 43 wolne sloty |
| parser `logicgood` | `0x415149` (`cmp eax,0x37; jg`) | w `vehicletypes.ini` da się oznaczyć jako handlowe **tylko dobra 1..55** |
| pętle UI handlu | `0x4AA4AB` (`cmp edi,0x37`), `0x4AA58B` (`cmp esi,0x37`) | lista kandydatów i lista „załadowanych" kończą się na **55** |

To są **trzy bariery w grze** = zakres **S2a** (dobra 56..66). Edytor jest czwartym,
niezależnym blokaderem (E8), ale **nie jest pierwszy w kolejności**.

---

## 7. Wnioski i rekomendacja

### 7.1. Odpowiedź na pytanie „czy handel da się przetestować bez edytora"

**Tak.** Droga najkrótsza:

1. w `vehicletypes.ini` oznaczyć dobro 56..66 jako `logicgood` dla typu pojazdu
   handlowego — **wymaga S2a w grze** (parser `0x415149`),
2. w mapie (tekst) dopisać `tradeagreement ...` z dobami 56..66 — **działa już teraz**
   (§6.2), nie trzeba edytora,
3. w mapie dać handlowcowi zapas dobra 56..66 przez `addgoods "<nazwa>" <ilość>` —
   **działa dla dobra 66** (nazwa przez `goodtypes`, patch `0x0005FAF7`), dla 67+
   dopiero po podniesieniu `0x35A0 → 0x3740` w grze.

Czyli **generator fixture (skrypt piszący `.inc` do mapy) + S2a w grze** wystarczą do
pełnego testu handlu. Edytor jest potrzebny dopiero jako **wygoda GUI**.

### 7.2. Co Etap D realnie kosztuje

Dla **dóbr 56..66** (pierwsza iteracja, zgodnie z decyzją użytkownika):

| pakiet | miejsca | charakter |
|---|---|---|
| **D-a. Identyfikatory dóbr** | E1, E2, E3, E4 | granice `0x42 → 0x7F` + powiększenie tablic ikon (0x108→0x1FC) i `goodtypes` (0x35A0→0x3F00?) + limit pętli nazwa→id (0x35A0→…) |
| **D-b. Magazyny budynków** | E10, E11, E12, E13 + `0x456CF2` (ramka 0x108) | przepisanie na mapy bajtowe 127 (jak S1 w grze) albo podniesienie granic |
| **D-c. Pojazdy** | E5, E6, E7, E9 | `logicgood` 1..55 → 1..126, pętla zapisu 0..55 → 0..126, opóźniona mapa bajtowa 127 |
| **D-d. Handel** | E8 | dwa `cmp …,0x37` → `0x7F` (lub `0x43` dla 56..66) |
| **D-e. Plemię/zawody** | `tribetypes.ini` (10 granic `0x37`/`0x42`) | job 56 + dobra 66+ |
| **D-f. Budynki 55..126** | `0x4567ED`, `0x456729`, `0x456C96`, `0x456CE4`, `0x456EC3` + `tribehouseLinkData` (55/plemię) | **niezależna oś**, potrzebna dla htype 57 (smolarnia) |

**Rekomendacja kolejności wewnątrz Etapu D:** D-f (budynki 55+) → D-a → D-b → D-e →
D-c → D-d. Uzasadnienie: bez D-f edytor nie widzi chaty smolarza (htype 57), więc
nawet poprawnie załadowane dobra 66 nie mają gdzie leżeć; D-d (handel) jest najdroższy
i najmniej potrzebny, bo handel da się przetestować bez edytora.

### 7.3. Ryzyka i kryteria obalenia

| # | twierdzenie | kryterium obalenia |
|---|---|---|
| R1 | edytor nie zapisuje `.sav` | znalezienie w pseudokodzie edytora ścieżki zapisu binarnego (`agdx`/`ahax`/`user_00`) |
| R2 | `tradeagreement` w grze nie ma granicy dobra | pojawienie się porównania z `0x37`/`0x38`/`0x42`/`0x43` w `FUN_0041CAAC` lub w konsumentach struktury umów |
| R2b | parser gry akceptuje numer dobra ≥ 56 w `tradeagreement` | mapa testowa z `tradeagreement <plemię> 56 66 5 5` wczytana bez błędu (walidacja logu/map) |
| R3 | edytor nie potrafi zapisać handlu dla dobra ≥ 56 | zmiana `0x430CF0`/`0x430CFC` na `0x7F` i obserwacja `tradeagreement` z dobem 56 w wyeksportowanym `misc.inc` |
| R4 | edytor nie ładuje budynków ≥ 55 | `logictype 57` w `CN.PLMOD\types\houses.ini` załadowane i widoczne po podniesieniu `0x4567ED` |
| R5 | dobra 56..66 nie przechodzą przez warstwę gry | test w grze: `selgood`/`logicstock`/`vehicletypes` dla dobra 56 → potwierdzone logiem |

---

## 8. Narzędzia (w repo, read-only)

| skrypt | co robi |
|---|---|
| `.ai/tmp/s4a/scan_editor_limits.py` | sweep `.text` edytora pod kątem `cmp` z granicami + stringi kluczowe |
| `.ai/tmp/s4a/scan_editor_pseudo.py` | korelacja „identyfikator dobra + granica" w wyeksportowanym pseudokodzie |
| `.ai/tmp/s4a/editor_limits_asm.py` | asortyment granic w wybranych funkcjach (VA + kontekst) |
| `.ai/tmp/s4a/dump_pseudo.py` | wypis fragmentu pseudokodu z pliku `.c` (`PSEUDO_ROOT` = katalog eksportu) |
| `.ai/tmp/s4a/disasm_range.py` | disasemblacja dowolnego zakresu VA w PE (capstone) |
| `.ai/tmp/s4a/find_strings.py`, `dump_strings_region.py`, `find_ptr_table.py` | stringi i tabele wskaźników w PE |

**Do przeniesienia do `.ai/scripts/`** (trwałe, nie tylko `.ai/tmp/`): `scan_editor_pseudo.py`
i `editor_limits_asm.py` — pozwalają odtworzyć macierz po zmianie plików gry.

---

## 9. Powiązane

- [`HANDOFF-2026-12-17-AUDYT-EDYTORA-OS-DOBRA.md`](HANDOFF-2026-12-17-AUDYT-EDYTORA-OS-DOBRA.md)
- [`etap-d-doprocowanie.md`](etap-d-doprocowanie.md) — stan Etapu D
- [`edytor-etap-d.md`](edytor-etap-d.md) — plan Etapu D
- [`LIMIT-DOBR.md`](LIMIT-DOBR.md) §3b — bariery handlu w grze
- [`HANDOFF-2026-12-15-CRASH-SMOLARZ.md`](HANDOFF-2026-12-15-CRASH-SMOLARZ.md) §10 — audyt handlu
