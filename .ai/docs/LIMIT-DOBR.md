# LIMIT DÓBR — stan na 26.11.2026 i plan powiększenia

Dokument referencyjny: **ile surowców (dóbr) może obsłużyć silnik CNMX, co dokładnie to
ogranicza i co trzeba zmienić, jeśli kiedyś trzeba będzie dodać dobro 67+**.
Aktualizowany przy każdej zmianie granic. Powiązane handoffy: `HANDOFF-2026-11-24-PHASE2-S1-REVMAP-BAJTOWA.md`
(etap S1: `house_type` 0..126), `HANDOFF-2026-11-26-S1B-NAPRAWA-CRASHU.md` (S1b: naprawa crashu
`0x431D20` — dobra specjalne 18..22).

---

## 1. TL;DR

| pytanie | odpowiedź |
|---|---|
| Ile dóbr działa **dziś**? | indeksy **0..66** (67 pozycji) — aktywnie używane 1..66 |
| Ile wynosił limit **przed CNMX**? | `0x42` = 66 → indeksy 0..65 |
| O ile podnieśliśmy limit? | **+1** (granica `0x42` → `0x43`), tyle było trzeba na węgiel 66 |
| Czy nowy surowiec ≤ 66 wymaga zmian w kodzie? | **Nie** — wystarczą dane (`logicstock` + `logicproduction`) |
| Czy nowy surowiec 67+ zadziała? | **Transport TAK od 26.11 (P-B)**: budynek + planista obsługują 0..126 (`house_type` — §3a, akcesory budynku + pętla `0x45FC5A`). Nadal blokują: rekord `unit` (S3), pojazdy (S2), pętle `0x37` (S4) |
| Czy struktury są przygotowane na 127? | Częściowo: walidatory i stride już `0x7F`, `house_type` już tak (S1), ale **pętle runtime nie** |

**Zasada nadrzędna:** `0x7F` (127) jest **zakazane** do czasu ukończenia i przetestowania
Phase 2. Granica `0x43` (67) to maksimum dla **dóbr nośonych przez jednostki i pojazdy**;
warstwa typów budynków (`house_type`) od 24.11 obsługuje już 0..126.

---

## 2. Skąd biorą się liczby

| symbol | wartość | znaczenie w silniku |
|---|---|---|
| `0x37` | 55 | limit **budynków** i **dóbr** w oryginalnym silniku CnMod 1.2 |
| `0x42` | 66 | limit **dóbr** w exech (`cmp eax,0x42` → dobra 0..65) |
| `0x43` | 67 | obecna granica aktywna — dobra 0..66 (węgiel) |
| `0x7F` | 127 | pojemność strukturalna (walidatory, `NEW_GOOD_MAX`, `NEW_STRIDE`, `NEW_ELEM_SIZE`) |

Granica walidatorów jest już `0x7F`, ale **to nie znaczy**, że silnik obsługuje 127 dóbr —
liczniki w runtime nadal sięgają 66 (`0x43`). To najczęstsze nieporozumienie przy tym projekcie.

---

## 3. Warstwy limitu (stan 26.11.2026)

| # | warstwa | pojemność | stan | uwagi |
|---|---|---|---|---|
| 1 | walidator `goodtypes` (`0x4159F1`) | 127 | **OK** (`0x42`→`0x7F`) | `Data/logic/goodtypes.ini` może mieć rekordy 0..126 |
| 2 | walidatory `house_type` (`0x41542C`), `jobs_type` (`0x4163FA`) | 127 | **OK** (`0x7F`) | nie dotyczy dóbr, ale struktury są szerokie |
| 3 | struktura rekordu plemienia | `NEW_STRIDE 0x7F`, `NEW_ELEM_SIZE 0xB2B0` | **OK** | tablice per-plemień przeniesione w ogon |
| 4 | `revmap[]` w `house_type` (`+0x37C`) | **127** (mapa **bajtowa**) | **OK od 24.11 (S1), poprawione 26.11 (S1b)** | wypełnianie 127 × `0xFF`, zapis `al`, 3 odczyty przez stub `movsx` w code cave (`0x4F21D0`/`0x4F21E0`); 2 hardkodowane odczyty dóbr specjalnych 18..22 przez stuby `0x4F21F0`/`0x4F21F8` (S1b) |
| 4b | `prodmap[]` w `house_type` (`+0x4D8`) | **127** (mapa **bajtowa**) | **OK od 24.11 (S1)** | tylko zapis (`0x415849`), zero odczytów — zmiana na bajt znosi kolizję z `+0x5E0` |
| 4c | `revmap[]` w `vehicletype` (`+0x78`) + flagi `+0x2C` + flagi `+0x184` | **127 (S2a)** / **66 (S2a)** / **55** | **limit dla 67+** | `revmap` = mapa **bajtowa 127** (S2a, wzorzec S1: init `0x7F` + `rep stosb`, czytelnik `0x44B9BD` → cave `movsx` `0x4F26A0`); flagi `logicgood` 56..66 = wolne bajty `0x64..0x6E` rekordu (S2a); `lgps` `+0x184` nadal 55 (wpis ≥56 nadpisałby `logiccommander`) → dla 67+ potrzebne S2 (powiększenie rekordu `0x1DC` lub mapy flag poza rekordem); patrz §3b/§3b.1/§3b.2 |
| 5 | `unit+0x21C` `stan[good]` | **0..126 (S3-B1)** | **kod gotowy 02.12, test w grze pending** | `stan[g]` = **bajt 0** dworda `+0x21C+4g` dla g ≤ 66; dla 67..126 = **bajt 1** dworda `+0x21C+4(g−67)` (adres `+0x21D+4(g−67)`, 60 z 67 B). 22 dostępy zamienione na bajtowe przez dispatcher `0x4F241C`; `g>126` → NULL (zapis pomijany, odczyt 0). Stride `0xC58` bez zmian → save-safe. `stan[]` to **status UI**, nie ścieżka transportu — patrz `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` §5/§6 i [`PLAN-2026-11-29-S3B-TABELA-STATUSOW.md`](PLAN-2026-11-29-S3B-TABELA-STATUSOW.md) |
| 5b | tabela tekstów dóbr (`goods.ini` → manager `0x511698`, getter `FUN_0042F710`) | **0..126** (wymaga wpisu `stringn N`) | **OK od 15.12; 0..126 od 27.12** | nazwa dobra to id `good*2` (+1 dla liczby mnogiej) w managerze tekstów (`FUN_0042be0f`, `stringidmultiplier 2`). **Brak wpisu `stringn N` ⇒ `FUN_0042F710` zwraca NULL** ⇒ NULL-deref w UI (`0x43968A` — pomiar tekstu, `0x4E23E5` — tooltip) i crash `CB_ADDSTRING` w edytorze (`USER32+0x77745`). **Inwariant: każde dobro, które może trafić do `selgood`/`prodmap` jednostki lub do listy combo edytora, musi mieć `stringn N` w `goods.ini`** (0..126; 71..126 to placeholdery „Dobra N”). Kontrola: `.ai/scripts/verify_goods_text_ids.py --max-good 126 --require-upto 126`, uzupełnianie: `.ai/scripts/ensure_goods_names.py`. **Strażnik (15.12):** `EtapC` hookuje `GetGoodString` (RVA `0x2F710`) → przy `NULL` zwraca `"?"` + log, więc brak nazwy nie wywala UI gry (dowód: żaden caller nie testuje wskaźnika nazwy na `NULL` — wszędzie trafia do funkcji dereferencujących); **edytor nie ma tego strażnika** — dlatego nazwy 71..126 są tam obowiązkowe (§3c.4) |
| 6 | **budynek-instancja** (`pBld`, stride `0x7E0`): `+0x118`, `+0x328`, `+0x430`, `+0x538` | **66 slotów** (pojemność magazynu) | **OK od 26.11 (P-B)** | Tablice indeksowane **slotem** z `revmap`, nie numerem dobra. 7 akcesorów ilości dobra miało strażnik `cmp good,0x43` → podniesiony do `0x7F` (dobra 0..126). 66 to limit fizycznej pojemności magazynu, nie limit numeru dobra |
| 7 | granice indeksu dobra w runtime (`cmp …,0x42` → `0x43` → `0x7F`) | **127** | **OK dla 0..126 w warstwie budynku** | 34 wpisy `0x43`, 108 wpisów `0x7F`, 9 przywróconych `0x42` w `patches_ext.h` (audyt 26.11) |
| 8 | pętle `0x37` (55) — rejestracja krajobrazu, parser `logicgood`, AI tragarza, free-barter | **66** (S2a/S2a-b/S4a) | **limit dla 67+** | `0x412B98` mapa krajobrazu → 0..126 (S4a, cave `0x4F2680`, `tag >= 2`); `0x415149` parser `logicgood` → 1..66 (S2a); `0x467608` wyszukiwarka A → 0..66 (23.11); `0x467939` wyszukiwarka B → 0..66 (S2a-b); pętle UI panelu `0x4AA4AD`/`0x4AA58D` → 1..66 (S2a); free-barter: init listy `0x4CB6B5` + refresh `0x4CC0DE` → 1..66 (S2a-b). Dla 67+: S2 + `0x7F` |
| 9 | pętla planisty `0x45FC5A`: rekordy dóbr `[0x511420] + good*0xD0`, zakres `0xD0..0x6720` (dobra 1..126) → 2 × 66 dwordów na stosie | **1..126 od 26.11 (P-B)** | **OK dla transportu 67+** | `0x0005FD14`: `0x35A0` → `0x6720`. Tablice A/B **zostają 66** — liczba trafień ≤ liczba slotów magazynu (66), bo oba predykaty (`0x4316F3`, `0x43179D`) wymagają slotu z `revmap`. Guard `0x0005FD04` (`0x42`) **zostaje** jako zabezpieczenie. `0x45F87E` bez zmian (iteruje wpisy magazynu, nie numery dóbr) |

> **Poprawka 24.11 (inwentarz P1 + etap S1):** lista zapasów `house_type` ma **66** slotów,
> nie 15: wpisy 12 B od `+0x64` zajmują `+0x64…+0x37B` (66 × 12 = `0x318`, dokładnie do
> `revmap`). Parser (`0x41575C`) dopuszczał
> **67** wpisów (`cmp [esi+0x60], 0x43`) — wpis 67 nadpisywałby `revmap[0..2]`.
> **S1 przywróciło tu `0x42`** (66 wpisów = 0..65, ostatni kończy się na `+0x37B`,
> zero kolizji). Dane mają max **50** wpisów na blok, więc nic nie tracimy.
> Szacunek kosztu powiększenia: `PHASE2-REV2-PLAN.md`.
>
> **Korekta 25.11:** wcześniejsza wersja tej notatki wymieniała w `house_type` pola
> „ilości `+0x118` (66 × 4), frakcje `+0x220`" — to **nie są pola `house_type`**: przy
> wpisach 12 B od `+0x64` obszar `+0x118` leży *wewnątrz* tabeli wpisów (slot 15),
> a `+0x118`/`+0x220`/`+0x328`/`+0x430` występują w **rekordzie budynku** (`pBld`,
> stride `0x7E0`). Szczegóły: `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` §4.

---

## 3a. Etap S1 — wdrożony 24.11.2026 (`house_type` 0..126)

**Cel:** usunąć „dziurę" przy dobrym 66 i dać `house_type` pełne 127 dóbr, **bez zmiany
layoutu rekordu i bez zmiany stride'u** (`0x624`) — czyli bez ryzyka dla zapisów gry.

**Mechanizm:** indeksy w mapach `good → slot` są małe (0..66), więc mapa dwordów
(`4 B × 66 = 264 B`) zamienia się w mapę bajtów (`1 B × 127 = 127 B`). Zapis i zerowanie
da się podmienić **w miejscu** (te same długości instrukcji); odczyt z bajtu wymaga
`movsx` (8 B) zamiast `mov` (7 B) → **3 odczyty przeniesione do code cave**.

| co | adres | zmiana |
|---|---|---|
| zerowanie `revmap` (127 × `0xFF`) | `0x415443` | `push 0x42` → `push 0x7F` |
| zerowanie `revmap` bajtami | `0x41544F` | `rep stosd` → `rep stosb` |
| zapis `revmap[good] = slot` | `0x4157B1` | `mov [esi+edi*4+0x37C],eax` → `mov [esi+edi+0x37C],al` (7 B) |
| zapis `prodmap[good] = idx prod.` | `0x415849` | `mov [esi+eax*4+0x4D8],ecx` → `mov [esi+eax+0x4D8],cl` (7 B) |
| limit indeksu dobra w `logicstock` | `0x41578E` | `cmp edi,0x43` → `cmp edi,0x7E` (dobra 0..126) |
| guard liczby wpisów `logicstock` | `0x41575F` | `cmp [esi+0x60],0x43` → `0x42` (przywrócenie oryginału) |
| odczyt `revmap` (flagi slotu budynku) | `0x41CA21` | `mov eax,[eax+ecx*4+0x37C]` → `call 0x4F21D0` + 2 × `nop` |
| odczyt `revmap` (zapytanie o dobro) | `0x41CA65` | j.w. → `call 0x4F21D0` + 2 × `nop` |
| odczyt `revmap` (bramka `FUN_00431F37`) | `0x431F4A` | `mov eax,[ecx+edx*4+0x37C]` → `call 0x4F21E0` + 2 × `nop` |
| stub A | `0x4F21D0` | `movsx eax, byte [eax+ecx+0x37C]` + `ret` (9 B) |
| stub B | `0x4F21E0` | `movsx eax, byte [ecx+edx+0x37C]` + `ret` (9 B) |

**Code cave:** `.text` ma **3637 B** niewykorzystanego paddingu za końcem kodu
(`RVA 0xF21CB…0xF2FFF`, VA `0x4F21CB…0x4F2FFF`) — zmapowany i wykonywalny, **zero
wskazników** w całym pliku na ten zakres (sprawdzone bajt po bajcie). Stuby `movsx`
zachowują flagi (`movsx` nie zmienia ZF/CF…), `call`/`ret` są symetryczne — semantyka
odczytu identyczna z `mov` dwordowym (`0xFF` → `-1`).

**Układ po S1 (rekord `0x624`):** `revmap` `+0x37C…+0x3FA` (127 B), wolne `+0x3FB…+0x483`,
`logicproduction` licznik `+0x484`, lista `+0x488`, `prodmap` `+0x4D8…+0x556` (127 B),
wolne `+0x557…+0x5DF`, flagi `+0x5E0…`. **Zero kolizji** — sprawdzone testem
`.ai/scripts/test_phase2_s1_layout.py`.

### 3a.1. Defekt S1 wykryty w grze (26.11.2026) i naprawa **S1b**

**Objaw:** crash przy starcie/wczytaniu — `code=0xC0000005`, `EIP=0x00431D20`
(`mov eax,[ecx+eax*4+0x68]` w `FUN_00431CED`), AV READ @ `0x00B2D998`,
argument na stosie `0xFF31FFFF` (`logs/crash.txt`).

**Przyczyna (dowód z disasm):** `FUN_00431F37` dla dóbr specjalnych **18..22** ma
**hardkodowane odczyty dword** starego `revmap`:
`0x431F77  mov eax,[ecx+0x3BC]` (= `revmap[16]`) i `0x431F6F mov eax,[ecx+0x3C0]`
(= `revmap[17]`). Po S1 `+0x3BC` to bajty `revmap[64..67]` = `FF FF 31 FF`
(`revmap[66]=0x31=49`, potwierdzone logiem `[g431F37] good=66 -> slot=49`), więc
dword = **`0xFF31FFFF`** i wędruje jako slot do `0x431CED` → odczyt poza tablicą.
Skan 331 316 instrukcji (`.ai/tmp/scan_revmap.py`) potwierdził, że **to jedyne**
pozostałe dwordowe odczyty `revmap`; wszystkie indeksowane są już na stubach S1.

**Naprawa (S1b, 26.11):** `revmap[16]` = bajt `+0x38C`, `revmap[17]` = bajt `+0x38D`.
`movsx eax, byte [ecx+disp]` ma 7 B i nie mieści się w 6 B oryginału → `call` do
stuba w code cave + `nop`:

| co | adres | zmiana |
|---|---|---|
| odczyt `revmap[17]` (dobro 20) | `0x0031F6F` | `mov eax,[ecx+0x3C0]` → `call 0x4F21F0` + `nop` |
| odczyt `revmap[16]` (dobra 18/19/21/22) | `0x0031F77` | `mov eax,[ecx+0x3BC]` → `call 0x4F21F8` + `nop` |
| stub C | `0x4F21F0` | `movsx eax, byte [ecx+0x38D]` + `ret` (8 B) |
| stub D | `0x4F21F8` | `movsx eax, byte [ecx+0x38C]` + `ret` (8 B) |

**Dowód poprawności:** wołający sprawdza wynik —
`0x431839 mov ebx,eax` / `0x43183B cmp ebx,-1` / `0x43183E je 0x43185C` → dla braku
wpisu (`-1`) **nie woła** `0x431CED`, tylko zwraca 0. Po S1b `movsx` daje `-1`
(0xFF) albo `0..65`, więc `0xFF31FFFF` nie może już powstać. Test:
`.ai/scripts/test_phase2_s1b_slots.py` (symulacja bajtów `revmap` + kontrola zakresu),
generator/weryfikator: `.ai/scripts/gen_phase2_s1b.py` (`--verify` = 12/12).

**Hook diagnostyczny:** `hook_gate_431ddf` w `cnmod_hook` czytał `revmap[good]` jako
dword (`+0x37C+good*4`) — po S1 to śmieci z 4 bajtów mapy. Poprawione na odczyt
bajtu ze znakiem (`REVMAP_BYTES = 127`); to **wyłącznie log** (`slotR`), logika gry
bez zmian. `hook_gate_431f37` (uniwersalny skan `logicstock` dla dóbr ≥ 66) **zostaje**
— zgodnie z AGENTS.md jest teraz zbędny, ale bezpieczny.

**Kryteria odbioru (do wykonania w grze):** start gry i wczytanie zapisu **bez
`logs/crash.txt`**; węgiel 66 działa jak dotąd (produkcja → `stockWrite` → transport
→ HQ); log `[g431DDF]` pokazuje `slotR` zgodny z `[g431F37]` (nie `-1`/śmieci dla
dóbr 18..22); brak regresji dla dóbr 67+ (test P-B).

---

## 3b. Etap S2 — `vehicletype` (24.11.2026, **nie wdrożony**)

S2 okazał się **3× droższy**, niż wynikało z planu: rekord pojazdu (`vehicletype`,
stride `0x1DC`, 8 sztuk, alokacja `0xD04`) ma **trzy** tablice per-dobro, a nie jedną:

| tablica | zakres | zawartość | czytelnicy |
|---|---|---|---|
| `+0x2C` | bajty | flaga „pojazd przewozi dobro X" (`logicgood`) | `0x4AA41E`, `0x4AA454`, `0x4AA569` (sprawdzają `vt[good+0x2C] != 0`) |
| `+0x78` | dwordy | `revmap[good] = slot` | `0x44B9C6` (+ `0x47FBBE`, `0x48ADFA`, `0x4CB90D`), specjalne `+0xB8`/`+0xBC` = `revmap[16]`/`revmap[17]` |
| `+0x184` | bajty | druga flaga per-dobro (`lgps`) | `0x44BB7D`, `0x44BD21`, `0x44C6F5` |

Do tego:

- **rekord jest pełny** — `+0x180` (dword), `+0x1BC`, `+0x1CC`, `+0x1D4` (podobiekt), `+0x1D8`;
  na 127 B dla trzech tablic nie ma miejsca → trzeba **powiększyć rekord** (stride `0x1DC`),
- **lista dóbr handlowych** to statyczna tabela w `.rdata` (VA `0x4F6590`): **7 grup × 14
  dwordów = 98 miejsc**, zawiera dóbra **1..55** (reszta to pady `0`); pętla po grupach
  kończy się na `cmp [ebp-8],0x62` (`0x4AA443`),
- druga pętla po flagach: `cmp edi,0x37` (`0x4AA4AB`) → dobra 1..55,
- parser `logicgood`: `cmp eax,0x37; jg` (`0x415149`) → dobra 1..55,
- sloty kontenera (`+0x338`, `+0x37A`, `+0x3BC`, 66 B każdy) → slotów nadal ≤ 66, **OK**,
- realnych odwołań do stride'u `0x1DC` jest ~27 (13 × `imul`), a nie 73 — fałszywymi
  były trafienia z `0x1DC` jako *disp* w innych strukturach.

**Wniosek:** S2 to osobny podsystem (tabela dóbr handlowych + listy przewożonek 14/group +
powiększenie rekordu), nie „przeniesienie `revmap`". Szacowany koszt: **40–60 patchy
w 4 mechanizmach**, każdy z testem w grze. Dlatego S2 **nie został wdrożony** w tej sesji.

**Aktualizacja 12.12.2026 (audyt S4/S2):** `revmap[]` (`+0x78`) przechowuje **slot**
(0..48), więc wartość mieści się w bajcie. Obszar `+0x78..+0x180` (264 B) pomieściłby
**mapę bajtową 127** bez powiększania rekordu — analogicznie do S1 (`movsx` w code cave).
To potencjalnie rozbija S2 na mniejszy etap 1 (tylko `revmap`), ale nadal zostają:
flagi `+0x2C` i `+0x184` (po 55 B, brak miejsca na 127) oraz statyczna tabela dóbr
handlowych `.rdata 0x4F6590` (7 × 14 dwordów, dobra 1..55). Szczegóły:
[`HANDOFF-2026-12-12-S4-AUDYT-TOOLKIT-M0.md`](HANDOFF-2026-12-12-S4-AUDYT-TOOLKIT-M0.md) §4.

| 10 | `vehicletypes` `logicgood` (dopuszczone dobra w pojeździe) | **66** (S2a) | **limit dla 67+** | parser `0x415149` przyjmuje 1..66, slot bajtowy w `revmap` 127 (S2a); dane: `vehicletypes.ini` typy 1,2,3,4,6 mają 60 wpisów (sloty 56..66 = 49..59); hook `0x44B9BD` deleguje dla `good <= 67` z flagą do oryginału (własny slot), syntetyczny slot tylko dla 68+ |
| 11 | format zapisu gry | layout 66 | **limit** | zmiana rozmiaru tablic = konflikt z istniejącymi save'ami |
| 12 | dane (`houses.ini`, `goodtypes.ini`) | dowolne | **OK** | `logicstock`/`logicproduction` — brak limitu 66 w formacie |

Kontrola: `.ai/scripts/analyze_trade_limits.py` (zrzut tabeli + parsowanie danych).

**Aktualizacja 15.12.2026 (audyt panelu handlu — pytanie „czy handel zadziała dla
nowych dóbr?”):** odpowiedź: **nie**. Panel handlu ma **trzy niezależne bariery**,
wszystkie na 55:

| bariera | adres | fakt |
|---|---|---|
| tabela kandydatów | `.rdata 0x4F6590` (7 grup × 14) | zawiera **dokładnie dobra 1..55**; **43 wolne sloty** (0) — grupa 0 cała pusta, reszta ma 1..8 zer; grupa = **typ pojazdu** (7 typów: `cmp $0x7,%eax` @ `0x414F04`) |
| parser `logicgood` | `0x415149` (`cmp eax,0x37; jg`) | przyjmuje **tylko 1..55** ⇒ w `vehicletypes.ini` nie da się oznaczyć dobra 56..126 jako handlowego (dane: 6 typów, 245 wpisów, max ID 55) |
| pętle UI | `0x4AA4AB` (`cmp edi,0x37`), `0x4AA58B` (`cmp esi,0x37`) | lista kandydatów i lista „załadowanych” kończą się na **55** |

Dodatkowo: flagi `logicgood` to bajty `vehicletype+0x2C+good` (good 1..55 → `0x2D..0x63`),
`revmap` to **66 dwordów** `+0x78` (wypełnianych −1: `push 0x42` + `rep stos` @ `0x414F19`,
obszar `0x78..0x17C`) — dobro 66 wypadłoby na `+0x180` (pole „tlsl"), dokładnie ten konflikt,
który ominął hook `0x44B9BD`. Hook daje **wszystkim** dobrom ≥ 66 **ten sam** syntetyczny
slot (`vt+0x28`), więc w jednym pojeździe da się przewieźć **tylko jeden** rodzaj nowego
dobra. Ilości w kontenerze to tablice 66 B (`+0x338`/`+0x37A`/`+0x3BC`) ⇒ slot < 66.

Wniosek: **dobra 1..66** przechodzą przez wszystkie warstwy; **67+** przechodzi budynek + planistę od 26.11 (P-B). Warstwa 5 (`unit.stan[]`) ma **kod gotowy od 02.12 (S3-B1)** i czeka na test w grze. Nadal blokują: 4c/8/11 — pojazdy (S2), pętle `0x37` (S4) i format zapisu przy zmianie rozmiaru tablic.

### 3b.1. Etap S2a — handel dobrami 56..66 (19.12.2026, **WDROŻONY, TEST W GRZE 19.12 ZALICZONY dla handlu węglem 66**)

> **Wynik testu (19.12, wieczór):** mapa `usermaps\trade-test.c2m` (umowa
> `tradeagreement 1001 1 1 66 1` + `addgoods 66 10` na magazynie AI) — użytkownik
> potwierdza: **„działa handel węglem"**. Logi: `[slot66] ... good=66 -> revmap slot=59 (S2a)`
> ×280 861 (slot 59 zgodny z przewidywaniem), `crash.txt` bez nowych wpisów.
> Po drodze naprawiono w `cnmod_hook` **błędną sygnaturę `hook_canenter_44b9fd`**
> (`ret 8` → `ret 4`, dowód: `0x44BA83: c2 04 00` + callery `0x41DB96`/`0x43D4D2`
> z jednym argumentem) — crash `0xC0000096` przy pierwszym `attachtovehicle`
> (mapa `S2A_HANDEL`). Nowy `cnmod_hook.dll` 281 600 B,
> SHA256 `CC3BE9A64279F2FBBBD262DD881CDCE604785BCA40D3B0CBA9841D897F04FD85`
> (backup `G:\Games\CnMod-backups\cnmod_hook_canenter_20261219_120822\`).
> `EtapC` nietknięty. Kryteria 2/3/4/7 (§7 handoffu S2a: panel 56..65, +/–, sumy,
> zapis/wczytanie) niepotwierdzone jawnie. Pełny opis:
> [`HANDOFF-2026-12-19-S2a-TEST-MAPA-CANENTER.md`](HANDOFF-2026-12-19-S2a-TEST-MAPA-CANENTER.md).

Zakres: **tylko dobra 56..66** (67..126 zostaje na S2 — brak miejsca na flagi `+0x2C`/`+0x184`
poza 67). Wzorzec: S1 (`revmap` → mapa **bajtowa** 127, czytelnik przez `movsx` w code cave).

| bariera | przed | po S2a | jak |
|---|---|---|---|
| parser `logicgood` `0x415149` (`cmp eax,0x37`) | 1..55 | 1..66 | `0x41514B`: `0x37 → 0x42` |
| parser: zapis slotu | `mov [edx+ecx*4+0x78],eax` (dword) | `mov [..],al` + `nop` (bajt) | `0x41515A` |
| init `revmap` | `push 0x42` + `rep stosd` | `push 0x7F` + `rep stosb` | `0x414F19`, `0x414F24` |
| czytnik `0x44B9C2` | `mov edx,[eax+ecx*4+0x78]` (4 B) | `jmp 0x4F26A0` → `movsx edx,byte [eax+ecx+0x78]` | cave `0x4F26A0` (14 B) |
| fallbacki `0x44B9E8`/`0x44B9F0` | `mov eax,[eax+0xB8/0xBC]` | `movsx eax,byte [eax+0x88/0x89]` + `nop` | dobra `0x14 → [17]`, `0x12/13/15/16 → [16]` |
| pętla UI „extra” `0x4AA4AB` | `cmp edi,0x37` | `cmp edi,0x42` | `0x4AA4AD` |
| lista „załadowane” `0x4AA58B` | `cmp esi,0x37` | `cmp esi,0x42` | `0x4AA58D` |
| tabela `.rdata 0x4F6590` | dobra 1..55 | + 11 dóbr (56..66) | 11 wolnych slotów, po jednym na dobro |

Przypisanie slotów tabeli (grupa\[indeks]): g1\[13]=57, g3\[8]=66, g3\[9]=58, g4\[10]=61,
g4\[11]=62, g4\[12]=63, g4\[13]=56, g5\[11]=59, g5\[12]=60, g6\[6]=64, g6\[7]=65.
Dobra bez własnego slotu w grupie trafiają do wiersza 6 przez pętlę „extra” (jak waniliowe
dobra spoza tabeli).

Dane: `vehicletypes.ini` — po 11 `logicgood 56..66` w typach **1, 2, 3, 4, 6**
(49 → 60 wpisów; typ 5 „catapult” ma `stockslots 0` i zero dóbr). Nagłówek CIF
`0x1A0 → 0x1D7`; backup `vehicletypes.ini.bak_s2a_20261219_105816`.

**Bezpieczeństwo układu rekordu** (stride `0x1DC`, bez powiększania):

| zapis | offset | zakres |
|---|---|---|
| flagi `+0x2C+good` | `0x2C` | 56..66 → `0x64..0x6E` (wolne; skan: 0 funkcji z dostępem `0x64..0x72`) |
| `revmap[good]` | `0x78` | 0..126 → `0x78..0xF6` (przed `+0x180`) |
| sloty kontenera | `+0x338`/`+0x37A`/`+0x3BC` | 60 slotów < 66 B tablic |

`lgps` (`+0x184`) **nie** jest ruszane — parser `0x415128` nie ma limitu, więc wpis ≥ 56
nadpisałby `logiccommander` (`+0x1BC`); S2a nie dodaje `lgps`.

`cnmod_hook` (`hook_slot_44b9bd`): dla `good <= 67` i ustawionej flagi `vt+0x2C+good`
deleguje do oryginału (prawdziwy slot z mapy bajtowej). To jest **wymagane**: sumy kontenera
(`FUN_0044B67B`) iterują `0..count-1` (count = 60), więc każde z dóbr 56..66 musi mieć
**własny** slot; stary slot syntetyczny (`count`) wypadłby poza zakres sum.

Statystyki: `patches_ext.h` 903 → **925** wpisów (22 S2a), `EtapC.dll` 116 736 B
(SHA256 `52C6E9C65ECFBC81F928C9398B8FA7CF43F054AC672766F3E795D01D13A1FA86`),
`cnmod_hook.dll` 281 600 B (SHA256 `5A4CFF2DA72663697A6DD9E8C9B7F7842B241ADC46163C146D92316C801E67CE`).

Kontrola: `.ai/scripts/gen_phase2_s2a.py --verify` (22 wpisy, 8 miejsc kodu + cave + 11 slotów,
brak kolizji), `.ai/scripts/test_phase2_s2a_layout.py` (symulacja parsera, 60 slotów,
wiersze panelu, nazwy UI), `.ai/scripts/add_s2a_vehiclegoods.py` (dane, idempotentny).

Kryteria testu w grze: patrz [`HANDOFF-2026-12-19-S2a-HANDEL-56-66.md`](HANDOFF-2026-12-19-S2a-HANDEL-56-66.md) §5.

### 3b.2. Etap S2a-b — free-barter 56..66 + handel krajowy AI (19.12.2026, **WDROŻONY, TEST W GRZE 15:25 ZALICZONY**)

> **Wynik testu (19.12, 15:25):** użytkownik potwierdza: **„Działa"**. Logi:
> `crash.txt` 0 B, `etapc.log` **931/931 ok**, handlarz `job=25` aktywny w `[frames]`.
> Szczegóły: [`HANDOFF-2026-12-19-S2a-B-FREE-BARTER.md`](HANDOFF-2026-12-19-S2a-B-FREE-BARTER.md) §11.

Domknięcie handlu 56..66 po S2a (panel zakładek + transport już działały — test węglem
19.12). Dwa podsystemy na 55:

**(A) Okno free-barter** (`FUN_004CB396` gałąź else + handler `FUN_004CBE7A` msg 0x7EE):
lista dóbr `1..55` (init `cmp eax,0x37` @ `0x4CB6B3`), wiersze give `this+0x78+good*4`
/ receive `this+0x180+good*4`, refresh `cmp [ebp+0x14],0x37` @ `0x4CC0DB`. Kolizja dla
good 66: `receive[66] = +0x288` = pole scrolla (write-only — skan vtable 19 wpisów +
grep decomp: zero odczytów). Rozwiązanie: scroll `+0x288 → +0x2B4`, obiekt
`operator_new(0x2b4) → 0x2b8` (2 alokacje: `0x4A8ED7`/`0x4AADF3` — jedyne 2
`call 0x4cb396`), `give[66] = +0x180` (slot 0 receive, nieczytany), pola umów
`+0x28C..+0x2B4` nietknięte (gałęzie wykluczające się), lista na stosie 75 dwordów
(66 się mieści), qsort → `GetGoodString` (nazwy 56..66 są + strażnik „?").

**(B) Handel krajowy AI** (stanomata `FUN_0046D53A` z dispatchera `0x46BAD7`):
wyszukiwarka A `FUN_0046733F` miała pętlę już `0..66` (wpis `0x00067608`, 23.11);
wyszukiwarka B `FUN_00467617` (`cmp [ebp-8],0x37` @ `0x467939`) → `0x42`. Stary
bloker „przed S2" (odczyt `vehicletype+0x78+good*4` poza tablicą) zniósł S2a
(mapa bajtowa 127 + cave `movsx`). Walidacja `FUN_0046E52E` (1..0x42) i wykonanie
(msg 0x32/0x33 → `FUN_0041C787`/`FUN_0041CA07`, bez granic) — OK bez zmian.

**6 patchów** (`patches_ext.h` 925 → **931**, blok `PHASE2-S2a-B`): `0x000CB6B5`
`37→42`, `0x000A8ED8`/`0x000AADF4` `0x2b4→0x2b8`, `0x000CB4CC` `+0x288→+0x2B4`,
`0x000CC0DE` `37→42`, `0x0006793C` `37→42`. Generator:
`.ai/scripts/gen_phase2_s2a_b.py` (`--verify` OK: bajty orig., 9 sygnatur strukturalnych,
membership `cmp edi,0x38` = dobro specjalne 56 — **nie granica, nie patchować**,
2 call sites, symulacja układu, 0 kolizji). `EtapC.dll` 117 248 B
(SHA256 `5BC12B566306EB38EA00AA3579249DC09148F424DEA48406CE5B29248D3A8BC2`);
`cnmod_hook.dll` rebuild — kod identyczny z `CC3BE9A6...` (różnica 7 B = PE
TimeDateStamp), nowy SHA `EC084A52...`; backup `G:\Games\CnMod-backups\S2a-b_20261219_150528\`.

Ograniczenie danych: magazyny AI (typy 1/7/8/9) mają `logicstock` 1..55 + 66 — w
free-barter nowy wiersz to **tylko 66 (Węgiel)**; 57..65 wymaga `logicstock` w
magazynach (osobna decyzja). Kwirk: dobro 56 jest waniliowo „specjalne"
(`FUN_0042CF8F` = {16..23, 56}) i mapuje się na grupę `0x10`. Pełny opis:
[`HANDOFF-2026-12-19-S2a-B-FREE-BARTER.md`](HANDOFF-2026-12-19-S2a-B-FREE-BARTER.md).

### 3b.3. Etap S2-1 — flagi logicgood 67..126 + dane testowe 67..70 (19.12/20.12.2026, **kod+dane gotowe, test w grze pending**)

Pierwszy etap S2 (decyzje S2-0 w [`PLAN-2026-12-19-S2-PROJEKCJA.md`](PLAN-2026-12-19-S2-PROJEKCJA.md):
opcja B + dane testowe 67..70 tymczasowo). **Kamień milowy:** dobra 67..70 dostają
sloty 60..63 (licznik `logicgood` = 64 ≤ 66) i mieszczą się w istniejących tablicach
kontenera 66 B — S2-1 jest w pełni testowalny **bez zmian rekordu instancji**;
S2-2 (stride `0x54C→0x6D0` + migracja `FUN_0040B7B1`) odblokowuje dobra 73+.

Mechanizm flag: `+0x70..+0x77` = `stockvector` (ŻYWE, parser `stsv`) → flagi 67..126
w **martwej strefie `+0xF7..+0x17F`** (dawny revmap DWORD-owy, po S2a nieużywana):
**formuła `flag = good ≤ 66 ? vt[0x2C+good] : vt[0xB4+good]`** (`+0xF7..+0x132`).
Trzy miejsca EXE to dokładnie 5 B → `E9 jmp` do cave (25 B każdy): parser-zapis
`0x415152`→`0x4F26B0`, odczyty panelu `0x4AA454`→`0x4F26D0` / `0x4AA569`→`0x4F26F0`;
range-imm `0x1514B/0xAA4AD/0xAA58D` `0x42→0x7E` (edycje wpisów S2a, precedens S3-B2).
`cnmod_hook`: `hook_slot_44b9bd` z rozgałęzieniem odczytu flagi. **Nowy rejestr
`CN.PLMOD\types\cnmx_goods.ini`** (węgiel + TEST 67..70, marker `TEST S2-1` —
`check_landscape_map.py` ma tryb testowy na basis tego markera).

**15 patchów** (`patches_ext.h` 931→**946**, blok `PHASE2-S2-1`) + 3 imm-edicje;
`EtapC.dll` 118 272 B SHA `D43D6D67…D18E`, `cnmod_hook.dll` 281 600 B
SHA `92EEDA9D…3937`; backup `G:\Games\CnMod-backups\S2-1_20261219_171429\`.
Dane testowe (TYMCZASOWE, backupy `*.bak_s21_*`): `vehicletypes.ini` `logicgood
67..70` ×5 typów (sloty 60..63), `houses.ini` `logicstock 67..70` w typach 1/7/8/9
(54 wpisy/blok ≤ 66), `goodtypes.ini` martwe rekordy 68..70, `goods.ini` nazwy
68..70 („Dobra 68..70"; 67 od 15.12). Fixture: `CN.PLMAPS\S2_TEST67`
(`make_s2_test_map.py`; umowy `67 ↔ 4` na AI 1002, handlarz + handcart).
Kryteria testu §6 handoffu. Pełny opis:
[`HANDOFF-2026-12-19-S2-1-FLAGI-67-126.md`](HANDOFF-2026-12-19-S2-1-FLAGI-67-126.md).

> **Hotfixy 20.12 (test w grze):** silnik S2-1 DZIAŁA (`[slot66] good=67 ->
> revmap slot=60 (S2a/S2-1)`), ale dane testowe wywołały burzę planisty:
> ROOT CAUSE = niedobór zapasu 67 na liście zapasów budynku (`bld+0x38`,
> planista magazynu `FUN_0045F87E`: `stock+frac < max` → zadanie bez źródła
> → pętla → zawieszenie bez zrzutu). Fixy: (1) HQ bez `logicstock 67..70`,
> magazyny tylko 67 (`fix_s21_storm_data.py`), (2) hook `[table]` pomija wpisy
> `carry 0/0` (korupcja rekordu 0 tabeli niesienia), (3) rekord 67 w
> `goodtypes.ini` minimalny (`fix_s21_good67_record.py` — higiena, nie lekarstwo),
> (4) **przepełnienie zapasu 67: `addgoods 67 200` > max (`fix_s21_overfill67.py`)
> — właściwy fix burzy**. Handoff §11-13.
>
> **Piąty test (sesja D 20.12 22:05) — ROOT CAUSE `landscapetype 1` ("void"):**
> dobra 67..70 miały `landscapetype 1`, a typ 1 w `landscapetypes.cif` to "void"
> (`allowedoneverything 1`, `maximumValency 100`). Callbacki wyszukiwania źródeł
> w `FUN_0045FC5A` (`FUN_0045FE0A`/`FUN_0045FFB3`) porównują LogicType obiektu
> krajobrazu z `landscapetype` kandydata (`puVar1[0x43+i]` = tablica
> `auStack_198`) ⇒ każdy kafel "void" udawał stertę 67 ⇒ tragarze biegali na
> puste kafle (`[c23e] ret=0`), pętla planisty → busy-wait dyspozytora
> (`[disp#hb] ... job=9`, 145 mln wywołań) = zwiecha. Granice 0x42 w
> akcesorach zapasu są już z patchowane (`0x43194C/0x4319DF/0x431A90/0x431C80`
> → 0x7F, `patches_ext.h`). Fix: `fix_s21_good67_landscapetype.py` — typy
> 91..94 `cnmx_void` w `landscapetypes.cif` (bez obiektów w `landscapes.cif`)
> + `landscapetype` 67..70 → 91..94 w `goodtypes.ini` i `cnmx_goods.ini`.
> `check_landscape_map.py` OK (TEST_LT), `ini_normalize` 0, `audit_good_bounds`
> exit 0. Handoff §14.
>
> **Test w grze 20.12 (po typach 91..94): ZALICZONY — „Działa”.** Tragarze nie
> ślizgają się, gra się nie zacina, handel 67 ↔ 1 działa. **S2-1 domknięty**
> (handoff §15). Dalej: S2-2 (stride instancji `0x54C→0x6D0` + migracja
> `FUN_0040B7B1`), S2-3, S2-4.

### 3b.4. Etap S2-2 — rekord instancji pojazdu `0x54C→0x6D0` + migracja (21.12.2026, **kod gotowy, test w grze pending**)

Drugi etap S2 (decyzja S2-0 = opcja B). Rekord instancji pojazdu (pula
`0x510BE0`, zapisywana) powiększony z `0x54C` do `0x6D0`; trzy tablice ilości
na slot (66 B) przeniesione do pakowanego ogona 127 B:
**T1 `+0x338→+0x54C`**, **T2 `+0x37A→+0x5CB`**, **T3 `+0x3BC→+0x64A`**
(koniec `+0x6C8`, 7 B wyrównania). Prefiks `+0x000..+0x337` i manifest
`+0x400..+0x4FC` (baza sub-obiektu `+0x338`, pola `+0xC8/+0xCC/+0xD0`)
bez zmian; stare `+0x338..+0x3FF` = padding zerowy. Odstępstwo od notatki w
planie (`+0x54C/+0x5CD/+0x64E`) — układ pakowany bez luk.

**267 patchy** (blok `PHASE2-S2-2`, `patches_ext.h` 946→**1213**): 246 `imul`
+ 7 `add` + 2 `push` stride `0x54C→0x6D0`, 1 pula nowej gry `0x40B633`
`0x42360→0x55280` (`200 × 0x6D0`), 11 stron tablic. Wyjątki (nie patchowane):
4 fałszywe trafienia UI `+0x54C` (`0x4C1F3D/0x4C2153/0x4C2DFB/0x4C2E60`),
wskaźnik manifestu `0x44B72F/0x44B829` i fałszywe `0x338` UI/stosu.

**Migracja starych zapisów** (`cnmod_hook`, hook `vehicle_pool_load(40B7B1)`,
`install_one` 41→42, wzorzec S4a `FUN_0042688A`): po oryginalnym loaderze
`FUN_0040B7B1` (`thiscall(reader) ret 4`), gdy `this+0x08` (stride z bloku
`ahax`) == `0x54C`: rekordy od końca `memmove(i*0x54C → i*0x6D0, 0x54C)`,
remap 3 × 66 B tablic na nowe offsety (pozostałe 61 B każdej = 0, 7 B
wyrównania = 0), zerowanie `+0x338..+0x3FF` (0xC8 B), `this+0x08 = 0x6D0`
(następny zapis już nowy; saver `FUN_00430dd0` zapisuje `this+0x08`).
Stride `0x6D0` → log bez migracji; stride `0`/nieznany/pula NULL/count > 200
→ log błędu i brak migracji. Log migracji:
`[save] pula pojazdow: MIGRACJA stride 0x54C -> 0x6D0 (%u rekordow)`.

**Weryfikacja:** `gen_phase2_s2_2.py --verify` OK (267 wpisów, 0 kolizji,
geometria OK); `test_phase2_s2_2_layout.py` OK (geometria, pula, symulacja
migracji na wszystkich 7 zapisach `Saves/singleplayer/savegames/*.sav` —
wszystkie mają `ahax` count=200 stride=0x54C); `audit_good_bounds` 1213 wpisów
exit 0; `ini_normalize` 0 zmian; build etapc OK (gra zamknięta).
`EtapC.dll` 124 416 B SHA `C325802B…B690`; `cnmod_hook.dll` 283 136 B
SHA `3B80C0EE…AEE8`. Backupy: `G:\Games\CnMod-backups\*pre-S2-2.*` oraz
`S2-2_20261221-213348\`. Pełny opis i kryteria testu:
[`HANDOFF-2026-12-21-S2-2-STRIDE-0x6D0.md`](HANDOFF-2026-12-21-S2-2-STRIDE-0x6D0.md).
Dalej: test w grze (stary zapis → migracja → zapis `0x6D0` → wczytanie),
S2-3 (free-barter 127 + pętle krajowe → `0x7E`), S2-4 (wycofanie danych
testowych 67..70).

### 3b.5. Etap S2-3 - handel 67..126: okno free-barter 127 dobr + petle AI (21.12.2026, **WDROZONY, TEST W GRZE 21.12 ZALICZONY - "Dziala"**)

**22 wpisy** (blok `PHASE2-S2-3`, `patches_ext.h` **1213 -> 1235**).
(A) Okno free-barter `FUN_004CB396` + handler msg 0x7EE `FUN_004CBE7A`:
`receive[g]` przeniesione z `+0x180` na **`+0x2B8`** (`receive[1]=+0x2BC`,
`receive[126]=+0x4B0`, koniec `+0x4B4`), obiekt **`0x4B8`** (alokacje
`0x4A8ED8`/`0x4AADF4`), `give[1..126]=+0x7C..+0x270`; pola umow
`+0x28C..+0x2B3` i scroll `+0x2B4` **nietkniete**. Ramka listy w builderze:
`sub esp,0x24C -> 0x318`, epilog `add esp,0x318`, odczyty argumentow
`[esp+0x26C/0x270] -> [0x338/0x33C]` (+0xCC), lista 126 dwordow konczy sie na
`S0`. Memset buildera `0x244 -> 0x444` przez cave **`0x4F2720`**
(`mov ebx,0x444; push ebx; mov ebx,0x244; jmp 0x4CB3E3` - `ebx=0x244`
przywrocone dla 2x `operator_new(0x244)`). Init listy `0x4CB6B5` i refresh
`0x4CC0DE`: `0x42 -> 0x7E`; handler `lea esi,[ebx+0x2BC]` i
`lea edi,[esi-0x240]` (`give[1]=+0x7C`).
(B) Petle handlu/transportu AI: `FUN_0046733F` `0x467608 -> 0x7E`,
`FUN_00467617` `0x46793C -> 0x7E`, `FUN_0046E52E` `0x46E59C -> 0x7F`,
`FUN_00467BCC` `0x467BFC -> 0x7F`, `FUN_0046CFD2` `0x46D07C -> 0x7F`,
`FUN_0046D0AC` `0x46D176 -> 0x7F`, `FUN_0046D265` `0x46D389 -> 0x7E`,
`FUN_0045FA5C` `0x45FAFA` `0x35A0 -> 0x6730` (127 rekordow goodtypes; dwie
tablice 66 dwordow na stosie bezpieczne - manifest pojazdu ma limit 21 wpisow,
wiec kandydatow <= 21).
**Nie patchowane (poza S2-3):** planer osady `0x470CB0` (`FUN_00470C50`,
tablica `this+0x280` stride 0x28 = 66 wpisow) i `FUN_00455F86`, okna handlu
z jednostka `0x4C6BF7` (`FUN_004C6A05`) i `0x4C742F/CB/543` (`FUN_004C7110`);
`cmp ...,0x38` w oknie/handlu to membership dobr specjalnych `{16..23,56}`.
**Weryfikacja:** `gen_phase2_s2_3.py --verify` **OK** (22 miejsca, cave,
symulacja ukladu 1..126, efektywne bajty po 1235 wpisach, 0 nieoczekiwanych
kolizji), `audit_good_bounds` 1235 exit 0, `ini_normalize` 0 zmian,
`gen_phase2_s2_2.py`/`gen_phase2_s2a.py`/`gen_phase2_s4a.py`/`gen_phase2_s1.py`
verify OK, build `etapc\build.bat` OK (gra zamknieta).
`EtapC.dll` **126 464 B** SHA `C593051E019211CDB82E5AA2DF02B89B3CA69CEBEADABAC21105CE4F8796CD05`;
`cnmod_hook.dll` nietkniety (283 136 B SHA `3B80C0EE...AEE8`). Backup:
`G:\Games\CnMod-backups\S2-3_20261221-225037\`. Kryteria testu i rollback:
[`HANDOFF-2026-12-21-S2-3-HANDEL-67-126.md`](HANDOFF-2026-12-21-S2-3-HANDEL-67-126.md).
**Wynik testu 21.12 (~23:24-23:27): ZALICZONY** - `logs/etapc.log`
`patches applied: 1235/1235 ok`, `logs/crash.txt` 0 B, w logu `good=67`
(`htype=9 -> slot=50`, bramki `4316F3`/`431F37`). `GetGoodString` dla
119..126 zwraca "?" (brak nazw w `goods.ini` - dane, straznik OK).
S2-2 migracja starego zapisu: log `stride 0x6D0 (zapis aktualny) - bez
migracji` -> nadal do osobnego testu na starym save. Dalej: S2-4
(wycofanie danych testowych 67..70).

---

## 3c. Edytor map (Etap D) - audyt 17.12.2026

Edytor (`Edytor podstawowy.exe`, SHA256 `75afce6c…9e4c9f5`) to **osobna warstwa**: nie jest
wymagany do grywalności nowych dóbr, ale jest bramką dla tworzenia map przez GUI.

| fakt | dowód |
|---|---|
| edytor zapisuje mapę jako **pliki tekstowe** (`.inc`: `misc`, `player`, `mission`, `ai`, `staticobjects`), **nie** jako `.sav` | `FUN_00430A89` (stringi `s__s_misc_inc_004f2fd4` itd.); pełny skan 5879 zdekompilowanych funkcji edytora pod kątem `agdx`/`ahax`/`.sav` → 0 trafień |
| ⇒ **zmiana stride'u puli stosów w S4a (`0x184 → 0x278`) nie dotyczy wyjścia edytora** | mapy to tekst → parser mapy, nie loader zapisów; migracja `0x42688A` nietknięta |
| edytor ma **13 granic osi dobra** (dobra ≤ 65 w `goodgraphics.ini`/`goodtypes.ini`, ≤ 55 w `logicgood` pojazdu i w `tradeagreement`, ≤ 66 w `logicstock`, ≤ 65 w `logicproduction`) | pełna macierz z adresami VA: [`AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md`](AUDYT-2026-12-17-EDYTOR-OS-DOBRA.md) §4 |
| edytor **nie ładuje budynków ≥ 55** (`logictype` w `cn.plmod\types\houses.ini`) | `0x4567ED: cmp eax,0x37` / `jae` — odrzuca htype 55, 56, 57 (w tym chatę smolarza) |
| **gra przyjmuje w mapie `tradeagreement` dowolne numery dóbr** (brak porównań z numerem dobra; jedyna granica w kodzie = maks. 60 umów na plemię, `0x3C`) | `FUN_0041CB6C` → `FUN_0041CAAC` (5 liczb zapisanych surowo, format `tradeagreement %d %d %d %d %d`) |
| **gra rozwiązuje dobro w `addgoods` po nazwie**; nazwa dobra 66 działa (patch `0x0005FAF7`: `0x35A0 → 0x3670`), 67+ jeszcze nie | `FUN_0041D290` (0x61676f64) → `FUN_0040B006` (limit `0x35A0`) |

**Wniosek (17.12.2026):** **edytor NIE jest bramką dla testu handlu.** Do testu handlu
dobra 56..66 wystarczą: (a) **S2a w grze** (parser `logicgood 0x415149`, tabela
`.rdata 0x4F6590`, pętle UI `0x4AA4AB`/`0x4AA58B`), (b) mapa testowa z
`tradeagreement` (może być zapisana skryptem) i `addgoods "<nazwa>" <ilość>`.
Etap D (dokończenie edytora) to **kolejny pakiet**, nie warunek testów.
**Precyzja:** „parser mapy przyjmuje numer dobra" ≠ „barter się wykonuje" — wykonanie
handlu wymaga, by dobro było `logicgood` w `vehicletypes.ini` (S2a) i miało slot
ładunku (S2/S2a).

### 3c.1. D-f — budynki 55..126 w edytorach (WDROŻONE 26.12.2026)

Nakładka edytora `EtapD.dll` + `launcher_editor.exe` (tylko edytory; gra nadal
przez `modlauncher.exe`) obsługuje budynki/dobra 0..126. Generator
`.ai/scripts/gen_editor_df.py` (`--verify` OK) buduje **343 wpisy**
`etapd/src/patches.h`:

- aktor: stride `0x4A80→0x7430`, pula `0x5D200/0x5D204→0x913C0/0x913C4`,
  osie/formy domu (`0x2820→0x4A80`, `0x3126→0x5F56`, `0x2808→0x4A68`,
  `0x310E→0x5F3E`);
- plemię: rekord `0x1AE08→0x282F0`, koniec puli `0x468D50→0x697B60`,
  `allowhouse 0x515C→0x1AE08`, `needforhouse 0x5B24→0x1AE87`, per-house
  `0x14B38/0x14B3C/0x14B40/0x14C08→0x1B87F/0x1B883/0x1B887/0x1B94F`;
- `house_type`: pula `0x151BC→0x30BDC`, `revmap`/`prodmap` jako mapy bajtowe
  127 z odczytami przez stuby `movsx` w cave `0x4DE800/0x4DE810/0x4DE820/0x4DE828`;
- parser `houses.ini`: ramka/tablica `0x108→0x1FC`, `rep stosd→stosb`,
  zapisy bajtowe map, guardy `0x37/0x42` → `0x7F/0x7E` (poza `0x456B1D`);
- `humanjobexperiencetypes.ini`: per-job 56→127 rekordów (`0x47B060`
  `0x9A0→0x15D4`; naprawia OOB `0x47B2BB`);
- finalne wpisy Etap D: `0x41DF9C→0x7E`, `0x41EDF4→0x7E`, `0x40A648→0x7F`.

`EtapD.dll` 82 944 B SHA `7D4729FC18E01E5651AAE8796996C11B80FBD7A92AC9A2ACB090DFC8B4A42CD2`;
`launcher_editor.exe` SHA `0F6BE94F3529219153D117F831619CA93C48B3BC2B371DD19E83E8EABABACCB0`
(przebudowa 26.12 z `etapd/build.bat`; backup `G:\Games\CnMod-backups\EtapD_launcher_20261226-200240\`,
wcześniej `EtapD_D-f_20261224-094709`). Źródła `etapd/` są w repo; uruchamianie edytorów:
`edytor.bat` (menu 1/2 lub `podstawowy`/`remik`) albo `launcher_editor.exe` (bez argumentu
domyślnie `Edytor podstawowy.exe`, nie gra; `EtapD` nigdy w grze). `logs/etapd.log`:
`patches applied: 343/343 ok`. Test: oba edytory widzą "Chata smolarza" i
„Studnia EtapC” (lista 38 pozycji), zapis `sethouse` po nazwie i ponowne
otwarcie OK. Dane poza gitem: przywrócone `Data\Edit` (brak `pal.pcx` = CRT
abort, nie błąd patchy), nowy `Data\text\pol\strings\gameobjects\houses.ini`
(kopia CN — naprawia crash Remika `0x425F84` przy braku nazw domów 55..57),
dopisane 3 `[GfxHouse]` w `EdytorByRemik\ejkfhsnkjehbhouses.ini`.
Szczegóły: [`HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md`](HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md)
i [`HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md`](HANDOFF-2026-12-26-URUCHAMIACZ-EDYTORA.md)
(uruchamiacz `edytor.bat` + bezpieczny `launcher_editor.exe`, źródła `etapd/` w repo).

### 3c.2. D-a — identyfikatory dóbr 0..126 w edytorach (WDROŻONE 26.12.2026)

6 nowych wpisów dodanych do `.ai/scripts/gen_editor_df.py` / `etapd/src/patches.h`
(343 → **349**, `--verify` OK; sekcje `.text` obu edytorów są bajt w bajt identyczne):

- **E1** `0x449D8B` (`0x108→0x1FC`, 4 B): `FUN_00449D5B` (`goodgraphics.ini`) — tablica ikon `DAT_00513EE8` 66 → 127 dwordów;
- **E1b** `0x43CAB2` (`0x42→0x7F`, 1 B): `FUN_0043C663` case `0xA` — guard odczytu ikon (bez tego NULL-deref dla dóbr 66..126);
- **E2** `0x449E4B` (`0x42→0x7F`, 1 B): `FUN_00449D5B` — guard `logicgood` 0..126;
- **E3a** `0x47AAC4` (`0x35A0→0x6730`, 4 B): `FUN_0047AA94` (`goodtypes.ini`) — alokacja + `memset` `DAT_005581A0` 127 × `0xD0`;
- **E3b** `0x47AB55` (`0x42→0x7F`, 1 B): `FUN_0047AA94` — guard id dobra 1..126;
- **E4** `0x455E78` (`0x35A0→0x6730`, 4 B): `FUN_00455E54` — rozwiązywacz nazwa→id dobra (127 rekordów).

Świadomie pominięte: `0x474310` (`landscapetypes` 88×`0x9C`), `0x4A130A` (kolizja `this+0x71C` / `allowgood` 66 B), `0x48AB1C` (bufor 66 + pojazd `0x54C`), `0x48AD2F`, `0x4A54F6`, `0x47B98E` (wymaga cave `tag>=2`), `0x47B016`.
`EtapD.dll` 83 456 B SHA `54791AF856611F09EA3825CCE8BBADA4E45AFCA13290F34420C0CCD26F9075FA`,
backup `G:\Games\CnMod-backups\EtapD_D-a_20261226-205104\`. Test żywego RAM obu edytorów
(`edytor.bat podstawowy` PID 15812 i `remik` PID 8948): `349/349 ok`, `goodtypes` parsuje
`coal` (66), `tar` (67), `test68..70` (68..70), `goodgraphics` ładuje `slots[66]=92`.
Szczegóły: [`HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md`](HANDOFF-2026-12-26-D-a-IDENTYFIKATORY-DOBR.md).

### 3c.3. D-b (zamknięcie) + D-c (pojazdy 0..126) + D-d (`tradeagreement` 1..126) — WDROŻONE 26.12.2026

- **D-b:** już pokryte przez D-f (`0x456B1D` celowe `0x42`: `66×12=0x318`, max w `houses.ini` = 51).
- **D-c (28 wpisów, cave `0x4DE840..0x4DE8C7`):** `vehicletype` `revmap` bajtowa 127 B (E5/E5b/E6c..f),
  flagi 67..126 w martwej strefie `+0xF7..+0x132` (E6a/b, E7/E7b), E9 etykiety ładunku z guardem 66 w `local_39c`.
- **D-d (2 wpisy):** `0x430CF0`/`0x430CFC` `0x37→0x7E` (`tradeagreement` 1..126).

`etapd/src/patches.h`: 349 → **379 wpisów** (`gen_editor_df.py --verify` OK); `EtapD.dll` 86 016 B
SHA `FE60A065924DC79AEAF2A64560B4730FDB48B9C381778AB149B7252425F0D96C`, backup
`G:\Games\CnMod-backups\EtapD_D-cd_20261226-210406\`. Test żywego RAM obu edytorów (PID 21000/19304):
`379/379 ok`, `vt 1..4,6` `slots=64`, `f66=1`, `f67..70=[1,1,1,1]`, `rev[66..70]=59..63`,
`0x430CF0/CFC = 83fa7e/83f87e`, regresja D-a OK. W Etapie D zostało tylko pełne **D-e**.
Szczegóły: [`HANDOFF-2026-12-26-D-b-D-c-D-d-MAGAZYNY-POJAZDY-HANDEL.md`](HANDOFF-2026-12-26-D-b-D-c-D-d-MAGAZYNY-POJAZDY-HANDEL.md).

### 3c.4. Nazwy dóbr 71..126 w `goods.ini` — crash list dóbr edytora (NAPRAWIONE 27.12.2026)

**Objaw:** otwarcie `Warunki zwycięstwa` (DLG159, toolbar `0x8013`) crashowało w
`USER32.dll+0x77745` (`mov ax, word ptr [esi]`, `0xC0000005` / `0xC000041D`).
**Przyczyna:** D-f podniósł pętle wypełniania combo dóbr `FUN_0041DF50`/`FUN_0041ED90`
(`0x41DF9C`/`0x41EDF4` `0x37→0x7E`, 127 pozycji), a `goods.ini` miał nazwy tylko **0..70**
(71 par). Dla dobra 71 `FUN_0040B690(good,2)` zwracało NULL, a `FUN_00413310` wołało
`CB_ADDSTRING (0x143)` z NULL. Edytor (inaczej niż gra) nie ma strażnika `GetGoodString`.
**Naprawa (dane, bez zmian DLL/EXE):** `goods.ini` + pary `stringn`/`string` 71..126 =
`"Dobra N"` (`ensure_goods_names.py --write --from 71 --to 126`); 3382 → **5815 B**,
nagłówek `0x91→0x101`, 127 par, cp1250/CRLF/BOM-free; backup
`goods.ini.bak_goodsname_20261227_125108` + kopia w `G:\Games\CnMod-backups\goods-20261227-125108\`.
**Weryfikacja w żywym edytorze:** `Warunki zwycięstwa` (5 combo ×127, `Węgiel` pod `[66]`,
wybór 66 + OK bez crashu), po dodaniu gracza AI (`Właściwości graczy`, `ai player`) aktywne
`Trybuty dla graczy` (4 combo ×127) i `Definiowanie ofert handlowych` (5 combo ×127) —
wszędzie `Węgiel` pod `[66]`; `verify_goods_text_ids --max-good 126 --require-upto 126` OK,
`ini_normalize` 0 zmian. Węgla **nie ma** w liście zbieracza (DLG151) — to zamierzone;
budynek `Chata smolarza` jest na liście budynków (D-f).
Szczegóły: [`HANDOFF-2026-12-27-NAZWY-DOBR-EDYTOR-KOMBO.md`](HANDOFF-2026-12-27-NAZWY-DOBR-EDYTOR-KOMBO.md).

### 3c.5. Lsc — sterta węgla w oknie „Wstawianie elementów otoczenia” (WDROŻONE 28.12.2026)

**Cel:** umożliwić postawienie sterty węgla (`coal pile 01`, LogicType 88) w edytorze map
w oknie `Wstawianie elementów otoczenia` (DLG 135, `0x8022`).
**Dwie przyczyny (dowody w [`HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md`](HANDOFF-2026-12-28-LSC-STERTA-WEGLA-EDYTOR.md)):**
1. **Dane palety:** `random_groups_landscapes_edit_external.cif` (obie kopie:
   `Data\Edit\randomgroups\` i `Data\randomgroups\`) nie miały grupy `Coal` z pozycjami
   `coal pile 01` 1..5. Naprawa: `.ai/scripts/add_coal_pile.py` (dry-run/`--write`, idempotentny)
   — 9 linii body, nagłówek `0x627→0x630`, oba pliki **45 004 B**, MD5
   `D7F656E4D2637FA8655B997B7073695F`; backupy `*.bak_coalpalette_20261227_232944`.
2. **Kod edytora:** `FUN_004742df` alokował/memsetował `landscapetypes` (`DAT_005542a0`,
   rekord `0x9C` B) tylko na **88 rekordów** (`0x35A0`), init/guard parsera `0x58`;
   modowe sterty LT 88..90 (`coal`/`textile`/`saltpeter`) nie były ładowane. 3 wpisy
   w `gen_editor_df.py` → `patches.h` (**379→382**, `--verify` OK):
   `0x474311` `0x35A0→0x4D64` (127×`0x9C`), `0x47432D` `0x58→0x7F`,
   `0x4743F6` `0x58→0x7F`.
**Build/stan:** `EtapD.dll` 86 528 B SHA `4921A340…A96E46`, `launcher_editor.exe`
44 544 B SHA `0D76D46A…C030B9`; backup `EtapD_Lsc_20261228-213013\`; `logs/etapd.log`
`382/382 ok`.
**Test żywy (`Edytor podstawowy.exe`):** tabela 127 rekordów — rekord 88 `coal`
(`land=1 water=0 every=0 maxval=6 actions=2 flags=0x18`); paleta z filtrem `Goods`/`All Groups`
ma 68 pozycji, wybór rekordu 194 = `Coal`, klik mapy w (350,850) rysuje stertę; pełny zapis
`0xE104` → `coal_persist_out.c2m` 137 834 B (baseline bez sterty 137 819 B), po ponownym
otwarciu sterta widoczna; `crash.txt` 0 B. Kontrola: nowy DLL + stara paleta = 67 pozycji;
stary DLL + stara paleta = 67. Wcześniejsza „anomalia zapisu 12 639 B” (`0xE103` na `.c2m`)
niezależna od Lsc (ten sam SHA na starym i nowym DLL; pełny zapis to `0xE104` → para `.c2m`+`.c2e`).
**Poza zakresem:** `DAT_005582b8`/`FUN_0047b958` (mapa odwrotna stert, pętla `0x38` = 56)
oraz ewentualne wpisy palety dla `textile`/`saltpeter` (LT 89/90); pełne **D-e** — patrz §3c.6.

### 3c.6. D-e — pełne `tribetypes.ini`: zawody 0..56, dobra 0..126 (WDROŻONE 29.12.2026)

**Cel:** edytory map mają przyjmować i zachowywać pełny zakres `tribetypes.ini`
(zawód 56 „Smolarz”, dobra 66..126, budynki 0..126 z D-f).
**Zmiany (203 wpisy w `gen_editor_df.py` / `patches.h`, 382→585, `--verify` OK):**
- **Rekord plemienia** `0x282F0→0x2A280` (pula `0x697B60→0x6EA900`, dword stride
  `0x6B82→0xA8A0`), ogon po starym `0x282F0`: `allowjob` 57 B (`0x282F0`),
  `allowgood` 127 B (`0x2832C`), `allowequip` 127 B (`0x283AC`), `allowvehicle` 7 B
  (`0x2842C`), `needforjob` 57×`0x14` (`0x28434`), `needforgood` 127×`0x14` (`0x288A8`),
  `needforequip` 127×`0x14` (`0x29294`), `trainforgood` 127×4 (`0x29C80`),
  `prodmap` 127×8 (`0x29E7C`); `setatomic` init `0x1420→0x147C` (57×`0x5C` dwordów).
  Pola domu z D-f (`0x1AE08/*`, per-house `0x1B87F...`) bez zmian.
- **Aktor** `0x7430→0xC790` (pula `0x913C0/0x913C4→0xF9740/0xF9744`, dword stride
  `0x12A0→0x31E4`, limit 4× `0x12A00→0x31E40`, koniec pętli 20× `0x185EA→0x3F73A`);
  tablice na ogonie: `jobs B 0x7430`, `goods A 0x8906`, `goods A2 0x9DDC`,
  `goods B 0xB2B2` (42 wiersze × `0x7F`). Osie domów D-f bez zmian.
- **Parser `FUN_0045FE97` i konsumenci** (`FUN_0046345A`, ctor `FUN_004628DC`,
  `FUN_00463323`, `FUN_00456CEF`, `FUN_004586C1`, `FUN_0047BEF6` i pętle
  `0x42D...`/`0x463...`/`0x47B...`/`0x47C...`/`0x492...`/`0x4A1...`):
  granice zawodów `0x38→0x39`, dóbr `0x42→0x7F`, `jobEnablesEquipment item`
  `0x37→0x38`, `0x45E168` `0x42→0x43` (`stan[]` 1..66, bez 67+), bazy
  `0x1278/0x1D4C/0x3C78/0x948→0x8906/0x9DDC/0xB2B2/0x7430`.
- **Celowo bez zmian:** `FUN_004A112B` (`0x4A130A`/`0x4A137D` — pętla dóbr 0..65,
  bufor 66 wpisów `this+0x71C`; 127 byłoby OOB); `DAT_005582b8`/`FUN_0047b958`
  (mapa odwrotna stert, Lsc).
**Build/stan:** `EtapD.dll` 93 696 B SHA `88A837ED…901B`, `launcher_editor.exe`
44 544 B SHA `CF17AE9B…DE81`; backup `EtapD_De_20261228-231526\`;
`logs/etapd.log` `585/585 ok` w obu edytorach; `crash.txt` 0 B.
**Test żywy:** RAM `Edytor podstawowy.exe` (`CN.PLMOD\tribetypes12\tribetypes.ini`):
plemiona 1..4 mają `allowjob[56]=1`, `allowgood[66]=1`, `allowhouse[57]=1`,
`allowvehicle[6]=1`, `needforjob[56]=[10,1,8,0,0]`; zawód 56: `goodList=[66]`,
`jobDefaultGood=66`, `trainforjob[56]=10`, `prodmap[66]=(56,57)`, `setatomic[56]` =
`0x4C/0x4C/0x2F/0x33/0x58`. Otwarcie mapy `coal_persist_out.c2m` (regresja Lsc) OK,
pula aktorów co `0xC790`. Test użytkownika: „przetestowałem i działało” — ZALICZONY.
**Poza zakresem:** `FUN_004A112B` (bufor 66→127) i `DAT_005582b8`/`FUN_0047b958`.
Szczegóły: [`HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md`](HANDOFF-2026-12-29-D-e-PLEMIE-ZAWODY.md).

---

## 4. Zweryfikowane miejsca limitu (disasm, 23.11.2026)

Punkty potwierdzone instrukcjami (nie zgadywanką). Stan: `patches_ext.h` = **889 wpisów**
(773 → 786 po etapie S1, 786 → 790 po S1b, 790 → 889 po S3-B1: 32 miejsca + 68 chunków
code cave `0x4F241C..0x4F263A`).
W tabeli podany jest **adres bajtu natychmiastowej** (imm) — instrukcję zawsze poprzedza o 1–3 B.

| VA (imm) | instrukcja | co ogranicza | stan |
|---|---|---|---|
| `0x414F19` | `push 0x42` | wypełnienie `revmap[]` (-1) w rekordzie **vehicletype** (`0x511310`, stride `0x1DC`), tablica `+0x78` → 66 wpisów | nietknięty (S2) |
| `0x415443` | `push 0x42` | wypełnienie `revmap[]` (-1) w rekordzie **house_type** (`0x5113A0`, stride `0x624`), tablica `+0x37C` → 66 wpisów | **S1: `0x7F` (127)** |
| `0x41544F` | `rep stosd` | to samo wypełnianie (dwordy) | **S1: `rep stosb` (bajty)** |
| `0x41575F` | `cmp [esi+0x60],0x43` | liczba wpisów `logicstock` (67 → ostatni pisałby w `revmap`) | **S1: `0x42` (przywrócone)** |
| `0x41578E` | `cmp edi,0x43` | indeks dobra w `logicstock` (maks 67) | **S1: `0x7E` (maks 126)** |
| `0x4157B1` | `mov [esi+edi*4+0x37C], eax` | zapis `revmap[good] = slot` (indeks 66 → `+0x484`) | **S1: zapis bajtowy `al`** |
| `0x415849` | `mov [esi+eax*4+0x4D8], ecx` | zapis `prodmap[good] = indeks produkcji`; indeks 66 → `+0x5E0` (kolizja z flagą) | **S1: zapis bajtowy `cl`** |
| `0x41CA21`, `0x41CA65` | `mov eax,[base+idx*4+0x37C]` | odczyt `revmap` (flagi slotu budynku / zapytanie o dobro) | **S1: `call` do stuba `movsx`** |
| `0x431F4A` | `mov eax,[base+idx*4+0x37C]` | odczyt `revmap` w bramce `FUN_00431F37` | **S1: `call` do stuba `movsx`** |
| `0x431F6F` | `mov eax,[ecx+0x3C0]` | hardkodowany odczyt `revmap[17]` dla dobra 20 (dobra specjalne 18..22) | **S1b: `call` do stuba `movsx` (`+0x38D`)** |
| `0x431F77` | `mov eax,[ecx+0x3BC]` | hardkodowany odczyt `revmap[16]` dla dóbr 18/19/21/22 | **S1b: `call` do stuba `movsx` (`+0x38C`)** |
| `0x412B98` | `cmp ecx,0x37` / `jle` | rejestracja landscape type'ów: pętla po `good_types` (`0x511420`, stride `0xD0`) → dobra **0..55** | nietknięty (S4) |
| `0x415149` | `cmp eax,0x37` / `jg` | parser `logicgood`: flaga „dopuszczone dobro" w rekordzie **pojazdu** (`esi+0x2C`) → dobra **1..55** | nietknięty (S2) |
| `0x4AA443` | `cmp [ebp-8],0x62` | pętla po grupach tabeli dóbr handlowych (`.rdata` `0x4F6590`, 7 × 14 = 98 miejsc, dobra 1..55) | nietknięty (S2) |
| `0x4AA4AB` | `cmp edi,0x37` | pętla po flagach `vehicletype+0x2C` (dobra 1..55) | nietknięty (S2) |
| `0x433E13` | `push 0x42` | bilans stanów: 66 iteracji po `unit+0x328` (liczniki produkcji) | nietknięty (S3-B2) |
| `0x433E36` | `push 0x42` | 66 iteracji po `unit+0x430` (liczniki zużycia) | nietknięty (S3-B2) |
| `0x438B95` | `push 0x42` | tablica 66 wpisów w rekordzie budynku (`esi+1`) | nietknięty |
| `0x4568DF`, `0x456908` | `push 0x42` | pętla po 66 wpisach tablicy (krok `0x50`) w strukturze jednostki | nietknięty |
| `0x456D18` | `push 0x42` | 66 wpisów listy dóbr jednostki (krok 8 B) | nietknięty |
| `0x457486` | `push 0x42` | 66 wpisów flag dóbr (krok 8 B) | nietknięty |
| `0x467939` | `cmp [ebp-8],0x37` / `jle` | **AI tragarza (druga funkcja)**: pętla 0..55 | nietknięty (S4) |

> **Uwaga do planu Phase 2:** stary plan wskazywał „Carrier AI `0x467617`". W obecnym obrazie
> pętla `0x37` w AI tragarza jest pod **`0x467939`**; `0x467608` to *inna* pętla (już zpatchowana
> `0x37`→`0x43`, wpis `0x00067608`).

### 4.1. Granice już podniesione do `0x43` (przykłady z 44 wpisów jednobajtowych)

`0x4319E1`, `0x431A92`, `0x43194E` (odczyt ilości dobra), `0x431F84`, `0x431FAB`, `0x431FD2`
(helper/setter `revmap`), `0x497D63` (lista dóbr magazynu), `0x44B279`, `0x42C93E`, `0x4B52F`
(statusy i skan slotów), `0x4C6BF7`, `0x4AC6E9` (panele UI), `0x7E7D0`, `0x8A254` (ikony/loader),
`0x467608` (AI tragarza: instrukcja `0x467605`, `cmp [ebp-8],0x37`→`0x43`, pętla 0..66),
`0x45FAF7` (instrukcja `0x45FAF7`: `cmp [ebp-4],0x35A0`→`0x3670` — pętla po rekordach
`good_types` krokiem `0xD0`: **55 → 66 rekordów**, czyli dobra 0..65),
`0x46D386` (instrukcja `0x46D386`: `cmp [ebp-4],0x37`→`0x42` — planista transportu gałąź 2,
dobra 1..66), **`0x45FD14`** (instrukcja `0x45FD11`: `cmp [ebp-4],0x2CB0`→`0x35A0` — planista
HQ 55→66, dodany 23.11).

### 4.2. Granice `0x42` przywrócone świadomie (nie wolno ich ruszać)

| wpis | adres w obrazie | powód |
|---|---|---|
| `0x0005FD04` | imm `0x45FD04` (instrukcja `0x45FCFE`: `cmp [ebp-0x2A0],0x42` / `je`) | `0x45FC5A` ma dwie równoległe tablice 66 dword na stosie — przy `0x43` `array1[66]` nadpisuje `array2[0]`, a `array2[66]` pole struktury `+0x214` (poprawka 10.11). **Potwierdzone 26.11 (P-B):** tablic nie powiększamy, więc guard zostaje na `0x42` |
| `0x000BC03B` | imm `0x4BC03B` (instrukcja `0x4BC039`: `cmp edi,0x42` / `je`) | fałszywy traf: łańcuch równości id, nie limit pętli (10.11) |
| `0x000A7333`, `0x000A7434`, `0x000A7EF7`, `0x000A7FB3` | panel magazynu | filtr `good <= 0x42` (1..66) — tu `0x42` jest **pożądany** |
| `0x000A8501` | panel HQ | filtr listy max surowców `good <= 0x42` — **pożądany** |
| `0x0006D386` | instrukcja `0x46D386` (imm `0x46D389`) | planista transportu gałąź 2: `0x37`→`0x42` (1..66) — **pożądany** |

### 4.3. Fałszywe trafienia `0x42` (NIE są limitami dóbr)

Audyt wykrywa też `0x42` jako zwykłą stałą: `0x4A1C08` (wybór zakładki UI 0x40/0x41/0x42),
`0x4ACD2E` (id panelu), `0x4D8956`, `0x4DCF13` (UI), `0x42B1xx` (bajty danych, nie kod).
**Nie patchować na ślepo** — każde trafienie trzeba potwierdzić kontekstem (§7).

### 4.4. Audyt S4 (12.12.2026) — pętla `0x37` to nie jedna granica

Dowody z disasm (pełne fragmenty: [`HANDOFF-2026-12-12-S4-AUDYT-TOOLKIT-M0.md`](HANDOFF-2026-12-12-S4-AUDYT-TOOLKIT-M0.md) §2):

| fakt | adres / wartość | znaczenie |
|---|---|---|
| `0x412B98` wypełnia `0x510C60[landscapetype] = indeks rekordu goodtype` | tabela 176 dwordów, zerowana `0x2C0` B | mapa zwraca **ID dobra**, nie slot; pojemność tabeli nie jest limitem |
| czytelnicy `0x510C60` | **15 miejsc** (`0x41B288`, `0x41B2B0`, `0x41B500`, `0x435CF4`, `0x436286`, `0x43B758`, `0x43BB4B`, `0x44740C`, `0x44741E`, `0x452CB4`, `0x462CEE`, `0x4BD28F`, `0x4310F8`, `0x412B8B`) | część indeksuje tablice per-dobro (np. `0x41B2BA`, `0x44742B`) — przed podniesieniem pętli trzeba sprawdzić każdy rozmiar |
| konstruktor budynku `FUN_00430FDA` | `sub esp,0x108` (66 dwordów), `cmp ebx,0x42`, 3 × `lea [ebp…-0x108]` | lokalna tablica ilości per dobro; powiększenie = ramka `0x108→0x1FC`, 3 `lea`, pętla `0x42→0x7F` |
| zerowanie lokalnej tablicy `FUN_00452C34` | `push 0x108`; **1 caller** (`0x4310DC`) | zerowanie trzeba zmienić razem z ramką (`0x108→0x1FC`) |
| `good_types` (baza `0x511420`) | alloc `0x35A0 → 0x6730` (127 rekordów), memset całości, zapis `type*0xD0` | warstwa typów dóbr **nie blokuje 127** |
| druga AI tragarza `FUN_00467617` | pętla `0..0x37`; woła `0x44B9AB → 0x44B9BD`, które czyta `vehicletype+0x78+good*4` (66 dwordów) | dla `good ≥ 56` odczyt poza tablicą — **nie podnosić przed S2** |

**Blokada danych (ważniejsza niż kod):** `landscapetype` nie jest unikalny —
drewno (5) i smoła (67) mają **tag 7**, a dobra 57–65 tag **1**.
Podniesienie pętli bez zmiany danych przemapowałoby tag 7 na smołę i zepsuło
drewno. Kolejność prac S4: **(1) unikalne `landscapetype` w danych, (2) pętla
`0x412B98`, (3) tablica konstruktora, (4) audyt 15 czytelników `0x510C60`,
(5) druga AI tragarza dopiero po S2.**

### 4.4a. Etap S4a — wdrożony 13.12.2026 (kod gotowy, test w grze pending)

Pełny opis: [`HANDOFF-2026-12-13-S4a-STOSY-DOBRA-67.md`](HANDOFF-2026-12-13-S4a-STOSY-DOBRA-67.md).
Tabela `etapa_gen/patches_ext.h`: **889 → 903 wpisów** (94 nowe); `EtapC.dll` 113 664 B,
SHA256 `357F4BC9…6B7858`; `cnmod_hook.dll` nietknięty.

| co | wartość docelowa | miejsca |
|---|---|---|
| rekord stosu dobra `0x512750` | `0x184 → 0x278` (spis 66 → **127** dwordów) | 66 × `imul`, 3 × `add`, `mov ebp`, `push` (memset rekordu) |
| pula stosów | `0x25E40 → 0x62800` (400 × `0x278`) | `0x4267AA` |
| `memset` spisu dobr | `0x108 → 0x1FC` | `0x4473BB` |
| 2 × stride w dwordach | `imul 0x61 → 0x9E` (imm8 nie mieści) | patch `E9` `0x41BC35` / `0x41BCB0` → cave `0x4F2650` / `0x4F2670` |
| mapa krajobrazu `0x510C60` | pętla 0..126, **tylko `tag >= 2`** | patch `E9` `0x412B89` (20 B) → cave `0x4F2680` (30 B) |
| ramka `FUN_00430FDA` | `sub esp 0x108 → 0x1FC`, 3 × `-0x1FC`, pętla `0x42 → 0x7F` | `0x430FDF`, `0x4310D1/120/185`, `0x4311B0` |
| `FUN_00452C34` (memset tablicy per dobro) | `push 0x108 → 0x1FC` | `0x452C3C` |

Dane (poza gitem, z backupami `*.bak_s4a_20261213_*`):
`goodtypes.ini` — 56→`landscapetype 89`, 64→`90`, 67→`91` (+ `landscapeTo* 91`);
`landscapetypes.cif` — typy 89/90/91 (kopia wzorca typu 88, `transition 3 <typ> 2 -1 <good>`);
`landscapes.cif` — sterty `textile/saltpeter/tar pile 01` (palety `goods_leather`/`goods_stone`/`goods_wood`, **zero nowych assetów**);
`landscape_good_map.ini` — `89 = 56`, `90 = 64`, `91 = 67`.

Skutek na mapie `0x510C60`: `map[88]=66`, `map[89]=56`, `map[90]=64`, `map[91]=67`
(wcześniej same tagi 88..91 = 0). Tagi 0/1 nie są nadpisywane (decyzja użytkownika 13.12);
`map[0]` zmienia się 51 → 0 (51 było artefaktem rekordu „bread” z `landscapetype 0`).

**Nadal otwarte:** test w grze S4a (§7 handoffu), **S3-B1** (`unit+0x21C`) — test pending,
**S2** (`vehicletype`), **S4b** (druga AI tragarza `0x467939`, zablokowana przez S2).

#### 4.4a.1. Zgodność zapisów po S4a — **migracja w `cnmod_hook`** (14.12.2026)

**Format zapisu puli stosów przechowuje stride rekordu w pliku** (blok `"agdx"`/`"ahax"`,
nagłówek 0x18 B = `[count, stride, …]`). Loader `FUN_00430d1b` (`0x430D1B`) czyta stride
**z pliku** i adresuje rekordy jako `baza + stride*index`; zapis `FUN_00430dd0` zapisuje
`this+0x08`. ⇒ **zmiana stride'u unieważnia stare zapisy** (ten sam mechanizm co dla puli
`unit`, `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md`).

Skutek S4a: zapisy z `0x184`/`0x188` wczytywały się pod starym offsetem, a kod gry czytał
rekordy pod `0x278` → śmieciowy indeks dziecka → crash `0x447333` (`ESI=0x7DD20EF0`;
`baza + 2621909*0x278`). Diagnoza i dowody: [`HANDOFF-2026-12-14-CRASH-SAVE-STOSY-S4A.md`](HANDOFF-2026-12-14-CRASH-SAVE-STOSY-S4A.md).

**Naprawa (logika wczytania → `cnmod_hook`, `EtapC` nietknięty):** hook `FUN_0042688a`
(`0x42688A`) — jeśli `this+0x08` ∈ {`0x184`, `0x188`}, rekordy są przenoszone na `i*0x278`
(prefiks + wyzerowany ogon — stary rekord jest prefiksem nowego), a `this+0x08` ustawiane
na `0x278` (następny zapis już w nowym formacie). Test: `.ai/scripts/test_save_migration.py`.

**Reguła na przyszłość:** każda zmiana **stride'u rekordu zapisywanego do pliku** unieważnia
wcześniejsze zapisy — trzeba albo napisać migrację (jak wyżej), albo wersjonować format.

#### 4.4a.2. Wycofanie dobra testowego 67 (smoła/tar) — 14.12.2026

Dobro 67 (`tar`) było **dobrem testowym** (sesja 02–06.12, oznaczenia „TEST N") i zostało
**wycofane z moda** na życzenie użytkownika („przywrócić węgiel zamiast smoły").
Pełny opis: [`HANDOFF-2026-12-14-WYCOFANIE-SMOLY-PRZYWRACENIE-WEGLA.md`](HANDOFF-2026-12-14-WYCOFANIE-SMOLY-PRZYWRACENIE-WEGLA.md).

| co | przed | po |
|---|---|---|
| `goodtypes.ini` typ 67 | `landscapetype 91` + `landscapeToHarvest/Pickup/Store 91`, `atomicForHarvesting 24` | **`landscapetype 1`**, bez pól harvestu (dobro martwe) |
| `landscapetypes.cif` | typ 91 (`tar`, `transition 3 91 2 -1 67`) | **brak** (zostają 89/90) |
| `landscapes.cif` | sterta `tar pile 01` (`LogicType 91`) | **brak** |
| `landscape_good_map.ini` | `91 = 67` | **brak** (zostaje `88 = 66`) |
| `houses.ini` (CN.PLMOD) | HQ `logicstock 67 150 1`; smolarz `logicproduction 67` + `logicstock 67 15 0` | **węgiel**: `logicstock 66 150 1`; smolarz `logicproduction 66` + `logicstock 66 15 0` |
| `tribetypes.ini` (CN.PLMOD) | `allowgood 67` ×5, `jobEnablesGood 56 67` ×5, `toProduceGoodNeedHouse 67 57` ×5 | **brak** (plik = bajt w bajt `CN.PLMOD2` z 20.10) |
| `goodcategories.ini` | `67 = 3` | **brak** (zostaje `66 = 3`) |
| `strings\gameobjects\goods.ini` | `stringn 67 "Smoła"` | **brak** (zostaje `stringn 66 "Węgiel"`) |

**Uwaga techniczna (ważne przy ponownym włączaniu dobra 67):** waniliowe
`landscapetype 7` dobra 67 **koliduje z drewnem** (good 5). Po S4a pętla mapy
(`cave 0x4F2680`) robi `map[landscapetype] = good` dla slotów 0..126 i tagów ≥ 2,
więc `landscapetype 7` ⇒ **`map[7] = 67` ⇒ sterty drewna oddawałyby smołę**.
Dlatego dobr 67 ma teraz `landscapetype 1` (tag „void", pomijany przez cave — wzorzec
dóbr waniliowych 57..63/65). Przy ponownym włączaniu dobra > 66 trzeba nadać mu
**unikalny tag ≥ 2** i utworzyć dla niego typ w `landscapetypes.cif` + stertę
w `landscapes.cif`.

**Kod Phase 2 (S4a, limit 126, rekord `0x278`) i hook migracji zapisów ZOSTAJĄ** —
są niezależne od dóbr testowych. `EtapC` nietknięty (903 wpisy).

Kontrola: `.ai/scripts/check_landscape_map.py` (mapa vs wanilia, kolizje tagów, typy/sterty
`.cif`, spójność UI, martwe dobra testowe, `houses.ini`).


---

## 5. Stan danych (13.12.2026)

- `Data/logic/goodtypes.ini`: 70 rekordów `[goodtype]`, **65 unikalnych `type`**, zakres 1..67.
  Duplikaty `type`: 27 (`beer`/`wine`), 49 (`cannon`/`ammunition`/`gunpowder`),
  59 (`iron ore`/`coal`), 60 (`gold ore`/`gems ore`). Brak 50 i 51.
  `type 66` = `coal`, `type 67` = `tar` (**w wanilii bez budynku produkującego**; w sesji
  02–03.12 nałożone **tymczasowe** dane testowe dla 67, poza commitem, z backupami
  `*.bak_test67_20261202-174859`).
  **13.12 (S4a):** `landscapetype` przemapowane na tagi unikalne —
  56 textile → **89**, 64 saltpeter → **90**, 67 tar → **91** (było 80/85/**7**, czyli
  kolizje z `cadaver_meat` / `chest_wooden` / `wood`); tar dostał też
  `landscapeToHarvest/Pickup/Store 91` + `atomicForHarvesting 24`.
  Backup: `goodtypes.ini.bak_s4a_20261213_230351`.
- `CN.PLMOD/types/houses.ini`: 57 bloków `[logichousetype]`, 408 `logicstock` (max good 66),
  66 `logicproduction` (max good 66). Znaczenie obu list:
  [`PRODUKCJA-WIELOTOWAROWA.md`](PRODUKCJA-WIELOTOWAROWA.md) §5.
- `CN.PLMOD/types/cnmx_goods.ini`: rejestr dóbr modowanych (`good`, `landscapetype`, `job`,
  `house`, `carry_type`, `carry_source`, `icon_fallback`) — patrz `HANDOFF-2026-11-01-REJESTR-DOBR-INI.md`.
- `CN.PLMOD/types/goodcategories.ini`: mapa `good → kategoria` (węgiel 66 → 3).
- Odtwórz stan: `python .ai\scripts\report_goods_pool.py`.

---

## 6. Jak dodać nowy surowiec o indeksie ≤ 66 (bez zmian w kodzie)

1. `Data/logic/goodtypes.ini`: nowy blok `[goodtype]` z `name`, `type <N>`, `landscapetype`,
   flagami `isInputGoodFlag` / `isProducedInHouseFlag` / `isProducedOnMapFlag`.
2. `CN.PLMOD/types/houses.ini`: w bloku producenta **konieczny slot wyjściowy**
   `logicstock <N> <maks> 0` (+ `logicstock <surowiec> <maks> 1` dla każdego wejścia
   z przepisu `productionInputGoods`); `logicproduction <N>` jest **opcjonalne** — dodaje
   pozycję do panelu produkcji, nie steruje produkcją (max 20). W bloku odbiorcy
   (HQ / magazyn / chata) `logicstock <N> <maks> 0`.
3. `CN.PLMOD/types/cnmx_goods.ini`: wpis `[modded_good]` (ikona, job, house, carry_type/carry_source).
4. `CN.PLMOD/types/goodcategories.ini`: `good <N> = <kategoria>` (opcjonalnie).
5. Grafika/sprite: `goodgraphics.cif` + `logicgood <N>` → paleta (`good_stone` itd.).
6. Zawód: `CN.PLMOD/tribetypes12/tribetypes.ini` → `jobDefaultGood <job> <N>` /
   `jobEnablesGood <job> <N>` (tylko gdy zawód ma wytwarzać to dobro).
7. Normalizacja danych: `python .ai\scripts\ini_normalize.py` → `plikow zmienionych 0`.
8. Test w grze + sprawdzenie logu: `logs/cnmod_hook.log` (sonda `[g431F37]`, `[stockWrite]`,
   `[fc5a]`), brak `logs/crash.txt`.

Uwagi: `jobDefaultGood 56 66` **nie wolno** zmieniać na `5` (odrzucona teoria `selgood`).
Wolne indeksy w danych to obecnie 50 i 51 (brak rekordów `goodtypes`) — ale przed użyciem
trzeba sprawdzić, czy nie są zajęte w `houses.ini`/`cnmx_goods.ini`.

---

## 7. Jak powiększyć limit do 67..126 (Phase 2) — plan i kryteria odbioru

Kolejność (każdy krok z osobnym testem; **nie robić wszystkiego naraz**):

| krok | co | kryterium odbioru |
|---|---|---|
| P1 | audyt: skrypt `.ai\scripts\audit_good_bounds.py` po każdym patchu | lista trafień 0x42/0x37/0x38 maleje, każde zmienione miejsce opisane w tym dokumencie |
| P2 | ~~`unit+0x21C` 66 → 127 dwordów (+ przesunięcie pól)~~ | **ZASTĄPIONE 02.12 (S3-B1):** ogon w zapasowych bajtach dwordów `stan[]`, stride `0xC58` bez zmian → save-safe. Kod gotowy, test w grze pending; szczegóły w [`PLAN-2026-11-29-S3B-TABELA-STATUSOW.md`](PLAN-2026-11-29-S3B-TABELA-STATUSOW.md) |
| P3 | ~~`house_type+0x37C` `revmap[]` 66 → 127~~ | **ZROBIONE 24.11 (S1)** — mapa bajtowa 127 bez zmiany layoutu; `prodmap` też bajtowa; kryterium: brak kolizji z `+0x484`/`+0x5E0` + test w grze |
| P3b | `vehicletype`: trzy tablice per-dobro (`+0x2C`, `+0x78`, `+0x184`) + tabela dóbr handlowych w `.rdata` | dobra 67..126 widoczne dla pojazdu; `logicgood` przyjmuje 67; pętla `0x37`/`0x62` podniesione |
| P4 | granice `0x43` → `0x7F` (~44 wpisy) | audyt: 0 z 44 pozostało na `0x43` tam, gdzie trzeba `0x7F` |
| P5 | pętle `0x37` → `0x7F` (`0x412B98`, `0x415149`, `0x467939`, kategoria `0x45CB72`/`0x45CC7B`) | krajobraz dobra 67 rejestrowany; `logicgood` pojazdu akceptuje 67; AI tragarza widzi 67..126 |

> **Aktualizacja 19.12.2026 (S2a/S2a-b):** `0x415149` (parser `logicgood`) i pętle UI
> panelu zakładek `0x4AA4AD`/`0x4AA58D` → `0x42` (1..66, **S2a**); `0x467939`
> (wyszukiwarka krajowa B `FUN_00467617`) → `0x42` (0..66, **S2a-b**; wyszukiwarka A
> `0x467608` miała `0x43` już od 23.11); free-barter: init listy `0x4CB6B5` +
> refresh msg 0x7EE `0x4CC0DE` → `0x42` (**S2a-b**). `0x412B98` → 0..126 (**S4a**).
> Zostały w P5 dla 67+: kategoria `0x45CB72`/`0x45CC7B` oraz podniesienie S2a/S2a-b
> do `0x7F` po wdrożeniu S2 (flagi/`lgps` poza rekordem).

> **Aktualizacja 13.12.2026 (S4a):** `0x412B98` **ZROBIONE** (code cave `0x4F2680`,
> 0..126, zapis tylko dla `tag >= 2`) po unikalnych `landscapetype` w danych
> (56→89, 64→90, 67→91; typy krajobrazu 89/90/91 dodane w `landscapetypes.cif`,
> sterty w `landscapes.cif`). Równolegle: rekord stosu `0x184 → 0x278` (spis 127 dwordów),
> pula `0x62800`, ramka `FUN_00430FDA` do `0x1FC` z pętlą `0x7F`.
> Tabela **903 wpisów**; **test w grze pending** (§4.4a + handoff 13.12).
> Do zrobienia w ramach P5: `0x467939` (druga AI tragarza) — **nadal zablokowane przez S2**.
> **Aktualizacja 12.12.2026:** P5 nie może być wykonane jako pierwsze.
> `0x412B98` wymaga najpierw unikalnych `landscapetype` w danych (drewno i smoła
> miały ten sam tag 7), a `0x467939` jest zablokowane przez S2 (`0x44B9BD` czyta
> `vehicletype+0x78+good*4`). Warunki i kolejność: §4.4.
| P6 | ~~tablica kandydatów `0x45FC5A` (2 × 66 → 2 × 127 dword) + guard~~ | **OBALONE 26.11 (P-B):** tablice A/B zostają 66 (trafień ≤ 66 slotów magazynu), guard `0x0005FD04` zostaje; zmieniona tylko granica zakresu `0x35A0` → `0x6720` |
| P7 | hooki `cnmod_hook`: offsety `unit+0x21C`, `+0x328`, `+0x430`, `revmap`, `REVMAP_COUNT` | logi sond nie pokazują OOB |
| P8 | dane: `goodtypes.ini` do 127 rekordów, `houses.ini` `logicstock`/`logicproduction` dla nowych dóbr | `ini_normalize.py` → 0 zmian |
| P9 | test w grze: zapis/wczytanie, produkcja, transport, HUD, magazyny, targ | brak `crash.txt`, wszystkie funkcje dla dobra 66 **i** nowego 67 |

Ryzyka (najważniejsze): **format zapisu** (P2/P3 zmieniają rozmiar rekordów → stare save'y),
kolejność P2/P3 (przesunięcia offsetów), hooki CNMX (`main.cpp`) ze sztywnymi offsetami,
brak testu na 127 dóbr (trzeba dodać tymczasowe dane testowe i je usunąć).
Ryzyko „`revmap` przy `+0x484`" **zniknęło po S1** — mapy są bajtowe 127, a wolny blok
`+0x3FB..+0x483` oddziela `revmap` od `logicproduction` (test: `test_phase2_s1_layout.py`).

Pełny starszy plan: `PHASE2-LIMIT-EXPANSION-PLAN.md` (uwaga: zawiera **błędny adres**
AI tragarza — poprawiony w §4 tego dokumentu).

**Plan aktualny (24.11.2026): [`PHASE2-REV2-PLAN.md`](PHASE2-REV2-PLAN.md)** — po inwentarzu
P1: twarde liczby odwołań (unit stride `0xC58` = 449, house `0x624` = 57), dwie mapy
w `house_type` (`revmap` i pominięte wcześniej `prodmap`), lista zapasów 66 slotów
(nie 15), warianty rozszerzenia z kosztem oraz etapy S1–S5 z kryteriami odbioru.

---

## 8. Narzędzia

| skrypt | co robi |
|---|---|
| `python .ai\scripts\audit_good_bounds.py` | audyt granic w `.text` po nałożeniu patchów: `0x42`/`0x43`/`0x37`/`0x38`, ile zpatchowanych; `--list` = lista, `--context` = 8 instrukcji kontekstu |
| `python .ai\scripts\phase2_inventory.py --samples` | inwentarz Phase 2: displacementy pól rekordów (`unit`, `house_type`) + stałe rozmiarów (`0xC58`, `0x624`, …) |
| `python .ai\scripts\phase2_maps.py` | mapy `good→indeks`: wypełniacze `push N`+`rep stos(d/b)`, odczyty/zapisy z rejestrem indeksu |
| `python .ai\scripts\phase2_imm_scan.py` | kompletność: czy tablice są adresowane przez `add reg, imm` |
| `python .ai\scripts\phase2_stride_forms.py` | formy odwołań do stałych rozmiaru rekordu (`imul/add/push/mov/cmp`) — triage fałszywych trafień |
| `python .ai\scripts\report_goods_pool.py` | stan puli dóbr w `goodtypes.ini` + `houses.ini` (duplikaty, luki, max indeks) |
| `python .ai\scripts\verify_patch_5fd14.py` | statyczna kontrola patcha `0x5FD14` w binarce (przed/po, kolizje) |
| `python .ai\scripts\check_hq55.py` | weryfikacja transportu węgla w logu (`logs/cnmod_hook.log`, ostatnia sesja) |
| `python .ai\scripts\gen_phase2_pb.py` | generator etapu P-B (8 lokacji: 7 × `0x43`→`0x7F` w akcesorach budynku + `0x5FD14` `0x35A0`→`0x6720`) + `--verify` (8/8 punktów kontrolnych) |
| `python .ai\scripts\gen_phase2_s1.py` | generator patchy S1 (13 wpisów) + kontrola bajtów względem surowego EXE + skan wskaźników na code cave; `--write` wstawia blok do `patches_ext.h`, `--verify` nakłada tabelę i sprawdza disasm |
| `python .ai\scripts\test_phase2_s1_layout.py` | test układu `house_type` po S1: symuluje parser (`logicstock`/`logicproduction`) na rekordzie `0x624` i sprawdza brak kolizji pól |

---

## 9. Zasady (nie łamać)

1. `0x7F` jako **indeks dobra** (np. `good = 127`) — zakazane. `0x7F` jako **górna granica strażnika** (`cmp good,0x7F; jge`) jest dozwolone od 26.11 (P-B) — przepuszcza 0..126.
2. `0x0005FD04` (guard `0x42`) — nie ruszać; **P-B 26.11 potwierdził**, że przy 66 slotach magazynu guard nie ucina realnego kandydata, więc nie ma potrzeby go zmieniać.
3. `revmap[]` w `house_type` — od 24.11 **127 wpisów jako mapa bajtowa** (`+0x37C`);
   strażnik `hook_gate_431f37` nadal istnieje (nie usuwać) — przy dobrach ≥ 66 robi
   uniwersalny skan `logicstock`, co jest teraz redundantne, ale bezpieczne.
4. `jobDefaultGood 56 66` — nie zmieniać na `5`.
5. Każda zmiana granicy = wpis w `etapa_gen/patches_ext.h` + test w grze + wpis w tym dokumencie.
6. **Blok `PHASE2-S1` w `patches_ext.h` jest ręczny** — generator `gen_engine_ext.py`
   go nie zawiera; regeneracja tabeli wymaga ponownego `--write` skryptu
   `gen_phase2_s1.py` (to samo dotyczy ręcznych wpisów z 23.11, np. `0x0005FD14`).

---

### 3c.7. D-v - pojazdy typ 1 „Wózek Ręczny” i typ 2 „Zaprzęg” w edytorze (WDROŻONE 29.12.2026)

Okno „Wstawianie pojazdów” (DLG 152) miało filtr `{3,5}` (Drakkar, Katapulta);
typy 1/2/4/6 były odrzucane w `FUN_0042CE1A` (wczesne `cmp/je` bez lookupu
jobgraphics) i w walidacji stawiania `FUN_0042CED2` (tylko 3/4 woda, 5 ląd z
footprintem). D-v wystawia **typ 1 (handcart)** i **typ 2 (`oxcart` — wóz z
wołem, jobgraphics paleta `oxcart`)**: 4 wpisy strony + 2 cave (`0xDE900` filtr
`{1,2,3,5}`, `0xDE920` stawianie teren==1 bez footprintu — `logicsize 0`).
Typ 6 „Wóz” celowo niewystawiony: duplikat name `oxcart` z typem 2 i stan
przejściowy (`logictransformvehicleType 2`). Zapis `setvehicle … "oxcart"`
identyczny z mapami CN.PLMAPS (loader `FUN_00455E0E` zwraca pierwsze trafienie
= typ 2). 599 wpisów `patches.h` (585→599); `EtapD.dll` 94 720 B. Test: stawianie
+ zapis + wczytanie mapy potwierdzone przez użytkownika. Nie dotyczy gry —
`EtapC`/`cnmod_hook` nietknięte. Szczegóły:
[`HANDOFF-2026-12-29-D-v-POJAZDY-TYP1-2.md`](HANDOFF-2026-12-29-D-v-POJAZDY-TYP1-2.md).

## 10. Powiązane

- [`HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md`](HANDOFF-2026-11-23-JOB24-PLANISTA-HQ-55.md) — §10: skrót zakresu (działa 1..66), dowód z logu.
- [`PHASE2-LIMIT-EXPANSION-PLAN.md`](PHASE2-LIMIT-EXPANSION-PLAN.md) — plan 66 → 127 (historyczny, z błędnym adresem AI tragarza).
- [`HANDOFF-2026-11-01-REJESTR-DOBR-INI.md`](HANDOFF-2026-11-01-REJESTR-DOBR-INI.md) — rejestr dóbr modowanych w INI, uzasadnienie limitu 66.
- [`RE-2026-11-16-CENSUS-DOBR.md`](RE-2026-11-16-CENSUS-DOBR.md) — limity `0x37`/`0x42` w kontekście (krajobraz, `revmap`, `vehicletypes`).
- [`jak-dodac-budynek-lub-surowiec.md`](jak-dodac-budynek-lub-surowiec.md) — procedura dodania dobra/budynku.
- [`../re/re_structures.md`](../re/re_structures.md) — offsety `house_type`, `unit`, `tribe`, `good_type`.
