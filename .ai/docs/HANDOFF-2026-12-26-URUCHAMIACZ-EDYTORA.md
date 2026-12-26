# HANDOFF 2026-12-26 — uruchamiacz edytora map (EXE + `edytor.bat`) i EtapD w repo

## 1. Problem zgłoszony przez użytkownika

Po sesji D-f użytkownik zapytał: „Czyli nie mamy exe do edytora map? Powinniśmy
mieć albo exe, albo chociaż plik .bat”. Stan faktyczny był wadliwy z trzech powodów:

1. `launcher_editor.exe` istniał w katalogu gry i `etapd/`, ale **nie był w repo**
   (`.gitignore` go nie odsłaniał) i nie było żadnego `.bat` do jego uruchomienia.
2. **`etapd/` (źródła, `build.bat`, `patches.h`) nie był śledzony przez git** —
   `.gitignore` miał sekcje tylko dla `etapc/`, `cnmod_hook/`, `etapa_gen/`.
3. `launcher_editor.exe` bez argumentu domyślnie uruchamiał **`CN.PLMOD.exe`**
   z `EtapD.dll` → crash `0xC0000005`. Nazwa „launcher_editor” sugerowała coś
   przeciwnego, więc łatwo było trafić w tę pułapkę.

## 2. Rozwiązanie (wdrożone)

- **`etapd/src/launcher.cpp`:** `DEFAULT_EXE = "Edytor podstawowy.exe"` (zamiast
  `CN.PLMOD.exe`); komentarz nagłówka zaktualizowany. Bez argumentu startuje
  bezpiecznie edytor podstawowy; `"Remik's Editor.exe"` przekazuje się argumentem.
- **`edytor.bat`** (nowy, śledzony w repo, CRLF): menu (`1` = Edytor podstawowy,
  `2` = Remik's Editor) albo argumenty:
  - `edytor.bat podstawowy` / `edytor.bat 1`
  - `edytor.bat remik` / `edytor.bat 2`
  Sprawdza obecność exe edytora, `launcher_editor.exe` i `EtapD.dll`; uruchamia
  `launcher_editor.exe` z odpowiednim edytorem. Bat jest wyłącznie do edytorów;
  gra nadal przez `modlauncher.exe`.
- **`etapd/build.bat`:** po zbudowaniu `EtapD.dll` i `launcher_editor.exe` kopiuje
  je do katalogu gry (`..\EtapD.dll`, `..\launcher_editor.exe`), tak jak
  `etapc/build.bat` kopiuje `EtapC.dll`.
- **`.gitignore`:** odsłonięte `!/edytor.bat` oraz sekcja `etapd/`:
  `!/etapd/`, `/etapd/*`, `!/etapd/build.bat`, `!/etapd/src/` (build/ nadal
  ignorowany). Źródła EtapD (`EtapD.cpp`, `etapd_log.h`, `launcher.cpp`,
  `log.cpp`, `patches.h`) są teraz w repo i śledzone.
- **Backup przed przebudową:** `G:\Games\CnMod-backups\EtapD_launcher_20261226-200240\`
  (stare `EtapD.dll` `C331242B…8DFC4` i `launcher_editor.exe` `6972B4C2…BBE3E2`).

## 3. Nowe binaria (root i `etapd/` identyczne)

| Plik | Rozmiar | SHA256 |
|---|---|---|
| `EtapD.dll` | 82 944 B | `7D4729FC18E01E5651AAE8796996C11B80FBD7A92AC9A2ACB090DFC8B4A42CD2` |
| `launcher_editor.exe` | 44 544 B | `0F6BE94F3529219153D117F831619CA93C48B3BC2B371DD19E83E8EABABACCB0` |

`EtapD.dll` przebudowany z niezmienionych źródeł — binaria różnią się od
poprzednich (nowy build), zachowanie potwierdzone testem: `343/343 ok`.

## 4. Testy — wyniki

| Test | Wynik |
|---|---|
| `edytor.bat podstawowy` (przez `cmd /c`) | start `Edytor podstawowy.exe` (PID 17132, okno `Mapa - Edytor map`); `logs/launcher.log`: `exe=G:\Games\CnMod 1.2\Edytor podstawowy.exe`, `dll=...\EtapD.dll`; `logs/etapd.log`: `patches applied: 343/343 ok`, `MinHook initialized`; po zamknięciu edytora cmd kończy się |
| `edytor.bat remik` | start `Remik's Editor.exe` (PID 13236, okno `Mapa - Edytor map`); `launcher.log`: `exe=G:\Games\CnMod 1.2\Remik's Editor.exe`; `etapd.log`: `343/343 ok`, `MinHook initialized` |
| `launcher_editor.exe` bez argumentu | start `Edytor podstawowy.exe` (PID 11252); `launcher.log`: `exe=...\Edytor podstawowy.exe`; **brak procesu `CN.PLMOD.exe`**; `etapd.log`: `343/343 ok` |
| `python .ai\scripts\gen_editor_df.py --verify` | `WYNIK: OK - wszystkie kontrole spelnione` |
| `python .ai\scripts\ini_normalize.py` (dry-run) | `RAZEM: plikow zmienionych 0` |

Procesy edytorów po testach zamknięte. `logs/launcher.log` i `logs/etapd.log`
zawierają wpisy z powyższych przebiegów.

## 5. Sposób użycia (dla użytkownika)

- **Edytor podstawowy:** dwuklik `edytor.bat` → `1`, albo `edytor.bat podstawowy`.
- **Remik's Editor:** dwuklik `edytor.bat` → `2`, albo `edytor.bat remik`, albo
  `launcher_editor.exe "Remik's Editor.exe"`.
- **Gra (nie edytor):** `modlauncher.exe` (nie używać `edytor.bat` ani
  `launcher_editor.exe` — EtapD jest wyłącznie dla edytorów).
- **Build nakładki edytora:** `etapd\build.bat` (MinGW i686 + MinHook; kopiuje
  binaria do katalogu gry). Build gry bez zmian: `build_all.bat`.

## 6. Co pozostaje

- **Test mapy `df_test` w grze** przez `modlauncher.exe` (procedura w
  `HANDOFF-2026-12-26-D-f-BUDYNKI-55-126.md` §7) — nadal do wykonania.
- Otwarte pakiety Etapu D: D-a, D-b (m.in. limit wpisów `logicstock` `0x456B1D`),
  D-c, D-d, pełne D-e.
- Zadatki w grze: migracja starego zapisu S2-2, S2-4, testy S1/S4a/S3-B1, strażnik
  15.12, czyszczenie starych zapisów i przeliczanie `stan[]`.
- WIP użytkownika `cnmod_hook/src/hooks/hook_category.*` nietknięty.

## 7. Rollback

- Binaria: skopiować `EtapD.dll` i `launcher_editor.exe` z
  `G:\Games\CnMod-backups\EtapD_launcher_20261226-200240\` do katalogu gry
  (edytory zamknięte).
- `edytor.bat`: usunąć plik; `etapd/` źródła można cofnąć commitem git.
