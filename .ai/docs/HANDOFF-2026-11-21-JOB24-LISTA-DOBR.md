# HANDOFF 2026-11-21 — tragacz/węgiel: przyczyna = brak listy dóbr zawodu 24

> **AKTUALIZACJA 2026-11-22 — HIPOTEZA OBALONA.** Pomiar z logu (46 sesji) pokazuje:
> (1) `[gate 42DA65] job=24` **nie występował ani razu** w sesjach 1–45, a w sesji 46 (po wpisie)
> występuje 1193 × — **zawsze AL=1**, `caller=0x44B267` (`0x44B226`, przeliczanie statusu),
> czyli wpis otworzył **gałąź ekwipunku**, nie transport;
> (2) tragacz **nosił węgiel przed wpisem** — `[frames] job=24 ad4=66` = 56 940 razy w sesjach 37–45;
> (3) węgiel realnie trafia do HQ (htype 1) i magazynów (7, 9) — `[stockWrite] good=66`.
> **Rekomendacja: cofnąć `jobEnablesGood 24 66`** (backup `.bak_job24good_2026-11-21-1030`).
> Szczegóły: [`HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md`](HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md).

## Wniosek (root cause)

Tragarz (job 24) nie podnosi węgla (good 66), bo **zawód 24 nie ma węgla na liście
obsługiwanych dóbr** — w `CN.PLMOD/tribetypes12/tribetypes.ini` nie ma ani jednego
wpisu `jobEnablesGood 24 ...`. Ta lista jest drugim warunkiem bramki `0x42DA65`,
która **zrywa zadanie** przed podniesieniem (`0x4760BF`).

To nie błąd kodu, tylko brak wpisu w danych.

## Łańcuch (zweryfikowany statycznie + pomiarem)

| # | Adres | Rola |
|---|---|---|
| 1 | `0x435554` | decyzja o zleceniu; `table[88]` (`0x510C60`) → `0x42DB76` (good≠0 i tablica≠0) → kategoria `0x45CBBE` = 5 → opcode `0x53` do slotu akcji, status `0x1A` |
| 2 | `0x46C822` | wykonanie: wymaga `[unit+0xB34] != -1` (`0x42C6F0`) i `[unit+0x1C] != 0`; woła `0x42DA65(unit, good)`; **przy 0 → `[unit+0x374]=0`** (koniec zadania) |
| 3 | `0x46C876`/`0x46C879` | dopiero po bramce: `[unit+0xACC]==3` → `jmp 0x4760BF` (pickup) |
| 4 | `0x42DA65` | `can_produce[good]` (`unit+0x195`) → `0x42DB20(unit,good)` → branch budynku/zawodu |
| 5 | `0x42DB20` | lista dóbr zawodu: licznik `[base+4]`, wpisy `[base+0xD8+i*4]`, `base = pTribe + tribe*STRIDE + job*0x400 + 0x6928` |
| 6 | `0x42DA65` (brak pracy) | przy `[unit+0xB34]==-1` zwraca `[pJobs + job*0x88 + 0x83] == 0` |

## Dowód A/B (log 20.11, sesja od linii 2022320)

Ten sam gate, to samo dobro, `canprod[66]=1` w obu przypadkach — różni się tylko zawód:

```
x157  job=24 good=66 AL=0 listCount=0 list=[0,0,0]    canprod=1 caller=00435cb2
x  8  job=56 good=66 AL=1 listCount=1 list=[66,0,0]   canprod=1 caller=004736ba
```

`job 56` (smolarz) ma `jobEnablesGood 56 66` → działa. `job 24` nie ma → `AL=0`.

## Mapowanie kluczy INI → offsety (dowód: `0x44B226`)

`0x44B226` (przeliczanie statusu dóbr jednostki) czyta dokładnie te same offsety,
co `0x42DB20`:

- `[blok + 0x330]` ← **`jobDefaultGood`** (domyślne dobro; 0 = brak)
- `[blok + 0xD8]` + `[blok + 0x4]` ← **`jobEnablesGood`** (lista + licznik)

Statusy wpisywane przez `0x44B226`: `0xC` brak `can_produce`, `0xD` brak na liście,
`0` OK, `0xE` inna odmowa. Pętla `cmp edi,0x42` (1..65) — `status[66]` nigdy nie zapisywany.

## Wdrożone 2026-11-21

1. **Dane:** `jobEnablesGood 24 66` w **5** blokach szczepów (`type 1, 2, 4, 3, 7`;
   blok `type 5` nie ma zawodu 24). Wstawione przed `jobEnablesJob 24 25`.
   Weryfikacja: cp1250, CRLF, bez BOM, 0 × U+FFFD, `ini_normalize.py` → `plikow zmienionych 0`.
   Rozmiar `160956 → 161066` (+110 B = 5 × 22 B).
   Backup: `tribetypes.ini.bak_job24good_2026-11-21-1030`.
2. **Diagnostyka:** log `[gate 42DA65]` rozszerzony o `jobflag=[pJobs+job*0x88+0x83]`
   (`cnmod_hook/src/main.cpp`, hook `hook_gate_42da65`). `cnmod_hook.dll` **276 992 B**, 21.11.2026 10:30.

## Kryteria obalenia (jeden przebieg)

- `listCount=0` nadal → zły klucz INI → cofnąć wpis, wrócić do parsera tribetypes.
- `listCount=1`, ale `AL=0` i `jobflag=1` → blokadą jest flaga „wymaga miejsca pracy"
  (`pJobs+0x83`), nie lista → osobna poprawka w tym branchu.
- `listCount=1`, `AL=1`, brak `[pickup] job=24` → blokuje `0x4316F3` (czy budynek
  przyjmuje węgiel) → instrumentować `0x4316F3`.

## Czego NIE zmieniano

`jobDefaultGood 56 66`, `revmap[]`, strażnik `hook_gate_431f37`, nazwy DLL/katalogów/logów,
granica dóbr `66`. Brak commita (decyzja użytkownika 17.11).

## Powiązane

- [`HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md`](HANDOFF-2026-11-22-JOB24-EKWIPUNEK-I-POMIAR.md) —
  **sprostowanie z 22.11:** gałąź ekwipunku, pomiar A/B (`[frames]`, `[stockWrite]`),
  mapowanie `htype = indeks houses.ini + 1`, wniosek o cofnięciu wpisu INI.
- [`RE-2026-11-18-TRANSPORT-WEGLA-REAL.md`](RE-2026-11-18-TRANSPORT-WEGLA-REAL.md) — sekcje 8–10
  wymagają aktualizacji o ustalenia 19–21.11.
- Hooki w `cnmod_hook/src/main.cpp`: `hook_gate_42da65`, `hook_gate_42db76`,
  `hook_pickup_4760bf`, `hook_init_landscape_table`, `hook_sched_44a0d9`.
