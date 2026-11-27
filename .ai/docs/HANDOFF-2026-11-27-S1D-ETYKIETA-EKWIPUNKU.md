# HANDOFF 2026-11-27 — S1d: etykieta „Zmień Ekwipunek” na węglu (przyczyna i poprawka)

## 1. Objaw i decyzja

Użytkownik: na węglu (dobro 66) pojawia się **„Zmień Ekwipunek”**, a innych
surowców „nie można tak założyć” — traktuje to jako błąd. Wcześniejszy wniosek
(handoff S1c, 27.11) „to tylko komenda 0x53 »zanieś«, nie ekwipunek” był
niepełny: pomijał **mapowanie kodu akcji na tekst**, które daje właśnie
„Zmień Ekwipunek”.

Decyzja użytkownika (27.11): **usunąć akcję na węglu** (wariant rekomendowany),
zachować automatyczny transport do HQ. Świadomy koszt: znika ręczne polecenie
„zanieś” z kursora na węglu.

## 2. Przyczyna — łańcuch dowodowy

1. Hover na stertę/złoże węgla (klasa celu 6) → `0x435554` buduje akcję.
   Log `[cmd435554]`: `kod=0x1A op1=0x53 good1=66` — **7 wystąpień**
   (job 24 ×6, job 56 ×1), `[exit] cmd435554: calls=4332 log=241`.
2. `kod` = wartość zwracana przez `0x435554`, zapisywana do `[cursor+0x1C4]`
   (`0x4B9DB5`). Renderer etykiety (`0x4BA8D5`) robi `0x4E16AC(kod)`.
3. `0x4E16AC` to `getstring(sekcja 5, tab[ kod ])`:
   - tablica skoków `0x4E17C3`, wpis `0x1A` → `0x4E1747` → `push 0x15` (21),
   - kontrolnie bajty: `tab[0x1A]=0x4E1747`, `6a 15 eb 6e 6a 16`.
4. Sekcja 5 = `data\text\%s\strings\ingamegui\ingameguimisclogic.ini`
   (kolejność ładowania: pętla `0x4E1521` po tabeli nazw `0x50BD74`, wpisy do
   `0x569998`; sekcja 4 = `ingameguimiscwindow`, sekcja 5 = `ingameguimisclogic`).
   W `ingameguimisclogic` **id 21 = „Zmień ekwipunek”**
   (`.ai/tmp/ingameguimisclogic.cif.decoded.txt`).
5. Gałąź `0x435D06`–`0x435D12` wymaga `0x42DB76(unit, 66, 1) != 0`.
   Oryginał (`0x42DB7E`) czyta `unit + 0x1E0 + good` — tablicę **56 bajtów**
   (`memset(self+0x1E0, 0, 0x38)` @`0x44B1EB`, dobra 0..55).
   Dla 66 adres to `unit+0x222`, czyli 3. bajt `stan[1]` (wypełniany 0xC..0xE)
   → **zawsze 0**.
6. Nasz hook `hook_gate_42db76` (commit `d37c624`, 23.11) **wymuszał 1** dla
   każdego modowanego dobra ≥56. Log `[db76]`: **536 wywołań, wszystkie
   `caller=00435d10`**, `byte@1E0+good=0 -> 1`. Czyli to nasz hook czynił
   węgiel „specjalnym”; dla wanilii gałąź odpala się tylko dla dóbr wpisanych
   do tablicy 56 B (i wtedy etykieta też brzmi „Zmień ekwipunek” — to waniliowy
   tekst akcji podnoszenia dobra).
7. Okno 300 (`0x4C7260`) **nie** jest źródłem: pętla dóbr to 30..55
   (`cmp esi,0x37` @`0x4C742F`/`0x4C74CB`), więc węgla nie pokaże. Objaw to
   tooltip kursora (etykieta + nazwa obiektu).

**Wniosek:** objaw nie jest regresją S1/P-B. To skutek wymuszenia w
`hook_gate_42db76`; kod akcji `0x1A` jest w silniku wspólny dla
„podnieś/nieś dobro”, a jego waniliowy tekst to „Zmień ekwipunek”.

## 3. Zmiana (wdrożona w źródle)

`cnmod_hook/src/main.cpp` → `hook_gate_42db76`:

- wymuszenie `return 1` dla dóbr ≥56 **zostaje** dla pozostałych wołających,
- **wyjątek** dla dwóch miejsc budowy akcji kursora (oddajemy decyzję oryginałowi):
  - `0x435D0B` → adres powrotu **`0x435D10`** (obiekt na mapie: sterta/złoże),
  - `0x43629D` → adres powrotu **`0x4362A2`** (budynek: chata smolarza).
- log `[db76]` nadal działa i pokazuje wynik (`-> 1` albo `-> 0`).

Skutek: na węglu nie powstaje akcja `0x1A`, więc znika „Zmień Ekwipunek”.
Automatyczny transport (planista `0x45FC5A`, `[stockWrite] htype=57 → htype=1`)
nie korzysta z tej bramki i **nie jest zmieniony**.

## 4. Build

| Plik | Rozmiar | SHA256 |
|---|---|---|
| `cnmod_hook.dll` | **280 064 B** | `0093ED64FBBEB8FC7159930DD7D15B2D4C5A24ACDDF66CF185BCB8EC1666237D` |
| `EtapC.dll` (bez zmian) | 106 496 B | `2DB1DDBB1CEF3A17A8F7FE6A3DBF393BFF87794FB2E0ECBD110EBCD5E98CD4C3` |

- Kompilacja i link: `cnmod_hook\build.bat` → OK, kopia do roota OK.
- Kontrola binarna: w DLL występują po jednym wystąpieniu stałych `0x435D10`
  i `0x4362A2` (czyli wyjątki są w kodzie).
- `EtapC.dll` nietknięty (tabela patchy nadal **790** wpisów).
- Backup nowego builda: `G:\Games\CnMod-backups\cnmod_hook-20261127-2322-post-db76-fix.dll`.
  Uwaga: poprzedni build testowy (279 552 B, SHA `D5B937B9…`) **nie był**
  zarchiwizowany w `CnMod-backups`; najnowszy starszy backup to S1b
  (`279040 B`, SHA `E31DC982…`).

## 5. Test w grze — WYNIK 27.11 23:42 (ZALICZONY)

Sesja logu: linie **647429–840512** (nowy `[exit] cmd435554: calls=8541 log=401`),
`crash.txt` **0 B** (23:40:42), `logs/etapc.log` bez błędów. Użytkownik wczytał
**nowszy zapis** i potwierdził: „tragarz pracujący w HQ wynosi węgiel ze smolarni”.

| Kryterium | Wynik |
|---|---|
| `[cmd435554] ... kod=0x1A ... good1=66` | **0** (wcześniej 7) |
| `[cmd435554] ... good1=66` (jakikolwiek kod) | **0** |
| `[cmd435554] ... op1=0x16` (ekwipunek) | **0** |
| `[db76] ... caller=00435d10 ... -> 1` | **0** (wcześniej 536) |
| `[db76] ... caller=00435d10 ... -> 0` | **105** |
| `[stockWrite] htype=57 good=66 amount=-1` | **9** (zabrane z chaty) |
| `[stockWrite] htype=1 good=66 amount=1` | **11** (dowiezione do HQ) |
| `[act5] WYJSCIE job=24 ad0=66` | **9** |
| `[frames] ad4=66` | **34 476** |
| `[gate 4316F3 REVMap] htype=1 good=66` | **128** |

Łańcuch transportu bez zmian (przykłady z logu): `656516` `htype=1 +1` →
`662869`/`673038` `htype=57 −1` (chata `bldg=1cdaaf40`) → `674391`/`687788`
`htype=1 +1` (HQ `bldg=1cd88020`) → `657880`/`662454` `[act5] ad0=66`.

**Kontrola „przed/po” (nowe, mocne):** w **starej** sesji obiekty mapy
(`klasa=6`) dawały `kod=0x2 op1=0x4` **59 na 66** razy — tylko 7 linii (węgiel)
miało `kod=0x1A op1=0x53 good1=66`. Teraz węgiel daje
`kod=0x2 op1=0x4` (**40/40** linii `klasa=6`), czyli dokładnie to samo, co
pozostałe obiekty mapy w tej i poprzedniej sesji. Etykieta to
`ingameguimisclogic` id 2 = **„Odejdź”** (rekord akcji nie jest wypełniony,
stąd śmieć w `good1` — pole ma sens tylko przy `op1=0x53`).

Uwaga: w tej sesji nie ma **żadnego** `kod=0x1A` (także dla dóbr 0..55) — użytkownik
nie najeżdżał na inne surowce. To nie regresja: dla `good <= 55` gałąź `modded`
jest fałszywa i hook woła oryginał bez zmian (`IsModdedGood` + `good >= 56`).

## 6. Pułapka środowiskowa (ważne)

`Get-Process cncmd` pokazuje PID **18068**, ale to **nie gra** — to
`C:\Program Files\AMD\CNext\CNext\cncmd.exe` (AMD CNext). Wcześniejsze sesje
błędnie blokowały build „bo gra działa”. Gra to `CN.PLMOD.exe` (uruchamiana
przez `modlauncher.exe`).

## 7. Pliki

- `cnmod_hook/src/main.cpp` — `hook_gate_42db76` (wyjątek dla `0x435D10`/`0x4362A2`).
- `logs/cnmod_hook.log` — dowody `[cmd435554]`, `[db76]`, `[stockWrite]`.
- `.ai/tmp/ingameguimisclogic.cif.decoded.txt` — id 21 = „Zmień ekwipunek”.
- `.ai/docs/INDEX.md` — wpis tej sesji.
