# PLAN — S2 (dobra 67..126 w handlu i transporcie): rozpoznanie i projekcja (19.12.2026)

Dokument planistyczny (read-only). Stan: **rozpoznanie zakończone, decyzja projektowa
oczekuje na użytkownika**. Kontekst: S2a (panel zakładek 56..66) + S2a-b (free-barter
+ handel krajowy AI) WDROŻONE i przetestowane (19.12). Decyzja użytkownika 19.12:
„Pełne S2 (67..126)".

---

## 1. Rozpoznanie — fakty z dowodami

### 1.1 Pula `vehicletype` NIE jest zapisywana (save-safe dla typu)

- 23 referencje `DAT_00511310` w całym decompilatorze: parser `FUN_00414DE0`
  (alokuje `operator_new(0xd04)` = **7 × `0x1DC`**, init `0xFF` revmap), niszczyciel
  `FUN_00415302`, resolver nazw `FUN_0040AFD1`, gettery `FUN_004374F0` (`instance+0x1E8`
  × `0x1DC`), `FUN_00436A75/6CCC/6D47/6DC9/7311/76CF`, `FUN_0043B35F`, `FUN_0045D437`.
- Lista zapisywanych puli (wołające `FUN_00430DD0` + loadery `FUN_00430D1B`):
  budynki `0x510BD0`, jednostki `0x510BD8`, **pojazdy-instancje `0x510BE0`**,
  `0x510BE8`, `0x510BF0`, `0x511720`, `0x51172C`, stosy `0x512750` + 4 puli
  dynamicznych. **Brak `0x511310`** (typy pojazdów), `0x5113A0` (typy budynków),
  `0x511420` (typy dóbr), `0x511180` (zawody), `0x511200` (plemiona) — tabele typów
  są ładowane z INI/CIF przy starcie.
- **Wniosek:** zmiana layoutu/stride rekordu TYPU jest save-safe; instancje pojazdów
  trzymają tylko indeks typu (`instance+0x1E8`).

### 1.2 Mapa rekordu `vehicletype` (`0x1DC`, po S2a)

| offset | pole | dowód |
|---|---|---|
| `+0x24` | pojemność ładunku (jednostek) | `FUN_0044B7B5/B865`: `[vt+0x24] - suma` |
| `+0x28` | **licznik slotów** (liczba wpisów `logicgood`) | `FUN_0044B67B/B772/B83D`: pętle `0..[vt+0x28]-1` |
| `+0x2C..+0x63` | flagi `logicgood` dobr 1..55 | parser + pętle UI (S2a) |
| `+0x64..+0x6E` | flagi dobr 56..66 (**S2a**, wolny obszar przed `+0x70`) | skan `scan_vt_record_gap.py` + test w grze |
| `+0x70..+0x77` | `stockvector` (INI `stsv`) — **do potwierdzenia** (12 trafień skanu B, głównie fałszywe ze stosów; mapa pól parsetra niedokończona) | histogram + parser `FUN_00414DE0` |
| `+0x78..+0xF6` | **revmap bajtowa 127** (S2a; czytelnik cave `movsx` `0x4F26A0`) | S2a |
| **`+0xF7..+0x17F`** | **Martwa strefa 137 B** (dawny revmap DWORD-owy 66 wpisów; po S2a nieczytana) | skan B: jedyne trafienia = fałszywe (stosy `[ebp-0xNN]`, imm `0xFF`, tablice panelu `0x4AA3D8` `[ebx+eax*4+0x11C]` — to NIE rekord vt) |
| `+0x180` | `passengerslots` | `FUN_0044B9FD/BAA6/BB55` |
| `+0x184..+0x1B8` | `lgps` (logicpassenger, 55 B) | `FUN_0044BB55/BD11/C6C6` |
| `+0x1BC` | `logiccommander` | parser (`lgcmd` → `puVar5[0x6F]`) |
| `+0x1CC` | `logicdragginganimaltribe` (`ldat`) | parser |
| `+0x1D0` | `logictransformvehicleType` (`lvtv`) | parser |
| `+0x1D4..+0x1D8` | `dbgcolor` (12 B) / `dbgrad` | parser |

**Kluczowe:** martwa strefa `+0xF7..+0x17F` (137 B) mieści **flagi dla dobr 67..126
(60 B)** bez zmiany stride'u `0x1DC` — wzorzec S1/S2a (mapa bajtowa + czytelnicy
przez cave/patche adresowe).

### 1.3 Rekord INSTANCJI pojazdu (`0x54C`, ZAPISYWANY) — obszar ładunku

| offset | struktura | dowód |
|---|---|---|
| `+0x1E8` | indeks typu vt | `FUN_004374F0` |
| `+0x338..+0x37A` | **tablica bajtów ilości na slot (66 B)** | `FUN_0044B634` (odczyt po slocie z revmap), `FUN_0044B67B` (suma `0..[vt+0x28]`), `FUN_0044B6A3` (zapis) |
| `+0x37A..+0x3BC` | **tablica #2 na slot (66 B)** | `FUN_0044B772` (suma), `FUN_0044B7B5` (zapis; limit `[vt+0x24]`) |
| `+0x3BC..+0x3FE` | **tablica #3 na slot (66 B)** | `FUN_0044B83D` (suma), `FUN_0044B865` (zapis; limit `[vt+0x24]`) |
| `+0x400..+0x4FC` | **manifest 21 wpisów × 12 B** (zajęty/good/ilość) | `FUN_0044B8E8/B910/B96E` (sub-obiekt od `+0x338`: zajęty @`+0xC8`, good @`+0xCC`, ilość @`+0xD0`, stride `0xC`, limit `0x15`=21) |

Obszar ładunku `+0x338..+0x4FC` (420 B) jest **gęsto upakowany** (3 tablice +
manifest); po `+0x4FC` zostaje 80 B do końca rekordu `0x54C` (pole `+0x4FC` w innych
kontekstach należy do jednostki; dla instancji pojazdów nie odnotowano odczytu).
**Wniosek: nie ma miejsca na rozszerzenie tablic in-place do 120 slotów.**

### 1.4 Strony gotowe na 67..126 (bez zmian)

- **Dom (magazyn/producent):** `house_type.revmap` = mapa bajtowa 127 (S1), sloty
  budynku pochodzą z `logicstock` (limit 66 wpisów na typ, guard `0x42` przywrócony —
  wystarcza, bo dobra 67+ wejdą na wolne sloty < 66), tablice ilości budynku
  (`+0x118/+0x220/+0x328/+0x430`) są **slotowe**, nie dobre-numerowe (warstwa 6).
- **Panel zakładek:** tabela `.rdata 0x4F6590` ma po S2a **32 wolne sloty**; dobra bez
  slotu w tabeli wpadają do wiersza „extra" (pętla `0x4AA4AD`, już 1..66 → trzeba
  1..126). Pętla „załadowane" `0x4AA58D` (1..66 → 1..126).
- **Free-barter (S2a-b):** init listy + refresh → 1..66 (patche `0x4CB6B5`/`0x4CC0DE`
  z `0x42` na `0x7E` dla 67+); tablice give/receive `+0x78/+0x180` — **uwaga: dla
  127 dobr tablica give wyszłaby poza `+0x180`** (127×4=0x1FC → kolizja z receive)
  — osobny podproblem UI (§5 punkt 2).
- **Nazwy:** `goods.ini` ma `stringn 0..67` („Dobra 67" = id 134/135); dla 68+ brak —
  strażnik `GetGoodString` (EtapC 15.12) zwraca „?" (bez crasha, kosmetyka). Testy
  67+ wymagają dopisania nazw (dane).
- **Handel krajowy/umowy:** pętle `0x46733F` (0..66) / `0x467617` (0..66 po S2a-b) /
  walidacja `0x46E52E` (1..66) → dla 67+ wymagają `0x7E`; umowy mapowe przyjmują
  dowolne numery dóbr (audyt 17.12) ✔.

## 2. Problem rdzeniowy

Dobra 67..126 = **60 nowych dobr**. Jeśli każde dostanie **własny slot** w pojeździe
(60..119), to:
- `revmap` vt (bajt 127) ✔ mieści sloty 0..126,
- **tablice kontenera (3 × 66 B) i licznik `[vt+0x28]` NIE mieszczą slotów 66..119**
  (rekord instancji `0x54C` jest zapisywany; obszar ładunku gęsty; `+0x4FC..+0x54C`
  = 80 B nie wystarcza na rozszerzenie trzech tablic),
- manifest 21 wpisów i tak ogranicza jednoczesne różne dobra w pojeździe do 21.

Trzy wyjścia architektoniczne (§3) + jeden dodatkowy wariant kompromisowy.

## 3. Opcje projektowe

### Opcja A — „side pool" (bez zmian rekordu instancji)
Sloty 60..119 w revmap vt; ilości dla slotów ≥ 66 (lub ≥ 60) w **nowej puli
runtime** (heap, indeks = instancja × 127 B), czytana/pisana przez spatchowane
funkcje kontenera (`B634/B67B/B6A3/B7B5/B772/B83D/B865` + hook). Zapis do pliku:
**nowy, additive blok save** (stare zapisy ignorują blok, nowe mają defaults=0 →
zgodność wsteczna).
- Plusy: zero migracji istniejących zapisów; zero zmian stride; mniejszy rynek patchy.
- Minusy: dwa źródła prawdy dla ilości; nowy blok w formacie zapisu; więcej patchy
  w funkcjach kontenera (~30-40).

### Opcja B — powiększenie rekordu instancji + migracja (wzorzec S4a)
Stride instancji `0x54C → ~0x640` (3 tablice po 127 B + manifest + margines),
tablice rozszerzone w nowym obszarze, **hook migracji loadera puli pojazdów**
(dokładnie jak `FUN_0042688A` dla stosów — sprawdzony wzorzec 14.12: prefiks-copy
+ wyzerowanie ogona + `this+0x08 = nowy stride`; deskryptor zapisu przechowuje
stride w pliku → stare zapisy wczytywane starym stride'em).
- Plusy: jedna struktura, ładunek dobr 67+ zapisuje się naturalnie, czyste rozwiązanie.
- Minusy: migracja zapisów (ryzyko — ale wzorzec S4a z testem symulacyjnym jest),
  najwięcej patchów (~50-70: miejsca stride, alokacje, save/load, funkcje kontenera, UI).

### Opcja C — sloty współdzielone (najtańsza, z ograniczeniem funkcjonalnym)
Dobra 67..126 NIE dostają własnych slotów: hook/parser mapuje je na **6 slotów
współdzielonych 60..65** (wolne bajty w istniejących tablicach 66 B), licznik
`[vt+0x28]` podnoszony do 66 (patch parsetra lub 6 sentinelowych wpisów `logicgood`
— do zbadania). Flagi 67..126 w martwej strefie `+0xF7..` (60 B).
- Ograniczenie: pojazd wiezie **jednocześnie maksymalnie 6 typów nowych dobr**, a
  każdy slot współdzielony trzyma **jedno** dobro na raz (przełączenie dobra w slocie
  wymaga pustego slotu). Dla typowych kursów handlowych (jednostkowy surowiec na
  kurs) wystarczy; dla „60 różnych surowców naraz w jednym wozku" — nie.
- Plusy: ~12-18 patchów, zero zmian instancji, zero migracji, zero nowego formatu.
- Minusy: ograniczenie funkcjonalne; ryzyko kolizji logiki przy dwóch dobrach na
  slocie.

### Opcja D — zwolnienie miejsca przez manifest (ryzykowna)
Manifest 21×12 B (`+0x400..+0x4FC`) — niezbadane, czy UI/zapis zależą od niego poza
`B8E8/B910/B96E`. Zrezygnowanie z niego zwalnia 252 B na tablice.
- Wariant badawczy; **NA RAZĘ ODRADZANY** (nieznane skutki uboczne).

## 4. Etapy (proponowana kolejność — do decyzji użytkownika)

| etap | zakres | przybliżenie |
|---|---|---|
| S2-0 | decyzja: opcja A/B/C + polityka dobra testowego (67 „Dobra 67" jest; 68+ wymagają nazw; czy testowe wycofać po teście — lekcja 14.12) | — |
| S2-1 | warstwa vt: flagi 67..126 w strefie `+0xF7..` (parser + czytelnicy: hook `0x44B9BD`, pętle panelu `0x4AA4AD/0x4AA58D` → 1..126, tabela 32 sloty opcjonalnie), licznik slotów | ~10-15 patchów |
| S2-2 | kontener: zależnie od opcji (A: side pool; B: stride+migracja; C: sloty współdzielone + licznik 66) | A: ~20-25, B: ~40-55, C: ~3-5 |
| S2-3 | UI/handel: free-barter listy/refresh → 1..126 (+ układ tablic give/receive dla 127 — osobny podproblem), pętle krajowe `0x46733F/0x467617/0x46E52E` → 126, umowy ✔ | ~8-12 patchów |
| S2-4 | dane testowe: nazwy (`goods.ini` id 136+), `goodtypes.ini` type 68..70 (tymczasowe), `logicstock/logicproduction`, `vehicletypes.ini logicgood 68..70`, mapa-fixture; test w grze; **wycofanie danych testowych** (wzorzec 14.12) albo decyzja „to rzeczywiste surowce" | dane + test |

Każdy etap: generator `gen_phase2_s2_x.py --verify`, test układu, build z grą
zamkniętą, backup DLL, kryteria testu w handoffie, commit PL.

## 5. Ryzyka i otwarte pytania

1. **`+0x70..+0x77` (stockvector)** — mapowanie pola z parsetra niedokończone
   (12 trafień skanu B, głównie fałszywe); przed S2-1 dokończyć mapę parsetra
   `FUN_00414DE0` (reszta gałęzi INI: `stsl/stsv/pslt/lgps/pasv/lsvt/lsiz/name`).
2. **Free-barter tablice give/receive dla 127 dobr** — `+0x78+127*4 = +0x254`
   kolizjuje z receive `+0x180`; trzeba przesunąć receive (wzorzec S2a-b: scroll
   jest już na `+0x2B4`) lub ograniczyć free-barter do 66 (decyzja).
3. **Manifest 21 wpisów** — limit różnych dobr w pojeździe; czy UI go zakłada
   (lista ładunku) — do zbadania przed opcją B.
4. **Sloty 60..65 a `stockvector`/pasma** — czy 6 wolnych bajtów w tablicach nie
   zakłóca jakiegoś UI (paski ładunku?) — test w grze.
5. **Dane 68+**: brak nazw/ikon → „?" w UI (strażnik chroni przed crashem);
   `goodgraphics.cif` `logicgood` dla 68+ (ikony — jak dla 67: brak = wiersz bez
   ikony, znane zachowanie z 12.12).
6. **Stare zapisy**: opcja B wymaga migracji puli pojazdów (wzorzec S4a + test
   symulacyjny `test_save_migration.py`); opcje A/C — stare zapisy bez zmian.

## 6. Narzędzia (to rozpoznanie)

- `.ai/tmp/s2/scan_s2_gaps.py` (+ `exe.disasm.txt` 34 MB, `scan_report.txt`) —
  skany dysplajsmentów: instancja `+0x338..+0x4FF`, vt `+0x20..+0x1DC`;
  atrybucja funkcji z 4836 decompilacji; uwaga: heurystyka „używa instancji/vt"
  łapie też stosy `[ebp-0xNN]` i imm — raport wymaga ręcznej filtracji (zrobiona
  dla kluczowych pól wyżej).
- Poprzednie: `scan_vt_record_gap.py`, `scan_vt_revmap_sites.py` (S2a),
  `analyze_trade_limits.py` (15.12).
