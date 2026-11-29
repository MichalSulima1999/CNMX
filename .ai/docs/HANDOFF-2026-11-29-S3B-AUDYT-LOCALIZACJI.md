# HANDOFF — 29.11.2026 — S3-B: audyt lokalizacji tabeli statusów (plan do zatwierdzenia)

**Stan:** plan przedstawiony użytkownikowi, **nic nie wdrożono**.
`etapa_gen/patches_ext.h` = 790 wpisów (bez zmian od 27.11),
`EtapC.dll` 106 496 B, SHA256 `2DB1DDBB…8CD4C3`,
`cnmod_hook.dll` 280 064 B, SHA256 `0093ED64…237D` (bez zmian).
Stan git: czysty poza celowo nieśledzonymi `cnmod_hook/src/hooks/hook_category.cpp`
i `hook_category.h` (praca obca — nie ruszam).

**Plan szczegółowy:** [`PLAN-2026-11-29-S3B-TABELA-STATUSOW.md`](PLAN-2026-11-29-S3B-TABELA-STATUSOW.md).

---

## 1. Co się wydarzyło

1. **Obalenie trzech kandydatów na „wolny ogon” rekordu `unit`:**
   * `+0xB8C..+0xC57` (wariant B wybrany 28.11) — osadzony obiekt 0xD0 B
     (konstruktor `0x440498`, dtor `0x430CBD`), żywa flaga `+0xB8C`
     (`0x4936FC cmp byte [esi+0xB8C],0`);
   * `+0x328..+0x367` — trzy tablice per-dobro (`+0x338`, `+0x37A`, `+0x3BC`),
     indeksowane **slotem** (`0x44B9BD mov edx,[eax+ecx*4+0x78]`);
   * `+0x03C..+0x0D7` — `+0x03C` to żywe pole (`0x40C855 mov byte [esi+0x3C],1`).
   Wniosek: „zawsze zero w zapisach” ≠ „wolne miejsce”.
2. **Nowy kandydat:** zapasowe bajty 1..3 dwordów `stan[]`
   (`unit+0x21C+4g`, g=0..66) — dowód z 3 zapisów (1298 rekordów):
   bajty 1..3 zawsze zerowe, wartości statusów 0x00..0x0E.
   Mapping: status(g≤66) = bajt 0 dworda g (bez zmian); status(67..126) =
   `unit+0x21D+4·(g−67)` (60 B, pojemność zapasu 67 B).
3. **Nowe krytyczne zastrzeżenie:** wanilia obsługuje `stan[]` jako **DWORODY**
   (9 zapisów dword, 11 odczytów dword, 2 RMW). Zapis dword zeruje bajty 1..3
   (zniszczyłby ogon), a odczyt dword zwróciłby `status | (ogon<<8)` (cichy
   błąd predykatów `cmp …,0xB`). → **Wariant ogona wymaga konwersji wszystkich
   22 dostępów na bajtowe + dispatcher.** To warunek wykonalności, nie optymalizacja.
4. **Budżet bajtowy sprawdzony:** wszystkie 22 miejsca + 1 miejsce na pętlę ogona
   mieszczą się w swoich oknach instrukcji (`call` = 5 B, `jmp` = 5 B,
   `push`/`mov` = 1–2 B). Wykaz z bajtami: `.ai/tmp/gen_s3b_budget.py`.
5. **Bramki `0x42DA65` / `0x42DB20` sprawdzone** (`.ai/tmp/ctx_gates.py`):
   **nie mają** wewnętrznego limitu numeru dobra — `can_produce[good]`
   (`unit+0x195`, 127 B) + listy dóbr bloku zawodu (sterowane danymi).
   S1/P-B (`revmap`/`prodmap` jako mapy bajtowe 127) obsługują 67..126 ✓.
6. **Granice `0x43`:** 34 jednobajtowe wpisy w `patches_ext.h`; podział na
   klastr `stan[]` / liczniki slotów ładunku (nie ruszać) / panel UI (do
   `0x7F`) / reszta → triage pojedynczy. Guard `0x0005FD04` nietknięty.

---

## 2. Decyzje użytkownika (do podjęcia)

1. Zatwierdzenie wariantu **S3-B** (ogon w zapasowych bajtach + dispatcher +
   konwersja 22 dostępów na bajtowe).
2. Podział etapu: **S3-B1** (klastr `stan[]` + `0x44B52F` + `0x4C6BF7`/`0x4AC6E9`
   → do testu N) i **S3-B2** (triage pozostałych granic `0x43`).
3. Zgoda na dane testowe 67 w grze (`houses.ini`, `tribetypes.ini`).

---

## 3. Kolejność po akceptacji

1. Generatory w `.ai/scripts/` (`gen_phase2_s3b.py` + `--verify`,
   `test_phase2_s3b_layout.py`) — wpisy do `etapa_gen/patches_ext.h` + cave.
2. Weryfikacja statyczna: skan `.text` → **0** dwordowych odwołań do `+0x21C`
   w klastrze jednostki; brak kolizji z cave S1 (`0x4F21D0/0x4F21E0`).
3. Build `etapc\build.bat` (gra zamknięta, najpierw zapis gry, backup DLL
   w `G:\Games\CnMod-backups\`).
4. Dane testowe 67 + `ini_normalize.py` (dry-run 0 zmienionych).
5. Test w grze: R (regresja 66) → N (dobro 67) → zapis/wczytanie.
6. Handoff + wpis w `INDEX.md` + commit po polsku (bez push).
7. Korekta `AUDYT-2026-11-25-FORMAT-ZAPISU-UNIT.md` §7/§8 (błędna lokalizacja
   `+0xB8C`) i `LIMIT-DOBR.md` (status S3).

---

## 4. Pliki tej sesji

| plik | opis |
|---|---|
| `.ai/docs/PLAN-2026-11-29-S3B-TABELA-STATUSOW.md` | **nowy** — plan S3-B z dowodami, budżetem bajtowym i kryteriami obalenia |
| `.ai/docs/HANDOFF-2026-11-29-S3B-AUDYT-LOCALIZACJI.md` | **nowy** — ten handoff |
| `.ai/tmp/ctx_unit_21c_440.py` | konteksty `+0x328/+0x338/+0x330/+0x32C` (to rekordy **budynku**, nie jednostki) |
| `.ai/tmp/gen_s3b_budget.py` | budżet bajtowy 22 miejsc (po patchach EtapC) |
| `.ai/tmp/ctx_gates.py` | bramki `0x42DA65` / `0x42DB20` — brak limitu numeru dobra |

Dane gry, DLL i `patches_ext.h` — **bez zmian**.
