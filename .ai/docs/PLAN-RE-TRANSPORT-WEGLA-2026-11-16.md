# PLAN RE — transport węgla (good 66) przez tragarza (job 24)

Data: 2026-11-16
Status: **plan analizy** — w tej sesji nie zmieniamy kodu ani danych.
Powiązane: [`HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md`](HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md),
[`RE-HQ-TRANSPORT-2026-11-12.md`](RE-HQ-TRANSPORT-2026-11-12.md).

---

## 1. Cel

Ustalić **przyczynę** (nie obejście), dlaczego tragarz (job 24) nie przenosi węgla (good 66),
w szczególności gdy węgiel leży **na ziemi**, i dopiero na tej podstawie zaproponować zmianę.

Cel szczegółowy: odpowiedzieć na pytanie, **czy to wada naszego dobra 66** (dane dobra /
mapowanie krajobrazu), **czy brak ścieżki w silniku** (job 24 nie ma tej zdolności), **czy
zła decyzja** (silnik wybiera złe dobro/cel).

Zasada: każda hipoteza ma **kryterium obalenia**. Nie przyjmujemy hipotezy, której nie da się
sfalsyfikować jednym konkretnym dowodem.

## 2. Definicja „naprawione"

Wszystkie trzy warunki naraz, w jednym przebiegu gry:

1. `[slot66]` > 0 — kontener/handlowiec przyjmuje węgiel (`FUN_0044B9BD(…,66) != -1`).
2. Węgiel leżący na ziemi **znika** z pola i pojawia się w magazynie/HQ (`[stockWrite] … good=66
   amount>0` z dodatnim saldem, nie `amount=0`).
3. Brak nowych wpisów w `logs/crash.txt`, brak `<<< PUSTE (brak animacji!)` dla `ad4=66`.

## 3. Fakty ustalone (dowody, nie hipotezy)

| # | Fakt | Dowód |
|---|---|---|
| F1 | Tragarz ma tylko atomiki `22`, `23` (`baseatomics 6`) | `Data/logic/jobtypes.ini`, `type 24`; identycznie w `jobtypes.ini.bak_20261020_234145` → **nie regresja** |
| F2 | Handler **atomika 11** = `FUN_00468339` (podniesienie z ziemi + oddanie do budynku/kontenera) | tablica `0x468280`: wpis 11 → `0x467EB2` → `call 0x468339` |
| F3 | W `FUN_00468339` gałąź kontenera woła `FUN_0044B9AB(container, [unit+0xAD0])` — jedyna droga do `[slot66]` z tej funkcji | `0x468399…0x4683B3` |
| F4 | `[slot66]` = 0 w całym przebiegu | `logs/cnmod_hook.log`, ostatni run |
| F5 | `[pickup]` (`FUN_004760BF`, inicjacja podniesienia) **nigdy** nie wystąpił z `sel=66` | filtr hooka: `IsModdedGood(sel/ ad4)` |
| F6 | Tragarz **potrafi** nieść węgiel: `[frames] job=24 ad0=66 ad4=66` ×22618 | ścieżka animacji `FUN_0042CEA6` |
| F7 | Tragarz **dostarcza** węgiel do HQ: `[stockWrite] htype=1 amount=1` ×24 (poza `amount=0`) | hook `0x44B910` |
| F8 | Bramka dobra przepuszcza 66 dla tragarza: `[gate 42DA65] job=24 good=66 -> 206579456`, `canprod[66]=1` | log, 427 wywołań |
| F9 | Pętla kandydatów transportu `FUN_0045FA5C` obejmuje teraz 0..66 (patch `0x5FAF7`) | `logs/etapc.log` 697/697 ok |
| F10 | `allowatomic 11` mają job 5 (`woman`) i job 6 (`civilist`), nie ma go job 24 | `jobtypes.ini` |
| F11 | `[setAction]` w całym przebiegu: tylko `actionId` 22 (2070), 46 (48), 23 (10), 2/3/4/5 (9) — **ani razu 11** | log |

F11 + F2 + F3 + F4 tworzą spójny łańcuch: *brak atomika 11 ⇒ `[slot66]` = 0*.
**To jeszcze nie jest przyczyna** — to dopiero zgodność obserwacji. Brakuje odpowiedzi,
**czy dobrem da się w ogóle podnieść z ziemi** i **kto/kiedy wybiera atomic 11**.

## 4. Hipotezy i kryteria obalenia

### H1 — „Tragarz nie może zbierać z ziemi, bo nie ma atomika 11"
- **Potwierdzenie:** jednostka z job 24 nigdy nie wykonuje atomika 11; dodanie uprawnienia
  (test warunkowy, tylko po zakończeniu analizy) powoduje wykonanie atomika 11.
- **Obalenie:** inna jednostka z atomikiem 11 (job 5/6) **też** nie podnosi węgla z ziemi,
  choć podnosi inne dobra → wina nie leży w uprawnieniu tragarza.
- **Uwaga:** H1 nie wyjaśnia, dlaczego *żadna* jednostka nie podniosła węgla (F5). Jeśli
  job 5/6 mają 11 i też nie podnoszą węgla → H1 jest niewystarczająca (patrz H2).

### H2 — „Dobra 66 nie da się podnieść z ziemi (dane dobra / mapowanie krajobrazu)"
- W logu z 14.11: `[good66] init_landscape_table: landscapetype=88 entry(+0x24)=-1
  lookup=-2(base=brak)` oraz `bramka431F37: entry(+0x24)=866 lookup=866(base=[0x568C24])`.
  Wartość **866** zamiast **66** w mapowaniu krajobraz→dobro jest podejrzana.
- **Potwierdzenie:** w runtime `landscapetype 88 → good` daje wartość ≠ 66 (np. 866), a
  funkcja podnoszenia odrzuca pole, bo dobro jest poza zakresem.
- **Obalenie:** mapowanie zwraca dokładnie 66 i podniesienie innego dobra z tego samego
  pola (np. 5) działa → problem nie jest w mapowaniu.

### H3 — „Kolizja `revmap[66]` / `+0x484` psuje decyzję o pójściu po węgiel"
- `FUN_00431F37` czyta `revmap[good]` bez kontroli zakresu; dla 66 trafia w `ht+0x484`
  (licznik `logicproduction`). Hook `g431F37` to maskuje, ale **tylko w hooku** — kod
  silnika w innych miejscach (`0x431944`, `0x431CED`, `0x431DDF`) czyta oryginalne pole.
- **Potwierdzenie:** w miejscu innym niż hookowane widać odczyt `+0x484` jako „slot dobra 66"
  i decyzję opartą na przypadkowej wartości.
- **Obalenie:** wszystkie odczyty `revmap[66]` przechodzą przez ścieżki z hookiem/guardem.

### H4 — „Tragarz w HQ nie ma zlecenia, bo `reservation`/`plan` dla dobra 66 są zerowe"
- `FUN_0044B772` i `FUN_0044B83D` sumują tylko po `[vt+0x28]` slotach (dla HQ 49), a hook
  `0x44B9BD` zwraca slot = 49 → poza sumami. Wtedy `reservation(66)` zawsze 0, a warunek
  kandydata w `FUN_0045FA5C` to `reservation > plan` → nigdy nieprawda.
- **Potwierdzenie:** `reservation(66)`/`plan(66)` odczytane w runtime są stale 0 dla HQ.
- **Obalenie:** wartości są niezerowe i zmieniają się przy dostawie.

### H5 — „Węgiel na ziemi nie trafia do puli zleceń, bo nie jest w `prodmap`/liście pracy HQ"
- `prodmap` = `pTribe + tribe*0x215E0 + job*0x400 + 0x6928`; `[gate 42DA65]` pokazuje
  `listCount=0 list=[0,0,0]` dla dobra 66 → lista produkcji dla tego dobra jest pusta.
- **Potwierdzenie:** `listCount` pozostaje 0 także wtedy, gdy węgiel leży w zasięgu HQ.
- **Obalenie:** `listCount` > 0 przy węglu na ziemi.

### H6 — „Tragarz nie zbiera z ziemi **w ogóle** (zachowanie vanilla, nie nasza wada)"
- **Potwierdzenie:** dobro waniliowe (np. 5) leżące na ziemi też nie jest podnoszone przez
  job 24; podnoszą je tylko job 5/6. Wtedy „naprawa" = świadoma zmiana zachowania, nie bugfix.
- **Obalenie:** tragarz podnosi dobro 5 z ziemi, ale nie 66 → wina po stronie dobra 66.

## 5. Plan pracy (kolejność, od najtańszego dowodu)

### P0 — WYNIK (wykonany 2026-11-16) ✅
Użytkownik: tragarz **podnosi z ziemi żywność i drewno** oraz wynosi chleb z piekarni
(także bez przepełnienia). Czyli mechanizm działa, a problem dotyczy **wyłącznie dobra 66**.

Rozstrzygnięcie: **H6 obalona**, **H1 obalona jako samodzielne wyjaśnienie**, wygrywa
kierunek H2/H3 — wina po stronie dobra 66 i jego miejsca w tablicach.

Analiza szczegółowa (disasm): [`RE-2026-11-16-CENSUS-DOBR.md`](RE-2026-11-16-CENSUS-DOBR.md).
Najważniejsze: spis dóbr na ziemi (rekord stosu `0x512750`, pole `+0x7C`) ma **dokładnie 66
dwordów** i kończy się równo na końcu rekordu (`0x7C + 66*4 = 0x184`), więc dobro 66 trafia
w flagę następnego rekordu — planer transportu (`FUN_0045FA5C` → `FUN_0041BE28`) nigdy nie
widzi węgla na ziemi. Dodatkowo `FUN_00412B62` rejestruje typy krajobrazu tylko dla dóbr
0..55. Nowa hipoteza robocza: **H7 — strukturalny brak slotu na dobro 66 w spisie dóbr**.

### P5 — WYNIK (wykonany 2026-11-17) ✅ — H7 POTWIERDZONA i naprawiona
Decyzja użytkownika: **opcja A**. Wdrożono rekord `0x184 → 0x188` (spis dóbr 66 → 67 dwordów),
**+75 wpisów** w `etapa_gen/patches_ext.h` (697 → 772), `EtapC.dll` 104 448 B.
Szczegóły i pełna tabela: [`PROPOZYCJA-2026-11-17-STRIDE-0x188.md`](PROPOZYCJA-2026-11-17-STRIDE-0x188.md),
stan i wycofanie: [`HANDOFF-2026-11-17-STRIDE-0x188.md`](HANDOFF-2026-11-17-STRIDE-0x188.md).
Weryfikacja statyczna 75/75 wpisów względem exe — **czeka na test w grze**.

### P0 — Eksperyment kontrolny w grze (bez zmian w kodzie i danych) ★ najwyższy priorytet
**Pytanie:** czy tragarz podnosi z ziemi **inne** dobro?

1. Wyprodukować nadwyżkę dobra waniliowego (np. 5 / 16), tak aby leżało na ziemi przy HQ.
2. Obserwować, czy job 24 je podnosi.
3. To samo powtórzyć dla węgla.

**Rozstrzyga H6 i H1 jednym ruchem:**

| wynik | wniosek |
|---|---|
| tragarz nie podnosi niczego | H6 — zachowanie vanilla; „naprawa" to zmiana projektu, nie bug |
| tragarz podnosi 5, nie podnosi 66 | H2/H3 — wada dobra 66 → dalej P2 |
| tragarz podnosi oba | problem był gdzie indziej (H4/H5) → P3 |

Bez tego kroku **nie ruszamy kodu ani danych** — inaczej znowu strzelamy.

### P1 — Ustalić, kto w silniku jest właścicielem „zbierania z ziemi"
**Pytania:** czy atomic 11 to *zbieranie* czy *oddawanie*? Kto go wybiera?

- `FUN_00468339` (0x468339) — pełna ścieżka: warunki wejścia (`+0xACC`, `+0x36C`, `+0x374`,
  `+0x370`, `+0xB51`), obie gałęzie (budynek `FUN_00431B3D`, kontener `FUN_0044B6A3`).
- `FUN_004760BF` (0x4760BF) — kto go woła (brak bezpośrednich callerów ⇒ dispatch pośredni;
  znaleźć vtable/tablicę).
- `FUN_0046733F`, `FUN_00467617`, `FUN_0046794F`, `FUN_00467BE0`, `FUN_00467C0E` — sąsiednie
  handlery atomików w tym samym przełączniku; sprawdzić, który czyta pole z ziemi.
- Zidentyfikować **wybór atomika**: gdzie sprawdzane jest `allowatomic` (hook `[setAction]`
  loguje `allow=`, więc znaleźć tę funkcję i potwierdzić, że to ona blokuje 11 dla job 24).

**Dowód akceptacyjny:** wskazana funkcja, która dla job 24 zwraca „nie wolno 11", wraz z
numerem linii/disasmu i warunkiem.

### P2 — Sprawdzić mapowanie krajobraz → dobro dla 88 (H2)
- Ścieżka: `FUN_00412B62` (init tablicy `0x510C60`) ← `landscape_good_map.ini`
  (`88 = 66`), konsument `FUN_0042DB76`, rejestry `0x568C20` / `0x568C24`, wpis `0x8C`.
- Wyjaśnić, **czym jest 866** w `entry(+0x24)=866 lookup=866` (dobro? obiekt? indeks?).
- Ustalić, którą wartość czyta `FUN_00468339`/`FUN_00423D81(tile, 3)` przy podnoszeniu.

**Dowód akceptacyjny:** jednoznaczne stwierdzenie „pole o zawartości 88 daje dobrо 66" lub
„daje X" wraz z miejscem w kodzie i wartością w runtime.

### P3 — Sprawdzić pulę zleceń i licznik rezerwacji (H4, H5)
- `FUN_0044B772` / `FUN_0044B83D` (sumy po slotach) vs slot 49 zwracany przez hook.
- `prodmap` dla HQ i dobra 66: `listCount`, `list[]` (już logowane w `[gate 42DA65]`).
- Czy HQ w ogóle **składa zapotrzebowanie** na 66 (`logicstock 66 150 1`, flaga 1) i czy
  trafia ono do `plan` kontenera (`+0x37A`), czy tylko do magazynu budynku.

**Dowód akceptacyjny:** liczby `plan(66)`/`reservation(66)` w runtime dla HQ + wskazanie,
który warunek `FUN_0045FA5C` jest fałszywy.

### P4 — Instrumentacja (tylko jeśli P0–P3 nie rozstrzygną)
Nowe hooki **tylko do logu** (bez zmiany stanu), dla good 66:

| adres | co logować |
|---|---|
| `0x468339` (`FUN_00468339`) | wejście: `ad0, ad4, [unit+0xACC], [unit+0x36C], [unit+0x370], [unit+0x374], [unit+0xB51]`; wyjście: która gałąź |
| `0x4760BF` | `sel, ad0, ad4, atomic, job` (już jest `[pickup]` — rozszerzyć o powód odrzucenia) |
| `0x42CF57` / `0x42CF27` | wynik bramki stanu w atomicu 11 |
| `0x42DB76` | `landscapetype → good` dla 88 (potwierdzenie P2) |
| `0x46D0AC` / `0x46D265` | zwrócone dobro dla tragarza w HQ |

Zasady: log **tylko dla dobra 66**, deduplikacja, licznik wywołań, żadnych zapisów do pamięci.

### P5 — Dopiero po P0–P4: propozycja zmiany
Wybór między (a) danymi dobra, (b) danymi joba, (c) patchem limitu, (d) hookiem —
**z uzasadnieniem wskazującym na konkretny dowód z P0–P4**. Każda zmiana: backup + test + wpis
w handoffie.

## 6. Pułapki metodologiczne (czego nie robić)

- **Nie** wnioskować z `[gate 431F37]` / `[g431CED]` / `[g431DDF]` — te hooki logują
  selektywnie; brak wpisu **nie** dowodzi braku wywołania.
- **Nie** mylić `ad0`/`ad4`/`sel`: `ad0` = `+0xAD0`, `ad4` = `+0xAD4` (`selgood`), `sel` = `+0x1C`.
- **Nie** mylić `job` z `+0xA68`: `[gate 42DA65]` loguje `[+0x18]` = job; `[frames]` też `+0x18`.
  Rozbieżność 24 vs 6 w jednym adresie **wymaga wyjaśnienia** przed dalszymi wnioskami.
- **Nie** ufać, że `amount=0` w `[stockWrite]` = brak zapisu — ustalić, co oznacza 0 w tym hooku.
- **Nie** patchować kolejnych `cmp` „na wszelki wypadek" — każdy patch musi mieć dowód.

## 7. Pytanie otwarte wymagające rozstrzygnięcia w P1

W jednym przebiegu ten sam adres jednostki (`0x1f709528`) występuje jako `job=24`
(`[frames]`, `[setAction]`) i `job=6` (`[gate 42DA65]`). Do wyjaśnienia:
czy to różne obiekty o tym samym adresie po realokacji, czy różne pola. **Bez tego nie
wolno budować dalszych wniosków o „job 24".**

## 8. Stan repo po tej sesji

- **Brak zmian** w kodzie i danych w ramach tworzenia tego planu.
- Aktywne z 16.11: 3 wpisy limitów w `etapa_gen/patches_ext.h` (697 wpisów, `EtapC.dll`
  98 816 B) — pozostają, bo są nieszkodliwe i niezależne od wyniku analizy.
- Do rozważenia po P0: czy zostawić je włączone (ułatwiają test) czy wyłączyć dla czystego
  pomiaru odniesienia.
