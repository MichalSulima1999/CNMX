# HANDOFF 2026-12-06 — Crash UI przy dobrze 67 (smoła): dwa NULL-e, naprawa w danych + EtapC

## 1. Objaw (z testu N, 06.12)

Crash przy **wniesieniu drewna do chaty smolarza (htype 57)**, gdy w zapasie jest
już smoła (dobro 67). `logs/crash.txt`:

```
code=0xC0000005  AV: READ @ 0x00000000  EIP=0x004E23E5  (rva 0x000E23E5)
bajty@EIP: 0F BE 06 50 8D 45 F8 50 E8 5E      ; movsx eax, byte ptr [esi]
EAX=0 ESI=0 ECX=2 EDX=0xFFFFFFFF
stack: 0x497ECD → 0x4E743E → 0x498014 → 0x49810F → 0x4B9039 → 0x477191 → 0x4770D1
```

Ostatnie logi przed crashem: `[g431F37] bldg=1d2faf40 htype=57 good=67 -> slot=1`.

**Produkcja dobra 67 działa** (potwierdzone 06.12 w `logs/cnmod_hook.log`):
`[prodFinish] SMOLARZ ... selgood=67`, `[stockWrite] htype=57 good=67 amount=1`,
`[setAction] actionId=46 allow=1` ×2. Crash jest **niezależny** od poprawki
atomic 38→46 (patrz `HANDOFF-2026-12-05-ROOT-CAUSE-ATOMIC-TAR-67.md`).

## 2. Dowód — DWA niezależne NULL-e (oba potwierdzone statycznie)

### 2.1 NULL #1 — nazwa dobra nie istnieje w `goods.ini`

`FUN_004E23CA` (porównanie nazw) robi `movsx eax, byte ptr [esi]` **bez sprawdzenia NULL**:

```
0x004E23E2  mov esi, dword ptr [ebp + 8]     ; nazwa #1
0x004E23E5  movsx eax, byte ptr [esi]        ; <-- AV gdy nazwa == NULL
```

Wywołanie (callback sortowania listy zapasów budynku, `FUN_00497ED1`):

```
0x00497EB5  call 0x42F710    ; nazwa(goodB, flag=2)
0x00497EC0  call 0x42F710    ; nazwa(goodA, flag=2)
0x00497EC8  call 0x4E23CA    ; porównanie nazw  -> 0x497ECD (ramka [0] stosu)
```

`FUN_0042F710(good, flag)` — tabela nazw `DAT_00511698`:

```
0x42F710  mov ecx, [0x511698]
0x42F71D  mov eax, [esp+4]    ; good
0x42F721  add eax, eax        ; indeks = good*2
0x42F723  cmp [esp+8], 1      ; flag
0x42F72A  inc eax             ; flag>1 -> +1
0x42F72C  call 0x42BCAE
```

`FUN_0042BCAE(indeks)` → `offset[indeks] == -1` ⇒ **zwraca NULL** (`0x42BCC5: xor eax,eax`).
Dla dobra 67: indeksy **134** (flag=1) i **135** (flag=2).

`Data/text/pol/strings/gameobjects/goods.ini` zawiera `stringn` **tylko 0..66**
(`stringidmultiplier 2` ⇒ `stringn 67` = indeks 134, kolejna linia `string` = indeks 135).
⇒ brak wpisu ⇒ NULL ⇒ crash w sortowaniu listy zapasów.

### 2.2 NULL #2 — granica ikony dobra (ten sam crash, co dla węgla 66)

`FUN_0047E381` case `0xA` (rysowanie ikony dobra):

```
0x0047E7CD  mov eax, [ebp+0x18]   ; good id
0x0047E7D0  cmp eax, 0x43         ; PATCHOWANE wcześniej: 0x42 -> 0x43 (dla węgla 66)
0x0047E7D3  jl  +4                ; good < granica -> &DAT_00568740[good]
0x0047E7D5  xor eax, eax          ; good >= granica -> NULL
0x0047E7E2  mov ecx, [eax]        ; <-- dereferencja NULL = crash
```

Dla dobra 67 (`67 >= 0x43`) ⇒ NULL deref **niezależnie od zawartości tablicy**.
Tablica `DAT_00568740` ma `0x10C` B = **67 dwordów** (goods 0..66) — indeks 67
wychodziłby poza tablicę. Loader `FUN_0048A162` (`cmp ebx,0x43` @ `0x48A254`)
też odrzucał `logicgood >= 0x43`.

To dokładnie ten sam defekt, który 20.10 naprawiono dla węgla (66) —
`HANDOFF-2026-10-20-PRODUKCJA-ROOT-CAUSE.md` §„Nowy błąd znaleziony po drodze".

### 2.3 Precedencja plików (rozstrzygnięta)

`FUN_0042E4F8` (otwarcie pliku danych): najpierw próbuje **ścieżki podanej w kodzie**,
a dopiero gdy jej nie ma — podmienia rozszerzenie na `.cif` (`FUN_00425A7B`,
domyślne rozszerzenie `0x4FF094 = ".cif"`). Ścieżka nazw dóbr w `.exe`
(`0x50098C`) to `data\text\%s\strings\gameobjects\goods.ini` ⇒ **`.ini` ma
pierwszeństwo nad `.cif`**; `goods.cif` (oryginał 2019, `stringn` 0..65) jest ignorowany.

Licznik w nagłówku `<CULTURES_CIF_BEGIN><03FD><%08X>` = **liczba linii body**
(bez nagłówka i `<CULTURES_CIF_END>`); dla CIF = `%01%`/`%02%`, dla INI = wszystkie
linie poza nagłówkiem i END. Po dodaniu 2 linii: 137 → **139 (0x8B)**.

## 3. Wdrożenie (06.12, za zgodą użytkownika)

### A. Dane — nazwa dobra 67

`Data/text/pol/strings/gameobjects/goods.ini` (cp1250, CRLF, bez BOM):

```
stringn 67 "Smoła"
string "Smoły"
```

+ nagłówek `0x87` → `0x8B`. Skrypt: **`.ai/scripts/fix_goods_name67.py`** (`--revert`).
Backup: `Data/text/pol/strings/gameobjects/goods.ini.bak_name67_20261206_214747`.
`ini_normalize.py` (dry-run): **plików zmienionych 0**, 0×U+FFFD, CRLF ✓.

### B. EtapC — 3 patche granic ikony (wartości DOCELOWE, nie tylko 67)

`etapa_gen/patches_ext.h` (tabela nadal **889 wpisów** — to same wpisy, nowe wartości):

| rva | off | size | było | jest | znaczenie |
|---|---|---|---|---|---|
| `0x007E7D0` | 2 | 1 | `0x43` | **`0x7F`** | granica rysowania ikony: `good < 127` |
| `0x008A193` | 0 | 4 | `0x10C` | **`0x1FC`** | tablica `DAT_00568740`: 127 dwordów (good 0..126) |
| `0x008A254` | 0 | 1 | `0x43` | **`0x7F`** | granica loadera `goodgraphics` |

**`0x7F` użyte WYŁĄCZNIE jako górna granica (`good < 0x7F`)** — indeks dobra 127
nadal jest zakazany (AGENTS.md). Wartości postawione od razu docelowo, żeby przy
kolejnych dobrach (68..126) nie wracać do patchy.

Powtórzone (te 3 miejsca były już patchowane 20.10 dla dobra 66, wartości `0x42`→`0x43`):
dla dobra 67 to nowe wartości `0x43`→`0x7F` / `0x10C`→`0x1FC`.

`EtapC.dll` **112 128 B**, SHA256 `B40F687C864AD69A9756F4A642943B04CF204F4CE652A99F6F7EE7FBFC1C9505`
(build 06.12 21:49, gra zamknięta). Backup: `G:\Games\CnMod-backups\EtapC-20261206-214942-good67-name.dll`
+ `.zip` (EtapC.dll + patches_ext.h).

### C. Regresja ikony węgla — przywrócona

Żywy `Data/engine2d/inis/humans/randompalette.cif` miał **mtime 21.04.2019** (oryginał!)
i **nie zawierał grupy `good_coal`**, którą dodano 30.10 (jest w
`randompalette.cif.diag_20261111`, 35 622 B). Skutek: `goodgraphics.cif` ma
`logicgood 66 → "good_coal"`, ale `FUN_0048A813` szuka nazwy w tabeli
**RandomPalette** → brak → `offsets[66] = -1` → ikona węgla nie jest rysowana.
Przywrócono plik `.diag_20261111` → żywy
(backup: `randompalette.cif.bak_beforerestore_20261206_214835`).

## 4. Weryfikacja statyczna (przed testem w grze)

- bajty w `CN.PLMOD.exe` pod nowymi patchami = oryginalne (`42`, `08 01 00 00`, `42`) ⇒ patchy zastosują się poprawnie;
- nowy `EtapC.dll` zawiera **nowe** bajty (`7f`, `fc 01 00 00`, `7f`) w prefiksach wpisów, **stare** (`43`, `0c 01 00 00`) nieobecne;
- `python .ai\scripts\gen_phase2_s3b.py --verify` ⇒ **OK** (wszystkie punkty);
- `python .ai\scripts\test_phase2_s3b_layout.py` ⇒ **OK**, układ S3-B1 spełniony, 889 wpisów;
- `python .ai\scripts\audit_good_bounds.py` — 15 niezpatchowanych `0x43` i 54 `0x42` w `.text`
  to **nie** granice dobra (to `push 0x43`/`ret 0x43`/operacje bitowe w UI i parserach);
- skrypty analityczne sesji: `.ai/tmp/crash_lookup.py`, `crash_path.py`, `crash_icon2.py`,
  `crash_pal.py`, `cif_res.py`, `verify_good67_patch.py`, `goods_cif_struct.py`.

## 5. Test w grze — do wykonania

1. **Start gry** → `logs/crash.txt` musi mieć **0 B** (obecnie 6 224 B z 06.12 — crash z testu N).
2. **Wnieść drewno do chaty smolarza (htype 57)**, która ma zapas smoły (15 szt.) —
   to była czynność wywołująca crash. **Kryterium: brak crashu + `crash.txt` = 0 B.**
3. Lista zapasów chaty musi pokazać **„Smoła"** (i „Smoły" w formie mnogiej);
   sortowanie listy nie może crashować.
4. Ikona dobra 67: **brak ikony jest OK** (brak wpisu `logicgood 67` w `goodgraphics.cif`
   ⇒ `offsets[67] = -1` ⇒ rysowanie pomijane, bez crasha). Ikona węgla (66) **powinna
   wrócić** (przywrócona grupa `good_coal`).
5. **Regresja węgla (66)**: produkcja i transport bez zmian — logi
   `[stockWrite] htype=57 good=66 -1`, `[frames] ad4=66`, `[stockWrite] htype=1 good=66 +1`.
6. Zapis/wczytanie gry OK (S3-B1 nie zmienia stride'u `unit`).
7. **Kryteria obalenia:** `crash.txt` ≠ 0 B po punkcie 2; nazwa dobra 67 nie pojawiła się
   w UI; w logu nie ma `[g431F37] ... good=67 -> slot=-1` (strażnik `hook_gate_431f37` nietknięty).

## 6. Poza zakresem (S3-B2 / później)

- Wiersz „Praca" dla dobra 67 (i 68..126) — panel `0x4C6BF7` nadal `cmp edi,0x42`;
  okno człowieka `0x4AC6E9` — bez zmian (świadomie, decyzja 30.11).
- **Ikona dobra 67**: wymaga wpisu `logicgood 67` w `goodgraphics.cif` + nowej palety
  `.pcx` + grupy `RandomPalette` (wzór: `good_coal`). Bez tego UI pokazuje dobro bez ikony.
- Nazwy dóbr 68..126 — dopisywane w `goods.ini` dopiero przy powstaniu dóbr
  (mechanizm `stringn` nie ma limitu; tablica rośnie dynamicznie w `FUN_0042BCD4`).
- `goodshelp.cif` kończy się na `stringn 58` — brak pomocy także dla węgla 66 (nie regresja).

## 7. Stan repo

- Zmienione: `etapa_gen/patches_ext.h` (3 wartości + komentarz), nowy
  `.ai/scripts/fix_goods_name67.py`, nowy handoff + wpis w `INDEX.md`.
- Poza gitem (dane gry): `goods.ini` (+backup), `randompalette.cif` (+backup), `EtapC.dll`.
- Niezwiązane, **niecommitowane** pliki cudzej pracy: `cnmod_hook/src/hooks/hook_category.cpp`,
  `cnmod_hook/src/hooks/hook_category.h` — nie ruszać.
- `cnmod_hook.dll` nietknięty (sonda `good == 67` w `hook_gate_42da65` zostaje do zielonego testu).
