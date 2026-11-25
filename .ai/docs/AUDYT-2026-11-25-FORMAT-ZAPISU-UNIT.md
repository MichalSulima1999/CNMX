# AUDYT 2026-11-25 — format zapisu gry a limit dóbr w rekordzie `unit` (etap S3)

**Pytanie:** czy powiększenie tablic per-dobro w rekordzie `unit` (plan S3: `stan[]` 66 → 127,
stride `0xC58` → `0xF34`) jest bezpieczne dla zapisów gry?

**Odpowiedź krótka:** nie w wariancie z planu. Rekord `unit` jest zapisywany do pliku
**surowym blatem**, a `stride` jest wpisany w plik i **czytany z pliku** przy wczytaniu.
Zmiana stride'u unieważnia wszystkie istniejące zapisy. Istnieje natomiast wariant
**save-safe** (bez zmiany stride'u) — patrz §8, wariant B. Dodatkowo audyt wykazał, że
**S3 w ogóle nie blokuje transportu dóbr 67+** (§6) — uzasadnienie w planie było oparte
na błędnie przypisanych offsetach.

> **S3 nigdy nie był wdrażany.** W `etapa_gen/patches_ext.h` (786 wpisów) nie ma żadnego
> patcha S3; jedyny blok Phase 2 to `PHASE2-S1` (linie 1021–1038). Żaden patch z tego
> audytu nie został jeszcze nałożony.

---

## 1. Metoda

Audyt na trzech niezależnych źródłach:

1. **Prawdziwy zapis gry** — `Saves/singleplayer/savegames/user_003.sav` (6 575 169 B,
   83 chunki), parsowany do końca pliku; w nim chunk `uhdx` → zagnieżdżony `ahax`.
2. **Kod zapisu/odczytu w `CN.PLMOD.exe`** — generyczny serializator tablic
   (`0x430CC1` konstruktor, `0x430DD0` zapis, `0x430D1B` odczyt) + miejsca wywołań.
3. **Skan `.text`** — inwentarz odwołań do `0xC58` i do `unit+0x21C`.

Narzędzia (nowe, w repo):

| skrypt | rola |
|---|---|
| `.ai/scripts/sav_audit_unit.py` | deskryptor `uhdx`/`ahax`, kontrola matematyczna, mapa zajętości rekordu |
| `.ai/scripts/scan_const_refs.py` | klasyfikacja wszystkich odwołań do stałej (domyślnie `0xC58`) w `.text` |
| `.ai/scripts/scan_disp_refs.py` | inwentarz odwołań do displacementów (np. `+0x218`/`+0x21C`) w zakresie |
| `.ai/scripts/sav_ahax_density.py` | mapa zajętości dowolnego chunka tablicy (`ahax`) o zadanym stride |

---

## 2. Ustalenie: rekord `unit` jest w zapisie surowym blatem

Chunk `uhdx` (`0x3E41C6`, długość 746 764 B) zawiera 4-bajtowy prefiks i zagnieżdżony
chunk `hoixahax` (`0x3E41EA`) z 24-bajtowym deskryptorem tablicy:

| pole deskryptora | wartość |
|---|---|
| `count` (pojemność puli) | **1000** |
| `stride` | **0xC58 (3160)** — dokładnie rozmiar rekordu `unit` |
| `next` / `written` | 236 / **236** |
| `min` / `max` (indeksy) | 0 / 235 |

Każdy wpis to `index (4 B) + cały rekord (0xC58 B)`. Kontrola matematyczna zgadza się
co do bajtu:

```
24 + 236 * (4 + 0xC58) = 746 728 B  = długość payloadu ahax
       + 32 B nagłówka    = 746 760 B
       + 4 B prefiksu     = 746 764 B  = długość uhdx
8 B za końcem            = "hoixamdx" (nagłówek następnego chunka)
```

**Strona zapisu** (`0x430DD0`): dla każdego aktywnego indeksu zapisuje `index`, a potem —
ponieważ callback `[descriptor+0x28]` jest **zerem** (konstruktor `0x430CC1` wywołany
z `0x40B2FA`: trzy ostatnie argumenty = 0) — wchodzi w gałąź surową `0x430E30`, która
robi `0x42A3DD(base, stride)`, czyli kopiuje `stride` bajtów rekordu wprost.

**Strona odczytu** (`0x430D1B`): `0x42A090` wczytuje 24 B deskryptora **z pliku**
(nadpisując `count`/`stride`/…) i dalej liczy adres rekordu jako
`[descriptor+0x1C] (baza) + [descriptor+8] (stride z pliku) * index`.

**Pula pamięci** jest jednym blokiem: `0x40B2AE` `mov ebx, 0x3037C0` (= 1000 × 0xC58)
i `0x40B2B3` `call 0x4E55BD` (malloc), potem 1000 × inicjalizacja `0x40B336`.

### Konsekwencja

Stride musi się zgadzać po obu stronach. Gdyby exe przeszedł na `0xF34`, to:

* nowe zapisy (stride `0xF34`) wczytają się poprawnie **tylko** z nowym exe,
* **stare zapisy (stride `0xC58`) wczytają się pod złe adresy** — loader rozłoży rekordy
  co `0xC58`, a gra będzie je czytać co `0xF34` → śmieci w polach, bardzo prawdopodobny
  crash. To nie jest „ryzyko", to pewna niezgodność formatu.

---

## 3. Koszt zmiany stride'u `0xC58`

Skan całego `.text` (po nałożeniu 786 patchy) na stałą `0xC58`:

| forma | liczba miejsc |
|---|---|
| `imul reg, reg, 0xC58` (baza + i·stride) | **438** |
| `add reg, 0xC58` (przesunięcie wskaźnika w pętli) | 8 |
| `push 0xC58` (argument konstruktora deskryptora) | 3 |
| `mov ebx, 0x3037C0` (rozmiar puli = 1000 × 0xC58) | 1 |
| **razem** | **450** |

Wielokrotności `0xC58` (`0x18B0`, `0x2508`, …) w `.text` **nie występują** — poza
rozmiarem puli nie ma drugiej „ukrytej" stałej.

Do tego dochodzi konieczność przeniesienia **wszystkich** odwołań do `stan[]`
(`unit+0x21C` → nowy offset), bo po powiększeniu tablica nie może zostać w miejscu
(patrz §4). Razem ~460 miejsc patchy + zerwanie kompatybilności zapisów.

---

## 4. Co naprawdę jest per-dobro w rekordzie `unit` (0xC58)

Na podstawie kodu i mapy zajętości 236 zapisanych rekordów:

| offset | pole | szerokość | uwagi |
|---|---|---|---|
| `+0x195` | `can_produce[good]` (bajty) | **127 B mieści się** (`+0x195..+0x213`) | następne pole zaczyna się dopiero `+0x21C`; dobra 67+ **nie kolidują** |
| `+0x218` | kursor/indeks rotacyjny | 4 B | pętla `0x44B51C` ogranicza go `cmp …,0x43` |
| `+0x21C` | `stan[good]` (dwordy) | 67 slotów: `+0x21C..+0x327` | slot 0 nieużywany, 1..66 zajęte (dobro 66 = węgiel) |

**Korekta dokumentacji:** `unit+0x328` i `unit+0x430` z `LIMIT-DOBR.md` §3 poz. 6 to
**nie są pola jednostki**. Pętle `0x433E13` / `0x433E36` działają na `esi`, który jest
**rekordem budynku** (`pBld`, stride `0x7E0`): `[esi+0x14]` to typ budynku (porównywany
z `1` = Kwatera Główna i `0x25`), a w zapisie gry pod `+0x14` stoją typy 1/2/7/9/10/12/13/14/40/57.
Są to tablice:

| offset (budynek 0x7E0) | rola | szerokość |
|---|---|---|
| `+0x118` | poziom/stan per-dobro (wartości 0..14) | 66 × 4 B |
| `+0x328` | wartość „wygładzana" w stronę `+0x118` | 66 × 4 B |
| `+0x430` | wygaszany licznik zmian (dąży do 0) | 66 × 4 B |

`+0x328` „goni" `+0x118` (`0x433E1C`: jeśli `+0x118 > +0x328` to `inc`, jeśli mniejsze to
`dec`), a `+0x430` maleje do zera — to warstwa animacji/UI budynku, nie magazyn transakcyjny.

To **budynek** jest więc prawdziwym sąsiadem limitu 66 w tym obszarze, a nie jednostka.
Przy dobru 67 tablica `+0x118` weszłaby w `+0x220` (dane), a `+0x328` w `+0x430`.

---

## 5. `stan[]` — gdzie jest używany (inwentarz)

Wszystkie odwołania do `+0x21C` jako tablicy dwordów leżą w **jednym klastrze UI/logiki
jednostki**:

| funkcja | rola |
|---|---|
| `0x42C91C` | „czy dokładnie jedno dobro ma status 1..0xB" — pętla `cmp esi,0x43` |
| `0x44B226` | przeliczenie statusów produkcji (zaczyna od `+0x220` = `stan[1]`) |
| `0x44B2FA` | drugi wariant przeliczenia |
| `0x44B51C` | skan rotacyjny po `+0x218` z zawijaniem `0x43` |
| `0x44B5CB` | predykat `stan[good] == 0xE` |
| `0x44B5D9` | getter `stan[good]` |
| `0x44B5E7` | setter `stan[good]` |
| `0x44B5F9` | `stan += 1` (do 0xB) / `stan -= 1` (do 0) |

Razem **~30 instrukcji w 8 funkcjach**. Wartości to `0`, `0xB`..`0xE` (i licznik 1..0xB
w `0x44B5F9`) — **mieszczą się w bajcie**.

**Poza tym klastrem** `+0x21C` występuje jeszcze w kilku innych strukturach (zapisy
bajtowe `mov byte […+0x21c]`, `or dword […+0x21c],-1`, konstruktor archiwum `0x403620`
z `memset(+0x21C, 0, 8)`) — to **nie** jest tablica jednostki i nie wolno jej ruszać.

---

## 6. `stan[]` NIE jest w ścieżce transportu — S3 nie blokuje tragarzy

Ścieżka transportu (potwierdzona logami 23.11: `[fc5a] htype=1 good=66` → `[act5] ad0=66`
→ `[stockWrite] htype=57 good=66 -1` → `[frames] ad4=66` → `[stockWrite] htype=1 good=66 +1`)
składa się z:

* pętli planisty `0x45FC5A` (zbieranie dóbr-kandydatów),
* pól jednostki `+0xAD0` / `+0xAD4` (aktualnie niesione dobro),
* handlera `stockWrite` (`0x4316xx` i okolice),
* tabel magazynów `house_type` (`logicstock`).

W wymienionych adresach **nie ma ani jednego odwołania do `unit+0x21C`** (skan pełny
`.text`: 50 trafień `+0x21C`, z czego 28 w klastrze z §5, reszta w innych strukturach).

**Prawdziwy limit transportu dóbr 67+** to pętla planisty `0x45FC5A`:

```
0x45FD11  cmp dword [ebp-4], 0x35A0     ; 0x35A0 = 66 * 0xD0 (66 rekordów dóbr)
0x45FCFE  cmp dword [ebp-0x2A0], 0x42   ; guard: 66 zebranych dóbr (patch-id 0x0005FD04)
0x45FCD8  mov [ebp+eax*4-0x29C], ecx    ; tablica wynikowa nr 1 (66 dwordów na stosie)
0x45FCF1  mov [ebp+ecx*4-0x194], eax    ; tablica wynikowa nr 2 (66 dwordów na stosie)
```

Tabela źródłowa to rekordy dóbr `[0x511420] + good*0xD0` (pojemność 127 — walidator
`goodtypes` jest już otwarty do 0x7F), ale pętla chodzi tylko po 66 rekordach, a wyniki
lądują w **dwóch 66-dwordowych tablicach na stosie**. Powiększenie do 127 wymaga:
zmiany granicy pętli, powiększenia ramki stosu o 2 × 244 B i zmiany guardu `0x42`.

Guard `0x0005FD04` jest **objęty zakazem z `AGENTS.md` §4** (świadomie przywrócony 10.11),
więc transport dóbr 67..126 to decyzja projektowa, nie „niedokończony patch".

---

## 7. Wolne miejsce w rekordach (dowód dla wariantu save-safe)

Mapa „zawsze zero" po 236 rekordach `unit` (zapisy gry):

| zakres | rozmiar | czy poza tablicą 87×20 B (`+0x390..+0xA5B`) |
|---|---|---|
| `+0x03C..+0x0D7` | 156 B | tak |
| `+0x328..+0x367` | 64 B | tak |
| **`+0xB8C..+0xC57`** | **204 B** | **tak (ogon rekordu)** |
| `+0x390..+0xA5B` (fragmenty) | — | **nie** — to kolejka zadań jednostki (87 × 20 B, zerowana w `0x40B38B`) |

Rekord budynku (0x7E0, tylko 10 zapisanych rekordów — słabszy dowód): `+0x3F0..+0x63F`
= 592 B zawsze zero.

---

## 8. Warianty S3

### Wariant A — plan z `PHASE2-REV2-PLAN.md` (stride `0xC58` → `0xF34`)

`stan[]`, a właściwie trzy tablice, w ogonie; rekord rośnie o 0x2DC.

* **Koszt:** ~450 miejsc na sam stride + ~28 miejsc na `stan[]`; przebudowa alokacji puli.
* **Zapisy:** **stare niekompatybilne** (stride z pliku ≠ stride w exe → śmieci/crash).
* **Zysk:** `stan[]` 127 dwordów w jednym kawałku.
* **Kryterium obalenia:** jeśli po wdrożeniu `user_003.sav` wczytuje się bez `crash.txt`
  i panel „Praca" pokazuje te same wiersze — wariant był zbyteczny (i tak nie był).

### Wariant B — save-safe: `stan[]` przeniesione do ogona jako **bajty** (rekomendowany, jeśli S3 ma być robione)

* `stan[0..126]` → `+0xB8C..+0xC0A` (127 B, w całości w bloku 204 B zawsze-zero).
* Wartości 0..0xE mieszczą się w bajcie; `0x44B5F9` (`inc`/`dec` w miejscu) → helper.
* **Stride bez zmian** → zapisy (stare i nowe) wczytują się poprawnie; statusy dla
  dóbr 67+ po prostu startują od zera i są przeliczane przez `0x44B226`/`0x44B2FA`.
* **Koszt:** ~30 miejsc w 8 funkcjach + 2–3 stuby w code cave (`0x4F21D0+` jest już
  zajęte przez S1; wolne od `0x4F21E9`).
* **Ryzyko:** pominięte miejsce odczytu czyta bajty z `+0xB8C` jako dword → zły status
  (bez crasha). Dlatego kryterium weryfikacji: pełny skan `+0x21C` w `.text` = 0 trafień
  w kodzie jednostki + test w grze (wiersz „Węgiel ∞", transport 23→HQ, zapis+wczytanie).
* **Kryterium obalenia:** jeśli po wdrożeniu węgiel 66 przestaje działać albo pojawia się
  `crash.txt` — wariant odrzucony, wracamy do `git revert`.

### Wariant C — odłożyć S3 (rekomendowany na dziś)

S3 nie blokuje niczego, co dziś istnieje (żadnego dobra 67+ nie ma), a jego uzasadnienie
(§6) było błędne. Realne prerequisite dla dóbr 67+ to:

1. **budynek-instancja** (`0x7E0`): trzy tablice per-dobro po 66 (`+0x118`, `+0x328`, `+0x430`),
2. **pętla planisty** `0x45FC5A` (66 rekordów + 2 × 66 dwordów na stosie + guard `0x5FD04`),
3. **S2 (pojazdy)** — bez zmian,
4. **S4** — granice `0x43`/pętle `0x37`.

---

## 9. Rekomendacja

1. **Nie wdrażać wariantu A** — 450 patchy i zerwanie zapisów bez zysku.
2. **S3 przeformułować:** „`stan[]` w jednostce" → „tablice per-dobro w budynku-instancji
   + pętla planisty". To one decydują o transporcie i magazynowaniu 67+.
3. Jeśli `stan[]` ma być otwarte „przy okazji" — tylko wariant B (bajty w ogonie), po
   zielonym świetle użytkownika.
4. Poprawić dokumentację: `LIMIT-DOBR.md` §3 poz. 5/6, `PHASE2-REV2-PLAN.md` (uzasadnienie S3).

---

## 10. Czego ten audyt nie rozstrzyga

* Czy `+0x118` budynku jest indeksowane **numerem dobra** czy **pozycją wpisu `logicstock`**
  (dane zgodne z obiema hipotezami; wartości 5/11/14 wyglądają na poziomy `logicstock`).
* Czy tablice budynku da się przenieść do `+0x3F0..+0x63F` (592 B) bez zmiany stride
  `0x7E0` — 592 B < 3 × 244 B, więc prawdopodobnie trzeba dzielić lub zwiększyć rekord.
* Czy `stan[]` jest odtwarzane po wczytaniu zapisu **zanim** użytkownik otworzy panel
  „Praca" (test w grze rozstrzygnie; przy wariancie B to jedyne realne ryzyko).
