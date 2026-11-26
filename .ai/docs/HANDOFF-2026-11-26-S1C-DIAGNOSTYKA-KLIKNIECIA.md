# HANDOFF 2026-11-26 — diagnoza „Zmień Ekwipunek" i „tragarz nie wynosi węgla" (S1c, krok 1)

## 1. Wniosek (cztery zdania)

**W ostatniej sesji logu (build S1b, `cnmod_hook.dll` SHA `E31DC982…395A`) transport
chata → HQ działa: 18 × `htype=57 good=66 amount=-1` i 18 × `htype=1 good=66 amount=+1`,
w tym 25 × `[act5] WYJSCIE job=24 acc=5`.**
Zgłoszony objaw „tragarz nie wynosi węgla z budynków" **nie występuje w tym logu** —
wymaga powtórki na obecnym buildzie albo dotyczy innej sytuacji (inny zapis / ręczne
polecenie / inny budynek).
Objaw „Zmień Ekwipunek" **nie jest regresją S1/P-B/S1b**: to **waniliowa gałąź ekwipunku**
`0x435C1A` → `0x435D48` (opcode `0x16`), otwierana wyłącznie wtedy, gdy zawód jednostki ma
dobro na liście (`0x42DA65` = 1) — w praktyce **tylko smolarz (job 56)**, nigdy tragarz
(job 24: `AL=0` w **468/468** wywołań w całym logu). Węgla nie da się założyć, bo tablice
ekwipunku/`vehicletype` kończą się na dobru 66 (**S2 niezrobione**).
Zamiast zgadywania wdrożono **instrumentację `[cmd435554]`** (tylko odczyt), która w jednej
sesji pokaże **opcode i dobro dla każdego kliknięcia** (klasa celu → `0x16` czy `0x53`).

## 2. Identyfikacja buildu w logu

| Fakt | Wartość |
|---|---|
| `cnmod_hook.log` — ostatni zapis | 26.11.2026 **22:16:55** (gra zamknięta czysto) |
| ostatnia sesja logu | linie **219936–583602** (363 658 linii) |
| `cnmod_hook.dll` (root) w chwili testu | 279 040 B, SHA256 `E31DC982200730482A8A7D4C5A53FD3AB9C70FAE898F24509D80F9CE2858395A` = build S1b z 21:58 |
| `EtapC.dll` | 106 496 B, SHA256 `559FF93565B56E34A556FB9779DBEC6D7DDC52F5B474B2307D886E25CD23355E` |
| `logs/crash.txt` | 0 B (stary plik odłożony jako `.bak_s1b_20261126-2220`) |

Czyli: objaw opisany przez użytkownika pochodzi **z tego samego buildu**, na którym log
pokazuje 18 dostaw. To jest sprzeczność, którą rozstrzyga dopiero test z sekcji 6.

## 3. Dowody z ostatniej sesji

### 3.1. Łańcuch dostaw (dobro 66)

| Zdarzenie | Ile |
|---|---|
| `[stockWrite] htype=57 good=66 amount=-1` (zabrane z chaty) | **18** |
| `[stockWrite] htype=1 good=66 amount=+1` (dowiezione do HQ) | **18** |
| `[stockWrite] htype=57 good=66 amount=+2` (produkcja) | 8 |
| `[act5] WYJSCIE job=24 acc=5` (tragarz wybrał dobro) | **25** |
| `[ed3a] job=24 good=66` / `job=56 good=66` | 19 / 18 |

Jedyny budynek `htype=57` w sesji: `bldg=1dfe2f40` (`[g431F37] … -> slot=1`, 1950 ×).
Wniosek: w tym zapisie **nie było dwóch chat smolarza** — hipoteza „stara chata vs nowa"
nie ma potwierdzenia w logu.

### 3.2. Bramka `0x42DA65` — kto w ogóle może „wziąć" węgiel

Cały log (wszystkie sesje, grupowane po `caller`):

| caller | job | AL | dobro | ile |
|---|---|---|---|---|
| `00435cb2` (pętla ekwipunku `0x435C90`, klasa celu 6) | 24 | **0** | 66 | 468 (wszystkie dobra) |
| `004736ba` (lista ekwipunku `0x4736…`) | 56 | **1** | 66 | 84 |
| `00435cb2` | 56 | 0 | 66 | 12 |
| `0041df96` (podniesienie z mapy `0x41DF91`) | 8 | 1 | 2/3/5 | 3 |
| `0044b2xx`/`0044a6xx` (przeliczanie statusu `0x44B226`) | 56 | 0/1 | 66 | 14 |

W ostatniej sesji: **tylko** `job=56 AL=1 caller=004736ba` ×44 i `job=24 AL=0
caller=00435cb2` ×3 (dobro 66). **Ani razu** `AL=1` dla job 24.

Powód: `jobEnablesGood 56 66` istnieje w `CN.PLMOD\tribetypes12\tribetypes.ini`
(5 bloków), `jobEnablesGood 24 66` **nie istnieje** — dodane 21.11, cofnięte 22.11
(`HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md`), bo otwierało dokładnie tę gałąź
ekwipunku, nie transport.

### 3.3. Gałąź „wskaż obiekt" — `0x435554` (nowe ustalenie)

`0x435554(unit, cel, out1, out2, arg4)`, thiscall, `ret 0x10`, zwraca **kod akcji**
(`0x19`, `0x1A`, `0x1C`, `0x2B`..`0x2F`; `0` = brak akcji). `cel+0` = klasa celu 1..9,
tablica skoków **`0x436140`**:

| klasa | adres | co to |
|---|---|---|
| 1 | `0x4355C1` | jednostka |
| 2 | `0x43565D` | budynek |
| 3 | `0x435709` | (typ 3) |
| 4 | `0x4357B5` | (typ 4) |
| 5 | `0x435BAA` | (typ 5) → `0x436164` |
| **6** | **`0x435BC2`** | **obiekt/przedmiot na mapie** |
| 7–9 | `0x435F51`, `0x435F8A`, `0x436023` | pozostałe |

Klasa 6 → `0x435BC2`:

```
0x435BC2  if (akcja 0x2D dozwolona dla zawodu)  -> opcode 0x2F, kod 0x2D
0x435C1A  else  petla idx 0..126:
            can_produce[unit+0x195+idx]  (bajty, idx 0..65!)
            idx != unit+0x1C
            0x42DA65(unit, idx) == 1
            [0x511420 + idx*0xD0 + 0x34] == *obj     -> 0x435D48: opcode 0x16, kod 0x19
0x435CDD  else  if (akcja 0x1A dozwolona):
            good = [0x510C60 + *obj*4]
            0x42DB76(unit, good, 1) == 1
            kategoria 0x45CBBE(good) -> opcode 0x4F/0x50/0x51/0x52/0x53, kod 0x1A
```

Kluczowe liczby:

* `0x45CBBE(66)` = **5** (funkcja zwraca 5 dla każdego dobra ≤ `0x43`, poza zakresami
  30..42) → opcode **`0x53`** = „zanieś". To jest ścieżka poprawna.
* `0x510C60` jest indeksowane **typem krajobrazu** (dla węgla `landscapetype 88`),
  więc sterta węgla (typ 88) daje dobro 66; `goodRec[66]+0x34` = `landscapeToHarvest 18`,
  więc **złoże** (typ 18) trafia w gałąź ekwipunku (`0x16`), a **sterta** nie.
* Dla job 24 warunek „akcja `0x1A` dozwolona" **nie przechodzi** → funkcja kończy się
  kodem `0` → tragarz nie dostaje **żadnej** komendy na obiekt z ziemi. To jest
  waniliowe ograniczenie zawodu, nie limit dóbr.

### 3.4. Dlaczego węgla nie można założyć

Gałąź `0x435D48` ustawia opcode `0x16` i dobro w rekordzie akcji. Dalej gra otwiera okno
`stringn 300 "Zmień Ekwipunek"` (`Data\text\pol\strings\ingamegui\ingameguimiscwindow.cif.txt`,
wpisy `301 "- odłóż"`, `302 "- wyposażony"`, `303 "- wyposaż"`, `304 "- nie znaleziony"`).
Lista ekwipunku bierze się z tablic `vehicletype`/`unit` (**66 wpisów** — S2 niezrobione),
więc dobro 66 wypada poza zakres → „nie znaleziony".

**Uwaga metodologiczna:** `[setAction] … actionId=22` (22 = `0x16`) występuje w całym logu
**967 ×**, w tym dla dóbr 1..66 — to normalna akcja AI, **nie** dowód kliknięcia.
Nie wyciągać z niej wniosków o gałęzi ekwipunku; do tego służy nowy `[cmd435554]`.

## 4. Co wdrożono w tej sesji (tylko odczyt)

Hook `0x435554` → `[cmd435554]` w `cnmod_hook/src/main.cpp`:

```
[cmd435554] unit=%p job=%u klasa=%u celId=%u -> kod=0x%X op1=0x%X good1=%d op2=0x%X good2=%d (#N)
```

* loguje **wyłącznie zmianę** (funkcja leci co klatkę przy hoverze), limit 1200 linii/sesję;
* `op1` = opcode w `out1` (`0x16` ekwipunek, `0x53` zanieś, `0x2F`, `0x11` …),
  `good1` = `[out1+0xC]`; `op2`/`good2` = drugi rekord (np. `0x11` przy braku budynku pracy);
* linia `[exit] cmd435554: calls=… log=…` w podsumowaniu;
* brak zmian w `EtapC.dll`, `patches_ext.h` (790 wpisów bez zmian) i w danych gry.

Build: `cnmod_hook.dll` **279 552 B**, SHA256
`D5B937B9D412C343079F47432BE2588386FC666C6258465D5F91920F75AB1DC0`.
Backup poprzedniego: `G:\Games\CnMod-backups\cnmod_hook-20261126-234238-pre-cmd.log.dll`.
Weryfikacja statyczna: brak patchy EtapC w `0x435500`–`0x4355FF` i wokół `0x436140`
(target MinHook ma 6 czystych bajtów: `55 8B EC 83 EC 74`); DLL zawiera nowe stringi
`[cmd435554]`, `cmd(435554)`, `[exit] cmd435554`; 28 × `ret 0x10` w `.text` (GCC czyści
4 argumenty stosu zgodnie z `ret 0x10` oryginału).

## 5. Kryteria obalenia instrumentacji

| Obserwacja | Wniosek |
|---|---|
| Brak jakiejkolwiek linii `[cmd435554]` mimo klikania po mapie | hook nie trafił w ścieżkę — szukać innego callera `0x435554` (jest **jeden**: `0x4B9DB0`) |
| `[cmd435554] … klasa=2` przy kliknięciu chaty | to inna gałąź (budynek) — „wynoszenie z budynków" idzie przez `0x46C822`/`acc`, nie przez `0x435554` |
| `op1=0x16` dla `job=24` | wtedy (i tylko wtedy) mamy regresję — porównać z brakiem `jobEnablesGood 24 66` |
| `op1=0x53` dla `job=24`, a mimo to brak transportu | problem jest w wykonaniu akcji (`0x46C822`), nie w jej generowaniu |

## 6. Przepis testu (jedna sesja, ~5 minut)

1. Gra **zamknięta**, w rootcie leży `cnmod_hook.dll` 279 552 B (SHA `D5B937B9…`).
2. Wczytać zapis, w którym były problemy (najlepiej ten sam, na którym testowano 26.11).
3. **Test A — tragarz + obiekt na ziemi:** zaznaczyć tragarza (job 24), najechać i kliknąć
   **(a)** stertę węgla (czarna kupka, typ 88), **(b)** złoże węgla (plama w ziemi, typ 18).
4. **Test B — smolarz + to samo:** zaznaczyć smolarza (job 56) i powtórzyć (a) i (b).
5. **Test C — chata:** zaznaczyć tragarza, kliknąć chatę smolarza z węglem w środku;
   nie wydawać ręcznych poleceń, poczekać 2–3 cykle produkcji, sprawdzić, czy węgiel
   ubywa z chaty i przybywa w HQ.
6. **Test D (jeśli objaw wróci):** zanotować godzinę i zamknąć grę — log wystarczy.

Po sesji: `[cmd435554]` pokaże `op1`/`good1` dla każdego kliknięcia, a `[exit] cmd435554`
poda liczbę wywołań. Dopiero na tej podstawie decydujemy o zmianie (np. dopuszczeniu
akcji `0x1A` dla job 24 albo wycięciu `0x16` dla dóbr modowanych) — **nie wcześniej**.

## 7. Czego nie zmieniano

`jobDefaultGood 56 66`, strażnik `hook_gate_431f37`, `guard 0x0005FD04` (`0x42`), nazwy
DLL/katalogów/logów, granica dóbr 66, `EtapC.dll` i `patches_ext.h`, żadne pliki `.ini`
ani `.cif`. Zero zmian behawioralnych — wyłącznie nowy log.

## 8. Powiązane

* [`HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md`](HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md) — pełny opis gałęzi ekwipunku i historia cofnięcia `jobEnablesGood 24 66`.
* [`HANDOFF-2026-11-26-S1B-NAPRAWA-CRASHU.md`](HANDOFF-2026-11-26-S1B-NAPRAWA-CRASHU.md) — build, na którym wykonano test 26.11.
* [`LIMIT-DOBR.md`](LIMIT-DOBR.md) §3a — dlaczego ekwipunek dóbr 66+ wymaga S2.
