# Phase 2 — plan zrewidowany (po inwentarzu P1, 24.11.2026)

Dokument zastępuje w zakresie technicznym starszy `PHASE2-LIMIT-EXPANSION-PLAN.md`
(z 11.11.2026). Stary plan **pomijał dwie rzeczy** i podawał jeden błędny adres — dowody
niżej. Stan granic i warstwy limitu: `LIMIT-DOBR.md`.

**Status (26.11.2026): etapy S1, S1b i P-B WDROŻONE** — S1: 13 patchów `house_type` 0..126; **S1b**: 4 wpisy naprawiające crash `0x431D20` (hardkodowane odczyty `revmap[16]`/`[17]` dla dóbr specjalnych 18..22 → bajty przez stuby `0x4F21F0`/`0x4F21F8`); P-B: 7 strażników `0x43`→`0x7F` w akcesorach budynku + pętla planisty `0x45FC5A` 1..66 → 1..126 (`0x35A0`→`0x6720`). Tabela `patches_ext.h` ma **790** wpisów (P-B modyfikuje istniejące, S1b dokłada 4). `EtapC.dll` 106 496 B (SHA256 `559FF935…355E`), `cnmod_hook.dll` 279 040 B (SHA256 `E31DC982…395A`). Szczegóły: `PLAN-2026-11-26-PLANISTA-BUDYNEK.md`, `HANDOFF-2026-11-26-S1B-NAPRAWA-CRASHU.md`.
`EtapC.dll` przebudowany. Zmiana layoutu (stride, rozmiar rekordu) **nie została wykonana ani
nigdy wcześniej nie była próbowana**: w `etapa_gen/` nie ma ani jednego wpisu dotykającego
`0xC58`, `0x624` czy `0x1DC` (sprawdzone skryptem `phase2_stride_forms.py`); warianty
`patches_rec_grow*.h` i `patches_ext_stride_*.h` dotyczą rekordu plemienia i elementu
aktora. S1 poszedł inną drogą: **mapa bajtowa w miejscu** + code cave, bez zmiany stride'u.
S2 (`vehicletype`) okazał się 3× droższy niż zakładano — patrz `LIMIT-DOBR.md` §3b.

---

## 1. Co ustalił inwentarz (P1)

Narzędzia: `phase2_inventory.py`, `phase2_maps.py`, `phase2_imm_scan.py`,
`phase2_stride_forms.py`. Wszystkie liczby = trafienia w `.text` **po** nałożeniu 773
patchy EtapC, więc opisują kod, który faktycznie działa w grze.

### 1.1. Rekordy, które trzeba powiększyć

| rekord | rozmiar | gdzie | odwołań do rozmiaru | uwaga |
|---|---|---|---|---|
| jednostka (`unit`) | `0xC58` | pula `[0x510BD8]`, alokacja `0x40B302` (`push 0xC58`) | **449** (438 `imul`, 8 `add`, 3 `push`) | jednorodne — nadaje się do automatycznej podmiany immediate |
| `house_type` | `0x624` | tablica `[0x5113A0]`, 127 rekordów, alokacja `0x30BDC` (`0x41534E`) | **57** (45 `imul`, 6 `add`, 4 `mov`, 2 `cmp`) | `mov`/`cmp` wymagają triage |
| `vehicletype` | `0x1DC` | tablica `[0x511310]`, max 7 + 1 | **73**, ale 41 to `mov` (prawdopodobnie fałszywe trafienia — `0x1DC` bywa zwykłą wartością) | wymaga triage przed użyciem |

Stała `0x30BDC` = 127 × `0x624` (rozmiar alokacji tablicy `house_type`) występuje
w **6** miejscach (5 × `cmp` = kontrole pojemności, 1 × `mov`).

### 1.2. Pola indeksowane dobrem (displacementy)

| offset | trafień | z rejestrem indeksu | rola |
|---|---|---|---|
| `unit +0x21C` | 50 | 19 | stan per-dobro (wartości `0`, `0xB`, `0xE` — kody stanu, nie ilości) |
| `unit +0x328` | 6 | 4 | liczniki produkcji |
| `unit +0x430` | 3 | 2 | liczniki zużycia |
| `unit +0x538` | 5 | — | pole za tablicami (przesuwa się razem z nimi) |
| `house +0x37C` revmap | 19 | **4** (1 zapis + 3 odczyty) | `revmap[good] = slot` |
| `house +0x4D8` prodmap | **1** | 1 (**tylko zapis**) | `prodmap[good] = indeks produkcji` |
| `house +0x484` | 4 | 0 | licznik `logicproduction` |
| `house +0x60` / `+0x64` / `+0x118` | 118 / 110 / 51 | — | lista zapasów budynku |

Skan immediate'ów (`phase2_imm_scan.py`) potwierdza, że **nikt nie adresuje tych tablic
przez `add reg, 0xNNN`** (jedyne trafienie to fałszywe `sub esp, 0x37C`). Czyli
wyliczenie po displacementach jest zupełne.

### 1.3. Wypełnianie tablic ( `push N` + `rep stosd` )

W całym `.text` są **dokładnie dwa** wypełniacze 66 dwordów wartością `-1`:

| adres | tablica | cel |
|---|---|---|
| `0x414F24` | `vehicletype +0x78` | revmap pojazdu |
| `0x41544F` | `house_type +0x37C` | revmap budynku |

`prodmap` (`+0x4D8`) **nie ma wypełniacza i nie ma ani jednego odczytu** — jest tablicą
tylko do zapisu (martwą). To ważne: jej rozszerzanie jest zbędne.

---

## 2. Trzy korekty do starego planu

1. **`prodmap` (`house_type +0x4D8`) w ogóle nie istnieje w starym planie.** Przy
   `logicproduction 66` zapis `prodmap[66]` trafia w `+0x5E0` (bajt flagi + 3 bajty).
   To żywy, choć nieszkodliwy dziś błąd (nikt tego nie czyta). Rozszerzanie revmap bez
   tego faktu dałoby ponowne zderzenie gdzie indziej.
2. **Odwołań do `revmap` jest znacznie mniej, niż sugerował plan.** Plan wymieniał
   10 funkcji; faktycznie są **3 odczyty** (`0x431F4A` w bramce `FUN_00431F37`,
   `0x41CA21`, `0x41CA65`) i **1 zapis** (`0x4157B1` w parserze) plus pętla zerowania.
   Dzięki temu warianty „wąskie" (bajtowa mapa, tabela boczna) są realne, a nie
   teoretyczne.
3. **Lista zapasów budynku ma 66 slotów, nie 15.** Wpisy 12 B od `+0x64` zajmują
   `+0x64 … +0x37B` (66 × 12 = `0x318`, dokładnie do `revmap`), tablica ilości
   `+0x118` (66 × 4), frakcje `+0x220`. Parser (`0x41575C`) dopuszcza **67** wpisów
   (`cmp [esi+0x60], 0x43`) — wpis nr 67 nadpisałby `revmap[0..2]`. To kolejny powód,
   by nie ruszać granicy `0x43` w tym miejscu bez namysłu.

Uwaga z 23.11 pozostaje aktualna: AI tragarza to `0x467939` (`cmp [ebp-8], 0x37`),
nie `0x467617`.

---

## 3. Nowa technika: mapy `good → indeks` mogą być bajtowe

`revmap[good]` przechowuje **indeks slotu** (0…66), a `prodmap[good]` **indeks wpisu
produkcji** (0…19). Oba mieszczą się w bajcie, a sentinel „brak” to `-1`.

To pozwala zamienić tablicę dwordów na tablicę bajtów **bez zmiany layoutu rekordu**:

| operacja | dziś | po zmianie | długość |
|---|---|---|---|
| zapis `revmap[good]` | `89 84 BE 7C 03 00 00` (`mov [esi+edi*4+0x37C], eax`) | `88 84 3E 7C 03 00 00` (`mov [esi+edi+0x37C], al`) | 7 = 7 |
| zerowanie | `push 0x42` + `rep stosd` | `push 0x7F` + `rep stosb` | 2 = 2, 1 = 1 |
| zapis `prodmap[good]` | `mov [esi+eax*4+0x4D8], ecx` | `mov [esi+eax+0x4D8], cl` | 7 = 7 |
| odczyt `revmap[...]` | `8B 84 91 7C 03 00 00` (`mov eax,[ecx+edx*4+0x37C]`) | **nie da się w miejscu** — brak skali 4 dla operandu 8-bit; `movsx` = 8 B (o 1 za dużo) | 7 ≠ 8 |

Wniosek: **zapisy i zerowanie są za darmo**, odczyty wymagają albo code cave
(5-bajtowy `call` do stuba w naszej DLL), albo pozostawienia tablicy jako dwordowej.

Konsekwencja dla `prodmap`: **zero odczytów** ⇒ zmiana na bajt jest w pełni bezpieczna
i od razu usuwa kolizję z `+0x5E0`. To najtańszy sensowny pierwszy patch całej fazy.

---

## 4. Warianty rozszerzenia `revmap` (decyzja do podjęcia)

| wariant | co robimy | patchy | zalety | wady |
|---|---|---|---|---|
| **A. ogon rekordu** | revmap 127 dwordów przeniesione na koniec rekordu (`+0x624`), stride `0x624 → 0x820`, alokacja `0x30BDC → 0x408E0` | ~68 (57 stride + 6 alokacja + 5 revmap) | brak nowych mechanizmów; ten sam wzorzec co przy rekordzie plemienia; wszystkie patche tej samej długości | zmiana rozmiaru rekordu (dla `house_type` bezpieczna — to dane statyczne z INI, nie stan gry) |
| **B. mapa bajtowa** | revmap 127 bajtów w miejscu (`+0x37C…+0x3FA`), odczyty przez stub `movsx` | 6 + infrastruktura code cave | zero zmian layoutu i stride; zero ryzyka dla save/load | potrzebny mechanizm code cave w EtapC (dziś nie istnieje) |
| **C. tabela boczna** | revmap w pamięci DLL, adresowana `htype` | 6 + wyliczanie indeksu htype | jak B | wyliczanie indeksu z pointera rekordu (dzielenie przez `0x624`) = nowa logika w asemblerze |

**Rekomendacja (wdrożona 24.11 w etapie S1): wariant B dla `house_type` — mapa bajtowa
w miejscu + stub `movsx` w code cave `.text`.** Wariant A (przeniesienie do ogona rekordu)
okazałby się droższy: `house_type` ma 57 odwołań do stride'u `0x624` **plus wielokrotności**
(`0x1890` = 4×, `0x2AFC`/`0x3120`/`0x3744` = 7×/8×/9×, `0x30BDC` = 127× alokacja) — zmiana
stride'u ciągnie za sobą ~74 podmiany. Wariant B **nie rusza layoutu i stride'u**, więc
nie dotyka zapisów gry. Dla `vehicletype` wariant B **nie wystarczy** (trzy tablice
per-dobro, rekord pełny) — patrz `LIMIT-DOBR.md` §3b.

---

## 5. Rekord jednostki = jedyne miejsce z realnym ryzykiem save/load

`unit` ma 449 odwołań do rozmiaru i przenosi **stan gry** (inwentarze, kody stanu
per-dobro w `+0x21C`). Powiększenie `0xC58 → 0xF34` (+3 × `0xF4` na `stan[]`, `prod[]`,
`consume[]`) zmienia układ zapisywanych danych.

Do rozstrzygnięcia **przed** tym etapem:
- czy zapis gry serializuje rekordy surowo (wtedy stare save'y przestają działać),
- czy jest osobny format per-pole (wtedy trzeba przejść po kodzie zapisu/odczytu).

To wymaga osobnego audytu — **nie zakładam z góry**, tak jak stary plan („Save/load
corruption — Średnie ryzyko" bez dowodu).

---

## 6. Etapy (każdy z kryterium odbioru)

| etap | zakres | kryterium odbioru | ryzyko save |
|---|---|---|---|
| **S1** ✅ 24.11 | `house_type`: `revmap` → mapa **bajtowa** 127 (`+0x37C`), `prodmap` → mapa bajtowa 127 (`+0x4D8`), limit `logicstock` `0x43`→`0x7E`, guard liczby wpisów → `0x42`, 3 odczyty przez code cave | **WDROŻONE**: 13 wpisów, generator `gen_phase2_s1.py` (kontrola bajtów + skan wskaźników), `--verify` = 13/13 punktów kontrolnych, test układu `test_phase2_s1_layout.py` = OK; do domknięcia: test w grze (węgiel 66 jak dotąd, brak `crash.txt`) | **nie** (dane typów z INI) |
| **S1b** ✅ 26.11 | naprawa S1: `FUN_00431F37` czytał `revmap[16]`/`[17]` jako dword (`+0x3BC`/`+0x3C0`) — po S1 to bajty 64..67 mapy → `0xFF31FFFF` jako slot → crash `0x431D20` | **WDROŻONE**: 4 wpisy (`call` + stub `movsx` w `0xF21F0`/`0xF21F8`), `gen_phase2_s1b.py --verify` = 12/12, `test_phase2_s1b_slots.py` = OK; wołający sprawdza `-1` przed `0x431CED`; do domknięcia: start gry bez crashu | **nie** (zero zmian layoutu) |
| **P-B** ✅ 26.11 | akcesory ilości dobra w budynku (`0x43194C`, `0x4319DF`, `0x431A90`, `0x431C80`, `0x431F80`, `0x431FA7`, `0x431FCE`): `cmp good,0x43` → `0x7F`; pętla planisty `0x45FC5A`: `0x35A0` → `0x6720` | **WDROŻONE**: 8 lokacji (10 wpisów — 2 duplikaty), `--verify` = 8/8; do domknięcia: test R (węgiel 66) + test N (dobro 67) | **nie** (zero zmian layoutu i stride) |
| **S2** ⛔ | `vehicletype`: **trzy** tablice per-dobro (`+0x2C` flagi, `+0x78` revmap, `+0x184` flagi) + statyczna tabela dóbr handlowych w `.rdata` (`0x4F6590`, 98 miejsc, dobra 1..55) + pętle `0x37`/`0x62` | pojazd akceptuje `logicgood 67`; panel ładunku nie krzaczy | **nie** |
| **S3** 🟡 25.11 (audyt) | `unit`: **tylko** `stan[]` (`+0x21C`, 67 dwordów; `prod[]`/`consume[]` to **pola budynku**, nie `unit` — patrz §6) | jednostka przyjmuje dobro 67 do `stan[67]`; zapis+wczytanie zapisu | **nie dotyczy transportu** — `stan[]` to status UI. Wariant A (stride `0xC58`→`0xF34`) **odrzucony**: 450 miejsc + stare zapisy niekompatybilne. Wariant B (bajty w ogonie `+0xB8C`, bez zmiany stride) — tani, save-safe, do decyzji. Raport: `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` |
| **S4** | granice i pętle: `0x42/0x43 → 0x7F` tam, gdzie to indeks dobra; pętle `0x37` (`0x412B98`, `0x415149`, `0x467939`) po potwierdzeniu pojemności tabel | audyt: brak `0x43` w miejscach-indeksach; nowe dobro widoczne w AI, krajobrazie, panelach | nie |
| **S5** | dane testowe: `goodtype type 67`, `logicstock 67` w magazynie, `logicproduction 67` w chatce | pełny łańcuch w logu: produkcja → `stockWrite` → transport → HQ; potem usunięcie danych testowych | — |

Kolejność S1 → S2 → S3 jest wymuszona: S3 zmienia to, co najtrudniej cofnąć.
**Uwaga 24.11 (po analizie S2):** S2 okazał się osobnym podsystemem (40–60 patchy).

**Korekta 25.11 (audyt formatu zapisu):** wcześniejsza wersja tego akapitu twierdziła,
że „S3 (`unit`) blokuje transport dóbr 67..126 przez tragarzy" — to **nieprawda**.
`stan[]` (`unit+0x21C`) to status UI panelu „Praca"; w ścieżce transportu nie ma ani
jednego odwołania do niego. Pola `+0x328`/`+0x430` z tego akapitu to **tablice budynku**
(`pBld`, stride `0x7E0`), nie `unit`. Transport dóbr 67+ blokuje pętla planisty `0x45FC5A`
(66 rekordów dóbr `[0x511420]`, 2 × 66 dwordów na stosie, guard `0x0005FD04`).
Pełny dowód: `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` §4–§6.

**Korekta 26.11 (crash po S1):** S1 nie był kompletny — `FUN_00431F37` ma dwa
**hardkodowane** odczyty dword starego `revmap` (`+0x3BC`, `+0x3C0`) dla dóbr
specjalnych 18..22. Po zamianie `revmap` na mapę bajtową dword `0xFF31FFFF`
wędrował jako slot do `FUN_00431CED` → AV @ `0x431D20`. Naprawa **S1b**: odczyt
bajtów `+0x38C`/`+0x38D` przez stuby `movsx` w code cave (`0x4F21F0`/`0x4F21F8`);
wołający i tak sprawdza `-1` przed `0x431CED` (`0x431839`–`0x43183E`). Szczegóły
i łańcuch dowodowy: `HANDOFF-2026-11-26-S1B-NAPRAWA-CRASHU.md`, `LIMIT-DOBR.md` §3a.1.

---

## 7. Czego ten plan świadomie nie robi

- **Nie podnosi `0x7F` w miejscach, gdzie nie ma dowodu pojemności tabeli.**
- **Nie rusza** `0x0005FD04` (guard tablicy kandydatów `0x45FC5A`) — to osobny etap,
  po S3.
- **Nie zmienia** `jobDefaultGood 56 66` ani strażnika `hook_gate_431f37`.
- **Nie zakłada**, że stare save'y przeżyją S3.

---

## 8. Narzędzia tej fazy

| skrypt | rola |
|---|---|
| `phase2_inventory.py --samples` | displacementy pól + stałe rozmiarów rekordów |
| `phase2_maps.py` | mapa ↔ wypełniacze `rep stos(d/b)`, odczyty/zapisy z rejestrem indeksu |
| `phase2_imm_scan.py` | czy tablice są adresowane przez `add reg, imm` (kompletność) |
| `phase2_stride_forms.py` | klasyfikacja form `imul/add/push/mov/cmp` dla każdej stałej rozmiaru |
| `audit_good_bounds.py` | granice `0x42/0x43/0x37/0x38` po patchach |
