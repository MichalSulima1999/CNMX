# HANDOFF 2026-11-12 — transport dóbr do HQ (tragarz job 24) i blokada węgla (66)

> **NIEAKTUALNY (2026-11-14).** Trop `unit+0xB44` dotyczy handlarza (job 25), nie tragarza.
> Aktualna analiza: [`HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md`](HANDOFF-2026-11-14-TRANSPORT-WEGLA-SLOT.md)
> i [`RE-HQ-TRANSPORT-2026-11-12.md`](RE-HQ-TRANSPORT-2026-11-12.md) (wersja 2).
> Prawdziwa przyczyna: brak slotu dla good 66 w `revmap[66]` rekordu `vehicletypes.ini`
> (`0x44B9BD`) + trzy limity pętli `0x42`/`0x35A0`.

## Root cause (zidentyfikowane 2026-11-12 — BŁĘDNE)

**Tragarz (job 24) nie ma przypisanego budynku źródłowego.** W dispatcherze produkcji `0x44A0D9`:
- `job == 25`: `unit+0xB44` jest ustawiane przez `0x41C5C3(tribe)` (znaleziony budynek)
- `job != 25` (w tym **job 24**): `unit+0xB44` jest tylko czyszczone na `-1`, nigdy nie ustawiane

W pętli AI `0x46733F` budynek źródłowy ([ebp-0x14]) jest pobierany z `unit+0xB44` przez łańcuch `0x41C61E → 0x41C7F1 → [ebx]`. Przy -1 następuje access przed początek tablicy (`-1 * 0xC4`), więc tragarz nie wie, skąd brać węgiel.

## Wszystkie zapisy do unit+0xB44 (potwierdzone disasm)

| Adres | Co robi | Dla którego joba |
|---|---|---|
| `0x43815C` | `mov [esi+0xb44], 0xFFFFFFFF` (czyszczenie) | Wszystkie, przy inicjalizacji |
| `0x44A049` | `mov [edi], eax` (ustawia znaleziony budynek) | Tylko job 25 |

**Brak zapisu dla job 24.**

## Bramki `0x42` — wszystkie już odblokowane

Wszystkie patche `0x42→0x43` są w `etapa_gen/patches_ext.h` i w buildzie z 12.11:
- API magazynu: `0x3194E`, `0x319E1` (dodane 12.11), `0x31A92`, `0x31C84`, `0x31F84`, `0x31FAB`, `0x31FD2`
- Pętla AI tragarza: `0x67608` (`0x37→0x43`)
- Pętle parsera INI: `0x9E65`, `0x9E82` (`0x42→0x7F`)

Log z 11.11 potwierdza: węgiel **docierał do HQ** (57× `stockWrite amount>0`, suma 269 szt.).

## Stan repo

- `etapa_gen/patches_ext.h`: dodany `0x000319E1` (linia 838)
- `CN.PLMOD\tribetypes12\tribetypes.ini`: **bez zmian** (przywrócone z backupu `*.bak_job24coal_2026-11-12-2055`)
- `EtapC.dll`: 98 304 B, 12.11.2026 20:56, skopiowane do rootu
- `cnmod_hook.dll`: bez zmian (z 11.11)

## Otwarte pytania (do decyzji użytkownika)

1. Czy tragarz (job 24) powinien mieć przypisany budynek źródłowy (smolarnia) w danych?
2. Czy tragarz powinien szukać smalarni z węglem samodzielnie (zmiana w kodzie)?
3. Czy test na buildzie 12.11 potwierdza brak `[g431DDF] htype=57 good=66` w logu?

## Następny krok (czeka na decyzję)

Po decyzji użytkownika: wdrożyć zmianę (dane lub kod), build, test w grze, zaktualizować handoff + INDEX.md.
