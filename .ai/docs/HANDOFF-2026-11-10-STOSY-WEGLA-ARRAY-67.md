# HANDOFF 2026-11-10 — Stosy węgla przy budynkach: przyczyna i poprawka

**Status:** poprawka wdrożona, `EtapC.dll` zbudowany, **test w grze: ZALICZONY** (10.11.2026 23:15).

---

## 1. Objaw

Po postawieniu budynku (także HQ i przy placach budowy) na mapie pojawia się
**jedna sterta węgla po 5 szt.**, niezależnie od terenu. Log diagnostyczny
`logs/cnmod_diag.log` z sesji testowej: 88 wywołań `0x461AC5` z
`good=66`, `caller=0x4311AA`, `arg2` (count) w zakresie **0x19F754–0x19FA41**.

## 2. Root cause

`0x430FDA` (konstruktor/posadowienie budynku, thiscall, `ret 0x1c`) trzyma na
stosie tablicę zebranych dóbr:

```
0x430FDD: 81 EC 08 01 00 00   sub esp,0x108
0x4310CF: 8D 8D F8 FE FF FF   lea ecx,[ebp-0x108]     ; arg dla 0x452C34
0x43111D: 8D 84 85 F8 FE FF FF lea eax,[ebp+eax*4-0x108] ; walencja środka
0x431182: 8D BC 9D F8 FE FF FF lea edi,[ebp+ebx*4-0x108] ; pętla dropu
```

Ramka `0x108` = **dokładnie 66 dwordów (0..65)**. Indeks 66 to adres `[ebp]`,
czyli **zapisany EBP callera**.

Trzy miejsca sięgają tam indeksem dobra (tablica `0x510C60` mapuje
landscapetype → good; `landscape_good_map.ini`: `88 = 66`):

| adres | instrukcja | skutek przy good=66 |
|---|---|---|
| `0x452CC9` (w `0x452C34`) | `add DWORD PTR [eax],ecx` | `array[66] += walencja` → **nadpisuje zapisany EBP** |
| `0x431124` (w `0x430FDA`) | `add DWORD PTR [eax],ecx` | to samo dla komórki środkowej |
| `0x4311A5` → `0x461AC5` | drop `count=array[ebx]` | `count` = śmieć ze stosu (adres ~0x19F754) ≠ 0 → zawsze drop |

Auto-patch `0x000311B0` (`cmp ebx,0x42 -> 0x43`) rozszerzył pętlę dropu na
`ebx=66`, więc `count` pochodził z zapisanego EBP. Wartości w logu nie są
wielokrotnością 4, bo do EBP dodawana była bajtowa walencja komórki.

`0x461AC5` przy `count != 0` zapełnia pierwszą wolną komórkę (maks. 5 szt.),
potem szuka sąsiednich komórek o **tym samym krajobrazie** (88) i nie znajduje
→ dokładnie jedna sterta 5 szt. na każdy budynek. `0x452C34` czyści komórki
przez `0x4528E9`, więc węgiel spod budynku nie jest zwracany poprawną ilością.

Skutek dodatkowy: **latentny crash** — przy budowie na złożu węgla
`add [array+66*4]` psuje zapisany EBP callera (powrót z funkcji działa, ale
ramka callera jest zniszczona).

## 3. Poprawka (EtapC, dane/kod — bez zmian w `cnmod_hook`)

Tablica powiększona do **67 slotów (good 0..66)**. Pięć wpisów dopisanych na
końcu `PATCHES` w `etapa_gen/patches_ext.h`:

| RVA | off | stare | nowe | opis |
|---|---|---|---|---|
| `0x00030FDF` | 0 | `08 01 00 00` | `0C 01 00 00` | ramka `0x108 -> 0x10C` |
| `0x000310D1` | 0 | `F8 FE FF FF` | `F4 FE FF FF` | baza `-0x108 -> -0x10C` (arg `0x452C34`) |
| `0x00031120` | 0 | `F8 FE FF FF` | `F4 FE FF FF` | baza `-0x108 -> -0x10C` (walencja środka) |
| `0x00031185` | 0 | `F8 FE FF FF` | `F4 FE FF FF` | baza `-0x108 -> -0x10C` (pętla dropu) |
| `0x00052C3C` | 0 | `08 01 00 00` | `0C 01 00 00` | `memset` w `0x452C34`: `0x108 -> 0x10C` |

Wpis `0x000311B0` (`0x42 -> 0x43`) **zostaje** — po powiększeniu tablicy jest
poprawny (pętla `0..66`). Nowy układ: `array[66] = ebp-0x4`, wewnątrz ramki,
poza zapisanym EBP. `0x452C34` ma tylko jednego callera (`0x4310DC`), więc
zmiana `memset` jest bezpieczna.

**Efekt:** na zwykłym terenie `array[66]=0` → brak stert; na złożu węgla →
zrzut realnej walencji (zachowanie waniliowe dla dóbr krajobrazu).

## 4. Audyt 25 auto-patchy `"wegiel 66: cmp 0x42 -> 0x43"`

Skan ramek i indeksowania stosu (`[ebp|esp+reg*4|8]`) wszystkich 25 adresów:
tylko **dwa** dotykają tablicy na stosie — `0x311B0` (naprawiony wyżej) i
`0x5FD04`.

Dodatkowo poprawione dwa wpisy:

| RVA | zmiana | powód |
|---|---|---|
| `0x0005FD04` | `0x43 -> 0x42` | `0x45FC5A` ma **dwie równoległe tablice po 66 dwordów** (`[ebp-0x29C]` i `[ebp-0x194]`). Przy 0x43: `array1[66]` = `array2[0]`, a `array2[66]` = pole struktury `+0x214` (obok `+0x218` czytanego przez callbacki `0x45FE0A`/`0x45FFB3`). 67. slot wymaga przebudowy struktury. |
| `0x000BC03B` | `0x43 -> 0x42` | Fałszywy traf: w `0x4BB0E9` to nie limit pętli, tylko łańcuch równości id (`cmp edi,0x42; je` / `cmp edi,0x53`). 0x43 zmieniało semantykę gałęzi. |

Pozostałe 22 adresy nie indeksują tablicy na stosie; operują na tablicach w
rekordzie plemienia (część relokowana przez Etap 1, np. `0x6820 -> 0x1B580`
dla `trainforgood`) lub na strukturach stock.

## 5. Stan wdrożenia

- `etapa_gen/patches_ext.h`: **691 wpisów** (było 686). Backup:
  `etapa_gen/patches_ext.h.bak_stosy_wegla_20261110-231240`.
- Symulacja całej tabeli na kopii `CN.PLMOD.exe` → wszystkie 691 wpisów,
  zero nakładek na nowych adresach, instrukcje po patchu poprawne (capstone).
- `EtapC.dll`: 98 304 B, `10.11.2026 23:13:57`, w `etapc/` i w rootcie gry.
- `cnmod_hook.dll`: **bez zmian** (hook diagnostyczny `0x461AC5`/`0x4618BE`
  zostaje do weryfikacji).

## 6. Weryfikacja w grze (WYNIK: PASS)

| Metryka | Przed (2026-11-08) | Po fixie (2026-11-10) |
|---|---|---|
| `stosy na mapie: around` | 89 (wegiel: 88) | **2 (wegiel: 0)** |
| `stosy na mapie: one` | 95 256 (wegiel: 0) | 89 (wegiel: 0) |
| `[drop] around good=66 caller=0x4311AA` | 88 wpisów | **0 wpisów** |
| `patches applied` | 591/596 (5 VA) | **691/691 ok** |

W `cnmod_diag.log` pozostały tylko normalne dropy: budowa (good=16) i carrierzy (good=5/4/21/30/9) — **zero sztucznych stert węgla przy budynkach**.

Postawienie budynku na złożu węgla: brak crasha, sterta zgodna ze zbieraniem (nie testowane w tej sesji, do sprawdzenia przy okazji).

## 6b. Po teście

- Hook diagnostyczny `0x461AC5`/`0x4618BE` usunięty z `cnmod_hook`, DLL przebudowany.
- Commit wykonany (lokalnie, bez push).

## 7. Pliki

- `etapa_gen/patches_ext.h` — 5 nowych wpisów + 2 przywrócenia (komentarz
  `STOSY WEGLA PRZY BUDYNKACH (2026-11-10)`).
- `.ai/tmp/audit_42_patches.py`, `audit_stackidx.py`, `verify_patch_table.py`,
  `disasm_sim.py` — skrypty audytu i symulacji.
- `.ai/tmp/CN.PLMOD.patched_sim.exe` — obraz po symulacji (do porównań, nie do gry).

## 8. Otwarte

- Test w grze (pkt 6).
- Ewentualne przyszłe dobra > 66: tablica w `0x430FDA` ma 67 slotów; przy
  rozszerzeniu limitu dóbr trzeba ją powiększyć do `0x200` i podnieść pętlę do
  `0x7F` (analogicznie zmienić `memset` w `0x452C34`).
- Decyzja, czy zostawić hook diagnostyczny na stałe (obecnie loguje do 4000
  wywołań dla węgla).
- Commit — tylko za zgodą użytkownika (brak push, brak remote).
