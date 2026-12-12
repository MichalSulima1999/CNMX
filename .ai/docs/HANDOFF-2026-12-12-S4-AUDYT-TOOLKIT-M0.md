# Handoff 2026-12-12 — audyt S4 i start narzędzia (cnmx-toolkit M0)

**Sesja:** 2026-12-12 (po commicie `61926b6`, bez zmian DLL/EXE)
**Cel:** (1) ustalić, co realnie blokuje pulę dóbr 1..126 po S3-B2, (2) rozpocząć
narzędzie moderskie zgodnie z `PLAN-narzedzia-gui.md` (M0, read-only).

**Wynik:** brak zmian w grze (0 nowych patchy, DLL/EXE nietknięte). Powstało
osobne repo `G:\Games\cnmx-toolkit` (commit `8049065`) z działającym inwentarzem
read-only. Audyt S4/S2 doprecyzował, że „odblokowanie 127” to nie jedna granica,
lecz łańcuch zależności — w tym **blokada danych** (wspólne `landscapetype`).

---

## 1. Co już działa dla dóbr 67+ (stan bez zmian)

Dla dobra 67 (smoła) potwierdzone w grze: nazwa, produkcja, slot magazynu,
transport planistą i widoczność w UI (magazyn budynku, HQ, etykieta na mapie).
Ten sam mechanizm działa dla każdego dobra ≤ 126, o ile istnieją dane
(`goodtypes.ini` + `logicstock`/`logicproduction`). To jest „główna pętla”
produkcji i transportu — i ona **nie wymaga dalszych patchy** dla nowych dóbr
w budynkach.

Otwarte pozostają osobne podsystemy: pojazdy/ekwipunek (S2), krajobraz
i druga AI tragarza (S4), ikony/nazwy nowych dóbr (dane).

---

## 2. S4 — nowe dowody z disasm (12.12)

### 2.1. `0x412B98` to nie „rejestracja krajobrazu”, tylko mapa tag → dobro

```
0x412B62  push esi
0x412B63  push 0x2c0                 ; zerowanie tabeli 0x510C60 (176 dwordów)
0x412B6C  push 0x510c60
0x412B77  call 0x4e55d0              ; memset
0x412B7C  mov  eax,[0x511420]        ; baza rekordów goodtype (stride 0xD0)
0x412B86  add  eax,0x20              ; pole +0x20 = landscapetype
0x412B89  mov  edx,[eax]             ; tag krajobrazu
0x412B8B  mov  [edx*4+0x510c60],ecx  ; 0x510C60[tag] = indeks rekordu (0..N)
0x412B92  inc  ecx
0x412B93  add  eax,0xd0
0x412B98  cmp  ecx,0x37              ; 0..55
0x412B9B  jle  0x412b89
```

* Tablica `0x510C60` ma **176 dwordów** (0x2C0 B) — pojemność nie jest wąskim gardłem.
* Indeks `ecx` to **numer rekordu = typ dobra** (loader pisze rekord pod
  `type*0xD0`, patrz 2.3), więc mapa zwraca **ID dobra**, nie slot.
* Czytelników `0x510C60` w `.text` jest **15**:

```
0x41B288 0x41B2B0 0x41B500 0x435CF4 0x436286 0x43B758 0x43BB4B
0x44740C 0x44741E 0x452CB4 0x462CEE 0x4BD28F 0x4310F8 0x412B8B(pisarz)
```

Kilka z nich indeksuje **tablice per-dobro** (np. `0x41B2BA`:
`[ebx+4] + good*4 + 0x7C`; `0x44742B` analogicznie) — przed podniesieniem
pętli trzeba sprawdzić rozmiar każdej z tych struktur. To nie jest zmiana
jednego bajtu.

### 2.2. Konstruktor budynku: lokalna tablica 66 dwordów

`FUN_00430FDA` (wywoływany z `0x40AC88`):

```
0x430FDD  sub esp,0x108              ; 66 dwordów
0x4310CF  lea ecx,[ebp-0x108]
0x4310DC  call 0x452C34              ; zerowanie + wypełnienie z 0x510C60
0x43111D  lea eax,[ebp+eax*4-0x108]  ; zapis ilości per dobro
0x431182  lea edi,[ebp+ebx*4-0x108]
0x4311AE  cmp ebx,0x42               ; 0..65
```

`FUN_00452C34` (zerowanie) ma **dokładnie jednego callera** (`0x4310DC`) i robi
`push 0x108` (0x452C3B). Powiększenie do 127 dwordów wymaga spójnej zmiany:
ramka `0x108 → 0x1FC`, trzy `lea` (baza `-0x108 → -0x1FC`), pętla `0x42 → 0x7F`,
zerowanie `0x108 → 0x1FC`. Wykonalne, ale to 7 miejsc w dwóch funkcjach.

### 2.3. Pojemność `good_types` jest już 127 (S1/P-B)

`0x41595E` (`mov esi,0x35A0`) jest patchowane na `0x6730` = 127 × 0xD0;
alloc + memset całej tablicy. Loader (`0x4159EF`) przyjmuje `type < 0x7F`
i pisze pod `type*0xD0`, więc rekordy 0..126 są bezpieczne. To potwierdza,
że **warstwa typów dóbr nie blokuje 127** — blokują ją pętle runtime i dane.

### 2.4. Druga AI tragarza (`0x467939`) jest zablokowana przez S2

`FUN_00467617` iteruje `[ebp-8] = 0..0x37` (0..55) i dla każdego dobra woła
`0x44B9AB → 0x44B9BD`, które czyta `vehicletype + good*4 + 0x78` (revmap 66
dwordów). Dla `good ≥ 56` odczyt wychodzi poza tablicę (`+0x180` to już
`passengerslots`). **Nie wolno podnosić tej pętli przed S2.**

---

## 3. Blokada danych: `landscapetype` nie jest unikalny

Z `Data/logic/goodtypes.ini` (12.12):

| dobro | `landscapetype` |
|---|---|
| 5 (drewno) | **7** |
| 67 (smoła) | **7** ← ten sam tag co drewno |
| 66 (węgiel) | **88** |
| 57–65 | **1** (placeholder, wiele rekordów) |
| 27 (duplikaty) | 53 |

Kolizje tagów: `1 → [57,58,59,59,60,60,61,62,63,65]`, `7 → [5,67]`,
`53 → [27,27]`, `72 → [49,49,49]`.

Skutek: **samo podniesienie pętli `0x412B98` przemapowałoby tag 7 na smołę**
i zepsuło drewno (oraz tag 1 na ostatnie dobro z listy). Dlatego S4 wymaga
najpierw **danych**: unikalny `landscapetype` dla każdego modowanego dobra
(np. 89+ w `landscapetypes.ini`) i wpisów map/tile, a dopiero potem kodu.

To wyjaśnia też znane ograniczenie „smoła po upuszczeniu → drewno”: smoła
dziedziczy tag drewna.

---

## 4. S2 — uwaga projektowa (hipoteza, nie wdrożona)

`revmap[]` w `vehicletype` (`+0x78`, 66 dwordów) przechowuje **slot** (0..48),
więc mieści się w bajcie. Obszar `+0x78..+0x180` (264 B) pomieściłby mapę
bajtową 127 wpisów bez powiększania rekordu — analogicznie do S1. Nadal
pozostają: flagi `+0x2C` i `+0x184` (po 55 B, brak miejsca na 127) oraz
statyczna tabela dóbr handlowych `.rdata 0x4F6590` (7 × 14 dwordów, dobra 1..55).
**Wniosek:** S2 da się rozłożyć na mniejsze etapy, ale nie jest to jedna zmiana.

---

## 5. Narzędzie: `cnmx-toolkit` M0 (nowe repo)

**Lokalizacja:** `G:\Games\cnmx-toolkit` (poza katalogiem gry)
**Commit:** `8049065` — „M0: szkielet cnmx-toolkit - inwentarz danych read-only”
**Uruchomienie:** `run.bat` lub `python server\app.py --open` → `http://127.0.0.1:8765/`

### Co robi (M0)

| warstwa | zawartość |
|---|---|
| `core/store.py` | wykrywanie kodowania (UTF-8/CP1250), parser INI i CIF-text, dekodowanie `.cif` przez `mapper tools\cif2txt.exe` z cache |
| `core/tables.py` | 8 tabel (dobra, budynki, zawody, pojazdy, plemiona, bronie, zbroje, krajobrazy), priorytet `.ini > .cif` jak w exe |
| `core/names.py` | nazwy `stringn` (goods/houses/jobs/vehicles/tribes), mapa `goodgraphics.cif` |
| `core/limits.py` | `logicdefines.inc` + efektywne limity CNMX (dobra 127, budynki 127, zawody 57) |
| `core/inventory.py` | użyte/wolne ID, duplikaty, braki nazw i grafiki, odwołania-sieroty |
| `server/app.py` | lokalny HTTP tylko `127.0.0.1`, API JSON: `/api/report`, `/api/table?name=…` |
| `web/` | UI PL: karty podsumowania, zakładki tabel, wyszukiwanie, filtr „tylko problemy”, panel szczegółów rekordu |

### Testy

`python -m unittest discover -s tests` → **13/13 OK**, na prawdziwych danych:

* dobra: 70 rekordów, 65 unikalnych `type`, max ID 67, limit CNMX 126;
* duplikaty `type` 27/49/59/60;
* nazwy 66 „Węgiel”, 67 „Smoła”;
* budynki wskazują dobra 66 i 67;
* smoła 67 bez grafiki (zgodnie z decyzją 12.12);
* smoke serwera: `/`, `/api/health`, `/api/report`, `/api/table`.

### Co pokazał inwentarz (przydatne dla moddingu)

* **Wolne ID dóbr:** 50, 51, 68–126 (61 miejsc).
* **Duplikaty `type`:** 27 ×2, 49 ×3, 59 ×2, 60 ×2 (wygrywa ostatni blok).
* **Braki nazw:** brak (nazwy z `.ini` + fallback pola `name`).
* **Braki grafiki:** 28 dóbr, w tym 67 (smoła) — zgodne z decyzją.
* **Sieroty odwołań:** budynki wskazują nieistniejące dobra **50 i 51**.
* **Nazwy bez rekordu:** dobra 50/51, budynek 62 (potencjalne miejsca do zajęcia).
* **Zawód 56** (Smolarz) nazwę bierze z pola `name` w `jobtypes.ini`.

### Ograniczenia M0

* tylko odczyt — zero zapisu, zero zmian w grze;
* brak pełnej walidacji krzyżowej (M1) i klonowania (M2);
* `landscapetype 88` w danych jest powyżej limitu z `logicdefines.inc` (88) —
  narzędzie pokazuje to jako uwagę, nie naprawia.

---

## 6. Zmiany w repo gry (tylko dokumentacja)

| plik | zmiana |
|---|---|
| `.ai/docs/HANDOFF-2026-12-12-S4-AUDYT-TOOLKIT-M0.md` | ten plik |
| `.ai/docs/LIMIT-DOBR.md` | §3b (S2 — mapa bajtowa), §4.4 (audyt S4), §7 (P5 — warunki) |
| `.ai/docs/INDEX.md` | wpis sesji |

**DLL/EXE nietknięte.** Brak nowych wpisów w `etapa_gen/patches_ext.h` (889).

---

## 7. Następne kroki (do decyzji użytkownika)

1. **Dane pod S4:** unikalne `landscapetype` dla dóbr 56–67 (najpierw smoła,
   bo ma już budynek i produkcję) + mapa tile. Dopiero potem kod S4.
2. **S2 etap 1:** `revmap` w `vehicletype` jako mapa bajtowa 127 (bez zmiany
   rozmiaru rekordu) — osobny test w grze.
3. **Toolkit M1:** edycja dobra + walidacja + zapis z backupem/diff (na bazie M0).
4. **Dane testowe N (chata htype 57)** nadal w repo — nie ruszać bez decyzji.

**Kryterium obalenia audytu S4:** jeśli w grze okaże się, że tag 7 nie jest
używany przez drewno na mapach, kolizja jest nieszkodliwa — wtedy można wrócić
do prostszego wariantu. Dowód: mapa z drewnem + podmiana mapy `0x510C60[7]`.

**Kryterium obalenia S2 (mapa bajtowa):** slot > 127 w `vehicletypes.ini`
albo odczyt `revmap` przez kod, którego nie da się podmienić na `movsx`
(analogicznie do S1) — wtedy wariant upada.
