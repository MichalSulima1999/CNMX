# RE — Analiza partia 3 (20 funkcji, 0x4027b3–0x403503)

| Adres | Opis (roboczy) | Wywołania kluczowe | Stringi |
|---|---|---|---|
| 0x4027b3 | Autorun (autorun.exe) | FUN_0047934a | autorun.exe |
| 0x4027c5 | Alokacja + 0x402824 | FUN_00402824, operator_new | — |
| 0x4027ee | Helper | FUN_00402a67, FUN_004e5628 | — |
| 0x402819 | Wrapper → 0x402aaa | FUN_00402aaa | — |
| 0x402824 | Start gry/pre-stuff | FUN_004017a3, FUN_00402b44, FUN_00402ce3, FUN_00402ed1, FUN_0040667b, FUN_004784bf, FUN_004784d0, FUN_004786b3 | start_fmv, game_pre_stuff_skip, tincat |
| 0x402a67 | Helper | FUN_00403010, FUN_00404520, FUN_0047906c, FUN_004e5628 | — |
| 0x402aaa | Timer/helper | FUN_00402c5b, FUN_00402ce3, FUN_00403059, WINMM::timeGetTime, FUN_004794e0, FUN_00479528 | — |
| 0x402b44 | Intro/efekty | FUN_00404506, FUN_00404538, FUN_004046e9, FUN_00405b9f, FUN_0040ca57, FUN_0040f71c, FUN_0047906c, FUN_004e0e4b | fx_off, cn.plmod\introfe.mpg |
| 0x402c5b | Helper | FUN_00404730, FUN_0040d507, FUN_004787b3 | — |
| 0x402ce3 | Start mapy/graj | FUN_0040194e, FUN_00402431, FUN_00402b44, FUN_00402c5b, FUN_00402ed1, FUN_00403010, FUN_00404710, FUN_0040667b | start_map, game_start_pre_intro, skip_main_menu, datax\pictures\%s%2.2d.bmp |
| 0x402ed1 | Titlescreen | FUN_00405b9f, FUN_0040bd7b, FUN_0040be83, FUN_0040c634, FUN_0040ca57, FUN_0040cb55, FUN_0040f6e4, FUN_0040f71c | cn.plmod\pictures\bitmaps\titlescreen.bmp, data\gui\fonts\font10.fnt |
| 0x403010 | Helper (brak callees) | — | — |
| 0x403059 | Helper (brak callees) | — | — |
| 0x40306e | Intro screen | FUN_004017a3, FUN_004032f7, FUN_00403503, thunk_FUN_00410ad4, FUN_004784bf, FUN_004784d0, FUN_004786b3, FUN_004e0e1b | intro_screen_depth, intro03/02/01, start_pre_ingame_fmv |
| 0x40323f | Helper | FUN_00403572, FUN_00404520, FUN_0047906c, FUN_004e5628 | — |
| 0x403282 | Helper/timer | FUN_00403059, FUN_0040340e, FUN_0040349c, FUN_004794e0, FUN_00479528 | — |
| 0x4032f7 | Intro efekty | FUN_00404506, FUN_00404538, FUN_004046e9, FUN_00405b9f, FUN_0040ca57, FUN_0040f71c, FUN_0047906c, FUN_004e0e4b | fx_off, cn.plmod\introfe.mpg |
| 0x40340e | Helper | FUN_00404730, FUN_0040ca57, FUN_0040f71c, FUN_004787b3 | — |
| 0x40349c | Helper | FUN_0040194e, FUN_00402431, FUN_0040340e, FUN_00403503, FUN_00403572, FUN_00404710, FUN_00479195 | — |
| 0x403503 | Helper render | FUN_0040c634, FUN_0040ca57, FUN_0040f6e4, FUN_0040f71c, FUN_00478479, FUN_0047848a, FUN_004784bf, operator_new | — |

Uwagi: nadal inicjalizacja/UI/intro. Rdzeń produkcji/budynków zaczyna się od 0x43xxxx.