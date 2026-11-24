# HANDOFF 2026-11-24 — Phase 2 / etap S1: `house_type` 0..126 (mapa bajtowa)

## 1. Co zostało zrobione

Etap **S1** Phase 2: rekord `house_type` obsługuje dóbra **0..126** zamiast 0..66.
Realizacja **bez zmiany layoutu rekordu i bez zmiany stride'u** (`0x624`) — czyli
bez ryzyka dla zapisów gry.

**Dlaczego mapa bajtowa:** indeksy w mapach `good → slot` są małe (0..66), więc mapa
dwordów (`4 B × 66 = 264 B`) mieści się w mapie bajtów (`1 B × 127 = 127 B`). Zapis
i zerowanie da się podmienić **w miejscu** (te same długości instrukcji). Odczyt
z bajtu wymaga `movsx` (8 B) zamiast `mov` (7 B) → 3 odczyty przeniesione do code cave.

## 2. Patchy (13, `etapa_gen/patches_ext.h`: 773 → 786)

Blok `PHASE2-S1` wstawiony na końcu tablicy (przed `};`), więc nakładany jest **po**
wcześniejszych wpisach „WĘGIEL 66" dla `0x1575F`/`0x1578E` i ma nad nimi pierwszeństwo.

| RVA | VA | zmiana |
|---|---|---|
| `0x1575F` | `0x41575F` | `cmp [esi+0x60],0x43` → `0x42` — guard liczby wpisów `logicstock` (przywrócenie oryginału: 66 wpisów = 0..65, ostatni kończy się na `+0x37B`) |
| `0x1578E` | `0x41578E` | `cmp edi,0x43` → `0x7E` — limit indeksu dobra w `logicstock` (0..126) |
| `0x15443` | `0x415443` | `push 0x42` → `push 0x7F` — wypełnianie `revmap` 127 × `0xFF` |
| `0x1544F` | `0x41544F` | `rep stosd` → `rep stosb` |
| `0x157B1` | `0x4157B1` | `mov [esi+edi*4+0x37C],eax` → `mov [esi+edi+0x37C],al` (7 B) |
| `0x15849` | `0x415849` | `mov [esi+eax*4+0x4D8],ecx` → `mov [esi+eax+0x4D8],cl` (7 B) — `prodmap` bajtowa, znika kolizja z `+0x5E0` |
| `0x1CA21` | `0x41CA21` | `mov eax,[eax+ecx*4+0x37C]` → `call 0x4F21D0` + `90 90` |
| `0x1CA65` | `0x41CA65` | `mov eax,[eax+ecx*4+0x37C]` → `call 0x4F21D0` + `90 90` |
| `0x31F4A` | `0x431F4A` | `mov eax,[ecx+edx*4+0x37C]` → `call 0x4F21E0` + `90 90` |
| `0xF21D0` | `0x4F21D0` | stub A: `movsx eax, byte [eax+ecx+0x37C]` (8 B) |
| `0xF21D8` | `0x4F21D8` | `ret` |
| `0xF21E0` | `0x4F21E0` | stub B: `movsx eax, byte [ecx+edx+0x37C]` (8 B) |
| `0xF21E8` | `0x4F21E8` | `ret` |

### Code cave

`.text` ma **3637 B** niewykorzystanego paddingu za końcem kodu:
`RVA 0xF21CB…0xF2FFF` (VA `0x4F21CB…0x4F2FFF`) — zmapowany, wykonywalny (`0x60000020`),
**zero wskazników** w całym pliku na ten zakres (sprawdzone bajt po bajcie,
`.ai/scripts/gen_phase2_s1.py` → `check_cave_refs`).

Stuby zachowują semantykę odczytu: `movsx` nie zmienia flag, `call`/`ret` są symetryczne
(stos wraca do stanu sprzed), `0xFF` → `-1` tak jak w oryginalnym `mov` dwordowym.

### Układ rekordu po S1 (0x624 B)

```
+0x064 .. +0x37B  wpisy logicstock (66 × 12 B)
+0x37C .. +0x3FA  revmap[good]  (127 B, bajtowo)
+0x3FB .. +0x483  wolne (była końcówka mapy dwordów)
+0x484            licznik logicproduction
+0x488            lista produkcji (20 × dword)
+0x4D8 .. +0x556  prodmap[good] (127 B, bajtowo)
+0x557 .. +0x5DF  wolne
+0x5E0 ..         flagi, nazwa, konstruktor (+0x620)
```

## 3. Dowody (weryfikacja przed wdrożeniem)

| narzędzie | wynik |
|---|---|
| `.ai/scripts/gen_phase2_s1.py` (kontrola bajtów względem surowego EXE) | 9/9 OK |
| `.ai/scripts/gen_phase2_s1.py` (skan wskaźników na cave) | 0 trafień |
| `.ai/scripts/gen_phase2_s1.py --verify` (nakładanie tabeli + disasm) | **13/13 OK** — m.in. `cmp edi,0x7e`, `rep stosb`, `mov byte ptr [esi+edi+0x37c],al`, `call 0x4f21d0`, `movsx eax,byte ptr [eax+ecx+0x37c]` |
| `.ai/scripts/test_phase2_s1_layout.py` (symulacja parsera na rekordzie 0x624) | **OK** — brak kolizji z `+0x484`, `+0x5E0`, ostatni wpis na `+0x37B` |
| `python .ai/scripts/audit_good_bounds.py` | 786 wpisów; `0x42` = 63 (9 z patchowane), `0x43` = 51 (36 z patchowane), `0x37` = 36 (0) |

Build: `etapc\build.bat` → `EtapC.dll` **105 472 B**,
SHA256 `A3FB4E3B62CF56C2F062125FD912AF00688F8BF9B4F02D3B6CDCE0C40883563E`.
`cnmod_hook.dll` **nie ruszany** (279 040 B) — strażnik `hook_gate_431f37` zostaje
(przy dobrach ≥ 66 robi uniwersalny skan `logicstock`; po S1 redundantne, ale bezpieczne).

## 4. Co jest POTRZEBNE do domknięcia S1 (test w grze)

1. **Zamknij grę i zapisz** przed podmianą DLL (gra nie działała w trakcie builda —
   `Get-Process` nie znalazł `PLMOD`).
2. Uruchom grę, sprawdź:
   - węgiel 66 nadal się produkuje (chata smolarza, htype 57) i trafia do HQ,
   - łańcuch w `logs/cnmod_hook.log` nie zmienił się: `[fc5a] htype=1 good=66` →
     `[act5] ad0=66` → `[stockWrite] htype=57 good=66 -1` → `[frames] ad4=66` →
     `[stockWrite] htype=1 good=66 +1`,
   - **brak `logs/crash.txt`**,
   - log `logs/etapc.log`: wpisy `PHASE2-S1` mają „ok" (13 sztuk),
   - zapis i wczytanie gry działa (S1 nie rusza layoutu, ale warto potwierdzić).
3. Po zielonym teście: commit + dopisanie wyniku w tym handoffzie.

## 5. S2 (`vehicletype`) — analiza, **nie wdrożone**

S2 okazał się ~3× droższy niż planował `PHASE2-REV2-PLAN.md`. Rekordu pojazdu
(`vehicletype`, stride `0x1DC`, 8 sztuk, alokacja `0xD04`) nie da się rozszerzyć
przeniesieniem jednej tablicy — jest **pełny** i ma **trzy** tablice per-dobro:

| tablica | zakres | zawartość | czytelnicy |
|---|---|---|---|
| `+0x2C` | bajty | flaga „pojazd przewozi dobro X" (`logicgood`) | `0x4AA41E`, `0x4AA454`, `0x4AA569` |
| `+0x78` | dwordy | `revmap[good] = slot` | `0x44B9C6` (+ `0x47FBBE`, `0x48ADFA`, `0x4CB90D`); `+0xB8`/`+0xBC` to `revmap[16]`/`revmap[17]` (fallback dla dobr 18..22) |
| `+0x184` | bajty | druga flaga per-dobro (`lgps`) | `0x44BB7D`, `0x44BD21`, `0x44C6F5` |

Dodatkowo:

- **statyczna tabela dóbr handlowych** w `.rdata` (VA `0x4F6590`): 7 grup × 14 dwordów =
  98 miejsc, zawiera dóbra **1..55** (reszta pady `0`); pętla po grupach kończy się
  na `cmp [ebp-8],0x62` (`0x4AA443`),
- druga pętla po flagach: `cmp edi,0x37` (`0x4AA4AB`) → dobra 1..55,
- parser `logicgood`: `cmp eax,0x37; jg` (`0x415149`) → dobra 1..55,
- sloty kontenera (`+0x338`, `+0x37A`, `+0x3BC`, 66 B każdy) → slotów nadal ≤ 66, **OK**,
- realnych odwołań do stride'u `0x1DC` jest ~27 (13 × `imul`), a nie 73 — fałszywymi
  były trafienia, gdzie `0x1DC` występuje jako *displacement* w innych strukturach.

Szacunek: **40–60 patchy w 4 mechanizmach** (powiększenie rekordu + 3 relokacje tablic
+ rozbudowa tabeli dóbr handlowych + pętle). Każdy mechanizm osobnym testem w grze.

## 6. Co dalej (kolejność)

| etap | zakres | ryzyko save |
|---|---|---|
| **S1** ✅ | `house_type` 0..126 (mapa bajtowa) — **do domknięcia: test w grze** | nie |
| **S2** ⛔ | `vehicletype` (3 tablice + tabela dóbr handlowych) — decyzja: robić czy pominąć | nie |
| **S3** | `unit+0x21C` 66→127 (+ `+0x328`, `+0x430`) — **blokuje transport dóbr 67..126 przez tragarzy** | **tak** → wymaga audytu formatu zapisu + decyzji użytkownika |
| **S4** | granice `0x43`/`0x37` → `0x7F` (~40–50 miejsc) | nie |
| **S5** | dane testowe: `goodtype 67`, `logicstock 67`, `logicproduction 67` → pełny łańcuch w logu | — |

**Uwaga kolejności:** S3 jest ważniejszy niż S2 dla „przyszłych surowców": `stan[good]`
w `unit+0x21C` ma 66 miejsc + jedną dziurę (`+0x324`, 0 odwołań) obsłużoną przypadkowo
przez dobro 66. Dobro 67 pisałoby już w `+0x328` (liczniki produkcji) → tragarz by
przewoził śmieci.

## 7. Pliki

| plik | rola |
|---|---|
| `etapa_gen/patches_ext.h` | blok `PHASE2-S1` (13 wpisów) — **ręczny**, generator `gen_engine_ext.py` go nie zawiera |
| `.ai/scripts/gen_phase2_s1.py` | generator + weryfikacja (`--write`, `--verify`) |
| `.ai/scripts/test_phase2_s1_layout.py` | test układu rekordu `house_type` po S1 |
| `.ai/docs/LIMIT-DOBR.md` | §3a (S1), §3b (S2 — nie wdrożone), zaktualizowana tabela granic |
| `.ai/docs/PHASE2-REV2-PLAN.md` | etapy S1–S5 ze statusami |
| `AGENTS.md` §4/§9, `.ai/docs/INDEX.md` | stan projektu |
